#!/usr/bin/env python3
"""
Direct Status Fix - Immediately sets bot to DND with discord.gg/cartel
"""
import asyncio
import discord
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def fix_bot_status():
    """Directly fix the bot status"""
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        logger.error("No DISCORD_TOKEN found")
        return
    
    # Create minimal client
    client = discord.Client(intents=discord.Intents.default())
    
    @client.event
    async def on_ready():
        logger.info(f"Connected as {client.user}")
        
        # IMMEDIATELY set status
        await client.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="discord.gg/cartel"
            )
        )
        logger.info("🔴 FIXED: Bot status set to DND (red) watching discord.gg/cartel")
        
        # Wait 5 seconds then close
        await asyncio.sleep(5)
        await client.close()
        logger.info("Status fix complete - closing")
    
    await client.start(token)

if __name__ == "__main__":
    asyncio.run(fix_bot_status())