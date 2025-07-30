#!/usr/bin/env python3
"""
Send @everyone announcement for new verification round
"""

import asyncio
import discord
import os
from datetime import datetime, timezone

# Configure intents
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

# Bot configuration
GUILD_ID = 872042429472178208
CHANNEL_ID = 1373451738379583529  # visitor-notice channel

async def send_announcement():
    """Send @everyone announcement for verification round"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return
    
    # Initialize bot
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"🤖 Connected as {bot.user}")
        
        try:
            # Get guild and channel
            guild = bot.get_guild(GUILD_ID)
            if not guild:
                print(f"❌ Guild {GUILD_ID} not found")
                await bot.close()
                return
            
            channel = guild.get_channel(CHANNEL_ID)
            if not channel:
                print(f"❌ Channel {CHANNEL_ID} not found")
                await bot.close()
                return
            
            print(f"📤 Sending @everyone announcement to {channel.name}")
            
            # Send @everyone announcement
            message = await channel.send("@everyone **NEXT ROUND OF VERIFICATIONS**")
            
            print(f"✅ Announcement sent successfully (Message ID: {message.id})")
            
        except Exception as e:
            print(f"❌ Error sending announcement: {e}")
        finally:
            await bot.close()
    
    # Start bot
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Bot connection error: {e}")

if __name__ == "__main__":
    asyncio.run(send_announcement())