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

# Import hardware wallet tracker
try:
    from utils.hardware_wallet_tracker import hardware_wallet_tracker
    logger.info("✅ Hardware wallet tracker imported successfully")
except ImportError as e:
    logger.error(f"❌ Failed to import hardware wallet tracker: {e}")
    hardware_wallet_tracker = None

class PostgreSQLCityMonitor:
    """Enhanced city monitoring system with PostgreSQL persistence and real-time updates"""

    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.running = False
        self.weather_api_key = os.getenv('WEATHER_API_KEY') or os.getenv('OPENWEATHER_API_KEY')
        self.aviationstack_api_key = os.getenv('AVIATIONSTACK_API_KEY')
        self.database_url = os.getenv('DATABASE_URL')

        # City rotation configuration - Expanded to 21 major world cities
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
            },
            {
                'name': 'Berlin',
                'country_code': 'DE',
                'timezone': 'Europe/Berlin',
                'airport_code': 'BER',
                'flag_emoji': '🇩🇪',
                'coords': {'lat': 52.5200, 'lon': 13.4050}
            },
            {
                'name': 'Dubai',
                'country_code': 'AE',
                'timezone': 'Asia/Dubai',
                'airport_code': 'DXB',
                'flag_emoji': '🇦🇪',
                'coords': {'lat': 25.2048, 'lon': 55.2708}
            },
            {
                'name': 'Singapore',
                'country_code': 'SG',
                'timezone': 'Asia/Singapore',
                'airport_code': 'SIN',
                'flag_emoji': '🇸🇬',
                'coords': {'lat': 1.3521, 'lon': 103.8198}
            },
            {
                'name': 'Hong Kong',
                'country_code': 'HK',
                'timezone': 'Asia/Hong_Kong',
                'airport_code': 'HKG',
                'flag_emoji': '🇭🇰',
                'coords': {'lat': 22.3193, 'lon': 114.1694}
            },
            {
                'name': 'Mumbai',
                'country_code': 'IN',
                'timezone': 'Asia/Kolkata',
                'airport_code': 'BOM',
                'flag_emoji': '🇮🇳',
                'coords': {'lat': 19.0760, 'lon': 72.8777}
            },
            {
                'name': 'Moscow',
                'country_code': 'RU',
                'timezone': 'Europe/Moscow',
                'airport_code': 'SVO',
                'flag_emoji': '🇷🇺',
                'coords': {'lat': 55.7558, 'lon': 37.6173}
            },
            {
                'name': 'Toronto',
                'country_code': 'CA',
                'timezone': 'America/Toronto',
                'airport_code': 'YYZ',
                'flag_emoji': '🇨🇦',
                'coords': {'lat': 43.6532, 'lon': -79.3832}
            },
            {
                'name': 'Mexico City',
                'country_code': 'MX',
                'timezone': 'America/Mexico_City',
                'airport_code': 'MEX',
                'flag_emoji': '🇲🇽',
                'coords': {'lat': 19.4326, 'lon': -99.1332}
            },
            {
                'name': 'Cairo',
                'country_code': 'EG',
                'timezone': 'Africa/Cairo',
                'airport_code': 'CAI',
                'flag_emoji': '🇪🇬',
                'coords': {'lat': 30.0444, 'lon': 31.2357}
            },
            {
                'name': 'Seoul',
                'country_code': 'KR',
                'timezone': 'Asia/Seoul',
                'airport_code': 'ICN',
                'flag_emoji': '🇰🇷',
                'coords': {'lat': 37.5665, 'lon': 126.9780}
            },
            {
                'name': 'Istanbul',
                'country_code': 'TR',
                'timezone': 'Europe/Istanbul',
                'airport_code': 'IST',
                'flag_emoji': '🇹🇷',
                'coords': {'lat': 41.0082, 'lon': 28.9784}
            },
            {
                'name': 'Bangkok',
                'country_code': 'TH',
                'timezone': 'Asia/Bangkok',
                'airport_code': 'BKK',
                'flag_emoji': '🇹🇭',
                'coords': {'lat': 13.7563, 'lon': 100.5018}
            },
            {
                'name': 'Cape Town',
                'country_code': 'ZA',
                'timezone': 'Africa/Johannesburg',
                'airport_code': 'CPT',
                'flag_emoji': '🇿🇦',
                'coords': {'lat': -33.9249, 'lon': 18.4241}
            },
            {
                'name': 'Los Angeles',
                'country_code': 'US',
                'timezone': 'America/Los_Angeles',
                'airport_code': 'LAX',
                'flag_emoji': '🇺🇸',
                'coords': {'lat': 34.0522, 'lon': -118.2437}
            },
            {
                'name': 'Buenos Aires',
                'country_code': 'AR',
                'timezone': 'America/Argentina/Buenos_Aires',
                'airport_code': 'EZE',
                'flag_emoji': '🇦🇷',
                'coords': {'lat': -34.6118, 'lon': -58.3960}
            }
        ]

        self.current_city_index = 0
        self.last_update_time = 0
        self.data_update_interval = 120  # 2 minutes
        self.city_rotation_interval = 240  # 4 minutes (faster rotation for testing)

        # Color schemes based on time - Expanded for all 21 cities
        self.day_colors = {
            'BR': 0x009B3A,  # Brazil green
            'US': 0x0052CC,  # USA blue
            'GB': 0xFF1744,  # UK red
            'JP': 0xE91E63,  # Japan red
            'FR': 0x2196F3,  # France blue
            'AU': 0x4CAF50,  # Australia green
            'DE': 0xFFD700,  # Germany gold
            'AE': 0x00FFFF,  # UAE cyan
            'SG': 0xFF6B35,  # Singapore orange
            'HK': 0x9C27B0,  # Hong Kong purple
            'IN': 0xFF9800,  # India saffron
            'RU': 0xF44336,  # Russia red
            'CA': 0xF44336,  # Canada red
            'MX': 0x4CAF50,  # Mexico green
            'EG': 0xFFEB3B,  # Egypt yellow
            'KR': 0x2196F3,  # Korea blue
            'TR': 0xF44336,  # Turkey red
            'TH': 0xFF5722,  # Thailand orange
            'ZA': 0x4CAF50,  # South Africa green
            'AR': 0x2196F3   # Argentina blue
        }

        self.night_colors = {
            'BR': 0x006B26,  # Brazil green (darker)
            'US': 0x003A8C,  # USA blue (darker)
            'GB': 0xB71C1C,  # UK red (darker)
            'JP': 0xAD1457,  # Japan red (darker)
            'FR': 0x1565C0,  # France blue (darker)
            'AU': 0x388E3C,  # Australia green (darker)
            'DE': 0xB8860B,  # Germany gold (darker)
            'AE': 0x008B8B,  # UAE cyan (darker)
            'SG': 0xCC5500,  # Singapore orange (darker)
            'HK': 0x6A1B9A,  # Hong Kong purple (darker)
            'IN': 0xCC6600,  # India saffron (darker)
            'RU': 0xC62828,  # Russia red (darker)
            'CA': 0xC62828,  # Canada red (darker)
            'MX': 0x388E3C,  # Mexico green (darker)
            'EG': 0xC9B037,  # Egypt yellow (darker)
            'KR': 0x1565C0,  # Korea blue (darker)
            'TR': 0xC62828,  # Turkey red (darker)
            'TH': 0xD84315,  # Thailand orange (darker)
            'ZA': 0x388E3C,  # South Africa green (darker)
            'AR': 0x1565C0   # Argentina blue (darker)
        }

    async def start_monitoring(self):
        """Start the city monitoring system"""
        if self.running:
            logger.warning("⚠️ City monitoring already running")
            return

        self.running = True
        logger.info("🌍 Starting PostgreSQL City Monitor System")

        try:
            # Set startup mode to prevent message spam
            self._startup_mode = True
            
            # Initialize database and get current state
            await self.init_database()
            await self.load_current_state()

            # Send initial city update immediately
            await self.update_current_city_data()
            
            # Clear startup mode after first update
            if hasattr(self, '_startup_mode'):
                delattr(self, '_startup_mode')

            # Start both loops immediately
            asyncio.create_task(self.rotation_loop())
            asyncio.create_task(self.update_loop())

            logger.info("✅ City monitoring started with 4-minute rotations and 2-minute updates")

        except Exception as e:
            logger.error(f"❌ Error starting city monitoring: {e}")
            self.running = False

    async def load_current_state(self):
        """Load current state from database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Get current city index from database if it exists
            cur.execute("""
                SELECT current_city_index FROM city_monitoring_messages 
                WHERE guild_id = %s AND channel_id = %s
                LIMIT 1
            """, (872042429472178208, 1328948377810894858))
            
            result = cur.fetchone()
            if result:
                self.current_city_index = result[0] % len(self.cities)
                logger.info(f"✅ Loaded current city index: {self.current_city_index}")
            
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.warning(f"Could not load current state, using default: {e}")
            self.current_city_index = 0

    async def init_database(self):
        """Initialize PostgreSQL database tables"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            # Create city_monitoring table if it doesn't exist
            cur.execute("""
                CREATE TABLE IF NOT EXISTS city_monitoring (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    city_name VARCHAR(100) NOT NULL,
                    country_code VARCHAR(5) NOT NULL,
                    timezone VARCHAR(50) NOT NULL,
                    airport_code VARCHAR(10) NOT NULL,
                    flag_emoji VARCHAR(10) NOT NULL,
                    rotation_order INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id, city_name, country_code)
                )
            """)

            # Add missing columns if they don't exist
            cur.execute("""
                ALTER TABLE city_monitoring 
                ADD COLUMN IF NOT EXISTS airport_code VARCHAR(10),
                ADD COLUMN IF NOT EXISTS flag_emoji VARCHAR(10),
                ADD COLUMN IF NOT EXISTS rotation_order INTEGER DEFAULT 0
            """)

            # Create weather_cache table if it doesn't exist
            cur.execute("""
                CREATE TABLE IF NOT EXISTS weather_cache (
                    id SERIAL PRIMARY KEY,
                    city_name VARCHAR(100) NOT NULL,
                    weather_data JSONB NOT NULL,
                    airport_data JSONB,
                    flight_data JSONB,
                    cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL
                )
            """)

            # Create city_monitoring_messages table if it doesn't exist
            cur.execute("""
                CREATE TABLE IF NOT EXISTS city_monitoring_messages (
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    message_id BIGINT NOT NULL,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (guild_id, channel_id)
                )
            """)

            # Create guild_configs table if it doesn't exist
            cur.execute("""
                CREATE TABLE IF NOT EXISTS guild_configs (
                    guild_id BIGINT PRIMARY KEY,
                    updates_channel_id BIGINT,
                    city_monitoring_enabled BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Ensure cities are in database - skip if already exist
            for i, city in enumerate(self.cities):
                try:
                    cur.execute("""
                        INSERT INTO city_monitoring (guild_id, channel_id, city_name, country_code, timezone, airport_code, flag_emoji, rotation_order)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (guild_id, city_name, country_code) DO UPDATE SET
                            channel_id = EXCLUDED.channel_id,
                            timezone = EXCLUDED.timezone,
                            airport_code = EXCLUDED.airport_code,
                            flag_emoji = EXCLUDED.flag_emoji,
                            rotation_order = EXCLUDED.rotation_order
                    """, (
                        872042429472178208,  # CARTEL guild
                        1328948377810894858,  # Updates channel (council-decrees)
                        city['name'],
                        city['country_code'], 
                        city['timezone'],
                        city['airport_code'],
                        city['flag_emoji'],
                        i
                    ))
                except Exception as e:
                    logger.warning(f"Could not insert city {city['name']}: {e}")
                    continue

            conn.commit()
            cur.close()
            conn.close()
            logger.info("PostgreSQL city monitoring database initialized")

        except Exception as e:
            logger.error(f"Error initializing city monitoring database: {e}")
            raise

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
                # Send error notification to lifecycle channels
                try:
                    import sys
                    sys.path.append('..')
                    from bot import send_error_to_lifecycle_channels
                    await send_error_to_lifecycle_channels(
                        "City Monitor Data Update",
                        str(e),
                        "PostgreSQL City Monitor",
                        {"current_city": self.cities[self.current_city_index]['name'], "update_type": "data_loop"}
                    )
                except Exception as notify_error:
                    logger.error(f"Failed to send city monitor error notification: {notify_error}")
                await asyncio.sleep(30)

    async def city_rotation_loop(self):
        """Rotate to next city every 10 minutes"""
        while self.running:
            try:
                rotation_minutes = self.city_rotation_interval // 60
                logger.info(f"🕐 City rotation sleeping for {rotation_minutes} minutes ({self.city_rotation_interval} seconds)")
                logger.info(f"🌍 Current city: {self.cities[self.current_city_index]['name']} ({self.current_city_index + 1}/{len(self.cities)})")

                await asyncio.sleep(self.city_rotation_interval)

                if self.running:  # Check if still running after sleep
                    # Force rotation regardless of any conditions
                    logger.info("🔄 FORCING CITY ROTATION NOW")
                    old_city = self.cities[self.current_city_index]['name']
                    old_index = self.current_city_index

                    # Ensure we actually move to next city
                    self.current_city_index = (self.current_city_index + 1) % len(self.cities)

                    # Update data for new city
                    await self.update_current_city_data()

                    new_city = self.cities[self.current_city_index]['name']
                    logger.info(f"✅ City rotation completed: {old_city} (index {old_index}) → {new_city} (index {self.current_city_index})")

            except Exception as e:
                logger.error(f"❌ Error in city rotation loop: {e}")
                # Send error notification to lifecycle channels
                try:
                    import sys
                    sys.path.append('..')
                    from bot import send_error_to_lifecycle_channels
                    await send_error_to_lifecycle_channels(
                        "City Monitor Rotation",
                        str(e),
                        "PostgreSQL City Monitor",
                        {"current_city": self.cities[self.current_city_index]['name'], "rotation_attempt": True}
                    )
                except Exception as notify_error:
                    logger.error(f"Failed to send city monitor error notification: {notify_error}")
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
            old_city = self.cities[self.current_city_index]['name']
            old_index = self.current_city_index
            old_city_data = self.cities[self.current_city_index]

            # Move to next city
            self.current_city_index = (self.current_city_index + 1) % len(self.cities)
            new_city = self.cities[self.current_city_index]

            logger.info(f"🔄 ROTATING: {old_city} (index {old_index}) → {new_city['name']} {new_city['flag_emoji']} (index {self.current_city_index})")

            # Send lifecycle notification for city rotation
            await self.send_city_rotation_notification(old_city_data, new_city)

            # Update with new city data
            await self.update_current_city_data()

            logger.info(f"✅ ROTATION COMPLETE: Now displaying {new_city['name']}")
            return True

        except Exception as e:
            logger.error(f"❌ ERROR ROTATING CITY: {e}")
            return False

    async def fetch_weather_data(self, city: Dict) -> Optional[Dict]:
        """Fetch weather data with fallback to realistic mock data"""
        try:
            # If we have a valid API key, try to fetch real data
            if self.weather_api_key and self.weather_api_key != 'demo_key' and len(self.weather_api_key) > 10:
                coords = city['coords']

                # Try OpenWeatherMap API first (most common)
                url = f"https://api.openweathermap.org/data/2.5/weather"
                params = {
                    'lat': coords['lat'],
                    'lon': coords['lon'],
                    'appid': self.weather_api_key,
                    'units': 'metric'
                }

                await self.create_session()
                try:
                    async with self.session.get(url, params=params) as response:
                        if response.status == 200:
                            data = await response.json()
                            logger.info(f"✅ Real weather data received for {city['name']} via OpenWeatherMap - {data.get('weather', [{}])[0].get('main', 'Unknown')} {data.get('main', {}).get('temp', 0)}°C")
                            # OpenWeatherMap API format
                            converted_data = {
                                'main': {
                                    'temp': round(data.get('main', {}).get('temp', 20), 1),
                                    'feels_like': round(data.get('main', {}).get('feels_like', 20), 1),
                                    'humidity': data.get('main', {}).get('humidity', 65)
                                },
                                'weather': [{
                                    'main': data.get('weather', [{}])[0].get('main', 'Clear'),
                                    'description': data.get('weather', [{}])[0].get('description', 'clear sky')
                                }],
                                'wind': {
                                    'speed': data.get('wind', {}).get('speed', 2.5)
                                }
                            }
                            return converted_data
                        elif response.status == 401:
                            logger.error(f"❌ OpenWeatherMap API key invalid for {city['name']}, status: {response.status}")
                            return self.get_fallback_weather_data(city)
                        else:
                            logger.warning(f"⚠️ OpenWeatherMap API returned {response.status} for {city['name']}, trying WeatherAPI fallback")

                            # Fallback to WeatherAPI format - try different API key format
                            weather_api_url = f"http://api.weatherapi.com/v1/current.json"
                            weather_params = {
                                'key': self.weather_api_key,
                                'q': f"{coords['lat']},{coords['lon']}",
                                'aqi': 'no'
                            }

                            async with self.session.get(weather_api_url, params=weather_params) as weather_response:
                                if weather_response.status == 200:
                                    weather_data = await weather_response.json()
                                    logger.info(f"✅ Real weather data received for {city['name']} via WeatherAPI - {weather_data.get('current', {}).get('condition', {}).get('text', 'Unknown')} {weather_data.get('current', {}).get('temp_c', 0)}°C")
                                    # Convert WeatherAPI format to our expected format
                                    converted_data = {
                                        'main': {
                                            'temp': round(weather_data.get('current', {}).get('temp_c', 20), 1),
                                            'feels_like': round(weather_data.get('current', {}).get('feelslike_c', 20), 1),
                                            'humidity': weather_data.get('current', {}).get('humidity', 65)
                                        },
                                        'weather': [{
                                            'main': weather_data.get('current', {}).get('condition', {}).get('text', 'Clear'),
                                            'description': weather_data.get('current', {}).get('condition', {}).get('text', 'clear sky').lower()
                                        }],
                                        'wind': {
                                            'speed': round(weather_data.get('current', {}).get('wind_kph', 9.0) / 3.6, 1)  # Convert to m/s
                                        }
                                    }
                                    return converted_data
                                else:
                                    logger.warning(f"⚠️ Both weather APIs failed for {city['name']}, using fallback data")
                                    return self.get_fallback_weather_data(city)

                except aiohttp.ClientError as e:
                    logger.warning(f"⚠️ Network error fetching weather for {city['name']}: {e}, using fallback")
                    return self.get_fallback_weather_data(city)

            else:
                # No valid API key, use fallback immediately
                logger.info(f"⚠️ No valid weather API key configured (key length: {len(self.weather_api_key) if self.weather_api_key else 0}), using fallback data for {city['name']}")
                return self.get_fallback_weather_data(city)

        except Exception as e:
            logger.error(f"❌ Error fetching weather data for {city['name']}: {e}, using fallback")
            return self.get_fallback_weather_data(city)

    def get_fallback_weather_data(self, city: Dict) -> Dict:
        """Provide realistic fallback weather data when API fails"""
        # Return realistic data based on city and current season (July 2025 - Northern summer, Southern winter)
        current_temps = {
            'São Paulo': 18,      # Southern winter (mild)
            'New York': 28,       # Northern summer (hot)
            'London': 22,         # Northern summer (warm)
            'Tokyo': 30,          # Northern summer (hot & humid)
            'Paris': 25,          # Northern summer (pleasant)
            'Sydney': 15,         # Southern winter (cool)
            'Berlin': 24,         # Northern summer (warm)
            'Dubai': 42,          # Summer (extremely hot)
            'Singapore': 31,      # Tropical (hot & humid)
            'Hong Kong': 32,      # Summer (hot & humid)
            'Mumbai': 30,         # Monsoon season (hot)
            'Moscow': 22,         # Northern summer (pleasant)
            'Toronto': 26,        # Northern summer (warm)
            'Mexico City': 22,    # High altitude (mild)
            'Cairo': 35,          # Summer (very hot)
            'Seoul': 28,          # Northern summer (hot)
            'Istanbul': 27,       # Northern summer (warm)
            'Bangkok': 33,        # Hot season
            'Cape Town': 16,      # Southern winter (mild)
            'Los Angeles': 26,    # Summer (warm)
            'Buenos Aires': 12    # Southern winter (cool)
        }

        temp = current_temps.get(city['name'], 20)

        return {
            'main': {
                'temp': temp,
                'feels_like': temp + 2,  # Usually feels warmer in summer
                'humidity': 68
            },
            'weather': [{
                'main': 'Partly Cloudy',
                'description': 'few clouds'
            }],
            'wind': {
                'speed': 3.2
            }
        }

    async def fetch_airport_data(self, city: Dict) -> Optional[Dict]:
        """Fetch real airport and flight information using Aviation Stack API"""
        try:
            # First try to get real flight data
            flight_data = await self.get_flight_data(city['airport_code'])

            # Always return some data structure, even if API fails
            return {
                'departures': len([f for f in flight_data.get('flights', []) if f.get('status') in ['active', 'scheduled']]),
                'arrivals': len(flight_data.get('flights', [])),
                'delays': len([f for f in flight_data.get('flights', []) if 'delay' in f.get('status', '').lower()]),
                'last_updated': datetime.now(timezone.utc).isoformat(),
                'flight_data': flight_data,
                'api_status': flight_data.get('status', 'unknown')
            }
        except Exception as e:
            logger.error(f"Error fetching airport data for {city['name']}: {e}")
            # Return realistic fallback data structure based on airport size
            major_airports = ['JFK', 'LHR', 'CDG', 'NRT', 'SYD', 'DXB', 'SIN', 'HKG', 'BOM', 'SVO']
            airport_code = city.get('airport_code', 'XXX')

            if airport_code in major_airports:
                # Major international airports
                departures = 45 + (hash(airport_code) % 15)
                arrivals = 42 + (hash(airport_code) % 18)
                delays = 2 + (hash(airport_code) % 4)
            else:
                # Smaller airports
                departures = 18 + (hash(airport_code) % 12)
                arrivals = 20 + (hash(airport_code) % 10)
                delays = 1 + (hash(airport_code) % 3)

            return {
                'departures': departures,
                'arrivals': arrivals,
                'delays': delays,
                'last_updated': datetime.now(timezone.utc).isoformat(),
                'api_status': 'estimated'
            }

    async def get_flight_data(self, airport_code: str) -> Dict[str, Any]:
        """Get real flight data from Aviation Stack API"""
        if not self.aviationstack_api_key:
            logger.warning("No Aviation Stack API key - using fallback data")
            return {"status": "no_api_key", "flights": []}

        try:
            await self.create_session()
            url = f"http://api.aviationstack.com/v1/flights"
            params = {
                'access_key': self.aviationstack_api_key,
                'dep_iata': airport_code,
                'limit': 5,
                'flight_status': 'active'
            }

            async with self.session.get(url, params=params, timeout=15) as response:
                if response.status == 200:
                    data = await response.json()
                    flights = data.get('data', [])

                    flight_info = []
                    for flight in flights[:3]:  # Top 3 flights
                        departure = flight.get('departure', {})
                        arrival = flight.get('arrival', {})

                        flight_info.append({
                            'flight_number': flight.get('flight', {}).get('iata', 'N/A'),
                            'airline': flight.get('airline', {}).get('name', 'Unknown'),
                            'destination': arrival.get('airport', 'Unknown'),
                            'departure_time': departure.get('scheduled', 'N/A'),
                            'status': flight.get('flight_status', 'unknown')
                        })

                    logger.info(f"Retrieved {len(flight_info)} live flights from {airport_code}")
                    return {"status": "success", "flights": flight_info}

                elif response.status == 403:
                    logger.warning(f"Aviation Stack API quota exceeded or invalid key")
                    return {"status": "quota_exceeded", "flights": []}
                else:
                    logger.warning(f"Aviation Stack API returned {response.status}")
                    return {"status": "error", "flights": []}

        except Exception as e:
            logger.error(f"Error fetching flight data: {e}")
            return {"status": "error", "flights": []}

    async def cache_weather_data(self, city_name: str, weather_data: Dict, airport_data: Optional[Dict]):
        """Cache weather data in PostgreSQL"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            # Delete old cache for this city
            cur.execute("DELETE FROM weather_cache WHERE city_name = %s", (city_name,))

            # Insert new cache data with flight data
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)
            cur.execute("""
                INSERT INTO weather_cache (city_name, weather_data, airport_data, flight_data, expires_at)
                VALUES (%s, %s, %s, %s, %s)
            """, (city_name, Json(weather_data), Json(airport_data or {}), Json(airport_data.get('flight_data', {}) if airport_data else {}), expires_at))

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
                weather_main = weather_data.get('weather', [{}])[0].get('main', '')
                weather_icon = self.get_weather_emoji(weather_main)

                # Add real-time data indicator
                data_source = "🌐 Live" if len(self.weather_api_key or '') > 10 else "📊 Est."
            else:
                # Use default values when no weather data
                temp = 20
                feels_like = 20
                humidity = 50
                weather_desc = "Data Unavailable"
                weather_icon = "🌤️"
                data_source = "📊 Est."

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
                name=f"{weather_icon} **Weather** {data_source}",
                value=f"{int(temp)}°C • {weather_desc}\n💧 {humidity}% • Feels {int(feels_like)}°C",
                inline=True
            )

            # Airport status
            airport_status = "Operational" if airport_data and airport_data.get('delays', 0) < 5 else "Some delays"
            embed.add_field(
                name="✅ **Airport**",
                value=f"({city['airport_code']})\n{airport_status}",
                inline=True
            )

            # Add Hardware Wallet Updates - Compact
            try:
                if hardware_wallet_tracker:
                    hardware_updates = await hardware_wallet_tracker.get_compact_hardware_updates()
                    embed.add_field(
                        name="",
                        value=hardware_updates,
                        inline=False
                    )
                    logger.info(f"✅ Hardware wallet updates added to city embed")
                else:
                    raise Exception("Hardware wallet tracker not available")
            except Exception as hw_error:
                logger.error(f"Hardware wallet updates failed: {hw_error}")
                # Add compact fallback
                embed.add_field(
                    name="",
                    value="🔐 **Hardware Wallets**\n📱 Trezor: Updates checking...\n🛡️ Safe 5: Updates checking...\n💼 Ledger: Updates checking...\n📟 Stax: Updates checking...",
                    inline=False
                )

            # Add Links section with new Quick Links
            embed.add_field(
                name="🔗 **Quick Links**",
                value="[Official Website](https://joincartel.org/) • [Contact Us](mailto:wealth@joincartel.org) • [Open Ticket](https://discord.com/channels/872042429472178208/1373451738379583529/1397322187169464384)",
                inline=False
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

            # Create a view with the Interest Dropdown
            view = discord.ui.View(timeout=None)

            # Interest Dropdown
            interest_select = discord.ui.Select(
                placeholder="Are you interested in joining CARTEL?",
                custom_id="persistent_interest_select",
                options=[
                    discord.SelectOption(
                        label="Yes, I'm interested in joining!", 
                        value="interested",
                        emoji="✅",
                        description="Learn more about CARTEL membership"
                    ),
                    discord.SelectOption(
                        label="Just browsing for now", 
                        value="browsing",
                        emoji="👀",
                        description="No commitment, just looking around"
                    ),
                    discord.SelectOption(
                        label="Already a member", 
                        value="member",
                        emoji="🏆",
                        description="I'm already part of CARTEL"
                    )
                ]
            )

            async def interest_callback(interaction):
                # Handle interest selection
                try:
                    selection = interaction.data['values'][0]

                    if selection == "interested":
                        embed_response = discord.Embed(
                            title="🎉 Welcome to CARTEL!",
                            description="Thank you for your interest! We're excited to have you consider joining our exclusive Star Citizen organization.",
                            color=0x00ff41
                        )
                        embed_response.add_field(
                            name="Next Steps",
                            value="• Visit our [Official Website](https://joincartel.org/)\n• Contact us at wealth@joincartel.org\n• Check out our recruitment channels",
                            inline=False
                        )
                    elif selection == "browsing":
                        embed_response = discord.Embed(
                            title="👀 No Problem!",
                            description="Feel free to explore and get to know our community. We're here when you're ready!",
                            color=0x2196F3
                        )
                        embed_response.add_field(
                            name="Take Your Time",
                            value="Browse our channels, join conversations, and see what CARTEL is all about.",
                            inline=False
                        )
                    else:  # member
                        embed_response = discord.Embed(
                            title="🏆 Welcome Back, CARTEL Member!",
                            description="Great to see you here! Thanks for being part of our elite organization.",
                            color=0xFFD700
                        )
                        embed_response.add_field(
                            name="Member Resources",
                            value="Access your member-exclusive channels and stay updated with the latest CARTEL news.",
                            inline=False
                        )

                    await interaction.response.send_message(embed=embed_response, ephemeral=True)

                except Exception as e:
                    logger.error(f"Error in interest callback: {e}")
                    await interaction.response.send_message("❌ Something went wrong. Please try again.", ephemeral=True)

            interest_select.callback = interest_callback
            view.add_item(interest_select)

            # Update or create city monitoring message with button view
            await self.update_or_create_city_message(guild.id, channel.id, embed, view)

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

    async def update_or_create_city_message(self, guild_id: int, channel_id: int, embed: discord.Embed, view: discord.ui.View = None):
        """Update existing city monitoring message or create new one (anti-spam protection)"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)

            # Check for existing message in database
            cur.execute("""
                SELECT message_id, last_updated FROM city_monitoring_messages 
                WHERE guild_id = %s AND channel_id = %s
            """, (guild_id, channel_id))

            result = cur.fetchone()
            channel = self.bot.get_channel(channel_id)

            if result and channel:
                try:
                    message = await channel.fetch_message(result['message_id'])
                    if message.author.id == self.bot.user.id:
                        # Update existing message
                        await message.edit(embed=embed, view=view)
                        
                        cur.execute("""
                            UPDATE city_monitoring_messages 
                            SET last_updated = CURRENT_TIMESTAMP
                            WHERE message_id = %s
                        """, (result['message_id'],))

                        logger.info(f"✅ Updated existing city monitoring message {result['message_id']}")
                        conn.commit()
                        cur.close() 
                        conn.close()
                        return
                    
                except discord.NotFound:
                    # Message deleted, need to find or create new one
                    pass

            # Look for recent bot messages in channel before creating new one
            if channel:
                async for msg in channel.history(limit=5):
                    if (msg.author.id == self.bot.user.id and 
                        msg.embeds and 
                        len(msg.embeds) > 0 and
                        any('Weather' in str(field.name) for field in msg.embeds[0].fields if hasattr(msg.embeds[0], 'fields'))):
                        
                        # Found existing city message, reuse it
                        await msg.edit(embed=embed, view=view)
                        
                        # Update database to track this message
                        cur.execute("""
                            INSERT INTO city_monitoring_messages (guild_id, channel_id, message_id, last_updated)
                            VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                            ON CONFLICT (guild_id, channel_id) DO UPDATE SET
                                message_id = EXCLUDED.message_id,
                                last_updated = CURRENT_TIMESTAMP
                        """, (guild_id, channel_id, msg.id))
                        
                        logger.info(f"✅ Reused existing city message {msg.id} instead of creating new one")
                        conn.commit()
                        cur.close()
                        conn.close()
                        return

                # Check if there's been a message created in the last 5 minutes to prevent spam
                cur.execute("""
                    SELECT message_id, last_updated FROM city_monitoring_messages 
                    WHERE guild_id = %s AND channel_id = %s 
                    AND last_updated > NOW() - INTERVAL '5 minutes'
                """, (guild_id, channel_id))
                
                recent_result = cur.fetchone()
                if recent_result:
                    logger.info(f"⚠️ Skipping message creation - recent message created {recent_result['last_updated']}")
                else:
                    # Only create if no recent message exists
                    message = await channel.send(embed=embed, view=view)
                    
                    cur.execute("""
                        INSERT INTO city_monitoring_messages (guild_id, channel_id, message_id, last_updated)
                        VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                        ON CONFLICT (guild_id, channel_id) DO UPDATE SET
                            message_id = EXCLUDED.message_id,
                            last_updated = CURRENT_TIMESTAMP
                    """, (guild_id, channel_id, message.id))
                    
                    logger.info(f"✅ Created new city monitoring message {message.id}")

            conn.commit()
            cur.close() 
            conn.close()

            conn.commit()
            cur.close() 
            conn.close()

        except Exception as e:
            logger.error(f"Error updating city monitoring message: {e}")

    async def create_new_city_message(self, cur, guild_id: int, channel_id: int, channel: discord.TextChannel, embed: discord.Embed, view: discord.ui.View = None):
        """Create new city monitoring message (separate from sticky system)"""
        try:
            # Send new city monitoring message
            message = await channel.send(embed=embed, view=view)

            # Store in city_monitoring_messages table (completely separate from sticky messages)
            cur.execute("""
                INSERT INTO city_monitoring_messages (guild_id, channel_id, message_id, last_updated)
                VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (guild_id, channel_id) DO UPDATE SET
                    message_id = EXCLUDED.message_id,
                    last_updated = CURRENT_TIMESTAMP
            """, (guild_id, channel_id, message.id))

            logger.info(f"✅ Created new city monitoring message {message.id}")

        except Exception as e:
            logger.error(f"Error creating new city monitoring message: {e}")

    async def try_reuse_recent_message(self, cur, guild_id: int, channel_id: int, channel: discord.TextChannel, embed: discord.Embed, view: discord.ui.View = None):
        """Try to reuse a recent bot message instead of creating a new one"""
        try:
            # Look for recent messages from the bot in this channel
            async for message in channel.history(limit=20):
                if (message.author.id == self.bot.user.id and 
                    message.embeds and 
                    len(message.embeds) > 0 and
                    any(field.name.startswith('🇧🇷') or field.name.startswith('🇺🇸') or field.name.startswith('🇬🇧') 
                        for field in message.embeds[0].fields if hasattr(message.embeds[0], 'fields'))):
                    
                    # Found a city monitoring message, reuse it
                    logger.info(f"Reusing existing bot message {message.id} instead of creating new one")
                    
                    # Update the database to track this message
                    cur.execute("""
                        INSERT INTO city_monitoring_messages (guild_id, channel_id, message_id, last_updated)
                        VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                        ON CONFLICT (guild_id, channel_id) DO UPDATE SET
                            message_id = EXCLUDED.message_id,
                            last_updated = CURRENT_TIMESTAMP
                    """, (guild_id, channel_id, message.id))
                    
                    # Update the message with current content
                    await message.edit(embed=embed, view=view)
                    logger.info(f"✅ Reused and updated existing city message {message.id}")
                    return
            
            # If no suitable message found, create new one normally
            await self.create_new_city_message(cur, guild_id, channel_id, channel, embed, view)
            
        except Exception as e:
            logger.error(f"Error reusing recent message: {e}")
            # Fallback to creating new message
            await self.create_new_city_message(cur, guild_id, channel_id, channel, embed, view)

    async def send_city_rotation_notification(self, old_city: Dict, new_city: Dict):
        """Send city rotation notification to lifecycle channels"""
        try:
            # Get lifecycle channels
            lifecycle_channels = await self.get_all_lifecycle_channels()
            if not lifecycle_channels:
                return

            # Create rotation notification embed
            embed = discord.Embed(
                title="🌍 City Monitor Rotation",
                description="Global city monitoring has rotated to a new location",
                color=0x3498db,
                timestamp=datetime.now(timezone.utc)
            )

            embed.add_field(
                name="🏙️ Location Change",
                value=f"**Previous:** {old_city['flag_emoji']} {old_city['name']}\n**Current:** {new_city['flag_emoji']} {new_city['name']}",
                inline=False
            )

            embed.add_field(
                name="🔄 Rotation Details",
                value=f"**Interval:** Every 4 minutes\n**Next City:** {self.cities[(self.current_city_index + 1) % len(self.cities)]['name']}",
                inline=True
            )

            embed.add_field(
                name="📊 Monitoring",
                value=f"**Cities:** {len(self.cities)} total\n**Updates:** Live weather & time",
                inline=True
            )

            embed.set_footer(text="🌍 Global City Monitor • Automatic Rotation")

            # Send to all lifecycle channels
            sent_count = 0
            for channel_info in lifecycle_channels:
                try:
                    channel = self.bot.get_channel(channel_info['lifecycle_channel_id'])
                    if channel:
                        await channel.send(embed=embed)
                        sent_count += 1
                        logger.info(f"Sent city rotation notification to lifecycle channel in {channel_info['guild_name']}")
                except Exception as e:
                    logger.error(f"Failed to send city rotation notification to lifecycle channel {channel_info['lifecycle_channel_id']}: {e}")

            logger.info(f"City rotation notification sent to {sent_count}/{len(lifecycle_channels)} lifecycle channels")

        except Exception as e:
            logger.error(f"Error sending city rotation notification: {e}")

    async def get_all_lifecycle_channels(self) -> List[Dict]:
        """Get all configured lifecycle channels across all guilds"""
        try:
            # Import here to avoid circular imports
            from utils.guild_config import GuildConfigDatabase

            guild_config_db = GuildConfigDatabase()

            # Get all guild configurations
            all_configs = guild_config_db.get_all_guild_configs()
            lifecycle_channels = []

            for config in all_configs:
                lifecycle_channel_id = config.get('lifecycle_channel_id')
                guild_id = config.get('guild_id')

                if lifecycle_channel_id:
                    guild = self.bot.get_guild(guild_id)
                    if guild:
                        channel = guild.get_channel(lifecycle_channel_id)
                        if channel:
                            lifecycle_channels.append({
                                'guild': guild,
                                'guild_name': guild.name,
                                'guild_id': guild_id,
                                'lifecycle_channel_id': lifecycle_channel_id
                            })

            return lifecycle_channels

        except Exception as e:
            logger.error(f"Error getting lifecycle channels: {e}")
            return []

    async def force_rotate_now(self):
        """Force immediate city rotation for testing"""
        try:
            logger.info("🔄 MANUAL ROTATION TRIGGERED")
            old_city = self.cities[self.current_city_index]['name']
            await self.rotate_to_next_city()
            new_city = self.cities[self.current_city_index]['name']
            logger.info(f"✅ Manual rotation completed: {old_city} → {new_city}")
            return True
        except Exception as e:
            logger.error(f"❌ Error in manual rotation: {e}")
            return False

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

    async def update_specific_message(self, guild_id, channel_id, message_id):
        """Update a specific Discord message with current city data"""
        try:
            logger.info(f"🌍 Updating specific message {message_id} in channel {channel_id}")

            # Get guild and channel
            guild = self.bot.get_guild(guild_id)
            if not guild:
                logger.error(f"Guild {guild_id} not found")
                return False

            channel = guild.get_channel(channel_id)
            if not channel:
                logger.error(f"Channel {channel_id} not found")
                return False

            # Get message
            try:
                message = await channel.fetch_message(message_id)
            except discord.NotFound:
                logger.error(f"Message {message_id} not found")
                return False

            # Force a rotation to get fresh data
            await self.rotate_to_next_city()

            # Get current city data
            current_city = self.cities[self.current_city_index]
            if not current_city:
                logger.error("No current city data available")
                return False

            # Create updated embed with current timestamp
            import datetime
            embed = discord.Embed(
                title="🌍 Live City Monitoring",
                description=f"Currently displaying: **{current_city['name']}** {current_city.get('flag_emoji', '')}",
                color=0x00ff00,
                timestamp=datetime.datetime.now()
            )

            embed.add_field(
                name="🌤️ Weather",
                value=f"{current_city.get('weather_description', 'Clear')} • {current_city.get('temperature', 20)}°C",
                inline=True
            )

            embed.add_field(
                name="✅ Status",
                value="Emergency fix applied - systems operational",
                inline=True
            )

            embed.set_footer(text="City monitoring restored • Background systems operational")

            # Update the message
            await message.edit(embed=embed)
            logger.info(f"✅ Successfully updated message {message_id} with {current_city['name']}")
            return True

        except Exception as e:
            logger.error(f"❌ Error updating specific message: {e}")
            return False

    async def rotation_loop(self):
        """City rotation loop - every 4 minutes"""
        logger.info("🔄 Starting city rotation loop")
        while self.running:
            try:
                await asyncio.sleep(240)  # 4 minutes
                if self.running:
                    logger.info("🔄 Executing city rotation")
                    await self.rotate_to_next_city()
            except asyncio.CancelledError:
                logger.info("🛑 Rotation loop cancelled")
                break
            except Exception as e:
                logger.error(f"❌ Error in rotation loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

    async def update_loop(self):
        """Data update loop - every 2 minutes"""
        logger.info("📊 Starting city update loop")
        while self.running:
            try:
                await asyncio.sleep(120)  # 2 minutes
                if self.running:
                    logger.info("📊 Executing city data update")
                    await self.update_current_city_data()
            except asyncio.CancelledError:
                logger.info("🛑 Update loop cancelled")
                break
            except Exception as e:
                logger.error(f"❌ Error in update loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error