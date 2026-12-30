from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from app.services.database import supabase
from app.services.storage import storage_service
from app.tools.chat_RAG_tool import rag_service
from app.services.deadline_extraction import deadline_service
from app.utils.text_extraction import extract_text
from app.models.schemas import MaterialUploadResponse
import asyncio
import uuid

router = APIRouter(prefix="/upload", tags=["Upload"])

@router.post("/material", response_model=MaterialUploadResponse)
async def upload_material(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user_email: str = Form(...),
    subject_id: str = Form(...),
    topic_id: str = Form(None)
):
    """
    Upload study material (PDF, TXT,DOCX etc.)
    - Uploads file to Supabase storage
    - Extracts text content
    - Processes with RAG in background
    """
    
    # Validate file type
    allowed_types = ["application/pdf", "text/plain", "application/vnd.openxmlformats-officedocument.wordprocessingml.document" ]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"File type {file.content_type} not supported"
        )
    
    try:
        # 1. Check if user_subject exists
        user_subject = supabase.table("user_subjects").select("*").eq(
            "user_email", user_email
        ).eq("subject_id", subject_id).execute()
        
        if not user_subject.data:
            raise HTTPException(status_code=404, detail="User subject not found")
        
        user_subject_id = user_subject.data[0]["user_subject_id"]
        
        # 2. Upload file to storage
        storage_result = await storage_service.upload_file(file, user_email, subject_id)

        # 3. Extract text 
        await file.seek(0)
        extracted_text = await extract_text(file)
        
        # 4. Create material record
        material_data = {
            "user_subject_id": user_subject_id,
            "topic_id": topic_id,
            "storage_url": storage_result["public_url"],
            "file_name": file.filename,
            "file_type": file.content_type,
            "file_size": storage_result["file_size"],
            "processing_status": "processing",
            "extracted_text": extracted_text[:5000],  # Store preview
            "metadata": {
                "storage_path": storage_result["storage_path"],
                "original_filename": file.filename
            }
        }
        
        material = supabase.table("materials").insert(material_data).execute()
        material_id = material.data[0]["material_id"]
        
        # 5. Process with RAG and deadline extraction in background
        background_tasks.add_task(
            process_material_background,
            material_id,
            extracted_text,
            {
                "user_subject_id": user_subject_id,
                "user_email": user_email,
                "file_name": file.filename,
                "file_type": file.content_type
            }
        )

        return MaterialUploadResponse(
            material_id=material_id,
            file_name=file.filename,
            storage_url=storage_result["public_url"],
            processing_status="processing",
            message="File uploaded successfully. Processing in background.",
            extracted_tasks=0  # Will be updated after background processing
        )

    except HTTPException:
        raise
    except Exception as e:
        error_msg = str(e)
        # Parse database errors for user-friendly messages
        if "value too long" in error_msg or "character varying" in error_msg:
            raise HTTPException(status_code=400, detail="Filename is too long (max 50 characters)")
        print(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=error_msg)


class MaterialDeleted(Exception):
    """The user deleted the material while it was being processed."""


def update_material(material_id: str, changes: dict, status: str = "processing"):
    """Set the status and add to the metadata, keeping what is already there (e.g. storage_path)"""
    found = supabase.table("materials").select("*").eq("material_id", material_id).execute().data
    if not found:
        raise MaterialDeleted()
    supabase.table("materials").update({
        "processing_status": status,
        "metadata": {**(found[0].get("metadata") or {}), **changes}
    }).eq("material_id", material_id).execute()


async def process_material_background(material_id: str, text: str, metadata: dict):
    """Background task to process material with RAG and extract deadlines"""
    tasks_created = 0

    async def report_progress(done: int, total: int):
        await asyncio.to_thread(
            update_material, material_id, {"chunks_indexed": done, "chunks_total": total}
        )

    try:
        # 1. Process with RAG (embeddings)
        await asyncio.to_thread(update_material, material_id, metadata)
        await rag_service.process_and_store_material(material_id, text, metadata, report_progress)

        # 2. Extract deadlines from document
        try:
            extraction_result = await deadline_service.extract_deadlines(text)

            if extraction_result.tasks_found > 0:
                # Create tasks from extracted deadlines
                created_tasks = await deadline_service.create_tasks_from_extraction(
                    supabase,
                    extraction_result,
                    user_email=metadata.get("user_email"),
                    user_subject_id=metadata.get("user_subject_id"),
                    material_id=material_id
                )
                tasks_created = len(created_tasks)
                print(f"Created {tasks_created} tasks from document: {metadata.get('file_name')}")

        except Exception as e:
            # Don't fail the whole upload if deadline extraction fails
            print(f"Deadline extraction failed (non-critical): {e}")

        # Update processing status with task count
        await asyncio.to_thread(
            update_material, material_id, {"tasks_extracted": tasks_created}, "processed"
        )

    except MaterialDeleted:
        print(f"Material {material_id} was deleted while processing")
    except Exception as e:
        # Update to failed status
        print(f"Background processing failed: {e}")
        try:
            await asyncio.to_thread(update_material, material_id, {"error": str(e)}, "failed")
        except MaterialDeleted:
            pass


@router.get("/materials/{user_subject_id}")
async def get_materials(user_subject_id: str):
    """Get all materials for a subject"""
    try:
        materials = supabase.table("materials").select("*").eq(
            "user_subject_id", user_subject_id
        ).order("upload_date", desc=True).execute()

        return {"materials": materials.data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/materials/{material_id}")
async def delete_material(material_id: str):
    """Delete a material and its associated data"""
    try:
        # Get material to find storage path
        material = supabase.table("materials").select("*").eq(
            "material_id", material_id
        ).execute()

        if not material.data:
            raise HTTPException(status_code=404, detail="Material not found")

        storage_path = material.data[0].get("metadata", {}).get("storage_path")

        # Delete from storage if path exists
        if storage_path:
            await storage_service.delete_file(storage_path)

        # Delete embeddings for this material
        supabase.table("material_embeddings").delete().eq(
            "metadata->>material_id", material_id
        ).execute()

        # Delete material record
        supabase.table("materials").delete().eq(
            "material_id", material_id
        ).execute()

        return {"message": "Material deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))