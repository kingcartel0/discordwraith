
#!/usr/bin/env python3
"""
Manual Price Refresh Test Script
Forces immediate price refresh for testing
"""

import os
import sys
import asyncio
import discord
from discord.ext import commands
import logging

# Add utils to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.server_name_manager import ServerNameManager
from utils.guild_config import GuildConfigDB

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def manual_price_refresh_test():
    """Test manual price refresh functionality"""
    logger.info("🚀 Starting Manual Price Refresh Test")
    
    try:
        # Get Discord token
        discord_token = os.getenv('DISCORD_TOKEN')
        if not discord_token:
            logger.error("❌ No Discord token found")
            return
        
        # Create Discord bot
        intents = discord.Intents.default()
        intents.guilds = True
        bot = commands.Bot(command_prefix='!', intents=intents)
        
        # Initialize components
        guild_config_db = GuildConfigDB()
        server_name_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
        
        # Test guild ID
        test_guild_id = 872042429472178208
        
        @bot.event
        async def on_ready():
            logger.info(f"✅ Connected as {bot.user}")
            
            try:
                # Get guild
                guild = bot.get_guild(test_guild_id)
                if not guild:
                    logger.error(f"❌ Guild {test_guild_id} not found")
                    await bot.close()
                    return
                
                logger.info(f"🏛️ Testing price refresh for: {guild.name}")
                logger.info(f"📝 Current server name: '{guild.name}'")
                
                # Clear price cache to force fresh prices
                server_name_manager.price_cache.clear()
                server_name_manager.cache_expiry.clear()
                logger.info("🧹 Cleared price cache")
                
                # Force price refresh
                logger.info("💰 Starting manual price refresh...")
                await server_name_manager.refresh_guild_prices(test_guild_id)
                
                # Wait for changes
                await asyncio.sleep(3)
                
                # Check result
                updated_guild = bot.get_guild(test_guild_id)
                if updated_guild:
                    logger.info(f"✅ Price refresh completed!")
                    logger.info(f"📝 Updated server name: '{updated_guild.name}'")
                else:
                    logger.error("❌ Could not fetch updated guild")
                
                await bot.close()
                
            except Exception as e:
                logger.error(f"Error in price refresh test: {e}")
                await bot.close()
        
        # Start the bot
        await bot.start(discord_token)
        
    except Exception as e:
        logger.error(f"Error in manual price refresh test: {e}")

if __name__ == "__main__":
    asyncio.run(manual_price_refresh_test())
