
#!/usr/bin/env python3
"""
City Announcement System - 12 hour announcements like the reference
"""

import asyncio
import discord
import os
import logging
from datetime import datetime, timezone
import aiohttp
from zoneinfo import ZoneInfo

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CityAnnouncementSystem:
    """12-hour city announcement system exactly like the reference"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.weather_api_key = os.getenv('WEATHER_API_KEY') or os.getenv('OPENWEATHER_API_KEY')
        self.current_city_index = 0
        self.announcement_interval = 43200  # 12 hours
        self.guild_id = 872042429472178208
        self.channel_id = 1373451738379583529
        
        # Cities list (21 cities total)
        self.cities = [
            {'name': 'São Paulo', 'country_code': 'BR', 'timezone': 'America/Sao_Paulo', 'flag_emoji': '🇧🇷', 'airport_code': 'GRU', 'coords': {'lat': -23.5505, 'lon': -46.6333}},
            {'name': 'New York', 'country_code': 'US', 'timezone': 'America/New_York', 'flag_emoji': '🇺🇸', 'airport_code': 'JFK', 'coords': {'lat': 40.7128, 'lon': -74.0060}},
            {'name': 'London', 'country_code': 'GB', 'timezone': 'Europe/London', 'flag_emoji': '🇬🇧', 'airport_code': 'LHR', 'coords': {'lat': 51.5074, 'lon': -0.1278}},
            {'name': 'Tokyo', 'country_code': 'JP', 'timezone': 'Asia/Tokyo', 'flag_emoji': '🇯🇵', 'airport_code': 'NRT', 'coords': {'lat': 35.6762, 'lon': 139.6503}},
            {'name': 'Paris', 'country_code': 'FR', 'timezone': 'Europe/Paris', 'flag_emoji': '🇫🇷', 'airport_code': 'CDG', 'coords': {'lat': 48.8566, 'lon': 2.3522}},
            {'name': 'Sydney', 'country_code': 'AU', 'timezone': 'Australia/Sydney', 'flag_emoji': '🇦🇺', 'airport_code': 'SYD', 'coords': {'lat': -33.8688, 'lon': 151.2093}},
            {'name': 'Berlin', 'country_code': 'DE', 'timezone': 'Europe/Berlin', 'flag_emoji': '🇩🇪', 'airport_code': 'BER', 'coords': {'lat': 52.5200, 'lon': 13.4050}},
            {'name': 'Dubai', 'country_code': 'AE', 'timezone': 'Asia/Dubai', 'flag_emoji': '🇦🇪', 'airport_code': 'DXB', 'coords': {'lat': 25.2048, 'lon': 55.2708}},
            {'name': 'Singapore', 'country_code': 'SG', 'timezone': 'Asia/Singapore', 'flag_emoji': '🇸🇬', 'airport_code': 'SIN', 'coords': {'lat': 1.3521, 'lon': 103.8198}},
            {'name': 'Hong Kong', 'country_code': 'HK', 'timezone': 'Asia/Hong_Kong', 'flag_emoji': '🇭🇰', 'airport_code': 'HKG', 'coords': {'lat': 22.3193, 'lon': 114.1694}},
            {'name': 'Los Angeles', 'country_code': 'US', 'timezone': 'America/Los_Angeles', 'flag_emoji': '🇺🇸', 'airport_code': 'LAX', 'coords': {'lat': 34.0522, 'lon': -118.2437}},
            {'name': 'Moscow', 'country_code': 'RU', 'timezone': 'Europe/Moscow', 'flag_emoji': '🇷🇺', 'airport_code': 'SVO', 'coords': {'lat': 55.7558, 'lon': 37.6176}},
            {'name': 'Toronto', 'country_code': 'CA', 'timezone': 'America/Toronto', 'flag_emoji': '🇨🇦', 'airport_code': 'YYZ', 'coords': {'lat': 43.6532, 'lon': -79.3832}},
            {'name': 'Mexico City', 'country_code': 'MX', 'timezone': 'America/Mexico_City', 'flag_emoji': '🇲🇽', 'airport_code': 'MEX', 'coords': {'lat': 19.4326, 'lon': -99.1332}},
            {'name': 'Mumbai', 'country_code': 'IN', 'timezone': 'Asia/Kolkata', 'flag_emoji': '🇮🇳', 'airport_code': 'BOM', 'coords': {'lat': 19.0760, 'lon': 72.8777}},
            {'name': 'Istanbul', 'country_code': 'TR', 'timezone': 'Europe/Istanbul', 'flag_emoji': '🇹🇷', 'airport_code': 'IST', 'coords': {'lat': 41.0082, 'lon': 28.9784}},
            {'name': 'Bangkok', 'country_code': 'TH', 'timezone': 'Asia/Bangkok', 'flag_emoji': '🇹🇭', 'airport_code': 'BKK', 'coords': {'lat': 13.7563, 'lon': 100.5018}},
            {'name': 'Cape Town', 'country_code': 'ZA', 'timezone': 'Africa/Johannesburg', 'flag_emoji': '🇿🇦', 'airport_code': 'CPT', 'coords': {'lat': -33.9249, 'lon': 18.4241}},
            {'name': 'Seoul', 'country_code': 'KR', 'timezone': 'Asia/Seoul', 'flag_emoji': '🇰🇷', 'airport_code': 'ICN', 'coords': {'lat': 37.5665, 'lon': 126.9780}},
            {'name': 'Lagos', 'country_code': 'NG', 'timezone': 'Africa/Lagos', 'flag_emoji': '🇳🇬', 'airport_code': 'LOS', 'coords': {'lat': 6.5244, 'lon': 3.3792}},
            {'name': 'Buenos Aires', 'country_code': 'AR', 'timezone': 'America/Argentina/Buenos_Aires', 'flag_emoji': '🇦🇷', 'airport_code': 'EZE', 'coords': {'lat': -34.6118, 'lon': -58.3960}}
        ]
    
    async def create_session(self):
        """Create HTTP session"""
        if self.session and not self.session.closed:
            return
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def fetch_weather_data(self, city: dict):
        """Fetch real weather data from OpenWeatherMap API"""
        try:
            if not self.weather_api_key or len(self.weather_api_key) < 10:
                return None
            
            await self.create_session()
            coords = city['coords']
            url = "https://api.openweathermap.org/data/2.5/weather"
            params = {
                'lat': coords['lat'],
                'lon': coords['lon'],
                'appid': self.weather_api_key,
                'units': 'metric'
            }
            
            if not self.session:
                await self.create_session()
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return {
                        'temp': round(data['main']['temp']),
                        'humidity': data['main']['humidity'],
                        'description': data['weather'][0]['description'].title(),
                        'icon': data['weather'][0]['icon']
                    }
        except Exception as e:
            logger.error(f"Weather API error: {e}")
        return None
    
    async def create_city_announcement(self):
        """Create city announcement embed exactly like the reference"""
        city = self.cities[self.current_city_index]
        
        # Get current time in city timezone
        city_tz = ZoneInfo(city['timezone'])
        current_time = datetime.now(city_tz)
        
        # Determine day/night  
        hour = current_time.hour
        is_day = 6 <= hour < 18
        time_emoji = "<:daytime:1396940729879756850>" if is_day else "<:nighttime:1396940719658369104>"
        
        # Get weather data
        weather_data = await self.fetch_weather_data(city)
        
        if weather_data:
            temp = weather_data['temp']
            desc = weather_data['description']
            humidity = weather_data['humidity']
        else:
            temp = 20
            desc = "Clear"
            humidity = 50
        
        # Create embed exactly like reference
        embed = discord.Embed(
            title=f"{city['flag_emoji']} **{city['name']}**",
            color=0xFFD700 if is_day else 0x4F5D6B
        )
        
        # Get guild for banner/icon
        guild = self.bot.get_guild(self.guild_id)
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
        
        # Airport field
        embed.add_field(
            name="",
            value=f"✅ **Airport**\n**({city.get('airport_code', 'N/A')})**\n**Operational**",
            inline=True
        )
        
        city_number = self.current_city_index + 1
        total_cities = len(self.cities)
        utc_now = datetime.now(timezone.utc)
        embed.set_footer(text=f"{city['flag_emoji']} City {city_number} of {total_cities} • Announced: {utc_now.strftime('%H:%M UTC')}")
        
        return embed
    
    async def send_city_announcement(self):
        """Send city announcement to the channel"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                logger.error("Guild not found")
                return
                
            channel = guild.get_channel(self.channel_id)
            if not channel:
                logger.error("Channel not found")
                return
            
            # Create announcement embed
            embed = await self.create_city_announcement()
            
            # Import and create the view
            from utils.city_monitoring_view import CityMonitoringView
            view = CityMonitoringView()
            
            # Send announcement message (new message each time, not edit)
            message = await channel.send(embed=embed, view=view)
            logger.info(f"✅ Sent city announcement for {self.cities[self.current_city_index]['name']} (Message ID: {message.id})")
            
        except Exception as e:
            logger.error(f"Error sending city announcement: {e}")
    
    async def rotate_city(self):
        """Rotate to next city"""
        old_city = self.cities[self.current_city_index]['name']
        self.current_city_index = (self.current_city_index + 1) % len(self.cities)
        new_city = self.cities[self.current_city_index]['name']
        
        logger.info(f"🔄 Rotating: {old_city} → {new_city}")
    
    async def start_announcements(self):
        """Start the 12-hour announcement system"""
        logger.info("🌍 Starting 12-Hour City Announcement System")
        
        while True:
            try:
                # Send announcement
                await self.send_city_announcement()
                
                # Rotate to next city
                await self.rotate_city()
                
                # Wait 12 hours
                logger.info(f"⏳ Waiting 12 hours until next announcement...")
                await asyncio.sleep(self.announcement_interval)
                
            except Exception as e:
                logger.error(f"Announcement error: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error

async def run_city_announcements():
    """Run the city announcement system"""
    logger.info("🚀 Starting City Announcement System...")
    
    try:
        # Set up Discord intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = discord.Client(intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"🌍 City Announcement System connected as {bot.user}")
            
            # Initialize announcement system
            announcer = CityAnnouncementSystem(bot)
            
            # Start announcement loop
            await announcer.start_announcements()
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")
            
    except Exception as e:
        logger.error(f"City announcement system error: {e}")

if __name__ == "__main__":
    asyncio.run(run_city_announcements())
