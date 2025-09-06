import json
import logging
from functools import wraps

import decouple
from bson import ObjectId
from pymongo import MongoClient
from pymongo.errors import OperationFailure

from app.src.auth.crypt import CryptorConfig

# mongo_url = "mongodb://evoai_chat_user:Evoaichat123@172.31.2.17:32017/evoai_chat"#
mongo_url = CryptorConfig().decrypt(decouple.config('MONGO_DETAILS'))
client = MongoClient(mongo_url)

def transactional(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        session = client.start_session()
        try:
            with session.start_transaction(max_commit_time_ms=120000):
                result = func(session=session, *args, **kwargs)
                session.commit_transaction()
                return result
        except OperationFailure as e:
            logging.error("Error session: {}".format(e.__str__()))
            raise e
        finally:
            session.end_session()
    return wrapper


class BaseRepository:
    def __init__(self, table_name):

        # self.database_sync = client[decouple.config('DATABASE_NAME')]
        self.database_sync = client['evoai_chat']
        self.table = self.database_sync.get_collection(table_name)
        self.table_name = table_name
        
    def get_all(self, page=1, size=20, sort_query=None):
        skip = max((page - 1), 0) * size
        _filter = {"is_active": 1}
        cursor = self.table.find(_filter, session=None)

        if sort_query:
            cursor = cursor.sort(sort_query)
        if skip is not None:
            cursor = cursor.skip(skip)
        if size is not None:
            cursor = cursor.limit(size)

        return cursor

    def count_by_query(self, query, session=None):
        return self.table.count_documents(query, session=session)

    def save(self, record, session=None):
        return self.table.insert_one(record.model_dump(), session=session).inserted_id

    def get_by_id(self, id, session=None):
        return self.table.find_one({"$and": [{"_id": ObjectId(id)},
                                             {"is_active": 1}]}, session=session)

    def get_by_id_and_code(self, id, chatbot_code, session=None):
        query = {
            "$and": [
                {"_id": ObjectId(id)},
                {"chatbot_code": chatbot_code},
                {"is_active": 1}
            ]
        }
        return self.table.find_one(query, session=session)

    def update(self, id, record, session=None):
        return self.table.update_one({"_id": ObjectId(id), "is_active": 1}, {"$set": record.model_dump()},
                                     session=session).upserted_id

    def find(self, query, sort_query=None, skip: int = None, limit: int = None, session=None):
        cursor = self.table.find(query, session=session)

        if sort_query:
            cursor = cursor.sort(sort_query)
        if skip is not None:
            cursor = cursor.skip(skip)
        if limit is not None:
            cursor = cursor.limit(limit)

        return cursor

    def delete(self, id, session=None):
        return self.table.update_one({"_id": ObjectId(id)}, {"$set": {"is_active": 0}},
                                     # Update only the 'active' field
                                     session=session
                                     )
    def count(self, session=None):
        return self.table.count_documents({"is_active": 1}, session=session)