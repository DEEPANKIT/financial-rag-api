# tests/conftest.py
import pytest
import asyncio
import os
import tempfile
from fastapi.testclient import TestClient
from unittest.mock import Mock, AsyncMock

from app.main import app
from app.config import settings
from app.services.vector_store import VectorStore
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LLMService

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def client():
    """Create test client for FastAPI app"""
    with TestClient(app) as test_client:
        yield test_client

@pytest.fixture
def temp_chroma_dir():
    """Create temporary directory for ChromaDB during tests"""
    with tempfile.TemporaryDirectory() as temp_dir:
        original_dir = settings.chroma_persist_directory
        settings.chroma_persist_directory = temp_dir
        yield temp_dir
        settings.chroma_persist_directory = original_dir

@pytest.fixture
async def mock_vector_store():
    """Mock vector store for testing"""
    mock_store = Mock(spec=VectorStore)
    mock_store.add_chunks = AsyncMock(return_value=True)
    mock_store.search_similar = AsyncMock(return_value=[])
    mock_store.get_collection_stats = AsyncMock(return_value={"total_chunks": 0})
    return mock_store

@pytest.fixture
async def mock_embedding_service():
    """Mock embedding service for testing"""
    mock_service = Mock(spec=EmbeddingService)
    mock_service.generate_embedding = AsyncMock(return_value=[0.1] * 384)
    mock_service.generate_embeddings = AsyncMock(return_value=[[0.1] * 384])
    return mock_service

@pytest.fixture
async def mock_llm_service():
    """Mock LLM service for testing"""
    mock_service = Mock(spec=LLMService)
    mock_service.generate_response = AsyncMock(return_value={
        "answer": "Test response",
        "sources": [],
        "confidence_score": 0.8,
        "processing_time": 0.1,
        "query_id": "test_123"
    })
    return mock_service

# tests/test_document_processor.py
import pytest
import asyncio
from io import BytesIO

from app.services.document_processor import DocumentProcessor
from app.models.schemas import DocumentType

class TestDocumentProcessor:
    
    @pytest.fixture
    def processor(self):
        return DocumentProcessor()
    
    def test_get_document_type(self, processor):
        """Test document type detection"""
        assert processor._get_document_type('.pdf') == DocumentType.PDF
        assert processor._get_document_type('.docx') == DocumentType.WORD
        assert processor._get_document_type('.xlsx') == DocumentType.EXCEL
        assert processor._get_document_type('.txt') == DocumentType.TEXT
    
    @pytest.mark.asyncio
    async def test_extract_text_from_text_file(self, processor):
        """Test text extraction from plain text"""
        content = b"This is a test financial document with revenue data."
        result = await processor._extract_text(content, DocumentType.TEXT)
        assert "financial document" in result
        assert "revenue data" in result
    
    def test_extract_company_info(self, processor):
        """Test company information extraction"""
        text = """
        TechCorp Solutions Inc. Annual Report 2024
        Revenue: $1,742.8 million USD
        Industry: Software Technology
        """
        company_info = processor._extract_company_info(text)
        
        assert company_info is not None
        assert "TechCorp" in company_info.name
        assert company_info.currency.value == "USD"
    
    def test_extract_years(self, processor):
        """Test financial year extraction"""
        text = "Financial data for 2022, 2023, and 2024 shows growth."
        years = processor._extract_years(text)
        assert 2022 in years
        assert 2023 in years
        assert 2024 in years
    
    def test_extract_financial_metrics(self, processor):
        """Test financial metrics extraction"""
        text = "The company reported revenue of $100M with 15% profit margin and strong EBITDA."
        metrics = processor._extract_financial_metrics(text)
        assert "revenue" in metrics
        assert "profit" in metrics
        assert "margin" in metrics
        assert "ebitda" in metrics
    
    @pytest.mark.asyncio
    async def test_create_text_chunks(self, processor):
        """Test text chunking functionality"""
        
        # Create mock metadata
        from app.models.schemas import DocumentMetadata, CompanyInfo, Currency
        metadata = DocumentMetadata(
            document_id="test_doc",
            filename="test.txt",
            document_type=DocumentType.TEXT,
            upload_timestamp=None,
            company_info=CompanyInfo(
                name="Test Corp",
                industry="Technology",
                currency=Currency.USD,
                country="USA"
            ),
            financial_years=[2024],
            metrics_extracted=["revenue"],
            file_size=1000,
            processed=False
        )
        
        text = "This is a long financial document. " * 100  # Create long text
        chunks = await processor._create_text_chunks(text, "test_doc", metadata)
        
        assert len(chunks) > 0
        assert all(chunk.source_document == "test_doc" for chunk in chunks)
        assert all(chunk.metadata["company_name"] == "Test Corp" for chunk in chunks)

