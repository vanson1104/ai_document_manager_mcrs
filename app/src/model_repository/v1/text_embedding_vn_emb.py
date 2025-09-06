import logging
import uuid

from app.src.base.error_code import ErrorCode
from app.src.base.triton_inference_base.evo_ai_client import EVOAIClient
from transformers import AutoTokenizer
import numpy as np

class TextEmbeddingVnEmb:

    def __init__(self, host, model_name, model_version):
        self.host = host
        self.model_name = model_name
        self.model_version = model_version
        self.ai_client = EVOAIClient(self.host)

    def preprocess(self, text):
        
        return ''

    def postprocess(self, inp):
        return ''

    def inference(self, text):
        text_processed = self.preprocess(text)
        try:
            prediction = self.ai_client.inference(id=uuid.uuid4().__str__(),
                                        model_name=self.model_name,
                                        version=self.model_version,
                                        input_names=['input'],
                                        output_names=['output'],
                                        input_datas=[text_processed]).as_numpy('output')
            print(prediction)
        except Exception as e:
            logging.error(str(e))
            raise ErrorCode.MODEL_INFERENCE_ERROR
        vector = self.postprocess(prediction)
        return vector
    
class TextVietnameseEmbedding:
    def __init__(self, host, model_name, model_version, tokenizer):
        self.host = host
        self.model_name = model_name
        self.model_version = model_version
        self.ai_client = EVOAIClient(self.host)
        self.tokenizer = tokenizer

    def preprocess(self, text):
        tokens = self.tokenizer(text, return_tensors='np')

        # tokens_np = {
        #     'input_ids': np.array(tokens['input_ids'], dtype=np.int64),
        #     'attention_mask': np.array(tokens['attention_mask'], dtype=np.int64)
        # }
        return tokens


    def postprocess(self, inp):
        return ''

    def inference(self, text):
        tokens = self.preprocess(text)
        print(tokens)
        try:
            prediction = self.ai_client.inference(id=uuid.uuid4().__str__(),
                                        model_name=self.model_name,
                                        version=self.model_version,
                                        input_types=['INT64','INT64'],
                                        input_names=['input_ids','attention_mask'],
                                        output_names=['last_hidden_state','pooler_output'],
                                        input_datas = [np.array(tokens['input_ids'], dtype=np.int64),np.array(tokens['attention_mask'], dtype=np.int64)]
                                        ).as_numpy('pooler_output')
        except Exception as e:
            logging.error(str(e))
            raise ErrorCode.MODEL_INFERENCE_ERROR
        # vector = self.postprocess(prediction)
        return prediction