import asyncio
import sys
sys.path.append('.')
from app.services.vector_store import VectorStore

async def main():
    vs = VectorStore()
    # Search without filters to see what we have
    docs = await vs.search_similar('financial data', filters=None, max_results=5)
    print('Found documents:')
    for i, doc in enumerate(docs):
        company_name = doc.metadata.get('company_name', 'NONE')
        print(f'{i+1}. Company: "{company_name}"')
        print(f'   Source: {doc.source}')
        print(f'   Content preview: {doc.content[:100]}...')
        print()

asyncio.run(main())
