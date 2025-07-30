
#!/usr/bin/env python3
"""
Restore All Notification and Rotation Systems
Fixes the missing guild configuration and re-enables all systems
"""

import os
import psycopg2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def restore_all_systems():
    """Restore all notification and rotation systems"""
    try:
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            logger.error("❌ No DATABASE_URL found")
            return False

        with psycopg2.connect(database_url) as conn:
            with conn.cursor() as cursor:
                
                guild_id = 872042429472178208  # CARTEL guild
                
                # 1. Ensure guild_config exists
                logger.info("1️⃣ Setting up guild configuration...")
                cursor.execute("""
                    INSERT INTO guild_config (
                        guild_id, 
                        price_refresh_enabled, 
                        price_refresh_interval_minutes
                    )
                    VALUES (%s, TRUE, 5)
                    ON CONFLICT (guild_id) 
                    DO UPDATE SET 
                        price_refresh_enabled = TRUE,
                        price_refresh_interval_minutes = 5
                """, (guild_id,))
                logger.info("✅ Guild configuration ready")
                
                # 2. Enable server name rotation
                logger.info("2️⃣ Enabling server name rotation...")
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
                """, (guild_id,))
                logger.info("✅ Server name rotation ENABLED")
                
                # 3. Check if server names exist
                cursor.execute("""
                    SELECT COUNT(*) FROM server_names 
                    WHERE guild_id = %s AND is_active = TRUE
                """, (guild_id,))
                name_count = cursor.fetchone()[0]
                
                if name_count == 0:
                    # Add default server names
                    logger.info("3️⃣ Adding default server names...")
                    default_names = [
                        "🇪🇸 CARTEL • sol $179.00",
                        "🇫🇷 CARTEL • ltc ${ltc_price}",
                        "🇩🇪 CARTEL • btc ${btc_price}",
                        "🇮🇹 CARTEL • eth ${eth_price}",
                        "🇵🇹 CARTEL • doge ${doge_price}"
                    ]
                    
                    for i, name in enumerate(default_names):
                        cursor.execute("""
                            INSERT INTO server_names 
                            (guild_id, name_text, name_order, is_active)
                            VALUES (%s, %s, %s, TRUE)
                        """, (guild_id, name, i))
                    
                    logger.info(f"✅ Added {len(default_names)} server names")
                else:
                    logger.info(f"✅ Found {name_count} existing server names")
                
                # 4. Enable city monitoring
                logger.info("4️⃣ Enabling city monitoring...")
                cursor.execute("""
                    INSERT INTO city_monitoring 
                    (guild_id, channel_id, message_id, enabled, current_city_index)
                    VALUES (%s, 1116046985522237640, 1397917959112101899, TRUE, 0)
                    ON CONFLICT (guild_id, channel_id) 
                    DO UPDATE SET 
                        enabled = TRUE,
                        message_id = 1397917959112101899,
                        current_city_index = 0,
                        last_update = CURRENT_TIMESTAMP
                """, (guild_id,))
                logger.info("✅ City monitoring ENABLED")
                
                # 5. Configure lifecycle notifications
                logger.info("5️⃣ Enabling lifecycle notifications...")
                cursor.execute("""
                    ALTER TABLE guild_config 
                    ADD COLUMN IF NOT EXISTS lifecycle_notifications_enabled BOOLEAN DEFAULT TRUE,
                    ADD COLUMN IF NOT EXISTS lifecycle_channel_id BIGINT DEFAULT NULL
                """)
                
                cursor.execute("""
                    UPDATE guild_config 
                    SET lifecycle_notifications_enabled = TRUE,
                        lifecycle_channel_id = 1116046985522237640
                    WHERE guild_id = %s
                """, (guild_id,))
                logger.info("✅ Lifecycle notifications ENABLED")
                
                # 6. Enable description rotation
                logger.info("6️⃣ Enabling description rotation...")
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS server_description_config (
                        guild_id BIGINT PRIMARY KEY,
                        rotation_enabled BOOLEAN DEFAULT TRUE,
                        rotation_interval_minutes INTEGER DEFAULT 10,
                        current_language_index INTEGER DEFAULT 0,
                        last_rotation TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                cursor.execute("""
                    INSERT INTO server_description_config 
                    (guild_id, rotation_enabled, rotation_interval_minutes)
                    VALUES (%s, TRUE, 10)
                    ON CONFLICT (guild_id) 
                    DO UPDATE SET 
                        rotation_enabled = TRUE,
                        rotation_interval_minutes = 10
                """, (guild_id,))
                logger.info("✅ Description rotation ENABLED")

                conn.commit()
                
                # 7. Verify all systems
                logger.info("\n🔍 VERIFYING ALL SYSTEMS:")
                logger.info("━" * 50)
                
                # Check guild config
                cursor.execute("SELECT * FROM guild_config WHERE guild_id = %s", (guild_id,))
                guild_config = cursor.fetchone()
                if guild_config:
                    logger.info("✅ Guild configuration: ACTIVE")
                else:
                    logger.error("❌ Guild configuration: MISSING")
                
                # Check server names
                cursor.execute("SELECT COUNT(*) FROM server_names WHERE guild_id = %s AND is_active = TRUE", (guild_id,))
                name_count = cursor.fetchone()[0]
                logger.info(f"✅ Server names: {name_count} active")
                
                # Check server name config
                cursor.execute("SELECT rotation_enabled FROM server_name_config WHERE guild_id = %s", (guild_id,))
                rotation_enabled = cursor.fetchone()
                if rotation_enabled and rotation_enabled[0]:
                    logger.info("✅ Server name rotation: ENABLED")
                else:
                    logger.error("❌ Server name rotation: DISABLED")
                
                # Check city monitoring
                cursor.execute("SELECT enabled FROM city_monitoring WHERE guild_id = %s", (guild_id,))
                city_enabled = cursor.fetchone()
                if city_enabled and city_enabled[0]:
                    logger.info("✅ City monitoring: ENABLED")
                else:
                    logger.error("❌ City monitoring: DISABLED")
                
                logger.info("\n🚀 ALL SYSTEMS RESTORED!")
                logger.info("🔄 Your workflows should now show:")
                logger.info("   • Price refreshes every 5 minutes")
                logger.info("   • Server name rotation every hour")
                logger.info("   • City monitoring active")
                logger.info("   • Description rotation every 10 minutes")
                logger.info("   • Lifecycle notifications enabled")
                
                return True

    except Exception as e:
        logger.error(f"❌ Error restoring systems: {e}")
        return False

if __name__ == "__main__":
    restore_all_systems()
