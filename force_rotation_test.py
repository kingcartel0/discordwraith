#!/usr/bin/env python3
"""
Force test rotation and price refresh to verify systems are working
"""

import asyncio
import discord
import os
import logging
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_background_systems():
    """Force start and test all background systems"""
    
    TOKEN = os.getenv('DISCORD_TOKEN')
    intents = discord.Intents.default()
    intents.message_content = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f'Connected as {bot.user}')
        
        try:
            # Import systems
            from utils.server_name_manager import ServerNameManager
            from utils.postgresql_city_monitor import PostgreSQLCityMonitor
            from utils.guild_config import GuildConfigDatabase
            
            guild_config_db = GuildConfigDatabase()
            
            # Force start server name manager
            logger.info("🚀 FORCE STARTING server name manager...")
            server_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
            
            # Start the rotation system
            await server_manager.start_rotation_system()
            logger.info("✅ Server name rotation system started")
            
            # Force a manual price refresh
            logger.info("💰 FORCE REFRESHING prices...")
            await server_manager.refresh_all_server_names()
            logger.info("✅ Price refresh completed")
            
            # Force start city monitoring
            logger.info("🌍 FORCE STARTING city monitoring...")
            city_monitor = PostgreSQLCityMonitor(bot)
            
            # Start monitoring
            await city_monitor.start_monitoring()
            logger.info("✅ City monitoring started")
            
            # Force a manual rotation
            logger.info("🔄 FORCE ROTATING city...")
            success = await city_monitor.rotate_to_next_city()
            if success:
                logger.info("✅ City rotation successful")
            else:
                logger.error("❌ City rotation failed")
            
            logger.info("🎯 All systems should now be active and updating")
            
        except Exception as e:
            logger.error(f"❌ Force test failed: {e}")
            import traceback
            traceback.print_exc()
        
        await bot.close()
    
    await bot.start(TOKEN)

if __name__ == "__main__":
    asyncio.run(force_background_systems())