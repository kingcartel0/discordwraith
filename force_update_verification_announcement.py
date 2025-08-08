
#!/usr/bin/env python3
"""
Force update the 12-hour verification announcement message with new Discord Nitro and AUEC rewards
"""

import asyncio
import discord
import os
import time
from datetime import datetime, timezone
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
GUILD_ID = 872042429472178208
CHANNEL_ID = 1373451738379583529
MESSAGE_ID = 1403172575810555995  # The specific message to update

async def create_updated_verification_announcement():
    """Create the updated verification announcement embed"""
    # Get current Unix timestamp for Discord timestamp
    current_unix = int(time.time())
    
    embed = discord.Embed(
        title="CARTEL",
        description="<:000000:1396940729879756850> ## Requirements:\n\n<:Legatus:1396940729879756850> MUST BE [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1396940729879756850> MUST HAVE A [GAME PACKAGE](https://robertsspaceindustries.com/pledge)\n<:recruit:1396940729879756850> MUST BE VERIFIED VIA https://discord.com/channels/872042429472178208/1383191739010908270\n<:nitro:1403197614320779334> 1× Discord Nitro\n<:auec:1403196790819258478> [50M AUEC](https://support.robertsspaceindustries.com/hc/en-us/articles/360006492734-Currencies-of-Star-Citizen-UEC-aUEC-REC-Store-Credit)\n> Abide by [Terms](https://discord.com/terms/) and [Guidelines](https://discord.com/guidelines/)",
        color=0x5865F2
    )
    
    # Set the big image and thumbnail
    embed.set_image(url="https://i.ibb.co/qL4kYG9V/0bigimage.png")
    embed.set_thumbnail(url="https://i.ibb.co/Lz53FW16/0CIGLOL.jpg")
    
    # Set footer with current time
    current_dt = datetime.fromtimestamp(current_unix, timezone.utc)
    local_time = current_dt.strftime('%I:%M %p')
    embed.set_footer(text=f"CARTEL • Today at {local_time}")
    
    return embed

async def force_update_announcement():
    """Force update the verification announcement message"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("❌ No Discord token found")
        return

    # Configure intents
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True

    # Initialize bot
    bot = discord.Client(intents=intents)

    @bot.event
    async def on_ready():
        logger.info(f"🤖 Connected as {bot.user}")
        
        try:
            # Get guild and channel
            guild = bot.get_guild(GUILD_ID)
            if not guild:
                logger.error("❌ Guild not found")
                await bot.close()
                return
                
            channel = guild.get_channel(CHANNEL_ID)
            if not channel:
                logger.error("❌ Channel not found")
                await bot.close()
                return
            
            # Get the existing message
            try:
                message = await channel.fetch_message(MESSAGE_ID)
                logger.info(f"✅ Found message to update: {MESSAGE_ID}")
            except discord.NotFound:
                logger.error(f"❌ Message {MESSAGE_ID} not found")
                await bot.close()
                return
            
            # Create updated embed
            embed = await create_updated_verification_announcement()
            
            # Update the message
            await message.edit(embed=embed)
            logger.info(f"✅ Successfully updated verification announcement message {MESSAGE_ID}")
            logger.info("✅ Added Discord Nitro and AUEC rewards to the embed")
            
        except Exception as e:
            logger.error(f"❌ Error updating message: {e}")
        
        await bot.close()

    # Start bot
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Bot connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(force_update_announcement())
