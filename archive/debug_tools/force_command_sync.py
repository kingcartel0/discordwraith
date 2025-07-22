#!/usr/bin/env python3
"""
Force Discord Slash Command Sync
Manually syncs slash commands to fix registration issues
"""

import discord
from discord.ext import commands
import os
import asyncio
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")

if not DISCORD_BOT_TOKEN:
    print("Error: DISCORD_BOT_TOKEN not found")
    exit(1)

class SyncBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix='!', intents=intents)

    async def on_ready(self):
        logger.info(f'Logged in as {self.user} (ID: {self.user.id})')
        logger.info(f'Bot is in {len(self.guilds)} guilds')
        
        # Clear command tree and sync
        try:
            # Get current commands
            commands = self.tree.get_commands()
            logger.info(f"Found {len(commands)} commands in tree before sync")
            
            # Force sync globally with cache clear
            synced = await self.tree.sync()
            logger.info(f'Successfully synced {len(synced)} slash commands globally')
            
            # Force sync to all guilds to ensure visibility
            for guild in self.guilds:
                try:
                    guild_synced = await self.tree.sync(guild=guild)
                    logger.info(f'Synced {len(guild_synced)} commands to guild {guild.name} ({guild.id})')
                except Exception as e:
                    logger.error(f'Failed to sync to guild {guild.name}: {e}')
                    
                # Small delay to avoid rate limits
                await asyncio.sleep(0.1)
                
        except Exception as e:
            logger.error(f'Failed to sync commands: {e}')
        
        await self.close()

async def main():
    bot = SyncBot()
    
    # Add a simple test command to verify sync works
    @bot.tree.command(name="test_sync", description="Test command to verify sync is working")
    async def test_sync(interaction: discord.Interaction):
        await interaction.response.send_message("Command sync is working!", ephemeral=True)
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Bot failed to start: {e}")

if __name__ == "__main__":
    asyncio.run(main())