# tests/test_embedding_service.py
import pytest
from unittest.mock import AsyncMock, patch

from app.services.embedding_service import EmbeddingService

class TestEmbeddingService:
    
    @pytest.fixture
    def embedding_service(self):
        return EmbeddingService()
    
    @pytest.mark.asyncio
    async def test_generate_local_embeddings(self, embedding_service):
        """Test local embedding generation"""
        texts = ["This is a test financial document", "Revenue increased by 20%"]
        
        with patch.object(embedding_service, 'sentence_transformer') as mock_transformer:
            mock_transformer.encode.return_value = [[0.1] * 384, [0.2] * 384]
            
            embeddings = await embedding_service._generate_local_embeddings(texts)
            
            assert len(embeddings) == 2
            assert len(embeddings[0]) == 384
            assert isinstance(embeddings[0][0], float)
    
    def test_compute_similarity(self, embedding_service):
        """Test similarity computation"""
        embedding1 = [1.0, 0.0, 0.0]
        embedding2 = [1.0, 0.0, 0.0]
        embedding3 = [0.0, 1.0, 0.0]
        
        # Identical embeddings should have similarity 1.0
        similarity1 = embedding_service.compute_similarity(embedding1, embedding2)
        assert abs(similarity1 - 1.0) < 0.001
        
        # Orthogonal embeddings should have similarity 0.0
        similarity2 = embedding_service.compute_similarity(embedding1, embedding3)
        assert abs(similarity2 - 0.0) < 0.001
    
    @pytest.mark.asyncio
    async def test_find_similar_embeddings(self, embedding_service):
        """Test finding similar embeddings"""
        query_embedding = [1.0, 0.0, 0.0]
        candidate_embeddings = [
            [1.0, 0.0, 0.0],  # Same as query
            [0.8, 0.2, 0.0],  # Similar to query
            [0.0, 1.0, 0.0],  # Different from query
        ]
        
        similar = await embedding_service.find_similar_embeddings(
            query_embedding, candidate_embeddings, top_k=2
        )
        
        assert len(similar) == 2
        assert similar[0][0] == 0  # First candidate (identical)
        assert similar[0][1] > similar[1][1]  # Higher similarity first

# tests/test_vector_store.py
import pytest
from unittest.mock import Mock, AsyncMock, patch

from app.services.vector_store import VectorStore
from app.models.schemas import TextChunk, RetrievedDocument

class TestVectorStore:
    
    @pytest.fixture
    async def vector_store(self, temp_chroma_dir):
        """Create vector store with temporary directory"""
        with patch('app.services.vector_store.settings.chroma_persist_directory', temp_chroma_dir):
            store = VectorStore()
            yield store
    
    @pytest.mark.asyncio
    async def test_add_chunks(self, vector_store):
        """Test adding chunks to vector store"""
        
        # Create test chunks
        chunks = [
            TextChunk(
                chunk_id="test_1",
                content="Test financial content with revenue data",
                metadata={
                    "company_name": "Test Corp",
                    "industry": "Technology",
                    "currency": "USD"
                },
                embedding=[0.1] * 384,
                source_document="test_doc",
                chunk_index=0
            )
        ]
        
        # Mock embedding service
        with patch.object(vector_store, 'embedding_service') as mock_embedding:
            mock_embedding.generate_embedding = AsyncMock(return_value=[0.1] * 384)
            
            result = await vector_store.add_chunks(chunks, use_openai_embeddings=False)
            assert result is True
    
    @pytest.mark.asyncio
    async def test_search_similar(self, vector_store):
        """Test similarity search"""
        
        # Add test data first
        chunks = [
            TextChunk(
                chunk_id="test_search",
                content="Financial performance and revenue growth",
                metadata={"company_name": "Search Corp"},
                embedding=[0.1] * 384,
                source_document="search_doc",
                chunk_index=0
            )
        ]
        
        with patch.object(vector_store, 'embedding_service') as mock_embedding:
            mock_embedding.generate_embedding = AsyncMock(return_value=[0.1] * 384)
            
            await vector_store.add_chunks(chunks, use_openai_embeddings=False)
            
            # Test search
            results = await vector_store.search_similar(
                "revenue growth", max_results=5
            )
            
            assert isinstance(results, list)
            # Results might be empty due to mocking, but should not error

