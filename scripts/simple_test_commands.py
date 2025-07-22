#!/usr/bin/env python3
"""
Simple Test Commands - Register just a few commands to test if sync works
This helps isolate if the issue is with the massive 57-command sync or a fundamental problem
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import discord
from discord.ext import commands

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

DISCORD_BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN')

async def test_minimal_sync():
    """Test with just 3 simple commands"""
    
    if not DISCORD_BOT_TOKEN:
        logger.error("DISCORD_BOT_TOKEN environment variable not found")
        return
    
    # Create minimal bot instance
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"Bot connected as {bot.user}")
        
        # Register only 3 essential commands
        @bot.tree.command(name="ping", description="Check if bot is responding")
        async def ping(interaction: discord.Interaction):
            await interaction.response.send_message("🏓 Pong! Bot is working!", ephemeral=True)
            
        @bot.tree.command(name="hello", description="Say hello")
        async def hello(interaction: discord.Interaction):
            await interaction.response.send_message(f"Hello {interaction.user.mention}! 👋", ephemeral=True)
            
        @bot.tree.command(name="status", description="Check bot status")
        async def status(interaction: discord.Interaction):
            await interaction.response.send_message("✅ All systems operational!", ephemeral=True)
        
        logger.info(f"Registered {len(bot.tree.get_commands())} simple test commands")
        
        # Try CARTEL guild first (most likely to have permissions)
        cartel_guild_id = 872042429472178208
        cartel_guild = bot.get_guild(cartel_guild_id)
        
        if cartel_guild:
            try:
                logger.info(f"🔄 Syncing {len(bot.tree.get_commands())} commands to CARTEL guild...")
                guild_synced = await bot.tree.sync(guild=cartel_guild)
                
                logger.info(f"✅ CARTEL guild sync result: {len(guild_synced)} commands")
                
                if len(guild_synced) > 0:
                    command_names = [cmd.name for cmd in guild_synced]
                    logger.info(f"Commands synced to CARTEL: {', '.join(command_names)}")
                    logger.info("🎯 Try typing '/' in CARTEL server to see: ping, hello, status")
                    
                    # Verify by checking Discord API
                    await asyncio.sleep(2)
                    verification_url = f"https://discord.com/api/v10/applications/{bot.user.id}/guilds/{cartel_guild_id}/commands"
                    logger.info(f"Verification URL: {verification_url}")
                    
                else:
                    logger.warning("❌ Guild sync returned 0 commands - investigating...")
                    
                    # Check if bot has permission
                    if cartel_guild.me.guild_permissions.use_application_commands:
                        logger.info("✅ Bot has application command permissions")
                    else:
                        logger.error("❌ Bot missing application command permissions")
                        
            except discord.HTTPException as e:
                if e.status == 429:
                    retry_after = int(e.response.headers.get('retry-after', '60'))
                    logger.warning(f"⏳ Rate limited for {retry_after}s - even simple sync is blocked")
                else:
                    logger.error(f"HTTP error during simple sync: {e}")
            except Exception as e:
                logger.error(f"Error during simple sync: {e}")
        else:
            logger.error("❌ CARTEL guild not found")
            
        await bot.close()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Failed to start test bot: {e}")

if __name__ == "__main__":
    logger.info("🧪 SIMPLE COMMAND SYNC TEST")
    logger.info("=" * 50)
    logger.info("Testing with just 3 commands to isolate the sync issue")
    asyncio.run(test_minimal_sync())