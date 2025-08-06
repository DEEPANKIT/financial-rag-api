# app/services/financial_data_store.py
import motor.motor_asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
import json
from bson import ObjectId

from app.config import settings
from app.models.schemas import DocumentFinancialData, CompanyFinancials

logger = logging.getLogger(__name__)

class FinancialDataStoreService:
    """Service for managing persistent financial data storage in MongoDB Atlas"""
    
    def __init__(self):
        self.client = None
        self.db = None
        self.collection = None
        self._initialize_mongodb()
    
    def _initialize_mongodb(self):
        """Initialize MongoDB connection for financial data"""
        try:
            if not settings.has_mongodb_config:
                logger.warning("MongoDB configuration not found. Financial data will be stored in memory only.")
                return
            
            # Create async MongoDB client
            self.client = motor.motor_asyncio.AsyncIOMotorClient(
                settings.mongodb_connection_string
            )
            
            # Get database and collection for financial data
            self.db = self.client[settings.mongodb_database_name]
            self.collection = self.db["financial_data"]
            
            logger.info(f"MongoDB Atlas initialized for financial data - Database: {settings.mongodb_database_name}, Collection: financial_data")
            
        except Exception as e:
            logger.error(f"Failed to initialize MongoDB Atlas for financial data: {e}")
            self.client = None
            self.db = None
            self.collection = None
    
    def _convert_financial_data_for_mongodb(self, companies: List[CompanyFinancials]) -> List[Dict[str, Any]]:
        """Convert financial data to MongoDB-compatible format (string keys only)"""
        try:
            # Convert companies to dict format
            companies_dict = [company.dict() for company in companies]
            
            # Convert to JSON string and back to ensure all keys are strings
            json_str = json.dumps(companies_dict, default=str)
            return json.loads(json_str)
        except Exception as e:
            logger.warning(f"Failed to convert financial data for MongoDB: {e}")
            return []
    
    def _convert_mongodb_data_to_companies(self, companies_data: List[Dict[str, Any]]) -> List[CompanyFinancials]:
        """Convert MongoDB data back to CompanyFinancials objects"""
        try:
            companies = []
            for company_data in companies_data:
                company = CompanyFinancials(**company_data)
                companies.append(company)
            return companies
        except Exception as e:
            logger.warning(f"Failed to convert MongoDB data to companies: {e}")
            return []
    
    async def store_financial_data(self, document_id: str, filename: str, companies: List[CompanyFinancials]) -> bool:
        """Store financial data for a document"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot store financial data.")
                return False
            
            # Convert financial data to MongoDB-compatible format
            companies_mongodb = self._convert_financial_data_for_mongodb(companies)
            
            # Create document data
            doc_data = {
                "document_id": document_id,
                "filename": filename,
                "companies": companies_mongodb,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            # Check if document already exists
            existing = await self.collection.find_one({"document_id": document_id})
            
            if existing:
                # Update existing document
                result = await self.collection.update_one(
                    {"document_id": document_id},
                    {
                        "$set": {
                            "filename": filename,
                            "companies": companies_mongodb,
                            "updated_at": datetime.utcnow()
                        }
                    }
                )
                logger.info(f"Updated financial data for document: {document_id}")
                return result.modified_count > 0
            else:
                # Insert new document
                result = await self.collection.insert_one(doc_data)
                logger.info(f"Stored financial data for document: {document_id}")
                return result.inserted_id is not None
                
        except Exception as e:
            logger.error(f"Error storing financial data: {e}")
            return False
    
    async def get_financial_data(self, document_id: str) -> Optional[DocumentFinancialData]:
        """Get financial data for a specific document"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot retrieve financial data.")
                return None
            
            doc_data = await self.collection.find_one({"document_id": document_id})
            
            if not doc_data:
                return None
            
            # Convert back to CompanyFinancials objects
            companies = self._convert_mongodb_data_to_companies(doc_data.get("companies", []))
            
            return DocumentFinancialData(
                document_id=doc_data["document_id"],
                filename=doc_data["filename"],
                companies=companies
            )
            
        except Exception as e:
            logger.error(f"Error retrieving financial data: {e}")
            return None
    
    async def get_all_financial_data(self) -> List[DocumentFinancialData]:
        """Get all financial data from all documents"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot retrieve financial data.")
                return []
            
            cursor = self.collection.find({})
            documents = []
            
            async for doc_data in cursor:
                # Convert back to CompanyFinancials objects
                companies = self._convert_mongodb_data_to_companies(doc_data.get("companies", []))
                
                doc = DocumentFinancialData(
                    document_id=doc_data["document_id"],
                    filename=doc_data["filename"],
                    companies=companies
                )
                documents.append(doc)
            
            logger.info(f"Retrieved {len(documents)} financial data documents")
            return documents
            
        except Exception as e:
            logger.error(f"Error retrieving all financial data: {e}")
            return []
    
    async def delete_financial_data(self, document_id: str) -> bool:
        """Delete financial data for a document"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot delete financial data.")
                return False
            
            result = await self.collection.delete_one({"document_id": document_id})
            
            deleted = result.deleted_count > 0
            if deleted:
                logger.info(f"Deleted financial data for document: {document_id}")
            else:
                logger.info(f"No financial data found to delete for document: {document_id}")
            
            return deleted
            
        except Exception as e:
            logger.error(f"Error deleting financial data: {e}")
            return False
    
    async def get_companies_list(self) -> List[str]:
        """Get list of all companies across all documents"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot retrieve companies list.")
                return []
            
            pipeline = [
                {"$unwind": "$companies"},
                {"$group": {"_id": "$companies.company_name"}},
                {"$sort": {"_id": 1}}
            ]
            
            cursor = self.collection.aggregate(pipeline)
            companies = []
            
            async for doc in cursor:
                companies.append(doc["_id"])
            
            logger.info(f"Retrieved {len(companies)} unique companies")
            return companies
            
        except Exception as e:
            logger.error(f"Error retrieving companies list: {e}")
            return []
    
    async def close_connection(self):
        """Close MongoDB connection"""
        if self.client is not None:
            self.client.close()
            logger.info("MongoDB connection closed for financial data")

# Global instance
financial_data_store_service = FinancialDataStoreService() 