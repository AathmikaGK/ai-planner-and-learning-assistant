from fastapi import APIRouter, HTTPException
from app.services.database import supabase
from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional
from app.models.schemas import UserSubjectCreate

router = APIRouter(prefix="/subjects", tags=["Subjects"])

class SubjectCreate(BaseModel):
    user_email: str
    subject_name: str
    subject_code: Optional[str] = None
    difficulty_rating: Optional[int] = 3
    priority: Optional[int] = 3
    deadline: Optional[str] = None
    colour: Optional[str] = "#3B82F6"

class SubjectUpdate(BaseModel):
    subject_name: Optional[str] = None
    subject_code: Optional[str] = None
    difficulty_rating: Optional[int] = None
    priority: Optional[int] = None
    deadline: Optional[str] = None
    colour: Optional[str] = None

@router.post("/")
async def create_subject(subject: SubjectCreate):
    """Create a new subject"""
    try:
        # Ensure user exists (auto-create if not)
        existing_user = supabase.table("users").select("user_email").eq("user_email", subject.user_email).execute()
        if not existing_user.data:
            supabase.table("users").insert({"user_email": subject.user_email}).execute()

        # Create subject
        subject_data = {
            "subject_name": subject.subject_name,
            "subject_code": subject.subject_code,
        }
        subject_result = supabase.table("subjects").insert(subject_data).execute()

        if not subject_result.data:
            raise HTTPException(status_code=500, detail="Failed to create subject")

        subject_id = subject_result.data[0]["subject_id"]

        # Link to user with additional fields
        user_subject_data = {
            "user_email": subject.user_email,
            "subject_id": subject_id,
            "difficulty_rating": subject.difficulty_rating,
            "priority": subject.priority,
            "deadline": subject.deadline,
            "colour": subject.colour,
        }
        user_subject = supabase.table("user_subjects").insert(user_subject_data).execute()

        return {
            "subject_id": subject_id,
            "user_subject_id": user_subject.data[0]["user_subject_id"],
            "subject_name": subject.subject_name
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error creating subject: {e}")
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


@router.put("/user-subject/{user_subject_id}")
async def update_subject(user_subject_id: str, update: SubjectUpdate):
    """Update a user's subject settings"""
    try:
        if update.subject_name is not None or update.subject_code is not None:
            # Need to update the subjects table
            user_subject = supabase.table("user_subjects").select("subject_id").eq(
                "user_subject_id", user_subject_id
            ).execute()

            if not user_subject.data:
                raise HTTPException(status_code=404, detail="User subject not found")

            subject_id = user_subject.data[0]["subject_id"]
            subject_update = {}
            if update.subject_name is not None:
                subject_update["subject_name"] = update.subject_name
            if update.subject_code is not None:
                subject_update["subject_code"] = update.subject_code

            if subject_update:
                supabase.table("subjects").update(subject_update).eq(
                    "subject_id", subject_id
                ).execute()

        # Update user_subjects table fields
        user_subject_update = {}
        if update.difficulty_rating is not None:
            user_subject_update["difficulty_rating"] = update.difficulty_rating
        if update.priority is not None:
            user_subject_update["priority"] = update.priority
        if update.deadline is not None:
            user_subject_update["deadline"] = update.deadline
        if update.colour is not None:
            user_subject_update["colour"] = update.colour

        if user_subject_update:
            supabase.table("user_subjects").update(user_subject_update).eq(
                "user_subject_id", user_subject_id
            ).execute()

        return {"message": "Subject updated successfully"}

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error updating subject: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/user-subject/{user_subject_id}")
async def delete_subject(user_subject_id: str):
    """Delete a user's subject and associated data"""
    try:
        # Get the subject info first
        user_subject = supabase.table("user_subjects").select("subject_id").eq(
            "user_subject_id", user_subject_id
        ).execute()

        if not user_subject.data:
            raise HTTPException(status_code=404, detail="User subject not found")

        subject_id = user_subject.data[0]["subject_id"]

        # Delete materials associated with this user_subject
        supabase.table("materials").delete().eq(
            "user_subject_id", user_subject_id
        ).execute()

        # Delete the user_subject link
        supabase.table("user_subjects").delete().eq(
            "user_subject_id", user_subject_id
        ).execute()

        # Check if any other users have this subject
        other_users = supabase.table("user_subjects").select("user_subject_id").eq(
            "subject_id", subject_id
        ).execute()

        # If no other users have this subject, delete the subject itself
        if not other_users.data:
            supabase.table("subjects").delete().eq(
                "subject_id", subject_id
            ).execute()

        return {"message": "Subject deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting subject: {e}")
        raise HTTPException(status_code=500, detail=str(e))

