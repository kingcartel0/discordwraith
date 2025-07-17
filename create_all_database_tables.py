#!/usr/bin/env python3
"""
Create all database tables required for the Discord bot system
"""

import os
import psycopg2
from datetime import datetime

def create_all_tables():
    """Create all database tables required for the bot"""
    
    database_url = os.environ.get('DATABASE_URL')
    if not database_url:
        print("❌ DATABASE_URL not set!")
        return False
    
    try:
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        
        print("🔧 Creating all required database tables...")
        
        # Table creation statements
        tables = [
            # Guild configuration
            ("guild_config", '''
                CREATE TABLE IF NOT EXISTS guild_config (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT UNIQUE NOT NULL,
                    organization TEXT,
                    verified_role_name TEXT,
                    log_channel_id BIGINT,
                    updates_channel_id BIGINT,
                    lifecycle_channel_id BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''),
            
            # Server name rotation system
            ("server_name_config", '''
                CREATE TABLE IF NOT EXISTS server_name_config (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    rotation_enabled BOOLEAN DEFAULT FALSE,
                    rotation_interval_hours INTEGER DEFAULT 1,
                    rotation_mode TEXT DEFAULT 'sequential',
                    current_name_index INTEGER DEFAULT 0,
                    price_refresh_enabled BOOLEAN DEFAULT FALSE,
                    price_refresh_interval_minutes INTEGER DEFAULT 30,
                    last_rotation TIMESTAMP,
                    last_price_refresh TIMESTAMP,
                    backup_original_name TEXT,
                    created_by BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id)
                )
            '''),
            
            ("server_names", '''
                CREATE TABLE IF NOT EXISTS server_names (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    name_text TEXT NOT NULL,
                    name_order INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT TRUE,
                    usage_count INTEGER DEFAULT 0,
                    last_used TIMESTAMP,
                    created_by BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''),
            
            ("name_rotation_history", '''
                CREATE TABLE IF NOT EXISTS name_rotation_history (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    old_name TEXT,
                    new_name TEXT NOT NULL,
                    rotation_type TEXT DEFAULT 'automatic',
                    rotated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    rotated_by BIGINT
                )
            '''),
            
            # Lootbox system
            ("lootbox_configs", '''
                CREATE TABLE IF NOT EXISTS lootbox_configs (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    cost_currency TEXT DEFAULT 'currency',
                    cost_amount REAL DEFAULT 0.001,
                    max_daily_opens INTEGER DEFAULT 10,
                    enabled BOOLEAN DEFAULT TRUE,
                    custom_image_url TEXT,
                    animation_style TEXT DEFAULT 'horizontal_spin',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by BIGINT NOT NULL,
                    UNIQUE(guild_id, name)
                )
            '''),
            
            ("lootbox_prizes", '''
                CREATE TABLE IF NOT EXISTS lootbox_prizes (
                    id SERIAL PRIMARY KEY,
                    lootbox_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    rarity TEXT NOT NULL,
                    prize_type TEXT NOT NULL,
                    prize_value TEXT,
                    custom_image_url TEXT,
                    artwork_path TEXT,
                    weight REAL DEFAULT 1.0,
                    enabled BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id)
                )
            '''),
            
            ("lootbox_daily_limits", '''
                CREATE TABLE IF NOT EXISTS lootbox_daily_limits (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    lootbox_id INTEGER NOT NULL,
                    opens_today INTEGER DEFAULT 0,
                    last_reset_date DATE DEFAULT CURRENT_DATE,
                    UNIQUE(user_id, guild_id, lootbox_id),
                    FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id)
                )
            '''),
            
            ("lootbox_history", '''
                CREATE TABLE IF NOT EXISTS lootbox_history (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    lootbox_id INTEGER NOT NULL,
                    prize_id INTEGER,
                    opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    cost_paid REAL,
                    result_data TEXT,
                    FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id),
                    FOREIGN KEY (prize_id) REFERENCES lootbox_prizes (id)
                )
            '''),
            
            # Prize delivery system
            ("prize_delivery_configs", '''
                CREATE TABLE IF NOT EXISTS prize_delivery_configs (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT UNIQUE NOT NULL,
                    confirmation_channel_id BIGINT,
                    admin_role_id BIGINT,
                    auto_dm_enabled BOOLEAN DEFAULT TRUE,
                    require_screenshots BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''),
            
            ("prize_confirmations", '''
                CREATE TABLE IF NOT EXISTS prize_confirmations (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    prize_name TEXT NOT NULL,
                    prize_type TEXT NOT NULL,
                    prize_value TEXT,
                    screenshot_url TEXT,
                    confirmation_notes TEXT,
                    confirmed_by BIGINT,
                    confirmed_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'pending'
                )
            '''),
            
            # Currency system
            ("currency_configs", '''
                CREATE TABLE IF NOT EXISTS currency_configs (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    currency_name TEXT DEFAULT 'CARTEL Dollars',
                    currency_symbol TEXT DEFAULT '$',
                    currency_emoji TEXT DEFAULT '💰',
                    currency_theme TEXT DEFAULT 'default',
                    custom_currency_emoji TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id)
                )
            '''),
            
            ("fake_currency", '''
                CREATE TABLE IF NOT EXISTS fake_currency (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    currency REAL DEFAULT 0.0,
                    last_daily_bonus TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, guild_id)
                )
            '''),
            
            # Sticky messages system
            ("sticky_messages", '''
                CREATE TABLE IF NOT EXISTS sticky_messages (
                    id SERIAL PRIMARY KEY,
                    channel_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    message_content TEXT NOT NULL,
                    embed_data TEXT,
                    post_interval INTEGER DEFAULT 3600,
                    message_threshold INTEGER DEFAULT 10,
                    is_active BOOLEAN DEFAULT TRUE,
                    is_webhook BOOLEAN DEFAULT FALSE,
                    webhook_name TEXT,
                    webhook_avatar TEXT,
                    last_message_id BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(channel_id, guild_id)
                )
            '''),
            
            ("sticky_message_tracking", '''
                CREATE TABLE IF NOT EXISTS sticky_message_tracking (
                    id SERIAL PRIMARY KEY,
                    channel_id BIGINT NOT NULL,
                    message_count INTEGER DEFAULT 0,
                    last_post_time TIMESTAMP,
                    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(channel_id)
                )
            '''),
            
            # Auto purger system
            ("purger_configs", '''
                CREATE TABLE IF NOT EXISTS purger_configs (
                    id SERIAL PRIMARY KEY,
                    channel_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    purge_interval INTEGER DEFAULT 3600,
                    message_limit INTEGER DEFAULT 100,
                    auto_purge_enabled BOOLEAN DEFAULT FALSE,
                    regex_filter TEXT,
                    exclude_pinned BOOLEAN DEFAULT TRUE,
                    exclude_bots BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(channel_id, guild_id)
                )
            '''),
            
            ("purge_history", '''
                CREATE TABLE IF NOT EXISTS purge_history (
                    id SERIAL PRIMARY KEY,
                    channel_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    purged_by BIGINT NOT NULL,
                    messages_deleted INTEGER DEFAULT 0,
                    purge_type TEXT NOT NULL,
                    filters_applied TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''),
            
            ("manual_purge_logs", '''
                CREATE TABLE IF NOT EXISTS manual_purge_logs (
                    id SERIAL PRIMARY KEY,
                    channel_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    purged_by BIGINT NOT NULL,
                    messages_deleted INTEGER DEFAULT 0,
                    purge_type TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''),
            
            # Persistent messages for views
            ("persistent_messages", '''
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
            '''),
            
            # Licensing system
            ("licenses", '''
                CREATE TABLE IF NOT EXISTS licenses (
                    id SERIAL PRIMARY KEY,
                    license_key TEXT UNIQUE NOT NULL,
                    guild_id BIGINT,
                    activated_by BIGINT,
                    activated_at TIMESTAMP,
                    expires_at TIMESTAMP,
                    license_type TEXT DEFAULT 'premium',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE
                )
            '''),
        ]
        
        # Create all tables
        created_count = 0
        for table_name, create_sql in tables:
            try:
                cursor.execute(create_sql)
                print(f"✅ Created/verified table: {table_name}")
                created_count += 1
            except Exception as e:
                print(f"❌ Error creating table {table_name}: {e}")
        
        # Create indexes for better performance
        indexes = [
            'CREATE INDEX IF NOT EXISTS idx_guild_config_guild_id ON guild_config(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_server_name_config_guild_id ON server_name_config(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_server_names_guild_id ON server_names(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_lootbox_configs_guild_id ON lootbox_configs(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_lootbox_prizes_lootbox_id ON lootbox_prizes(lootbox_id)',
            'CREATE INDEX IF NOT EXISTS idx_lootbox_daily_limits_user_guild ON lootbox_daily_limits(user_id, guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_lootbox_history_user_guild ON lootbox_history(user_id, guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_persistent_messages_guild_id ON persistent_messages(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_sticky_messages_channel_id ON sticky_messages(channel_id)',
            'CREATE INDEX IF NOT EXISTS idx_purger_configs_channel_id ON purger_configs(channel_id)',
            'CREATE INDEX IF NOT EXISTS idx_fake_currency_user_guild ON fake_currency(user_id, guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_currency_configs_guild_id ON currency_configs(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_prize_delivery_configs_guild_id ON prize_delivery_configs(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_prize_confirmations_guild_id ON prize_confirmations(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_sticky_message_tracking_channel_id ON sticky_message_tracking(channel_id)',
            'CREATE INDEX IF NOT EXISTS idx_purge_history_channel_id ON purge_history(channel_id)',
            'CREATE INDEX IF NOT EXISTS idx_name_rotation_history_guild_id ON name_rotation_history(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_licenses_guild_id ON licenses(guild_id)',
        ]
        
        index_count = 0
        for index_sql in indexes:
            try:
                cursor.execute(index_sql)
                index_count += 1
            except Exception as e:
                print(f"⚠️ Index creation warning: {e}")
        
        conn.commit()
        print(f"\n🎉 Database setup completed successfully!")
        print(f"📊 Tables created/verified: {created_count}")
        print(f"🔍 Indexes created: {index_count}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database setup failed: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    success = create_all_tables()
    if success:
        print("\n✅ All database tables are ready!")
    else:
        print("\n❌ Database setup failed")