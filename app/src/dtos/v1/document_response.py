from typing import Optional

from pydantic import BaseModel

from app.src.dtos.v1.sensity_check_response import OutputResponse
from app.src.entity.v1.document_entity import File


class DocumentUploadResponse(BaseModel):
    id: Optional[str] = None
    check_sensity: Optional[OutputResponse] = None

class DocumentUpdateResponse(BaseModel):
    id: Optional[str] = None
    check_sensity: Optional[OutputResponse] = None

class DocumentDeleteResponse(BaseModel):
    id: Optional[str] = None

class GetDocumentResponse(BaseModel):
    content: Optional[str] = None
    file: Optional[File] = None
    business_code: Optional[str] = None
    document_code: Optional[str] = None
    id: Optional[str] = None
    check_sensity: Optional[OutputResponse] = None
