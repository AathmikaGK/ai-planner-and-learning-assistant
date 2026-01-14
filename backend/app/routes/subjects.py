from fastapi import APIRouter, HTTPException
from app.services.database import supabase
from pydantic import BaseModel
from datetime import datetime
from app.models.schemas import UserSubjectCreate

router = APIRouter(prefix="/subjects", tags=["Subjects"])

class SubjectCreate(BaseModel):
    user_email: str
    subject_name: str
    subject_code: str = None

@router.post("/")
async def create_subject(subject: SubjectCreate):
    """Create a new subject"""
    try:
        # First create subject
        subject_data = {
            "subject_name": subject.subject_name,
            "subject_code": subject.subject_code,
            "created_at": datetime.now().isoformat() 
        }
        subject_result = supabase.table("subjects").insert(subject_data).execute()
        
        if not subject_result.data: 
            raise HTTPException(status_code=500, detail="Failed to create subject")
        
        subject_id = subject_result.data[0]["subject_id"]
        
        # Then link to user
        user_subject_data = {
            "user_email": subject.user_email,
            "subject_id": subject_id,
            "created_at": datetime.now().isoformat() 
        }
        user_subject = supabase.table("user_subjects").insert(user_subject_data).execute()
        
        return {
            "subject_id": subject_id,
            "user_subject_id": user_subject.data[0]["user_subject_id"],
            "subject_name": subject.subject_name
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{user_email}")
async def get_user_subjects(user_email: str):
    """Get all subjects for a user"""
    try:
        result = supabase.table("user_subjects").select(
            "*, subjects(*)"
        ).eq("user_email", user_email).execute()
        
        return {"subjects": result.data if result.data else []}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

