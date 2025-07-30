
#!/usr/bin/env python3
"""
Send verification announcement to specific channel ID: 1383191739010908270
"""

import discord
import asyncio
import os
from datetime import datetime, timezone, timedelta

async def send_verification_to_channel():
    """Send verification announcement to specific channel"""
    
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
            # Get channel directly by ID
            channel = bot.get_channel(1383191739010908270)
            if not channel:
                print("❌ Channel not found - checking all guilds...")
                # Try to find channel across all guilds
                for guild in bot.guilds:
                    channel = guild.get_channel(1383191739010908270)
                    if channel:
                        print(f"✅ Found channel in guild: {guild.name}")
                        break
                
                if not channel:
                    print("❌ Channel 1383191739010908270 not found in any accessible guild")
                    await bot.close()
                    return
            
            print(f"📤 Sending verification embed to {channel.name} in {channel.guild.name}")
            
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
                name="Perks of joining",
                value="🎁 𝟙ˣ Discord Nitro for all new initiates",
                inline=False
            )
            
            embed.set_footer(
                text="CARTEL"
            )
            
            # Send the embed with @everyone ping
            message = await channel.send("@everyone", embed=embed)
            print(f"✅ Verification embed sent successfully to {channel.name}")
            print(f"📍 Message ID: {message.id}")
            print(f"🔗 Message URL: {message.jump_url}")
            print(f"⏰ Next verification countdown set for: {future_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            
        except discord.Forbidden:
            print("❌ No permission to send message to this channel")
        except discord.HTTPException as e:
            print(f"❌ Discord HTTP error: {e}")
        except Exception as e:
            print(f"❌ Error sending embed: {e}")
            import traceback
            traceback.print_exc()
        finally:
            await bot.close()
    
    # Start bot
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Bot connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(send_verification_to_channel())
