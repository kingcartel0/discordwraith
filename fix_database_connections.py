#!/usr/bin/env python3
"""
Complete database connection and table initialization script.
This script ensures all required PostgreSQL tables exist and fixes connection issues.
"""

import os
import sys
import logging
import psycopg2
from psycopg2.extras import RealDictCursor
import sqlite3

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Get database URL from environment
DATABASE_URL = os.getenv('DATABASE_URL')

if not DATABASE_URL:
    logger.error("DATABASE_URL environment variable not found")
    sys.exit(1)

def get_postgres_connection():
    """Get PostgreSQL database connection"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        return conn
    except Exception as e:
        logger.error(f"PostgreSQL connection failed: {e}")
        return None

def create_all_required_tables():
    """Create all required PostgreSQL tables for the bot"""
    conn = get_postgres_connection()
    if not conn:
        return False
    
    try:
        cur = conn.cursor()
        
        # SQL for all required tables
        tables_sql = [
            # Verified users table
            """
            CREATE TABLE IF NOT EXISTS verified_users (
                id SERIAL PRIMARY KEY,
                discord_id BIGINT UNIQUE NOT NULL,
                guild_id BIGINT NOT NULL,
                sc_handle VARCHAR(255) NOT NULL,
                organization VARCHAR(255) NOT NULL,
                verification_code VARCHAR(50),
                verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_checked TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT true
            );
            """,
            
            # Currency system tables
            """
            CREATE TABLE IF NOT EXISTS currency_configs (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                currency_name VARCHAR(100) NOT NULL DEFAULT 'credits',
                symbol VARCHAR(10) NOT NULL DEFAULT '⭐',
                default_amount INTEGER DEFAULT 1000,
                max_amount BIGINT DEFAULT 999999999,
                daily_bonus INTEGER DEFAULT 100,
                is_enabled BOOLEAN DEFAULT true,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(guild_id, currency_name)
            );
            """,
            
            """
            CREATE TABLE IF NOT EXISTS user_currencies (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                guild_id BIGINT NOT NULL,
                currency_type VARCHAR(50) NOT NULL DEFAULT 'credits',
                amount BIGINT DEFAULT 1000,
                last_daily_claim TIMESTAMP,
                total_earned BIGINT DEFAULT 0,
                total_spent BIGINT DEFAULT 0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, guild_id, currency_type)
            );
            """,
            
            # Casino system tables
            """
            CREATE TABLE IF NOT EXISTS casino_games (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                guild_id BIGINT NOT NULL,
                game_type VARCHAR(50) NOT NULL,
                bet_amount BIGINT NOT NULL,
                result_amount BIGINT NOT NULL,
                game_result TEXT,
                played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            
            """
            CREATE TABLE IF NOT EXISTS casino_authorization (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                user_id BIGINT NOT NULL,
                authorized_by BIGINT NOT NULL,
                authorized_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT true,
                UNIQUE(guild_id, user_id)
            );
            """,
            
            # Crypto systems tables  
            """
            CREATE TABLE IF NOT EXISTS crypto_wallets (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                guild_id BIGINT NOT NULL,
                wallet_address VARCHAR(255) NOT NULL,
                wallet_type VARCHAR(50) NOT NULL,
                balance DECIMAL(20,8) DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, guild_id, wallet_type)
            );
            """,
            
            """
            CREATE TABLE IF NOT EXISTS crypto_transactions (
                id SERIAL PRIMARY KEY,
                from_user_id BIGINT,
                to_user_id BIGINT,
                guild_id BIGINT NOT NULL,
                amount DECIMAL(20,8) NOT NULL,
                transaction_type VARCHAR(50) NOT NULL,
                transaction_hash VARCHAR(255),
                status VARCHAR(20) DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            
            """
            CREATE TABLE IF NOT EXISTS crypto_gift_drops (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                channel_id BIGINT NOT NULL,
                created_by BIGINT NOT NULL,
                total_amount DECIMAL(20,8) NOT NULL,
                participants_limit INTEGER DEFAULT 10,
                current_participants INTEGER DEFAULT 0,
                expiry_time TIMESTAMP,
                status VARCHAR(20) DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            
            # Persistent views for Discord UI
            """
            CREATE TABLE IF NOT EXISTS persistent_views (
                id SERIAL PRIMARY KEY,
                view_type VARCHAR(100) NOT NULL,
                guild_id BIGINT NOT NULL,
                channel_id BIGINT NOT NULL,
                message_id BIGINT NOT NULL,
                view_data JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                is_active BOOLEAN DEFAULT true
            );
            """,
            
            # Licensing system
            """
            CREATE TABLE IF NOT EXISTS bot_licenses (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT UNIQUE NOT NULL,
                license_key VARCHAR(255) UNIQUE NOT NULL,
                license_type VARCHAR(50) NOT NULL DEFAULT 'trial',
                issued_to VARCHAR(255),
                issued_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                is_active BOOLEAN DEFAULT true,
                features JSONB DEFAULT '{}',
                usage_stats JSONB DEFAULT '{}'
            );
            """,
            
            # Lootbox system tables
            """
            CREATE TABLE IF NOT EXISTS lootbox_items (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                item_name VARCHAR(255) NOT NULL,
                item_type VARCHAR(100) NOT NULL,
                rarity VARCHAR(50) NOT NULL,
                value INTEGER DEFAULT 0,
                description TEXT,
                image_url VARCHAR(500),
                drop_rate DECIMAL(5,4) DEFAULT 0.1000,
                is_active BOOLEAN DEFAULT true,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            
            """
            CREATE TABLE IF NOT EXISTS lootbox_openings (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                guild_id BIGINT NOT NULL,
                box_type VARCHAR(100) NOT NULL,
                items_received JSONB NOT NULL,
                total_value INTEGER DEFAULT 0,
                opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            
            # Star Citizen specific tables
            """
            CREATE TABLE IF NOT EXISTS sc_ship_tracking (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                guild_id BIGINT NOT NULL,
                ship_name VARCHAR(255) NOT NULL,
                ship_price DECIMAL(12,2),
                track_type VARCHAR(50) NOT NULL,
                threshold_price DECIMAL(12,2),
                is_active BOOLEAN DEFAULT true,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            
            """
            CREATE TABLE IF NOT EXISTS sc_update_tracking (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                channel_id BIGINT NOT NULL,
                update_type VARCHAR(100) NOT NULL,
                last_update_id VARCHAR(255),
                is_active BOOLEAN DEFAULT true,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            
            # Monitoring and logging tables
            """
            CREATE TABLE IF NOT EXISTS system_logs (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT,
                log_level VARCHAR(20) NOT NULL,
                component VARCHAR(100) NOT NULL,
                message TEXT NOT NULL,
                details JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            
            """
            CREATE TABLE IF NOT EXISTS error_tracking (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT,
                error_type VARCHAR(100) NOT NULL,
                error_message TEXT NOT NULL,
                stack_trace TEXT,
                user_id BIGINT,
                command_name VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP,
                is_resolved BOOLEAN DEFAULT false
            );
            """
        ]
        
        # Execute all table creation SQL
        for table_sql in tables_sql:
            cur.execute(table_sql)
            logger.info(f"Table created/verified: {table_sql.split('IF NOT EXISTS')[1].split('(')[0].strip()}")
        
        # Create indexes for better performance
        indexes_sql = [
            "CREATE INDEX IF NOT EXISTS idx_verified_users_discord_id ON verified_users(discord_id);",
            "CREATE INDEX IF NOT EXISTS idx_verified_users_guild_id ON verified_users(guild_id);",
            "CREATE INDEX IF NOT EXISTS idx_user_currencies_user_guild ON user_currencies(user_id, guild_id);",
            "CREATE INDEX IF NOT EXISTS idx_casino_games_user_id ON casino_games(user_id);",
            "CREATE INDEX IF NOT EXISTS idx_persistent_views_guild_channel ON persistent_views(guild_id, channel_id);",
            "CREATE INDEX IF NOT EXISTS idx_system_logs_created_at ON system_logs(created_at);",
            "CREATE INDEX IF NOT EXISTS idx_error_tracking_guild_created ON error_tracking(guild_id, created_at);"
        ]
        
        for index_sql in indexes_sql:
            cur.execute(index_sql)
        
        conn.commit()
        logger.info("✅ All database tables and indexes created successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error creating tables: {e}")
        conn.rollback()
        return False
    finally:
        if conn:
            cur.close()
            conn.close()

def insert_default_data():
    """Insert default configuration data"""
    conn = get_postgres_connection()
    if not conn:
        return False
    
    try:
        cur = conn.cursor()
        
        # Insert default currency configs if none exist
        cur.execute("SELECT COUNT(*) FROM currency_configs")
        if cur.fetchone()[0] == 0:
            default_currencies = [
                (0, 'credits', '⭐', 1000, 999999999, 100),
                (0, 'tokens', '🪙', 50, 100000, 25),
                (0, 'gems', '💎', 10, 10000, 5)
            ]
            
            cur.executemany("""
                INSERT INTO currency_configs (guild_id, currency_name, symbol, default_amount, max_amount, daily_bonus)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (guild_id, currency_name) DO NOTHING
            """, default_currencies)
            
            logger.info("✅ Default currency configurations inserted")
        
        conn.commit()
        return True
        
    except Exception as e:
        logger.error(f"Error inserting default data: {e}")
        conn.rollback()
        return False
    finally:
        if conn:
            cur.close()
            conn.close()

def test_database_connections():
    """Test all database connections and operations"""
    logger.info("Testing PostgreSQL connection...")
    
    conn = get_postgres_connection()
    if not conn:
        logger.error("❌ PostgreSQL connection failed")
        return False
    
    try:
        cur = conn.cursor()
        
        # Test basic operations
        cur.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public'")
        table_count = cur.fetchone()[0]
        logger.info(f"✅ PostgreSQL connected - {table_count} tables found")
        
        # Test inserting and reading data
        test_guild_id = 123456789
        cur.execute("""
            INSERT INTO currency_configs (guild_id, currency_name, symbol, default_amount)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (guild_id, currency_name) DO UPDATE SET
            default_amount = EXCLUDED.default_amount
        """, (test_guild_id, 'test_credits', '🧪', 1000))
        
        cur.execute("""
            SELECT currency_name, symbol, default_amount 
            FROM currency_configs 
            WHERE guild_id = %s AND currency_name = %s
        """, (test_guild_id, 'test_credits'))
        
        result = cur.fetchone()
        if result:
            logger.info(f"✅ Database read/write test passed: {result}")
            
            # Clean up test data
            cur.execute("DELETE FROM currency_configs WHERE guild_id = %s AND currency_name = %s", 
                       (test_guild_id, 'test_credits'))
        
        conn.commit()
        return True
        
    except Exception as e:
        logger.error(f"❌ Database test failed: {e}")
        return False
    finally:
        if conn:
            cur.close()
            conn.close()

def migrate_sqlite_to_postgres():
    """Migrate existing SQLite data to PostgreSQL if needed"""
    sqlite_files = [
        'verified_users.db', 'currency_config.db', 'fake_currency.db',
        'casino.db', 'casino_auth.db', 'crypto_gifting.db',
        'crypto_gift_drops.db', 'lootbox_system.db'
    ]
    
    migrated_count = 0
    
    for sqlite_file in sqlite_files:
        if os.path.exists(sqlite_file):
            logger.info(f"Found SQLite file: {sqlite_file}")
            # Add specific migration logic here if needed
            migrated_count += 1
    
    if migrated_count > 0:
        logger.info(f"📦 Found {migrated_count} SQLite files that could be migrated")
    else:
        logger.info("✅ No SQLite files found - using PostgreSQL exclusively")
    
    return True

def main():
    """Main execution function"""
    logger.info("🔧 Starting database initialization and connection fix...")
    
    # Check if DATABASE_URL is available
    if not DATABASE_URL:
        logger.error("❌ DATABASE_URL environment variable is required")
        return False
    
    logger.info(f"🔗 Using database: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else 'PostgreSQL'}")
    
    # Step 1: Create all required tables
    if not create_all_required_tables():
        logger.error("❌ Failed to create database tables")
        return False
    
    # Step 2: Insert default data
    if not insert_default_data():
        logger.error("❌ Failed to insert default data")
        return False
    
    # Step 3: Test connections
    if not test_database_connections():
        logger.error("❌ Database connection tests failed")
        return False
    
    # Step 4: Check for SQLite migration opportunities
    migrate_sqlite_to_postgres()
    
    logger.info("✅ Database initialization completed successfully!")
    logger.info("🚀 All database connections should now work properly")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)