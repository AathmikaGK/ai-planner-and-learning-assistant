from langchain_community.vectorstores import SupabaseVectorStore
from langchain_community.embeddings import HuggingFaceEmbeddings
from supabase import create_client
import os

class VectorService:
    def __init__(self):
        self.supabase_client = create_client(
            os.getenv("SUPABASE_URL"),
            os.getenv("SUPABASE_KEY")
        )
        self.embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2"  # Lightweight & free
        )
        self.vector_store = SupabaseVectorStore(
            client=self.supabase_client,
            embedding=self.embeddings,
            table_name="documents"
        )
    
    def add_documents(self, texts, metadatas):
        return self.vector_store.add_texts(texts, metadatas)
    
    def similarity_search(self, query, k=4):
        return self.vector_store.similarity_search(query, k=k)