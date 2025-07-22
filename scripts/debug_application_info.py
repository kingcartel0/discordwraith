#!/usr/bin/env python3
"""
Debug Application Configuration
Check if there are any mismatches in application ID, permissions, or OAuth2 scopes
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

async def debug_application():
    """Debug Discord application configuration"""
    
    if not DISCORD_BOT_TOKEN:
        logger.error("DISCORD_BOT_TOKEN environment variable not found")
        return
    
    # Create minimal bot instance
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"Bot User: {bot.user.name}#{bot.user.discriminator}")
        logger.info(f"Bot ID: {bot.user.id}")
        logger.info(f"Bot Application ID: {bot.application_id}")
        
        # Check if application ID matches user ID (should be the same for bots)
        if bot.user.id == bot.application_id:
            logger.info("✅ Application ID matches Bot ID - configuration correct")
        else:
            logger.error(f"❌ ID MISMATCH! Bot ID: {bot.user.id}, App ID: {bot.application_id}")
        
        # Check application info
        try:
            app_info = await bot.application_info()
            logger.info(f"Application Name: {app_info.name}")
            logger.info(f"Application Owner: {app_info.owner}")
            logger.info(f"Application Public: {app_info.bot_public}")
            logger.info(f"Application Bot Require Code Grant: {app_info.bot_require_code_grant}")
        except Exception as e:
            logger.error(f"Failed to get application info: {e}")
        
        # Check CARTEL guild permissions in detail
        cartel_guild_id = 872042429472178208
        cartel_guild = bot.get_guild(cartel_guild_id)
        
        if cartel_guild and cartel_guild.me:
            logger.info(f"CARTEL Guild: {cartel_guild.name}")
            logger.info(f"Bot Member: {cartel_guild.me}")
            
            perms = cartel_guild.me.guild_permissions
            logger.info(f"Permissions - Use Application Commands: {perms.use_application_commands}")
            logger.info(f"Permissions - Send Messages: {perms.send_messages}")
            logger.info(f"Permissions - Administrator: {perms.administrator}")
            
            # Check if bot was added with correct scope
            try:
                invite_perms = discord.Permissions(applications_commands=True)
                logger.info(f"Required application command permissions: {invite_perms.value}")
            except:
                pass
                
        # Try a different approach - clear and re-sync
        logger.info("🧹 Attempting to clear and re-sync commands...")
        
        # First try to clear global commands
        try:
            await bot.tree.clear()
            logger.info("✅ Cleared local command tree")
        except Exception as e:
            logger.error(f"Error clearing commands: {e}")
        
        # Register one simple command
        @bot.tree.command(name="test", description="Simple test command")
        async def test_cmd(interaction: discord.Interaction):
            await interaction.response.send_message("Working!", ephemeral=True)
        
        logger.info(f"Re-registered {len(bot.tree.get_commands())} commands")
        
        # Try syncing to guild again
        if cartel_guild:
            try:
                logger.info("🔄 Re-attempting guild sync after clearing...")
                synced = await bot.tree.sync(guild=cartel_guild)
                logger.info(f"✅ Sync result: {len(synced)} commands")
                
                if len(synced) == 0:
                    logger.warning("❌ Still getting 0 commands - this indicates a Discord API or application configuration issue")
                    logger.warning("Possible causes:")
                    logger.warning("1. Bot wasn't invited with 'applications.commands' scope")
                    logger.warning("2. Discord API caching issues")
                    logger.warning("3. Application interaction endpoint configuration")
                    
            except Exception as e:
                logger.error(f"Re-sync failed: {e}")
                
        await bot.close()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Failed to start debug bot: {e}")

if __name__ == "__main__":
    logger.info("🔍 DISCORD APPLICATION DEBUG")
    logger.info("=" * 50)
    asyncio.run(debug_application())