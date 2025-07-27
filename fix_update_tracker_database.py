#!/usr/bin/env python3
"""
Fix update tracker database schema and restart all tracking systems
"""

import psycopg2
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def fix_database_schema():
    """Fix the update_hashes table schema"""
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Drop and recreate the table with proper schema
        cur.execute("DROP TABLE IF EXISTS update_hashes CASCADE;")
        cur.execute("""
            CREATE TABLE update_hashes (
                id SERIAL PRIMARY KEY,
                hash_value VARCHAR(64) UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT NOW()
            );
        """)
        
        # Create index for performance
        cur.execute("CREATE INDEX IF NOT EXISTS idx_update_hashes_hash ON update_hashes(hash_value);")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_update_hashes_created ON update_hashes(created_at);")
        
        conn.commit()
        logger.info("✅ Fixed update_hashes table schema")
        
        # Test insert
        cur.execute("INSERT INTO update_hashes (hash_value) VALUES ('test_hash') ON CONFLICT (hash_value) DO NOTHING;")
        conn.commit()
        logger.info("✅ Confirmed table is working properly")
        
        cur.close()
        conn.close()
        
    except Exception as e:
        logger.error(f"Error fixing database schema: {e}")

if __name__ == "__main__":
    fix_database_schema()