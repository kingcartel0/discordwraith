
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

class VerificationAnnouncementSystem:
    """12-hour verification announcement system exactly like the reference"""
    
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
    
    async def create_verification_announcement(self):
        """Create verification announcement embed exactly like the reference"""
        
        # Calculate time until next verification (12 hours from now)
        current_time = datetime.now(timezone.utc)
        next_verification = current_time.replace(hour=(current_time.hour + 12) % 24, minute=0, second=0, microsecond=0)
        if next_verification <= current_time:
            next_verification = next_verification.replace(day=next_verification.day + 1)
        
        time_diff = next_verification - current_time
        hours_remaining = int(time_diff.total_seconds() // 3600)
        
        # Create verification announcement embed
        embed = discord.Embed(
            title="🔒 NEXT ROUND OF VERIFICATIONS",
            description=f"Countdown: in {hours_remaining} hours",
            color=0x2f3136  # Dark Discord color
        )
        
        # Add perks section
        embed.add_field(
            name="Perks of joining",
            value="🎁 1x Discord Nitro for all new initiates",
            inline=False
        )
        
        # Set the specified thumbnail
        embed.set_thumbnail(url="https://i.ibb.co/jkpkXfjt/000000.png")
        
        # Add the main embed image
        embed.set_image(url="https://i.ibb.co/B2VgKnZb/0bigimage.png")
        
        # Footer with current time
        local_time = current_time.strftime('%I:%M %p')
        embed.set_footer(text=f"CARTEL • Today at {local_time}")
        
        return embed
    
    async def send_verification_announcement(self):
        """Send verification announcement to the channel"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                logger.error("Guild not found")
                return
                
            channel = guild.get_channel(self.channel_id)
            if not channel:
                logger.error("Channel not found")
                return
            
            # Create verification announcement embed
            embed = await self.create_verification_announcement()
            
            # Send announcement message with @everyone mention
            message = await channel.send(content="@everyone", embed=embed)
            logger.info(f"✅ Sent verification announcement (Message ID: {message.id})")
            
        except Exception as e:
            logger.error(f"Error sending verification announcement: {e}")
    
    async def prepare_next_announcement(self):
        """Prepare for next verification announcement"""
        logger.info("🔄 Preparing for next verification round")
    
    async def start_announcements(self):
        """Start the 12-hour verification announcement system"""
        logger.info("🔒 Starting 12-Hour Verification Announcement System")
        
        # Send initial announcement immediately
        await self.send_verification_announcement()
        await self.prepare_next_announcement()
        
        while True:
            try:
                # Wait 12 hours
                logger.info(f"⏳ Waiting 12 hours until next verification announcement...")
                await asyncio.sleep(self.announcement_interval)
                
                # Send verification announcement
                await self.send_verification_announcement()
                
                # Prepare for next announcement
                await self.prepare_next_announcement()
                
            except Exception as e:
                logger.error(f"Verification announcement error: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error

async def run_verification_announcements():
    """Run the verification announcement system"""
    logger.info("🚀 Starting Verification Announcement System...")
    
    try:
        # Set up Discord intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = discord.Client(intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"🔒 Verification Announcement System connected as {bot.user}")
            
            # Initialize announcement system
            announcer = VerificationAnnouncementSystem(bot)
            
            # Start announcement loop
            await announcer.start_announcements()
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")
            
    except Exception as e:
        logger.error(f"Verification announcement system error: {e}")

if __name__ == "__main__":
    asyncio.run(run_verification_announcements())
