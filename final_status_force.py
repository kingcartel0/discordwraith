#!/usr/bin/env python3
"""
Final Status Force - Uses invisible characters to bypass Discord cache
"""
import asyncio
import discord
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def final_force():
    token = os.getenv('DISCORD_TOKEN')
    client = discord.Client(intents=discord.Intents.default())
    
    @client.event
    async def on_ready():
        logger.info(f"Connected as {client.user}")
        
        # Use invisible character to force cache refresh
        await client.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="discord.gg/cartel\u200b"  # Zero-width space to force refresh
            )
        )
        logger.info("🔴 FINAL FORCE: DND with invisible character")
        await asyncio.sleep(3)
        
        # Now set clean version
        await client.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="discord.gg/cartel"
            )
        )
        logger.info("🔴 CLEAN VERSION: DND watching discord.gg/cartel")
        
        await asyncio.sleep(5)
        await client.close()
    
    await client.start(token)

if __name__ == "__main__":
    asyncio.run(final_force())