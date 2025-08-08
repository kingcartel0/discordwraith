import asyncio
import aiohttp
import json
import logging
import os
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import discord
import pytz
from .city_monitoring_view import CityMonitoringView

logger = logging.getLogger(__name__)

class CityMonitor:
    """Monitor major cities with live time, weather, and airport data"""

    def __init__(self, bot, guild_config_db):
        self.bot = bot
        self.guild_config_db = guild_config_db
        self.session = None
        self.running = False
        self.current_city_index = 0
        self.rotation_task = None
        self.data_update_task = None

        # OpenWeatherMap API configuration
        self.weather_api_key = os.getenv('OPENWEATHER_API_KEY')
        self.weather_base_url = "https://api.openweathermap.org/data/2.5/weather"

        # Major cities with airport codes, coordinates, and timezones
        self.cities = [
            {
                'name': 'São Paulo',
                'country': 'Brazil',
                'flag': '🇧🇷',
                'airport_code': 'GRU',
                'airport_name': 'Guarulhos International',
                'lat': -23.4356,
                'lon': -46.4731,
                'timezone': 'America/Sao_Paulo'
            },
            {
                'name': 'New York',
                'country': 'USA',
                'flag': '🇺🇸',
                'airport_code': 'JFK',
                'airport_name': 'John F. Kennedy International',
                'lat': 40.6413,
                'lon': -73.7781,
                'timezone': 'America/New_York'
            },
            {
                'name': 'London',
                'country': 'UK',
                'flag': '🇬🇧',
                'airport_code': 'LHR',
                'airport_name': 'Heathrow Airport',
                'lat': 51.4700,
                'lon': -0.4543,
                'timezone': 'Europe/London'
            },
            {
                'name': 'Tokyo',
                'country': 'Japan',
                'flag': '🇯🇵',
                'airport_code': 'NRT',
                'airport_name': 'Narita International',
                'lat': 35.7720,
                'lon': 140.3928,
                'timezone': 'Asia/Tokyo'
            },
            {
                'name': 'Dubai',
                'country': 'UAE',
                'flag': '🇦🇪',
                'airport_code': 'DXB',
                'airport_name': 'Dubai International',
                'lat': 25.2532,
                'lon': 55.3657,
                'timezone': 'Asia/Dubai'
            },
            {
                'name': 'Los Angeles',
                'country': 'USA',
                'flag': '🇺🇸',
                'airport_code': 'LAX',
                'airport_name': 'Los Angeles International',
                'lat': 33.9425,
                'lon': -118.4081,
                'timezone': 'America/Los_Angeles'
            },
            {
                'name': 'Singapore',
                'country': 'Singapore',
                'flag': '🇸🇬',
                'airport_code': 'SIN',
                'airport_name': 'Changi Airport',
                'lat': 1.3644,
                'lon': 103.9915,
                'timezone': 'Asia/Singapore'
            },
            {
                'name': 'Frankfurt',
                'country': 'Germany',
                'flag': '🇩🇪',
                'airport_code': 'FRA',
                'airport_name': 'Frankfurt Airport',
                'lat': 50.0379,
                'lon': 8.5622,
                'timezone': 'Europe/Berlin'
            },
            {
                'name': 'Sydney',
                'country': 'Australia',
                'flag': '🇦🇺',
                'airport_code': 'SYD',
                'airport_name': 'Kingsford Smith Airport',
                'lat': -33.9399,
                'lon': 151.1753,
                'timezone': 'Australia/Sydney'
            },
            {
                'name': 'Paris',
                'country': 'France',
                'flag': '🇫🇷',
                'airport_code': 'CDG',
                'airport_name': 'Charles de Gaulle',
                'lat': 49.0128,
                'lon': 2.5500,
                'timezone': 'Europe/Paris'
            },
            {
                'name': 'Hong Kong',
                'country': 'Hong Kong',
                'flag': '🇭🇰',
                'airport_code': 'HKG',
                'airport_name': 'Hong Kong International',
                'lat': 22.3080,
                'lon': 113.9185,
                'timezone': 'Asia/Hong_Kong'
            }
        ]

        # Cache for current city data
        self.current_city_data = {}
        self.last_data_update = 0
        self.monitoring_enabled_guilds = set()

    async def create_session(self):
        """Create aiohttp session"""
        if not self.session or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)

    async def close_session(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()

    async def get_weather_data(self, city_info: Dict) -> Optional[Dict]:
        """Get current weather data for a city"""
        if not self.weather_api_key:
            logger.warning("No OpenWeatherMap API key configured")
            return None

        try:
            await self.create_session()

            params = {
                'lat': city_info['lat'],
                'lon': city_info['lon'],
                'appid': self.weather_api_key,
                'units': 'metric'  # Celsius
            }

            if self.session:
                async with self.session.get(self.weather_base_url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()

                        # Extract relevant weather info
                        main = data.get('main', {})
                        weather = data.get('weather', [{}])[0]
                        wind = data.get('wind', {})
                        visibility = data.get('visibility', 10000) / 1000  # Convert to km

                        return {
                            'temperature': round(main.get('temp', 0)),
                            'feels_like': round(main.get('feels_like', 0)),
                            'humidity': main.get('humidity', 0),
                            'pressure': main.get('pressure', 0),
                            'wind_speed': round(wind.get('speed', 0) * 3.6, 1),  # Convert m/s to km/h
                            'wind_direction': wind.get('deg', 0),
                            'visibility': round(visibility, 1),
                            'weather_main': weather.get('main', 'Unknown'),
                            'weather_description': weather.get('description', 'Unknown').title(),
                            'weather_icon': weather.get('icon', ''),
                            'timestamp': time.time()
                        }
                    else:
                        logger.warning(f"Weather API returned status {response.status} for {city_info['name']}")
                        return None

        except Exception as e:
            logger.error(f"Error fetching weather data for {city_info['name']}: {e}")
            return None

    def get_local_time(self, city_info: Dict) -> Dict:
        """Get current local time for a city"""
        try:
            tz = pytz.timezone(city_info['timezone'])
            local_time = datetime.now(tz)

            # Format time components
            time_12h = local_time.strftime("%I:%M %p")
            time_24h = local_time.strftime("%H:%M")
            date_str = local_time.strftime("%B %d, %Y").replace(' 0', ' ')  # Remove leading zero from day
            day_of_week = local_time.strftime("%A")

            return {
                'time_12h': time_12h,
                'time_24h': time_24h,
                'date': date_str,
                'day': day_of_week,
                'timezone_abbr': local_time.strftime("%Z"),
                'utc_offset': local_time.strftime("%z"),
                'timestamp': local_time.timestamp()
            }
        except Exception as e:
            logger.error(f"Error getting local time for {city_info['name']}: {e}")
            return {}

    def get_wind_direction_text(self, degrees: int) -> str:
        """Convert wind direction degrees to compass direction"""
        directions = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                     "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
        index = round(degrees / 22.5) % 16
        return directions[index]

    def get_weather_emoji(self, weather_main: str, icon: str) -> str:
        """Get appropriate emoji for weather condition"""
        weather_emojis = {
            'Clear': '☀️' if 'd' in icon else '🌙',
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

    async def update_city_data(self):
        """Update current city data with fresh weather and time info"""
        current_city = self.cities[self.current_city_index]

        # Get weather data
        weather_data = await self.get_weather_data(current_city)

        # Get time data
        time_data = self.get_local_time(current_city)

        # Combine all data
        self.current_city_data = {
            'city_info': current_city,
            'weather': weather_data,
            'time': time_data,
            'last_updated': time.time()
        }

        self.last_data_update = time.time()
        logger.info(f"Updated city data for {current_city['name']}")

    async def rotate_to_next_city(self):
        """Rotate to the next city in the list"""
        old_city = self.cities[self.current_city_index]['name']
        self.current_city_index = (self.current_city_index + 1) % len(self.cities)
        new_city = self.cities[self.current_city_index]['name']

        await self.update_city_data()
        await self.send_city_updates()

        # Send rotation notification
        await self.send_city_rotation_notification(old_city, new_city)

        logger.info(f"Rotated to city: {new_city}")

    def create_city_embed(self, guild=None) -> Optional[discord.Embed]:
        """Create a Discord embed with current city information in exact format"""
        if not self.current_city_data:
            return None

        city_info = self.current_city_data['city_info']
        weather = self.current_city_data.get('weather', {})
        time_info = self.current_city_data.get('time', {})

        # Determine if it's day or night based on local time
        is_daytime = self.is_daytime(time_info)

        # Set color based on day/night
        embed_color = 0xFFD700 if is_daytime else 0x4F5D6B  # Yellow for day, blue steel grey for night

        # Create embed with city title
        embed = discord.Embed(
            title=f"{city_info['flag']} **{city_info['name']}**",
            color=embed_color,
            timestamp=datetime.utcnow()
        )

        # Set server icon as thumbnail and server banner as main image if guild provided
        if guild:
            if guild.icon:
                embed.set_thumbnail(url=guild.icon.url)
            if guild.banner:
                embed.set_image(url=guild.banner.url)

        # Left column - Local Time (matching São Paulo format)
        if time_info:
            time_emoji = "<:daytime:1396940729879756850>" if is_daytime else "<:nighttime:1396940719658369104>"
            time_field = f"{time_emoji} **Local Time**\n"
            time_field += f"**{time_info.get('time_12h', 'N/A')}**\n"
            # Format date to show single digit day and include year
            date_str = time_info.get('date', 'N/A')
            if date_str != 'N/A':
                try:
                    # Parse and reformat the date to remove leading zeros and add year
                    from datetime import datetime
                    import pytz
                    city_info = self.current_city_data['city_info']
                    tz = pytz.timezone(city_info['timezone'])
                    local_time = datetime.now(tz)
                    formatted_date = local_time.strftime("%B %d, %Y").replace(' 0', ' ')  # Remove leading zero
                    time_field += f"**{time_info.get('day', 'N/A')}, {formatted_date}**"
                except:
                    time_field += f"**{time_info.get('day', 'N/A')}, {date_str}**"
            else:
                time_field += f"**{time_info.get('day', 'N/A')}, {date_str}**"

            embed.add_field(
                name="",
                value=time_field,
                inline=True
            )

        # Middle column - Weather (matching São Paulo format)
        if weather:
            weather_emoji = self.get_weather_emoji(weather.get('weather_main', ''), weather.get('weather_icon', ''))
            temp = weather.get('temperature', 0)
            humidity = weather.get('humidity', 0)

            weather_field = f"☀️ **Weather**\n"
            weather_field += f"**{temp}°C • {weather.get('weather_description', 'Clear').title()}**\n"
            weather_field += f"💧 **{humidity}%**"

            embed.add_field(
                name="",
                value=weather_field,
                inline=True
            )

        # Right column - Airport (matching São Paulo format)
        airport_field = f"✅ **Airport**\n"
        airport_field += f"**({city_info['airport_code']})**\n"
        airport_field += f"**Operational**\n"
        if weather:
            # Add some delays text based on weather conditions
            weather_main = weather.get('weather_main', 'Clear')
            if weather_main in ['Rain', 'Thunderstorm', 'Snow']:
                airport_field += f"**Some delays**"
            else:
                airport_field += f"**On time**"
        else:
            airport_field += f"**Operational**"

        embed.add_field(
            name="",
            value=airport_field,
            inline=True
        )

        # Set footer to match São Paulo format  
        embed.set_footer(
            text=f"🌍 City {self.current_city_index + 1} of {len(self.cities)} • Updates every 2 minutes • Today at {datetime.now().strftime('%I:%M %p')}"
        )

        return embed

    def is_daytime(self, time_info: Dict[str, Any]) -> bool:
        """Determine if it's daytime based on the local time (6 AM - 6 PM is daytime)"""
        if not time_info or not time_info.get('time_24h'):
            return True  # Default to daytime

        try:
            time_24h = time_info.get('time_24h', '12:00')
            hour = int(time_24h.split(':')[0])
            # Daytime is 6 AM to 6 PM (6-17 in 24h format)
            return 6 <= hour < 18
        except (ValueError, IndexError):
            return True  # Default to daytime on error

    async def send_city_updates(self):
        """Send city updates to all monitoring channels"""
        # Get base embed without guild-specific customization first
        base_embed = self.create_city_embed()
        if not base_embed:
            return

        try:
            # Get all guilds with city monitoring enabled
            monitoring_guilds = await self.get_monitoring_guilds()

            for guild_id, channel_id in monitoring_guilds:
                try:
                    guild = self.bot.get_guild(guild_id)
                    if not guild:
                        continue

                    channel = guild.get_channel(channel_id)
                    if not channel:
                        continue

                    # Create guild-specific embed with server banner and icon
                    guild_embed = self.create_city_embed(guild)
                    if not guild_embed:
                        continue

                    # Create view with community interest dropdown and buttons
                    view = CityMonitoringView()

                    # Try to edit existing message, or send new one
                    try:
                        # Check if we have a stored message for this guild
                        import psycopg2
                        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                        cur = conn.cursor()

                        cur.execute("SELECT message_id FROM city_monitoring_messages WHERE guild_id = %s AND channel_id = %s", 
                                  (guild_id, channel_id))
                        result = cur.fetchone()
                        conn.close()

                        if result:
                            message_id = result[0]
                            try:
                                # Try to edit existing message
                                message = await channel.fetch_message(message_id)
                                await message.edit(embed=guild_embed, view=view)
                                logger.debug(f"Edited existing city message for guild {guild_id}")
                            except (discord.NotFound, discord.HTTPException):
                                # Message not found or can't edit, send new one
                                new_message = await channel.send(embed=guild_embed, view=view)
                                # Update database with new message ID
                                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                                cur = conn.cursor()
                                cur.execute("UPDATE city_monitoring_messages SET message_id = %s, last_updated = NOW() WHERE guild_id = %s", 
                                          (new_message.id, guild_id))
                                conn.commit()
                                conn.close()
                        else:
                            # No existing message, send new one and store ID
                            new_message = await channel.send(embed=guild_embed, view=view)
                            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                            cur = conn.cursor()
                            cur.execute("""INSERT INTO city_monitoring_messages (guild_id, channel_id, message_id, last_updated) 
                                         VALUES (%s, %s, %s, NOW()) ON CONFLICT (guild_id, channel_id) 
                                         DO UPDATE SET message_id = %s, last_updated = NOW()""",
                                      (guild_id, channel_id, new_message.id, new_message.id))
                            conn.commit()
                            conn.close()

                    except Exception as edit_error:
                        logger.error(f"Error editing city message: {edit_error}, sending new message")
                        await channel.send(embed=guild_embed, view=view)

                except Exception as e:
                    logger.error(f"Error sending city update to guild {guild_id}: {e}")

        except Exception as e:
            logger.error(f"Error in send_city_updates: {e}")

    async def get_monitoring_guilds(self) -> List[tuple]:
        """Get list of guilds with city monitoring enabled"""
        try:
            import psycopg2
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()

            # Get guilds with city monitoring enabled
            cur.execute("""
                SELECT guild_id, updates_channel_id 
                FROM guild_configs 
                WHERE city_monitoring_enabled = true 
                AND updates_channel_id IS NOT NULL
            """)

            results = cur.fetchall()
            conn.close()

            return results

        except Exception as e:
            logger.error(f"Error getting monitoring guilds: {e}")
            return []

    async def send_city_rotation_notification(self, old_city: str, new_city: str):
        """Send city rotation notification to lifecycle channels"""
        try:
            import psycopg2
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()

            # Get guilds with lifecycle channels
            cur.execute("""
                SELECT guild_id, lifecycle_channel_id 
                FROM guild_config 
                WHERE lifecycle_channel_id IS NOT NULL
            """)

            guilds_with_lifecycle = cur.fetchall()
            conn.close()

            for guild_id, lifecycle_channel_id in guilds_with_lifecycle:
                try:
                    channel = self.bot.get_channel(lifecycle_channel_id)
                    if not channel:
                        continue

                    # Get city info
                    old_city_info = next((city for city in self.cities if city['name'] == old_city), None)
                    new_city_info = next((city for city in self.cities if city['name'] == new_city), None)

                    if not old_city_info or not new_city_info:
                        continue

                    # Create rotation notification embed
                    embed = discord.Embed(
                        title="🌍 City Monitor Rotation",
                        description="Global city monitoring has rotated to a new location",
                        color=0x3498db,
                        timestamp=datetime.now()
                    )

                    embed.add_field(
                        name="🏙️ Location Change",
                        value=f"**Previous:** {old_city_info['flag']} {old_city}\n**Current:** {new_city_info['flag']} {new_city}",
                        inline=False
                    )

                    embed.add_field(
                        name="🔄 Rotation Details",
                        value=f"**Interval:** Every 10 minutes\n**Next City:** {self.cities[(self.current_city_index + 1) % len(self.cities)]['name']}",
                        inline=True
                    )

                    embed.add_field(
                        name="📊 Monitoring",
                        value=f"**Cities:** {len(self.cities)} total\n**Updates:** Live weather & time",
                        inline=True
                    )

                    embed.set_footer(text="🌍 Global City Monitoring System")

                    await channel.send(embed=embed)
                    logger.info(f"Sent city rotation notification to guild {guild_id}")

                except Exception as e:
                    logger.error(f"Error sending city rotation notification to guild {guild_id}: {e}")

        except Exception as e:
            logger.error(f"Error in send_city_rotation_notification: {e}")

    async def start_monitoring(self):
        """Start the city monitoring system with immediate data population"""
        self.running = True
        await self.create_session()

        # Initialize with first city
        await self.update_city_data()

        # Populate initial data for all cities immediately
        logger.info("Populating initial city data...")
        for city in self.cities:
            await self.update_city_data()
            await asyncio.sleep(1)  # Small delay to avoid overwhelming APIs

        # Start rotation task (every 10 minutes)
        self.rotation_task = asyncio.create_task(self.rotation_loop())

        # Start data update task (every 2 minutes)
        self.data_update_task = asyncio.create_task(self.data_update_loop())

        logger.info("City monitoring started - 10 minute rotations, 2 minute data updates")
        logger.info("Initial city data population completed")

    async def rotation_loop(self):
        """Main rotation loop - every 10 minutes"""
        while self.running:
            try:
                await asyncio.sleep(600)  # 10 minutes
                if self.running:
                    await self.rotate_to_next_city()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in rotation loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

    async def data_update_loop(self):
        """Data update loop - every 2 minutes"""
        while self.running:
            try:
                await asyncio.sleep(120)  # 2 minutes
                if self.running:
                    await self.update_city_data()
                    await self.send_city_updates()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in data update loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

    async def stop_monitoring(self):
        """Stop the city monitoring system"""
        self.running = False

        if self.rotation_task:
            self.rotation_task.cancel()
        if self.data_update_task:
            self.data_update_task.cancel()

        await self.close_session()
        logger.info("City monitoring stopped")