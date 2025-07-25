#!/usr/bin/env python3
"""
Force immediate command sync to make commands visible
"""

import discord
from discord.ext import commands
import asyncio
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_sync_commands():
    """Force sync commands immediately"""
    logger.info("🚀 FORCING IMMEDIATE COMMAND SYNC")
    
    intents = discord.Intents.default()
    intents.message_content = True
    
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"✅ Connected as {bot.user}")
        
        try:
            # Import and integrate commands
            from direct_command_fix import integrate_direct_commands
            success = integrate_direct_commands(bot)
            
            if success:
                logger.info("📋 Commands integrated, forcing sync...")
                
                # Get CARTEL guild
                guild_id = 872042429472178208
                guild = bot.get_guild(guild_id)
                
                if guild:
                    # Try guild sync first
                    try:
                        synced = await bot.tree.sync(guild=guild)
                        logger.info(f"✅ GUILD SYNC: {len(synced)} commands")
                        for cmd in synced:
                            logger.info(f"  ✓ /{cmd.name}")
                    except discord.HTTPException as e:
                        if e.status == 429:
                            logger.warning("Rate limited, trying global sync...")
                        else:
                            logger.error(f"Guild sync error: {e}")
                    
                    # Always try global sync as backup
                    try:
                        await asyncio.sleep(2)
                        global_synced = await bot.tree.sync()
                        logger.info(f"✅ GLOBAL SYNC: {len(global_synced)} commands")
                        for cmd in global_synced:
                            logger.info(f"  🌍 /{cmd.name}")
                    except Exception as ge:
                        logger.error(f"Global sync error: {ge}")
                
                # List all commands
                all_commands = bot.tree.get_commands()
                logger.info(f"📊 TOTAL COMMANDS: {len(all_commands)}")
                
                logger.info("🎉 SYNC COMPLETE - Commands should be visible!")
                
        except Exception as e:
            logger.error(f"Sync process error: {e}")
            import traceback
            logger.error(traceback.format_exc())
        
        await bot.close()
    
    try:
        await bot.start(os.getenv('DISCORD_TOKEN'))
    except Exception as e:
        logger.error(f"Bot start error: {e}")

if __name__ == "__main__":
    asyncio.run(force_sync_commands())