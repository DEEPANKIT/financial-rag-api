# # app/services/vector_store.py
# import chromadb
# from chromadb.config import Settings
# from typing import List, Dict, Any, Optional, Tuple
# import logging
# import uuid
# import json
# from datetime import datetime

# from app.config import settings
# from app.models.schemas import TextChunk, RetrievedDocument
# from app.services.embedding_service import EmbeddingService

# logger = logging.getLogger(__name__)

# class VectorStore:
#     def __init__(self):
#         self.embedding_service = EmbeddingService()
#         self.client = None 
#         self.collection = None
#         self.collection_name = "financial_documents"
#         self._initialize_client()

#     def _initialize_client(self):
#         """Initialize ChromaDB client and collection"""
#         try:
#             # Initialize ChromaDB client with persistent storage
#             self.client = chromadb.PersistentClient(
#                 path=settings.chroma_persist_directory,
#                 settings=Settings(
#                     anonymized_telemetry=False,
#                     allow_reset=True
#                 )
#             )
            
#             # Get or create collection
#             self.collection = self.client.get_or_create_collection(
#                 name=self.collection_name,
#                 metadata={"description": "Financial documents and reports"}
#             )
            
#             logger.info(f"ChromaDB initialized with collection: {self.collection_name}")
            
#         except Exception as e:
#             logger.error(f"Failed to initialize ChromaDB: {e}")
#             raise

#     async def add_chunks(self, chunks: List[TextChunk], 
#                         use_openai_embeddings: bool = True) -> bool:
#         """Add text chunks to vector store"""
        
#         if not chunks:
#             logger.warning("No chunks to add")
#             return False
        
#         try:
#             # Generate embeddings for chunks if not already present
#             chunks_with_embeddings = []
#             for chunk in chunks:
#                 if not chunk.embedding:
#                     embedding = await self.embedding_service.generate_embedding(
#                         chunk.content, use_openai_embeddings
#                     )
#                     chunk.embedding = embedding
#                 chunks_with_embeddings.append(chunk)
            
#             # Prepare data for ChromaDB
#             ids = []
#             documents = []
#             embeddings = []
#             metadatas = []
            
#             for chunk in chunks_with_embeddings:
#                 if chunk.embedding:  # Only add chunks with valid embeddings
#                     ids.append(chunk.chunk_id)
#                     documents.append(chunk.content)
#                     embeddings.append(chunk.embedding)
                    
#                     # Prepare metadata (ChromaDB requires string values)
#                     metadata = self._prepare_metadata(chunk.metadata)
#                     metadatas.append(metadata)
            
#             if not ids:
#                 logger.error("No valid embeddings found for chunks")
#                 return False
            
#             # Add to collection
#             self.collection.add(
#                 ids=ids,
#                 documents=documents,
#                 embeddings=embeddings,
#                 metadatas=metadatas
#             )
            
#             logger.info(f"Added {len(ids)} chunks to vector store")
#             return True
            
#         except Exception as e:
#             logger.error(f"Error adding chunks to vector store: {e}")
#             return False

#     def _prepare_metadata(self, metadata: Dict[str, Any]) -> Dict[str, str]:
#         """Prepare metadata for ChromaDB (convert all values to strings)"""
        
#         prepared = {}
#         for key, value in metadata.items():
#             if value is not None:
#                 if isinstance(value, (list, dict)):
#                     prepared[key] = json.dumps(value)
#                 else:
#                     prepared[key] = str(value)
        
#         return prepared

#     async def search_similar(self, query: str, 
#                            filters: Optional[Dict[str, Any]] = None,
#                            max_results: int = 5,
#                            use_openai_embeddings: bool = True) -> List[RetrievedDocument]:
#         """Search for similar documents using vector similarity"""
        
#         try:
#             # Generate query embedding
#             query_embedding = await self.embedding_service.generate_embedding(
#                 query, use_openai_embeddings
#             )
            
#             if not query_embedding:
#                 logger.error("Failed to generate query embedding")
#                 return []
            
#             # Prepare where clause for filtering
#             where_clause = None
#             if filters:
#                 where_clause = self._build_where_clause(filters)
            
#             # Search in ChromaDB
#             results = self.collection.query(
#                 query_embeddings=[query_embedding],
#                 n_results=max_results,
#                 where=where_clause,
#                 include=["documents", "metadatas", "distances"]
#             )
            
#             # Convert results to RetrievedDocument objects
#             retrieved_docs = []
            
