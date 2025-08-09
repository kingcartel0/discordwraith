#!/usr/bin/env python3
"""
Test splash rotation system
"""
import asyncio
import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
import logging

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_splash_rotation():
    """Test the splash rotation system"""
    intents = discord.Intents.default()
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"✅ Connected as {bot.user}")
        
        # Import the splash rotator
        from bot import ServerSplashRotator
        
        # Create splash rotator instance
        splash_rotator = ServerSplashRotator(bot)
        
        # Check current status
        status = await splash_rotator.load_database_status()
        logger.info(f"📊 Current rotation status: {status}")
        
        # Force a rotation
        logger.info("🔄 Forcing splash rotation...")
        await splash_rotator.perform_rotation()
        
        logger.info("✅ Test completed, closing bot")
        await bot.close()
    
    # Start bot
    token = os.environ.get('DISCORD_TOKEN')
    if token:
        try:
            await bot.start(token)
        except Exception as e:
            logger.error(f"❌ Error: {e}")
    else:
        logger.error("❌ No Discord token found")

if __name__ == "__main__":
    asyncio.run(test_splash_rotation())