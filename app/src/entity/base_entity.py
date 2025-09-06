from datetime import datetime

from pydantic import BaseModel, Field


class BaseEntity(BaseModel):
    is_active: int = 1
    updated_by: str = ''
    created_by: str = ''
    created_date: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H-%M-%S"))
    updated_date: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H-%M-%S"))

