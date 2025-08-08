
#!/usr/bin/env python3
"""
Force update verification announcement message with new aUEC emoji
"""

import discord
import asyncio
import os
import time
from datetime import datetime, timezone, timedelta

async def force_update_verification_message():
    """Force update the verification announcement message"""
    
    # Get bot token
    bot_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not bot_token:
        print("❌ No Discord token found")
        return
    
    # Message details
    guild_id = 872042429472178208
    channel_id = 1373451738379583529
    message_id = 1403210067284852849
    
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
            # Get guild
            guild = bot.get_guild(guild_id)
            if not guild:
                print(f"❌ Guild {guild_id} not found")
                await bot.close()
                return
            
            # Get channel
            channel = guild.get_channel(channel_id)
            if not channel:
                print(f"❌ Channel {channel_id} not found")
                await bot.close()
                return
            
            # Get message
            try:
                message = await channel.fetch_message(message_id)
                print(f"✅ Found message {message_id}")
            except discord.NotFound:
                print(f"❌ Message {message_id} not found")
                await bot.close()
                return
            
            # Calculate next verification time (12 hours from now)
            current_unix = int(time.time())
            next_verification_unix = current_unix + 43200  # 12 hours
            
            # Create updated embed with new aUEC emoji
            embed = discord.Embed(
                title="<:hidden:1048844842517676073> NEXT ROUND OF VERIFICATIONS",
                description=f"Countdown: <t:{next_verification_unix}:R>",
                color=0x000000,  # Black color
                timestamp=datetime.fromtimestamp(current_unix, timezone.utc)
            )

            embed.add_field(
                name="Perks of joining",
                value="<:nitro:1403197614320779334> 1× Discord Nitro\n<:aUEC:1403321245377761322> [50M AUEC](https://support.robertsspaceindustries.com/hc/en-us/articles/360006492734-Currencies-of-Star-Citizen-UEC-aUEC-REC-Store-Credit)\n> Abide by [Terms](https://discord.com/terms/) and [Guidelines](https://discord.com/guidelines/)",
                inline=False
            )

            # Add the large image
            embed.set_image(url="https://i.ibb.co/5gTFtxtg/0gang.png")

            # Set the thumbnail
            embed.set_thumbnail(url="https://i.ibb.co/Zzbf4Zz8/000000.png")

            embed.set_footer(text="CARTEL")
            
            # Update the message
            await message.edit(embed=embed)
            print(f"✅ Successfully updated verification message {message_id}")
            print(f"📝 Replaced :auec: with <:aUEC:1403321245377761322>")
            print(f"🔗 Message link: https://discord.com/channels/{guild_id}/{channel_id}/{message_id}")
            
        except Exception as e:
            print(f"❌ Error updating message: {e}")
        
        await bot.close()
    
    # Start bot
    try:
        await bot.start(bot_token)
    except Exception as e:
        print(f"❌ Bot connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(force_update_verification_message())
