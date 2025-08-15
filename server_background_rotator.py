
#!/usr/bin/env python3
"""
Standalone Server Background Rotator
Run this as a separate process to rotate Discord server background images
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

# Initialize Sentry monitoring
from utils.sentry_config import init_sentry, capture_workflow_exception, add_breadcrumb
init_sentry("Server Background Rotator")

# Initialize DataDog monitoring
from utils.datadog_config import init_datadog, track_server_rotation
datadog_monitor = init_datadog("Server Background Rotator")

from utils.server_background_rotator import ServerBackgroundRotator
import discord
from discord.ext import commands

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    """Main background rotator process"""
    logger.info("🖼️ Starting Server Background Rotator")
    
    # Setup Discord bot
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"✅ Background Rotator connected as {bot.user}")
        
        # Initialize background rotation system
        rotator = ServerBackgroundRotator(bot)
        await rotator.start_rotation_system()
        
        logger.info("🎨 Background rotation system is now active")
    
    # Run bot
    token = os.environ.get('DISCORD_TOKEN') or os.environ.get('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("❌ DISCORD_TOKEN or DISCORD_BOT_TOKEN not found in environment")
        return
    
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Error running background rotator: {e}")

if __name__ == "__main__":
    asyncio.run(main())
