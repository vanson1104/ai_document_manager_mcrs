import logging

import decouple
from pymilvus import (
    connections
)
from pymilvus.orm import db

from app.src.auth.crypt import CryptorConfig
from app.src.base.error_code import ErrorCode

crt = CryptorConfig()
uri = crt.decrypt(decouple.config('MILVUS_URI'))
db_name = decouple.config('MILVUS_DB_NAME')
using = alias = decouple.config('MILVUS_ALIAS')
path = decouple.config('MILVUS_PATH')
connections.connect(alias=alias, uri=uri, path=path, _async=False)
# connections.connect(
#     alias="default",           # Connection alias
#     host='172.31.2.17',       # Milvus server host
#     port='30030',             # Milvus server port
#     user='dev_milvus',        # Username
#     password='AAAbbb123456789dev2'  # Password
# )
print("Connect to Milvus successfully")

class BaseVectorRepository:
    def __init__(self, replica):
        self.metric_type = decouple.config('MILVUS_METRIC_TYPE', cast=str)
        self.index_type = decouple.config('MILVUS_INDEX_TYPE', cast=str)
        # try:
        db.using_database(db_name=db_name, using=using)
        # except Exception as e:
        #     logging.error(str(e))
        #     err = ErrorCode.MILVUS_CONNECT_ERROR
        #     raise err

        self.replica = int(replica)