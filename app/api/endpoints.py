# app/api/endpoints.py
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import List, Optional, Dict, Any
import logging
import traceback
import os
from datetime import datetime
import glob
import difflib
import uuid

from app.services.document_processor import DocumentProcessor
from app.services.vector_store import VectorStore
from app.services.llm_service import LLMService
from app.services.embedding_service import EmbeddingService
from app.services.conversation_history import conversation_history_service
from app.services.financial_data_store import financial_data_store_service
from app.models.schemas import (
    QueryRequest, QueryResponse, DocumentUploadResponse,
    HealthCheck, CompanyComparison, TrendAnalysis, DocumentFinancialData, DocumentMetadata,
    CompanyFinancials, Financials, ConversationHistoryRequest, ConversationHistoryResponse,
    DeleteConversationRequest, DeleteConversationResponse, ConversationTurn, DocumentDeleteResponse
)
from app.config import settings

logger = logging.getLogger(__name__)

# --- Legacy In-Memory Store for Financial Data (for backward compatibility) ---
# This will be replaced by the persistent MongoDB store
financial_data_store: Dict[str, DocumentFinancialData] = {}

router = APIRouter()
document_processor = DocumentProcessor()
vector_store = VectorStore()
llm_service = LLMService()
embedding_service = EmbeddingService()

async def get_vector_store():
    return vector_store

def normalize_company_name(name):
    name = name.lower().strip()
    for suffix in [' ltd', ' limited', ' inc', ' corporation', ' corp', ' co', ' plc']:
        if name.endswith(suffix):
            name = name[: -len(suffix)]
    return name.strip()

# --- New Financial Analytics Endpoint ---
@router.get("/analytics/financial_data", response_model=List[DocumentFinancialData])
async def get_all_financial_data():
    """
    Retrieves all structured financial data extracted from uploaded documents.
    This endpoint powers the main analytics dashboard.
    """
    try:
        # Use persistent financial data store
        documents = await financial_data_store_service.get_all_financial_data()
        logger.info(f"[DEBUG] Financial data store contains {len(documents)} documents")
        for doc_data in documents:
            logger.info(f"[DEBUG] Document {doc_data.document_id} ({doc_data.filename}): {len(doc_data.companies)} companies")
            for company in doc_data.companies:
                logger.info(f"[DEBUG]   - Company: '{company.company_name}' with {len(company.financials)} metrics")
        return documents
    except Exception as e:
        logger.error(f"Error retrieving financial data: {e}")
        # Fallback to in-memory store
        logger.info(f"[DEBUG] Financial data store contains {len(financial_data_store)} documents")
        for doc_id, doc_data in financial_data_store.items():
            logger.info(f"[DEBUG] Document {doc_id} ({doc_data.filename}): {len(doc_data.companies)} companies")
            for company in doc_data.companies:
                logger.info(f"[DEBUG]   - Company: '{company.company_name}' with {len(company.financials)} metrics")
        return list(financial_data_store.values())
# --- End of New Endpoint ---

@router.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    use_openai_embeddings: bool = Query(True),
    vs: VectorStore = Depends(get_vector_store)
):
    """
    Upload a document, process it, and store chunks in the vector store.
    """
    try:
        logger.info(f"Uploading file: {file.filename}")
        content = await file.read()

        # Process the document to get metadata and text chunks
        metadata, chunks = await document_processor.process_document(content, file.filename)

        # Store the extracted metadata and chunks
        await vs.add_chunks(chunks, use_openai_embeddings=use_openai_embeddings)

        # --- Real Financial Data Extraction ---
        logger.info(f"[DEBUG] Starting financial data extraction for {file.filename}")
        companies = await document_processor.extract_financial_data_from_pdf(content, file.filename)
        logger.info(f"[DEBUG] Extracted {len(companies)} companies from {file.filename}")
        for i, company in enumerate(companies):
            logger.info(f"[DEBUG]   Company {i+1}: '{company.company_name}' with {len(company.financials)} metrics")
        
        # Store in persistent financial data store
        success = await financial_data_store_service.store_financial_data(
            document_id=metadata.document_id,
            filename=metadata.filename,
            companies=companies if companies else []
        )
        
        if success:
            logger.info(f"[DEBUG] Stored financial data for document {metadata.document_id} in persistent store")
        else:
            logger.warning(f"[DEBUG] Failed to store financial data for document {metadata.document_id} in persistent store")
            # Fallback to in-memory store
            financial_data_store[metadata.document_id] = DocumentFinancialData(
                document_id=metadata.document_id,
                filename=metadata.filename,
                companies=companies if companies else []
            )
            logger.info(f"[DEBUG] Stored financial data for document {metadata.document_id} in memory store")
        
        # --- End of Real Financial Data Extraction ---

        # --- Save uploaded file to /data/uploads/ ---
        uploads_dir = os.path.join("data", "uploads")
        os.makedirs(uploads_dir, exist_ok=True)
        save_filename = f"{metadata.document_id}_{file.filename}"
        save_path = os.path.join(uploads_dir, save_filename)
        try:
            with open(save_path, "wb") as f:
                f.write(content)
            logger.info(f"Saved uploaded file to: {save_path}")
        except Exception as e:
            logger.error(f"Failed to save uploaded file: {e}")

        return DocumentUploadResponse(
            document_id=metadata.document_id,
            filename=metadata.filename,
            status="success",
            message=f"Document uploaded and processed successfully. Extracted {len(companies)} companies.",
            metadata=metadata
        )

    except Exception as e:
        logger.error(f"Error uploading document: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error uploading document: {str(e)}")

