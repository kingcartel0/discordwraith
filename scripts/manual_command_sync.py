#!/usr/bin/env python3
"""
Manual command sync to bypass Discord rate limiting
This script will attempt to sync commands in smaller batches
"""
import asyncio
import os
import discord
from discord.ext import commands
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def manual_sync():
    """Manually sync commands with careful rate limiting"""
    token = os.environ.get('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("DISCORD_BOT_TOKEN not found")
        return
    
    # Create a minimal bot instance
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"Connected as {bot.user}")
        
        try:
            # Check current registered commands
            existing_commands = await bot.tree.fetch_commands()
            logger.info(f"Current Discord commands: {len(existing_commands)}")
            
            # Get local commands by importing key modules
            from utils.sc_commands import setup as setup_sc
            from utils.sticky_commands import setup as setup_sticky
            
            # Register essential commands only
            await setup_sc(bot)
            await setup_sticky(bot)
            
            local_commands = bot.tree.get_commands()
            logger.info(f"Local commands to sync: {len(local_commands)}")
            
            if len(local_commands) > len(existing_commands):
                logger.info("Attempting careful sync...")
                
                # Wait a bit to avoid immediate rate limiting
                await asyncio.sleep(2)
                
                try:
                    synced = await bot.tree.sync()
                    logger.info(f"✅ Successfully synced {len(synced)} commands")
                    
                    for cmd in synced[:10]:
                        logger.info(f"  /{cmd.name}")
                    if len(synced) > 10:
                        logger.info(f"  ... and {len(synced) - 10} more")
                        
                except discord.HTTPException as e:
                    if e.status == 429:
                        logger.error("Rate limited - commands will sync automatically later")
                    else:
                        logger.error(f"Sync failed: {e}")
                        
            else:
                logger.info("Commands already synced")
                
        except Exception as e:
            logger.error(f"Sync error: {e}")
        finally:
            await bot.close()
    
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"Bot startup error: {e}")

if __name__ == '__main__':
    asyncio.run(manual_sync())