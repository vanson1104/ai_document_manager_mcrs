import logging
import uuid
from typing import List

from app.src.base.error_code import ErrorCode
import numpy as np

from app.src.base.triton_inference_base.evo_ai_client import EVOAIClient
from app.src.model_repository.base_model_config import ops


class BGEM3Embedding:
    def __init__(self, host, model_name, model_version, tokenizer):
        self.tokenizer = tokenizer
        self.host = host
        self.model_name = model_name
        self.model_version = model_version
        self.ai_client = EVOAIClient(self.host, ops=ops)
        self.max_length = 8192
        self.model_version = model_version
        # {model: AutoTokenizer.from_pretrained(os.path.join(self.tokenizer_root, model)) for model in

    def inference(self,
                 texts: List[str]
                 ):
        # Tokenize input texts
        encoded_inputs = self.tokenizer(
            texts,
            # return_tensors="np",
            padding=True,
            truncation=True,
            max_length=self.max_length,
        )
        input_ids = np.array(encoded_inputs["input_ids"], dtype=np.int64)
        attention_mask = np.array(encoded_inputs["attention_mask"], dtype=np.int64)
        _input = (input_ids, attention_mask)

        try:
            outputs = self.ai_client.inference(id=str(uuid.uuid4()),
                                                  model_name=self.model_name,
                                                  version=self.model_version,
                                                  input_names=["input_ids", "attention_mask"],
                                                  output_names=['last_hidden_state','pooler_output'],
                                                  input_types=['INT64', 'INT64'],
                                                  input_datas=_input,
                                                  ).as_numpy('pooler_output')
        except Exception as e:
            logging.error(str(e))
            raise ErrorCode.MODEL_INFERENCE_ERROR

        return np.array(outputs).astype(np.float32)