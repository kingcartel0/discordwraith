
#!/usr/bin/env python3
"""
Force a simple command sync to get Wraith online faster
"""
import asyncio
import discord
from discord.ext import commands
import os
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def simple_sync():
    """Simple sync with minimal commands to get bot online"""
    
    # Bot setup
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = commands.Bot(
        command_prefix='!', 
        intents=intents,
        help_command=None
    )
    
    @bot.event
    async def on_ready():
        logger.info(f"Connected as {bot.user}")
        
        try:
            # Clear all commands first to reduce rate limit
            logger.info("Clearing existing commands...")
            bot.tree.clear_commands()
            
            # Add just a few essential commands
            @bot.tree.command(name="ping", description="Test if bot is responding")
            async def ping(interaction: discord.Interaction):
                await interaction.response.send_message("🏓 Pong! Bot is online!", ephemeral=True)
            
            @bot.tree.command(name="status", description="Check bot status")
            async def status(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Wraith bot is online and operational!", ephemeral=True)
            
            # Sync with minimal commands
            logger.info("Syncing minimal commands...")
            synced = await bot.tree.sync()
            logger.info(f"✅ Successfully synced {len(synced)} commands")
            logger.info("🎯 Bot should now appear online in Discord!")
            
        except Exception as e:
            logger.error(f"Sync failed: {e}")
        
        await bot.close()
    
    # Start bot
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        logger.error("No Discord token found")
        return
    
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")

if __name__ == "__main__":
    asyncio.run(simple_sync())
