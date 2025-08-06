# app/models/schemas.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

class DocumentType(str, Enum):
    PDF = "pdf"
    EXCEL = "excel"
    WORD = "word"
    TEXT = "text"

class Currency(str, Enum):
    USD = "USD"
    INR = "INR"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"
    CAD = "CAD"

class CompanyInfo(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None

class FinancialMetric(BaseModel):
    metric_name: str
    value: float
    currency: Currency
    year: int
    period: str = "annual"  # annual, quarterly, monthly

class DocumentMetadata(BaseModel):
    document_id: str
    filename: str
    document_type: DocumentType
    upload_timestamp: datetime
    company_names: Optional[List[str]] = None  # NEW: list of all companies found
    financial_years: List[int] = []
    metrics_extracted: List[str] = []
    file_size: int
    processed: bool = False

class TextChunk(BaseModel):
    chunk_id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None
    source_document: str
    page_number: Optional[int] = None
    chunk_index: int

class QueryRequest(BaseModel):
    query: str
    filters: Optional[Dict[str, Any]] = None
    max_results: int = Field(default=5, ge=1, le=20)
    include_metadata: bool = True
    # Conversation History Fields
    user_id: Optional[str] = None
    session_id: Optional[str] = None

class RetrievedDocument(BaseModel):
    content: str
    metadata: Dict[str, Any]
    similarity_score: float
    source: str

class QueryResponse(BaseModel):
    answer: str
    sources: List[RetrievedDocument]
    confidence_score: float
    processing_time: float
    query_id: str
    # Conversation History Fields
    session_id: Optional[str] = None
    turn_number: Optional[int] = None

class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    status: str
    message: str
    metadata: Optional[DocumentMetadata] = None

class HealthCheck(BaseModel):
    status: str
    timestamp: datetime
    version: str
    services: Dict[str, str]

# --- New Financial Analytics Models ---
class Financials(BaseModel):
    """Represents a single row in a financial table, e.g., 'Revenue'."""
    metric: str = Field(..., example="Revenue")
    values: Dict[int, float] = Field(..., example={2024: 1742.8, 2023: 1485.2, 2022: 1250.5})

class CompanyFinancials(BaseModel):
    """Holds all extracted financial data for a single company from a document."""
    company_name: str
    industry: Optional[str] = "Unknown"
    currency: Optional[str] = Field(None, example="USD")
    financials: List[Financials] = []

class DocumentFinancialData(BaseModel):
    """Top-level model to be stored for each document, containing all parsed financial data."""
    document_id: str
    filename: str
    companies: List[CompanyFinancials] = []

class ProfitLossStatement(BaseModel):
    company_name: str
    currency: Currency
    year: int
    revenue: float
    cost_of_goods_sold: float
    gross_profit: float
    gross_profit_margin: float
    operating_expenses: Dict[str, float]
    total_operating_expenses: float
    ebitda: float
    ebitda_margin: float
    depreciation_amortization: float
    ebit: float
    interest_income: float
    interest_expense: float
    net_interest: float
    profit_before_tax: float
    income_tax: float
    net_income: float
    net_profit_margin: float

class CompanyComparison(BaseModel):
    companies: List[str]
    metric: str
    values: Optional[Dict[str, float]] = None
    currencies: Optional[Dict[str, str]] = None
    year: Optional[int] = None

class TrendAnalysis(BaseModel):
    company_name: str
    metric: str
    years: List[int]
    values: List[float]
    currency: Currency
    growth_rate: float
    trend_direction: str  # "increasing", "decreasing", "stable"

# --- Conversation History Models ---
class ConversationTurn(BaseModel):
    """Represents a single turn in a conversation (user query + LLM response)"""
    query: str
    response: str
    timestamp: datetime
    query_id: str
    confidence_score: float
    processing_time: float
    # Optional fields for future charting features
    document_refs: Optional[List[str]] = None  # Referenced document IDs
    extracted_data: Optional[Dict[str, Any]] = None  # Structured data for charting
    financial_data: Optional[List[CompanyFinancials]] = None  # Financial data used in response

class ConversationHistory(BaseModel):
    """Represents a complete conversation session"""
    user_id: str
    session_id: str
    turns: List[ConversationTurn] = []
    created_at: datetime
    updated_at: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class ConversationHistoryRequest(BaseModel):
    """Request model for fetching conversation history"""
    user_id: str
    session_id: str
    max_turns: Optional[int] = Field(default=10, ge=1, le=50)

class ConversationHistoryResponse(BaseModel):
    """Response model for conversation history"""
    user_id: str
    session_id: str
    turns: List[ConversationTurn]
    total_turns: int
    created_at: datetime
    updated_at: datetime

class DeleteConversationRequest(BaseModel):
    """Request model for deleting conversation history"""
    user_id: str
    session_id: str

class DeleteConversationResponse(BaseModel):
    """Response model for conversation deletion"""
    user_id: str
    session_id: str
    deleted: bool
    message: str

class DocumentDeleteResponse(BaseModel):
    """Response model for document deletion"""
    message: str
    deletion_results: Dict[str, bool]