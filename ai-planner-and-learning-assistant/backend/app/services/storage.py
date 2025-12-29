#file upload
import os
from supabase import Client
from app.services.database import supabase
from fastapi import UploadFile
import uuid
from datetime import datetime

class StorageService:
    def __init__(self):
        self.supabase: Client = supabase
        self.bucket_name = "study-materials"  # Create this bucket in Supabase
    
    async def upload_file(self, file: UploadFile, user_email: str, subject_id: str) -> dict:
        """Upload file to Supabase storage"""
        try:
            # Generate unique filename
            file_extension = file.filename.split('.')[-1]
            unique_filename = f"{user_email}/{subject_id}/{uuid.uuid4()}.{file_extension}"
            
            # Read file content
            content = await file.read()
            
            # Upload to Supabase storage
            response = self.supabase.storage.from_(self.bucket_name).upload(
                path=unique_filename,
                file=content,
                file_options={
                    "content-type": file.content_type,
                    "upsert": "false"
                }
            )
            
            # Get public URL
            public_url = self.supabase.storage.from_(self.bucket_name).get_public_url(unique_filename)
            
            return {
                "storage_path": unique_filename,
                "public_url": public_url,
                "file_size": len(content),
                "content_type": file.content_type
            }
        
        except Exception as e:
            raise Exception(f"File upload failed: {str(e)}")
    
    async def delete_file(self, storage_path: str) -> bool:
        """Delete file from storage"""
        try:
            self.supabase.storage.from_(self.bucket_name).remove([storage_path])
            return True
        except Exception as e:
            print(f"Delete failed: {str(e)}")
            return False

storage_service = StorageService()