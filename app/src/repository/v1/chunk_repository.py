import decouple

from ..base_repository import BaseRepository
chunk_table_name = decouple.config('CHUNK_TABLE_NAME', 'chunks')


class ChunkMongoRepository(BaseRepository):
    def __init__(self):
        super(ChunkMongoRepository, self).__init__(chunk_table_name)

    def find_by_code(self, chatbot_code, session=None):
        return self.table.find_one({"$and": [{"chatbot_code": chatbot_code},
                                             {"is_active": 1}]}, session=session)