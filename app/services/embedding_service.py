# app/services/embedding_service.py - Updated for FastEmbed + fallbacks
import numpy as np
from typing import List, Dict, Any, Optional
import logging
import asyncio
from sentence_transformers import SentenceTransformer
import tiktoken

from app.config import settings
from app.models.schemas import TextChunk

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self):
        self.embedding_config = settings.get_embedding_config()
        self.fastembed_embedder = None
        self.sentence_transformer = None
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        
        # Initialize embedding models
        self._initialize_embedding_models()

    def _initialize_embedding_models(self):
        """Initialize embedding models based on configuration"""
        
        # Initialize FastEmbed (primary)
        if self.embedding_config["provider"] == "fastembed":
            self._initialize_fastembed()
        
        # Initialize sentence transformer (fallback)
        self._initialize_sentence_transformer()

    def _initialize_fastembed(self):
        """Initialize FastEmbed model"""
        try:
            from fastembed import TextEmbedding
            
            model_name = self.embedding_config["fastembed_model"]
            max_length = self.embedding_config["fastembed_max_length"]
            
            logger.info(f"Initializing FastEmbed with model: {model_name}")
            
            self.fastembed_embedder = TextEmbedding(
                model_name=model_name,
                max_length=max_length
            )
            
            logger.info(f"FastEmbed initialized successfully - Model: {model_name}, Max Length: {max_length}")
            
        except ImportError:
            logger.error("FastEmbed not installed. Please install: pip install fastembed")
            self.fastembed_embedder = None
        except Exception as e:
            logger.error(f"Failed to initialize FastEmbed: {e}")
            self.fastembed_embedder = None

    def _initialize_sentence_transformer(self):
        """Initialize sentence transformer as fallback"""
        try:
            model_name = self.embedding_config["local_fallback_model"]
            self.sentence_transformer = SentenceTransformer(model_name)
            logger.info(f"Sentence transformer fallback initialized: {model_name}")
        except Exception as e:
            logger.warning(f"Failed to load sentence transformer fallback: {e}")
            self.sentence_transformer = None

    async def generate_embeddings(self, texts: List[str], 
                                use_fastembed: bool = True) -> List[List[float]]:
        """Generate embeddings for a list of texts"""
        
        if use_fastembed and self.fastembed_embedder:
            return await self._generate_fastembed_embeddings(texts)
        elif self.sentence_transformer:
            return await self._generate_sentence_transformer_embeddings(texts)
        else:
            logger.error("No embedding model available")
            return []

    async def generate_embedding(self, text: str, 
                               use_fastembed: bool = True) -> List[float]:
        """Generate embedding for a single text"""
        
        embeddings = await self.generate_embeddings([text], use_fastembed)
        return embeddings[0] if embeddings else []

    async def _generate_fastembed_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using FastEmbed"""
        
        try:
            logger.debug(f"Generating FastEmbed embeddings for {len(texts)} texts")
            
            # Process texts in batches for memory efficiency
            batch_size = self.embedding_config["fastembed_batch_size"]
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                # Truncate texts that are too long
                processed_batch = []
                for text in batch:
                    truncated_text = self._truncate_text(text, max_tokens=self.embedding_config["fastembed_max_length"])
                    processed_batch.append(truncated_text)
                
                # Generate embeddings - FastEmbed returns a generator
                batch_embeddings = list(self.fastembed_embedder.embed(processed_batch))
                
                # Convert numpy arrays to lists
                batch_embeddings_list = [embedding.tolist() for embedding in batch_embeddings]
                all_embeddings.extend(batch_embeddings_list)
                
                # Small delay to prevent overwhelming the system
                if len(texts) > batch_size:
                    await asyncio.sleep(0.1)
            
            logger.info(f"Generated {len(all_embeddings)} FastEmbed embeddings")
            return all_embeddings
            
        except Exception as e:
            logger.error(f"Error generating FastEmbed embeddings: {e}")
            # Fallback to sentence transformer
            logger.info("Falling back to sentence transformer")
            return await self._generate_sentence_transformer_embeddings(texts)

    async def _generate_sentence_transformer_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using sentence transformer (fallback)"""
        
        if not self.sentence_transformer:
            logger.error("No sentence transformer model available")
            return []
        
        try:
            logger.debug(f"Generating sentence transformer embeddings for {len(texts)} texts")
            
            # Process in smaller batches for memory efficiency
            batch_size = 32
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                # Generate embeddings
                embeddings = self.sentence_transformer.encode(
                    batch, 
                    convert_to_tensor=False,
                    show_progress_bar=False
                )
                
                # Convert to list format
                batch_embeddings = [embedding.tolist() for embedding in embeddings]
                all_embeddings.extend(batch_embeddings)
                
                # Small delay for memory management
                if len(texts) > batch_size:
                    await asyncio.sleep(0.1)
            
            logger.info(f"Generated {len(all_embeddings)} sentence transformer embeddings")
            return all_embeddings
            
        except Exception as e:
            logger.error(f"Error generating sentence transformer embeddings: {e}")
            return []

    def _truncate_text(self, text: str, max_tokens: int) -> str:
        """Truncate text to fit within token limits"""
        
        # For FastEmbed, we use character-based truncation as an approximation
        # since we don't have direct access to the model's tokenizer
        if self.embedding_config["provider"] == "fastembed":
            # Rough approximation: 1 token ≈ 4 characters
            max_chars = max_tokens * 4
            if len(text) <= max_chars:
                return text
            
            truncated_text = text[:max_chars]
            logger.debug(f"Truncated text from {len(text)} to {len(truncated_text)} characters")
            return truncated_text
        
        # For other models, use tiktoken
        else:
            tokens = self.tokenizer.encode(text)
            if len(tokens) <= max_tokens:
                return text
            
            # Truncate and decode back to text
            truncated_tokens = tokens[:max_tokens]
            truncated_text = self.tokenizer.decode(truncated_tokens)
            
            logger.debug(f"Truncated text from {len(tokens)} to {len(truncated_tokens)} tokens")
            return truncated_text

    async def embed_chunks(self, chunks: List[TextChunk], 
                          use_fastembed: bool = True) -> List[TextChunk]:
        """Generate embeddings for text chunks and update them"""
        
        if not chunks:
            return chunks
        
        # Extract text content
        texts = [chunk.content for chunk in chunks]
        
        # Generate embeddings
        embeddings = await self.generate_embeddings(texts, use_fastembed)
        
        # Update chunks with embeddings
        for i, chunk in enumerate(chunks):
            if i < len(embeddings):
                chunk.embedding = embeddings[i]
            else:
                logger.warning(f"No embedding generated for chunk {chunk.chunk_id}")
        
        return chunks

    def compute_similarity(self, embedding1: List[float], 
                          embedding2: List[float]) -> float:
        """Compute cosine similarity between two embeddings"""
        
        if not embedding1 or not embedding2:
            return 0.0
        
        try:
            # Convert to numpy arrays
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Compute cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Error computing similarity: {e}")
            return 0.0

    async def find_similar_embeddings(self, query_embedding: List[float], 
                                    candidate_embeddings: List[List[float]], 
                                    top_k: int = 5) -> List[tuple]:
        """Find most similar embeddings to query"""
        
        similarities = []
        
        for i, candidate in enumerate(candidate_embeddings):
            similarity = self.compute_similarity(query_embedding, candidate)
            similarities.append((i, similarity))
        
        # Sort by similarity (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:top_k]

    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings"""
        
        if self.embedding_config["provider"] == "fastembed":
            # BAAI/bge-small-en-v1.5 has 384 dimensions
            if "bge-small" in self.embedding_config["fastembed_model"]:
                return 384
            elif "bge-base" in self.embedding_config["fastembed_model"]:
                return 768
            elif "bge-large" in self.embedding_config["fastembed_model"]:
                return 1024
            else:
                return 384  # Default assumption
        else:
            # Sentence transformer default
            return 384

    async def health_check(self) -> Dict[str, Any]:
        """Check the health of embedding services"""
        
        health_status = {
            "provider": self.embedding_config["provider"],
            "fastembed_available": bool(self.fastembed_embedder),
            "sentence_transformer_available": bool(self.sentence_transformer),
            "embedding_dimension": self.get_embedding_dimension()
        }
        
        # Test FastEmbed
        if self.fastembed_embedder:
            try:
                test_embedding = await self.generate_embedding(
                    "test embedding", use_fastembed=True
                )
                health_status["fastembed_working"] = len(test_embedding) > 0
                health_status["fastembed_dimension"] = len(test_embedding)
                health_status["fastembed_model"] = self.embedding_config["fastembed_model"]
            except Exception as e:
                logger.warning(f"FastEmbed health check failed: {e}")
                health_status["fastembed_working"] = False
                health_status["fastembed_error"] = str(e)
        
        # Test sentence transformer fallback
        if self.sentence_transformer:
            try:
                test_embedding = await self.generate_embedding(
                    "test embedding", use_fastembed=False
                )
                health_status["sentence_transformer_working"] = len(test_embedding) > 0
                health_status["sentence_transformer_dimension"] = len(test_embedding)
            except Exception as e:
                logger.warning(f"Sentence transformer health check failed: {e}")
                health_status["sentence_transformer_working"] = False
                health_status["sentence_transformer_error"] = str(e)
        
        return health_status

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about loaded models"""
        
        return {
            "embedding_provider": self.embedding_config["provider"],
            "fastembed_model": self.embedding_config["fastembed_model"] if self.fastembed_embedder else None,
            "fastembed_max_length": self.embedding_config["fastembed_max_length"],
            "fastembed_batch_size": self.embedding_config["fastembed_batch_size"],
            "sentence_transformer_model": self.embedding_config["local_fallback_model"] if self.sentence_transformer else None,
            "embedding_dimension": self.get_embedding_dimension(),
            "models_loaded": {
                "fastembed": bool(self.fastembed_embedder),
                "sentence_transformer": bool(self.sentence_transformer)
            }
        }