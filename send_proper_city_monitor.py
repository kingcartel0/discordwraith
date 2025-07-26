#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def send_proper_city_monitor():
    """Send proper city monitor embed using the correct format"""
    try:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = discord.Client(intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"City Monitor Bot connected as {bot.user}")
            
            try:
                channel = bot.get_channel(1373451738379583529)
                if not channel:
                    logger.error("Channel 1373451738379583529 not found")
                    await bot.close()
                    return
                
                # Dubai city data to match your screenshot
                city = {
                    'name': 'Dubai',
                    'flag_emoji': '🇦🇪',
                    'timezone': 'Asia/Dubai',
                    'airport_code': 'DXB'
                }
                
                # Get current time in Dubai timezone
                city_tz = ZoneInfo(city['timezone'])
                current_time = datetime.now(city_tz)
                
                # Determine day/night  
                hour = current_time.hour
                is_day = 6 <= hour < 18
                time_emoji = "<:daytime:1396940729879756850>" if is_day else "<:nighttime:1396940719658369104>"
                
                # Weather info (matching your screenshot)
                temp = 38
                desc = "Clear Sky"
                humidity = 50
                
                # Create embed with proper format
                embed = discord.Embed(
                    title=f"{city['flag_emoji']} **{city['name']}**",
                    color=0xFFD700 if is_day else 0x4F5D6B
                )
                
                # Add server icon as thumbnail and banner as image
                guild = bot.get_guild(872042429472178208)  # CARTEL guild
                if guild:
                    if guild.icon:
                        embed.set_thumbnail(url=guild.icon.url)
                    if guild.banner:
                        embed.set_image(url=guild.banner.url)
                
                # Time field
                embed.add_field(
                    name="",
                    value=f"{time_emoji} **Local Time**\n**{current_time.strftime('%I:%M %p')}**\n**{current_time.strftime('%A, %B %d')}**",
                    inline=True
                )
                
                # Weather field  
                embed.add_field(
                    name="",
                    value=f"☀️ **Weather**\n**{temp}°C • {desc}**\n💧 **{humidity}%**",
                    inline=True
                )
                
                # Airport field with operational status
                embed.add_field(
                    name="",
                    value=f"✅ **Airport**\n**({city['airport_code']})**\n**Operational**",
                    inline=True
                )
                
                # Footer with city rotation info
                utc_now = datetime.now(timezone.utc)
                embed.set_footer(text=f"{city['flag_emoji']} City 8 of 21 • Last updated: {utc_now.strftime('%H:%M UTC')}")
                
                await channel.send(embed=embed)
                logger.info(f"✅ Sent proper city monitor update to channel 1373451738379583529")
                
            except Exception as e:
                logger.error(f"Error sending city monitor: {e}")
            finally:
                await bot.close()
        
        await bot.start(os.getenv('DISCORD_BOT_TOKEN'))
        
    except Exception as e:
        logger.error(f"Error in city monitor: {e}")

if __name__ == "__main__":
    asyncio.run(send_proper_city_monitor())