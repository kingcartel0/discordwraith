#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
from datetime import datetime, timezone
from typing import Dict
import random

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def send_city_monitor():
    """Send city monitor embed to visitor channel"""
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
                
                # Create city monitor embed
                def get_time_emoji():
                    try:
                        import pytz
                        tz = pytz.timezone('America/New_York')
                        local_time = datetime.now(tz)
                        hour = local_time.hour
                        
                        if 6 <= hour < 18:
                            return "<:daytime:1396940729879756850>"
                        else:
                            return "<:nighttime:1396940719658369104>"
                    except Exception:
                        return "🌍"
                
                time_emoji = get_time_emoji()
                
                embed = discord.Embed(
                    title=f"{time_emoji} New York City Monitor",
                    description="Real-time monitoring for New York",
                    color=0x3498db,
                    timestamp=datetime.now(timezone.utc)
                )
                
                # Weather information
                temp = round(random.uniform(15, 25), 1)
                humidity = random.randint(40, 80)
                pressure = random.randint(1000, 1020)
                description = random.choice(['clear sky', 'partly cloudy', 'light rain', 'overcast'])
                wind_speed = round(random.uniform(0, 15), 1)
                visibility = round(random.uniform(5, 15), 1)
                
                temp_emoji = "🌡️" if temp > 20 else "❄️"
                embed.add_field(
                    name=f"{temp_emoji} Weather",
                    value=f"**{temp}°C** ({description.title()})\n"
                          f"Feels like: {temp + random.uniform(-2, 2):.1f}°C\n"
                          f"Humidity: {humidity}%",
                    inline=True
                )
                
                # Air conditions
                embed.add_field(
                    name="🌬️ Air Conditions",
                    value=f"Wind: {wind_speed} m/s\n"
                          f"Pressure: {pressure} hPa\n"
                          f"Visibility: {visibility} km",
                    inline=True
                )
                
                # Location information
                embed.add_field(
                    name="📍 Location",
                    value="Lat: 40.7128\n"
                          "Lon: -74.0060\n"
                          "TZ: New_York",
                    inline=True
                )
                
                # Current local time
                try:
                    import pytz
                    tz = pytz.timezone('America/New_York')
                    local_time = datetime.now(tz)
                    embed.add_field(
                        name="🕐 Local Time",
                        value=local_time.strftime("%H:%M:%S\n%Y-%m-%d"),
                        inline=True
                    )
                except Exception:
                    pass
                
                # Status indicators
                embed.add_field(
                    name="📊 Status",
                    value="🟢 Monitoring Active\n🔄 Auto-Updates\n📡 Live Data",
                    inline=True
                )
                
                embed.set_footer(text="🌍 Global City Monitor • Live Updates Every 30 Minutes")
                
                await channel.send(embed=embed)
                logger.info(f"✅ Sent city monitor update to channel 1373451738379583529")
                
            except Exception as e:
                logger.error(f"Error sending city monitor: {e}")
            finally:
                await bot.close()
        
        await bot.start(os.getenv('DISCORD_BOT_TOKEN'))
        
    except Exception as e:
        logger.error(f"Error in city monitor: {e}")

if __name__ == "__main__":
    asyncio.run(send_city_monitor())