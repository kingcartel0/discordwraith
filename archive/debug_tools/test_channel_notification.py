#!/usr/bin/env python3

import asyncio
import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Discord bot token
TOKEN = os.getenv('DISCORD_BOT_TOKEN')

# Initialize bot
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'Bot logged in as {bot.user}')
    
    # Test channel notification
    guild_id = 872042429472178208
    channel_id = 1372689943775936714
    
    guild = bot.get_guild(guild_id)
    if guild:
        channel = guild.get_channel(channel_id)
        if channel:
            # Send test notification
            embed = discord.Embed(
                title="🔔 Test Notification",
                description="Testing Telegram username monitoring notification system",
                color=0x00ff00
            )
            embed.add_field(name="Test Status", value="✅ Channel connection working", inline=False)
            embed.add_field(name="Username", value="@somberwraith", inline=True)
            embed.add_field(name="Status", value="available → taken", inline=True)
            embed.set_footer(text="Test notification sent successfully")
            
            try:
                await channel.send(embed=embed)
                print(f"✅ Test notification sent to {channel.name}")
            except Exception as e:
                print(f"❌ Failed to send test notification: {e}")
        else:
            print(f"❌ Channel {channel_id} not found")
    else:
        print(f"❌ Guild {guild_id} not found")
    
    # Close bot after test
    await bot.close()

if __name__ == "__main__":
    asyncio.run(bot.start(TOKEN))