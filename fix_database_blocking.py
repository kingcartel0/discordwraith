
#!/usr/bin/env python3
"""
Fix database blocking issues that are causing Discord heartbeat failures
"""

import psycopg2
import os
import asyncio
import logging
from contextlib import asynccontextmanager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def fix_database_connections():
    """Fix database connection issues and optimize settings"""
    try:
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            logger.error("DATABASE_URL not found")
            return False
        
        logger.info("🔧 Fixing database connection settings...")
        
        # Connect with optimized settings
        conn = psycopg2.connect(
            database_url,
            connect_timeout=10,
            application_name='discord_bot_fix'
        )
        
        # Set connection to autocommit to prevent transaction blocking
        conn.autocommit = True
        cur = conn.cursor()
        
        # Optimize PostgreSQL settings for Discord bot
        optimizations = [
            "SET statement_timeout = '30s';",
            "SET lock_timeout = '10s';",
            "SET idle_in_transaction_session_timeout = '30s';",
            "SET tcp_keepalives_idle = 600;",
            "SET tcp_keepalives_interval = 30;",
            "SET tcp_keepalives_count = 3;"
        ]
        
        for optimization in optimizations:
            try:
                cur.execute(optimization)
                logger.info(f"✅ Applied: {optimization}")
            except Exception as e:
                logger.warning(f"⚠️ Could not apply {optimization}: {e}")
        
        # Check for long-running queries
        cur.execute("""
            SELECT pid, now() - pg_stat_activity.query_start AS duration, query 
            FROM pg_stat_activity 
            WHERE (now() - pg_stat_activity.query_start) > interval '5 minutes'
            AND state = 'active';
        """)
        
        long_queries = cur.fetchall()
        if long_queries:
            logger.warning(f"⚠️ Found {len(long_queries)} long-running queries")
            for pid, duration, query in long_queries:
                logger.warning(f"PID {pid}: {duration} - {query[:100]}...")
        
        # Kill problematic connections
        cur.execute("""
            SELECT pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE datname = current_database()
            AND pid <> pg_backend_pid()
            AND state in ('idle in transaction', 'idle in transaction (aborted)')
            AND state_change < now() - interval '5 minutes';
        """)
        
        terminated_count = cur.rowcount
        if terminated_count > 0:
            logger.info(f"🔥 Terminated {terminated_count} idle connections")
        
        # Create indexes for frequently accessed tables
        index_queries = [
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_guild_config_guild_id ON guild_config(guild_id);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_server_name_config_guild_id ON server_name_config(guild_id);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_verified_users_user_id ON verified_users(user_id);"
        ]
        
        for index_query in index_queries:
            try:
                cur.execute(index_query)
                logger.info(f"✅ Index created/verified")
            except Exception as e:
                logger.warning(f"⚠️ Index creation failed: {e}")
        
        conn.close()
        logger.info("✅ Database optimization completed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Database fix failed: {e}")
        return False

async def fix_city_monitoring_schema():
    """Fix the city monitoring table schema error"""
    try:
        database_url = os.getenv('DATABASE_URL')
        conn = psycopg2.connect(database_url)
        conn.autocommit = True
        cur = conn.cursor()
        
        logger.info("🔧 Fixing city monitoring table schema...")
        
        # Check if city_monitoring table exists
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'city_monitoring'
            );
        """)
        
        table_exists = cur.fetchone()[0]
        
        if table_exists:
            # Check if channel_id column exists
            cur.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.columns 
                    WHERE table_name = 'city_monitoring' 
                    AND column_name = 'channel_id'
                );
            """)
            
            column_exists = cur.fetchone()[0]
            
            if not column_exists:
                # Add missing channel_id column
                cur.execute("""
                    ALTER TABLE city_monitoring 
                    ADD COLUMN channel_id BIGINT;
                """)
                logger.info("✅ Added missing channel_id column to city_monitoring table")
            else:
                logger.info("✅ channel_id column already exists")
        else:
            # Create the table with proper schema
            cur.execute("""
                CREATE TABLE IF NOT EXISTS city_monitoring (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    message_id BIGINT,
                    current_city_index INTEGER DEFAULT 0,
                    last_rotation TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                );
            """)
            logger.info("✅ Created city_monitoring table with proper schema")
        
        conn.close()
        logger.info("✅ City monitoring schema fix completed")
        return True
        
    except Exception as e:
        logger.error(f"❌ City monitoring schema fix failed: {e}")
        return False

async def main():
    """Main function to fix all database issues"""
    logger.info("🚀 Starting comprehensive database fix...")
    
    # Fix database connections
    db_fix_success = await fix_database_connections()
    
    # Fix city monitoring schema
    schema_fix_success = await fix_city_monitoring_schema()
    
    if db_fix_success and schema_fix_success:
        logger.info("✅ All database fixes completed successfully")
        logger.info("🔄 Restart your Discord bot workflows now")
    else:
        logger.error("❌ Some database fixes failed")
    
    return db_fix_success and schema_fix_success

if __name__ == "__main__":
    asyncio.run(main())
