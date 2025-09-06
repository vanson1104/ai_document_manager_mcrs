from app.src.base.error_code import ErrorCode
from app.src.dtos.v1.chatbot_config_request import ChatbotConfigResponse, ChatbotConfigRequest, \
    UpdateChatbotConfigRequest
from app.src.entity.v1.chatbot_config_entity import ChatbotConfigEntity
from app.src.service.base_service import BaseService


class ChatbotConfigService(BaseService):
    def __init__(self):
        super().__init__()

    def get_config(self, chatbot_code):
        result = self.chatbot_config_repository.find_by_code(chatbot_code)
        if result is None:
            raise ErrorCode.CHATBOT_CODE_NOT_FOUND
        return result.to_dict()

    def create_config(self, chatbot_config_request: ChatbotConfigRequest, chatbot_code: str):
        self.check_exists(chatbot_code)
        chatbot_config_entity = ChatbotConfigEntity(**chatbot_config_request.model_dump())
        _id = self.chatbot_config_repository.save(chatbot_config_entity)
        return _id

    def update_config(self, updated_chatbot_config_request: UpdateChatbotConfigRequest, chatbot_code: str):
        self.check_exists(chatbot_code)
        _id = updated_chatbot_config_request.id
        chatbot_config_entity = ChatbotConfigEntity(**updated_chatbot_config_request.model_dump())
        self.chatbot_config_repository.update(_id, chatbot_config_entity)
        return _id

    def delete_config(self, _id):
        self.chatbot_config_repository.delete(_id)
        return _id

    def check_exists(self, chatbot_code, session=None):
        chatbots = self.chatbot_config_repository.check_exists(chatbot_code)
        if len(chatbots) == 0:
            raise ErrorCode.CHATBOT_CODE_NOT_FOUND
        chatbot_entities = [ChatbotConfigResponse(**cb) for cb in chatbots]
        return chatbot_entities
