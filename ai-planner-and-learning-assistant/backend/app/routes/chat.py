from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.rag_service import rag_service
from app.models.schemas import ChatQuery

router = APIRouter(prefix="/chat", tags=["Chat"])

@router.post("/ask")
async def ask_question(query: ChatQuery):
    """Ask a question about uploaded materials"""
    try:
        answer = await rag_service.query(
            user_subject_id=query.user_subject_id,
            question=query.question
        )
        return {"answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
