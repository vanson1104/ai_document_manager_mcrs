import grpc

import tritonclient.grpc as grpcclient
import numpy as np
import abc
from typing import Optional, Tuple, List
from random import randint
import logging
import time

from app.src.base.triton_inference_base.infer_server_client import InferenceServerClient


class SleepingPolicy(abc.ABC):
    @abc.abstractmethod
    def sleep(self, try_i: int):
        """
        How long to sleep in milliseconds.
        :param try_i: the number of retry (starting from zero)
        """
        assert try_i >= 0


class ExponentialBackoff(SleepingPolicy):
    def __init__(self, *, init_backoff_ms: int, max_backoff_ms: int, multiplier: int):
        self.init_backoff = randint(0, init_backoff_ms)
        self.max_backoff = max_backoff_ms
        self.multiplier = multiplier

    def sleep(self, try_i: int):
        sleep_range = min(
            self.init_backoff * self.multiplier ** try_i, self.max_backoff
        )
        sleep_ms = randint(0, sleep_range)
        logging.debug(f"Sleeping for {sleep_ms}")
        time.sleep(sleep_ms / 1000)


class RetryOnRpcErrorClientInterceptor(
    grpc.UnaryUnaryClientInterceptor, grpc.StreamUnaryClientInterceptor
):
    def __init__(
            self,
            *,
            max_attempts: int,
            sleeping_policy: SleepingPolicy,
            status_for_retry: Optional[Tuple[grpc.StatusCode]] = None,
    ):
        self.max_attempts = max_attempts
        self.sleeping_policy = sleeping_policy
        self.status_for_retry = status_for_retry

    def _intercept_call(self, continuation, client_call_details, request_or_iterator):

        for try_i in range(self.max_attempts):
            response = continuation(client_call_details, request_or_iterator)

            if isinstance(response, grpc.RpcError):

                # Return if it was last attempt
                if try_i == (self.max_attempts - 1):
                    return response

                # If status code is not in retryable status codes
                if (
                        self.status_for_retry
                        and response.code() not in self.status_for_retry
                ):
                    return response

                self.sleeping_policy.sleep(try_i)
            else:
                return response

    def intercept_unary_unary(self, continuation, client_call_details, request):
        return self._intercept_call(continuation, client_call_details, request)

    def intercept_stream_unary(
            self, continuation, client_call_details, request_iterator
    ):
        return self._intercept_call(continuation, client_call_details, request_iterator)


class EVOAIClient:

    def __init__(self, url='127.0.0.1:8001', ops=None):
        if ops is None:
            ops = [('grpc.max_send_message_length', 512 * 1024 * 1024),
                   ('grpc.max_receive_message_length', 512 * 1024 * 1024)]
        self.dtypes = {'BOOL': bool,
                       'UINT8': np.uint8,
                       'UINT16': np.uint16,
                       'UINT32': np.uint32,
                       'UINT64': np.uint64,
                       'INT8': np.int8,
                       'INT16': np.int16,
                       'INT32': np.int32,
                       'INT64': np.int64,
                       'FP16': np.float16,
                       'FP32': np.float32,
                       'FP64': np.float64,
                       'BYTES': object}
        self.grpcclient = InferenceServerClient(url=url, channel_opt=ops)

        self.grpc_stub = self.grpcclient.client_stub
        self.channel = self.grpcclient.channel

    def get_metadata(self, model_name="", version="1"):
        metadata_request = grpcclient.service_pb2.ModelMetadataRequest(
            name=model_name, version=version)
        metadata_response = self.grpc_stub.ModelMetadata(metadata_request)
        return metadata_response

    def healcheck(self):
        resques = grpcclient.service_pb2.ServerLiveRequest()
        res = self.grpc_stub.ServerLive(resques)
        return res

    def server_is_ready(self):
        resquest = grpcclient.service_pb2.ServerReadyRequest()
        res = self.grpc_stub.ServerReady(resquest)
        return res

    def model_is_ready(self, model_name):
        resquest = grpcclient.service_pb2.ModelReadyRequest(name=model_name, version="1")
        res = self.grpc_stub.ModelReady(resquest)
        return res

    def get_model_metadata_request(self, model_name):
        resquest = grpcclient.service_pb2.ModelMetadataRequest(name=model_name, version="1")
        res = self.grpc_stub.ModelMetadata(resquest)
        return res

    def get_model_config_request(self, model_name):
        request = grpcclient.service_pb2.ModelConfigRequest(name=model_name, version="1")
        response = self.grpc_stub.ModelConfig(request)
        return response

    def inference(self,
                  id,
                  model_name,
                  version="1",
                  input_names: List = None,
                  input_types: List = None,
                  input_datas: List = None,
                  output_names: List = None,
                  timeout=60
                  ):
        """
        :param id:
        :param model_name:
        :param version:
        :param input_names: List name of inputs
        :param input_types: List datatype of inputs
        :param input_datas: List bytes data
        :param output_names: List name of outputs
        :param timeout: request timeout
        :return:
        """
        if output_names is None:
            output_names = ["output"]
        if input_types is None:
            input_types = ['FP32']
        if input_names is None:
            input_names = ["input"]
        request = grpcclient.service_pb2.ModelInferRequest()

        request.model_name = model_name
        request.model_version = version
        request.id = id

        for input_name, input_data, input_type in zip(input_names, input_datas, input_types):
            assert input_type in self.dtypes.keys()
            input_tensor = grpcclient.service_pb2.ModelInferRequest().InferInputTensor()
            input_tensor.name = input_name
            input_tensor.datatype = input_type
            input_tensor.shape.extend(input_data.shape)
            request.inputs.extend([input_tensor])
            request.raw_input_contents.extend([input_data.astype(self.dtypes.get(input_type)).tobytes()])

        output = grpcclient.service_pb2.ModelInferRequest().InferRequestedOutputTensor()

        for output_name in output_names:
            output.name = output_name
            request.outputs.extend([output])

        return grpcclient.InferResult(self.grpc_stub.ModelInfer(request, timeout=timeout))