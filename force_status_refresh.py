#!/usr/bin/env python3
"""
Force Status Refresh - Changes status multiple times to force Discord refresh
"""
import asyncio
import discord
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_refresh():
    token = os.getenv('DISCORD_TOKEN')
    client = discord.Client(intents=discord.Intents.default())
    
    @client.event
    async def on_ready():
        logger.info(f"Connected as {client.user}")
        
        # Step 1: Set to online to clear cache
        await client.change_presence(status=discord.Status.online)
        logger.info("Step 1: Changed to online")
        await asyncio.sleep(3)
        
        # Step 2: Set to idle to further clear cache
        await client.change_presence(status=discord.Status.idle)
        logger.info("Step 2: Changed to idle")
        await asyncio.sleep(3)
        
        # Step 3: Set to DND with discord.gg/cartel
        await client.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="discord.gg/cartel"
            )
        )
        logger.info("Step 3: FINAL - Set to DND (red) watching discord.gg/cartel")
        await asyncio.sleep(5)
        
        # Step 4: Confirm final status
        await client.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="discord.gg/cartel"
            )
        )
        logger.info("Step 4: CONFIRMED - DND (red) watching discord.gg/cartel")
        
        await asyncio.sleep(5)
        await client.close()
    
    await client.start(token)

if __name__ == "__main__":
    asyncio.run(force_refresh())