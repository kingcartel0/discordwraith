import discord
import psycopg2
import os
import logging
from typing import Optional, Dict, Any
import json

logger = logging.getLogger(__name__)

class PersistentViewManager:
    """Manages persistent views and embeds across bot restarts"""
    
    def __init__(self):
        self.db_url = os.environ.get('DATABASE_URL')
        self._init_database()
    
    def _init_database(self):
        """Initialize the database tables for persistent views"""
        try:
            with psycopg2.connect(self.db_url) as conn:
                with conn.cursor() as cursor:
                    # Create table for storing persistent messages
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS persistent_messages (
                            id SERIAL PRIMARY KEY,
                            message_id BIGINT UNIQUE NOT NULL,
                            channel_id BIGINT NOT NULL,
                            guild_id BIGINT NOT NULL,
                            view_type TEXT NOT NULL,
                            embed_data TEXT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    
                    # Create index for faster lookups
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS idx_persistent_messages_guild_id 
                        ON persistent_messages(guild_id)
                    """)
                    
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS idx_persistent_messages_view_type 
                        ON persistent_messages(view_type)
                    """)
                    
                    conn.commit()
                    logger.info("Persistent views database initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing persistent views database: {e}")
    
    def store_persistent_message(self, message_id: int, channel_id: int, guild_id: int, 
                                view_type: str, embed_data: Dict[str, Any] = None) -> bool:
        """Store a persistent message in the database"""
        try:
            with psycopg2.connect(self.db_url) as conn:
                with conn.cursor() as cursor:
                    embed_json = json.dumps(embed_data) if embed_data else None
                    
                    cursor.execute("""
                        INSERT INTO persistent_messages 
                        (message_id, channel_id, guild_id, view_type, embed_data)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (message_id) 
                        DO UPDATE SET 
                            view_type = EXCLUDED.view_type,
                            embed_data = EXCLUDED.embed_data,
                            updated_at = CURRENT_TIMESTAMP
                    """, (message_id, channel_id, guild_id, view_type, embed_json))
                    
                    conn.commit()
                    logger.info(f"Stored persistent message {message_id} of type {view_type}")
                    return True
        except Exception as e:
            logger.error(f"Error storing persistent message: {e}")
            return False
    
    def get_persistent_messages(self, guild_id: int = None, view_type: str = None) -> list:
        """Get all persistent messages, optionally filtered by guild and/or view type"""
        try:
            with psycopg2.connect(self.db_url) as conn:
                with conn.cursor() as cursor:
                    query = "SELECT * FROM persistent_messages WHERE 1=1"
                    params = []
                    
                    if guild_id:
                        query += " AND guild_id = %s"
                        params.append(guild_id)
                    
                    if view_type:
                        query += " AND view_type = %s"
                        params.append(view_type)
                    
                    query += " ORDER BY created_at DESC"
                    
                    cursor.execute(query, params)
                    rows = cursor.fetchall()
                    
                    # Convert to list of dictionaries
                    columns = [desc[0] for desc in cursor.description]
                    return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            logger.error(f"Error getting persistent messages: {e}")
            return []
    
    def remove_persistent_message(self, message_id: int) -> bool:
        """Remove a persistent message from the database"""
        try:
            with psycopg2.connect(self.db_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        DELETE FROM persistent_messages 
                        WHERE message_id = %s
                    """, (message_id,))
                    
                    conn.commit()
                    logger.info(f"Removed persistent message {message_id}")
                    return True
        except Exception as e:
            logger.error(f"Error removing persistent message: {e}")
            return False
    
    def cleanup_old_messages(self, days: int = 30) -> int:
        """Clean up old persistent messages"""
        try:
            with psycopg2.connect(self.db_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        DELETE FROM persistent_messages 
                        WHERE created_at < NOW() - INTERVAL '%s days'
                    """, (days,))
                    
                    removed_count = cursor.rowcount
                    conn.commit()
                    
                    logger.info(f"Cleaned up {removed_count} old persistent messages")
                    return removed_count
        except Exception as e:
            logger.error(f"Error cleaning up old messages: {e}")
            return 0

# Global instance
persistent_view_manager = PersistentViewManager()