#!/usr/bin/env python3
"""
Fix City Updates Issue
Specifically addresses Star Citizen city status updates and ensures proper monitoring
"""

import asyncio
import psycopg2
import os
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv('DATABASE_URL')

async def fix_city_updates():
    """Fix issues with city updates monitoring"""
    
    if not DATABASE_URL:
        logger.error("DATABASE_URL not found")
        return False
    
    try:
        # Connect to PostgreSQL
        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
        
        logger.info("Checking guild configuration for city updates...")
        
        # Check if guild_config table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'guild_config'
            )
        """)
        
        table_exists = cursor.fetchone()[0]
        
        if not table_exists:
            logger.info("Creating guild_config table...")
            cursor.execute("""
                CREATE TABLE guild_config (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT UNIQUE NOT NULL,
                    organization TEXT,
                    verified_role_name TEXT,
                    log_channel_id BIGINT,
                    updates_channel_id BIGINT,
                    lifecycle_channel_id BIGINT,
                    command_prefix TEXT DEFAULT '!',
                    enable_verification BOOLEAN DEFAULT TRUE,
                    enable_monitoring BOOLEAN DEFAULT TRUE,
                    enable_logging BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            logger.info("✅ Created guild_config table")
        else:
            logger.info("✅ guild_config table already exists")
        
        # Check for the main guild that needs city updates
        main_guild_id = 872042429472178208  # The CARTEL guild from logs
        
        cursor.execute("SELECT * FROM guild_config WHERE guild_id = %s", (main_guild_id,))
        existing_config = cursor.fetchone()
        
        if not existing_config:
            logger.info(f"Creating default configuration for guild {main_guild_id}...")
            cursor.execute("""
                INSERT INTO guild_config (
                    guild_id, organization, enable_monitoring, enable_verification, enable_logging
                ) VALUES (%s, %s, %s, %s, %s)
            """, (main_guild_id, "CARTEL", True, True, True))
            logger.info("✅ Created default guild configuration")
        else:
            logger.info("✅ Guild configuration already exists")
            
            # Ensure monitoring is enabled
            cursor.execute("""
                UPDATE guild_config 
                SET enable_monitoring = TRUE, updated_at = CURRENT_TIMESTAMP
                WHERE guild_id = %s
            """, (main_guild_id,))
            logger.info("✅ Ensured monitoring is enabled")
        
        # Check for status monitoring related tables
        logger.info("Creating status monitoring tables if needed...")
        
        # Create incidents table for tracking status incidents
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS status_incidents (
                id SERIAL PRIMARY KEY,
                incident_id TEXT UNIQUE,
                incident_name TEXT,
                status TEXT,
                impact TEXT,
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                resolved_at TIMESTAMP,
                components_affected TEXT[],
                description TEXT
            )
        """)
        
        # Create monitoring log table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS monitoring_log (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT,
                check_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status_source TEXT,
                status_data JSONB,
                embed_sent BOOLEAN DEFAULT FALSE,
                error_message TEXT
            )
        """)
        
        # Create index for performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_monitoring_log_guild_time 
            ON monitoring_log(guild_id, check_time DESC)
        """)
        
        conn.commit()
        conn.close()
        
        logger.info("✅ All database fixes applied successfully")
        
        # Now test the status monitoring API
        logger.info("Testing Star Citizen status APIs...")
        
        import aiohttp
        
        async with aiohttp.ClientSession() as session:
            # Test RSI API
            try:
                async with session.get('https://status.robertsspaceindustries.com/api/v2/status.json') as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info("✅ RSI Status API working")
                        
                        # Check for city-specific components
                        components = data.get('components', [])
                        city_components = [c for c in components if 'city' in c.get('name', '').lower()]
                        
                        if city_components:
                            logger.info(f"✅ Found {len(city_components)} city-related components")
                            for comp in city_components:
                                logger.info(f"  - {comp.get('name')}: {comp.get('status')}")
                        else:
                            logger.info("ℹ️ No city-specific components found in RSI status")
                    else:
                        logger.warning(f"RSI API returned status {response.status}")
            except Exception as e:
                logger.warning(f"RSI API test failed: {e}")
            
            # Test StarCitizen-API.com
            try:
                async with session.get('https://api.starcitizen-api.com/live') as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info("✅ StarCitizen-API working")
                        
                        # Check for city status in live data
                        if 'data' in data:
                            live_data = data['data']
                            if 'status' in live_data:
                                logger.info(f"✅ Live status data available: {len(live_data['status'])} services")
                    else:
                        logger.warning(f"StarCitizen-API returned status {response.status}")
            except Exception as e:
                logger.warning(f"StarCitizen-API test failed: {e}")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to fix city updates: {e}")
        return False

async def main():
    """Main function"""
    logger.info("Starting city updates fix...")
    
    success = await fix_city_updates()
    
    if success:
        logger.info("✅ City updates fix completed successfully!")
        logger.info("The bot should now properly monitor and report city status updates.")
    else:
        logger.error("❌ City updates fix failed!")

if __name__ == "__main__":
    asyncio.run(main())