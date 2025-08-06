#!/usr/bin/env python3
"""
Test script for conversation history functionality
"""
import asyncio
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add the app directory to the Python path
import sys
sys.path.append('.')

from app.services.conversation_history import conversation_history_service
from app.models.schemas import ConversationTurn

async def test_conversation_history():
    """Test the conversation history functionality"""
    
    print("=== Testing Conversation History Functionality ===")
    
    # Test data
    user_id = "test_user_123"
    session_id = "test_session_456"
    
    # Test turn 1
    turn1 = ConversationTurn(
        query="What was the revenue for last year?",
        response="Based on the financial data, the revenue for last year was $1.2 million.",
        timestamp=datetime.utcnow(),
        query_id="query_1",
        confidence_score=0.85,
        processing_time=1.2,
        document_refs=["doc1.pdf", "doc2.pdf"]
    )
    
    # Test turn 2
    turn2 = ConversationTurn(
        query="How about the profit?",
        response="The profit for last year was $300,000, representing a 25% profit margin.",
        timestamp=datetime.utcnow(),
        query_id="query_2",
        confidence_score=0.90,
        processing_time=1.5,
        document_refs=["doc1.pdf"]
    )
    
    try:
        # Test 1: Add first turn
        print("\n1. Testing: Add first conversation turn...")
        success1 = await conversation_history_service.add_turn(user_id, session_id, turn1)
        print(f"   Result: {'✅ Success' if success1 else '❌ Failed'}")
        
        # Test 2: Add second turn
        print("\n2. Testing: Add second conversation turn...")
        success2 = await conversation_history_service.add_turn(user_id, session_id, turn2)
        print(f"   Result: {'✅ Success' if success2 else '❌ Failed'}")
        
        # Test 3: Retrieve conversation history
        print("\n3. Testing: Retrieve conversation history...")
        history = await conversation_history_service.get_conversation_history(user_id, session_id, max_turns=10)
        if history:
            print(f"   Result: ✅ Success - Retrieved {len(history)} turns")
            for i, turn in enumerate(history):
                print(f"      Turn {i+1}: {turn.query[:50]}...")
        else:
            print("   Result: ❌ Failed - No history retrieved")
        
        # Test 4: Get full conversation
        print("\n4. Testing: Get full conversation object...")
        full_conversation = await conversation_history_service.get_full_conversation(user_id, session_id)
        if full_conversation:
            print(f"   Result: ✅ Success - Conversation has {len(full_conversation.turns)} turns")
            print(f"      Created: {full_conversation.created_at}")
            print(f"      Updated: {full_conversation.updated_at}")
        else:
            print("   Result: ❌ Failed - No conversation found")
        
        # Test 5: List user conversations
        print("\n5. Testing: List user conversations...")
        conversations = await conversation_history_service.list_user_conversations(user_id)
        print(f"   Result: ✅ Success - Found {len(conversations)} conversations for user")
        
        # Test 6: Delete conversation
        print("\n6. Testing: Delete conversation...")
        deleted = await conversation_history_service.delete_conversation(user_id, session_id)
        print(f"   Result: {'✅ Success' if deleted else '❌ Failed'}")
        
        # Test 7: Verify deletion
        print("\n7. Testing: Verify conversation was deleted...")
        history_after_delete = await conversation_history_service.get_conversation_history(user_id, session_id)
        if not history_after_delete:
            print("   Result: ✅ Success - Conversation was deleted")
        else:
            print("   Result: ❌ Failed - Conversation still exists")
        
        print("\n=== Test Summary ===")
        print("All conversation history tests completed!")
        
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Check if MongoDB is configured
    if not os.getenv("MONGODB_CONNECTION_STRING"):
        print("❌ MONGODB_CONNECTION_STRING not found in environment variables")
        print("Please add your MongoDB Atlas connection string to the .env file")
        exit(1)
    
    # Run the test
    asyncio.run(test_conversation_history()) 