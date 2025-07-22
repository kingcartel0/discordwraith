#!/usr/bin/env python3
"""
Test background systems directly to diagnose issues
"""
import asyncio
import logging
import sys
import os

# Add parent directory to path
sys.path.append('..')
sys.path.append('.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_systems():
    """Test the background systems directly"""
    
    try:
        logger.info("Testing server name rotation system...")
        
        from utils.server_name_manager import ServerNameManager
        from utils.guild_config import GuildConfigDatabase
        from utils.city_monitor import CityMonitor
        import discord
        from discord.ext import commands
        
        # Create minimal bot
        intents = discord.Intents.default()
        bot = commands.Bot(command_prefix='!', intents=intents)
        
        # Initialize systems
        guild_config_db = GuildConfigDatabase()
        
        # Test server name manager
        server_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
        logger.info(f"Server manager initialized: {server_manager}")
        
        # Test starting rotation
        logger.info("Testing rotation system start...")
        await server_manager.start_rotation_system()
        
        # Test city monitor
        logger.info("Testing city monitor...")
        city_monitor = CityMonitor(bot, guild_config_db)
        await city_monitor.start_city_monitoring()
        
        logger.info("✅ All systems tested successfully!")
        
        # Wait a bit to see output
        await asyncio.sleep(30)
        
    except Exception as e:
        logger.error(f"❌ Error testing systems: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(test_systems())