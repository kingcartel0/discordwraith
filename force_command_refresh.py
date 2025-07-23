
#!/usr/bin/env python3
"""
Force Discord Command Cache Refresh
This will clear Discord's command cache and force re-registration
"""

import asyncio
import logging
import os
import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DISCORD_BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN')

async def force_refresh_commands():
    """Force refresh Discord's command cache"""
    
    if not DISCORD_BOT_TOKEN:
        logger.error("DISCORD_BOT_TOKEN not found")
        return
    
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"Connected as {bot.user}")
        
        try:
            # First, clear ALL existing commands
            logger.info("🧹 Clearing all existing Discord commands...")
            
            # Clear global commands
            await bot.tree.clear_commands()
            await bot.tree.sync()
            logger.info("✅ Global commands cleared")
            
            # Clear guild-specific commands for main guild
            main_guild = discord.Object(id=872042429472178208)
            await bot.tree.clear_commands(guild=main_guild)
            await bot.tree.sync(guild=main_guild)
            logger.info("✅ Guild commands cleared")
            
            # Wait a moment for Discord to process
            await asyncio.sleep(3)
            
            # Now register essential commands only
            @bot.tree.command(name="test-refresh", description="Test command to verify refresh worked")
            async def test_refresh(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Command refresh successful! Commands are working.", ephemeral=True)
            
            @bot.tree.command(name="verify-status", description="Check if bot commands are responsive")
            async def verify_status(interaction: discord.Interaction):
                await interaction.response.send_message("🟢 Bot is responsive and commands are working!", ephemeral=True)
            
            # Sync the new commands
            logger.info("🔄 Syncing refreshed commands...")
            synced = await bot.tree.sync()
            logger.info(f"✅ Synced {len(synced)} commands globally")
            
            # Also sync to main guild
            guild_synced = await bot.tree.sync(guild=main_guild)
            logger.info(f"✅ Synced {len(guild_synced)} commands to main guild")
            
            logger.info("🎉 Command refresh complete! Try typing '/' in Discord now.")
            
        except Exception as e:
            logger.error(f"Error during refresh: {e}")
        finally:
            await bot.close()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Bot startup error: {e}")

if __name__ == '__main__':
    asyncio.run(force_refresh_commands())
