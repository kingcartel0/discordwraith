#!/usr/bin/env python3
"""
Force rotate city and server name immediately
"""
import asyncio
import os
import sys
import logging

# Add project root to path
sys.path.append('/home/runner/workspace')

from utils.postgresql_city_monitor import PostgreSQLCityMonitor
from utils.server_name_manager import ServerNameManager
from utils.guild_config import GuildConfigDatabase

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_rotate():
    """Force rotate both city and server name"""
    
    # Mock bot object for managers
    class MockBot:
        def __init__(self):
            self.guilds = []
    
    bot = MockBot()
    
    # Initialize guild config
    guild_config_db = GuildConfigDatabase()
    
    logger.info("🔄 Force rotating city monitoring...")
    
    # Force city rotation
    try:
        city_monitor = PostgreSQLCityMonitor(bot)
        await city_monitor.force_rotate_now()
        logger.info("✅ City rotation completed")
    except Exception as e:
        logger.error(f"❌ City rotation failed: {e}")
    
    logger.info("🔄 Force rotating server name...")
    
    # Force server name rotation for CARTEL guild
    try:
        server_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
        cartel_guild_id = 872042429472178208  # CARTEL guild ID
        await server_manager.check_and_rotate_names()
        logger.info("✅ Server name rotation completed")
    except Exception as e:
        logger.error(f"❌ Server name rotation failed: {e}")
    
    logger.info("🎯 Force rotation complete!")

if __name__ == "__main__":
    asyncio.run(force_rotate())