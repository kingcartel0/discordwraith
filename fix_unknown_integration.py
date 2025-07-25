#!/usr/bin/env python3
"""
Fix unknown integration issue by properly syncing commands
"""
import asyncio
import os
import discord
from discord.ext import commands
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot setup with minimal intents to avoid conflicts
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='!fix_', intents=intents)

async def fix_commands():
    """Fix command integration issues"""
    try:
        logger.info("🔧 Starting command integration fix...")
        
        # Wait for bot to be ready
        await bot.wait_until_ready()
        
        # Get current commands
        current_commands = await bot.tree.fetch_commands()
        logger.info(f"📊 Current Discord commands: {len(current_commands)}")
        
        # Clear any problematic commands first
        logger.info("🧹 Clearing existing commands...")
        bot.tree.clear_commands()
        
        # Add basic essential commands
        @bot.tree.command(name="test", description="Test command to verify integration")
        async def test_command(interaction: discord.Interaction):
            await interaction.response.send_message("✅ Commands are working!", ephemeral=True)
        
        # Sync only to the main guild to avoid rate limits
        guild_id = 872042429472178208  # CARTEL guild
        guild = discord.Object(id=guild_id)
        
        logger.info(f"🔄 Syncing commands to guild {guild_id}...")
        synced = await bot.tree.sync(guild=guild)
        logger.info(f"✅ Successfully synced {len(synced)} commands")
        
        logger.info("✅ Command integration fix completed")
        logger.info("Commands should now appear properly in Discord")
        
    except Exception as e:
        logger.error(f"❌ Command fix failed: {e}")
    finally:
        await bot.close()

@bot.event
async def on_ready():
    logger.info(f"🤖 Bot connected as {bot.user}")
    await fix_commands()

if __name__ == "__main__":
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ DISCORD_BOT_TOKEN not found")
        exit(1)
    
    try:
        bot.run(token)
    except Exception as e:
        logger.error(f"❌ Bot run failed: {e}")