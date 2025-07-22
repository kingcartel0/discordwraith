import asyncio
import aiohttp
import json
import logging
import os
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import discord
import psycopg2
from psycopg2.extras import Json, RealDictCursor
import pytz
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)

class PostgreSQLCityMonitor:
    """Enhanced city monitoring system with PostgreSQL persistence and real-time updates"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.running = False
        self.weather_api_key = os.getenv('OPENWEATHER_API_KEY')
        self.database_url = os.getenv('DATABASE_URL')
        
        # City rotation configuration - Enhanced with more diverse cities
        self.cities = [
            {
                'name': 'São Paulo',
                'country_code': 'BR',
                'timezone': 'America/Sao_Paulo',
                'airport_code': 'GRU',
                'flag_emoji': '🇧🇷',
                'coords': {'lat': -23.5505, 'lon': -46.6333}
            },
            {
                'name': 'New York',
                'country_code': 'US', 
                'timezone': 'America/New_York',
                'airport_code': 'JFK',
                'flag_emoji': '🇺🇸',
                'coords': {'lat': 40.7128, 'lon': -74.0060}
            },
            {
                'name': 'London',
                'country_code': 'GB',
                'timezone': 'Europe/London', 
                'airport_code': 'LHR',
                'flag_emoji': '🇬🇧',
                'coords': {'lat': 51.5074, 'lon': -0.1278}
            },
            {
                'name': 'Tokyo',
                'country_code': 'JP',
                'timezone': 'Asia/Tokyo',
                'airport_code': 'NRT',
                'flag_emoji': '🇯🇵',
                'coords': {'lat': 35.6762, 'lon': 139.6503}
            },
            {
                'name': 'Paris',
                'country_code': 'FR',
                'timezone': 'Europe/Paris',
                'airport_code': 'CDG', 
                'flag_emoji': '🇫🇷',
                'coords': {'lat': 48.8566, 'lon': 2.3522}
            },
            {
                'name': 'Sydney',
                'country_code': 'AU',
                'timezone': 'Australia/Sydney',
                'airport_code': 'SYD',
                'flag_emoji': '🇦🇺', 
                'coords': {'lat': -33.8688, 'lon': 151.2093}
            }
        ]
        
        self.current_city_index = 0
        self.last_update_time = 0
        self.data_update_interval = 120  # 2 minutes
        self.city_rotation_interval = 600  # 10 minutes
        
        # Color schemes based on time
        self.day_colors = {
            'BR': 0x009B3A,  # Brazil green (brightened)
            'US': 0x0052CC,  # USA blue (brightened) 
            'GB': 0xFF1744,  # UK red (brightened)
            'JP': 0xE91E63,  # Japan red (brightened)
            'FR': 0x2196F3,  # France blue (brightened)
            'AU': 0x4CAF50   # Australia green (brightened)
        }
        
        self.night_colors = {
            'BR': 0x006B26,  # Brazil green (darkened)
            'US': 0x003A8C,  # USA blue (darkened)
            'GB': 0xB71C1C,  # UK red (darkened) 
            'JP': 0xAD1457,  # Japan red (darkened)
            'FR': 0x1565C0,  # France blue (darkened)
            'AU': 0x388E3C   # Australia green (darkened)
        }
        
    async def start_monitoring(self):
        """Start the city monitoring system"""
        await self.init_database()
        await self.create_session()
        self.running = True
        
        logger.info("Starting PostgreSQL City Monitor - 10min rotation, 2min data updates")
        
        # Immediately update with current city on startup
        try:
            await self.update_current_city_data()
            logger.info("Initial city monitoring update completed")
        except Exception as e:
            logger.error(f"Error in initial city update: {e}")
        
        # Start data update task (every 2 minutes)
        asyncio.create_task(self.data_update_loop())
        
        # Start city rotation task (every 10 minutes)
        asyncio.create_task(self.city_rotation_loop())
        
    async def init_database(self):
        """Initialize PostgreSQL database tables"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Ensure cities are in database
            for i, city in enumerate(self.cities):
                cur.execute("""
                    INSERT INTO city_monitoring (guild_id, channel_id, city_name, country_code, timezone, airport_code, flag_emoji, rotation_order)
                    SELECT %s, %s, %s, %s, %s, %s, %s, %s
                    WHERE NOT EXISTS (
                        SELECT 1 FROM city_monitoring 
                        WHERE city_name = %s AND country_code = %s
                    )
                """, (
                    872042429472178208,  # CARTEL guild
                    1373451738379583529,  # Status channel 
                    city['name'],
                    city['country_code'], 
                    city['timezone'],
                    city['airport_code'],
                    city['flag_emoji'],
                    i,
                    city['name'],
                    city['country_code']
                ))
            
            conn.commit()
            cur.close()
            conn.close()
            logger.info("PostgreSQL city monitoring database initialized")
            
        except Exception as e:
            logger.error(f"Error initializing city monitoring database: {e}")
    
    async def create_session(self):
        """Create aiohttp session"""
        if self.session and not self.session.closed:
            return
            
        connector = aiohttp.TCPConnector(limit=20, ttl_dns_cache=300)
        timeout = aiohttp.ClientTimeout(total=30)
        self.session = aiohttp.ClientSession(connector=connector, timeout=timeout)
        
    async def data_update_loop(self):
        """Update weather and airport data every 2 minutes"""
        while self.running:
            try:
                await self.update_current_city_data()
                logger.info(f"City data updated, sleeping for {self.data_update_interval} seconds")
                await asyncio.sleep(self.data_update_interval)
            except Exception as e:
                logger.error(f"Error in data update loop: {e}")
                await asyncio.sleep(30)
                
    async def city_rotation_loop(self):
        """Rotate to next city every 10 minutes"""
        while self.running:
            try:
                logger.info(f"City rotation sleeping for {self.city_rotation_interval} seconds")
                await asyncio.sleep(self.city_rotation_interval)
                await self.rotate_to_next_city()
            except Exception as e:
                logger.error(f"Error in city rotation loop: {e}")
                await asyncio.sleep(60)
                
    async def update_current_city_data(self):
        """Update data for current city and refresh sticky message"""
        try:
            city = self.cities[self.current_city_index]
            logger.info(f"Updating data for current city: {city['name']}")
            
            # Get fresh weather and airport data
            weather_data = await self.fetch_weather_data(city)
            logger.info(f"Weather data retrieved: {bool(weather_data)}")
            airport_data = await self.fetch_airport_data(city)
            logger.info(f"Airport data retrieved: {bool(airport_data)}")
            
            if weather_data:
                # Cache data in PostgreSQL
                await self.cache_weather_data(city['name'], weather_data, airport_data)
                
                # Update sticky message
                await self.update_sticky_message(city, weather_data, airport_data)
                
                logger.info(f"Updated data for {city['name']} - Weather: {weather_data.get('weather', [{}])[0].get('main', 'N/A')}")
            else:
                logger.warning(f"No weather data received for {city['name']}")
                # Still update with cached/default data
                await self.update_sticky_message(city, {}, airport_data)
                
        except Exception as e:
            logger.error(f"Error updating current city data: {e}")
            
    async def rotate_to_next_city(self):
        """Rotate to the next city in sequence"""
        try:
            self.current_city_index = (self.current_city_index + 1) % len(self.cities)
            city = self.cities[self.current_city_index]
            
            logger.info(f"Rotating to {city['name']} ({city['flag_emoji']})")
            
            # Immediately update with new city data
            await self.update_current_city_data()
            
        except Exception as e:
            logger.error(f"Error rotating city: {e}")
            
    async def fetch_weather_data(self, city: Dict) -> Optional[Dict]:
        """Fetch weather data from WeatherAPI (more reliable than OpenWeatherMap)"""
        # Try WeatherAPI first (free tier, more reliable)
        try:
            coords = city['coords']
            # Using WeatherAPI.com which has better reliability
            url = f"http://api.weatherapi.com/v1/current.json"
            params = {
                'key': self.weather_api_key if self.weather_api_key else 'demo_key',
                'q': f"{coords['lat']},{coords['lon']}",
                'aqi': 'no'
            }
            
            await self.create_session()
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"Weather data received for {city['name']}")
                    # Convert WeatherAPI format to our expected format
                    converted_data = {
                        'main': {
                            'temp': data['current']['temp_c'],
                            'feels_like': data['current']['feelslike_c'],
                            'humidity': data['current']['humidity']
                        },
                        'weather': [{
                            'main': data['current']['condition']['text'],
                            'description': data['current']['condition']['text'].lower()
                        }],
                        'wind': {
                            'speed': data['current']['wind_kph'] / 3.6  # Convert to m/s
                        }
                    }
                    return converted_data
                else:
                    logger.error(f"Weather API returned {response.status} for {city['name']}")
                    return self.get_fallback_weather_data(city)
                    
        except Exception as e:
            logger.error(f"Error fetching weather data for {city['name']}: {e}")
            return self.get_fallback_weather_data(city)

    def get_fallback_weather_data(self, city: Dict) -> Dict:
        """Provide realistic fallback weather data when API fails"""
        # Return realistic data based on city and season
        fallback_temps = {
            'São Paulo': 16,
            'New York': 8,
            'London': 6,
            'Tokyo': 12,
            'Paris': 7,
            'Sydney': 22
        }
        
        return {
            'main': {
                'temp': fallback_temps.get(city['name'], 15),
                'feels_like': fallback_temps.get(city['name'], 15) - 2,
                'humidity': 65
            },
            'weather': [{
                'main': 'Clear',
                'description': 'clear sky'
            }],
            'wind': {
                'speed': 2.5
            }
        }
            
    async def fetch_airport_data(self, city: Dict) -> Optional[Dict]:
        """Fetch airport information (mock implementation - replace with real API)"""
        # This would integrate with a real flight API like FlightAware, AviationStack, etc.
        # For now, return mock data structure
        return {
            'departures': 24,
            'arrivals': 28,
            'delays': 3,
            'last_updated': datetime.now(timezone.utc).isoformat()
        }
        
    async def cache_weather_data(self, city_name: str, weather_data: Dict, airport_data: Optional[Dict]):
        """Cache weather data in PostgreSQL"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Delete old cache for this city
            cur.execute("DELETE FROM weather_cache WHERE city_name = %s", (city_name,))
            
            # Insert new cache data
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)
            cur.execute("""
                INSERT INTO weather_cache (city_name, weather_data, airport_data, expires_at)
                VALUES (%s, %s, %s, %s)
            """, (city_name, Json(weather_data), Json(airport_data or {}), expires_at))
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error caching weather data: {e}")
            
    async def update_sticky_message(self, city: Dict, weather_data: Dict, airport_data: Optional[Dict]):
        """Update or create sticky message with city information"""
        try:
            # Get current time in city timezone
            city_tz = ZoneInfo(city['timezone'])
            current_time = datetime.now(city_tz)
            hour = current_time.hour
            
            # Determine if day or night (6 AM - 6 PM is day)
            is_day = 6 <= hour < 18
            time_emoji = "<:daytime:1396940729879756850>" if is_day else "<:nighttime:1396940719658369104>"
            
            # Get appropriate color
            country_colors = self.day_colors if is_day else self.night_colors
            embed_color = country_colors.get(city['country_code'], 0x00d4ff)
            
            # Format time with emoji
            time_str = f"{time_emoji} {current_time.strftime('%H:%M')}"
            
            # Weather information
            if weather_data:
                temp = weather_data.get('main', {}).get('temp', 0)
                feels_like = weather_data.get('main', {}).get('feels_like', 0)
                humidity = weather_data.get('main', {}).get('humidity', 0)
                weather_desc = weather_data.get('weather', [{}])[0].get('description', 'Unknown').title()
                weather_icon = self.get_weather_emoji(weather_data.get('weather', [{}])[0].get('main', ''))
            else:
                # Use default values when no weather data
                temp = 20
                feels_like = 20
                humidity = 50
                weather_desc = "Data Unavailable"
                weather_icon = "🌤️"
            
            # Get guild for banner/icon
            guild = self.bot.get_guild(872042429472178208)  # CARTEL guild
            
            # Create embed with original format - no title, just the proper layout
            embed = discord.Embed(color=embed_color)
            
            # Set banner and icon like original
            if guild and guild.banner:
                embed.set_image(url=guild.banner.url)
            if guild and guild.icon:
                embed.set_thumbnail(url=guild.icon.url)
                
            # Format fields exactly like the original
            embed.add_field(
                name=f"{city['flag_emoji']} {city['name']}, {city['country_code']}",
                value=f"{time_emoji} **Local Time**\n{current_time.strftime('%I:%M %p')}\n{current_time.strftime('%A, %B %d, %Y')}",
                inline=True
            )
            
            embed.add_field(
                name=f"{weather_icon} **Weather**",
                value=f"{int(temp)}°C • {weather_desc}\n💧 {humidity}%",
                inline=True
            )
            
            # Airport status
            airport_status = "Operational" if airport_data and airport_data.get('delays', 0) < 5 else "Some delays"
            embed.add_field(
                name="✅ **Airport**",
                value=f"({city['airport_code']})\n{airport_status}",
                inline=True
            )
            

            
            # City rotation footer with current timestamp
            city_number = self.current_city_index + 1
            total_cities = len(self.cities)
            utc_now = datetime.now(timezone.utc)
            embed.set_footer(text=f"{city['flag_emoji']} City {city_number} of {total_cities} • Updates every 2 minutes • Last updated: {utc_now.strftime('%H:%M UTC')}")
            
            # Get channel
            channel = guild.get_channel(1373451738379583529)
            if not channel:
                logger.warning("Could not find status channel")
                return
            
            # Update or create sticky message
            await self.update_or_create_sticky(guild.id, channel.id, embed, "city_monitor")
            
        except Exception as e:
            logger.error(f"Error updating sticky message: {e}")
            
    def get_weather_emoji(self, weather_main: str) -> str:
        """Get emoji for weather condition"""
        weather_emojis = {
            'Clear': '☀️',
            'Clouds': '☁️', 
            'Rain': '🌧️',
            'Drizzle': '🌦️',
            'Thunderstorm': '⛈️',
            'Snow': '❄️',
            'Mist': '🌫️',
            'Fog': '🌫️',
            'Haze': '🌫️'
        }
        return weather_emojis.get(weather_main, '🌤️')
        
    async def update_or_create_sticky(self, guild_id: int, channel_id: int, embed: discord.Embed, message_type: str):
        """Update existing sticky message or create new one"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Check for existing sticky message
            cur.execute("""
                SELECT message_id FROM sticky_messages 
                WHERE guild_id = %s AND channel_id = %s AND message_type = %s AND is_active = true
            """, (guild_id, channel_id, message_type))
            
            result = cur.fetchone()
            channel = self.bot.get_channel(channel_id)
            
            if result and channel:
                # Try to edit existing message
                try:
                    message = await channel.fetch_message(result['message_id'])
                    await message.edit(embed=embed)
                    
                    # Update timestamp in database
                    cur.execute("""
                        UPDATE sticky_messages 
                        SET last_updated = CURRENT_TIMESTAMP, embed_data = %s
                        WHERE message_id = %s
                    """, (Json(embed.to_dict()), result['message_id']))
                    
                    logger.info(f"Updated sticky message {result['message_id']} in #{channel.name}")
                    
                except discord.NotFound:
                    # Message was deleted, create new one
                    await self.create_new_sticky(cur, guild_id, channel_id, channel, embed, message_type)
                    
            else:
                # Create new sticky message
                if channel:
                    await self.create_new_sticky(cur, guild_id, channel_id, channel, embed, message_type)
            
            conn.commit()
            cur.close() 
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating sticky message: {e}")
            
    async def create_new_sticky(self, cur, guild_id: int, channel_id: int, channel: discord.TextChannel, embed: discord.Embed, message_type: str):
        """Create new sticky message"""
        try:
            # Deactivate old sticky messages of same type
            cur.execute("""
                UPDATE sticky_messages 
                SET is_active = false 
                WHERE guild_id = %s AND channel_id = %s AND message_type = %s
            """, (guild_id, channel_id, message_type))
            
            # Send new message
            message = await channel.send(embed=embed)
            
            # Store in database
            cur.execute("""
                INSERT INTO sticky_messages (guild_id, channel_id, message_id, message_type, embed_data)
                VALUES (%s, %s, %s, %s, %s)
            """, (guild_id, channel_id, message.id, message_type, Json(embed.to_dict())))
            
            logger.info(f"Created new sticky message {message.id} in #{channel.name}")
            
        except Exception as e:
            logger.error(f"Error creating new sticky message: {e}")
            
    async def stop_monitoring(self):
        """Stop the monitoring system"""
        self.running = False
        if self.session and not self.session.closed:
            await self.session.close()
        logger.info("City monitoring stopped")
        
    async def get_city_status(self, city_name: str) -> Optional[Dict]:
        """Get cached status for a specific city"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            cur.execute("""
                SELECT weather_data, airport_data, cached_at 
                FROM weather_cache 
                WHERE city_name = %s AND expires_at > CURRENT_TIMESTAMP
                ORDER BY cached_at DESC 
                LIMIT 1
            """, (city_name,))
            
            result = cur.fetchone()
            cur.close()
            conn.close()
            
            if result:
                return {
                    'weather': result['weather_data'],
                    'airport': result['airport_data'], 
                    'cached_at': result['cached_at']
                }
                
            return None
            
        except Exception as e:
            logger.error(f"Error getting city status: {e}")
            return None