@router.delete("/documents/{document_id}", response_model=DocumentDeleteResponse)
async def delete_document(document_id: str, vs: VectorStore = Depends(get_vector_store)):
    """
    Delete a document and its associated data from the vector store, financial data store, and file system.
    """
    try:
        deletion_results = {
            "vector_store": False,
            "financial_data": False,
            "uploaded_file": False
        }
        
        # 1. Delete from vector store (Pinecone)
        logger.info(f"Deleting document {document_id} from vector store...")
        vector_deleted = await vs.delete_document(document_id)
        deletion_results["vector_store"] = vector_deleted
        
        if vector_deleted:
            logger.info(f"✅ Successfully deleted document {document_id} from vector store")
        else:
            logger.warning(f"⚠️ Document {document_id} not found in vector store")
        
        # 2. Remove from persistent financial data store (MongoDB)
        logger.info(f"Deleting financial data for document {document_id}...")
        financial_deleted = await financial_data_store_service.delete_financial_data(document_id)
        deletion_results["financial_data"] = financial_deleted
        
        if financial_deleted:
            logger.info(f"✅ Successfully deleted financial data for document {document_id}")
        else:
            logger.info(f"ℹ️ No financial data found for document {document_id}")
        
        # 3. Remove from in-memory financial data store (fallback)
        if document_id in financial_data_store:
            del financial_data_store[document_id]
            logger.info(f"✅ Removed financial data from memory for document: {document_id}")
        
        # 4. Delete uploaded file from disk
        logger.info(f"Deleting uploaded file for document {document_id}...")
        uploads_dir = os.path.join("data", "uploads")
        file_deleted = False
        
        if os.path.exists(uploads_dir):
            for filename in os.listdir(uploads_dir):
                if filename.startswith(document_id):
                    file_path = os.path.join(uploads_dir, filename)
                    try:
                        os.remove(file_path)
                        logger.info(f"✅ Deleted uploaded file: {file_path}")
                        file_deleted = True
                        deletion_results["uploaded_file"] = True
                        break
                    except Exception as file_error:
                        logger.error(f"❌ Failed to delete file {file_path}: {file_error}")
        else:
            logger.warning(f"⚠️ Uploads directory not found: {uploads_dir}")
        
        # 5. Prepare response message
        if vector_deleted or financial_deleted or file_deleted:
            message_parts = []
            if vector_deleted:
                message_parts.append("vector store")
            if financial_deleted:
                message_parts.append("financial data")
            if file_deleted:
                message_parts.append("uploaded file")
            
            message = f"Document {document_id} deleted successfully from: {', '.join(message_parts)}"
            logger.info(f"🎉 {message}")
            
            return {
                "message": message,
                "deletion_results": deletion_results
            }
        else:
            message = f"Document {document_id} not found in any storage location"
            logger.warning(f"⚠️ {message}")
            
            return {
                "message": message,
                "deletion_results": deletion_results
            }
        
    except Exception as e:
        logger.error(f"❌ Error deleting document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting document: {str(e)}")

