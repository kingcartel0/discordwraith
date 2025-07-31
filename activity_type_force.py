#!/usr/bin/env python3
"""
Activity Type Force - Changes activity type to force Discord refresh
"""
import asyncio
import discord
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def activity_force():
    token = os.getenv('DISCORD_TOKEN')
    client = discord.Client(intents=discord.Intents.default())
    
    @client.event
    async def on_ready():
        logger.info(f"Connected as {client.user}")
        
        # Step 1: Set to playing to clear any cache
        await client.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.playing,
                name="discord.gg/cartel"
            )
        )
        logger.info("Step 1: DND playing discord.gg/cartel")
        await asyncio.sleep(4)
        
        # Step 2: Set to listening to further clear cache
        await client.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.listening,
                name="discord.gg/cartel"
            )
        )
        logger.info("Step 2: DND listening to discord.gg/cartel")
        await asyncio.sleep(4)
        
        # Step 3: Final - watching discord.gg/cartel
        await client.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="discord.gg/cartel"
            )
        )
        logger.info("Step 3: FINAL - DND watching discord.gg/cartel")
        
        await asyncio.sleep(8)
        await client.close()
        logger.info("Activity type force complete")
    
    await client.start(token)

if __name__ == "__main__":
    asyncio.run(activity_force())