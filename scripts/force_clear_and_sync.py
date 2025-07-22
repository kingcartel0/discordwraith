#!/usr/bin/env python3
"""
Force Clear and Sync - Nuclear Option
Completely clear all commands and try fresh sync with maximum debugging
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

async def nuclear_sync_approach():
    """Nuclear approach - clear everything and force sync"""
    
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
        
        # Get guild
        cartel_guild_id = 872042429472178208
        cartel_guild = bot.get_guild(cartel_guild_id)
        
        if not cartel_guild:
            logger.error("❌ CARTEL guild not found - bot may not be properly invited")
            await bot.close()
            return
            
        logger.info(f"Working with guild: {cartel_guild.name}")
        
        # Step 1: Try to clear global commands first
        try:
            logger.info("🧹 Step 1: Clearing global commands...")
            await bot.tree.sync()  # Sync empty tree globally
            logger.info("✅ Global commands cleared")
        except Exception as e:
            logger.warning(f"Global clear failed: {e}")
            
        # Step 2: Try to clear guild commands
        try:
            logger.info("🧹 Step 2: Clearing guild commands...")
            await bot.tree.sync(guild=cartel_guild)  # Sync empty tree to guild
            logger.info("✅ Guild commands cleared")
        except Exception as e:
            logger.warning(f"Guild clear failed: {e}")
            
        # Step 3: Wait and register one simple command
        await asyncio.sleep(3)
        
        @bot.tree.command(name="nuclear", description="Nuclear sync test command")
        async def nuclear_test(interaction: discord.Interaction):
            await interaction.response.send_message("Nuclear sync worked! 🎉", ephemeral=True)
            
        logger.info("📝 Step 3: Registered nuclear test command")
        
        # Step 4: Try guild sync with the new command
        try:
            logger.info("🚀 Step 4: Attempting guild sync with new command...")
            synced = await bot.tree.sync(guild=cartel_guild)
            
            logger.info(f"Guild sync result: {len(synced)} commands")
            
            if len(synced) > 0:
                logger.info("🎉 SUCCESS! OAuth2 scope is working!")
                for cmd in synced:
                    logger.info(f"  ✅ {cmd.name}: {cmd.description}")
                logger.info("Try typing '/nuclear' in Discord!")
                
                # Now try global sync
                logger.info("🌍 Step 5: Attempting global sync...")
                await asyncio.sleep(2)
                global_synced = await bot.tree.sync()
                logger.info(f"Global sync result: {len(global_synced)} commands")
                
            else:
                logger.error("❌ STILL GETTING 0 COMMANDS")
                logger.error("This confirms OAuth2 scope is missing.")
                logger.error("")
                logger.error("FINAL DIAGNOSIS:")
                logger.error("The bot invitation did not include 'applications.commands' scope.")
                logger.error("")
                logger.error("LAST RESORT SOLUTION:")
                logger.error("1. Go to Discord Developer Portal:")
                logger.error("   https://discord.com/developers/applications/923243165090197582")
                logger.error("2. Go to OAuth2 > URL Generator")
                logger.error("3. Select BOTH 'bot' AND 'applications.commands' scopes")
                logger.error("4. Select Administrator permission")
                logger.error("5. Use the generated URL to invite the bot")
                logger.error("")
                logger.error("Alternative: The bot may need to be invited to a fresh server")
                logger.error("to test if the scope issue persists across all servers.")
                
        except Exception as e:
            logger.error(f"Nuclear sync failed: {e}")
            import traceback
            traceback.print_exc()
            
        await bot.close()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Failed to start nuclear sync bot: {e}")

if __name__ == "__main__":
    logger.info("💥 NUCLEAR COMMAND SYNC")
    logger.info("=" * 50)
    logger.info("This is the most aggressive approach to fix the sync issue")
    asyncio.run(nuclear_sync_approach())