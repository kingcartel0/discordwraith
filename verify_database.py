
#!/usr/bin/env python3
"""
Verify PostgreSQL database setup and show table information
"""

import os
import psycopg2
from psycopg2.extras import DictCursor
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def verify_database_setup():
    """Verify all tables exist and show their structure"""
    database_url = os.environ.get('DATABASE_URL')
    
    if not database_url:
        logger.error("DATABASE_URL environment variable not found")
        return False
    
    try:
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        # Get all tables
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        
        tables = cursor.fetchall()
        
        print("📋 Database Tables:")
        for table in tables:
            table_name = table['table_name']
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) as count FROM {table_name}")
            count = cursor.fetchone()['count']
            
            print(f"  ✅ {table_name}: {count} rows")
        
        # Test basic operations
        print("\n🔍 Testing basic operations...")
        
        # Test guild_config table
        cursor.execute("SELECT COUNT(*) FROM guild_config")
        guild_count = cursor.fetchone()[0]
        print(f"  Guild configurations: {guild_count}")
        
        # Test verification tables
        cursor.execute("SELECT COUNT(*) FROM verification_codes")
        code_count = cursor.fetchone()[0]
        print(f"  Verification codes: {code_count}")
        
        cursor.execute("SELECT COUNT(*) FROM verified_users")
        user_count = cursor.fetchone()[0]
        print(f"  Verified users: {user_count}")
        
        cursor.close()
        conn.close()
        
        print("\n✅ Database verification completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Database verification failed: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Verifying PostgreSQL database setup...")
    verify_database_setup()
