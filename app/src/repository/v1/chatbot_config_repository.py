import decouple

from ..base_repository import BaseRepository

table_name = decouple.config('CHATBOT_CONFIG_TABLE_NAME', default='chatbot_config')


class ChatbotConfigRepository(BaseRepository):
    def __init__(self):
        super(ChatbotConfigRepository, self).__init__(table_name)

    def find_by_code(self, chatbot_code, session=None):
        return self.table.find_one({"$and": [{"chatbot_code": chatbot_code},
                                             {"is_active": 1}]}, session=session)

    def check_exists(self, chatbot_code, session=None):
        return self.table.find({"$and": [{"chatbot_code": chatbot_code},
                                             {"is_active": 1}]}, session=session)