@router.get("/documents/list", response_model=List[Dict[str, Any]])
async def list_uploaded_documents(vs: VectorStore = Depends(get_vector_store)):
    """
    List all uploaded documents with their metadata.
    """
    try:
        documents = await vs.get_all_documents_metadata()
        
        # Add financial data information from persistent store
        for doc in documents:
            doc_id = doc.get("document_id")
            if doc_id:
                # Try persistent store first
                financial_data = await financial_data_store_service.get_financial_data(doc_id)
                if financial_data:
                    doc["financial_data"] = {
                        "companies_count": len(financial_data.companies),
                        "companies": [c.company_name for c in financial_data.companies]
                    }
                # Fallback to in-memory store
                elif doc_id in financial_data_store:
                    doc["financial_data"] = {
                        "companies_count": len(financial_data_store[doc_id].companies),
                        "companies": [c.company_name for c in financial_data_store[doc_id].companies]
                    }
        
        return documents
        
    except Exception as e:
        logger.error(f"Error listing documents: {e}")
        raise HTTPException(status_code=500, detail=f"Error listing documents: {str(e)}")

@router.get("/documents/stats", response_model=Dict[str, Any])
async def get_document_stats(vs: VectorStore = Depends(get_vector_store)):
    """
    Get statistics about uploaded documents.
    """
    try:
        stats = await vs.get_collection_stats()
        return stats
    except Exception as e:
        logger.error(f"Error getting document stats: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting document stats: {str(e)}")

@router.get("/documents/yearly_counts", response_model=Dict[str, Any])
async def get_yearly_counts(vs: VectorStore = Depends(get_vector_store)):
    """
    Get document counts by year.
    """
    try:
        stats = await vs.get_collection_stats()
        yearly_counts = stats.get("yearly_counts", {})
        return {"yearly_counts": yearly_counts}
    except Exception as e:
        logger.error(f"Error getting yearly counts: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting yearly counts: {str(e)}")

