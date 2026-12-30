import asyncio
from PyPDF2 import PdfReader
from io import BytesIO
from fastapi import UploadFile

def read_pdf(content: bytes) -> str:
    reader = PdfReader(BytesIO(content))
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"
    return text.strip()

async def extract_text_from_pdf(file: UploadFile) -> str:
    """Extract text from PDF file"""
    try:
        content = await file.read()
        # A long PDF takes seconds to read, so it runs in a thread.
        text = await asyncio.to_thread(read_pdf, content)
        
        # Reset file pointer for subsequent operations
        await file.seek(0)
        
        return text
    except Exception as e:
        raise Exception(f"Text extraction failed: {str(e)}")

async def extract_text(file: UploadFile) -> str:
    """Extract text based on file type"""
    if file.content_type == "application/pdf":
        return await extract_text_from_pdf(file)
    elif file.content_type == "text/plain":
        content = await file.read()
        await file.seek(0)
        return content.decode('utf-8')
    else:
        # Add more file type handlers as needed
        return ""

