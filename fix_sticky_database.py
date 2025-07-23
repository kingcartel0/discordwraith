
#!/usr/bin/env python3
"""
Fix sticky message database schema issues
"""

import os
import psycopg2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv('DATABASE_URL')

def fix_sticky_database():
    """Fix the sticky message database schema"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        
        # Drop the table and recreate it with proper schema
        logger.info("Dropping existing sticky_messages table...")
        cur.execute("DROP TABLE IF EXISTS sticky_messages CASCADE")
        
        # Create table with proper TEXT column for embed_data
        logger.info("Creating sticky_messages table with proper schema...")
        cur.execute("""
            CREATE TABLE sticky_messages (
                channel_id BIGINT PRIMARY KEY,
                content TEXT NOT NULL,
                embed_data TEXT,
                message_id BIGINT,
                guild_id BIGINT NOT NULL,
                enabled BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes
        cur.execute("CREATE INDEX IF NOT EXISTS idx_sticky_messages_guild_id ON sticky_messages(guild_id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_sticky_messages_enabled ON sticky_messages(enabled)")
        
        conn.commit()
        conn.close()
        
        logger.info("✅ Sticky messages database fixed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to fix sticky database: {e}")
        return False

if __name__ == "__main__":
    fix_sticky_database()
