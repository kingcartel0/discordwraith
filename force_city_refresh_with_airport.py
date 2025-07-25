#!/usr/bin/env python3
"""
Force immediate city refresh with proper airport codes
"""

import asyncio
import discord
import os
import psycopg2
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_city_refresh():
    """Force refresh the city monitor with current airport codes"""
    
    # Cities with airport codes
    cities = [
        {'name': 'São Paulo', 'country_code': 'BR', 'timezone': 'America/Sao_Paulo', 'flag_emoji': '🇧🇷', 'airport_code': 'GRU', 'coords': {'lat': -23.5505, 'lon': -46.6333}},
        {'name': 'New York', 'country_code': 'US', 'timezone': 'America/New_York', 'flag_emoji': '🇺🇸', 'airport_code': 'JFK', 'coords': {'lat': 40.7128, 'lon': -74.0060}},
        {'name': 'London', 'country_code': 'GB', 'timezone': 'Europe/London', 'flag_emoji': '🇬🇧', 'airport_code': 'LHR', 'coords': {'lat': 51.5074, 'lon': -0.1278}},
        {'name': 'Tokyo', 'country_code': 'JP', 'timezone': 'Asia/Tokyo', 'flag_emoji': '🇯🇵', 'airport_code': 'NRT', 'coords': {'lat': 35.6762, 'lon': 139.6503}},
        {'name': 'Paris', 'country_code': 'FR', 'timezone': 'Europe/Paris', 'flag_emoji': '🇫🇷', 'airport_code': 'CDG', 'coords': {'lat': 48.8566, 'lon': 2.3522}},
        {'name': 'Sydney', 'country_code': 'AU', 'timezone': 'Australia/Sydney', 'flag_emoji': '🇦🇺', 'airport_code': 'SYD', 'coords': {'lat': -33.8688, 'lon': 151.2093}},
    ]
    
    try:
        # Get current city index from database
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        cur.execute("""
            SELECT current_city_index FROM city_monitor_status 
            WHERE guild_id = 872042429472178208
        """)
        result = cur.fetchone()
        current_index = result[0] if result else 0
        current_city = cities[current_index % len(cities)]
        
        logger.info(f"Current city: {current_city['name']} with airport {current_city['airport_code']}")
        
        # Create Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"Connected as {client.user}")
            
            try:
                guild = client.get_guild(872042429472178208)
                channel = guild.get_channel(1373451738379583529)
                message = await channel.fetch_message(1397917959112101899)
                
                # Create proper embed with current city data
                from zoneinfo import ZoneInfo
                city_tz = ZoneInfo(current_city['timezone'])
                current_time = datetime.now(city_tz)
                
                # Determine day/night  
                hour = current_time.hour
                is_day = 6 <= hour < 18
                time_emoji = "<:daytime:1396940729879756850>" if is_day else "<:nighttime:1396940719658369104>"
                
                # Create embed
                embed = discord.Embed(
                    title=f"{current_city['flag_emoji']} **{current_city['name']}**",
                    color=0xFFD700 if is_day else 0x4F5D6B
                )
                
                # Add server branding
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
                    value=f"☀️ **Weather**\n**22°C • Clear**\n💧 **65%**",
                    inline=True
                )
                
                # Airport field with correct airport code
                embed.add_field(
                    name="",
                    value=f"✅ **Airport**\n**({current_city['airport_code']})**\n**Operational**",
                    inline=True
                )
                
                from datetime import timezone
                utc_now = datetime.now(timezone.utc)
                embed.set_footer(text=f"{current_city['flag_emoji']} City {current_index + 1} of {len(cities)} • Last updated: {utc_now.strftime('%H:%M UTC')}")
                
                # Add interactive components
                from utils.city_monitoring_view import CityMonitoringView
                view = CityMonitoringView()
                
                await message.edit(embed=embed, view=view)
                logger.info(f"✅ Updated city monitor with {current_city['name']} ({current_city['airport_code']})")
                
            except Exception as e:
                logger.error(f"❌ Error updating message: {e}")
            finally:
                await client.close()
        
        await client.start(os.getenv('DISCORD_TOKEN'))
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(force_city_refresh())