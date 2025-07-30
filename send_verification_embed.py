#!/usr/bin/env python3
"""
Send verification announcement embed to specific channel
"""

import discord
import asyncio
import os
import time
from datetime import datetime, timezone, timedelta

async def send_verification_embed():
    """Send verification announcement embed"""
    
    # Get bot token (try both environment variables)
    bot_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not bot_token:
        print("❌ Neither DISCORD_TOKEN nor DISCORD_BOT_TOKEN found")
        return
    
    # Channel ID where to send the embed
    channel_id = 1373451738379583529
    
    # Calculate timestamp for 12 hours from now
    future_time = datetime.now(timezone.utc) + timedelta(hours=12)
    unix_timestamp = int(future_time.timestamp())
    
    # Create Discord client
    intents = discord.Intents.default()
    intents.message_content = True
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        print(f"🤖 Connected as {client.user}")
        
        try:
            # Get the channel
            channel = client.get_channel(channel_id)
            if not channel:
                print(f"❌ Channel {channel_id} not found")
                await client.close()
                return
            
            print(f"📤 Sending verification embed to {channel.name}")
            
            # Create the embed
            embed = discord.Embed(
                title="<:hidden:1048844842517676073> NEXT ROUND OF VERIFICATIONS",
                description=f"Countdown: <t:{unix_timestamp}:R>",
                color=0x5865F2,  # Discord blurple color
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="Perks of joining",
                value="🎁 𝟙ˣ Discord Nitro for all new initiates",
                inline=False
            )
            
            # Send the embed with @everyone ping
            message = await channel.send("@everyone", embed=embed)
            print(f"✅ Verification embed sent successfully (Message ID: {message.id})")
            
        except discord.Forbidden:
            print("❌ No permission to send message to this channel")
        except discord.HTTPException as e:
            print(f"❌ Discord HTTP error: {e}")
        except Exception as e:
            print(f"❌ Error sending embed: {e}")
        finally:
            await client.close()
    
    try:
        await client.start(bot_token)
    except discord.LoginFailure:
        print("❌ Invalid Discord bot token")
    except Exception as e:
        print(f"❌ Discord connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(send_verification_embed())