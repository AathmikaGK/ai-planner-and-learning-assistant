from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores.supabase import SupabaseVectorStore
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain.tools import tool
from supabase import Client
from app.services.database import supabase, IS_LOCAL
from app.services.embedding_batches import IndexingError, embed_in_batches
import asyncio
import os

class Embeddings768(GoogleGenerativeAIEmbeddings):
    """The database column holds 768 numbers; the model returns 3072 by default."""

    def embed_documents(self, texts, **kwargs):
        kwargs.setdefault("output_dimensionality", 768)
        return super().embed_documents(texts, **kwargs)

    def embed_query(self, text, **kwargs):
        kwargs.setdefault("output_dimensionality", 768)
        return super().embed_query(text, **kwargs)


class RAGService:
    def __init__(self):
        self.supabase: Client = supabase
        api_key = os.getenv("GOOGLE_API_KEY")
        self.embeddings = None
        self.llm = None
        if api_key or not IS_LOCAL:
            self.embeddings = Embeddings768(
                model="models/gemini-embedding-001",
                google_api_key=api_key
            )
            self.llm = ChatGoogleGenerativeAI(
                model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                temperature=0.7,
                google_api_key=api_key
            )
        self.vector_store = None
        if not IS_LOCAL:
            self.vector_store = SupabaseVectorStore(
                client=self.supabase,
                embedding=self.embeddings,
                table_name="material_embeddings",
                query_name="match_materials"
            )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
    
    async def process_and_store_material(self, material_id: str, text: str, metadata: dict, on_progress=None):
        """Split text into chunks and store embeddings once all of them are ready"""
        try:
            # Split text into chunks
            chunks = self.text_splitter.split_text(text)
            
            # Create langchain documents
            documents = []
            for i, chunk in enumerate(chunks):
                doc_metadata = {
                    **metadata,
                    "material_id": str(material_id),
                    "chunk_index": i
                }
                documents.append(Document(
                    page_content=chunk,
                    metadata=doc_metadata
                ))
            if self.embeddings:
                if on_progress:
                    await on_progress(0, len(chunks))
                vectors = await embed_in_batches(self.embeddings.embed_documents, chunks, on_progress)
            else:
                vectors = [None] * len(chunks)

            if IS_LOCAL:
                await asyncio.to_thread(self.supabase.add_chunks, documents, vectors)
            elif documents:
                await asyncio.to_thread(self.vector_store.add_vectors, vectors, documents)
            
            return {"status": "success", "chunks_processed": len(chunks)}

        except IndexingError:
            raise
        except Exception as e:
            raise Exception(f"RAG processing failed: {str(e)}")
            
    def retrieval_tool(self, user_subject_id: str):
        """Create a retrieval tool for this subject"""
        
        @tool(response_format="content_and_artifact")
        def retrieve_study_materials(query: str):
            """Retrieve relevant study materials to answer questions."""
            # Use LangChain's similarity_search with metadata filter
            retrieved_docs = self.vector_store.similarity_search(
                query,
                k=5,
                filter={"user_subject_id": user_subject_id}
            )
            
            # Format for display
            serialized = "\n\n".join(
                f"Source: {doc.metadata.get('title', 'Unknown')}\n"
                f"Content: {doc.page_content}"
                for doc in retrieved_docs
            )
            
            # Return both formatted text AND raw documents
            return serialized, retrieved_docs
        
        return retrieve_study_materials
    
    # not used
    async def similarity_search(self, query: str, user_subject_id: str, top_k: int = 5):
        """Search for similar content"""
        try:
            if IS_LOCAL:
                vector = self.embeddings.embed_query(query) if self.embeddings else None
                found = self.supabase.search_chunks(user_subject_id, query, vector, top_k)
                return found or "I couldn't find relevant information in your materials to answer this question."

            # Generate query embedding
            query_embedding = self.embeddings.embed_query(query)
            
            # Perform similarity search using pgvector
            response = self.supabase.rpc(
                'match_materials',
                {
                    'query_embedding': query_embedding,
                    'match_threshold': 0.3,
                    'match_count': top_k,
                    'user_subject_filter': user_subject_id
                }
            ).execute()
            if not response.data:
                return "I couldn't find relevant information in your materials to answer this question."
            
            return response.data
        except Exception as e:
            raise Exception(f"RAG processing failed: {str(e)}")
        
    async def query(self, user_subject_id: str, question: str) -> str:
        """Queries Gemini flash model with question and context from materials and tasks"""
        try:
            # 1. Get the user's materials for this subject
            materials = supabase.table("materials").select("material_id").eq(
                "user_subject_id", user_subject_id
            ).eq("processing_status", "processed").execute()

            # 2. Get tasks/deadlines for this subject
            tasks_context = await self._get_tasks_context(user_subject_id)

            if not materials.data and not tasks_context:
                return "No materials or tasks found for this subject. Please upload some documents first."

            # 3. Search for similar chunks using pgvector (if materials exist)
            context = ""
            if materials.data:
                chunks = await self.similarity_search(question, user_subject_id, 5)
                if not isinstance(chunks, str):
                    context = "\n\n".join([chunk["chunk_text"] for chunk in chunks])

            # 4. Build combined context with tasks
            full_context = ""
            if context:
                full_context += f"## Study Materials:\n{context}\n\n"
            if tasks_context:
                full_context += f"## Upcoming Tasks & Deadlines:\n{tasks_context}\n\n"

            if not full_context:
                return "I couldn't find relevant information in your materials to answer this question."

            if self.llm is None:
                return f"Add GOOGLE_API_KEY for AI answers. Closest matches from your files:\n\n{full_context}"

            # 5. Create prompt for LLM with task awareness
            prompt = f"""You are a helpful study assistant. Based on the following context from the user's study materials and their tasks/deadlines, answer their question.

{full_context}

Question: {question}

Instructions:
- If the question is about deadlines, due dates, or tasks, prioritize information from the "Upcoming Tasks & Deadlines" section.
- If the question is about study content, prioritize information from the "Study Materials" section.
- Provide a clear, concise answer based on the context above.
- If the context doesn't contain enough information, say so.
- When mentioning deadlines, always include the specific date if available.

Answer:"""

            # 6. Get answer from LLM
            response = self.llm.invoke(prompt)

            return response.content

        except Exception as e:
            raise Exception(f"Query failed: {str(e)}")

    async def _get_tasks_context(self, user_subject_id: str) -> str:
        """Get tasks/deadlines context for the subject"""
        try:
            # Get tasks for this subject, ordered by due date
            tasks = supabase.table("tasks").select(
                "title, description, due_date, status, manual_priority, deadline_confidence, deadline_source, extracted_text_snippet"
            ).eq(
                "user_subject_id", user_subject_id
            ).neq(
                "status", "completed"
            ).order(
                "due_date", desc=False, nullsfirst=False
            ).limit(10).execute()

            if not tasks.data:
                return ""

            # Format tasks into readable context
            task_lines = []
            for task in tasks.data:
                line = f"- {task['title']}"
                if task.get('due_date'):
                    line += f" (Due: {task['due_date']})"
                if task.get('description'):
                    line += f" - {task['description'][:100]}"
                if task.get('deadline_source') == 'extracted' and task.get('deadline_confidence', 1.0) < 0.8:
                    line += f" [AI extracted, {int(task['deadline_confidence'] * 100)}% confidence]"
                task_lines.append(line)

            return "\n".join(task_lines)

        except Exception as e:
            print(f"Error fetching tasks context: {e}")
            return ""

rag_service = RAGService()