#!/usr/bin/env python3
"""
Sticky Message System
Handles creation, removal, and management of sticky messages
"""

import sqlite3
import asyncio
import os
from typing import Optional, Dict, Any

class StickyMessageSystem:
    def __init__(self, db_path: str = "sticky_messages.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the sticky messages database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sticky_messages (
                    channel_id INTEGER PRIMARY KEY,
                    content TEXT NOT NULL,
                    message_id INTEGER,
                    author_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
    
    async def create_sticky_message(self, channel_id: int, content: str, author_id: int) -> bool:
        """Create or update a sticky message for a channel"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Remove existing sticky message if it exists
                await self.remove_sticky_message(channel_id)
                
                # Insert new sticky message
                conn.execute("""
                    INSERT OR REPLACE INTO sticky_messages 
                    (channel_id, content, author_id) 
                    VALUES (?, ?, ?)
                """, (channel_id, content, author_id))
                conn.commit()
                
            return True
        except Exception as e:
            print(f"Error creating sticky message: {e}")
            return False
    
    async def remove_sticky_message(self, channel_id: int) -> bool:
        """Remove sticky message from a channel"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    "SELECT COUNT(*) FROM sticky_messages WHERE channel_id = ?", 
                    (channel_id,)
                )
                exists = cursor.fetchone()[0] > 0
                
                if exists:
                    conn.execute(
                        "DELETE FROM sticky_messages WHERE channel_id = ?", 
                        (channel_id,)
                    )
                    conn.commit()
                    return True
                else:
                    return False
        except Exception as e:
            print(f"Error removing sticky message: {e}")
            return False
    
    async def get_sticky_message(self, channel_id: int) -> Optional[Dict[str, Any]]:
        """Get sticky message for a channel"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT content, message_id, author_id, created_at 
                    FROM sticky_messages 
                    WHERE channel_id = ?
                """, (channel_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'content': row[0],
                        'message_id': row[1],
                        'author_id': row[2],
                        'created_at': row[3]
                    }
                return None
        except Exception as e:
            print(f"Error getting sticky message: {e}")
            return None
    
    async def update_message_id(self, channel_id: int, message_id: int):
        """Update the message ID for a sticky message"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE sticky_messages 
                    SET message_id = ? 
                    WHERE channel_id = ?
                """, (message_id, channel_id))
                conn.commit()
        except Exception as e:
            print(f"Error updating message ID: {e}")