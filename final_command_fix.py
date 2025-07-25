#!/usr/bin/env python3
"""
Final command registration fix - force sync with extended retry logic
"""

import discord
from discord.ext import commands
import asyncio
import os
import logging
from direct_command_fix import integrate_direct_commands

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def final_command_sync():
    """Final attempt to sync commands with extended retry logic"""
    logger.info("🚀 FINAL COMMAND SYNC ATTEMPT")
    
    intents = discord.Intents.default()
    intents.message_content = True
    
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"✅ Connected as {bot.user}")
        
        # Integrate commands directly
        success = integrate_direct_commands(bot)
        
        if success:
            logger.info("📋 Commands integrated into bot tree")
            
            # Try immediate sync to CARTEL guild
            guild_id = 872042429472178208
            guild = bot.get_guild(guild_id)
            
            if guild:
                try:
                    # Clear existing commands first
                    bot.tree.clear_commands(guild=guild)
                    logger.info("🧹 Cleared existing guild commands")
                    
                    # Sync new commands
                    synced = await bot.tree.sync(guild=guild)
                    logger.info(f"✅ GUILD SYNC SUCCESS: {len(synced)} commands")
                    
                    for cmd in synced:
                        logger.info(f"  ✓ /{cmd.name}")
                    
                    logger.info("🎉 COMMANDS SHOULD NOW BE VISIBLE!")
                    
                except discord.HTTPException as e:
                    if e.status == 429:
                        logger.warning(f"⏳ Rate limited: {e.retry_after}s")
                        
                        # Wait for rate limit and try global sync
                        logger.info("🌍 Attempting global sync instead...")
                        try:
                            await asyncio.sleep(5)
                            global_synced = await bot.tree.sync()
                            logger.info(f"✅ GLOBAL SYNC SUCCESS: {len(global_synced)} commands")
                            
                            for cmd in global_synced:
                                logger.info(f"  ✓ /{cmd.name}")
                                
                        except Exception as global_e:
                            logger.error(f"Global sync failed: {global_e}")
                    else:
                        logger.error(f"Sync error: {e}")
            
            # List all registered commands
            all_commands = bot.tree.get_commands()
            logger.info(f"📊 Total commands registered: {len(all_commands)}")
            
            for cmd in all_commands:
                logger.info(f"  📋 {cmd.name}: {cmd.description}")
        
        await bot.close()
    
    try:
        await bot.start(os.getenv('DISCORD_TOKEN'))
    except Exception as e:
        logger.error(f"Bot start error: {e}")

if __name__ == "__main__":
    asyncio.run(final_command_sync())