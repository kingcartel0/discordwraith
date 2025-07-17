#!/usr/bin/env python3
"""
Verify all database tables exist and create any missing ones
"""

import os
import psycopg2
from datetime import datetime

def check_and_create_tables():
    """Check for missing tables and create them"""
    
    database_url = os.environ.get('DATABASE_URL')
    if not database_url:
        print("❌ DATABASE_URL not set!")
        return False
    
    try:
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        
        print("🔍 Checking existing database tables...")
        
        # Get all existing tables
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            ORDER BY table_name
        """)
        
        existing_tables = [row[0] for row in cursor.fetchall()]
        print(f"✅ Found {len(existing_tables)} existing tables:")
        for table in existing_tables:
            print(f"   - {table}")
        
        # Define required tables for all systems
        required_tables = {
            # Core bot tables
            'guild_config': '''
                CREATE TABLE guild_config (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT UNIQUE NOT NULL,
                    organization TEXT,
                    verified_role_name TEXT,
                    log_channel_id BIGINT,
                    updates_channel_id BIGINT,
                    lifecycle_channel_id BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''',
            
            # Lootbox system tables (should exist)
            'lootbox_configs': '''
                CREATE TABLE lootbox_configs (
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
            ''',
            
            'lootbox_prizes': '''
                CREATE TABLE lootbox_prizes (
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
            ''',
            
            'lootbox_daily_limits': '''
                CREATE TABLE lootbox_daily_limits (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    lootbox_id INTEGER NOT NULL,
                    opens_today INTEGER DEFAULT 0,
                    last_reset_date DATE DEFAULT CURRENT_DATE,
                    UNIQUE(user_id, guild_id, lootbox_id),
                    FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id)
                )
            ''',
            
            'lootbox_history': '''
                CREATE TABLE lootbox_history (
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
            ''',
            
            # Prize delivery system
            'prize_delivery_configs': '''
                CREATE TABLE prize_delivery_configs (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT UNIQUE NOT NULL,
                    confirmation_channel_id BIGINT,
                    admin_role_id BIGINT,
                    auto_dm_enabled BOOLEAN DEFAULT TRUE,
                    require_screenshots BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''',
            
            'prize_confirmations': '''
                CREATE TABLE prize_confirmations (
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
            ''',
            
            # Currency system
            'currency_configs': '''
                CREATE TABLE currency_configs (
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
            ''',
            
            # Fake currency wallets
            'fake_currency': '''
                CREATE TABLE fake_currency (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    currency REAL DEFAULT 0.0,
                    last_daily_bonus TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, guild_id)
                )
            ''',
            
            # Persistent messages for views
            'persistent_messages': '''
                CREATE TABLE persistent_messages (
                    id SERIAL PRIMARY KEY,
                    message_id BIGINT UNIQUE NOT NULL,
                    channel_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    view_type TEXT NOT NULL,
                    embed_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''',
            
            # Sticky messages system
            'sticky_messages': '''
                CREATE TABLE sticky_messages (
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
            ''',
            
            'sticky_message_tracking': '''
                CREATE TABLE sticky_message_tracking (
                    id SERIAL PRIMARY KEY,
                    channel_id BIGINT NOT NULL,
                    message_count INTEGER DEFAULT 0,
                    last_post_time TIMESTAMP,
                    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''',
            
            # Auto purger system
            'purger_configs': '''
                CREATE TABLE purger_configs (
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
            ''',
            
            'purge_history': '''
                CREATE TABLE purge_history (
                    id SERIAL PRIMARY KEY,
                    channel_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    purged_by BIGINT NOT NULL,
                    messages_deleted INTEGER DEFAULT 0,
                    purge_type TEXT NOT NULL,
                    filters_applied TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''',
            
            # Server name rotation
            'server_name_config': '''
                CREATE TABLE server_name_config (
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
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id)
                )
            ''',
            
            'server_names': '''
                CREATE TABLE server_names (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    name TEXT NOT NULL,
                    order_index INTEGER NOT NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    usage_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id, order_index)
                )
            '''
        }
        
        # Check for missing tables and create them
        created_tables = []
        for table_name, create_sql in required_tables.items():
            if table_name not in existing_tables:
                print(f"📝 Creating missing table: {table_name}")
                try:
                    cursor.execute(create_sql)
                    created_tables.append(table_name)
                except Exception as e:
                    print(f"❌ Error creating table {table_name}: {e}")
                    
        # Create indexes for better performance
        indexes = [
            'CREATE INDEX IF NOT EXISTS idx_lootbox_configs_guild_id ON lootbox_configs(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_lootbox_prizes_lootbox_id ON lootbox_prizes(lootbox_id)',
            'CREATE INDEX IF NOT EXISTS idx_lootbox_daily_limits_user_guild ON lootbox_daily_limits(user_id, guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_lootbox_history_user_guild ON lootbox_history(user_id, guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_persistent_messages_guild_id ON persistent_messages(guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_sticky_messages_channel_id ON sticky_messages(channel_id)',
            'CREATE INDEX IF NOT EXISTS idx_purger_configs_channel_id ON purger_configs(channel_id)',
            'CREATE INDEX IF NOT EXISTS idx_fake_currency_user_guild ON fake_currency(user_id, guild_id)',
            'CREATE INDEX IF NOT EXISTS idx_currency_configs_guild_id ON currency_configs(guild_id)'
        ]
        
        for index_sql in indexes:
            try:
                cursor.execute(index_sql)
            except Exception as e:
                print(f"⚠️ Index creation warning: {e}")
        
        conn.commit()
        
        if created_tables:
            print(f"✅ Created {len(created_tables)} missing tables:")
            for table in created_tables:
                print(f"   + {table}")
        else:
            print("✅ All required tables already exist!")
            
        print(f"\n🎉 Database verification completed successfully!")
        print(f"📊 Total tables: {len(existing_tables) + len(created_tables)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database verification failed: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    success = check_and_create_tables()
    if success:
        print("\n✅ Database is ready for all bot systems!")
    else:
        print("\n❌ Database verification failed - manual intervention required")