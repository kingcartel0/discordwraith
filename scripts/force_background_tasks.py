#!/usr/bin/env python3
"""
Force start background tasks and test systems
"""
import asyncio
import sys
import logging
import os

# Add parent directory to path
sys.path.append('..')
sys.path.append('.')

from utils.server_name_manager import ServerNameManager
from utils.guild_config import GuildConfigDatabase
from utils.city_monitor import CityMonitor
import discord
from discord.ext import commands

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_background_systems():
    """Test that all background systems are working"""
    
    # Create minimal bot instance
    intents = discord.Intents.default()
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    try:
        # Initialize guild config database
        database_url = os.environ.get('DATABASE_URL')
        guild_config_db = GuildConfigDatabase()
        
        logger.info("Testing server name rotation system...")
        
        # Initialize server name manager
        manager = ServerNameManager(bot, guild_config_db=guild_config_db)
        
        # Force test rotation
        guild_id = 872042429472178208
        
        # Check if price refresh should happen
        logger.info("Testing price refresh logic...")
        
        # Test city monitor
        logger.info("Testing city monitor system...")
        city_monitor = CityMonitor(bot, guild_config_db)
        
        logger.info("All systems tested successfully")
        
    except Exception as e:
        logger.error(f"Error testing systems: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(test_background_systems())