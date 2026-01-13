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
    user_email: str
    subject_name: str
    subject_code: str = None
    difficulty_rating: Optional[int] = 3
    priority: Optional[int] = 3
    colour: Optional[str] = "#3B82F6"

class ChatQuery(BaseModel):
    user_subject_id: str
    question: str