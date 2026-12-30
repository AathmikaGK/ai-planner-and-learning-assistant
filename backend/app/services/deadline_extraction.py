"""
Deadline Extraction Service
Uses AI to extract deadlines and tasks from uploaded documents
"""
import asyncio
import json
import time
import re
from datetime import datetime, date
from typing import List, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from app.models.schemas import ExtractedDeadline, DeadlineExtractionResult
import os
from dotenv import load_dotenv

load_dotenv()

EXTRACTION_PROMPT = """You are an expert at extracting deadlines, due dates, and tasks from academic documents.

Analyze the following document text and extract ALL time-sensitive items including:
- Assignment due dates
- Exam dates
- Quiz deadlines
- Project submissions
- Reading assignments with dates
- Any other deadlines mentioned

For each deadline found, provide:
1. title: A brief, clear title for the task (max 100 chars)
2. description: Additional context if available (optional)
3. deadline: The date in YYYY-MM-DD format. If only month/day given, assume current/next year. If relative (e.g., "next week"), calculate from today ({today}).
4. confidence: How confident you are in this extraction (0.0-1.0):
   - 1.0: Explicit date clearly stated (e.g., "Due: March 15, 2025")
   - 0.8: Date mentioned but needs interpretation (e.g., "due next Friday")
   - 0.6: Inferred from context (e.g., "midterm exam" in a fall semester doc)
   - 0.4: Uncertain but likely (e.g., "around week 5")
5. source_text: The exact text snippet where you found this (max 200 chars)

IMPORTANT RULES:
- Only extract items that have some time component (deadline, due date, scheduled date)
- Do NOT extract general topics or concepts without dates
- If a date is ambiguous, make your best guess and lower the confidence score
- Return ONLY valid JSON array, no other text

Current date for reference: {today}

Document text:
---
{document_text}
---

Return a JSON array of extracted deadlines. Example format:
[
  {{
    "title": "Chapter 5 Homework",
    "description": "Complete exercises 5.1-5.10",
    "deadline": "2025-02-15",
    "confidence": 0.9,
    "source_text": "Homework for Chapter 5 is due February 15th"
  }}
]

If no deadlines are found, return an empty array: []

JSON Output:"""


class DeadlineExtractionService:
    def __init__(self):
        api_key = os.getenv("GOOGLE_API_KEY")
        # Without a key, extraction is skipped and no tasks are created.
        self.llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            google_api_key=api_key,
            temperature=0.1  # Low temperature for consistent extraction
        ) if api_key else None

    async def extract_deadlines(
        self,
        document_text: str,
        max_text_length: int = 15000
    ) -> DeadlineExtractionResult:
        """
        Extract deadlines from document text using AI

        Args:
            document_text: The extracted text from the document
            max_text_length: Maximum text length to process (to manage token limits)

        Returns:
            DeadlineExtractionResult with extracted tasks
        """
        start_time = time.time()

        # Truncate if too long
        if len(document_text) > max_text_length:
            document_text = document_text[:max_text_length] + "\n...[truncated]"

        # Skip if there is no model or the document is too short
        if self.llm is None or len(document_text.strip()) < 50:
            return DeadlineExtractionResult(
                tasks_found=0,
                tasks=[],
                processing_time_ms=int((time.time() - start_time) * 1000)
            )

        try:
            # Format prompt with current date
            today = date.today().isoformat()
            prompt = EXTRACTION_PROMPT.format(
                today=today,
                document_text=document_text
            )

            # Call LLM
            response = await asyncio.to_thread(self.llm.invoke, prompt)
            response_text = response.content.strip()

            # Parse JSON response
            tasks = self._parse_response(response_text)

            processing_time = int((time.time() - start_time) * 1000)

            return DeadlineExtractionResult(
                tasks_found=len(tasks),
                tasks=tasks,
                processing_time_ms=processing_time
            )

        except Exception as e:
            print(f"Deadline extraction error: {e}")
            return DeadlineExtractionResult(
                tasks_found=0,
                tasks=[],
                processing_time_ms=int((time.time() - start_time) * 1000)
            )

    def _parse_response(self, response_text: str) -> List[ExtractedDeadline]:
        """Parse LLM response into ExtractedDeadline objects"""
        tasks = []

        try:
            # Try to extract JSON from response
            # Handle cases where LLM adds extra text
            json_match = re.search(r'\[[\s\S]*\]', response_text)
            if json_match:
                json_str = json_match.group()
                data = json.loads(json_str)

                for item in data:
                    try:
                        # Parse date
                        deadline_date = None
                        if item.get('deadline'):
                            try:
                                deadline_date = datetime.strptime(
                                    item['deadline'], '%Y-%m-%d'
                                ).date()
                            except ValueError:
                                # Try other formats
                                for fmt in ['%m/%d/%Y', '%d/%m/%Y', '%B %d, %Y']:
                                    try:
                                        deadline_date = datetime.strptime(
                                            item['deadline'], fmt
                                        ).date()
                                        break
                                    except ValueError:
                                        continue

                        task = ExtractedDeadline(
                            title=item.get('title', 'Untitled Task')[:100],
                            description=item.get('description'),
                            deadline=deadline_date,
                            confidence=float(item.get('confidence', 0.5)),
                            source_text=item.get('source_text', '')[:200]
                        )
                        tasks.append(task)

                    except Exception as e:
                        print(f"Error parsing task item: {e}")
                        continue

        except json.JSONDecodeError as e:
            print(f"JSON parse error: {e}")
            print(f"Response was: {response_text[:500]}")

        return tasks

    async def create_tasks_from_extraction(
        self,
        supabase,
        extraction_result: DeadlineExtractionResult,
        user_email: str,
        user_subject_id: str,
        material_id: str
    ) -> List[dict]:
        """
        Create tasks in database from extraction result

        Returns:
            List of created task records
        """
        created_tasks = []

        for extracted in extraction_result.tasks:
            try:
                task_data = {
                    "user_email": user_email,
                    "user_subject_id": user_subject_id,
                    "material_id": material_id,
                    "title": extracted.title,
                    "description": extracted.description,
                    "due_date": extracted.deadline.isoformat() if extracted.deadline else None,
                    "deadline_confidence": extracted.confidence,
                    "deadline_source": "extracted",
                    "extracted_text_snippet": extracted.source_text,
                    "manual_priority": 3,  # Default, will be recalculated by trigger
                    "status": "pending"
                }

                result = supabase.table("tasks").insert(task_data).execute()

                if result.data:
                    created_tasks.append(result.data[0])

            except Exception as e:
                print(f"Error creating task: {e}")
                continue

        return created_tasks


# Singleton instance
deadline_service = DeadlineExtractionService()
