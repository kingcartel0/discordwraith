#!/usr/bin/env python3
"""
City Monitor Module - Centralized city rotation and monitoring
"""

import asyncio
import aiohttp
import logging
import os
import psycopg2
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
import discord

logger = logging.getLogger(__name__)

class CityMonitorModule:
    """Modular city monitoring system with diagnostic capabilities"""

    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.running = False
        self.weather_api_key = os.getenv('WEATHER_API_KEY') or os.getenv('OPENWEATHER_API_KEY')
        self.database_url = os.getenv('DATABASE_URL')
        self.current_city_index = 0
        self.rotation_interval = 240  # 4 minutes
        self.update_interval = 120    # 2 minutes

        # Cities list with airport codes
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

        self.guild_id = 872042429472178208  # CARTEL guild
        self.channel_id = 1373451738379583529  # flight channel - per user request

    async def initialize(self):
        """Initialize the city monitor module"""
        try:
            await self.create_session()
            await self.setup_database()
            logger.info("✅ City Monitor Module initialized")
            return True
        except Exception as e:
            logger.error(f"❌ City Monitor initialization failed: {e}")
            return False

    async def create_session(self):
        """Create HTTP session"""
        if self.session and not self.session.closed:
            return
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))

    async def setup_database(self):
        """Setup database tables"""
        conn = psycopg2.connect(self.database_url)
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS city_monitor_status (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                channel_id BIGINT NOT NULL,
                message_id BIGINT,
                current_city_index INTEGER DEFAULT 0,
                last_rotation TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                last_update TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                is_active BOOLEAN DEFAULT true,
                UNIQUE(guild_id, channel_id)
            )
        """)

        conn.commit()
        conn.close()

    async def initialize_guild_entry(self):
        """Initialize database entry for CARTEL guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                INSERT INTO city_monitor_status (guild_id, channel_id, current_city_index, is_active)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (guild_id, channel_id) DO UPDATE SET
                    is_active = EXCLUDED.is_active,
                    last_update = NOW()
            """, (self.guild_id, self.channel_id, self.current_city_index, True))

            conn.commit()
            conn.close()
            logger.info("✅ Initialized CARTEL guild entry in city monitor")

        except Exception as e:
            logger.error(f"❌ Error initializing guild entry: {e}")

    async def start(self):
        """Start city monitoring with both rotation and updates"""
        if self.running:
            logger.warning("City monitor already running")
            return

        self.running = True
        logger.info("🌍 Starting City Monitor Module")

        # Initialize database entry for CARTEL guild with existing message ID
        await self.initialize_guild_entry()

        # Set the existing message ID
        await self.store_message_id(1400627185202626642)

        # Do initial update to create message
        await self.update_city_data()

        # Start both loops
        rotation_task = asyncio.create_task(self.rotation_loop())
        update_task = asyncio.create_task(self.update_loop())

        logger.info("✅ City monitor started with rotation and update loops")

        # Send startup notification
        await self.send_city_notification("startup", "City monitoring is now active")

        # Return tasks for management
        return rotation_task, update_task

    async def rotation_loop(self):
        """City rotation loop - every 4 minutes"""
        # First rotation after 4 minutes
        await asyncio.sleep(self.rotation_interval)

        while self.running:
            try:
                if self.running:
                    await self.rotate_city()
                    logger.info(f"🔄 City rotated to: {self.cities[self.current_city_index]['name']}")
                await asyncio.sleep(self.rotation_interval)
            except Exception as e:
                logger.error(f"❌ Rotation loop error: {e}")
                await asyncio.sleep(60)

    async def update_loop(self):
        """Data update loop - every 2 minutes"""
        # First update after 2 minutes 
        await asyncio.sleep(self.update_interval)

        while self.running:
            try:
                if self.running:
                    await self.update_city_data()
                    logger.info(f"🔄 Updated data for: {self.cities[self.current_city_index]['name']}")
                await asyncio.sleep(self.update_interval)
            except Exception as e:
                logger.error(f"❌ Update loop error: {e}")
                await asyncio.sleep(30)

    async def send_city_notification(self, notification_type, message):
        """Send notification to lifecycle channel"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return

            # Find lifecycle channel
            lifecycle_channel = None
            for channel in guild.text_channels:
                if 'council-decrees' in channel.name.lower() or 'lifecycle' in channel.name.lower():
                    lifecycle_channel = channel
                    break

            if lifecycle_channel:
                embed = discord.Embed(
                    title="🌍 City Monitor",
                    description=message,
                    color=0x00d4ff,
                    timestamp=datetime.now(timezone.utc)
                )
                embed.set_footer(text="City Monitor System")

                await lifecycle_channel.send(embed=embed)
                logger.info(f"✅ Sent city notification: {message}")

        except Exception as e:
            logger.error(f"Error sending city notification: {e}")

    async def rotate_city(self):
        """Rotate to next city"""
        old_city = self.cities[self.current_city_index]['name']
        self.current_city_index = (self.current_city_index + 1) % len(self.cities)
        new_city = self.cities[self.current_city_index]['name']

        # Send city rotation notification to lifecycle channel
        await self.send_city_notification("rotation", f"Rotated from {old_city} to {new_city}")

        # Update database
        await self.update_database_status()

        # Update the message with new city
        await self.update_city_data()

        logger.info(f"✅ Rotated: {old_city} → {new_city}")

    async def update_city_data(self):
        """Update current city data and Discord message"""
        try:
            city = self.cities[self.current_city_index]

            # Get weather data
            weather_data = await self.fetch_weather(city)

            # Create embed
            embed = await self.create_city_embed(city, weather_data)

            # Update Discord message
            await self.update_discord_message(embed)

        except Exception as e:
            logger.error(f"❌ Error updating city data: {e}")

    async def fetch_weather(self, city: Dict) -> Optional[Dict]:
        """Fetch weather data from API"""
        try:
            if not self.weather_api_key or len(self.weather_api_key) < 10:
                return None

            coords = city['coords']
            url = "https://api.openweathermap.org/data/2.5/weather"
            params = {
                'lat': coords['lat'],
                'lon': coords['lon'],
                'appid': self.weather_api_key,
                'units': 'metric'
            }

            await self.create_session()
            if self.session:
                async with self.session.get(url, params=params) as response:
                    if response.status == 200:
                        return await response.json()

        except Exception as e:
            logger.error(f"❌ Weather fetch error: {e}")

        return None

    async def create_city_embed(self, city: Dict, weather_data: Optional[Dict]) -> discord.Embed:
        """Create city information embed with ORIGINAL format"""
        from zoneinfo import ZoneInfo

        # Get current time in city timezone
        city_tz = ZoneInfo(city['timezone'])
        current_time = datetime.now(city_tz)

        # Determine day/night  
        hour = current_time.hour
        is_day = 6 <= hour < 18
        time_emoji = "<:daytime:1396940729879756850>" if is_day else "<:nighttime:1396940719658369104>"

        # Weather info
        if weather_data:
            temp = int(weather_data.get('main', {}).get('temp', 20))
            desc = weather_data.get('weather', [{}])[0].get('description', 'Clear').title()
            humidity = weather_data.get('main', {}).get('humidity', 50)
        else:
            temp = 20
            desc = "Data Unavailable"
            humidity = 50

        # Clean embed with just city data - bright yellow for day, steel blue for night
        embed_color = 0xFFD700 if is_day else 0x4F5D6B  # Bright yellow (#FFD700) for day, steel blue (#4F5D6B) for night
        embed = discord.Embed(
            title=f"{city['flag_emoji']} **{city['name']}**",
            color=embed_color
        )

        # Set server icon as thumbnail and animated world banner as main image
        guild = self.bot.get_guild(self.guild_id) # This line was missing in the original provided code, adding it here for context.
        if guild:
            if guild.icon:
                embed.set_thumbnail(url=guild.icon.url)

        # Try to get animated world banner, fallback to static
        try:
            from utils.world_banner_animator import get_animated_world_banner
            # get_animated_world_banner is synchronous, not async
            animated_url = get_animated_world_banner()
            if animated_url:
                embed.set_image(url=animated_url)
                logger.info(f"✅ Using animated world banner: {animated_url}")
            else:
                embed.set_image(url="https://i.ibb.co/LzLg3fYX/0worlddawgf.jpg")
                logger.info("⚠️ Using static fallback image")
        except Exception as e:
            logger.error(f"❌ Error loading animated banner: {e}")
            embed.set_image(url="https://i.ibb.co/LzLg3fYX/0worlddawgf.jpg")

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
            value=f"✅ **Airport**\n**({city.get('airport_code', 'N/A')})**\n**Operational**",
            inline=True
        )

        city_number = self.current_city_index + 1
        total_cities = len(self.cities)
        utc_now = datetime.now(timezone.utc)
        unix_timestamp = int(utc_now.timestamp())
        embed.set_footer(text=f"{city['flag_emoji']} City {city_number} of {total_cities} • Last updated: {utc_now.strftime('%H:%M UTC')} • Unix: {unix_timestamp}")

        return embed

    async def update_discord_message(self, embed: discord.Embed):
        """Update Discord message with city information"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                logger.error("Guild not found")
                return

            channel = guild.get_channel(self.channel_id)
            if not channel:
                logger.error("Channel not found")
                return

            # Get stored message ID
            message_id = await self.get_message_id()

            if message_id:
                try:
                    message = await channel.fetch_message(message_id)
                    # Add dropdown and buttons view with all components
                    from utils.city_monitoring_view import CityMonitoringView
                    view = CityMonitoringView()
                    logger.info(f"🔧 View created with {len(view.children)} components")
                    for i, child in enumerate(view.children):
                        logger.info(f"Component {i}: {type(child).__name__}")
                    await message.edit(embed=embed, view=view)
                    logger.info(f"✅ Updated message {message_id} with full view and components")
                    return
                except discord.NotFound:
                    logger.warning("Target message not found - will not create new message")
                    return

            # Do not create new messages - only update existing city monitor message
            logger.warning(f"Target message {message_id} not accessible - city monitor will retry on next update")
            return

        except Exception as e:
            logger.error(f"❌ Discord update error: {e}")

    async def get_message_id(self) -> Optional[int]:
        """Get stored message ID from database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                SELECT message_id FROM city_monitor_status
                WHERE guild_id = %s AND channel_id = %s
            """, (self.guild_id, self.channel_id))

            result = cur.fetchone()
            conn.close()

            return result[0] if result else None

        except Exception as e:
            logger.error(f"❌ Database read error: {e}")
            return None

    async def store_persistent_view(self, message_id: int, channel_id: int):
        """Store persistent view for city monitoring"""
        try:
            import json
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            view_data = {
                "type": "city_monitoring",
                "components": [
                    {
                        "type": "select",
                        "custom_id": "persistent_interest_select",
                        "placeholder": "Are you interested in joining CARTEL?",
                        "options": [
                            {"emoji": "✅", "label": "Yes, I'm interested in joining!", "value": "interested"},
                            {"emoji": "👀", "label": "Just browsing for now", "value": "browsing"},
                            {"emoji": "🏆", "label": "Already a member", "value": "member"}
                        ]
                    },
                    {
                        "type": "button",
                        "label": "🎫 Open Ticket",
                        "style": "green", 
                        "custom_id": "persistent_open_ticket"
                    }
                ]
            }

            cur.execute("""
                INSERT INTO persistent_views (message_id, channel_id, guild_id, view_type, view_data)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (message_id) DO UPDATE SET
                view_type = EXCLUDED.view_type,
                view_data = EXCLUDED.view_data,
                updated_at = NOW()
            """, (message_id, channel_id, self.guild_id, "city_monitoring", json.dumps(view_data)))

            conn.commit()
            conn.close()
            logger.info(f"✅ Stored persistent view for message {message_id}")

        except Exception as e:
            logger.error(f"❌ Error storing persistent view: {e}")

    async def store_message_id(self, message_id: int):
        """Store message ID in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                INSERT INTO city_monitor_status (guild_id, channel_id, message_id, current_city_index)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (guild_id, channel_id) DO UPDATE SET
                    message_id = EXCLUDED.message_id,
                    current_city_index = EXCLUDED.current_city_index,
                    last_update = NOW()
            """, (self.guild_id, self.channel_id, message_id, self.current_city_index))

            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Database write error: {e}")

    async def update_database_status(self):
        """Update database with current status"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                UPDATE city_monitor_status
                SET current_city_index = %s,
                    last_rotation = NOW(),
                    last_update = NOW()
                WHERE guild_id = %s AND channel_id = %s
            """, (self.current_city_index, self.guild_id, self.channel_id))

            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Database status update error: {e}")

    async def stop(self):
        """Stop city monitoring"""
        self.running = False
        if self.session and not self.session.closed:
            await self.session.close()
        logger.info("🛑 City Monitor Module stopped")

    async def get_diagnostics(self) -> Dict:
        """Get diagnostic information"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                SELECT current_city_index, last_rotation, last_update, is_active, message_id
                FROM city_monitor_status
                WHERE guild_id = %s AND channel_id = %s
            """, (self.guild_id, self.channel_id))

            result = cur.fetchone()
            conn.close()

            if result:
                city_index, last_rotation, last_update, is_active, message_id = result
                current_city = self.cities[city_index] if city_index < len(self.cities) else None

                return {
                    'status': 'active' if is_active else 'inactive',
                    'current_city': current_city['name'] if current_city else 'Unknown',
                    'city_index': city_index,
                    'last_rotation': last_rotation,
                    'last_update': last_update,
                    'message_id': message_id,
                    'running': self.running,
                    'weather_api_configured': bool(self.weather_api_key and len(self.weather_api_key) > 10)
                }
            else:
                return {'status': 'not_initialized'}

        except Exception as e:
            return {'status': 'error', 'error': str(e)}

# Global instance
_city_monitor_instance = None

def get_city_monitor(bot):
    """Get or create city monitor instance"""
    global _city_monitor_instance
    if _city_monitor_instance is None:
        _city_monitor_instance = CityMonitorModule(bot)
    return _city_monitor_instance