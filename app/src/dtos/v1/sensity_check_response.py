from typing import Optional, List

from pydantic import BaseModel


class AccessItem(BaseModel):  # pyright: ignore[reportUndefinedVariable]
    user_id: Optional[str] = ""
    permission: Optional[str] = ""
    granted_by: Optional[str] = ""
    granted_at: Optional[str] = ""

class SensitiveItem(BaseModel):  # pyright: ignore[reportUndefinedVariable]
    data_type: Optional[str] = ""
    data_value: Optional[str] = ""
    category: Optional[str] = ""
    page_number: Optional[int] = 0
    position: Optional[str] = ""
    detected_at: Optional[str] = ""

class OutputResponse(BaseModel):  # pyright: ignore[reportUndefinedVariable]
    _id: Optional[str] = ""
    user_id: Optional[str] = ""
    filename: Optional[str] = ""
    file_path: Optional[str] = ""
    status: Optional[str] = "processing"
    uploaded_at: Optional[str] = ""
    scanned_at: Optional[str] = ""
    note: Optional[str] = ""
    sensitive_data: Optional[List[SensitiveItem]] = []
    statistics: Optional[str] = ""
    access_list: Optional[List[AccessItem]] = []
