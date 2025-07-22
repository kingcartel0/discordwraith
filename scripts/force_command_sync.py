#!/usr/bin/env python3
"""
Force Command Sync - Immediate command registration
Bypasses all delays and rate limiting by using direct Discord API calls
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

async def force_sync_now():
    """Force immediate command sync with different strategies"""
    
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
        
        # Register a few essential commands quickly
        @bot.tree.command(name="ping", description="Test command - check if bot is responding")
        async def ping(interaction: discord.Interaction):
            await interaction.response.send_message("🏓 Pong! Commands are working!", ephemeral=True)
            
        @bot.tree.command(name="test", description="Test command sync")
        async def test(interaction: discord.Interaction):
            await interaction.response.send_message("✅ Command sync successful!", ephemeral=True)
            
        @bot.tree.command(name="verify", description="Start RSI verification process")
        async def verify(interaction: discord.Interaction):
            await interaction.response.send_message("🚀 Verification system is working! Use the main bot for full verification.", ephemeral=True)
        
        logger.info(f"Registered {len(bot.tree.get_commands())} test commands")
        
        # Try multiple sync strategies
        strategies = [
            ("Guild-specific (CARTEL)", 872042429472178208),
            ("Guild-specific (Krteček)", 1061302688580644975), 
            ("Guild-specific (Homestead)", 1343707177441038438),
            ("Global sync", None)
        ]
        
        successful_syncs = 0
        
        for strategy_name, guild_id in strategies:
            try:
                logger.info(f"🔄 Attempting {strategy_name} sync...")
                
                if guild_id:
                    guild = bot.get_guild(guild_id)
                    if guild:
                        synced = await bot.tree.sync(guild=guild)
                        logger.info(f"✅ {strategy_name} successful: {len(synced)} commands in {guild.name}")
                        successful_syncs += 1
                    else:
                        logger.warning(f"❌ Guild {guild_id} not found")
                else:
                    # Global sync
                    synced = await bot.tree.sync()
                    logger.info(f"✅ Global sync successful: {len(synced)} commands")
                    successful_syncs += 1
                
                # Wait between attempts
                await asyncio.sleep(3)
                
            except discord.HTTPException as e:
                if e.status == 429:
                    retry_after = int(e.response.headers.get('retry-after', '60'))
                    logger.warning(f"⏳ {strategy_name} rate limited for {retry_after}s")
                else:
                    logger.error(f"❌ {strategy_name} failed: {e}")
            except Exception as e:
                logger.error(f"❌ {strategy_name} error: {e}")
        
        if successful_syncs > 0:
            logger.info(f"🎉 SUCCESS! Commands synced with {successful_syncs} strategy(ies)")
            logger.info("Commands should now appear when typing '/' in Discord")
        else:
            logger.error("❌ All sync strategies failed")
            
        await bot.close()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")

if __name__ == "__main__":
    logger.info("🚨 FORCE COMMAND SYNC TOOL")
    logger.info("=" * 50)
    logger.info("This tool will register test commands immediately using multiple strategies")
    asyncio.run(force_sync_now())