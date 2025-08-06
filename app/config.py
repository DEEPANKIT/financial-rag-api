# # # # app/config.py - Hybrid configuration: FastEmbed + Azure OpenAI
# # # import os
# # # from dotenv import load_dotenv
# # # from pydantic_settings import BaseSettings
# # # from typing import Optional

# # # load_dotenv()

# # # class Settings(BaseSettings):
# # #     # Azure OpenAI Configuration (for LLM only)
# # #     azure_openai_api_key: str = os.getenv("AZURE_OPENAI_API_KEY", "")
# # #     azure_openai_endpoint: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
# # #     azure_openai_api_version: str = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
# # #     azure_gpt_deployment: str = os.getenv("AZURE_GPT_DEPLOYMENT", "gpt-4")
    
# # #     # FastEmbed Configuration (for embeddings)
# # #     fastembed_model: str = os.getenv("FASTEMBED_MODEL", "BAAI/bge-small-en-v1.5")
# # #     fastembed_max_length: int = int(os.getenv("FASTEMBED_MAX_LENGTH", "512"))
# # #     fastembed_batch_size: int = int(os.getenv("FASTEMBED_BATCH_SIZE", "32"))
    
# # #     # Embedding Strategy
# # #     embedding_provider: str = os.getenv("EMBEDDING_PROVIDER", "fastembed")  # fastembed, azure, or local
    
# # #     # Fallback configurations
# # #     openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
# # #     use_azure_openai: bool = os.getenv("USE_AZURE_OPENAI", "true").lower() == "true"
    
# # #     # Storage and Server Settings
# # #     chroma_persist_directory: str = os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db")
# # #     log_level: str = os.getenv("LOG_LEVEL", "INFO")
# # #     host: str = os.getenv("HOST", "0.0.0.0")
# # #     port: int = int(os.getenv("PORT", 8000))
    
# # #     # Processing settings
# # #     chunk_size: int = 1000
# # #     chunk_overlap: int = 200
# # #     max_retrieval_docs: int = 5
    
# # #     # Model fallback settings
# # #     local_embedding_model: str = "all-MiniLM-L6-v2"  # Sentence transformer fallback
# # #     llm_model: str = "gpt-4-turbo-preview"  # Regular OpenAI fallback
    
# # #     class Config:
# # #         env_file = ".env"
    
# # #     @property
# # #     def has_azure_openai_config(self) -> bool:
# # #         """Check if Azure OpenAI configuration is complete"""
# # #         return bool(
# # #             self.azure_openai_api_key and 
# # #             self.azure_openai_endpoint and
# # #             self.azure_gpt_deployment
# # #         )
    
# # #     @property
# # #     def has_openai_config(self) -> bool:
# # #         """Check if regular OpenAI configuration is available"""
# # #         return bool(self.openai_api_key and len(self.openai_api_key.strip()) > 10)
    
# # #     def get_embedding_config(self) -> dict:
# # #         """Get embedding configuration"""
# # #         return {
# # #             "provider": self.embedding_provider,
# # #             "fastembed_model": self.fastembed_model,
# # #             "fastembed_max_length": self.fastembed_max_length,
# # #             "fastembed_batch_size": self.fastembed_batch_size,
# # #             "local_fallback_model": self.local_embedding_model
# # #         }
    
# # #     def get_llm_config(self) -> dict:
# # #         """Get LLM configuration"""
# # #         if self.use_azure_openai and self.has_azure_openai_config:
# # #             return {
# # #                 "provider": "azure",
# # #                 "api_key": self.azure_openai_api_key,
# # #                 "endpoint": self.azure_openai_endpoint,
# # #                 "api_version": self.azure_openai_api_version,
# # #                 "gpt_deployment": self.azure_gpt_deployment
# # #             }
# # #         elif self.has_openai_config:
# # #             return {
# # #                 "provider": "openai",
# # #                 "api_key": self.openai_api_key,
# # #                 "llm_model": self.llm_model
# # #             }
# # #         else:
# # #             return {
# # #                 "provider": "none",
# # #                 "message": "No LLM configuration available"
# # #             }

# # # settings = Settings()

# # # # Debug print (remove in production)
# # # if __name__ == "__main__":
# # #     print("=== HYBRID AI CONFIGURATION ===")
# # #     embedding_config = settings.get_embedding_config()
# # #     llm_config = settings.get_llm_config()
    
# # #     print(f"Embedding Provider: {embedding_config['provider']}")

# app/config.py - Hybrid configuration: FastEmbed + Azure OpenAI + MongoDB Atlas
import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings
from typing import Optional

load_dotenv()

