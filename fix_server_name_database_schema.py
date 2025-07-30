
#!/usr/bin/env python3
"""
Fix Server Name Database Schema
Adds missing columns and ensures proper setup
"""

import os
import psycopg2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def fix_server_name_schema():
    """Fix missing database columns for server name system"""
    try:
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            logger.error("❌ No DATABASE_URL found")
            return False

        with psycopg2.connect(database_url) as conn:
            with conn.cursor() as cursor:
                
                # 1. Fix guild_config table for price refresh
                logger.info("🔧 Adding price refresh columns to guild_config...")
                try:
                    cursor.execute("""
                        ALTER TABLE guild_config 
                        ADD COLUMN IF NOT EXISTS price_refresh_enabled BOOLEAN DEFAULT FALSE,
                        ADD COLUMN IF NOT EXISTS price_refresh_interval_minutes INTEGER DEFAULT 60
                    """)
                    logger.info("✅ Added price refresh columns to guild_config")
                except Exception as e:
                    logger.info(f"Price refresh columns may already exist: {e}")

                # 2. Create server_name_config table if missing
                logger.info("🔧 Creating server_name_config table...")
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS server_name_config (
                        guild_id BIGINT PRIMARY KEY,
                        rotation_enabled BOOLEAN DEFAULT FALSE,
                        rotation_interval_hours INTEGER DEFAULT 1,
                        current_name_index INTEGER DEFAULT 0,
                        last_rotation TIMESTAMP,
                        rotation_mode TEXT DEFAULT 'sequential',
                        backup_original_name TEXT,
                        created_by BIGINT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                logger.info("✅ server_name_config table ready")

                # 3. Create server_names table if missing
                logger.info("🔧 Creating server_names table...")
                cursor.execute("""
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
                """)
                logger.info("✅ server_names table ready")

                # 4. Create name_rotation_history table if missing
                logger.info("🔧 Creating name_rotation_history table...")
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS name_rotation_history (
                        id SERIAL PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        old_name TEXT,
                        new_name TEXT,
                        rotation_type TEXT,
                        rotation_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        success BOOLEAN DEFAULT TRUE,
                        error_message TEXT,
                        triggered_by BIGINT
                    )
                """)
                logger.info("✅ name_rotation_history table ready")

                # 5. Check existing server names for your guild
                test_guild_id = 872042429472178208  # Your CARTEL guild
                
                cursor.execute("""
                    SELECT COUNT(*) FROM server_names 
                    WHERE guild_id = %s AND is_active = TRUE
                """, (test_guild_id,))
                
                name_count = cursor.fetchone()[0]
                logger.info(f"📋 Found {name_count} server names for guild {test_guild_id}")

                if name_count > 0:
                    # List the names
                    cursor.execute("""
                        SELECT name_text, name_order 
                        FROM server_names 
                        WHERE guild_id = %s AND is_active = TRUE 
                        ORDER BY name_order
                    """, (test_guild_id,))
                    
                    names = cursor.fetchall()
                    logger.info("📝 Current server names:")
                    for i, (name, order) in enumerate(names):
                        logger.info(f"   {i}: {name}")

                    # 6. Enable rotation for this guild
                    logger.info("🔄 Enabling server name rotation...")
                    cursor.execute("""
                        INSERT INTO server_name_config 
                        (guild_id, rotation_enabled, rotation_interval_hours, rotation_mode, current_name_index)
                        VALUES (%s, TRUE, 1, 'random', 0)
                        ON CONFLICT (guild_id) 
                        DO UPDATE SET 
                            rotation_enabled = TRUE,
                            rotation_interval_hours = 1,
                            rotation_mode = 'random',
                            updated_at = CURRENT_TIMESTAMP
                    """, (test_guild_id,))
                    
                    logger.info("✅ Server name rotation ENABLED for CARTEL guild")
                    
                    # 7. Enable price refresh too
                    cursor.execute("""
                        INSERT INTO guild_config (guild_id, price_refresh_enabled, price_refresh_interval_minutes)
                        VALUES (%s, TRUE, 5)
                        ON CONFLICT (guild_id) 
                        DO UPDATE SET 
                            price_refresh_enabled = TRUE,
                            price_refresh_interval_minutes = 5
                    """, (test_guild_id,))
                    
                    logger.info("✅ Price refresh ENABLED (every 5 minutes)")

                conn.commit()
                logger.info("✅ Database schema fixes completed successfully!")
                return True

    except Exception as e:
        logger.error(f"❌ Error fixing database schema: {e}")
        return False

if __name__ == "__main__":
    fix_server_name_schema()