@router.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest, vs: VectorStore = Depends(get_vector_store)):
    """Query documents using semantic search and generate AI response with conversation history"""
    try:
        # Generate session_id if not provided
        if not request.session_id:
            request.session_id = str(uuid.uuid4())
            logger.info(f"Generated new session_id: {request.session_id}")
        
        # Generate user_id if not provided (for demo purposes)
        if not request.user_id:
            request.user_id = "demo_user"
            logger.info(f"Using demo user_id: {request.user_id}")
        
        # Get conversation history
        conversation_history = None
        if request.user_id and request.session_id:
            conversation_history = await conversation_history_service.get_conversation_history(
                user_id=request.user_id,
                session_id=request.session_id,
                max_turns=settings.max_history_turns
            )
            if conversation_history:
                logger.info(f"Retrieved {len(conversation_history)} turns from conversation history")
        
        # Check if query is about financial data
        financial_keywords = ['financial', 'revenue', 'profit', 'income', 'ebitda', 'margin', 'data', 'table', 'tabular']
        
        query_lower = request.query.lower()
        is_financial_query = any(keyword in query_lower for keyword in financial_keywords)
        
        logger.info(f"Query: '{request.query}' - Is financial query: {is_financial_query}")
        
        # Get text chunks from vector store
        retrieved_docs = await vs.search_similar(
            query=request.query,
            filters=request.filters,
            max_results=request.max_results
        )
        
        logger.info(f"Retrieved {len(retrieved_docs)} text chunks from vector store")
        
        # If it's a financial query, also get structured financial data
        financial_data = None
        logger.info(f"[DEBUG] is_financial_query: {is_financial_query}")
        
        if is_financial_query:
            # Try to get financial data from persistent store
            all_financial_docs = await financial_data_store_service.get_all_financial_data()
            logger.info(f"[DEBUG] Persistent financial data store contains {len(all_financial_docs)} documents")
            
            if all_financial_docs:
                # Extract company name from query dynamically with conversation history context
                query_company = document_processor._extract_company_from_query(request.query, conversation_history)

                # Get all financial data from all documents
                all_financial_data = []
                for doc_data in all_financial_docs:
                    all_financial_data.extend(doc_data.companies)

                # Filter to specific company if mentioned in query (robust fuzzy match)
                if query_company:
                    query_company_norm = normalize_company_name(query_company)
                    logger.info(f"[DEBUG] Looking for company: '{query_company}' (normalized: '{query_company_norm}')")
                    filtered_financial_data = []
                    for company_data in all_financial_data:
                        company_name_norm = normalize_company_name(company_data.company_name)
                        logger.info(f"[DEBUG] Checking company: '{company_data.company_name}' (normalized: '{company_name_norm}')")
                        if (
                            query_company_norm in company_name_norm
                            or company_name_norm in query_company_norm
                            or difflib.SequenceMatcher(None, query_company_norm, company_name_norm).ratio() > 0.85
                        ):
                            filtered_financial_data.append(company_data)
                            logger.info(f"Filtered financial data for company: {company_data.company_name}")
                    if filtered_financial_data:
                        financial_data = filtered_financial_data
                        logger.info(f"Retrieved {len(financial_data)} companies (filtered) from persistent financial data store")
                    else:
                        financial_data = all_financial_data
                        logger.warning(f"No fuzzy company match found for '{query_company}', using all companies")
                else:
                    financial_data = all_financial_data
                    logger.info(f"Retrieved {len(financial_data)} companies from persistent financial data store")

                for company in financial_data:
                    logger.info(f"  - {company.company_name}: {len(company.financials)} metrics")
            else:
                # Fallback to in-memory store
                logger.info(f"[DEBUG] Persistent store empty, checking in-memory store: {len(financial_data_store)} documents")
                if financial_data_store:
                    # Extract company name from query dynamically with conversation history context
                    query_company = document_processor._extract_company_from_query(request.query, conversation_history)

                    # Get all financial data from all documents
                    all_financial_data = []
                    for doc_id, doc_data in financial_data_store.items():
                        all_financial_data.extend(doc_data.companies)

                    # Filter to specific company if mentioned in query (robust fuzzy match)
                    if query_company:
                        query_company_norm = normalize_company_name(query_company)
                        logger.info(f"[DEBUG] Looking for company: '{query_company}' (normalized: '{query_company_norm}')")
                        filtered_financial_data = []
                        for company_data in all_financial_data:
                            company_name_norm = normalize_company_name(company_data.company_name)
                            logger.info(f"[DEBUG] Checking company: '{company_data.company_name}' (normalized: '{company_name_norm}')")
                            if (
                                query_company_norm in company_name_norm
                                or company_name_norm in query_company_norm
                                or difflib.SequenceMatcher(None, query_company_norm, company_name_norm).ratio() > 0.85
                            ):
                                filtered_financial_data.append(company_data)
                                logger.info(f"Filtered financial data for company: {company_data.company_name}")
                        if filtered_financial_data:
                            financial_data = filtered_financial_data
                            logger.info(f"Retrieved {len(financial_data)} companies (filtered) from in-memory financial data store")
                        else:
                            financial_data = all_financial_data
                            logger.warning(f"No fuzzy company match found for '{query_company}', using all companies")
                    else:
                        financial_data = all_financial_data
                        logger.info(f"Retrieved {len(financial_data)} companies from in-memory financial data store")

                    for company in financial_data:
                        logger.info(f"  - {company.company_name}: {len(company.financials)} metrics")
                else:
                    logger.warning(f"[DEBUG] No financial data available in either persistent or in-memory store")
        
        # Generate response with conversation history
        response = await llm_service.generate_response(
            query=request.query,
            retrieved_docs=retrieved_docs,
            filters=request.filters,
            financial_data=financial_data,
            conversation_history=conversation_history
        )
        
        # Add session_id to response
        response.session_id = request.session_id
        
        # Store the conversation turn in history
        if request.user_id and request.session_id:
            turn = ConversationTurn(
                query=request.query,
                response=response.answer,
                timestamp=datetime.utcnow(),
                query_id=response.query_id,
                confidence_score=response.confidence_score,
                processing_time=response.processing_time,
                document_refs=[doc.source for doc in retrieved_docs] if retrieved_docs else None,
                financial_data=financial_data
            )
            
            success = await conversation_history_service.add_turn(
                user_id=request.user_id,
                session_id=request.session_id,
                turn=turn
            )
            
            if success:
                logger.info(f"Stored conversation turn for session: {request.session_id}")
            else:
                logger.warning(f"Failed to store conversation turn for session: {request.session_id}")
        
        return response
        
    except Exception as e:
        logger.error(f"Error in search: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error in search: {str(e)}")

