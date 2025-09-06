import io
from datetime import datetime
from mimetypes import guess_type

import decouple

from app.src.base.error_code import ErrorCode
from app.src.dtos.v1.document_response import DocumentDeleteResponse, DocumentUploadResponse, DocumentUpdateResponse, GetDocumentResponse
from app.src.dtos.v1.sensity_check_response import OutputResponse
from app.src.entity.v1.document_entity import File, DocumentEntity
from app.src.service.base_service import BaseService
from app.src.service.v1.check_sensity import SensitiveDataExtractor


class DocumentService(BaseService):
    def __init__(self):
        super().__init__()
        self.extractor = SensitiveDataExtractor(
            di_host="https://evoaichat.cognitiveservices.azure.com/",
            di_api_key=decouple.config("DI_API_KEY"),
            user_id="user_123"
        )

    async def download_file(self, storage_info: File):
        response = self.minio_client.get_object(storage_info.bucket, storage_info.path)
        content = response.data
        return content


    async def save_document(self, file, filename, business_code: str = 'document'):
        # self.chatbot_config_service.check_exists(chatbot_code)
        saved_file = self.upload_minio(file, filename, business_code)
        file_path = saved_file.path
        response = await self.extractor.process_document(
            file_path=f"{file_path}",
            file_content=file,
            filename=file_path,
            file_type='pdf'
        )

        document_entity = DocumentEntity(file=saved_file, business_code=business_code, check_sensity=response.model_dump())
        saved_id = self.document_repository.save(document_entity)
        upload_document_response = DocumentUploadResponse(id=str(saved_id), check_sensity=response.model_dump())
        return upload_document_response

    async def delete_document(self, document_id):
        self.document_repository.delete(document_id)
        return DocumentDeleteResponse(id=str(document_id))

    async def get_document(self, document_id):
        doc = self.document_repository.get_by_id(document_id)
        if doc is None:
            raise ErrorCode.DOCUMENT_NOT_FOUND
        document_response = GetDocumentResponse(**doc)
        document_response.id = document_id

        return document_response

    async def get_all(self, page: int = 1, size: int =20, sort_query=None):
        docs = self.document_repository.get_all(page=page, size=size, sort_query=sort_query)
        list_response = []
        for doc in docs:
            document_entity = GetDocumentResponse(**doc)
            document_entity.id = str(doc.get("_id"))
            list_response.append(document_entity.model_dump())
        return list_response

    async def update_document(self, file, filename, document_id, business_code: str = 'document'):
        saved_file = self.upload_minio(file, filename, business_code)
        file_path = saved_file.path
        response = await self.extractor.process_document(
            file_path=f"{file_path}",
            file_content=file,
            filename=file_path,
            file_type='pdf'
        )

        document_entity = DocumentEntity(file=saved_file, business_code=business_code,
                                         check_sensity=response.model_dump())
        saved_id = self.document_repository.update(document_id, document_entity)
        update_document_response = DocumentUploadResponse(id=str(saved_id), check_sensity=response.model_dump())
        return update_document_response

    def upload_minio(self, file, filename, chatbot_code):
        today_str = datetime.today().strftime('%Y/%m/%d')
        path = filename
        media_type, _ = guess_type(filename)
        saved_file = File(filename=filename, path=path, bucket=self.bucket, media_type=media_type)
        return saved_file
