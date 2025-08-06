# # app/main.py
# from fastapi import FastAPI, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# from fastapi.middleware.gzip import GZipMiddleware
# from fastapi.responses import JSONResponse
# import logging
# import uvicorn
# import os
# from contextlib import asynccontextmanager

# from app.config import settings
# from app.api.endpoints import router
# from app.services.vector_store import VectorStore
# from app.services.embedding_service import EmbeddingService

# # Configure logging
# logging.basicConfig(
#     level=getattr(logging, settings.log_level.upper()),
#     format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
# )
# logger = logging.getLogger(__name__)

# # Global services
# vector_store = None
# embedding_service = None

# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     """Startup and shutdown events"""
    
#     # Startup
#     logger.info("Starting Financial RAG API...")
    
#     try:
#         # Initialize services
#         global vector_store, embedding_service
#         vector_store = VectorStore()
#         embedding_service = EmbeddingService()
        
#         # Test services
#         await test_services()
        
#         logger.info("All services initialized successfully")
        
#         # Load dummy data if collection is empty
#         await load_dummy_data_if_empty()
        
#     except Exception as e:
#         logger.error(f"Startup failed: {e}")
#         raise
    
#     yield  # Application runs here
    
#     # Shutdown
#     logger.info("Shutting down Financial RAG API...")

# async def test_services():
#     """Test all services during startup"""
    
#     try:
#         # Test embedding service
#         embedding_health = await embedding_service.health_check()
#         logger.info(f"Embedding service: {embedding_health}")
        
#         # Test vector store
#         stats = await vector_store.get_collection_stats()
#         logger.info(f"Vector store stats: {stats}")
        
#     except Exception as e:
#         logger.warning(f"Service test warning: {e}")

# async def load_dummy_data_if_empty():
#     """Load dummy financial data if the vector store is empty"""
    
#     try:
#         stats = await vector_store.get_collection_stats()
        
#         if stats.get("total_chunks", 0) == 0:
#             logger.info("Vector store is empty, loading dummy financial data...")
            
#             # Import dummy data loader
#             from app.utils.dummy_data_loader import load_dummy_financial_data
#             await load_dummy_financial_data(vector_store, embedding_service)
            
#             logger.info("Dummy financial data loaded successfully")
#         else:
#             logger.info(f"Vector store contains {stats.get('total_chunks', 0)} chunks")
            
#     except Exception as e:
#         logger.warning(f"Could not load dummy data: {e}")

# # Create FastAPI app
# app = FastAPI(
#     title="Financial RAG API",
#     description="""
#     A powerful RAG (Retrieval Augmented Generation) API for analyzing financial documents and reports.
    
#     ## Features
#     - Upload and process financial documents (PDF, Excel, Word)
#     - Vector similarity search with ChromaDB
#     - Natural language queries about financial data
#     - Company comparisons and trend analysis
#     - Multi-currency support
    
#     ## Supported Document Types
#     - PDF financial reports
#     - Excel spreadsheets with P&L data
#     - Word documents with financial content
#     - Plain text financial data
    
#     ## Example Queries
#     - "What was TechCorp's revenue in 2024?"
#     - "Compare profit margins between companies"
#     - "Show revenue trends for Bharat Manufacturing"
#     - "Which company has the highest EBITDA?"
#     """,
#     version="1.0.0",
#     docs_url="/docs",
#     redoc_url="/redoc",
#     lifespan=lifespan
# )

# # Add middleware
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],  # Configure appropriately for production
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# app.add_middleware(GZipMiddleware, minimum_size=1000)

# # Include API routes
# app.include_router(router, prefix="/api/v1", tags=["Financial RAG"])

# # Root endpoint
# @app.get("/")
# async def root():
#     """Root endpoint with API information"""
#     return {
#         "message": "Financial RAG API",
#         "version": "1.0.0",
#         "docs": "/docs",
#         "health": "/api/v1/health",
#         "features": [
#             "Document upload and processing",
#             "Vector similarity search",
#             "Natural language financial queries",
#             "Company comparisons",
#             "Trend analysis",
#             "Multi-currency support"
#         ]
#     }

# # Custom exception handlers
# @app.exception_handler(HTTPException)
# async def http_exception_handler(request, exc):
#     """Custom HTTP exception handler"""
#     return JSONResponse(
#         status_code=exc.status_code,
#         content={
#             "error": exc.detail,
#             "status_code": exc.status_code,
#             "timestamp": str(datetime.now())
#         }
#     )

