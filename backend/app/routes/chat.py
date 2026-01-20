from fastapi import APIRouter, HTTPException
from app.tools.chat_RAG_tool import rag_service
from app.models.schemas import ChatQuery, ChatMessageSave
from app.services.database import supabase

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

@router.get("/history")
async def get_history(user_email: str, conversation_id: str):
    """Fetch chat history for a specific conversation"""
    try:
        history = supabase.table("chat_queries").select(
            "id, conversation_id, user_email, question, response, message_type, created_at"
        ).eq(
            "user_email", user_email
        ).eq(
            "conversation_id", conversation_id
        ).order("created_at").execute()
        
        return history.data if history.data else []

    except Exception as e:
        print(f"Chat history error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/save")
async def save_message(data: ChatMessageSave):
    """Save a chat message (question or response) to database"""
    try:
        insert_data = {
            "conversation_id": data.conversation_id,
            "user_email": data.user_email,
            "message_type": data.message_type
        }
        
        # Add question or response based on message_type
        if data.message_type == "user":
            insert_data["question"] = data.question
        else:
            insert_data["response"] = data.response
        
        result = supabase.table("chat_queries").insert(insert_data).execute()
        
        return {"status": "saved", "id": result.data[0]["id"] if result.data else None}

    except Exception as e:
        print(f"Save message error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))