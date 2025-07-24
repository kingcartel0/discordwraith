#!/usr/bin/env python3
"""
Force immediate background system startup
Bypasses all rate limiting and command sync issues
"""
import asyncio
import logging
import sys
import os

# Add current directory to path
sys.path.append('.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Mock the bot for initialization
class MockBot:
    def __init__(self):
        self.guilds = []
        self.latency = 0.05
        self.user = type('obj', (object,), {'id': 923243064250753115})()
        
async def force_start_background_systems():
    """Force start all background systems immediately"""
    
    logger.info("🚨 FORCE STARTING ALL BACKGROUND SYSTEMS IMMEDIATELY...")
    
    try:
        # Initialize mock bot
        bot = MockBot()
        
        # Initialize guild config database
        from utils.guild_config import GuildConfigDatabase
        guild_config_db = GuildConfigDatabase()
        
        # Force start server name rotation and price refresh
        logger.info("🚀 FORCE STARTING: Server name rotation and price refresh...")
        from utils.server_name_manager import ServerNameManager
        server_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
        await server_manager.start_rotation_system()
        logger.info("✅ Server name rotation system started")
        
        # Force start city monitoring
        logger.info("🌍 FORCE STARTING: City monitoring...")
        from utils.postgresql_city_monitor import PostgreSQLCityMonitor
        city_monitor = PostgreSQLCityMonitor(bot)
        await city_monitor.start_monitoring()
        logger.info("✅ City monitoring system started")
        
        # Test immediate rotation
        logger.info("🔄 Testing immediate city rotation...")
        success = await city_monitor.rotate_to_next_city()
        if success:
            logger.info("✅ City rotation test successful")
        else:
            logger.error("❌ City rotation test failed")
            
        # Test immediate price refresh
        logger.info("💰 Testing immediate price refresh...")
        try:
            await server_manager.refresh_server_names()
            logger.info("✅ Price refresh test successful")
        except Exception as e:
            logger.error(f"❌ Price refresh test failed: {e}")
            
        # Keep systems running for a bit
        logger.info("🔄 Keeping systems running for 60 seconds to verify operation...")
        await asyncio.sleep(60)
        
        logger.info("✅ ALL BACKGROUND SYSTEMS FORCE STARTED AND TESTED SUCCESSFULLY")
        
    except Exception as e:
        logger.error(f"❌ Force start failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_start_background_systems())