
#!/usr/bin/env python3
"""
Fix sticky message database schema issues - ROBUST VERSION
"""

import os
import psycopg2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv('DATABASE_URL')

def fix_sticky_database():
    """Fix the sticky message database schema robustly"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        
        # First check if table exists
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'sticky_messages'
            );
        """)
        table_exists = cur.fetchone()[0]
        
        if table_exists:
            logger.info("Table exists, dropping and recreating...")
            cur.execute("DROP TABLE IF EXISTS sticky_messages CASCADE")
        
        # Create table with proper TEXT column for embed_data (no JSONB issues)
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
        cur.close()
        conn.close()
        
        logger.info("✅ Sticky messages database fixed successfully")
        
        # Test inserting sample data to verify schema works
        test_conn = psycopg2.connect(DATABASE_URL)
        test_cur = test_conn.cursor()
        
        test_embed_data = '{"title": "Test", "description": "Test sticky"}'
        test_cur.execute("""
            INSERT INTO sticky_messages (channel_id, content, embed_data, guild_id)
            VALUES (%s, %s, %s, %s)
        """, (123456789, "Test content", test_embed_data, 987654321))
        
        test_conn.commit()
        
        # Clean up test data
        test_cur.execute("DELETE FROM sticky_messages WHERE channel_id = %s", (123456789,))
        test_conn.commit()
        test_cur.close()
        test_conn.close()
        
        logger.info("✅ Database schema test passed - sticky messages ready to use")
        return True
        
    except Exception as e:
        logger.error(f"Failed to fix sticky database: {e}")
        logger.exception("Full error traceback:")
        return False

if __name__ == "__main__":
    success = fix_sticky_database()
    if success:
        print("✅ Sticky database fixed successfully - try creating sticky messages now")
    else:
        print("❌ Failed to fix sticky database - check logs above")