#             if results['documents'] and results['documents'][0]:
#                 for i in range(len(results['documents'][0])):
#                     doc = RetrievedDocument(
#                         content=results['documents'][0][i],
#                         metadata=self._parse_metadata(results['metadatas'][0][i]),
#                         similarity_score=1.0 - results['distances'][0][i],  # Convert distance to similarity
#                         source=results['metadatas'][0][i].get('filename', 'unknown')
#                     )
#                     retrieved_docs.append(doc)
            
#             logger.info(f"Found {len(retrieved_docs)} similar documents")
#             return retrieved_docs
            
#         except Exception as e:
#             logger.error(f"Error searching similar documents: {e}")
#             return []

#     def _build_where_clause(self, filters: Dict[str, Any]) -> Dict[str, Any]:
#         """Build ChromaDB where clause from filters"""
        
#         where_clause = {}
        
#         for key, value in filters.items():
#             if key == "company_name" and value:
#                 where_clause["company_name"] = {"$eq": str(value)}
#             elif key == "industry" and value:
#                 where_clause["industry"] = {"$eq": str(value)}
#             elif key == "currency" and value:
#                 where_clause["currency"] = {"$eq": str(value)}
#             elif key == "year" and value:
#                 where_clause["financial_years"] = {"$contains": str(value)}
#             elif key == "document_type" and value:
#                 where_clause["document_type"] = {"$eq": str(value)}
#             elif key == "contains_financial_data" and value:
#                 where_clause["contains_financial_data"] = {"$eq": "True"}
        
#         return where_clause if where_clause else None

#     def _parse_metadata(self, metadata: Dict[str, str]) -> Dict[str, Any]:
#         """Parse metadata from ChromaDB (convert string values back to appropriate types)"""
        
#         parsed = {}
#         for key, value in metadata.items():
#             if key == "financial_years":
#                 try:
#                     parsed[key] = json.loads(value) if value.startswith('[') else [int(value)]
#                 except:
#                     parsed[key] = []
#             elif key in ["contains_financial_data"]:
#                 parsed[key] = value.lower() == "true"
#             elif key in ["chunk_index"]:
#                 try:
#                     parsed[key] = int(value)
#                 except:
#                     parsed[key] = 0
#             else:
#                 parsed[key] = value
        
#         return parsed

#     async def hybrid_search(self, query: str,
#                           filters: Optional[Dict[str, Any]] = None,
#                           max_results: int = 5,
#                           alpha: float = 0.7) -> List[RetrievedDocument]:
#         """Perform hybrid search combining vector similarity and keyword matching"""
        
#         try:
#             # Get vector similarity results
#             vector_results = await self.search_similar(
#                 query, filters, max_results * 2  # Get more results for reranking
#             )
            
#             # Get keyword search results
#             keyword_results = await self._keyword_search(query, filters, max_results * 2)
            
#             # Combine and rerank results
#             combined_results = self._combine_search_results(
#                 vector_results, keyword_results, alpha
#             )
            
#             return combined_results[:max_results]
            
#         except Exception as e:
#             logger.error(f"Error in hybrid search: {e}")
#             return await self.search_similar(query, filters, max_results)

#     async def _keyword_search(self, query: str,
#                             filters: Optional[Dict[str, Any]] = None,
#                             max_results: int = 10) -> List[RetrievedDocument]:
#         """Perform keyword-based search"""
        
#         try:
#             # Prepare where clause
#             where_clause = self._build_where_clause(filters) if filters else None
            
#             # Use ChromaDB's built-in text search (if available)
#             # For now, we'll do a simple contains search
#             results = self.collection.query(
#                 query_texts=[query],
#                 n_results=max_results,
#                 where=where_clause,
#                 include=["documents", "metadatas", "distances"]
#             )
            
#             retrieved_docs = []
#             if results['documents'] and results['documents'][0]:
#                 for i in range(len(results['documents'][0])):
#                     # Calculate keyword relevance score
#                     doc_content = results['documents'][0][i].lower()
#                     query_words = query.lower().split()
#                     keyword_score = sum(1 for word in query_words if word in doc_content) / len(query_words)
                    
#                     doc = RetrievedDocument(
#                         content=results['documents'][0][i],
#                         metadata=self._parse_metadata(results['metadatas'][0][i]),
#                         similarity_score=keyword_score,
#                         source=results['metadatas'][0][i].get('filename', 'unknown')
#                     )
#                     retrieved_docs.append(doc)
            
