#!/usr/bin/env python3
"""
Test manual background rotation
"""
import asyncio
import logging
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add utils to path
sys.path.append('.')
sys.path.append('utils')

from utils.server_background_rotator import ServerBackgroundRotator
import discord
from discord.ext import commands

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_manual_rotation():
    """Test manual background rotation"""
    logger.info("🧪 Testing manual background rotation")
    
    # Setup Discord bot
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!test', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"✅ Test Bot connected as {bot.user}")
        
        # Initialize background rotation system
        rotator = ServerBackgroundRotator(bot)
        
        # Perform a single manual rotation
        logger.info("🔄 Performing manual background rotation test...")
        await rotator.perform_rotation()
        
        logger.info("✅ Manual rotation test completed!")
        await bot.close()
    
    # Run bot
    token = os.environ.get('DISCORD_TOKEN')
    if not token:
        logger.error("❌ DISCORD_TOKEN not found in environment")
        return
    
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Error running test: {e}")

if __name__ == "__main__":
    asyncio.run(test_manual_rotation())