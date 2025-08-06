#!/usr/bin/env python3
"""
Test script for complete document deletion functionality
"""

import asyncio
import os
import sys
import tempfile
import shutil

# Add the app directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.services.vector_store import VectorStore
from app.services.financial_data_store import financial_data_store_service
from app.models.schemas import CompanyFinancials, Financials

async def test_complete_deletion():
    """Test the complete document deletion functionality"""
    
    print("🧪 Testing Complete Document Deletion...")
    
    # Test data
    test_document_id = "test-delete-doc-123"
    test_filename = "test_delete_document.pdf"
    
    # Create test financial data
    test_companies = [
        CompanyFinancials(
            company_name="Test Delete Company",
            financials=[
                Financials(
                    metric="Revenue",
                    values={"2023": 1000000, "2024": 1200000}
                )
            ]
        )
    ]
    
    # Create test file
    uploads_dir = os.path.join("data", "uploads")
    os.makedirs(uploads_dir, exist_ok=True)
    test_file_path = os.path.join(uploads_dir, f"{test_document_id}_{test_filename}")
    
    try:
        # Create a dummy test file
        with open(test_file_path, "w") as f:
            f.write("Test file content")
        print(f"✅ Created test file: {test_file_path}")
        
        # Test 1: Store financial data
        print("📝 Testing financial data storage...")
        success = await financial_data_store_service.store_financial_data(
            document_id=test_document_id,
            filename=test_filename,
            companies=test_companies
        )
        
        if success:
            print("✅ Successfully stored financial data")
        else:
            print("❌ Failed to store financial data")
            return
        
        # Test 2: Verify financial data exists
        print("📖 Verifying financial data exists...")
        retrieved_data = await financial_data_store_service.get_financial_data(test_document_id)
        
        if retrieved_data:
            print(f"✅ Financial data verified: {retrieved_data.filename}")
        else:
            print("❌ Financial data not found")
            return
        
        # Test 3: Verify file exists
        print("📁 Verifying file exists...")
        if os.path.exists(test_file_path):
            print(f"✅ File verified: {test_file_path}")
        else:
            print("❌ File not found")
            return
        
        # Test 4: Delete financial data
        print("🗑️ Testing financial data deletion...")
        financial_deleted = await financial_data_store_service.delete_financial_data(test_document_id)
        
        if financial_deleted:
            print("✅ Successfully deleted financial data")
        else:
            print("❌ Failed to delete financial data")
        
        # Test 5: Delete file
        print("🗑️ Testing file deletion...")
        try:
            os.remove(test_file_path)
            print("✅ Successfully deleted file")
            file_deleted = True
        except Exception as e:
            print(f"❌ Failed to delete file: {e}")
            file_deleted = False
        
        # Test 6: Verify deletion
        print("🔍 Verifying deletion...")
        retrieved_after_delete = await financial_data_store_service.get_financial_data(test_document_id)
        file_exists_after_delete = os.path.exists(test_file_path)
        
        if retrieved_after_delete is None and not file_exists_after_delete:
            print("✅ All data successfully deleted")
        else:
            print("❌ Some data still exists after deletion")
            if retrieved_after_delete:
                print("  - Financial data still exists")
            if file_exists_after_delete:
                print("  - File still exists")
        
        print("\n🎉 Complete deletion test finished!")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup any remaining test files
        if os.path.exists(test_file_path):
            try:
                os.remove(test_file_path)
                print("🧹 Cleaned up test file")
            except:
                pass

if __name__ == "__main__":
    # Run the test
    asyncio.run(test_complete_deletion()) 