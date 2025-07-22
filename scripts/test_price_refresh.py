#!/usr/bin/env python3
"""
Test price refresh functionality manually
"""
import asyncio
import os
import sys
import logging

# Add parent directory to path
sys.path.append('..')
sys.path.append('.')

from utils.server_name_manager import ServerNameManager
from utils.guild_config import GuildConfigDatabase
import discord
from discord.ext import commands

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_price_refresh():
    """Test the price refresh system manually"""
    
    # Create minimal bot instance
    intents = discord.Intents.default()
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    # Initialize guild config database
    database_url = os.environ.get('DATABASE_URL')
    guild_config_db = GuildConfigDatabase(database_url)
    
    # Initialize server name manager
    manager = ServerNameManager(bot, guild_config_db=guild_config_db)
    
    try:
        logger.info("Testing price refresh for CARTEL guild...")
        guild_id = 872042429472178208
        
        # Force refresh prices for the guild
        await manager.refresh_guild_prices(guild_id)
        logger.info("Price refresh test completed")
        
    except Exception as e:
        logger.error(f"Error testing price refresh: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(test_price_refresh())