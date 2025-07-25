#!/usr/bin/env python3
"""
Force test price refresh notification to verify lifecycle channel
"""
import asyncio
import os
import sys
import discord
from discord.ext import commands
import psycopg2
from datetime import datetime, timezone

# Add current directory to path
sys.path.append('.')

async def test_force_notification():
    """Test sending a price notification directly"""
    print("🔔 Testing price refresh notification to lifecycle channel...")
    
    try:
        # Create minimal bot
        intents = discord.Intents.default()
        bot = commands.Bot(command_prefix='!test_', intents=intents)
        
        @bot.event
        async def on_ready():
            print(f"🤖 Test bot connected as {bot.user}")
            
            try:
                # Get lifecycle channel
                lifecycle_channel_id = 1328948377810894858
                channel = bot.get_channel(lifecycle_channel_id)
                
                if channel:
                    print(f"✅ Found channel: {channel.name}")
                    
                    # Create test price notification embed
                    embed = discord.Embed(
                        title="💰 Test Price Update Notification",
                        description="Testing price refresh notifications to lifecycle channel",
                        color=0x00d4ff,
                        timestamp=datetime.now(timezone.utc)
                    )
                    
                    embed.add_field(
                        name="🏷️ Server Name",
                        value="**Test:** Price refresh notification system",
                        inline=False
                    )
                    
                    embed.add_field(
                        name="📊 Test Price",
                        value="**LTC:** $115.43",
                        inline=True
                    )
                    
                    embed.set_footer(text="Test Notification • Price Refresh System")
                    
                    await channel.send(embed=embed)
                    print(f"✅ Test notification sent to {channel.name}")
                    
                else:
                    print(f"❌ Channel {lifecycle_channel_id} not found")
                    
            except Exception as e:
                print(f"❌ Test failed: {e}")
            
            await bot.close()
        
        # Run the bot
        token = os.getenv('DISCORD_BOT_TOKEN')
        if token:
            await bot.start(token)
        else:
            print("❌ No Discord token found")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_force_notification())