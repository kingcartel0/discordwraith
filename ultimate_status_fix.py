#!/usr/bin/env python3
"""
Ultimate Status Fix - Forces DND status with multiple attempts
"""
import asyncio
import discord
import os
import logging
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def ultimate_fix():
    token = os.getenv('DISCORD_TOKEN')
    client = discord.Client(intents=discord.Intents.default())
    
    @client.event
    async def on_ready():
        logger.info(f"🔗 Connected as {client.user}")
        
        # Multiple aggressive status changes
        for attempt in range(1, 6):
            try:
                await client.change_presence(
                    status=discord.Status.dnd,
                    activity=discord.Activity(
                        type=discord.ActivityType.watching,
                        name="discord.gg/cartel"
                    )
                )
                logger.info(f"🔴 Attempt {attempt}: Set DND watching discord.gg/cartel")
                await asyncio.sleep(2)
            except Exception as e:
                logger.error(f"Attempt {attempt} failed: {e}")
        
        # Final confirmation
        logger.info("🔴 ULTIMATE FIX COMPLETE - Bot should be DND (red) with discord.gg/cartel")
        await asyncio.sleep(5)
        await client.close()
    
    await client.start(token)

if __name__ == "__main__":
    asyncio.run(ultimate_fix())