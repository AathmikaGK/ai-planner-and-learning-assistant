from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores.supabase import SupabaseVectorStore
from supabase import Client
from app.services.database import supabase
import os

class RAGService:
    def __init__(self):
        self.supabase: Client = supabase
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
    
    async def process_and_store_material(self, material_id: str, text: str, metadata: dict):
        """Split text into chunks and store embeddings"""
        try:
            # Split text into chunks
            chunks = self.text_splitter.split_text(text)
            
            # Create documents with metadata
            documents = []
            for i, chunk in enumerate(chunks):
                doc_metadata = {
                    **metadata,
                    "material_id": str(material_id),
                    "chunk_index": i
                }
                documents.append({
                    "content": chunk,
                    "metadata": doc_metadata
                })
            
            # Generate embeddings and store
            for doc in documents:
                embedding = self.embeddings.embed_query(doc["content"])
                
                # Insert into material_embeddings table
                self.supabase.table("material_embeddings").insert({
                    "material_id": material_id,
                    "content": doc["content"],
                    "embedding": embedding,
                    "metadata": doc["metadata"]
                }).execute()
            
            return {"status": "success", "chunks_processed": len(chunks)}
        
        except Exception as e:
            raise Exception(f"RAG processing failed: {str(e)}")
    
    async def similarity_search(self, query: str, user_subject_id: str, top_k: int = 5):
        """Search for similar content"""
        try:
            # Generate query embedding
            query_embedding = self.embeddings.embed_query(query)
            
            # Perform similarity search using pgvector
            response = self.supabase.rpc(
                'match_materials',
                {
                    'query_embedding': query_embedding,
                    'match_threshold': 0.7,
                    'match_count': top_k,
                    'user_subject_filter': user_subject_id
                }
            ).execute()
            
            return response.data
        
        except Exception as e:
            raise Exception(f"Similarity search failed: {str(e)}")

rag_service = RAGService()