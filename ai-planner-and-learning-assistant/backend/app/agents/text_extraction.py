from langchain.agents import Tool, AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from PyPDF2 import PdfReader
from datetime import datetime
import re

class TextExtractorAgent:
    def __init__(self, llm_service):
        self.llm_service = llm_service
        
    def extract_from_pdf(self, pdf_file):
        # Extract text from PDF
        reader = PdfReader(pdf_file)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
        
        # Use LLM to extract deadlines
        prompt = f"""
        Extract all deadlines, due dates, and important dates from the following text. extract text that resembles, due in 2 weeks, 
        final submission date is, date date, deadline, topic, title, chapter, syllabus.

        Return as dictionary array with format: [{{"assignent name": "Assignment 1", "assignment deadline": "2024-03-15", "subject": "Math"}}]
        
        Text: {text[:3000]}  # Limit context
        """
        
        result = self.llm_service.chat([
            {"role": "user", "content": prompt}
        ])
        
        # Parse and return deadlines
        return result