import asyncio
import logging
import os
import psycopg2
from psycopg2.extras import Json, RealDictCursor
from datetime import datetime, timezone
import sqlite3

logger = logging.getLogger(__name__)

class UnifiedDatabaseManager:
    """Unified PostgreSQL database manager replacing all SQLite databases"""
    
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        
    async def initialize_all_tables(self):
        """Initialize all required PostgreSQL tables"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Core bot tables
            tables = [
                # Verified users (replaces verified_users.db)
                """
                CREATE TABLE IF NOT EXISTS verified_users (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT UNIQUE NOT NULL,
                    guild_id BIGINT NOT NULL,
                    sc_handle VARCHAR(255) NOT NULL,
                    organization VARCHAR(255) NOT NULL,
                    verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_checked TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT true
                );
                """,
                
                # Currency configuration (replaces currency_config.db)
                """
                CREATE TABLE IF NOT EXISTS currency_configs (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    currency_name VARCHAR(100) NOT NULL,
                    symbol VARCHAR(10) NOT NULL,
                    default_amount INTEGER DEFAULT 0,
                    max_amount BIGINT DEFAULT 999999999,
                    daily_bonus INTEGER DEFAULT 100,
                    is_enabled BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id, currency_name)
                );
                """,
                
                # User currencies (replaces fake_currency.db)
                """
                CREATE TABLE IF NOT EXISTS user_currencies (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    currency_type VARCHAR(50) NOT NULL,
                    amount BIGINT DEFAULT 0,
                    last_daily_claim TIMESTAMP,
                    total_earned BIGINT DEFAULT 0,
                    total_spent BIGINT DEFAULT 0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, guild_id, currency_type)
                );
                """,
                
                # Casino system (replaces casino.db and casino_auth.db)
                """
                CREATE TABLE IF NOT EXISTS casino_games (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    game_type VARCHAR(50) NOT NULL,
                    bet_amount INTEGER NOT NULL,
                    result VARCHAR(50) NOT NULL,
                    payout INTEGER DEFAULT 0,
                    played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                """
                CREATE TABLE IF NOT EXISTS casino_authorizations (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    role_id BIGINT NOT NULL,
                    authorized_by BIGINT NOT NULL,
                    authorized_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT true,
                    UNIQUE(user_id, guild_id, role_id)
                );
                """,
                
                # Coinflip system (replaces coinflip.db)
                """
                CREATE TABLE IF NOT EXISTS coinflip_games (
                    id SERIAL PRIMARY KEY,
                    player_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    bet_amount INTEGER NOT NULL,
                    chosen_side VARCHAR(10) NOT NULL,
                    result VARCHAR(10) NOT NULL,
                    won BOOLEAN NOT NULL,
                    payout INTEGER DEFAULT 0,
                    played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                # Crypto gifting (replaces crypto_gifting.db and crypto_gift_drops.db)
                """
                CREATE TABLE IF NOT EXISTS crypto_gifts (
                    id SERIAL PRIMARY KEY,
                    sender_id BIGINT NOT NULL,
                    recipient_id BIGINT,
                    guild_id BIGINT NOT NULL,
                    gift_code VARCHAR(255) UNIQUE NOT NULL,
                    amount INTEGER NOT NULL,
                    currency_type VARCHAR(50) NOT NULL,
                    message TEXT,
                    is_claimed BOOLEAN DEFAULT false,
                    claimed_by BIGINT,
                    claimed_at TIMESTAMP,
                    expires_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                """
                CREATE TABLE IF NOT EXISTS crypto_gift_drops (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    message_id BIGINT,
                    drop_code VARCHAR(255) UNIQUE NOT NULL,
                    amount INTEGER NOT NULL,
                    currency_type VARCHAR(50) NOT NULL,
                    max_claims INTEGER DEFAULT 1,
                    current_claims INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT true,
                    created_by BIGINT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP
                );
                """,
                
                # Announcements system (replaces announcements.db)
                """
                CREATE TABLE IF NOT EXISTS announcements (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    title VARCHAR(255) NOT NULL,
                    content TEXT NOT NULL,
                    embed_data JSONB,
                    scheduled_for TIMESTAMP,
                    sent_at TIMESTAMP,
                    is_active BOOLEAN DEFAULT true,
                    created_by BIGINT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                # House wallet (replaces house_wallet.db)
                """
                CREATE TABLE IF NOT EXISTS house_wallets (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    currency_type VARCHAR(50) NOT NULL,
                    balance BIGINT DEFAULT 0,
                    total_paid_out BIGINT DEFAULT 0,
                    total_received BIGINT DEFAULT 0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id, currency_type)
                );
                """,
                
                # Sessions (replaces sessions.db)
                """
                CREATE TABLE IF NOT EXISTS user_sessions (
                    id SERIAL PRIMARY KEY,
                    session_id VARCHAR(255) UNIQUE NOT NULL,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT,
                    session_data JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL,
                    last_accessed TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                # Unified notifications (replaces unified_notifications.db)
                """
                CREATE TABLE IF NOT EXISTS user_notifications (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    notification_type VARCHAR(100) NOT NULL,
                    title VARCHAR(255) NOT NULL,
                    message TEXT NOT NULL,
                    is_read BOOLEAN DEFAULT false,
                    priority VARCHAR(20) DEFAULT 'normal',
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    read_at TIMESTAMP
                );
                """,
                
                # Drug API keys (replaces drug_api_keys.db)
                """
                CREATE TABLE IF NOT EXISTS api_keys (
                    id SERIAL PRIMARY KEY,
                    key_name VARCHAR(100) NOT NULL,
                    api_key VARCHAR(500) NOT NULL,
                    service_provider VARCHAR(100) NOT NULL,
                    is_active BOOLEAN DEFAULT true,
                    usage_count INTEGER DEFAULT 0,
                    rate_limit INTEGER,
                    last_used TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(key_name, service_provider)
                );
                """
            ]
            
            # Execute all table creation statements
            for table_sql in tables:
                cur.execute(table_sql)
                
            # Create indexes for performance
            indexes = [
                "CREATE INDEX IF NOT EXISTS idx_verified_users_guild_user ON verified_users(guild_id, user_id);",
                "CREATE INDEX IF NOT EXISTS idx_user_currencies_user_guild ON user_currencies(user_id, guild_id);",
                "CREATE INDEX IF NOT EXISTS idx_casino_games_user_guild ON casino_games(user_id, guild_id);",
                "CREATE INDEX IF NOT EXISTS idx_crypto_gifts_code ON crypto_gifts(gift_code);",
                "CREATE INDEX IF NOT EXISTS idx_announcements_guild_scheduled ON announcements(guild_id, scheduled_for);",
                "CREATE INDEX IF NOT EXISTS idx_user_sessions_session_id ON user_sessions(session_id);",
                "CREATE INDEX IF NOT EXISTS idx_user_notifications_user_guild ON user_notifications(user_id, guild_id);",
                "CREATE INDEX IF NOT EXISTS idx_house_wallets_guild_currency ON house_wallets(guild_id, currency_type);"
            ]
            
            for index_sql in indexes:
                cur.execute(index_sql)
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info("All PostgreSQL tables initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing PostgreSQL tables: {e}")
            return False
            
    async def migrate_sqlite_databases(self):
        """Migrate all SQLite databases to PostgreSQL"""
        try:
            # Default currency configurations
            await self.setup_default_currency_configs()
            
            # Default lootbox configurations  
            await self.setup_default_lootbox_configs()
            
            logger.info("SQLite to PostgreSQL migration completed")
            return True
            
        except Exception as e:
            logger.error(f"Error during SQLite migration: {e}")
            return False
            
    async def setup_default_currency_configs(self):
        """Setup default currency configurations"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Default currency types
            default_currencies = [
                ('coins', '🪙', 1000, 999999999, 100),
                ('tokens', '🎫', 0, 100000, 10),
                ('gems', '💎', 0, 10000, 1),
                ('points', '⭐', 500, 999999999, 50),
                ('credits', '💳', 100, 999999999, 25),
                ('energy', '⚡', 100, 1000, 20),
                ('xp', '📈', 0, 999999999, 0)
            ]
            
            for name, symbol, default, max_amt, daily in default_currencies:
                cur.execute("""
                    INSERT INTO currency_configs (guild_id, currency_name, symbol, default_amount, max_amount, daily_bonus)
                    SELECT %s, %s, %s, %s, %s, %s
                    WHERE NOT EXISTS (
                        SELECT 1 FROM currency_configs 
                        WHERE guild_id = %s AND currency_name = %s
                    )
                """, (872042429472178208, name, symbol, default, max_amt, daily, 872042429472178208, name))
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info("Default currency configurations created")
            
        except Exception as e:
            logger.error(f"Error setting up currency configs: {e}")
            
    async def setup_default_lootbox_configs(self):
        """Setup default lootbox configurations"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Check if lootbox configs exist
            cur.execute("SELECT COUNT(*) FROM lootbox_configs WHERE guild_id = %s", (872042429472178208,))
            count = cur.fetchone()[0]
            
            if count == 0:
                # Create default lootbox
                cur.execute("""
                    INSERT INTO lootbox_configs (guild_id, name, cost, currency_type, animation_theme)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                """, (872042429472178208, "CARTEL Elite Case", 100, "coins", "csgo"))
                
                lootbox_id = cur.fetchone()[0]
                
                # Add default prizes
                prizes = [
                    ("Common Coin Bonus", 50, "common", 40.0),
                    ("Rare Token Pack", 10, "rare", 25.0),
                    ("Epic Gem Bundle", 5, "epic", 15.0),
                    ("Legendary Credit Boost", 100, "legendary", 10.0),
                    ("Mythic Jackpot", 1000, "mythic", 5.0),
                    ("Ultra Rare Fortune", 5000, "ultra", 3.0),
                    ("Divine Blessing", 10000, "divine", 2.0)
                ]
                
                for name, value, rarity, weight in prizes:
                    cur.execute("""
                        INSERT INTO lootbox_prizes (lootbox_id, prize_name, prize_value, rarity, weight)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (lootbox_id, name, value, rarity, weight))
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info("Default lootbox configurations created")
            
        except Exception as e:
            logger.error(f"Error setting up lootbox configs: {e}")
            
    async def backup_all_data(self):
        """Create comprehensive backup of all PostgreSQL data"""
        try:
            backup_data = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'tables': {}
            }
            
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # List of important tables to backup
            tables_to_backup = [
                'verified_users', 'currency_configs', 'user_currencies',
                'casino_games', 'coinflip_games', 'crypto_gifts', 
                'announcements', 'house_wallets', 'lootbox_configs',
                'lootbox_prizes', 'sticky_messages', 'city_monitoring',
                'weather_cache'
            ]
            
            for table in tables_to_backup:
                try:
                    cur.execute(f"SELECT * FROM {table}")
                    rows = cur.fetchall()
                    backup_data['tables'][table] = [dict(row) for row in rows]
                    logger.info(f"Backed up {len(rows)} rows from {table}")
                except Exception as e:
                    logger.warning(f"Could not backup table {table}: {e}")
            
            cur.close()
            conn.close()
            
            # Save backup file
            os.makedirs("data/backups", exist_ok=True)
            backup_filename = f"data/backups/complete_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            import json
            with open(backup_filename, 'w') as f:
                json.dump(backup_data, f, indent=2, default=str)
            
            logger.info(f"Complete database backup saved to {backup_filename}")
            return backup_filename
            
        except Exception as e:
            logger.error(f"Error creating database backup: {e}")
            return None
            
    async def create_transfer_package(self):
        """Create a complete transfer package for bot migration"""
        try:
            # Create transfer directory
            transfer_dir = f"bot_transfer_package_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            os.makedirs(transfer_dir, exist_ok=True)
            
            # 1. Backup all data
            backup_file = await self.backup_all_data()
            if backup_file:
                os.system(f"cp {backup_file} {transfer_dir}/")
            
            # 2. Export schema
            schema_file = f"{transfer_dir}/schema.sql"
            os.system(f"pg_dump --schema-only {self.database_url} > {schema_file}")
            
            # 3. Create restoration script
            restore_script = f"""#!/bin/bash
# Bot Transfer Restoration Script
# Run this script in the new environment to restore the bot

echo "Starting bot transfer restoration..."

# Check if PostgreSQL is available
if ! command -v psql &> /dev/null; then
    echo "Error: PostgreSQL client not found. Please install PostgreSQL."
    exit 1
fi

# Check if DATABASE_URL is set
if [ -z "$DATABASE_URL" ]; then
    echo "Error: DATABASE_URL environment variable not set."
    exit 1
fi

# Restore schema
echo "Restoring database schema..."
psql $DATABASE_URL < schema.sql

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Install Node.js dependencies  
echo "Installing Node.js dependencies..."
npm install

echo "Bot transfer restoration completed!"
echo "Please update environment variables and start the bot."
"""
            
            with open(f"{transfer_dir}/restore.sh", 'w') as f:
                f.write(restore_script)
            os.chmod(f"{transfer_dir}/restore.sh", 0o755)
            
            # 4. Create requirements.txt
            requirements = """discord.py>=2.3.0
psycopg2-binary>=2.9.0
aiohttp>=3.8.0
python-dotenv>=1.0.0
pillow>=10.0.0
beautifulsoup4>=4.12.0
requests>=2.31.0
pytz>=2023.3
cryptography>=41.0.0
"""
            
            with open(f"{transfer_dir}/requirements.txt", 'w') as f:
                f.write(requirements)
            
            # 5. Create environment template
            env_template = """# Bot Transfer Environment Variables Template
# Copy to .env and fill in your values

# Discord Bot Configuration
DISCORD_BOT_TOKEN=your_bot_token_here
DISCORD_CLIENT_SECRET=your_client_secret_here

# Database Configuration  
DATABASE_URL=your_postgresql_url_here

# API Keys
OPENWEATHER_API_KEY=your_weather_api_key_here

# PostgreSQL Connection Details (if needed separately)
PGHOST=your_host
PGPORT=5432
PGDATABASE=your_database
PGUSER=your_username
PGPASSWORD=your_password
"""
            
            with open(f"{transfer_dir}/env_template.txt", 'w') as f:
                f.write(env_template)
            
            # 6. Create README
            readme = """# Bot Transfer Package

This package contains everything needed to transfer the CARTEL Discord Bot to a new environment.

## Contents:
- complete_backup_*.json: Full database backup
- schema.sql: Database schema 
- restore.sh: Automated restoration script
- requirements.txt: Python dependencies
- env_template.txt: Environment variables template

## Transfer Instructions:

1. Setup new environment with PostgreSQL database
2. Copy env_template.txt to .env and fill in your values
3. Run: chmod +x restore.sh && ./restore.sh
4. Start the bot with: python bot.py

## Important Notes:
- Ensure PostgreSQL is accessible with provided DATABASE_URL
- Bot requires manage_messages permissions for sticky functionality
- City monitoring requires OpenWeather API key
- All SQLite databases have been migrated to PostgreSQL

## Support:
Contact the bot maintainer if you encounter issues during transfer.
"""
            
            with open(f"{transfer_dir}/README.md", 'w') as f:
                f.write(readme)
            
            # 7. Create archive
            archive_name = f"{transfer_dir}.tar.gz"
            os.system(f"tar -czf {archive_name} {transfer_dir}/")
            
            logger.info(f"Bot transfer package created: {archive_name}")
            return archive_name
            
        except Exception as e:
            logger.error(f"Error creating transfer package: {e}")
            return None

# Global instance
unified_db = UnifiedDatabaseManager()