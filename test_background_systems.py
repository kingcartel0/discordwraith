#!/usr/bin/env python3
"""
Test script to verify background systems are working
"""

import asyncio
import logging
import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.getenv('DISCORD_TOKEN')

class TestBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )
    
    async def on_ready(self):
        logger.info(f'Test bot connected as {self.user}')
        
        # Test server name rotation
        try:
            from utils.server_name_manager import ServerNameManager
            from utils.guild_config import GuildConfigDatabase
            
            guild_config_db = GuildConfigDatabase()
            server_manager = ServerNameManager(self, guild_config_db=guild_config_db)
            
            # Try to manually trigger a price refresh
            logger.info("Testing server name rotation...")
            success = await server_manager.refresh_server_names()
            if success:
                logger.info("✅ Server name system is working")
            else:
                logger.error("❌ Server name system failed")
        except Exception as e:
            logger.error(f"❌ Server name test failed: {e}")
        
        # Test city monitoring
        try:
            from utils.postgresql_city_monitor import PostgreSQLCityMonitor
            
            city_monitor = PostgreSQLCityMonitor(self)
            
            # Try to manually trigger a city rotation
            logger.info("Testing city monitoring...")
            success = await city_monitor.rotate_to_next_city()
            if success:
                logger.info("✅ City monitoring system is working")
            else:
                logger.error("❌ City monitoring system failed")
        except Exception as e:
            logger.error(f"❌ City monitoring test failed: {e}")
        
        await self.close()

if __name__ == "__main__":
    bot = TestBot()
    bot.run(TOKEN)