
#!/usr/bin/env python3
"""
Send verification announcement every 12 hours to visitor-notice channel
"""

import discord
import asyncio
import os
import time
from datetime import datetime, timezone, timedelta

# Configure intents
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

# Bot configuration
GUILD_ID = 872042429472178208
CHANNEL_ID = 1373451738379583529  # visitor-notice channel

async def run_verification_announcements():
    """Run verification announcements every 12 hours"""
    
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
        
        while True:
            try:
                # Get guild and channel
                guild = bot.get_guild(GUILD_ID)
                if not guild:
                    print(f"❌ Guild {GUILD_ID} not found")
                    await asyncio.sleep(300)  # Wait 5 minutes before retry
                    continue
                
                channel = guild.get_channel(CHANNEL_ID)
                if not channel:
                    print(f"❌ Channel {CHANNEL_ID} not found")
                    await asyncio.sleep(300)  # Wait 5 minutes before retry
                    continue
                
                print(f"📤 Sending verification embed to {channel.name}")
                
                # Calculate timestamp for next round (12 hours from now)
                future_time = datetime.now(timezone.utc) + timedelta(hours=12)
                unix_timestamp = int(future_time.timestamp())
                
                # Create the embed
                embed = discord.Embed(
                    title="<:hidden:1048844842517676073> NEXT ROUND OF VERIFICATIONS",
                    description=f"Countdown: <t:{unix_timestamp}:R>",
                    color=0x5865F2,  # Discord blurple color
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.add_field(
                    name="Requirements",
                    value="• Star Citizen account\n• CARTEL organization membership\n• Active Discord account",
                    inline=False
                )
                
                embed.add_field(
                    name="Verification Process",
                    value="1. Click the verification button when available\n2. Follow the RSI profile instructions\n3. Complete the verification steps\n4. Receive verified role automatically",
                    inline=False
                )
                
                embed.add_field(
                    name="Perks of joining",
                    value="🎁 𝟙ˣ Discord Nitro for all new initiates",
                    inline=False
                )
                
                embed.set_footer(
                    text="CARTEL • Elite Discord Community",
                    icon_url="https://cdn.discordapp.com/attachments/872042429472178211/1328948377810894858/cartel_icon.png"
                )
                
                # Send the embed with @everyone ping
                message = await channel.send("@everyone", embed=embed)
                print(f"✅ Verification embed sent successfully (Message ID: {message.id})")
                print(f"⏰ Next verification announcement in 12 hours at {future_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")
                
                # Wait exactly 12 hours (43200 seconds) before sending next announcement
                await asyncio.sleep(43200)  # 12 hours = 43200 seconds
                
            except discord.Forbidden:
                print("❌ No permission to send message to this channel")
                await asyncio.sleep(300)  # Wait 5 minutes before retry
            except discord.HTTPException as e:
                print(f"❌ Discord HTTP error: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes before retry
            except Exception as e:
                print(f"❌ Error sending embed: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes before retry
    
    # Start bot
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Bot connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(run_verification_announcements())
