#!/usr/bin/env python3
"""
Fix Sticky Message System - Complete Implementation
"""

import os
import psycopg2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv('DATABASE_URL')

def fix_sticky_system():
    """Fix the sticky message system completely"""
    try:
        # Create the proper sticky messages table
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        
        # Drop and recreate table to fix any issues
        cur.execute("DROP TABLE IF EXISTS sticky_messages")
        
        cur.execute("""
            CREATE TABLE sticky_messages (
                channel_id BIGINT PRIMARY KEY,
                content TEXT NOT NULL,
                embed_data JSONB NOT NULL,
                message_id BIGINT,
                guild_id BIGINT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create index for better performance
        cur.execute("CREATE INDEX idx_sticky_messages_guild_id ON sticky_messages(guild_id)")
        
        conn.commit()
        conn.close()
        
        logger.info("✅ Sticky messages database table created successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to fix sticky system: {e}")
        return False

if __name__ == "__main__":
    fix_sticky_system()