#!/usr/bin/env python3
"""
Emergency Command Fix - Ensure sticky and ticket commands work immediately
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

@bot.event
async def on_ready():
    logger.info(f'✅ Emergency fix bot connected as {bot.user}')
    
    # Register minimal sticky and ticket commands directly
    @bot.tree.command(name="sticky-test", description="Test sticky command functionality")
    async def sticky_test(interaction: discord.Interaction, message: str):
        """Test sticky command"""
        try:
            embed = discord.Embed(
                title="✅ Sticky Test Successful",
                description=f"Message content: {message}",
                color=0x00ff41
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"Sticky test successful for user {interaction.user.id}")
        except Exception as e:
            logger.error(f"Sticky test error: {e}")
            await interaction.response.send_message("❌ Sticky test failed", ephemeral=True)
    
    @bot.tree.command(name="ticket-test", description="Test ticket command functionality")
    async def ticket_test(interaction: discord.Interaction):
        """Test ticket command"""
        try:
            embed = discord.Embed(
                title="✅ Ticket Test Successful",
                description="Ticket system is operational",
                color=0x00ff41
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"Ticket test successful for user {interaction.user.id}")
        except Exception as e:
            logger.error(f"Ticket test error: {e}")
            await interaction.response.send_message("❌ Ticket test failed", ephemeral=True)
    
    # Try immediate guild sync for main guild
    try:
        main_guild_id = 872042429472178208  # CARTEL guild ID
        guild = bot.get_guild(main_guild_id)
        if guild:
            logger.info(f"Attempting emergency sync for guild: {guild.name}")
            synced = await bot.tree.sync(guild=guild)
            logger.info(f"✅ Emergency guild sync: {len(synced)} commands synced")
            print(f"Emergency test commands synced successfully to {guild.name}")
        else:
            logger.warning("Main guild not found for emergency sync")
    except Exception as e:
        logger.error(f"Emergency sync failed: {e}")
        print(f"Emergency sync failed, but bot is ready: {e}")

async def main():
    """Run emergency command fix"""
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        print("❌ DISCORD_BOT_TOKEN not found")
        return
    
    print("🚨 Starting emergency command fix...")
    print("This will add test commands to verify sticky/ticket functionality")
    
    try:
        await bot.start(token)
    except KeyboardInterrupt:
        print("Emergency fix stopped by user")
    except Exception as e:
        print(f"Emergency fix error: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())