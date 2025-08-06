# verify_config.py - Run this to verify your configuration BEFORE starting the app
import os
from dotenv import load_dotenv

def verify_configuration():
    """Verify configuration and detect dimension mismatches"""
    
    print("🔍 CONFIGURATION VERIFICATION")
    print("=" * 50)
    
    # Load environment variables
    load_dotenv()
    
    # Get configuration values
    fastembed_model = os.getenv("FASTEMBED_MODEL", "BAAI/bge-small-en-v1.5")
    pinecone_dimension = os.getenv("PINECONE_DIMENSION")
    pinecone_api_key = os.getenv("PINECONE_API_KEY")
    pinecone_environment = os.getenv("PINECONE_ENVIRONMENT")
    pinecone_index = os.getenv("PINECONE_INDEX_NAME", "financial-rag-index")
    
    # Model dimensions mapping
    model_dimensions = {
        "BAAI/bge-small-en-v1.5": 384,
        "BAAI/bge-base-en-v1.5": 768,
        "BAAI/bge-large-en-v1.5": 1024,
    }
    
    model_dim = model_dimensions.get(fastembed_model, 384)
    
    print(f"📊 FastEmbed Model: {fastembed_model}")
    print(f"📊 Model Dimensions: {model_dim}")
    print(f"📊 Pinecone Dimension (env): {pinecone_dimension}")
    print(f"📊 Pinecone Index: {pinecone_index}")
    print(f"📊 Pinecone Environment: {pinecone_environment}")
    print()
    
    # Check for dimension compatibility
    issues = []
    
    # Convert pinecone_dimension to int if it exists
    if pinecone_dimension:
        try:
            pinecone_dim_int = int(pinecone_dimension)
        except ValueError:
            issues.append(f"❌ PINECONE_DIMENSION '{pinecone_dimension}' is not a valid number")
            pinecone_dim_int = None
    else:
        pinecone_dim_int = None
        issues.append("⚠️ PINECONE_DIMENSION not set in .env file")
    
    # Check dimension mismatch
    if pinecone_dim_int and model_dim != pinecone_dim_int:
        issues.append(f"❌ DIMENSION MISMATCH: Model={model_dim}D, Pinecone={pinecone_dim_int}D")
    
    # Check required fields
    if not pinecone_api_key:
        issues.append("❌ PINECONE_API_KEY missing")
    if not pinecone_environment:
        issues.append("❌ PINECONE_ENVIRONMENT missing")
    
    # Report results
    if not issues:
        print("✅ CONFIGURATION IS CORRECT!")
        print("🚀 You can start your application safely")
        return True
    else:
        print("🚨 CONFIGURATION ISSUES FOUND:")
        for issue in issues:
            print(f"   {issue}")
        
        print("\n🛠️ RECOMMENDED FIX:")
        print("Update your .env file with:")
        print(f"FASTEMBED_MODEL=BAAI/bge-large-en-v1.5")
        print(f"PINECONE_DIMENSION=1024")
        
        if not pinecone_api_key:
            print("PINECONE_API_KEY=your_api_key_here")
        if not pinecone_environment:
            print("PINECONE_ENVIRONMENT=your_environment_here")
        
        return False

def check_pinecone_index():
    """Check if Pinecone index exists and its configuration"""
    
    try:
        from pinecone import Pinecone
        
        api_key = os.getenv("PINECONE_API_KEY")
        index_name = os.getenv("PINECONE_INDEX_NAME", "financial-rag-index")
        
        if not api_key:
            print("❌ Cannot check Pinecone - API key missing")
            return
        
        print("\n🔍 CHECKING PINECONE INDEX...")
        print("-" * 30)
        
        pc = Pinecone(api_key=api_key)
        indexes = pc.list_indexes()
        index_names = [idx.name for idx in indexes.indexes]
        
        if index_name in index_names:
            print(f"✅ Index '{index_name}' exists")
            
            # Get index details
            index = pc.Index(index_name)
            stats = index.describe_index_stats()
            
            print(f"📊 Vector count: {stats.total_vector_count}")
            print(f"📊 Index dimension: {stats.dimension}")
            
            # Check dimension against model
            fastembed_model = os.getenv("FASTEMBED_MODEL", "BAAI/bge-small-en-v1.5")
            model_dimensions = {
                "BAAI/bge-small-en-v1.5": 384,
                "BAAI/bge-base-en-v1.5": 768,
                "BAAI/bge-large-en-v1.5": 1024,
            }
            model_dim = model_dimensions.get(fastembed_model, 384)
            
            if stats.dimension == model_dim:
                print(f"✅ Dimension match: Index={stats.dimension}D, Model={model_dim}D")
            else:
                print(f"❌ Dimension mismatch: Index={stats.dimension}D, Model={model_dim}D")
                print("\n🛠️ FIX REQUIRED:")
                if stats.dimension == 1024:
                    print("   FASTEMBED_MODEL=BAAI/bge-large-en-v1.5")
                elif stats.dimension == 768:
                    print("   FASTEMBED_MODEL=BAAI/bge-base-en-v1.5")
                elif stats.dimension == 384:
                    print("   FASTEMBED_MODEL=BAAI/bge-small-en-v1.5")
                print(f"   PINECONE_DIMENSION={stats.dimension}")
        else:
            print(f"⚠️ Index '{index_name}' does not exist")
            print("   It will be created automatically when you start the app")
            
    except ImportError:
        print("❌ Pinecone library not installed. Run: pip install pinecone-client")
    except Exception as e:
        print(f"❌ Error checking Pinecone: {e}")

def main():
    """Main verification function"""
    
    print("🛠️ FINANCIAL RAG CONFIGURATION CHECKER")
    print("=" * 60)
    print()
    
    # Verify basic configuration
    config_ok = verify_configuration()
    
    # Check Pinecone index if basic config is ok
    if config_ok:
        check_pinecone_index()
    
    print("\n" + "=" * 60)
    if config_ok:
        print("🎉 Ready to start! Run: uvicorn app.main:app --host 0.0.0.0 --port 8000")
    else:
        print("🔧 Fix the issues above before starting the application")

if __name__ == "__main__":
    main()