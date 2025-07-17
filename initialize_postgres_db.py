
#!/usr/bin/env python3
"""
Initialize PostgreSQL database with all required tables for the bot
"""

import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_database_tables():
    """Create all required tables for the bot"""
    database_url = os.environ.get('DATABASE_URL')
    
    if not database_url:
        logger.error("DATABASE_URL environment variable not found")
        return False
    
    try:
        conn = psycopg2.connect(database_url)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # Guild configuration table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS guild_config (
                guild_id BIGINT PRIMARY KEY,
                organization TEXT,
                verified_role_name TEXT,
                log_channel_id BIGINT,
                updates_channel_id BIGINT,
                lifecycle_channel_id BIGINT,
                confirmation_channel_id BIGINT,
                command_prefix TEXT DEFAULT '!',
                enable_verification BOOLEAN DEFAULT true,
                enable_monitoring BOOLEAN DEFAULT true,
                enable_logging BOOLEAN DEFAULT true,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Verification codes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS verification_codes (
                discord_id BIGINT PRIMARY KEY,
                sc_handle TEXT NOT NULL,
                verification_code TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL
            )
        ''')
        
        # Verified users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS verified_users (
                discord_id BIGINT PRIMARY KEY,
                sc_handle TEXT NOT NULL UNIQUE,
                organization TEXT NOT NULL,
                verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Bot managers table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bot_managers (
                id SERIAL PRIMARY KEY,
                user_id BIGINT UNIQUE NOT NULL,
                added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                added_by TEXT DEFAULT 'system'
            )
        ''')
        
        # Licensing system tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS licenses (
                id SERIAL PRIMARY KEY,
                serial_code TEXT UNIQUE NOT NULL,
                guild_id BIGINT NULL,
                is_active BOOLEAN DEFAULT true,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                activated_at TIMESTAMP NULL,
                expires_at TIMESTAMP NULL
            )
        ''')
        
        # Prize confirmations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS prize_confirmations (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                guild_id BIGINT NOT NULL,
                prize_name TEXT NOT NULL,
                confirmed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Lootbox daily limits table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lootbox_daily_limits (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                guild_id BIGINT NOT NULL,
                lootbox_id INTEGER NOT NULL,
                opens_today INTEGER DEFAULT 0,
                last_reset_date DATE DEFAULT CURRENT_DATE,
                UNIQUE(user_id, guild_id, lootbox_id)
            )
        ''')
        
        # Persistent messages table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS persistent_messages (
                id SERIAL PRIMARY KEY,
                message_id BIGINT UNIQUE NOT NULL,
                channel_id BIGINT NOT NULL,
                guild_id BIGINT NOT NULL,
                view_type TEXT NOT NULL,
                embed_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create indexes for better performance
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_guild_config_guild_id ON guild_config(guild_id);
            CREATE INDEX IF NOT EXISTS idx_verification_codes_discord_id ON verification_codes(discord_id);
            CREATE INDEX IF NOT EXISTS idx_verified_users_discord_id ON verified_users(discord_id);
            CREATE INDEX IF NOT EXISTS idx_bot_managers_user_id ON bot_managers(user_id);
            CREATE INDEX IF NOT EXISTS idx_licenses_serial_code ON licenses(serial_code);
            CREATE INDEX IF NOT EXISTS idx_prize_confirmations_user_id ON prize_confirmations(user_id);
            CREATE INDEX IF NOT EXISTS idx_lootbox_daily_limits_user_guild ON lootbox_daily_limits(user_id, guild_id);
            CREATE INDEX IF NOT EXISTS idx_persistent_messages_guild_id ON persistent_messages(guild_id);
        ''')
        
        # Create trigger function for updating timestamps
        cursor.execute('''
            CREATE OR REPLACE FUNCTION update_timestamp()
            RETURNS TRIGGER AS $$
            BEGIN
                NEW.updated_at = CURRENT_TIMESTAMP;
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;
        ''')
        
        # Create triggers
        cursor.execute('''
            DROP TRIGGER IF EXISTS update_guild_config_timestamp ON guild_config;
            CREATE TRIGGER update_guild_config_timestamp
            BEFORE UPDATE ON guild_config
            FOR EACH ROW EXECUTE FUNCTION update_timestamp();
        ''')
        
        cursor.execute('''
            DROP TRIGGER IF EXISTS update_persistent_messages_timestamp ON persistent_messages;
            CREATE TRIGGER update_persistent_messages_timestamp
            BEFORE UPDATE ON persistent_messages
            FOR EACH ROW EXECUTE FUNCTION update_timestamp();
        ''')
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info("✅ Database tables created successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error creating database tables: {e}")
        return False

def test_database_connection():
    """Test the database connection"""
    database_url = os.environ.get('DATABASE_URL')
    
    if not database_url:
        logger.error("DATABASE_URL environment variable not found")
        return False
    
    try:
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if result:
            logger.info("✅ Database connection successful!")
            return True
        else:
            logger.error("❌ Database connection failed - no result")
            return False
            
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        return False

if __name__ == "__main__":
    print("🔧 Initializing PostgreSQL database for Discord bot...")
    
    # Test connection first
    if test_database_connection():
        # Create tables
        if create_database_tables():
            print("🎉 Database initialization completed successfully!")
        else:
            print("❌ Database initialization failed!")
    else:
        print("❌ Database connection test failed!")
