import decouple
from ..base_repository import BaseRepository

document_table_name = decouple.config('DOCUMENT_TABLE_NAME', 'documents')


class DocumentRepository(BaseRepository):
    def __init__(self):
        super(DocumentRepository, self).__init__(document_table_name)

    def find_by_code(self, chatbot_code, session=None):
        return self.table.find_one({"$and": [{"chatbot_code": chatbot_code},
                                             {"is_active": 1}]}, session=session)