# @app.exception_handler(Exception)
# async def general_exception_handler(request, exc):
#     """General exception handler"""
#     logger.error(f"Unhandled exception: {exc}")
#     return JSONResponse(
#         status_code=500,
#         content={
#             "error": "Internal server error",
#             "detail": str(exc) if settings.log_level.upper() == "DEBUG" else "An unexpected error occurred",
#             "status_code": 500,
#             "timestamp": str(datetime.now())
#         }
#     )

# # Add request logging middleware
# @app.middleware("http")
# async def log_requests(request, call_next):
#     """Log all requests"""
#     import time
#     start_time = time.time()
    
#     response = await call_next(request)
    
#     process_time = time.time() - start_time
#     logger.info(
#         f"{request.method} {request.url.path} - "
#         f"Status: {response.status_code} - "
#         f"Time: {process_time:.4f}s"
#     )
    
#     return response

# if __name__ == "__main__":
#     # Create necessary directories
#     os.makedirs(settings.chroma_persist_directory, exist_ok=True)
#     os.makedirs("data/documents", exist_ok=True)
    
#     # Run the application
#     uvicorn.run(
#         "app.main:app",
#         host=settings.host,
#         port=settings.port,
#         reload=True,
#         log_level=settings.log_level.lower()
#     )

# # app/utils/dummy_data_loader.py
# from typing import List
# import logging
# from datetime import datetime

# from app.models.schemas import TextChunk, CompanyInfo, Currency
# from app.services.vector_store import VectorStore
# from app.services.embedding_service import EmbeddingService

# logger = logging.getLogger(__name__)

# async def load_dummy_financial_data(vector_store: VectorStore, embedding_service: EmbeddingService):
#     """Load dummy financial data for testing and demonstration"""
    
#     dummy_financial_chunks = [
#         # TechCorp Solutions (USD)
#         TextChunk(
#             chunk_id="techcorp_2024_revenue",
#             content="TechCorp Solutions reported total revenue of $1,742.8 million in 2024, representing a 17.3% increase from the previous year's $1,485.2 million. The company operates in the software and technology sector with strong profit margins.",
#             metadata={
#                 "company_name": "TechCorp Solutions",
#                 "industry": "Technology",
#                 "currency": "USD",
#                 "financial_years": [2024, 2023],
#                 "document_type": "annual_report",
#                 "contains_financial_data": True
#             },
#             source_document="techcorp_annual_report_2024",
#             chunk_index=0
#         ),
        
#         TextChunk(
#             chunk_id="techcorp_2024_profit",
#             content="TechCorp Solutions achieved net income of $313.6 million in 2024, maintaining an 18% net profit margin. EBITDA reached $522.8 million with a 30% EBITDA margin, demonstrating operational efficiency.",
#             metadata={
#                 "company_name": "TechCorp Solutions",
#                 "industry": "Technology",
#                 "currency": "USD",
#                 "financial_years": [2024],
#                 "document_type": "annual_report",
#                 "contains_financial_data": True
#             },
#             source_document="techcorp_annual_report_2024",
#             chunk_index=1
#         ),
        
#         # Bharat Manufacturing (INR)
#         TextChunk(
#             chunk_id="bharat_2024_performance",
#             content="Bharat Manufacturing Ltd recorded revenue of ₹3,425 crores in 2024, up from ₹2,890 crores in 2023, showing strong growth of 18.5%. The company operates in the manufacturing sector with consistent profitability.",
#             metadata={
#                 "company_name": "Bharat Manufacturing",
#                 "industry": "Manufacturing",
#                 "currency": "INR",
#                 "financial_years": [2024, 2023],
#                 "document_type": "annual_report",
#                 "contains_financial_data": True
#             },
#             source_document="bharat_manufacturing_2024",
#             chunk_index=0
#         ),
        
#         TextChunk(
#             chunk_id="bharat_2024_margins",
#             content="Bharat Manufacturing reported net income of ₹359.6 crores in 2024 with a net profit margin of 10.5%. The company maintained a gross profit margin of 30% and EBITDA margin of 20%.",
#             metadata={
#                 "company_name": "Bharat Manufacturing",
#                 "industry": "Manufacturing",
#                 "currency": "INR",
#                 "financial_years": [2024],
#                 "document_type": "annual_report",
#                 "contains_financial_data": True
#             },
#             source_document="bharat_manufacturing_2024",
#             chunk_index=1
#         ),
        
