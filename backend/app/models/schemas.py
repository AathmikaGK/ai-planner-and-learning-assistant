#pydantic models - that follows a set of rules
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime, date
from uuid import UUID

class MaterialUploadResponse(BaseModel):
    material_id: UUID
    file_name: str
    storage_url: str
    processing_status: str
    message: str
    extracted_tasks: Optional[int] = 0  # Number of tasks extracted from document

class ExtractedDeadline(BaseModel):
    """Deadline extracted by AI from document"""
    title: str
    description: Optional[str] = None
    deadline: Optional[date] = None
    confidence: float = Field(ge=0.0, le=1.0, default=1.0)
    source_text: Optional[str] = None  # Original text snippet

class TaskCreate(BaseModel):
    """Create a new task"""
    user_email: str
    title: str
    description: Optional[str] = None
    due_date: Optional[date] = None
    user_subject_id: Optional[str] = None
    material_id: Optional[str] = None
    manual_priority: int = Field(ge=1, le=5, default=3)
    deadline_confidence: float = Field(ge=0.0, le=1.0, default=1.0)
    deadline_source: str = "manual"  # 'manual', 'extracted', 'inferred'
    extracted_text_snippet: Optional[str] = None

class TaskUpdate(BaseModel):
    """Update an existing task"""
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[date] = None
    manual_priority: Optional[int] = Field(ge=1, le=5, default=None)
    status: Optional[str] = None  # 'pending', 'in_progress', 'completed'
    user_subject_id: Optional[str] = None

class TaskResponse(BaseModel):
    """Task response with calculated fields"""
    id: UUID
    user_email: Optional[str] = None
    user_subject_id: Optional[UUID] = None
    material_id: Optional[UUID] = None
    title: str
    description: Optional[str] = None
    due_date: Optional[date] = None
    deadline_confidence: Optional[float] = 1.0
    deadline_source: Optional[str] = "manual"
    manual_priority: Optional[int] = 3
    calculated_priority: Optional[float] = 50.0
    status: Optional[str] = "pending"
    extracted_text_snippet: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    # Joined fields
    subject_name: Optional[str] = None
    subject_code: Optional[str] = None
    subject_difficulty: Optional[int] = None
    subject_colour: Optional[str] = None
    source_file: Optional[str] = None
    blocks_count: Optional[int] = 0
    depends_on_count: Optional[int] = 0
    dependency_ids: Optional[List[UUID]] = None

class TaskDependencyCreate(BaseModel):
    """Create task dependency"""
    task_id: str
    depends_on_task_id: str

class DeadlineExtractionResult(BaseModel):
    """Result of AI deadline extraction"""
    tasks_found: int
    tasks: List[ExtractedDeadline]
    processing_time_ms: int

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
    user_email: str
    question: str
    user_subject_id: str 
    conversation_id: Optional[str] = None

class ChatMessageSave(BaseModel):
    """Save a chat query/response to database"""
    conversation_id: str
    user_email: str
    question: Optional[str] = None
    response: Optional[str] = None
    message_type: str  # 'user' or 'assistant'

class ChatMessageResponse(BaseModel):
    """Chat message from database"""
    id: UUID
    conversation_id: UUID
    user_email: str
    question: Optional[str] = None
    response: Optional[str] = None
    message_type: str
    created_at: datetime