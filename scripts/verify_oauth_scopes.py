#!/usr/bin/env python3
"""
Verify OAuth2 Scopes and Bot Configuration
Check if the bot actually has the applications.commands scope after re-invitation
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

async def verify_scopes_and_config():
    """Verify OAuth2 scopes and bot configuration"""
    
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
        
        # Get CARTEL guild for testing
        cartel_guild_id = 872042429472178208
        cartel_guild = bot.get_guild(cartel_guild_id)
        
        if not cartel_guild:
            logger.error("❌ CARTEL guild not found")
            await bot.close()
            return
            
        logger.info(f"Testing in guild: {cartel_guild.name}")
        
        # Check bot member object
        bot_member = cartel_guild.get_member(bot.user.id)
        if bot_member:
            logger.info(f"✅ Bot is a member of {cartel_guild.name}")
            logger.info(f"Bot permissions: {bot_member.guild_permissions.value}")
            
            # Check specific permissions
            perms = bot_member.guild_permissions
            logger.info(f"Use Application Commands: {perms.use_application_commands}")
            logger.info(f"Administrator: {perms.administrator}")
        else:
            logger.error("❌ Bot member object not found in guild")
            
        # Try to manually check if Discord API accepts commands
        logger.info("🔍 Testing direct Discord API interaction...")
        
        # Register a minimal test command
        @bot.tree.command(name="scopetest", description="Test if OAuth2 scopes work")
        async def scope_test(interaction: discord.Interaction):
            await interaction.response.send_message("Scope test successful!", ephemeral=True)
            
        logger.info("Registered test command locally")
        
        # Check what the sync operation actually returns
        try:
            logger.info("Attempting guild sync with detailed error reporting...")
            
            # Use the direct sync call and capture any exceptions
            synced_commands = await bot.tree.sync(guild=cartel_guild)
            
            logger.info(f"Sync operation completed")
            logger.info(f"Returned commands: {len(synced_commands)}")
            
            if len(synced_commands) == 0:
                logger.error("❌ OAUTH2 SCOPE ISSUE CONFIRMED")
                logger.error("The sync operation succeeds but returns 0 commands.")
                logger.error("This indicates the bot lacks 'applications.commands' OAuth2 scope.")
                logger.error("")
                logger.error("SOLUTIONS:")
                logger.error("1. Check if you used the correct invite URL with both scopes:")
                logger.error("   https://discord.com/oauth2/authorize?client_id=923243165090197582&scope=bot+applications.commands&permissions=2416307294")
                logger.error("")
                logger.error("2. If you did use the correct URL, try:")
                logger.error("   - Kick the bot from the server completely")
                logger.error("   - Wait 30 seconds")
                logger.error("   - Re-invite using the scoped URL")
                logger.error("")
                logger.error("3. Alternative: Check Discord Developer Portal")
                logger.error("   - Go to https://discord.com/developers/applications/923243165090197582")
                logger.error("   - Check OAuth2 > General for scope configuration")
                
            else:
                logger.info("✅ SUCCESS! Commands are now syncing properly")
                command_names = [cmd.name for cmd in synced_commands]
                logger.info(f"Synced commands: {', '.join(command_names)}")
                
        except discord.HTTPException as e:
            logger.error(f"HTTP error during sync: {e}")
            logger.error(f"Status: {e.status}")
            logger.error(f"Code: {e.code}")
            
        except Exception as e:
            logger.error(f"Unexpected error during sync: {e}")
            import traceback
            traceback.print_exc()
            
        await bot.close()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Failed to start verification bot: {e}")

if __name__ == "__main__":
    logger.info("🔍 OAUTH2 SCOPE VERIFICATION")
    logger.info("=" * 50)
    asyncio.run(verify_scopes_and_config())