# app/services/conversation_history.py
import motor.motor_asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging
import json

from app.config import settings
from app.models.schemas import (
    ConversationHistory, ConversationTurn, 
    ConversationHistoryRequest, ConversationHistoryResponse,
    DeleteConversationRequest, DeleteConversationResponse
)

logger = logging.getLogger(__name__)

class ConversationHistoryService:
    """Service for managing conversation history in MongoDB Atlas"""
    
    def __init__(self):
        self.client = None
        self.db = None
        self.collection = None
        self._initialize_mongodb()
    
    def _initialize_mongodb(self):
        """Initialize MongoDB connection"""
        try:
            if not settings.has_mongodb_config:
                logger.warning("MongoDB configuration not found. Conversation history will not be stored.")
                return
            
            # Create async MongoDB client
            self.client = motor.motor_asyncio.AsyncIOMotorClient(
                settings.mongodb_connection_string
            )
            
            # Get database and collection
            self.db = self.client[settings.mongodb_database_name]
            self.collection = self.db[settings.mongodb_collection_name]
            
            logger.info(f"MongoDB Atlas initialized - Database: {settings.mongodb_database_name}, Collection: {settings.mongodb_collection_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize MongoDB Atlas: {e}")
            self.client = None
            self.db = None
            self.collection = None
    
    def _convert_financial_data_for_mongodb(self, financial_data):
        """Convert financial data to MongoDB-compatible format (string keys only)"""
        if not financial_data:
            return None
        
        try:
            # Convert to JSON string and back to ensure all keys are strings
            json_str = json.dumps(financial_data, default=str)
            return json.loads(json_str)
        except Exception as e:
            logger.warning(f"Failed to convert financial data for MongoDB: {e}")
            return None
    
    def _convert_turn_for_mongodb(self, turn: ConversationTurn) -> Dict[str, Any]:
        """Convert a ConversationTurn to MongoDB-compatible format"""
        turn_dict = turn.dict()
        
        # Convert financial_data to MongoDB-compatible format
        if turn_dict.get('financial_data'):
            turn_dict['financial_data'] = self._convert_financial_data_for_mongodb(turn_dict['financial_data'])
        
        return turn_dict
    
    async def add_turn(self, user_id: str, session_id: str, turn: ConversationTurn) -> bool:
        """Add a new turn to an existing conversation or create a new one"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot store conversation turn.")
                return False
            
            # Convert turn to MongoDB-compatible format
            turn_dict = self._convert_turn_for_mongodb(turn)
            
            # Check if conversation exists
            existing_conversation = await self.collection.find_one({
                "user_id": user_id,
                "session_id": session_id
            })
            
            if existing_conversation:
                # Add turn to existing conversation
                result = await self.collection.update_one(
                    {
                        "user_id": user_id,
                        "session_id": session_id
                    },
                    {
                        "$push": {"turns": turn_dict},
                        "$set": {"updated_at": datetime.utcnow()}
                    }
                )
                
                if result.modified_count > 0:
                    logger.info(f"Added turn to existing conversation - User: {user_id}, Session: {session_id}")
                    return True
                else:
                    logger.warning(f"Failed to add turn to existing conversation - User: {user_id}, Session: {session_id}")
                    return False
            else:
                # Create new conversation
                conversation = {
                    "user_id": user_id,
                    "session_id": session_id,
                    "turns": [turn_dict],
                    "created_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
                
                result = await self.collection.insert_one(conversation)
                
                if result.inserted_id:
                    logger.info(f"Created new conversation with turn - User: {user_id}, Session: {session_id}")
                    return True
                else:
                    logger.warning(f"Failed to create new conversation - User: {user_id}, Session: {session_id}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error adding turn to conversation: {e}")
            return False
    
    async def get_conversation_history(self, user_id: str, session_id: str, max_turns: int = 10) -> Optional[List[ConversationTurn]]:
        """Get the most recent turns from a conversation"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot retrieve conversation history.")
                return None
            
            conversation = await self.collection.find_one({
                "user_id": user_id,
                "session_id": session_id
            })
            
            if not conversation:
                logger.info(f"No conversation found - User: {user_id}, Session: {session_id}")
                return None
            
            # Get the most recent turns
            turns_data = conversation.get("turns", [])
            if max_turns and len(turns_data) > max_turns:
                turns_data = turns_data[-max_turns:]
            
            # Convert back to ConversationTurn objects
            turns = []
            for turn_data in turns_data:
                try:
                    turn = ConversationTurn(**turn_data)
                    turns.append(turn)
                except Exception as e:
                    logger.warning(f"Failed to convert turn data: {e}")
                    continue
            
            logger.info(f"Retrieved {len(turns)} turns for conversation - User: {user_id}, Session: {session_id}")
            return turns
            
        except Exception as e:
            logger.error(f"Error retrieving conversation history: {e}")
            return None
    
    async def get_full_conversation(self, user_id: str, session_id: str) -> Optional[ConversationHistory]:
        """Get the full conversation history"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot retrieve full conversation.")
                return None
            
            conversation = await self.collection.find_one({
                "user_id": user_id,
                "session_id": session_id
            })
            
            if not conversation:
                return None
            
            # Convert turns data back to ConversationTurn objects
            turns = []
            for turn_data in conversation.get("turns", []):
                try:
                    turn = ConversationTurn(**turn_data)
                    turns.append(turn)
                except Exception as e:
                    logger.warning(f"Failed to convert turn data: {e}")
                    continue
            
            return ConversationHistory(
                user_id=conversation["user_id"],
                session_id=conversation["session_id"],
                turns=turns,
                created_at=conversation["created_at"],
                updated_at=conversation["updated_at"]
            )
            
        except Exception as e:
            logger.error(f"Error retrieving full conversation: {e}")
            return None
    
    async def delete_conversation(self, user_id: str, session_id: str) -> bool:
        """Delete a conversation"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot delete conversation.")
                return False
            
            result = await self.collection.delete_one({
                "user_id": user_id,
                "session_id": session_id
            })
            
            deleted = result.deleted_count > 0
            if deleted:
                logger.info(f"Deleted conversation - User: {user_id}, Session: {session_id}")
            else:
                logger.info(f"No conversation found to delete - User: {user_id}, Session: {session_id}")
            
            return deleted
            
        except Exception as e:
            logger.error(f"Error deleting conversation: {e}")
            return False
    
    async def list_user_conversations(self, user_id: str) -> List[Dict[str, Any]]:
        """List all conversations for a user"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot list user conversations.")
                return []
            
            cursor = self.collection.find({"user_id": user_id})
            conversations = []
            
            async for conversation in cursor:
                conversations.append({
                    "session_id": conversation["session_id"],
                    "turns_count": len(conversation.get("turns", [])),
                    "created_at": conversation["created_at"],
                    "updated_at": conversation["updated_at"]
                })
            
            logger.info(f"Retrieved {len(conversations)} conversations for user: {user_id}")
            return conversations
            
        except Exception as e:
            logger.error(f"Error listing user conversations: {e}")
            return []
    
    async def cleanup_old_conversations(self, days_old: int = 30) -> int:
        """Delete conversations older than specified days"""
        try:
            if self.collection is None:
                logger.warning("MongoDB not initialized. Cannot cleanup old conversations.")
                return 0
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            result = await self.collection.delete_many({
                "updated_at": {"$lt": cutoff_date}
            })
            
            deleted_count = result.deleted_count
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old conversations (older than {days_old} days)")
            
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up old conversations: {e}")
            return 0
    
    async def close_connection(self):
        """Close MongoDB connection"""
        if self.client is not None:
            self.client.close()
            logger.info("MongoDB connection closed")

# Global instance
conversation_history_service = ConversationHistoryService() 