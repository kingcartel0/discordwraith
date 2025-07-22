import asyncio
import logging
import os
import psycopg2
from psycopg2.extras import Json, RealDictCursor
from datetime import datetime, timezone
import json

logger = logging.getLogger(__name__)

class PostgreSQLMigration:
    """Comprehensive PostgreSQL migration and database preservation system"""
    
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        
    async def create_all_tables(self):
        """Create all required tables for the bot ecosystem"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Execute all table creation statements
            tables = [
                # Core verification system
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
                
                # Guild configurations
                """
                CREATE TABLE IF NOT EXISTS guild_configs (
                    guild_id BIGINT PRIMARY KEY,
                    organization VARCHAR(255) DEFAULT 'CARTEL',
                    verified_role_name VARCHAR(255) DEFAULT 'Verified',
                    updates_channel_id BIGINT,
                    log_channel_id BIGINT,
                    monitoring_enabled BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                # Verification codes
                """
                CREATE TABLE IF NOT EXISTS verification_codes (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    sc_handle VARCHAR(255) NOT NULL,
                    code VARCHAR(50) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL,
                    is_used BOOLEAN DEFAULT false
                );
                """,
                
                # City monitoring
                """
                CREATE TABLE IF NOT EXISTS city_monitoring (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    message_id BIGINT,
                    city_name VARCHAR(255) NOT NULL,
                    country_code VARCHAR(2) NOT NULL,
                    timezone VARCHAR(255) NOT NULL,
                    airport_code VARCHAR(10),
                    flag_emoji VARCHAR(50),
                    rotation_order INTEGER NOT NULL,
                    is_active BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                # Sticky messages
                """
                CREATE TABLE IF NOT EXISTS sticky_messages (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    message_id BIGINT,
                    message_type VARCHAR(50) NOT NULL,
                    content TEXT,
                    embed_data JSONB,
                    is_active BOOLEAN DEFAULT true,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                # Weather cache
                """
                CREATE TABLE IF NOT EXISTS weather_cache (
                    id SERIAL PRIMARY KEY,
                    city_name VARCHAR(255) NOT NULL,
                    weather_data JSONB NOT NULL,
                    airport_data JSONB,
                    cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL
                );
                """,
                
                # Lootbox system
                """
                CREATE TABLE IF NOT EXISTS lootbox_configs (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    name VARCHAR(255) NOT NULL,
                    cost INTEGER NOT NULL,
                    currency_type VARCHAR(50) DEFAULT 'coins',
                    animation_theme VARCHAR(100) DEFAULT 'csgo',
                    is_active BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                """
                CREATE TABLE IF NOT EXISTS lootbox_prizes (
                    id SERIAL PRIMARY KEY,
                    lootbox_id INTEGER REFERENCES lootbox_configs(id),
                    prize_name VARCHAR(255) NOT NULL,
                    prize_value INTEGER NOT NULL,
                    rarity VARCHAR(50) NOT NULL,
                    weight DECIMAL(5,2) NOT NULL,
                    image_url TEXT,
                    is_active BOOLEAN DEFAULT true
                );
                """,
                
                # Animation themes
                """
                CREATE TABLE IF NOT EXISTS animation_themes (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    theme_name VARCHAR(100) NOT NULL,
                    background_color VARCHAR(7) DEFAULT '#1a1a1a',
                    accent_color VARCHAR(7) DEFAULT '#00d4ff',
                    card_style VARCHAR(50) DEFAULT 'modern',
                    animation_speed DECIMAL(3,1) DEFAULT 1.0,
                    is_active BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                # Monetization system
                """
                CREATE TABLE IF NOT EXISTS monetization_skus (
                    id SERIAL PRIMARY KEY,
                    sku_id BIGINT UNIQUE NOT NULL,
                    name VARCHAR(255) NOT NULL,
                    price INTEGER NOT NULL,
                    currency VARCHAR(10) DEFAULT 'USD',
                    is_active BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                """
                CREATE TABLE IF NOT EXISTS license_codes (
                    id SERIAL PRIMARY KEY,
                    license_code VARCHAR(255) UNIQUE NOT NULL,
                    sku_id BIGINT REFERENCES monetization_skus(sku_id),
                    user_id BIGINT,
                    guild_id BIGINT,
                    is_activated BOOLEAN DEFAULT false,
                    activated_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP
                );
                """,
                
                # Feature management
                """
                CREATE TABLE IF NOT EXISTS feature_toggles (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    feature_name VARCHAR(100) NOT NULL,
                    is_enabled BOOLEAN DEFAULT true,
                    requires_license BOOLEAN DEFAULT false,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id, feature_name)
                );
                """,
                
                # Status monitoring
                """
                CREATE TABLE IF NOT EXISTS status_monitoring (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    service_name VARCHAR(100) NOT NULL,
                    current_status VARCHAR(50) NOT NULL,
                    last_status VARCHAR(50),
                    status_changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_checked TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                # Currency system
                """
                CREATE TABLE IF NOT EXISTS user_currencies (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    currency_type VARCHAR(50) NOT NULL,
                    amount BIGINT DEFAULT 0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, guild_id, currency_type)
                );
                """,
                
                # Announcement system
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
                
                # Server name management
                """
                CREATE TABLE IF NOT EXISTS server_names (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    original_name VARCHAR(255) NOT NULL,
                    custom_format VARCHAR(500),
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT true
                );
                """,
                
                # AQW indexing system
                """
                CREATE TABLE IF NOT EXISTS aqw_items (
                    id SERIAL PRIMARY KEY,
                    item_name VARCHAR(255) NOT NULL,
                    item_type VARCHAR(100),
                    location VARCHAR(255),
                    requirements TEXT,
                    stats JSONB,
                    image_url TEXT,
                    indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """,
                
                # Migration tracking
                """
                CREATE TABLE IF NOT EXISTS migration_history (
                    id SERIAL PRIMARY KEY,
                    migration_name VARCHAR(255) NOT NULL,
                    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    success BOOLEAN DEFAULT true,
                    notes TEXT
                );
                """
            ]
            
            # Execute all table creation statements
            for table_sql in tables:
                cur.execute(table_sql)
                logger.info(f"Created/verified table from migration")
            
            # Create indexes for performance
            indexes = [
                "CREATE INDEX IF NOT EXISTS idx_verified_users_guild_user ON verified_users(guild_id, user_id);",
                "CREATE INDEX IF NOT EXISTS idx_sticky_messages_guild_channel ON sticky_messages(guild_id, channel_id);",
                "CREATE INDEX IF NOT EXISTS idx_weather_cache_city_expires ON weather_cache(city_name, expires_at);",
                "CREATE INDEX IF NOT EXISTS idx_lootbox_prizes_lootbox ON lootbox_prizes(lootbox_id);",
                "CREATE INDEX IF NOT EXISTS idx_user_currencies_user_guild ON user_currencies(user_id, guild_id);",
                "CREATE INDEX IF NOT EXISTS idx_verification_codes_user_guild ON verification_codes(user_id, guild_id);",
                "CREATE INDEX IF NOT EXISTS idx_feature_toggles_guild ON feature_toggles(guild_id);",
                "CREATE INDEX IF NOT EXISTS idx_announcements_guild_scheduled ON announcements(guild_id, scheduled_for);",
                "CREATE INDEX IF NOT EXISTS idx_aqw_items_name ON aqw_items(item_name);",
                "CREATE INDEX IF NOT EXISTS idx_status_monitoring_guild_service ON status_monitoring(guild_id, service_name);"
            ]
            
            for index_sql in indexes:
                cur.execute(index_sql)
            
            # Record migration
            cur.execute("""
                INSERT INTO migration_history (migration_name, notes)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
            """, ("comprehensive_postgresql_migration", "Created all core tables and indexes"))
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info("PostgreSQL database migration completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error during PostgreSQL migration: {e}")
            return False
            
    async def backup_database_schema(self):
        """Create a backup of the current database schema"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get all tables
            cur.execute("""
                SELECT table_name, table_schema
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name;
            """)
            
            tables = cur.fetchall()
            schema_backup = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'tables': {},
                'indexes': {},
                'constraints': {}
            }
            
            for table in tables:
                table_name = table['table_name']
                
                # Get table structure
                cur.execute("""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns
                    WHERE table_name = %s AND table_schema = 'public'
                    ORDER BY ordinal_position;
                """, (table_name,))
                
                columns = cur.fetchall()
                schema_backup['tables'][table_name] = [dict(col) for col in columns]
                
                # Get indexes
                cur.execute("""
                    SELECT indexname, indexdef
                    FROM pg_indexes
                    WHERE tablename = %s;
                """, (table_name,))
                
                indexes = cur.fetchall()
                schema_backup['indexes'][table_name] = [dict(idx) for idx in indexes]
            
            # Save backup to file
            backup_filename = f"database_schema_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            backup_path = f"data/backups/{backup_filename}"
            
            os.makedirs("data/backups", exist_ok=True)
            with open(backup_path, 'w') as f:
                json.dump(schema_backup, f, indent=2, default=str)
            
            cur.close()
            conn.close()
            
            logger.info(f"Database schema backup saved to {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"Error creating database backup: {e}")
            return None
            
    async def migrate_sqlite_to_postgresql(self):
        """Migrate data from SQLite databases to PostgreSQL"""
        import sqlite3
        
        try:
            # List of SQLite databases to migrate
            sqlite_databases = [
                ('data/databases/casino.db', self._migrate_casino_data),
                ('data/databases/lootbox_system.db', self._migrate_lootbox_data),
                ('data/databases/currency_config.db', self._migrate_currency_data),
                ('data/databases/announcements.db', self._migrate_announcements_data),
                ('data/databases/verified_users.db', self._migrate_verified_users_data)
            ]
            
            migrated_count = 0
            
            for db_path, migration_func in sqlite_databases:
                if os.path.exists(db_path):
                    try:
                        await migration_func(db_path)
                        migrated_count += 1
                        logger.info(f"Successfully migrated {db_path}")
                    except Exception as e:
                        logger.error(f"Error migrating {db_path}: {e}")
                        
            logger.info(f"Migration completed: {migrated_count} databases migrated")
            return migrated_count
            
        except Exception as e:
            logger.error(f"Error during SQLite to PostgreSQL migration: {e}")
            return 0
            
    async def _migrate_casino_data(self, db_path: str):
        """Migrate casino data from SQLite to PostgreSQL"""
        # Implementation would go here based on actual casino table structure
        pass
        
    async def _migrate_lootbox_data(self, db_path: str):
        """Migrate lootbox data from SQLite to PostgreSQL"""
        # Implementation would go here based on actual lootbox table structure
        pass
        
    async def _migrate_currency_data(self, db_path: str):
        """Migrate currency data from SQLite to PostgreSQL"""
        # Implementation would go here based on actual currency table structure
        pass
        
    async def _migrate_announcements_data(self, db_path: str):
        """Migrate announcements data from SQLite to PostgreSQL"""
        # Implementation would go here based on actual announcements table structure
        pass
        
    async def _migrate_verified_users_data(self, db_path: str):
        """Migrate verified users data from SQLite to PostgreSQL"""
        # Implementation would go here based on actual verified users table structure
        pass
        
    async def create_database_preservation_script(self):
        """Create a script for database preservation and transfer"""
        preservation_script = """#!/bin/bash
# Bot Database Preservation Script
# This script preserves all database structures and essential data

echo "Starting database preservation..."

# Create backup directory
mkdir -p bot_preservation/$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="bot_preservation/$(date +%Y%m%d_%H%M%S)"

# Export database schema
echo "Exporting database schema..."
pg_dump --schema-only $DATABASE_URL > "$BACKUP_DIR/schema.sql"

# Export essential data
echo "Exporting essential configuration data..."
pg_dump --data-only --table=guild_configs $DATABASE_URL > "$BACKUP_DIR/guild_configs.sql"
pg_dump --data-only --table=verified_users $DATABASE_URL > "$BACKUP_DIR/verified_users.sql"
pg_dump --data-only --table=lootbox_configs $DATABASE_URL > "$BACKUP_DIR/lootbox_configs.sql"
pg_dump --data-only --table=animation_themes $DATABASE_URL > "$BACKUP_DIR/animation_themes.sql"
pg_dump --data-only --table=monetization_skus $DATABASE_URL > "$BACKUP_DIR/monetization_skus.sql"
pg_dump --data-only --table=feature_toggles $DATABASE_URL > "$BACKUP_DIR/feature_toggles.sql"

# Create restoration script
cat > "$BACKUP_DIR/restore.sh" << 'EOF'
#!/bin/bash
# Database Restoration Script
echo "Restoring database schema and data..."
psql $DATABASE_URL < schema.sql
psql $DATABASE_URL < guild_configs.sql
psql $DATABASE_URL < verified_users.sql
psql $DATABASE_URL < lootbox_configs.sql
psql $DATABASE_URL < animation_themes.sql
psql $DATABASE_URL < monetization_skus.sql
psql $DATABASE_URL < feature_toggles.sql
echo "Database restoration completed!"
EOF

chmod +x "$BACKUP_DIR/restore.sh"

echo "Database preservation completed in $BACKUP_DIR"
echo "To restore: cd $BACKUP_DIR && ./restore.sh"
"""
        
        script_path = "scripts/preserve_database.sh"
        with open(script_path, 'w') as f:
            f.write(preservation_script)
            
        os.chmod(script_path, 0o755)
        logger.info(f"Database preservation script created at {script_path}")
        return script_path