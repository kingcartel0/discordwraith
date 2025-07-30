
#!/usr/bin/env python3
"""
Update server name rotation mode from sequential to random
"""

import os
import psycopg2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def update_rotation_mode():
    """Update all guilds from sequential to random rotation mode"""
    try:
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            logger.error("No DATABASE_URL found")
            return False

        with psycopg2.connect(database_url) as conn:
            with conn.cursor() as cursor:
                # Update rotation mode to random for all guilds currently using sequential
                cursor.execute('''
                    UPDATE server_name_config 
                    SET rotation_mode = 'random'
                    WHERE rotation_mode = 'sequential' OR rotation_mode IS NULL
                ''')
                
                updated_count = cursor.rowcount
                conn.commit()
                
                logger.info(f"✅ Updated {updated_count} guilds to use random rotation mode")
                
                # Show current status
                cursor.execute('''
                    SELECT guild_id, rotation_mode, rotation_enabled 
                    FROM server_name_config
                ''')
                
                results = cursor.fetchall()
                for guild_id, mode, enabled in results:
                    status = "enabled" if enabled else "disabled"
                    logger.info(f"Guild {guild_id}: {mode} rotation ({status})")
                
                return True

    except Exception as e:
        logger.error(f"Error updating rotation mode: {e}")
        return False

if __name__ == "__main__":
    logger.info("🎲 Updating server name rotation mode to random...")
    success = update_rotation_mode()
    if success:
        logger.info("✅ Rotation mode update completed successfully!")
    else:
        logger.error("❌ Rotation mode update failed!")