# tests/test_api_endpoints.py
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
import json

class TestAPIEndpoints:
    
    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "Financial RAG API" in data["message"]
        assert "version" in data
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        with patch('app.api.endpoints.embedding_service.health_check') as mock_embedding_health, \
             patch('app.api.endpoints.llm_service.health_check') as mock_llm_health, \
             patch('app.api.endpoints.vector_store.get_collection_stats') as mock_vector_stats:
            
            mock_embedding_health.return_value = {"status": "healthy"}
            mock_llm_health.return_value = {"status": "healthy"}
            mock_vector_stats.return_value = {"total_chunks": 0}
            
            response = client.get("/api/v1/health")
            assert response.status_code == 200
            data = response.json()
            assert "status" in data
    
    def test_query_endpoint_empty_query(self, client):
        """Test query endpoint with empty query"""
        response = client.post("/api/v1/query", json={"query": ""})
        assert response.status_code == 400
    
    def test_query_endpoint_valid(self, client):
        """Test query endpoint with valid query"""
        with patch('app.api.endpoints.vector_store.hybrid_search') as mock_search, \
             patch('app.api.endpoints.llm_service.generate_response') as mock_generate:
            
            mock_search.return_value = []
            mock_generate.return_value = {
                "answer": "Test response",
                "sources": [],
                "confidence_score": 0.8,
                "processing_time": 0.1,
                "query_id": "test_123"
            }
            
            response = client.post("/api/v1/query", json={
                "query": "What is the revenue of TechCorp?",
                "max_results": 5
            })
            
            assert response.status_code == 200
            data = response.json()
            assert "answer" in data
            assert "sources" in data
    
    def test_upload_endpoint_no_file(self, client):
        """Test upload endpoint without file"""
        response = client.post("/api/v1/documents/upload")
        assert response.status_code == 422  # Validation error
    
    def test_upload_endpoint_invalid_file_type(self, client):
        """Test upload endpoint with invalid file type"""
        files = {"file": ("test.xyz", b"test content", "application/xyz")}
        response = client.post("/api/v1/documents/upload", files=files)
        assert response.status_code == 400
    
    def test_companies_list_endpoint(self, client):
        """Test companies list endpoint"""
        with patch('app.api.endpoints.vector_store.get_collection_stats') as mock_stats:
            mock_stats.return_value = {
                "companies": ["TechCorp", "ManufactureCorp"],
                "unique_companies": 2,
                "industries": ["Technology", "Manufacturing"],
                "currencies": ["USD", "INR"]
            }
            
            response = client.get("/api/v1/companies")
            assert response.status_code == 200
            data = response.json()
            assert "companies" in data
            assert len(data["companies"]) == 2

# tests/test_integration.py
import pytest
import asyncio
from unittest.mock import patch

class TestIntegration:
    """Integration tests for the complete RAG pipeline"""
    
    @pytest.mark.asyncio
    async def test_full_query_pipeline(self):
        """Test complete query pipeline from document upload to response"""
        
        from app.services.document_processor import DocumentProcessor
        from app.services.vector_store import VectorStore
        from app.services.llm_service import LLMService
        
        # Mock external services
        with patch('openai.AsyncOpenAI'), \
             patch('chromadb.PersistentClient'), \
             patch('sentence_transformers.SentenceTransformer'):
            
            processor = DocumentProcessor()
            vector_store = VectorStore()
            llm_service = LLMService()
            
            # Test document processing
            test_content = b"TechCorp annual report 2024. Revenue: $1000M. Profit: $200M."
            metadata, chunks = await processor.process_document(test_content, "test.txt")
            
            assert metadata.filename == "test.txt"
            assert len(chunks) > 0
            assert any("revenue" in chunk.content.lower() for chunk in chunks)
    
    @pytest.mark.asyncio
    async def test_error_handling(self):
        """Test error handling in various scenarios"""
        
        from app.services.llm_service import LLMService
        
        llm_service = LLMService()
        
        # Test with invalid query
        with patch.object(llm_service, '_call_openai', side_effect=Exception("API Error")):
            response = await llm_service.generate_response("test query", [])
            
            assert "error" in response.answer.lower()
            assert response.confidence_score == 0.0

# Run tests with: pytest tests/ -v --asyncio-mode=auto