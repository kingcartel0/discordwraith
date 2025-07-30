
#!/usr/bin/env python3
"""
Fix Critical Database Schema Issues
Addresses missing columns and restores server name rotation functionality
"""

import os
import psycopg2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def fix_critical_database_issues():
    """Fix all critical database schema issues"""
    database_url = os.getenv('DATABASE_URL')
    
    if not database_url:
        logger.error("❌ DATABASE_URL not found")
        return False
    
    try:
        logger.info("🔧 FIXING CRITICAL DATABASE SCHEMA ISSUES...")
        
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        
        # 1. Fix city_monitoring table schema
        logger.info("1️⃣ Fixing city_monitoring table...")
        
        # Drop and recreate city_monitoring table with proper schema
        cur.execute("DROP TABLE IF EXISTS city_monitoring CASCADE")
        cur.execute("""
            CREATE TABLE city_monitoring (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                channel_id BIGINT NOT NULL,
                city_name VARCHAR(100) NOT NULL,
                country_code VARCHAR(5) NOT NULL,
                timezone VARCHAR(50) NOT NULL,
                airport_code VARCHAR(10) NOT NULL,
                flag_emoji VARCHAR(10) NOT NULL,
                rotation_order INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(guild_id, city_name, country_code)
            )
        """)
        logger.info("✅ City monitoring table recreated with proper schema")
        
        # 2. Fix server_name_config table - add missing columns
        logger.info("2️⃣ Fixing server_name_config table...")
        
        # Check if table exists and add missing columns
        cur.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'server_name_config'
        """)
        existing_columns = [row[0] for row in cur.fetchall()]
        
        # Add price_refresh_enabled column if missing
        if 'price_refresh_enabled' not in existing_columns:
            cur.execute("""
                ALTER TABLE server_name_config 
                ADD COLUMN price_refresh_enabled BOOLEAN DEFAULT TRUE
            """)
            logger.info("✅ Added price_refresh_enabled column")
        
        # Add price_refresh_interval_minutes if missing
        if 'price_refresh_interval_minutes' not in existing_columns:
            cur.execute("""
                ALTER TABLE server_name_config 
                ADD COLUMN price_refresh_interval_minutes INTEGER DEFAULT 3
            """)
            logger.info("✅ Added price_refresh_interval_minutes column")
        
        # Add last_price_refresh if missing
        if 'last_price_refresh' not in existing_columns:
            cur.execute("""
                ALTER TABLE server_name_config 
                ADD COLUMN last_price_refresh TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            """)
            logger.info("✅ Added last_price_refresh column")
        
        # 3. Restore server name rotation for CARTEL guild
        logger.info("3️⃣ Restoring server name rotation configuration...")
        
        guild_id = 872042429472178208
        
        # Enable rotation in server_name_config
        cur.execute("""
            INSERT INTO server_name_config (
                guild_id, rotation_enabled, rotation_interval_hours, 
                current_name_index, last_rotation, rotation_mode,
                price_refresh_enabled, price_refresh_interval_minutes
            ) VALUES (%s, TRUE, 1, 0, NOW(), 'sequential', TRUE, 3)
            ON CONFLICT (guild_id) DO UPDATE SET
                rotation_enabled = TRUE,
                rotation_interval_hours = 1,
                price_refresh_enabled = TRUE,
                price_refresh_interval_minutes = 3,
                updated_at = CURRENT_TIMESTAMP
        """, (guild_id,))
        logger.info("✅ Server name rotation ENABLED")
        
        # 4. Add server names if they don't exist
        cur.execute("""
            SELECT COUNT(*) FROM server_names 
            WHERE guild_id = %s AND is_active = TRUE
        """, (guild_id,))
        name_count = cur.fetchone()[0]
        
        if name_count == 0:
            logger.info("4️⃣ Adding default server names...")
            default_names = [
                "🇪🇸 CARTEL • sol $179.00",
                "🇫🇷 CARTEL • ltc $109.20", 
                "🇩🇪 CARTEL • btc $117,626",
                "🇮🇹 CARTEL • eth $3,805.02",
                "🇵🇹 CARTEL • xmr $158.45"
            ]
            
            for i, name in enumerate(default_names):
                cur.execute("""
                    INSERT INTO server_names 
                    (guild_id, name_text, name_order, is_active, last_used)
                    VALUES (%s, %s, %s, TRUE, CURRENT_TIMESTAMP)
                """, (guild_id, name, i))
            
            logger.info(f"✅ Added {len(default_names)} server names")
        else:
            logger.info(f"✅ Found {name_count} existing server names")
        
        # 5. Fix guild_config table for price refresh compatibility
        logger.info("5️⃣ Checking guild_config table...")
        
        cur.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'guild_config'
        """)
        guild_columns = [row[0] for row in cur.fetchall()]
        
        if 'server_name_enabled' not in guild_columns:
            cur.execute("""
                ALTER TABLE guild_config 
                ADD COLUMN server_name_enabled BOOLEAN DEFAULT TRUE
            """)
            logger.info("✅ Added server_name_enabled column to guild_config")
        
        if 'price_refresh_enabled' not in guild_columns:
            cur.execute("""
                ALTER TABLE guild_config 
                ADD COLUMN price_refresh_enabled BOOLEAN DEFAULT TRUE
            """)
            logger.info("✅ Added price_refresh_enabled column to guild_config")
        
        if 'price_refresh_interval_minutes' not in guild_columns:
            cur.execute("""
                ALTER TABLE guild_config 
                ADD COLUMN price_refresh_interval_minutes INTEGER DEFAULT 3
            """)
            logger.info("✅ Added price_refresh_interval_minutes column to guild_config")
        
        # 6. Ensure CARTEL guild has proper configuration
        cur.execute("""
            INSERT INTO guild_config (
                guild_id, server_name_enabled, price_refresh_enabled, 
                price_refresh_interval_minutes, updated_at
            ) VALUES (%s, TRUE, TRUE, 3, CURRENT_TIMESTAMP)
            ON CONFLICT (guild_id) DO UPDATE SET
                server_name_enabled = TRUE,
                price_refresh_enabled = TRUE,
                price_refresh_interval_minutes = 3,
                updated_at = CURRENT_TIMESTAMP
        """, (guild_id,))
        logger.info("✅ CARTEL guild configuration updated")
        
        conn.commit()
        cur.close()
        conn.close()
        
        logger.info("✅ ALL CRITICAL DATABASE ISSUES FIXED")
        logger.info("🔄 Server name rotation should now work properly")
        logger.info("💰 Price refresh system should now work properly")
        logger.info("🌍 City monitoring should now work properly")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error fixing database issues: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    fix_critical_database_issues()
