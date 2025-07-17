
import os
import logging
from pymongo import MongoClient
from datetime import datetime
from typing import Optional, Dict, List, Any
import json

logger = logging.getLogger(__name__)

class MongoDBHandler:
    """MongoDB database handler for the Discord bot"""
    
    def __init__(self):
        self.mongodb_url = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        self.database_name = os.getenv('MONGODB_DATABASE', 'discord_bot')
        self.client = None
        self.db = None
        self._init_connection()
    
    def _init_connection(self):
        """Initialize MongoDB connection"""
        try:
            self.client = MongoClient(self.mongodb_url)
            self.db = self.client[self.database_name]
            
            # Test connection
            self.client.admin.command('ping')
            logger.info(f"✅ MongoDB connected successfully to database: {self.database_name}")
            
            # Create indexes for better performance
            self._create_indexes()
            
        except Exception as e:
            logger.error(f"❌ MongoDB connection failed: {e}")
            self.client = None
            self.db = None
    
    def _create_indexes(self):
        """Create database indexes for better performance"""
        try:
            # Verified users collection indexes
            self.db.verified_users.create_index("discord_id", unique=True)
            self.db.verified_users.create_index("sc_handle")
            self.db.verified_users.create_index("organization")
            
            # Guild configs collection indexes
            self.db.guild_configs.create_index("guild_id", unique=True)
            
            # Lootbox collection indexes
            self.db.lootbox_opens.create_index([("user_id", 1), ("guild_id", 1)])
            self.db.lootbox_daily_limits.create_index([("user_id", 1), ("guild_id", 1), ("lootbox_id", 1)], unique=True)
            
            # Casino collection indexes
            self.db.casino_balances.create_index([("user_id", 1), ("guild_id", 1)], unique=True)
            self.db.casino_transactions.create_index([("user_id", 1), ("created_at", -1)])
            
            logger.info("MongoDB indexes created successfully")
            
        except Exception as e:
            logger.warning(f"Failed to create some MongoDB indexes: {e}")
    
    def is_connected(self) -> bool:
        """Check if MongoDB is connected"""
        return self.client is not None and self.db is not None
    
    def close_connection(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")

# Verified Users Operations
class MongoVerifiedUsers:
    def __init__(self, db_handler: MongoDBHandler):
        self.db = db_handler.db
        self.collection = self.db.verified_users if db_handler.is_connected() else None
    
    def add_verified_user(self, discord_id: int, sc_handle: str, organization: str) -> bool:
        """Add a verified user to MongoDB"""
        if not self.collection:
            return False
        
        try:
            user_data = {
                "discord_id": discord_id,
                "sc_handle": sc_handle,
                "organization": organization,
                "verified_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            self.collection.replace_one(
                {"discord_id": discord_id},
                user_data,
                upsert=True
            )
            
            logger.info(f"Added verified user: Discord ID {discord_id}, SC Handle {sc_handle}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding verified user {discord_id}: {e}")
            return False
    
    def get_verified_user(self, discord_id: int) -> Optional[Dict]:
        """Get verified user by Discord ID"""
        if not self.collection:
            return None
        
        try:
            user = self.collection.find_one({"discord_id": discord_id})
            if user:
                # Convert ObjectId to string for JSON serialization
                user['_id'] = str(user['_id'])
                return user
            return None
            
        except Exception as e:
            logger.error(f"Error getting verified user {discord_id}: {e}")
            return None
    
    def get_verified_user_by_handle(self, sc_handle: str) -> Optional[Dict]:
        """Get verified user by Star Citizen handle"""
        if not self.collection:
            return None
        
        try:
            user = self.collection.find_one(
                {"sc_handle": {"$regex": f"^{sc_handle}$", "$options": "i"}}
            )
            if user:
                user['_id'] = str(user['_id'])
                return user
            return None
            
        except Exception as e:
            logger.error(f"Error getting verified user by handle {sc_handle}: {e}")
            return None
    
    def remove_verified_user(self, discord_id: int) -> bool:
        """Remove verified user"""
        if not self.collection:
            return False
        
        try:
            result = self.collection.delete_one({"discord_id": discord_id})
            if result.deleted_count > 0:
                logger.info(f"Removed verified user: Discord ID {discord_id}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error removing verified user {discord_id}: {e}")
            return False
    
    def get_all_verified_users(self) -> List[Dict]:
        """Get all verified users"""
        if not self.collection:
            return []
        
        try:
            users = list(self.collection.find().sort("verified_at", -1))
            for user in users:
                user['_id'] = str(user['_id'])
            return users
            
        except Exception as e:
            logger.error(f"Error getting all verified users: {e}")
            return []

# Guild Configuration Operations
class MongoGuildConfig:
    def __init__(self, db_handler: MongoDBHandler):
        self.db = db_handler.db
        self.collection = self.db.guild_configs if db_handler.is_connected() else None
    
    def save_guild_config(self, guild_id: int, config: Dict) -> bool:
        """Save guild configuration"""
        if not self.collection:
            return False
        
        try:
            config_data = {
                "guild_id": guild_id,
                "updated_at": datetime.utcnow(),
                **config
            }
            
            self.collection.replace_one(
                {"guild_id": guild_id},
                config_data,
                upsert=True
            )
            
            logger.info(f"Saved guild config for guild {guild_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving guild config for {guild_id}: {e}")
            return False
    
    def get_guild_config(self, guild_id: int) -> Optional[Dict]:
        """Get guild configuration"""
        if not self.collection:
            return None
        
        try:
            config = self.collection.find_one({"guild_id": guild_id})
            if config:
                config['_id'] = str(config['_id'])
                return config
            return None
            
        except Exception as e:
            logger.error(f"Error getting guild config for {guild_id}: {e}")
            return None

# Lootbox Operations
class MongoLootbox:
    def __init__(self, db_handler: MongoDBHandler):
        self.db = db_handler.db
        self.opens_collection = self.db.lootbox_opens if db_handler.is_connected() else None
        self.limits_collection = self.db.lootbox_daily_limits if db_handler.is_connected() else None
    
    def record_lootbox_open(self, user_id: int, guild_id: int, lootbox_id: int, prize_data: Dict) -> bool:
        """Record a lootbox opening"""
        if not self.opens_collection:
            return False
        
        try:
            open_data = {
                "user_id": user_id,
                "guild_id": guild_id,
                "lootbox_id": lootbox_id,
                "prize_data": prize_data,
                "opened_at": datetime.utcnow()
            }
            
            self.opens_collection.insert_one(open_data)
            logger.info(f"Recorded lootbox open for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error recording lootbox open: {e}")
            return False
    
    def get_daily_opens(self, user_id: int, guild_id: int, lootbox_id: int) -> int:
        """Get daily opens count for user"""
        if not self.limits_collection:
            return 0
        
        try:
            limit_doc = self.limits_collection.find_one({
                "user_id": user_id,
                "guild_id": guild_id,
                "lootbox_id": lootbox_id
            })
            
            if limit_doc:
                # Check if the count is from today
                today = datetime.utcnow().date()
                last_reset = limit_doc.get('last_reset_date', datetime.min.date())
                
                if isinstance(last_reset, datetime):
                    last_reset = last_reset.date()
                
                if last_reset == today:
                    return limit_doc.get('opens_today', 0)
            
            return 0
            
        except Exception as e:
            logger.error(f"Error getting daily opens: {e}")
            return 0
    
    def increment_daily_opens(self, user_id: int, guild_id: int, lootbox_id: int) -> bool:
        """Increment daily opens count"""
        if not self.limits_collection:
            return False
        
        try:
            today = datetime.utcnow().date()
            
            self.limits_collection.update_one(
                {
                    "user_id": user_id,
                    "guild_id": guild_id,
                    "lootbox_id": lootbox_id
                },
                {
                    "$inc": {"opens_today": 1},
                    "$set": {"last_reset_date": today}
                },
                upsert=True
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error incrementing daily opens: {e}")
            return False

# Initialize MongoDB handler
mongodb_handler = MongoDBHandler()
mongo_verified_users = MongoVerifiedUsers(mongodb_handler)
mongo_guild_config = MongoGuildConfig(mongodb_handler)
mongo_lootbox = MongoLootbox(mongodb_handler)
