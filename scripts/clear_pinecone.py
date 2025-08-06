import os
from dotenv import load_dotenv
from pinecone import Pinecone

load_dotenv()

api_key = os.getenv("PINECONE_API_KEY")
index_name = os.getenv("PINECONE_INDEX_NAME", "financial-rag-index")

if not api_key:
    raise ValueError("PINECONE_API_KEY not set in environment.")

pc = Pinecone(api_key=api_key)
index = pc.Index(index_name)

print(f"Clearing all vectors from Pinecone index: {index_name}")
index.delete(delete_all=True)
print("All vectors deleted. Pinecone index is now empty.") 