
#!/usr/bin/env python3
"""
Send initial verification announcement to start the 12-hour cycle
"""

import discord
import asyncio
import os
from datetime import datetime, timezone, timedelta

async def send_initial_verification():
    """Send initial verification announcement"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return
    
    # Configure intents
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    # Initialize bot
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"🤖 Connected as {bot.user}")
        
        try:
            # Get guild and channel
            guild = bot.get_guild(872042429472178208)
            if not guild:
                print("❌ Guild not found")
                await bot.close()
                return
            
            channel = guild.get_channel(1373451738379583529)  # visitor-notice
            if not channel:
                print("❌ Channel not found")
                await bot.close()
                return
            
            print(f"📤 Sending initial verification embed to {channel.name}")
            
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
            print(f"✅ Initial verification embed sent successfully (Message ID: {message.id})")
            print(f"⏰ Next verification announcement scheduled for: {future_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            
        except discord.Forbidden:
            print("❌ No permission to send message to this channel")
        except discord.HTTPException as e:
            print(f"❌ Discord HTTP error: {e}")
        except Exception as e:
            print(f"❌ Error sending embed: {e}")
        finally:
            await bot.close()
    
    # Start bot
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Bot connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(send_initial_verification())
