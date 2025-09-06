import datetime

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


class ResponseObject:

    def __init__(self):
        super().__init__()
        self.timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    def success(self, data=None, message="success", code="0", links=None, relationships=None, client_message_id=None):
        self.data = data
        self.message = message
        self.code = code
        self.links = links
        self.relationships = relationships
        self.client_message_id = client_message_id
        return self
        # return JSONResponse(status_code=status.HTTP_200_OK, content=jsonable_encoder(self))

    def error(self, status_code=400, data=None, message="error", code="1", links=None, relationships=None,
              client_message_id=None):
        self.message = message
        self.code = code
        self.data = data
        self.links = links
        self.relationships = relationships
        self.client_message_id = client_message_id
        return JSONResponse(status_code=status_code, content=jsonable_encoder(self))


class ResponseDataObject:
    def __init__(self):
        super().__init__()
        self.timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    def success(self, data, path, client_message_id=None, error="OK", soa_error_code="AI_0000",
                soa_error_desc="success", version="0.0.1"):
        self.version = version
        self.client_message_id = client_message_id
        self.data = data
        self.error = error
        self.path = path
        self.soa_error_code = soa_error_code
        self.soa_error_desc = soa_error_desc
        self.status = 200
        return self

    def failure(self, error, soa_error_desc, soa_error_code, path, client_message_id=None, status=400, version="0.0.1"):
        self.version = version
        self.client_message_id = client_message_id
        self.data = None
        self.error = error
        self.path = path
        self.soa_error_code = soa_error_code
        self.soa_error_desc = soa_error_desc
        self.status = status
        return self