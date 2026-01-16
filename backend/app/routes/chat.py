from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.tools.chat_RAG_tool import rag_service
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
        print(f"Chat error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
