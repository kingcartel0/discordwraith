#!/usr/bin/env python3
"""
Fix Update Tracker Database Schema
"""

import psycopg2
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def fix_update_database():
    """Create/fix update tracking database tables"""
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Create update_hashes table if not exists
        cur.execute("""
            CREATE TABLE IF NOT EXISTS update_hashes (
                id SERIAL PRIMARY KEY,
                hash_value VARCHAR(255) UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        
        # Create comprehensive updates table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS comprehensive_updates (
                id SERIAL PRIMARY KEY,
                source VARCHAR(100) NOT NULL,
                type VARCHAR(100) NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                version VARCHAR(100),
                price VARCHAR(50),
                url TEXT,
                hash_value VARCHAR(255) UNIQUE,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        
        # Create index for faster lookups
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_update_hashes_value 
            ON update_hashes(hash_value)
        """)
        
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_comprehensive_updates_source 
            ON comprehensive_updates(source, created_at)
        """)
        
        conn.commit()
        cur.close()
        conn.close()
        
        logger.info("✅ Update tracker database schema fixed successfully")
        
        # Test the database
        test_database()
        
    except Exception as e:
        logger.error(f"❌ Error fixing database: {e}")

def test_database():
    """Test database operations"""
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Test hash storage
        test_hash = "test_hash_12345"
        cur.execute("""
            INSERT INTO update_hashes (hash_value) 
            VALUES (%s) 
            ON CONFLICT (hash_value) DO NOTHING
        """, (test_hash,))
        
        # Test hash lookup
        cur.execute("SELECT 1 FROM update_hashes WHERE hash_value = %s", (test_hash,))
        exists = cur.fetchone()
        
        if exists:
            logger.info("✅ Database hash operations working")
        else:
            logger.warning("⚠️ Hash storage test failed")
        
        # Clean up test data
        cur.execute("DELETE FROM update_hashes WHERE hash_value = %s", (test_hash,))
        
        conn.commit()
        cur.close()
        conn.close()
        
    except Exception as e:
        logger.error(f"❌ Database test failed: {e}")

if __name__ == "__main__":
    fix_update_database()