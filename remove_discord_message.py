#!/usr/bin/env python3
"""
Remove specific Discord message
"""

import discord
from discord.ext import commands
import asyncio
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def remove_message():
    """Remove the specified Discord message"""
    
    # Message details from URL
    channel_id = 1328948377810894858
    message_id = 1398339057221632141
    
    intents = discord.Intents.default()
    intents.message_content = True
    
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"✅ Connected as {bot.user}")
        
        try:
            # Get the channel
            channel = bot.get_channel(channel_id)
            if not channel:
                logger.error(f"❌ Channel {channel_id} not found")
                await bot.close()
                return
            
            logger.info(f"📋 Found channel: #{channel.name}")
            
            # Get the message
            try:
                message = await channel.fetch_message(message_id)
                logger.info(f"📄 Found message: {message.content[:100]}...")
                
                # Delete the message
                await message.delete()
                logger.info("✅ Message deleted successfully")
                
            except discord.NotFound:
                logger.info("ℹ️ Message not found (may already be deleted)")
            except discord.Forbidden:
                logger.error("❌ No permission to delete this message")
            except Exception as e:
                logger.error(f"❌ Error deleting message: {e}")
                
        except Exception as e:
            logger.error(f"❌ Error: {e}")
        
        await bot.close()
    
    try:
        await bot.start(os.getenv('DISCORD_TOKEN'))
    except Exception as e:
        logger.error(f"Bot start error: {e}")

if __name__ == "__main__":
    asyncio.run(remove_message())