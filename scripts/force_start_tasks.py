#!/usr/bin/env python3
"""
Force start the background tasks that should be running
"""
import asyncio
import logging
import discord
from discord.ext import commands
import os
import sys

# Add parent directory to path
sys.path.append('..')
sys.path.append('.')

from utils.server_name_manager import ServerNameManager
from utils.city_monitor import CityMonitor
from utils.guild_config import GuildConfigDatabase

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_start_background_tasks():
    """Force start the background tasks"""
    try:
        logger.info("Creating minimal bot instance...")
        intents = discord.Intents.default()
        bot = commands.Bot(command_prefix='!', intents=intents)
        
        # Initialize guild config database
        guild_config_db = GuildConfigDatabase()
        
        logger.info("Starting server name rotation system...")
        server_name_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
        await server_name_manager.start_rotation_system()
        
        logger.info("Starting city monitoring system...")
        city_monitor = CityMonitor(bot, guild_config_db)
        await city_monitor.start_city_monitoring()
        
        logger.info("Background tasks started successfully!")
        
        # Keep running for a while to test
        await asyncio.sleep(300)  # 5 minutes
        
    except Exception as e:
        logger.error(f"Error starting background tasks: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(force_start_background_tasks())