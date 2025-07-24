#!/usr/bin/env python3
"""
Emergency script to force restart city monitoring background systems
"""

import asyncio
import logging
import os
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def force_restart_city_monitoring():
    """Force restart the city monitoring background systems"""
    try:
        # Import bot and systems
        from utils.postgresql_city_monitor import PostgreSQLCityMonitor
        from utils.server_name_manager import ServerNameManager
        from utils.guild_config import GuildConfigDatabase
        import discord
        
        logger.info("🚀 EMERGENCY CITY MONITORING RESTART")
        
        # Create minimal bot instance
        intents = discord.Intents.default()
        intents.message_content = True
        bot = discord.Client(intents=intents)
        
        # Initialize database
        database_url = os.getenv('DATABASE_URL')
        guild_config_db = GuildConfigDatabase(database_url)
        
        # Initialize city monitor
        logger.info("Initializing city monitor...")
        city_monitor = PostgreSQLCityMonitor(bot)
        
        # Initialize server name manager  
        logger.info("Initializing server name manager...")
        server_name_manager = ServerNameManager(bot, guild_config_db)
        
        # Start monitoring immediately
        logger.info("🌍 Starting city monitoring...")
        await city_monitor.start_monitoring()
        
        logger.info("💰 Starting server name rotation...")
        asyncio.create_task(server_name_manager.start_rotation())
        
        logger.info("✅ CITY MONITORING SYSTEMS RESTARTED")
        logger.info("Background tasks are now running independently")
        
        # Keep running briefly to ensure tasks start
        await asyncio.sleep(10)
        
    except Exception as e:
        logger.error(f"❌ Failed to restart city monitoring: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_restart_city_monitoring())