#         # EuroTech GmbH (EUR)
#         TextChunk(
#             chunk_id="eurotech_2024_results",
#             content="EuroTech GmbH generated revenue of €1,282.3 million in 2024, compared to €1,068.6 million in 2023. The automotive technology company faces margin pressure due to high R&D investments.",
#             metadata={
#                 "company_name": "EuroTech GmbH",
#                 "industry": "Automotive Technology",
#                 "currency": "EUR",
#                 "financial_years": [2024, 2023],
#                 "document_type": "annual_report",
#                 "contains_financial_data": True
#             },
#             source_document="eurotech_annual_2024",
#             chunk_index=0
#         ),
        
#         # London Financial Services (GBP)
#         TextChunk(
#             chunk_id="london_financial_2024",
#             content="London Financial Services PLC achieved outstanding performance in 2024 with revenue of £817.6 million and net income of £189.7 million, representing a 23.2% net profit margin, the highest among financial service companies.",
#             metadata={
#                 "company_name": "London Financial Services",
#                 "industry": "Financial Services",
#                 "currency": "GBP",
#                 "financial_years": [2024],
#                 "document_type": "annual_report",
#                 "contains_financial_data": True
#             },
#             source_document="london_financial_2024",
#             chunk_index=0
#         ),
        
#         # Sakura Electronics (JPY)
#         TextChunk(
#             chunk_id="sakura_2024_challenges",
#             content="Sakura Electronics KK faced challenges in 2024 with revenue of ¥574.6 billion but reported a net loss of ¥46.0 billion, representing a -8.0% net profit margin due to intense competition in consumer electronics.",
#             metadata={
#                 "company_name": "Sakura Electronics",
#                 "industry": "Consumer Electronics",
#                 "currency": "JPY",
#                 "financial_years": [2024],
#                 "document_type": "annual_report",
#                 "contains_financial_data": True
#             },
#             source_document="sakura_electronics_2024",
#             chunk_index=0
#         ),
        
#         # Maple Resources (CAD)
#         TextChunk(
#             chunk_id="maple_2024_steady",
#             content="Maple Resources Inc demonstrated steady performance in 2024 with revenue of CAD $1,481.2 million and net income of CAD $55.6 million. The natural resources company maintained a 3.8% net profit margin.",
#             metadata={
#                 "company_name": "Maple Resources",
#                 "industry": "Natural Resources",
#                 "currency": "CAD",
#                 "financial_years": [2024],
#                 "document_type": "annual_report",
#                 "contains_financial_data": True
#             },
#             source_document="maple_resources_2024",
#             chunk_index=0
#         ),
        
#         # Comparative analysis chunks
#         TextChunk(
#             chunk_id="industry_comparison",
#             content="Industry analysis shows that technology companies like TechCorp Solutions maintain the highest profit margins at 18%, while manufacturing companies like Bharat Manufacturing operate at 10.5% margins. Financial services companies such as London Financial Services lead with 23.2% margins.",
#             metadata={
#                 "company_name": "Multiple",
#                 "industry": "Cross-Industry",
#                 "currency": "Multiple",
#                 "financial_years": [2024],
#                 "document_type": "industry_analysis",
#                 "contains_financial_data": True
#             },
#             source_document="industry_analysis_2024",
#             chunk_index=0
#         ),
        
#         # Historical trends
#         TextChunk(
#             chunk_id="techcorp_historical",
#             content="TechCorp Solutions has shown consistent growth over three years: 2022 revenue $1,250.5M, 2023 revenue $1,485.2M, 2024 revenue $1,742.8M, demonstrating a compound annual growth rate of approximately 18%.",
#             metadata={
#                 "company_name": "TechCorp Solutions",
#                 "industry": "Technology",
#                 "currency": "USD",
#                 "financial_years": [2022, 2023, 2024],
#                 "document_type": "trend_analysis",
#                 "contains_financial_data": True
#             },
#             source_document="techcorp_trend_analysis",
#             chunk_index=0
#         )
#     ]
    
#     try:
#         # Add chunks to vector store
#         success = await vector_store.add_chunks(dummy_financial_chunks, use_openai_embeddings=True)
        
#         if success:
#             logger.info(f"Successfully loaded {len(dummy_financial_chunks)} dummy financial data chunks")
#         else:
#             logger.error("Failed to load dummy financial data")
            
#     except Exception as e:
#         logger.error(f"Error loading dummy data: {e}")
#         raise

# app/main.py - Updated for Pinecone integration
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
import logging
import uvicorn
import os
from contextlib import asynccontextmanager
from datetime import datetime