class Settings(BaseSettings):
    # Azure OpenAI Configuration (for LLM only)
    azure_openai_api_key: str = os.getenv("AZURE_OPENAI_API_KEY", "")
    azure_openai_endpoint: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    azure_openai_api_version: str = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
    azure_gpt_deployment: str = os.getenv("AZURE_GPT_DEPLOYMENT", "gpt-4")
    
    # Pinecone Configuration
    pinecone_api_key: str = os.getenv("PINECONE_API_KEY", "")
    pinecone_environment: str = os.getenv("PINECONE_ENVIRONMENT", "")
    pinecone_index_name: str = os.getenv("PINECONE_INDEX_NAME", "financial-rag-index")
    
    # MongoDB Atlas Configuration (for conversation history)
    mongodb_connection_string: str = os.getenv("MONGODB_CONNECTION_STRING", "")
    mongodb_database_name: str = os.getenv("MONGODB_DATABASE_NAME", "financial_rag")
    mongodb_collection_name: str = os.getenv("MONGODB_COLLECTION_NAME", "conversation_history")
    
    # FastEmbed Configuration (for embeddings)
    fastembed_model: str = os.getenv("FASTEMBED_MODEL", "BAAI/bge-small-en-v1.5")
    fastembed_max_length: int = int(os.getenv("FASTEMBED_MAX_LENGTH", "512"))
    fastembed_batch_size: int = int(os.getenv("FASTEMBED_BATCH_SIZE", "32"))
    
    # Embedding Strategy
    embedding_provider: str = os.getenv("EMBEDDING_PROVIDER", "fastembed")
    
    # Fallback configurations
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    use_azure_openai: bool = os.getenv("USE_AZURE_OPENAI", "true").lower() == "true"
    
    # Server Settings
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", 8000))
    
    # Processing settings
    chunk_size: int = 1000
    chunk_overlap: int = 200
    max_retrieval_docs: int = 5
    
    # Model fallback settings
    local_embedding_model: str = "all-MiniLM-L6-v2"
    llm_model: str = "gpt-4-turbo-preview"
    
    # Conversation History Settings
    max_history_turns: int = int(os.getenv("MAX_HISTORY_TURNS", "10"))  # Number of turns to include in context
    
    class Config:
        env_file = ".env"
        extra = "ignore"
    
    @property
    def has_azure_openai_config(self) -> bool:
        """Check if Azure OpenAI configuration is complete"""
        return bool(
            self.azure_openai_api_key and 
            self.azure_openai_endpoint and
            self.azure_gpt_deployment
        )
    
    @property
    def has_openai_config(self) -> bool:
        """Check if regular OpenAI configuration is available"""
        return bool(self.openai_api_key and len(self.openai_api_key.strip()) > 10)
    
    @property
    def has_pinecone_config(self) -> bool:
        """Check if Pinecone configuration is complete"""
        return bool(
            self.pinecone_api_key and 
            self.pinecone_environment and
            self.pinecone_index_name
        )
    
    @property
    def has_mongodb_config(self) -> bool:
        """Check if MongoDB Atlas configuration is complete"""
        return bool(
            self.mongodb_connection_string and 
            self.mongodb_database_name and
            self.mongodb_collection_name
        )
    
    def get_model_dimensions(self) -> int:
        """Get the embedding model dimensions based on the model name"""
        model_name = self.fastembed_model.lower()
        
        # Map model names to their dimensions
        dimension_map = {
            "bge-small-en-v1.5": 384,
            "bge-base-en-v1.5": 768,
            "bge-large-en-v1.5": 1024,
            "all-minilm-l6-v2": 384,
            "all-mpnet-base-v2": 768,
            "text-embedding-ada-002": 1536,  # OpenAI
            "text-embedding-3-small": 1536,  # OpenAI
            "text-embedding-3-large": 3072,  # OpenAI
        }
        
        # Try exact match first
        if model_name in dimension_map:
            return dimension_map[model_name]
        
        # Try partial matches
        for key, dim in dimension_map.items():
            if key in model_name or model_name in key:
                return dim
        
        # Default to 384 for unknown models
        return 384
    
    @property
    def pinecone_dimension(self) -> int:
        """Get the dimension for Pinecone index"""
        return self.get_model_dimensions()
    
    def get_embedding_config(self) -> dict:
        """Get embedding configuration"""
        return {
            "provider": self.embedding_provider,
            "fastembed_model": self.fastembed_model,
            "fastembed_max_length": self.fastembed_max_length,
            "fastembed_batch_size": self.fastembed_batch_size,
            "local_fallback_model": self.local_embedding_model
        }
    
    def get_llm_config(self) -> dict:
        """Get LLM configuration"""
        if self.use_azure_openai and self.has_azure_openai_config:
            return {
                "provider": "azure",
                "api_key": self.azure_openai_api_key,
                "endpoint": self.azure_openai_endpoint,
                "api_version": self.azure_openai_api_version,
                "gpt_deployment": self.azure_gpt_deployment
            }
        elif self.has_openai_config:
            return {
                "provider": "openai",
                "api_key": self.openai_api_key,
                "llm_model": self.llm_model
            }
        else:
            return {
                "provider": "none",
                "message": "No LLM configuration available"
            }
    
    def get_pinecone_config(self) -> dict:
        """Get Pinecone configuration"""
        return {
            "api_key": self.pinecone_api_key,
            "environment": self.pinecone_environment,
            "index_name": self.pinecone_index_name,
            "dimension": self.pinecone_dimension
        }
    
    def get_mongodb_config(self) -> dict:
        """Get MongoDB Atlas configuration"""
        return {
            "connection_string": self.mongodb_connection_string,
            "database_name": self.mongodb_database_name,
            "collection_name": self.mongodb_collection_name,
            "max_history_turns": self.max_history_turns
        }
    
    def validate_dimension_compatibility(self) -> tuple[bool, str]:
        """Validate that Pinecone index dimension matches the embedding model dimension"""
        if not self.has_pinecone_config:
            return True, "No Pinecone configuration to validate"
        
        expected_dim = self.pinecone_dimension
        # Note: We can't validate against actual Pinecone index without API call
        # This is a basic validation of the configuration
        return True, f"Expected dimension: {expected_dim}"

settings = Settings()

# Debug print (remove in production)
if __name__ == "__main__":
    print("=== HYBRID AI CONFIGURATION ===")
    embedding_config = settings.get_embedding_config()
    llm_config = settings.get_llm_config()
    mongodb_config = settings.get_mongodb_config()
    
    print(f"Embedding Provider: {embedding_config['provider']}")
    print(f"LLM Provider: {llm_config['provider']}")
    print(f"MongoDB Configured: {settings.has_mongodb_config}")
    if settings.has_mongodb_config:
        print(f"MongoDB Database: {mongodb_config['database_name']}")
        print(f"MongoDB Collection: {mongodb_config['collection_name']}")