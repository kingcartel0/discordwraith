#!/usr/bin/env python3
"""
Sync commands to the new bot
"""
import asyncio
import os
import discord
from discord.ext import commands
import logging
import sys

# Add parent directory to path
sys.path.append('..')
sys.path.append('.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def sync_new_bot():
    """Sync all commands to the new bot"""
    token = os.environ.get('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("DISCORD_BOT_TOKEN not found")
        return
    
    # Create bot instance with all intents
    intents = discord.Intents.all()
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"Connected as {bot.user} (ID: {bot.user.id})")
        
        try:
            # Import and register all command modules
            logger.info("Registering command modules...")
            
            # Star Citizen commands
            try:
                from utils.sc_commands import setup as setup_sc
                await setup_sc(bot)
                logger.info("Star Citizen commands registered")
            except Exception as e:
                logger.error(f"Error loading SC commands: {e}")
            
            # Sticky commands
            try:
                from utils.sticky_commands import setup as setup_sticky
                await setup_sticky(bot)
                logger.info("Sticky commands registered")
            except Exception as e:
                logger.error(f"Error loading sticky commands: {e}")
            
            # Verification commands
            try:
                from utils.verification_commands import setup as setup_verify
                await setup_verify(bot)
                logger.info("Verification commands registered")
            except Exception as e:
                logger.error(f"Error loading verification commands: {e}")
                
            # Get all commands
            local_commands = bot.tree.get_commands()
            logger.info(f"Total commands ready for sync: {len(local_commands)}")
            
            # Check current Discord commands
            existing = await bot.tree.fetch_commands()
            logger.info(f"Currently on Discord: {len(existing)} commands")
            
            if len(local_commands) > len(existing):
                logger.info(f"Syncing {len(local_commands) - len(existing)} new commands...")
                
                # Attempt sync
                synced = await bot.tree.sync()
                logger.info(f"✅ Successfully synced {len(synced)} commands!")
                
                # Show synced commands
                for i, cmd in enumerate(synced[:20]):
                    logger.info(f"  {i+1}. /{cmd.name}")
                if len(synced) > 20:
                    logger.info(f"  ... and {len(synced) - 20} more commands")
                    
            else:
                logger.info("All commands already synced")
                
        except discord.HTTPException as e:
            if e.status == 429:
                retry_after = e.response.headers.get('retry-after', '60')
                logger.warning(f"Rate limited - retry in {retry_after} seconds")
            else:
                logger.error(f"HTTP error: {e}")
        except Exception as e:
            logger.error(f"Sync error: {e}")
        finally:
            await bot.close()
    
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"Bot startup error: {e}")

if __name__ == '__main__':
    asyncio.run(sync_new_bot())