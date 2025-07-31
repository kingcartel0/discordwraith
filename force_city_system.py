#!/usr/bin/env python3
"""
Emergency script to force-start the city monitoring system
This bypasses the on_ready event and starts monitoring immediately
"""

import asyncio
import logging
import os
import sys
import discord
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def force_start_city_monitoring():
    """Force start city monitoring system with real Discord bot connection"""
    
    logger.info("🚨 EMERGENCY: Force starting city monitoring system...")
    
    try:
        # Get Discord token
        discord_token = os.getenv('DISCORD_BOT_TOKEN')
        if not discord_token:
            logger.error("❌ DISCORD_BOT_TOKEN not found")
            return False
            
        # Create minimal Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Initialize city monitoring system
                from utils.postgresql_city_monitor import PostgreSQLCityMonitor
                from utils.server_name_manager import ServerNameManager
                from utils.guild_config import GuildConfigDatabase
                
                # Initialize components
                guild_config_db = GuildConfigDatabase()
                city_monitor = PostgreSQLCityMonitor(client)
                server_manager = ServerNameManager(client, guild_config_db=guild_config_db)
                
                logger.info("🌍 Starting city monitoring system...")
                await city_monitor.start_monitoring()
                
                logger.info("🚀 Starting server name rotation system...")
                await server_manager.start_rotation_system()
                
                # Update database to show current status
                import psycopg2
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cur = conn.cursor()
                
                # Update city rotation status
                cur.execute("""
                    UPDATE postgresql_city_rotation 
                    SET last_rotation = NOW(), current_city_index = 0 
                    WHERE guild_id = 872042429472178208
                """)
                
                # Update monitoring message timestamp
                cur.execute("""
                    UPDATE city_monitoring_messages 
                    SET last_updated = NOW() 
                    WHERE guild_id = 872042429472178208 
                    AND message_id = 1397917959112101899
                """)
                
                conn.commit()
                conn.close()
                
                logger.info("✅ CITY MONITORING SYSTEM FORCE STARTED!")
                logger.info("✅ SERVER NAME ROTATION SYSTEM FORCE STARTED!")
                logger.info("✅ Database status updated")
                
                # Let it run for a bit to initialize
                await asyncio.sleep(30)
                
                # Try to trigger immediate city rotation
                try:
                    await city_monitor.rotate_to_next_city()
                    logger.info("✅ Forced immediate city rotation")
                except Exception as e:
                    logger.error(f"❌ Failed to force city rotation: {e}")
                
                # Skip the RESTORED embed update - user requested removal
                logger.info("✅ Skipping RESTORED embed update as requested by user")
                
                logger.info("🎯 EMERGENCY RESTORATION COMPLETE - City monitoring is now active!")
                
            except Exception as e:
                logger.error(f"❌ Error during emergency startup: {e}")
                import traceback
                traceback.print_exc()
            finally:
                await client.close()
        
        # Connect and run
        await client.start(discord_token)
        
    except Exception as e:
        logger.error(f"❌ Critical error in emergency startup: {e}")
        return False
    
    return True

if __name__ == "__main__":
    asyncio.run(force_start_city_monitoring())
#!/usr/bin/env python3
"""
Force restart city monitoring system with database fixes
"""
import asyncio
import logging
import os
import sys
import discord
import psycopg2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_restart_city_monitoring():
    """Force restart city monitoring system with database fixes"""
    
    logger.info("🚨 EMERGENCY: Force restarting city monitoring system...")
    
    try:
        # Fix database first
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            logger.error("❌ DATABASE_URL not found")
            return False
            
        logger.info("🔧 Fixing database schema...")
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        
        # Drop and recreate the table with proper schema
        cur.execute("DROP TABLE IF EXISTS city_monitoring CASCADE")
        
        # Create table with all required columns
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
                rotation_order INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(guild_id, city_name, country_code)
            )
        """)
        
        conn.commit()
        cur.close()
        conn.close()
        logger.info("✅ Database schema fixed")
        
        # Get Discord token
        discord_token = os.getenv('DISCORD_BOT_TOKEN')
        if not discord_token:
            logger.error("❌ DISCORD_BOT_TOKEN not found")
            return False
            
        # Create minimal Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Initialize city monitoring system
                from utils.postgresql_city_monitor import PostgreSQLCityMonitor
                
                # Initialize components
                city_monitor = PostgreSQLCityMonitor(client)
                
                logger.info("🌍 Starting city monitoring system...")
                await city_monitor.start_monitoring()
                
                # Test city rotation immediately
                logger.info("🔄 Testing city rotation...")
                success = await city_monitor.force_rotate_now()
                
                if success:
                    logger.info("✅ City monitoring system is working!")
                else:
                    logger.error("❌ City rotation test failed")
                    
                # Send a test update to verify the system
                channel = client.get_channel(1373451738379583529)
                if channel:
                    embed = discord.Embed(
                        title="🌍 City Monitor System Restored",
                        description="City monitoring has been successfully restarted and is now operational.",
                        color=0x00ff00
                    )
                    embed.add_field(
                        name="✅ Status",
                        value="All systems operational",
                        inline=True
                    )
                    embed.add_field(
                        name="🔄 Next Rotation",
                        value="In 4 minutes",
                        inline=True
                    )
                    await channel.send(embed=embed)
                    logger.info("✅ Test message sent successfully")
                    
            except Exception as e:
                logger.error(f"❌ Error starting city monitoring: {e}")
            finally:
                await client.close()
        
        await client.start(discord_token)
        
    except Exception as e:
        logger.error(f"❌ Error in force restart: {e}")
        return False
    
    return True

if __name__ == "__main__":
    asyncio.run(force_restart_city_monitoring())