from app.config import settings
from app.api.endpoints import router
from app.services.vector_store import VectorStore
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LLMService

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global services
vector_store = None
embedding_service = None
llm_service = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events with Pinecone initialization"""
    
    # Startup
    logger.info("🚀 Starting Financial RAG API with Pinecone...")
    
    try:
        # Verify configuration
        await verify_configuration()
        
        # Initialize services
        global vector_store, embedding_service, llm_service
        
        logger.info("📦 Initializing embedding service...")
        embedding_service = EmbeddingService()
        
        logger.info("🔗 Initializing Pinecone vector store...")
        vector_store = VectorStore()
        
        logger.info("🤖 Initializing LLM service...")
        llm_service = LLMService()
        
        # Test services
        await test_services()
        
        logger.info("✅ All services initialized successfully")
        
        # Load dummy data if Pinecone index is empty
        # await load_dummy_data_if_empty() # Commented out to keep Pinecone empty
        
        logger.info("🎉 Financial RAG API is ready!")
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}")
        raise
    
    yield  # Application runs here
    
    # Shutdown
    logger.info("🛑 Shutting down Financial RAG API...")

async def verify_configuration():
    """Verify that all required configuration is present"""
    
    logger.info("🔍 Verifying configuration...")
    
    # Check Pinecone configuration
    if not settings.has_pinecone_config:
        missing_vars = []
        if not settings.pinecone_api_key:
            missing_vars.append("PINECONE_API_KEY")
        if not settings.pinecone_environment:
            missing_vars.append("PINECONE_ENVIRONMENT")
        if not settings.pinecone_index_name:
            missing_vars.append("PINECONE_INDEX_NAME")
        
        raise ValueError(
            f"❌ Missing required Pinecone configuration: {', '.join(missing_vars)}. "
            "Please check your .env file or environment variables."
        )
    
    # Check LLM configuration
    if not settings.has_azure_openai_config and not settings.has_openai_config:
        logger.warning("⚠️ No LLM configuration found. The system will work with limited functionality.")
    
    logger.info(f"✅ Configuration verified - Pinecone: {settings.pinecone_index_name}")

async def test_services():
    """Test all services during startup"""
    
    try:
        logger.info("🧪 Testing services...")
        
        # Test embedding service
        test_embedding = await embedding_service.generate_embedding("test")
        if test_embedding and len(test_embedding) > 0:
            logger.info(f"✅ Embedding service working - dimension: {len(test_embedding)}")
        else:
            logger.warning("⚠️ Embedding service may have issues")
        
        # Test Pinecone connection
        health = vector_store.health_check()
        if health.get("pinecone_connected"):
            logger.info(f"✅ Pinecone connected - vectors: {health.get('vector_count', 0)}")
        else:
            logger.error(f"❌ Pinecone connection failed: {health.get('error', 'Unknown error')}")
            raise Exception("Pinecone connection failed")
        
        # Test LLM service
        llm_health = await llm_service.health_check()
        if llm_health.get("llm_available") and llm_health.get("llm_test_successful"):
            logger.info("✅ LLM service available")
        else:
            logger.warning("⚠️ LLM service not available - using fallback responses")
        
    except Exception as e:
        logger.warning(f"⚠️ Service test warning: {e}")

# async def load_dummy_data_if_empty():
#     """Load dummy financial data if Pinecone index is empty"""
    
#     try:
#         logger.info("📊 Checking Pinecone index content...")
#         stats = await vector_store.get_collection_stats()
#         vector_count = stats.get("total_chunks", 0)
        
#         if vector_count == 0:
#             logger.info("📄 Pinecone index is empty, loading dummy financial data...")
            
#             # Import and load dummy data
#             from app.utils.dummy_data_loader import load_dummy_financial_data, verify_pinecone_data
            
#             # await load_dummy_financial_data(vector_store, embedding_service) # Commented out to keep Pinecone empty
            
#             # Verify the data was loaded correctly
#             await verify_pinecone_data(vector_store)
            
#             # Get updated stats
#             updated_stats = await vector_store.get_collection_stats()
#             logger.info(f"✅ Dummy data loaded - {updated_stats.get('total_chunks', 0)} chunks in Pinecone")
#             logger.info(f"📊 Companies available: {updated_stats.get('companies', [])}")
            
#         else:
#             logger.info(f"📈 Pinecone index contains {vector_count} chunks")
#             companies = stats.get("companies", [])
#             if companies:
#                 logger.info(f"🏢 Companies in index: {', '.join(companies[:5])}{'...' if len(companies) > 5 else ''}")
            
#     except Exception as e:
#         logger.warning(f"⚠️ Could not load/verify dummy data: {e}")

# Create FastAPI app
app = FastAPI(
    title="Financial RAG API with Pinecone",
    description="""
    A powerful RAG (Retrieval Augmented Generation) API for analyzing financial documents and reports.
    
    ## 🔧 Technology Stack
    - **Vector Database**: Pinecone for scalable vector storage
    - **Embeddings**: FastEmbed (BAAI/bge-small-en-v1.5) for high-quality embeddings
    - **LLM**: Azure OpenAI GPT-4 for intelligent responses
    - **Document Processing**: Multi-format support (PDF, Excel, Word, Text)
    
    ## 📊 Features
    - Upload and process financial documents
    - Vector similarity search with Pinecone
    - Natural language queries about financial data
    - Company comparisons and trend analysis
    - Multi-currency support (USD, EUR, GBP, INR, JPY, CAD)
    - Real-time chat with document data
    
    ## 📄 Supported Document Types
    - PDF financial reports and statements
    - Excel spreadsheets with P&L data
    - Word documents with financial content
    - Plain text financial data
    
    ## 💬 Example Queries
    - "What was TechCorp's revenue in 2024?"
    - "Compare profit margins between TechCorp and Bharat Manufacturing"
    - "Show revenue trends for TechCorp over the last 3 years"
    - "Which company has the highest EBITDA margin?"
    - "Analyze the financial performance of companies in the technology sector"
    
    ## 🔗 API Endpoints
    - `/api/v1/query` - Ask questions about financial data
    - `/api/v1/documents/upload` - Upload financial documents
    - `/api/v1/companies` - List available companies
    - `/api/v1/health` - System health check
    """,
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)

# Include API routes
app.include_router(router, prefix="/api/v1", tags=["Financial RAG"])

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Financial RAG API with Pinecone",
        "version": "2.0.0",
        "technology_stack": {
            "vector_database": "Pinecone",
            "embeddings": "FastEmbed (BAAI/bge-small-en-v1.5)",
            "llm": "Azure OpenAI GPT-4",
            "framework": "FastAPI"
        },
        "docs": "/docs",
        "health": "/api/v1/health",
        "features": [
            "Document upload and processing",
            "Pinecone vector similarity search",
            "Natural language financial queries",
            "Company comparisons and analysis",
            "Trend analysis and forecasting",
            "Multi-currency support",
            "Real-time chat with documents"
        ],
        "status": "ready" if vector_store and embedding_service else "initializing"
    }

# System info endpoint
@app.get("/system")
async def system_info():
    """Get system information and configuration"""
    
    config_info = {
        "pinecone_config": {
            "index_name": settings.pinecone_index_name,
            "dimension": settings.pinecone_dimension,
            "environment": settings.pinecone_environment,
            "configured": settings.has_pinecone_config
        },
        "embedding_config": {
            "provider": settings.embedding_provider,
            "model": settings.fastembed_model,
            "max_length": settings.fastembed_max_length,
            "batch_size": settings.fastembed_batch_size
        },
        "llm_config": {
            "azure_configured": settings.has_azure_openai_config,
            "openai_configured": settings.has_openai_config,
            "use_azure": settings.use_azure_openai
        }
    }
    
    if vector_store:
        try:
            stats = await vector_store.get_collection_stats()
            config_info["pinecone_stats"] = stats
        except:
            config_info["pinecone_stats"] = {"error": "Could not retrieve stats"}
    
    return config_info

# Custom exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.now().isoformat(),
            "type": "http_error"
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.log_level.upper() == "DEBUG" else "An unexpected error occurred",
            "status_code": 500,
            "timestamp": datetime.now().isoformat(),
            "type": "internal_error"
        }
    )

# Add request logging middleware
@app.middleware("http")
async def log_requests(request, call_next):
    """Log all requests with timing"""
    import time
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    
    # Log with emoji for better visibility
    status_emoji = "✅" if response.status_code < 400 else "❌"
    logger.info(
        f"{status_emoji} {request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time:.4f}s"
    )
    
    return response

if __name__ == "__main__":
    # Create necessary directories
    os.makedirs("data/documents", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    
    logger.info("🚀 Starting Financial RAG API server...")
    logger.info(f"📊 Pinecone Index: {settings.pinecone_index_name}")
    logger.info(f"🤖 Embedding Model: {settings.fastembed_model}")
    
    # Run the application
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        log_level=settings.log_level.lower()
    )