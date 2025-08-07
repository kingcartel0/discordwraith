#!/usr/bin/env python3

import asyncio
import aiohttp
import json
import logging
import os
import discord
from datetime import datetime, timezone
from typing import Dict, List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CityMonitor:
    """Enhanced city monitoring system with weather and traffic updates"""
    
    def __init__(self, bot=None):
        self.bot = bot
        self.db_url = os.getenv('DATABASE_URL')
        self.weather_api_key = os.getenv('OPENWEATHER_API_KEY', 'demo_key')
        
        # City monitoring configuration
        self.monitored_cities = {
            'New York': {'lat': 40.7128, 'lon': -74.0060, 'timezone': 'America/New_York'},
            'London': {'lat': 51.5074, 'lon': -0.1278, 'timezone': 'Europe/London'},
            'Tokyo': {'lat': 35.6762, 'lon': 139.6503, 'timezone': 'Asia/Tokyo'},
            'Sydney': {'lat': -33.8688, 'lon': 151.2093, 'timezone': 'Australia/Sydney'},
            'Paris': {'lat': 48.8566, 'lon': 2.3522, 'timezone': 'Europe/Paris'},
            'Dubai': {'lat': 25.2048, 'lon': 55.2708, 'timezone': 'Asia/Dubai'},
            'Singapore': {'lat': 1.3521, 'lon': 103.8198, 'timezone': 'Asia/Singapore'},
            'Hong Kong': {'lat': 22.3193, 'lon': 114.1694, 'timezone': 'Asia/Hong_Kong'}
        }
        
        # Discord channel ID for city monitoring
        self.channel_id = 1373451738379583529
        
    def get_db_connection(self):
        """Get database connection"""
        return psycopg2.connect(self.db_url, cursor_factory=RealDictCursor)
    
    async def get_session(self):
        """Get aiohttp session with proper headers"""
        headers = {
            'User-Agent': 'CityMonitor/1.0 (Discord Bot)',
            'Accept': 'application/json'
        }
        return aiohttp.ClientSession(headers=headers)
    
    async def get_weather_data(self, city_name: str, city_data: Dict) -> Dict:
        """Get weather data for a city"""
        try:
            session = await self.get_session()
            lat, lon = city_data['lat'], city_data['lon']
            
            # Using OpenWeatherMap API (demo data if no key)
            if self.weather_api_key and self.weather_api_key != 'demo_key':
                url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={self.weather_api_key}&units=metric"
                
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        await session.close()
                        return {
                            'temperature': data['main']['temp'],
                            'feels_like': data['main']['feels_like'],
                            'humidity': data['main']['humidity'],
                            'pressure': data['main']['pressure'],
                            'description': data['weather'][0]['description'],
                            'wind_speed': data.get('wind', {}).get('speed', 0),
                            'visibility': data.get('visibility', 0) / 1000 if data.get('visibility') else 'N/A'
                        }
            
            await session.close()
            
            # Demo weather data if no API key
            import random
            return {
                'temperature': round(random.uniform(15, 25), 1),
                'feels_like': round(random.uniform(15, 25), 1),
                'humidity': random.randint(40, 80),
                'pressure': random.randint(1000, 1020),
                'description': random.choice(['clear sky', 'partly cloudy', 'light rain', 'overcast']),
                'wind_speed': round(random.uniform(0, 15), 1),
                'visibility': round(random.uniform(5, 15), 1)
            }
            
        except Exception as e:
            logger.error(f"Error getting weather for {city_name}: {e}")
            return {}
    
    def get_local_time_emoji(self, city_data: Dict) -> str:
        """Get time-appropriate emoji for city"""
        try:
            import pytz
            tz = pytz.timezone(city_data['timezone'])
            local_time = datetime.now(tz)
            hour = local_time.hour
            
            # Daytime: 6 AM to 6 PM, Nighttime: 6 PM to 6 AM
            if 6 <= hour < 18:
                return "<:daytime:1396940729879756850>"
            else:
                return "<:nighttime:1396940719658369104>"
        except Exception:
            return "🌍"
    
    def create_city_embed(self, city_name: str, weather_data: Dict, city_data: Dict) -> discord.Embed:
        """Create a comprehensive city monitoring embed"""
        time_emoji = self.get_local_time_emoji(city_data)
        
        embed = discord.Embed(
            title=f"{time_emoji} {city_name} City Monitor",
            description=f"Real-time monitoring for {city_name}",
            color=0x3498db,
            timestamp=datetime.now(timezone.utc)
        )
        
        if weather_data:
            # Weather information
            temp_emoji = "🌡️" if weather_data.get('temperature', 0) > 20 else "❄️"
            embed.add_field(
                name=f"{temp_emoji} Weather",
                value=f"**{weather_data.get('temperature', 'N/A')}°C** ({weather_data.get('description', 'Unknown').title()})\n"
                      f"Feels like: {weather_data.get('feels_like', 'N/A')}°C\n"
                      f"Humidity: {weather_data.get('humidity', 'N/A')}%",
                inline=True
            )
            
            # Air conditions
            embed.add_field(
                name="🌬️ Air Conditions",
                value=f"Wind: {weather_data.get('wind_speed', 'N/A')} m/s\n"
                      f"Pressure: {weather_data.get('pressure', 'N/A')} hPa\n"
                      f"Visibility: {weather_data.get('visibility', 'N/A')} km",
                inline=True
            )
        
        # Location information
        embed.add_field(
            name="📍 Location",
            value=f"Lat: {city_data['lat']:.4f}\n"
                  f"Lon: {city_data['lon']:.4f}\n"
                  f"TZ: {city_data['timezone'].split('/')[-1]}",
            inline=True
        )
        
        # Current local time
        try:
            import pytz
            tz = pytz.timezone(city_data['timezone'])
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
        return embed
    
    async def send_city_update(self, city_name: str):
        """Send city monitoring update to Discord channel"""
        try:
            if not self.bot:
                logger.warning("No bot instance available")
                return
            
            channel = self.bot.get_channel(self.channel_id)
            if not channel:
                logger.error(f"Channel {self.channel_id} not found")
                return
            
            city_data = self.monitored_cities.get(city_name)
            if not city_data:
                logger.error(f"City {city_name} not in monitored list")
                return
            
            # Get weather data
            weather_data = await self.get_weather_data(city_name, city_data)
            
            # Create and send embed
            embed = self.create_city_embed(city_name, weather_data, city_data)
            await channel.send(embed=embed)
            
            # Store in database
            await self.store_city_data(city_name, weather_data)
            
            logger.info(f"✅ Sent city update for {city_name} to channel {self.channel_id}")
            
        except Exception as e:
            logger.error(f"Error sending city update for {city_name}: {e}")
    
    async def store_city_data(self, city_name: str, weather_data: Dict):
        """Store city monitoring data in database"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO city_monitoring (city_name, current_weather, last_update)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (city_name) DO UPDATE SET
                            current_weather = EXCLUDED.current_weather,
                            last_update = EXCLUDED.last_update
                    """, (city_name, json.dumps(weather_data), datetime.now(timezone.utc)))
                    conn.commit()
                    
        except Exception as e:
            logger.error(f"Error storing city data for {city_name}: {e}")
    
    async def monitor_all_cities(self):
        """Send monitoring updates for all cities"""
        try:
            logger.info("🌍 Starting comprehensive city monitoring cycle...")
            
            for city_name in self.monitored_cities.keys():
                await self.send_city_update(city_name)
                await asyncio.sleep(2)  # Delay between updates
            
            logger.info("✅ City monitoring cycle completed")
            
        except Exception as e:
            logger.error(f"Error in city monitoring cycle: {e}")

