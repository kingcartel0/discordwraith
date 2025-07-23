
#!/usr/bin/env python3
"""
Emergency Command Sync - Bypasses Discord rate limits using incremental sync
"""

import asyncio
import discord
from discord.ext import commands
import logging
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DISCORD_BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN')

async def emergency_sync():
    """Emergency sync that works around rate limits"""
    if not DISCORD_BOT_TOKEN:
        logger.error("DISCORD_BOT_TOKEN not found")
        return

    # Create minimal bot
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!', intents=intents)

    @bot.event
    async def on_ready():
        logger.info(f"🚀 Emergency sync started as {bot.user}")
        
        try:
            # Strategy 1: Clear ALL commands first (this often bypasses rate limits)
            logger.info("🧹 Clearing all existing Discord commands...")
            try:
                bot.tree.clear_commands(guild=None)  # Clear global
                
                # Clear guild-specific commands for main guild
                main_guild = bot.get_guild(872042429472178208)
                if main_guild:
                    bot.tree.clear_commands(guild=main_guild)
                    logger.info(f"Cleared commands for {main_guild.name}")
                
                # Force sync the clear
                await bot.tree.sync()
                logger.info("✅ All commands cleared successfully")
                
                # Wait a moment
                await asyncio.sleep(5)
                
            except discord.HTTPException as e:
                if e.status != 429:  # Don't worry about rate limits here
                    logger.warning(f"Clear failed: {e}")
            
            # Strategy 2: Register only essential commands
            logger.info("📝 Registering essential commands only...")
            
            @bot.tree.command(name="ping", description="Test if bot commands are working")
            async def ping(interaction: discord.Interaction):
                await interaction.response.send_message("🏓 Pong! Commands are working!", ephemeral=True)
            
            @bot.tree.command(name="status", description="Check your verification status")
            async def status_cmd(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Status command is working! Use the main bot for full features.", ephemeral=True)
            
            @bot.tree.command(name="generate_code", description="Generate verification code")
            async def generate_code(interaction: discord.Interaction, sc_handle: str):
                await interaction.response.send_message(f"🔢 Would generate code for {sc_handle}. Use main bot for actual verification.", ephemeral=True)
            
            # Strategy 3: Guild-specific sync first (often works when global fails)
            if main_guild:
                try:
                    logger.info(f"🎯 Syncing to {main_guild.name} specifically...")
                    synced = await bot.tree.sync(guild=main_guild)
                    logger.info(f"✅ Guild sync successful: {len(synced)} commands")
                    
                    # If guild sync works, try global
                    await asyncio.sleep(3)
                    logger.info("🌍 Attempting global sync...")
                    global_synced = await bot.tree.sync()
                    logger.info(f"✅ Global sync successful: {len(global_synced)} commands")
                    
                except discord.HTTPException as e:
                    if e.status == 429:
                        logger.warning("Still rate limited, but guild commands may be working")
                    else:
                        logger.error(f"Sync error: {e}")
            
            logger.info("🎉 Emergency sync complete! Check Discord for working commands.")
            
        except Exception as e:
            logger.error(f"Emergency sync failed: {e}")
        finally:
            await bot.close()

    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Bot start failed: {e}")

if __name__ == "__main__":
    logger.info("🚨 EMERGENCY COMMAND SYNC")
    logger.info("This will clear all commands and register essentials only")
    asyncio.run(emergency_sync())
