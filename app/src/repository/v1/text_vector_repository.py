import logging
from typing import List

from pymilvus import (
    Collection
)

from app.src.base.error_code import ErrorCode
from app.src.repository.base_vector_repository import BaseVectorRepository


class TextVectorRepository(BaseVectorRepository):
    def __init__(self, replica, collection_name, using, nlist=1024, nprobe=8):
        super().__init__(replica)
        self.nlist = nlist
        self.nprobe = nprobe
        # self.max_retries = int(decouple.config('MILVUS_MAXTRIES'))
        try:
            self.collection = Collection(
                name=collection_name,
                using=using
            )
        except Exception as e:
            logging.error(e.__str__())
            raise ErrorCode.MILVUS_CONNECT_ERROR

        index_params = {
            'metric_type': self.metric_type,
            'index_type': self.index_type,
            'params': {'nlist': self.nlist, 'nprobe': self.nprobe}
        }
        index_param = self.collection.has_index()
        try:
            if not index_param:
                self.collection.release()
                self.collection.create_index(field_name="embedding", index_params=index_params)
            else:
                index_info = self.collection.index()
                current_index_params = index_info.params if index_info is not None else {}
                if current_index_params != index_params:
                    self.collection.release()
                    self.collection.drop_index()
                    self.collection.create_index(field_name="embedding", index_params=index_params)

        except Exception as e:
            logging.error(e.__str__())
            raise ErrorCode.MILVUS_CREATE_INDEX_ERROR
        try:
            self.collection.load(replica_number=self.replica, using=using)
        except Exception as e:
            logging.error(e.__str__())
            raise ErrorCode.MILVUS_CONNECT_ERROR

    def create_partition(self, partition_name, description=""):
        if not self.collection.has_partition(partition_name):
            self.collection.create_partition(partition_name=partition_name, description=description)
            return True
        return False

    def get_partitions(self):
        return self.collection.partitions

    def partition_is_existed(self, partition_name):
        return self.collection.has_partition(partition_name)

    def insert(self, data: List, partition: str):
        if not self.collection.has_partition(partition):
            self.create_partition(partition)
        # try:
        return self.collection.insert(data, partition_name=partition)
        # except Exception as e:
        #     logging.error(e.__str__())
        #     raise ErrorCode.MILVUS_INSERT_ERROR

    def flush(self):
        self.collection.flush()

    def search(self, feat, expr, partitions: List, output_fields, limit=200):
        if len(partitions) == 0:
            partitions = None
            # try:
        param = {
            "metric_type": self.metric_type,
            "params": {'nlist': self.nlist, 'nprobe': self.nprobe}
        }
        res = self.collection.search(data=feat,
                                     output_fields=output_fields,
                                     anns_field="embedding_vector",
                                     param=param,
                                     partition_names=partitions,
                                     expr=expr,
                                     consistency_level="Strong",
                                     limit=limit)
        return res
        #     except MilvusException as e:
        #         raise e
        # return None

    def query(self, expr, partitions, output_fields):
        # try:
            result = self.collection.query(expr=expr, output_fields=output_fields, partitions_names=partitions)
            return result
        # except Exception as e:
        #     logging.error(e.__str__())
        #     raise ErrorCode.DATA_NOT_FOUND

    def delete(self, expr, partition_name: None):
        # try:
            if expr:
                self.collection.delete(expr=expr, partition_name=partition_name)
            else:
                raise ErrorCode.MILVUS_DELETE_ERROR
        # except Exception as e:
            # logging.error(e.__str__())
            # raise ErrorCode.MILVUS_DELETE_ERRORUS_DELETE_ERROR

    def upsert(self, data, partition_name):
        try:
            self.collection.upsert(data=data, partition_name=partition_name)
        except Exception as e:
            logging.error(e.__str__())
            raise ErrorCode.MILVUS_INSERT_ERROR

        