#             # Sort by keyword relevance
#             retrieved_docs.sort(key=lambda x: x.similarity_score, reverse=True)
#             return retrieved_docs
            
#         except Exception as e:
#             logger.error(f"Error in keyword search: {e}")
#             return []

#     def _combine_search_results(self, vector_results: List[RetrievedDocument],
#                               keyword_results: List[RetrievedDocument],
#                               alpha: float = 0.7) -> List[RetrievedDocument]:
#         """Combine vector and keyword search results with weighted scoring"""
        
#         # Create a map of content to results for deduplication
#         result_map = {}
        
#         # Add vector results
#         for doc in vector_results:
#             content_key = doc.content[:100]  # Use first 100 chars as key
#             if content_key not in result_map:
#                 result_map[content_key] = doc
#             else:
#                 # Keep the one with higher score
#                 if doc.similarity_score > result_map[content_key].similarity_score:
#                     result_map[content_key] = doc
        
#         # Add keyword results with different weighting
#         for doc in keyword_results:
#             content_key = doc.content[:100]
#             if content_key not in result_map:
#                 # Weight keyword score
#                 doc.similarity_score *= (1 - alpha)
#                 result_map[content_key] = doc
#             else:
#                 # Combine scores
#                 existing_score = result_map[content_key].similarity_score * alpha
#                 keyword_score = doc.similarity_score * (1 - alpha)
#                 result_map[content_key].similarity_score = existing_score + keyword_score
        
#         # Sort by combined score
#         combined_results = list(result_map.values())
#         combined_results.sort(key=lambda x: x.similarity_score, reverse=True)
        
#         return combined_results

#     async def delete_document(self, document_id: str) -> bool:
#         """Delete all chunks of a document from vector store"""
        
#         try:
#             # Get all chunks for the document
#             results = self.collection.get(
#                 where={"document_id": {"$eq": document_id}},
#                 include=["documents", "metadatas"]
#             )
            
#             if results['ids']:
#                 # Delete chunks
#                 self.collection.delete(
#                     where={"document_id": {"$eq": document_id}}
#                 )
#                 logger.info(f"Deleted {len(results['ids'])} chunks for document {document_id}")
#                 return True
#             else:
#                 logger.warning(f"No chunks found for document {document_id}")
#                 return False
                
#         except Exception as e:
#             logger.error(f"Error deleting document: {e}")
#             return False

#     async def get_collection_stats(self) -> Dict[str, Any]:
#         """Get statistics about the vector store collection"""
        
#         try:
#             # Get collection info
#             count = self.collection.count()
            
#             # Get sample documents to analyze
#             sample_results = self.collection.get(
#                 limit=100,
#                 include=["metadatas"]
#             )
            
#             # Analyze metadata
#             companies = set()
#             industries = set()
#             currencies = set()
#             years = set()
            
#             if sample_results['metadatas']:
#                 for metadata in sample_results['metadatas']:
#                     if metadata.get('company_name'):
#                         companies.add(metadata['company_name'])
#                     if metadata.get('industry'):
#                         industries.add(metadata['industry'])
#                     if metadata.get('currency'):
#                         currencies.add(metadata['currency'])
#                     if metadata.get('financial_years'):
#                         try:
#                             year_list = json.loads(metadata['financial_years'])
#                             years.update(year_list)
#                         except:
#                             pass
            
#             return {
#                 "total_chunks": count,
#                 "unique_companies": len(companies),
#                 "companies": list(companies),
#                 "industries": list(industries),
#                 "currencies": list(currencies),
#                 "financial_years": sorted(list(years)) if years else [],
#                 "collection_name": self.collection_name
#             }
            
#         except Exception as e:
#             logger.error(f"Error getting collection stats: {e}")
#             return {"error": str(e)}

#     async def reset_collection(self) -> bool:
#         """Reset the entire collection (use with caution)"""
        
#         try:
#             self.client.delete_collection(self.collection_name)
#             self.collection = self.client.create_collection(
#                 name=self.collection_name,
#                 metadata={"description": "Financial documents and reports"}
#             )
#             logger.info("Collection reset successfully")
#             return True
            
#         except Exception as e:
#             logger.error(f"Error resetting collection: {e}")
#             return False

# app/services/vector_store.py - Pinecone implementation
import pinecone
from pinecone import Pinecone, PineconeException
from typing import List, Dict, Any, Optional, Tuple
import logging
import uuid
import json
from datetime import datetime
import time

