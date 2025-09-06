import json
from datetime import datetime

from app.src.constant.constant import Role
from app.src.dtos.v1.chat_request import ChatRequest
from app.src.dtos.v1.history_response import HistoryResponse
from app.src.entity.v1.history_entity import HistoryEntity, Prompt
from app.src.service.base_service import BaseService, history_repository


class HistoryService(BaseService):
    def __init__(self):
        super().__init__()
        self.default_history_length = 5

    def save_request(self, chat_request: ChatRequest, metadata: dict = None):
        saved_entity = HistoryEntity(prompt=Prompt(**chat_request.prompt.model_dump()),
                                     user_id=chat_request.user.user_id,
                                     session_id=chat_request.session_id,
                                     chatbot_code=chat_request.chatbot_code,
                                     metadata=metadata)
        saved_entity.created_by = chat_request.user.user_id
        saved_entity.created_date = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
        saved_entity.updated_date = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
        saved_entity.updated_by = chat_request.user.user_id

        self.history_repository.save(saved_entity)

    def save_chat_response(self, content, chat_request: ChatRequest):
        saved_entity = HistoryEntity(prompt=Prompt(role="system", content=content, index=chat_request.index),
                                     user_id=chat_request.user.user_id, session_id=chat_request.session_id,
                                     chatbot_code=chat_request.chatbot_code)
        saved_entity.created_by = chat_request.user.user_id
        saved_entity.created_date = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
        saved_entity.updated_date = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
        saved_entity.updated_by = chat_request.user.user_id

        self.history_repository.save(saved_entity)


    def retrieve_histories(self, chatbot_code, session_id, user_id, history_length=None):
        full_history = self.history_repository.get_histories(chatbot_code, session_id, user_id, history_length)
        full_history_entities = [HistoryEntity(**his) for his in full_history]
        #  todo
        # add vector sim base retrieve
        return full_history_entities

    def get_histories(self, chatbot_code, session_id, user_id, history_length=None):
        full_history = self.history_repository.get_histories(chatbot_code, session_id, user_id, history_length)
        full_history_entities = [HistoryResponse(**his) for his in full_history]
        #  todo
        # add vector sim base retrieve
        return full_history_entities

    def delete_histories(self, chatbot_code, session_id, user_id, _id=None):
        if _id is None:
            res = history_repository.get_histories(chatbot_code, session_id, user_id)
            if len(res) > 0:
                for res in res:
                    self.history_repository.delete(str(res.id))
        else:
            self.history_repository.delete(str(_id))

    def retrieve_histories_by_similarities(self,chatbot_code,session_id,user_id,embedding_query,history_length=100):
        expr = f"user_id == '{user_id}' and session_id == '{session_id}' and chatbot_code == '{chatbot_code}'"
        results = self.text_vector_repository.search(feat=embedding_query, expr=expr,partitions=None, output_fields=["content", "metadata"], limit=history_length)
        qa_pairs = []
        for hit in results[0]:  # vì results là list lồng nhau: [[{...}, {...}]]
            meta_data_str = hit['entity']['meta_data']
            meta_data = json.loads(meta_data_str)
            question = meta_data.get("question", "")
            answer = meta_data.get("answer", "")
            qa_pairs.append((question, answer))
        text_history_chat = []
        for pair in qa_pairs:
            text_history_chat.extend([{"role" :Role.USER.value, "content": pair[0]},{"role" :Role.CHATBOT.value, "content": pair[1]}])
        return text_history_chat