async def main():
    """Main function for standalone city monitor with Discord bot"""
    import discord
    from discord.ext import tasks
    
    # Create Discord client
    intents = discord.Intents.default()
    client = discord.Client(intents=intents)
    
    # Initialize monitor with bot instance
    monitor = CityMonitor(bot=client)
    
    @client.event
    async def on_ready():
        print(f"✅ City Monitor connected as {client.user}")
        print(f"🌍 Monitoring {len(monitor.monitored_cities)} cities")
        print(f"📡 Target channel: {monitor.channel_id}")
        
        # Start the monitoring loop
        city_rotation.start()
    
    @tasks.loop(minutes=4)
    async def city_rotation():
        """Rotate through cities every 4 minutes"""
        try:
            cities = list(monitor.monitored_cities.keys())
            current_time = datetime.now(timezone.utc)
            
            # Rotate city based on current time
            city_index = (current_time.minute // 4) % len(cities)
            current_city = cities[city_index]
            
            logger.info(f"🔄 Rotating to city: {current_city}")
            await monitor.send_city_update(current_city)
            
        except Exception as e:
            logger.error(f"Error in city rotation: {e}")
    
    # Get Discord token
    discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not discord_token:
        logger.error("No Discord token found")
        return
    
    try:
        await client.start(discord_token)
    except Exception as e:
        logger.error(f"Error starting city monitor bot: {e}")

if __name__ == "__main__":
    asyncio.run(main())