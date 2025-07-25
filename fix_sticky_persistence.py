#!/usr/bin/env python3
"""
Fix Sticky Message Persistence - Ensure sticky messages work across restarts
"""

import sqlite3
import psycopg2
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def fix_sticky_persistence():
    """Fix sticky message database and persistence"""
    
    logger.info("🔧 Fixing sticky message persistence...")
    
    # 1. Fix SQLite sticky database
    try:
        conn = sqlite3.connect('sticky_messages.db')
        cur = conn.cursor()
        
        # Ensure table has all required columns
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sticky_messages (
                channel_id INTEGER PRIMARY KEY,
                guild_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                message_id INTEGER,
                enabled BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Check current entries
        cur.execute("SELECT COUNT(*) FROM sticky_messages")
        count = cur.fetchone()[0]
        logger.info(f"✅ SQLite sticky messages: {count} entries")
        
        conn.commit()
        conn.close()
        
    except Exception as e:
        logger.error(f"❌ SQLite sticky fix failed: {e}")
    
    # 2. Sync with PostgreSQL
    try:
        pg_conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        pg_cur = pg_conn.cursor()
        
        # Check PostgreSQL sticky messages
        pg_cur.execute("SELECT COUNT(*) FROM sticky_messages")
        pg_count = pg_cur.fetchone()[0]
        logger.info(f"✅ PostgreSQL sticky messages: {pg_count} entries")
        
        # If PostgreSQL has data but SQLite doesn't, sync them
        if pg_count > 0:
            pg_cur.execute("""
                SELECT channel_id, guild_id, content, message_id, enabled 
                FROM sticky_messages
            """)
            pg_data = pg_cur.fetchall()
            
            sqlite_conn = sqlite3.connect('sticky_messages.db')
            sqlite_cur = sqlite_conn.cursor()
            
            for row in pg_data:
                sqlite_cur.execute("""
                    INSERT OR REPLACE INTO sticky_messages 
                    (channel_id, guild_id, content, message_id, enabled)
                    VALUES (?, ?, ?, ?, ?)
                """, row)
            
            sqlite_conn.commit()
            sqlite_conn.close()
            logger.info(f"✅ Synced {len(pg_data)} sticky messages from PostgreSQL to SQLite")
        
        pg_conn.close()
        
    except Exception as e:
        logger.error(f"❌ PostgreSQL sticky sync failed: {e}")
    
    logger.info("🔧 Sticky message persistence fix complete!")

if __name__ == "__main__":
    fix_sticky_persistence()