# --- Conversation History Endpoints ---
@router.get("/history/{user_id}/{session_id}", response_model=ConversationHistoryResponse)
async def get_conversation_history(user_id: str, session_id: str, max_turns: int = 10):
    """Get conversation history for a specific user and session"""
    try:
        conversation = await conversation_history_service.get_full_conversation(user_id, session_id)
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Limit turns if requested
        if max_turns and len(conversation.turns) > max_turns:
            conversation.turns = conversation.turns[-max_turns:]
        
        return ConversationHistoryResponse(
            user_id=conversation.user_id,
            session_id=conversation.session_id,
            turns=conversation.turns,
            total_turns=len(conversation.turns),
            created_at=conversation.created_at,
            updated_at=conversation.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving conversation history: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving conversation history: {str(e)}")

@router.delete("/history/{user_id}/{session_id}", response_model=DeleteConversationResponse)
async def delete_conversation(user_id: str, session_id: str):
    """Delete a conversation for a specific user and session"""
    try:
        deleted = await conversation_history_service.delete_conversation(user_id, session_id)
        
        return DeleteConversationResponse(
            user_id=user_id,
            session_id=session_id,
            deleted=deleted,
            message="Conversation deleted successfully" if deleted else "Conversation not found"
        )
        
    except Exception as e:
        logger.error(f"Error deleting conversation: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting conversation: {str(e)}")

@router.get("/history/{user_id}", response_model=List[Dict[str, Any]])
async def list_user_conversations(user_id: str):
    """List all conversations for a user"""
    try:
        conversations = await conversation_history_service.list_user_conversations(user_id)
        return conversations
        
    except Exception as e:
        logger.error(f"Error listing user conversations: {e}")
        raise HTTPException(status_code=500, detail=f"Error listing user conversations: {str(e)}")

# --- End of Conversation History Endpoints ---

@router.get("/companies", response_model=Dict[str, Any])
async def list_companies(vs: VectorStore = Depends(get_vector_store)):
    """List all companies in the database"""
    try:
        stats = await vs.get_collection_stats()
        return {
            "companies": stats.get("companies", []),
            "unique_companies": stats.get("unique_companies", 0)
        }
    except Exception as e:
        logger.error(f"Error listing companies: {e}")
        raise HTTPException(status_code=500, detail=f"Error listing companies: {str(e)}")


@router.get("/companies/{company_name}/summary", response_model=Dict[str, str])
async def get_company_summary(company_name: str, llm: LLMService = Depends(lambda: llm_service)):
    """Generate a financial summary for a specific company"""
    try:
        summary = await llm.generate_financial_summary(company_name)
        return {"company_name": company_name, "summary": summary}
    except Exception as e:
        logger.error(f"Error generating summary: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating summary: {str(e)}")

@router.post("/companies/compare", response_model=Dict[str, str])
async def compare_companies_endpoint(comparison: CompanyComparison, llm: LLMService = Depends(lambda: llm_service)):
    """Compare multiple companies on a specific metric"""
    try:
        result = await llm.compare_companies(comparison.companies, comparison.metric)
        return {"comparison": result}
    except Exception as e:
        logger.error(f"Error comparing companies: {e}")
        raise HTTPException(status_code=500, detail=f"Error comparing companies: {str(e)}")

@router.get("/companies/{company_name}/trends", response_model=Dict[str, str])
async def analyze_company_trends(company_name: str, metric: str, llm: LLMService = Depends(lambda: llm_service)):
    """Analyze trends for a specific company and metric"""
    try:
        result = await llm.analyze_trends(company_name, metric)
        return {"company_name": company_name, "metric": metric, "trend_analysis": result}
    except Exception as e:
        logger.error(f"Error analyzing trends: {e}")
        raise HTTPException(status_code=500, detail=f"Error analyzing trends: {str(e)}")

@router.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint"""
    try:
        # Check vector store health
        vs_health = await vector_store.health_check()
        
        # Check LLM health
        llm_health = await llm_service.health_check()
        
        # Check MongoDB health
        mongodb_health = {
            "available": conversation_history_service.collection is not None,
            "configured": settings.has_mongodb_config
        }
        
        services = {
            "vector_store": "healthy" if vs_health.get("status") == "ok" else "unhealthy",
            "llm": "healthy" if llm_health.get("llm_test_successful", False) else "unhealthy",
            "mongodb": "healthy" if mongodb_health["available"] else "unhealthy"
        }
        
        overall_status = "healthy" if all(status == "healthy" for status in services.values()) else "degraded"
        
        return HealthCheck(
            status=overall_status,
            timestamp=datetime.now(),
            version="1.0.0",
            services=services
        )
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return HealthCheck(
            status="unhealthy",
            timestamp=datetime.now(),
            version="1.0.0",
            services={"error": str(e)}
        )

@router.get("/metrics/financial-keywords", response_model=List[str])
async def get_financial_keywords():
    """Get list of financial keywords used for query classification"""
    return ['financial', 'revenue', 'profit', 'income', 'ebitda', 'margin', 'data', 'table', 'tabular']

@router.get("/config")
async def get_config():
    """Get current configuration (without sensitive data)"""
    return {
        "embedding_provider": settings.embedding_provider,
        "llm_provider": settings.get_llm_config()["provider"],
        "mongodb_configured": settings.has_mongodb_config,
        "max_history_turns": settings.max_history_turns
    }