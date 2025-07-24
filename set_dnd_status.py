#!/usr/bin/env python3
"""
Quick DND status fix for Discord bot
"""
import discord
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

async def set_dnd_status():
    """Set bot status to DND"""
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    intents.members = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"✅ Connected as {bot.user}")
        
        # Set DND status immediately
        await bot.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="CARTEL operations | DND mode"
            )
        )
        print("✅ Status set to DND")
        
        # Wait a moment then close
        await asyncio.sleep(2)
        await bot.close()
    
    # Connect with bot token
    token = os.getenv('DISCORD_BOT_TOKEN')
    if token:
        await bot.start(token)
    else:
        print("❌ No Discord bot token found")

if __name__ == "__main__":
    asyncio.run(set_dnd_status())