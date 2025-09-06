import decouple
import json
from ..base_repository import BaseRepository

collection_history_name = decouple.config('HISTORY_TABLE_NAME','histories')

class HistoryRepository(BaseRepository):
    def __init__(self):
        super(HistoryRepository, self).__init__(collection_history_name)

    def find_by_code(self, chatbot_code, session=None):
        return self.table.find_one({"$and": [{"chatbot_code": chatbot_code},
                                             {"is_active": 1}]}, session=session)


    def get_histories(self, chatbot_code=None, session_id=None, user_id=None, history_length=5):
        _filter = {"is_active": 1}
        if chatbot_code is not None:
            _filter = {"chatbot_code": chatbot_code}
        if session_id is not None:
            _filter["session_id"] = session_id
        if user_id is not None:
            _filter["user_id"] = user_id
        if history_length is not None:
            return self.table.find(_filter).limit(history_length)
        else:
            return self.table.find(_filter)
        # session_data = self.database_sync.find_one({"session_id": session_id, "user_id": user_id})
        # if session_data:
        #     messages = session_data.get("messages", [])
        #     messages.sort(key=lambda x: x.get("timestamp"), reverse=True)
        #     qna_pairs = []
        #     for i in range(0, len(messages) - 1):  # Duyệt toàn bộ danh sách
        #         if i + 1 < len(messages):
        #             question = messages[i]
        #             answer = messages[i + 1]
        #             # Kiểm tra đúng định dạng Q&A
        #             if question['sender'] == 'user' and answer['sender'] == 'bot':
        #                 qna_pairs.append((question, answer))
        #             if len(qna_pairs) == history_length:
        #                 break
        #
        #     return qna_pairs[::-1]
        # else:
        #     return []

    
    def count_histories(self, chatbot_code=None, session_id=None, user_id=None, session=None):
        _filter = {"is_active": 1, "prompt.role": "user"}
        if chatbot_code is not None:
            _filter = {"chatbot_code": chatbot_code}
        if session_id is not None:
            _filter["session_id"] = session_id
        if user_id is not None:
            _filter["user_id"] = user_id

        return self.count_by_query(_filter, session=session)

