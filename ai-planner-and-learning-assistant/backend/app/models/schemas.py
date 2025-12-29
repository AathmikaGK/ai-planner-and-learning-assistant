#pydantic models - that follows a set of rules
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from uuid import UUID

class MaterialUploadResponse(BaseModel):
    material_id: UUID
    file_name: str
    storage_url: str
    processing_status: str
    message: str

class MaterialMetadata(BaseModel):
    material_id: UUID
    file_name: str
    file_type: str
    file_size: int
    upload_date: datetime
    processing_status: str
    extracted_text: Optional[str] = None

class UserSubjectCreate(BaseModel):
    subject_name: str
    difficulty_rating: Optional[int] = 3
    priority: Optional[int] = 3
    colour: Optional[str] = "#3B82F6"