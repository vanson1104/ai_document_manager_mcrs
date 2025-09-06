from typing import Optional, List

from pydantic import BaseModel

from app.src.dtos.v1.sensity_check_response import AccessItem, SensitiveItem, OutputResponse
from app.src.entity.base_entity import BaseEntity


class File(BaseModel):
    filename: Optional[str] = ''
    path: Optional[str] = ''
    bucket: Optional[str] = 'ai-chatbot'
    media_type: Optional[str] = ''

class Doc(BaseModel):
    id: Optional[str]

class SensityCheck(BaseModel):
    _id: Optional[str] = ""
    user_id: Optional[str] = ""
    filename: Optional[str] = ""
    file_path: Optional[str] = ""
    status: Optional[str] = "processing"
    uploaded_at: Optional[str] = ""
    scanned_at: Optional[str] = ""
    note: Optional[str] = ""
    sensitive_data: Optional[List[SensitiveItem]] = []
    access_list: Optional[List[AccessItem]] = []

class DocumentEntity(BaseEntity):
    content: Optional[str] = None
    file: Optional[File] = None
    business_code: Optional[str] = None
    document_code: Optional[str] = None
    id: Optional[str] = None
    check_sensity: Optional[OutputResponse] = None


class ChunkEntity(BaseEntity):
    content: Optional[str] = None
    file: Optional[Doc] = None
    parent_id: Optional[str] = None
    metadata: Optional[dict] = None
    chatbot_code: str

