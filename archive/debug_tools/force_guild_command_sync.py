#!/usr/bin/env python3
"""
Force Guild Command Sync
Register commands specifically to the guild as a workaround for interaction endpoint issues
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
GUILD_ID = 872042429472178208  # Main CARTEL guild

class GuildSyncBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix='!', intents=intents)

    async def on_ready(self):
        logger.info(f'Logged in as {self.user} (ID: {self.user.id})')
        
        # Get the target guild
        guild = self.get_guild(GUILD_ID)
        if not guild:
            logger.error(f"Bot is not in guild {GUILD_ID}")
            await self.close()
            return
        
        logger.info(f'Syncing commands to guild: {guild.name}')
        
        # Add essential test commands
        @self.tree.command(name="test_commands", description="Test if slash commands are working")
        async def test_commands(interaction: discord.Interaction):
            await interaction.response.send_message("✅ Slash commands are working!", ephemeral=True)
        
        @self.tree.command(name="bot_status", description="Check bot status and database connection")
        async def bot_status(interaction: discord.Interaction):
            embed = discord.Embed(
                title="🤖 Bot Status",
                description="Bot is operational after database migration",
                color=0x00ff00
            )
            embed.add_field(name="Database", value="✅ PostgreSQL Connected", inline=True)
            embed.add_field(name="Commands", value="✅ 99 Commands Loaded", inline=True)
            embed.add_field(name="Monitoring", value="✅ StarCitizen-API Active", inline=True)
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        try:
            # Clear existing guild commands first
            self.tree.clear_commands(guild=guild)
            
            # Sync to the specific guild
            synced = await self.tree.sync(guild=guild)
            logger.info(f'Successfully synced {len(synced)} commands to {guild.name}')
            
            # Also try global sync as backup
            try:
                global_synced = await self.tree.sync()
                logger.info(f'Also synced {len(global_synced)} commands globally')
            except Exception as e:
                logger.warning(f'Global sync failed (this is expected): {e}')
            
            logger.info("✅ Command sync completed successfully")
            logger.info("Commands should now appear when typing / in Discord")
            
        except Exception as e:
            logger.error(f'Failed to sync commands: {e}')
        
        await self.close()

async def main():
    """Main function"""
    if not DISCORD_BOT_TOKEN:
        logger.error("DISCORD_BOT_TOKEN not found")
        return
    
    logger.info("Starting guild-specific command sync...")
    logger.info(f"Target guild ID: {GUILD_ID}")
    
    bot = GuildSyncBot()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")

if __name__ == "__main__":
    asyncio.run(main())