from app.config import settings
from app.models.schemas import TextChunk, RetrievedDocument
from app.services.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.pc = None
        self.index = None
        self.index_name = settings.pinecone_index_name
        self.dimension = settings.pinecone_dimension
        self._initialize_pinecone()

    def _initialize_pinecone(self):
        """Initialize Pinecone client and index"""
        try:
            if not settings.has_pinecone_config:
                raise ValueError("Pinecone configuration is incomplete. Please check your environment variables.")
            
            # Initialize Pinecone client
            self.pc = Pinecone(api_key=settings.pinecone_api_key)
            
            # Check if index exists, create if not
            existing_indexes = self.pc.list_indexes()
            index_names = [index.name for index in existing_indexes.indexes]
            
            if self.index_name not in index_names:
                logger.info(f"Creating Pinecone index: {self.index_name}")
                self.pc.create_index(
                    name=self.index_name,
                    dimension=self.dimension,
                    metric="cosine",
                    spec={
                        "serverless": {
                            "cloud": "aws",
                            "region": "us-east-1"
                        }
                    }
                )
                # Wait for index to be ready
                time.sleep(10)
            
            # Connect to index
            self.index = self.pc.Index(self.index_name)
            
            logger.info(f"Pinecone initialized successfully - Index: {self.index_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Pinecone: {e}")
            raise

    async def add_chunks(self, chunks: List[TextChunk], 
                        use_openai_embeddings: bool = True) -> bool:
        """Add text chunks to Pinecone vector store"""
        
        if not chunks:
            logger.warning("No chunks to add")
            return False
        
        if not self.index:
            logger.error("Pinecone index not initialized")
            return False
        
        try:
            # Generate embeddings for chunks if not already present
            chunks_with_embeddings = []
            for chunk in chunks:
                if not chunk.embedding:
                    embedding = await self.embedding_service.generate_embedding(
                        chunk.content, use_fastembed=True  # Always use FastEmbed
                    )
                    chunk.embedding = embedding
                # Ensure document_id is in metadata
                if 'document_id' not in chunk.metadata:
                    chunk.metadata['document_id'] = chunk.source_document if hasattr(chunk, 'source_document') else None
                chunks_with_embeddings.append(chunk)
            
            # Prepare vectors for Pinecone
            vectors_to_upsert = []
            
            for chunk in chunks_with_embeddings:
                if chunk.embedding and len(chunk.embedding) == self.dimension:
                    # Prepare metadata (Pinecone has limitations on metadata)
                    metadata = self._prepare_metadata_for_pinecone(chunk.metadata, chunk.content)
                    
                    vector = {
                        "id": chunk.chunk_id,
                        "values": chunk.embedding,
                        "metadata": metadata
                    }
                    vectors_to_upsert.append(vector)
                else:
                    logger.warning(f"Invalid embedding for chunk {chunk.chunk_id}")
            
            if not vectors_to_upsert:
                logger.error("No valid embeddings found for chunks")
                return False
            
            # Upsert vectors to Pinecone in batches
            batch_size = 100  # Pinecone batch limit
            for i in range(0, len(vectors_to_upsert), batch_size):
                batch = vectors_to_upsert[i:i + batch_size]
                self.index.upsert(vectors=batch)
                logger.info(f"Upserted batch {i//batch_size + 1} with {len(batch)} vectors")
            
            logger.info(f"Successfully added {len(vectors_to_upsert)} chunks to Pinecone")
            return True
            
        except Exception as e:
            logger.error(f"Error adding chunks to Pinecone: {e}")
            return False

    def _prepare_metadata_for_pinecone(self, metadata: Dict[str, Any], content: str) -> Dict[str, Any]:
        """Prepare metadata for Pinecone (with size limitations)"""
        
        prepared = {}
        
        # Essential fields
        for key, value in metadata.items():
            if value is not None:
                if key == "financial_years" and isinstance(value, list):
                    prepared[key] = ",".join(map(str, value))
                elif isinstance(value, (str, int, float, bool)):
                    prepared[key] = str(value)
                elif isinstance(value, list):
                    prepared[key] = ",".join(map(str, value))
        
        # Add content preview (truncated to fit Pinecone limits)
        prepared["content_preview"] = content[:500] if len(content) > 500 else content
        prepared["content_length"] = len(content)
        
        # Store upload_timestamp instead of timestamp for consistency
        if "upload_timestamp" in metadata:
            prepared["upload_timestamp"] = metadata["upload_timestamp"]
        else:
            prepared["upload_timestamp"] = datetime.now().isoformat()
        
        # Ensure file_size is stored
        if "file_size" in metadata:
            prepared["file_size"] = metadata["file_size"]
        
        # Ensure metadata doesn't exceed Pinecone limits
        total_size = sum(len(str(k)) + len(str(v)) for k, v in prepared.items())
        if total_size > 40000:  # Pinecone metadata limit
            # Keep only essential fields
            essential_prepared = {
                "document_id": prepared.get("document_id", ""),
                "filename": prepared.get("filename", ""),
                "upload_timestamp": prepared.get("upload_timestamp", ""),
                "file_size": prepared.get("file_size", ""),
                "company_name": prepared.get("company_name", ""),
                "industry": prepared.get("industry", ""),
                "currency": prepared.get("currency", ""),
                "document_type": prepared.get("document_type", ""),
                "content_preview": prepared.get("content_preview", "")[:300]
            }
            prepared = essential_prepared
        
        return prepared

    async def search_similar(self, query: str, 
                           filters: Optional[Dict[str, Any]] = None,
                           max_results: int = 5,
                           use_openai_embeddings: bool = True) -> List[RetrievedDocument]:
        """Search for similar documents using vector similarity in Pinecone"""
        
        if not self.index:
            logger.error("Pinecone index not initialized")
            return []
        
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.generate_embedding(
                query, use_fastembed=True  # Always use FastEmbed
            )
            
            if not query_embedding:
                logger.error("Failed to generate query embedding")
                return []
            
            # Prepare filter for Pinecone
            pinecone_filter = self._build_pinecone_filter(filters) if filters else None
            
            # Search in Pinecone
            search_results = self.index.query(
                vector=query_embedding,
                top_k=max_results,
                include_values=False,
                include_metadata=True,
                filter=pinecone_filter
            )
            
            # Convert results to RetrievedDocument objects
            retrieved_docs = []
            
            for match in search_results.matches:
                metadata = self._parse_pinecone_metadata(match.metadata)
                
                doc = RetrievedDocument(
                    content=metadata.get("content_preview", "Content not available"),
                    metadata=metadata,
                    similarity_score=float(match.score),
                    source=metadata.get("filename", "unknown")
                )
                retrieved_docs.append(doc)
            
            logger.info(f"Found {len(retrieved_docs)} similar documents in Pinecone")
            return retrieved_docs
            
        except Exception as e:
            logger.error(f"Error searching similar documents in Pinecone: {e}")
            return []

    def _build_pinecone_filter(self, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Build Pinecone filter from user filters"""
        
        pinecone_filter = {}
        
        for key, value in filters.items():
            if value:
                if key == "company_name":
                    # Handle different types of company name filters
                    if isinstance(value, dict):
                        # Direct filter operation (e.g., {"$eq": "Infosys Ltd (India)"})
                        pinecone_filter["company_name"] = value
                    elif isinstance(value, str):
                        # String value - create variations for fuzzy matching
                        company_variations = self._get_company_name_variations(value)
                        if len(company_variations) == 1:
                            # Single variation - use exact match
                            pinecone_filter["company_name"] = {"$eq": company_variations[0]}
                        else:
                            # Multiple variations - use $in operator
                            pinecone_filter["company_name"] = {"$in": company_variations}
                    else:
                        # List or other type - use $in
                        pinecone_filter["company_name"] = {"$in": value if isinstance(value, list) else [str(value)]}
                elif key == "industry":
                    pinecone_filter["industry"] = {"$eq": str(value)}
                elif key == "currency":
                    pinecone_filter["currency"] = {"$eq": str(value)}
                elif key == "year":
                    # For years, we use contains since it's stored as comma-separated string
                    pinecone_filter["financial_years"] = {"$in": [str(value)]}
                elif key == "document_type":
                    pinecone_filter["document_type"] = {"$eq": str(value)}
        
        logger.info(f"Built Pinecone filter: {pinecone_filter}")
        return pinecone_filter
    
    def _get_company_name_variations(self, company_name: str) -> List[str]:
        """Generate variations of a company name for fuzzy matching - completely dynamic"""
        variations = [company_name]
        
        # Normalize the company name
        name_lower = company_name.lower().strip()
        
        # Common suffixes and their variations
        suffixes = [
            (' ltd', [' ltd', ' limited', ' ltd.']),
            (' limited', [' limited', ' ltd', ' ltd.']),
            (' inc', [' inc', ' incorporated', ' inc.']),
            (' corp', [' corp', ' corporation', ' corp.']),
            (' co', [' co', ' company', ' co.']),
            (' plc', [' plc', ' public limited company', ' plc.']),
            (' llc', [' llc', ' limited liability company']),
            (' sa', [' sa', ' sociedad anónima']),
            (' gmbh', [' gmbh', ' gesellschaft mit beschränkter haftung']),
            (' ag', [' ag', ' aktiengesellschaft']),
            (' kk', [' kk', ' kabushiki kaisha']),
            (' pvt', [' pvt', ' private', ' pvt ltd', ' private limited']),
            (' technologies', [' technologies', ' tech', ' technology']),
            (' systems', [' systems', ' system']),
            (' solutions', [' solutions', ' solution']),
            (' services', [' services', ' service']),
            (' consulting', [' consulting', ' consultancy']),
            (' group', [' group', ' grp']),
            (' international', [' international', ' intl', ' int\'l']),
        ]
        
        # Remove suffixes to get base name
        base_name = name_lower
        matched_suffix = None
        for suffix, suffix_variations in suffixes:
            if base_name.endswith(suffix):
                base_name = base_name[:-len(suffix)].strip()
                matched_suffix = (suffix, suffix_variations)
                break
        
        # Add variations with different suffixes
        for suffix, suffix_variations in suffixes:
            for suffix_var in suffix_variations:
                variation = (base_name + suffix_var).strip()
                if variation and variation not in [v.lower() for v in variations]:
                    variations.append(variation)
        
        # Add the base name without any suffix
        if base_name and base_name not in [v.lower() for v in variations]:
            variations.append(base_name)
        
        # Add partial matches for multi-word companies
        words = base_name.split()
        if len(words) > 1:
            # Add individual significant words (exclude common words)
            common_words = {'the', 'and', 'of', 'for', 'in', 'on', 'at', 'to', 'a', 'an'}
            for word in words:
                if len(word) > 2 and word not in common_words:
                    variations.append(word)
            
            # Add combinations of first and last words
            if len(words) >= 2:
                variations.append(f"{words[0]} {words[-1]}")
        
        # Add acronym if applicable (for multi-word names)
        if len(words) > 1:
            acronym = ''.join(word[0].upper() for word in words if len(word) > 2)
            if len(acronym) >= 2:
                variations.append(acronym.lower())
        
        # Remove duplicates, empty strings, and return unique variations
        unique_variations = []
        seen = set()
        for var in variations:
            var_clean = var.strip().lower()
            if var_clean and var_clean not in seen and len(var_clean) > 1:
                unique_variations.append(var_clean)
                seen.add(var_clean)
        
        return unique_variations

    def _parse_pinecone_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Parse metadata from Pinecone back to appropriate types"""
        
        parsed = {}
        for key, value in metadata.items():
            if key == "financial_years" and isinstance(value, str):
                try:
                    parsed[key] = [int(year.strip()) for year in value.split(",") if year.strip()]
                except:
                    parsed[key] = []
            elif key == "content_length":
                try:
                    parsed[key] = int(value)
                except:
                    parsed[key] = 0
            elif key == "contains_financial_data":
                parsed[key] = str(value).lower() == "true"
            else:
                parsed[key] = value
        
        return parsed

    async def hybrid_search(self, query: str,
                          filters: Optional[Dict[str, Any]] = None,
                          max_results: int = 5,
                          alpha: float = 0.7) -> List[RetrievedDocument]:
        """Perform hybrid search - for now, just semantic search since Pinecone doesn't have built-in keyword search"""
        
        try:
            # For hybrid search, we can implement multiple strategies:
            # 1. Pure semantic search (current)
            # 2. Query expansion with keywords
            # 3. Multiple search queries with different weights
            
            # Primary semantic search
            semantic_results = await self.search_similar(query, filters, max_results * 2)
            
            # Simple keyword boosting - boost results that contain query terms
            query_terms = query.lower().split()
            
            for doc in semantic_results:
                content_lower = doc.content.lower()
                keyword_matches = sum(1 for term in query_terms if term in content_lower)
                keyword_boost = keyword_matches / len(query_terms) * 0.1  # Small boost
                
                # Combine scores
                doc.similarity_score = min(1.0, doc.similarity_score + keyword_boost)
            
            # Sort by combined score and return top results
            semantic_results.sort(key=lambda x: x.similarity_score, reverse=True)
            return semantic_results[:max_results]
            
        except Exception as e:
            logger.error(f"Error in hybrid search: {e}")
            return await self.search_similar(query, filters, max_results)

    async def delete_document(self, document_id: str) -> bool:
        """Delete all chunks of a document from Pinecone"""
        
        if not self.index:
            logger.error("Pinecone index not initialized")
            return False
        
        try:
            # Query for all chunks with this document_id
            query_results = self.index.query(
                vector=[0.0] * self.dimension,  # Dummy vector
                top_k=10000,  # Large number to get all
                include_metadata=True,
                filter={"document_id": {"$eq": document_id}}
            )
            
            if query_results.matches:
                # Extract IDs to delete
                ids_to_delete = [match.id for match in query_results.matches]
                
                # Delete in batches
                batch_size = 1000
                for i in range(0, len(ids_to_delete), batch_size):
                    batch = ids_to_delete[i:i + batch_size]
                    self.index.delete(ids=batch)
                
                logger.info(f"Deleted {len(ids_to_delete)} chunks for document {document_id}")
                return True
            else:
                logger.warning(f"No chunks found for document {document_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting document from Pinecone: {e}")
            return False

    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the Pinecone index (robust: fetch all metadata in batches)"""
        if not self.index:
            return {"error": "Pinecone index not initialized"}
        try:
            # Get all vector IDs from Pinecone
            index_stats = self.index.describe_index_stats()
            all_ids = []
            for ns in index_stats.namespaces.values():
                if 'vector_count' in ns and ns['vector_count'] > 0:
                    query = self.index.query(
                vector=[0.0] * self.dimension,
                        top_k=ns['vector_count'],
                include_metadata=True
            )
                    all_ids.extend([m.id for m in query.matches])
            if not all_ids:
                return {
                    "total_chunks": 0,
                    "unique_companies": 0,
                    "companies": [],
                    "industries": [],
                    "currencies": [],
                    "document_types": [],
                    "financial_years": [],
                    "index_name": self.index_name,
                    "dimension": self.dimension,
                    "index_fullness": 0
                }
            # Fetch all metadata in batches
            companies = set()
            industries = set()
            currencies = set()
            years = set()
            document_types = set()
            batch_size = 1000
            for i in range(0, len(all_ids), batch_size):
                batch_ids = all_ids[i:i+batch_size]
                fetch_result = self.index.fetch(ids=batch_ids)
                for v in fetch_result.vectors.values():
                    metadata = v.metadata
                    # Aggregate all company names from the 'company_names' field (list or comma-separated string)
                    if metadata.get('company_names'):
                        names = metadata['company_names']
                        if isinstance(names, str):
                            names = [n.strip() for n in names.split(',') if n.strip()]
                        for name in names:
                            companies.add(name)
                    if metadata.get('industry'):
                        industries.add(metadata['industry'])
                    if metadata.get('currency'):
                        currencies.add(metadata['currency'])
                    if metadata.get('document_type'):
                        document_types.add(metadata['document_type'])
                    if metadata.get('financial_years'):
                        try:
                            year_list = metadata['financial_years'].split(',')
                            years.update([int(year.strip()) for year in year_list if year.strip()])
                        except:
                            pass
            return {
                "total_chunks": len(all_ids),
                "unique_companies": len(companies),
                "companies": list(companies),
                "industries": list(industries),
                "currencies": list(currencies),
                "document_types": list(document_types),
                "financial_years": sorted(list(years)) if years else [],
                "index_name": self.index_name,
                "dimension": self.dimension,
                "index_fullness": len(all_ids)
            }
        except Exception as e:
            logger.error(f"Error getting Pinecone stats: {e}")
            return {"error": str(e)}

    async def reset_collection(self) -> bool:
        """Reset the entire Pinecone index (use with caution)"""
        
        try:
            if self.index:
                # Delete all vectors in the index
                self.index.delete(delete_all=True)
                logger.info("Pinecone index reset successfully")
                return True
            else:
                logger.error("Pinecone index not initialized")
                return False
                
        except Exception as e:
            logger.error(f"Error resetting Pinecone index: {e}")
            return False

    async def get_yearly_document_counts(self, filters: Optional[Dict[str, Any]] = None) -> Dict[int, dict]:
        """Aggregate and return document counts per year, with document metadata for tooltips."""
        if not self.index:
            return {}
        try:
            sample_query = self.index.query(
                vector=[0.0] * self.dimension,
                top_k=10000,
                include_metadata=True,
                filter=self._build_pinecone_filter(filters) if filters else None
            )
            year_data = {}
            seen_doc_ids = set()
            for match in sample_query.matches:
                metadata = match.metadata
                doc_id = metadata.get('document_id')
                # Only count each document once per year
                if not doc_id or (doc_id, str(metadata.get('financial_years'))) in seen_doc_ids:
                    continue
                seen_doc_ids.add((doc_id, str(metadata.get('financial_years'))))
                if metadata.get('financial_years'):
                    try:
                        years = [int(y.strip()) for y in str(metadata['financial_years']).split(',') if y.strip()]
                        for year in years:
                            if year not in year_data:
                                year_data[year] = {"count": 0, "docs": []}
                            year_data[year]["count"] += 1
                            year_data[year]["docs"].append({
                                "title": metadata.get("filename"),
                                "upload_date": metadata.get("upload_timestamp"),
                                "company": metadata.get("company_name"),
                                "industry": metadata.get("industry"),
                                "document_type": metadata.get("document_type"),
                            })
                    except Exception:
                        pass
            return dict(sorted(year_data.items()))
        except Exception as e:
            logger.error(f"Error aggregating yearly document counts: {e}")
            return {}

    async def get_document_content(self, chunk_ids: List[str]) -> Dict[str, str]:
        """Retrieve full content for specific chunk IDs from Pinecone"""
        
        if not self.index or not chunk_ids:
            return {}
        
        try:
            # Fetch vectors by IDs
            fetch_result = self.index.fetch(ids=chunk_ids)
            
            content_map = {}
            for chunk_id, vector_data in fetch_result.vectors.items():
                if vector_data.metadata:
                    content_map[chunk_id] = vector_data.metadata.get("content_preview", "")
            
            return content_map
            
        except Exception as e:
            logger.error(f"Error fetching document content: {e}")
            return {}

    async def get_all_documents_metadata(self) -> list:
        """Return a list of all unique uploaded documents with their metadata."""
        if not self.index:
            return []
        try:
            # Get all vector IDs from Pinecone
            index_stats = self.index.describe_index_stats()
            all_ids = []
            for ns in index_stats.namespaces.values():
                if 'vector_count' in ns and ns['vector_count'] > 0:
                    query = self.index.query(
                        vector=[0.0] * self.dimension,
                        top_k=ns['vector_count'],
                        include_metadata=True
                    )
                    all_ids.extend([m.id for m in query.matches])
            if not all_ids:
                return []
            # Fetch all metadata in batches
            doc_map = {}
            batch_size = 1000
            for i in range(0, len(all_ids), batch_size):
                batch_ids = all_ids[i:i+batch_size]
                fetch_result = self.index.fetch(ids=batch_ids)
                for v in fetch_result.vectors.values():
                    metadata = v.metadata
                    doc_id = metadata.get('document_id')
                    if not doc_id or doc_id in doc_map:
                        continue
                    
                    # Get upload timestamp - try multiple possible field names
                    upload_timestamp = metadata.get('upload_timestamp') or metadata.get('timestamp') or ''
                    
                    # Get file size - try multiple possible field names
                    file_size = metadata.get('file_size') or metadata.get('size') or None
                    
                    # Debug logging for the first document to see what metadata is available
                    if not doc_map:  # Only log for the first document
                        logger.info(f"Sample metadata for document {doc_id}: {metadata}")
                        logger.info(f"Extracted file_size: {file_size}, upload_timestamp: {upload_timestamp}")
                    
                    doc_map[doc_id] = {
                        'document_id': doc_id,
                        'filename': metadata.get('filename', ''),
                        'upload_date': upload_timestamp,
                        'size': file_size
                    }
            return list(doc_map.values())
        except Exception as e:
            logger.error(f"Error getting all documents metadata: {e}")
            return []

    def health_check(self) -> Dict[str, Any]:
        """Check the health of Pinecone connection"""
        
        health_status = {
            "pinecone_configured": settings.has_pinecone_config,
            "index_name": self.index_name,
            "dimension": self.dimension,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            if self.index:
                # Test connection with a simple describe operation
                stats = self.index.describe_index_stats()
                health_status["pinecone_connected"] = True
                health_status["vector_count"] = stats.total_vector_count
                health_status["index_ready"] = True
            else:
                health_status["pinecone_connected"] = False
                health_status["index_ready"] = False
                health_status["error"] = "Index not initialized"
                
        except Exception as e:
            health_status["pinecone_connected"] = False
            health_status["index_ready"] = False
            health_status["error"] = str(e)
        
        return health_status