#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
from datetime import datetime, timezone, timedelta
# Add error logging
import sys
sys.path.append('.')
try:
    from utils.error_logger import log_error, log_workflow_start, log_workflow_crash
except ImportError:
    async def log_error(*args, **kwargs): pass
    async def log_workflow_start(*args, **kwargs): pass
    async def log_workflow_crash(*args, **kwargs): pass
import aiohttp
import psycopg2
import io
from PIL import Image, ImageDraw, ImageFont
import random
import math
from typing import List, Optional, Dict
from dotenv import load_dotenv
import sys
import os

# Import military world map generator from utils
WorldMapGenerator = None
try:
    sys.path.append(os.path.dirname(__file__))
    from utils.base_map_overlay_generator import BaseMapOverlayGenerator
    WorldMapGenerator = BaseMapOverlayGenerator
except ImportError:
    # Fallback to AI realistic implementation
    try:
        from utils.ai_realistic_world_map import AIRealisticWorldMapGenerator
        WorldMapGenerator = AIRealisticWorldMapGenerator
    except ImportError:
        # Fallback to crystal clear implementation
        try:
            from utils.crystal_clear_world_map import CrystalClearWorldMapGenerator
            WorldMapGenerator = CrystalClearWorldMapGenerator
        except ImportError:
            # Final fallback to basic implementation
            try:
                from utils.world_map_generator import BasicWorldMapGenerator
                WorldMapGenerator = BasicWorldMapGenerator
            except ImportError:
                logger.warning("No world map generator available")
                WorldMapGenerator = None

# Load environment variables
load_dotenv()

# Initialize Sentry monitoring
from utils.sentry_config import init_sentry, capture_workflow_exception, add_breadcrumb
init_sentry("City Monitor System")

# Initialize DataDog monitoring
from utils.datadog_config import init_datadog, track_server_rotation
datadog_monitor = init_datadog("City Monitor System")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CommunityInterestView(discord.ui.View):
    """View with dropdown for community interest"""

    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(CommunityInterestSelect())

class CommunityInterestSelect(discord.ui.Select):
    """Dropdown for community interest on city embeds"""

    def __init__(self):
        options = [
            discord.SelectOption(
                label="🌟 Yes, I'm interested!",
                description="Join our exclusive Star Citizen community",
                value="interested",
                emoji="🌟"
            ),
            discord.SelectOption(
                label="💼 Business partnerships",
                description="Explore business opportunities with CARTEL",
                value="business",
                emoji="💼"
            ),
            discord.SelectOption(
                label="❓ Just browsing",
                description="No immediate interest",
                value="browsing",
                emoji="❓"
            )
        ]

        super().__init__(
            placeholder="Are you interested in joining our community?",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="community_interest_select"
        )

    async def callback(self, interaction: discord.Interaction):
        """Handle dropdown selection"""
        try:
            selected_value = self.values[0]

            if selected_value == "interested":
                embed = discord.Embed(
                    title="⭐ Welcome to CARTEL!",
                    description="Thank you for your interest in joining our Star Citizen organization.",
                    color=0x00ff41
                )
                embed.add_field(
                    name="📋 What You Need to Do:",
                    value="• [Open a ticket](https://discord.com/channels/872042429472178208/1361274301654761623/1400156863336812585) in this server to request access.\n"
                          "• Read and understand all of our rules before applying.\n"
                          "• Visit our website: [joincartel.org](https://joincartel.org/)\n"
                          "• Review our membership requirements.\n"
                          "• Submit your application through the official channels.",
                    inline=False
                )
                embed.add_field(
                    name="📞 Need Help?",
                    value="Email: w@joincartel.org\n"
                          "Discord: Use the [ticket system](https://discord.com/channels/872042429472178208/1361274301654761623) for any questions or contact.",
                    inline=False
                )

            elif selected_value == "business":
                embed = discord.Embed(
                    title="💼 Business Partnership",
                    description="Explore collaboration opportunities with CARTEL",
                    color=0xf39c12
                )
                embed.add_field(
                    name="🤝 Partnership Types",
                    value="• Strategic alliances\n"
                          "• Trade partnerships\n"
                          "• Joint operations\n"
                          "• Resource sharing agreements",
                    inline=False
                )

            else:  # browsing
                embed = discord.Embed(
                    title=":wave: Thanks for Visiting!",
                    description="Feel free to explore our community anytime",
                    color=0x95a5a6
                )
                embed.add_field(
                    name="<:justice:1396447278419542036> You are required to continue following our Rules & Guidelines",
                    value="ɪ · Confidentiality of Conversations\n"
                          "ɪɪ · Prohibition of Screenshots & Recordings\n"
                          "ɪɪɪ · Privacy of Members\n"
                          "ɪᴠ · Media Sharing Restrictions\n"
                          "ᴠ · Screenshare & Voice Confidentiality",
                    inline=True
                )
                embed.add_field(
                    name="🔍 Explore More",
                    value="• Check out our other channels\n"
                          "• Read about our achievements\n"
                          "• See our member roster\n"
                          "• Visit again anytime!",
                    inline=False
                )

            await interaction.response.send_message(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in community interest callback: {e}")
            await interaction.response.send_message(
                "There was an error processing your selection. Please try again.",
                ephemeral=True
            )

class MainCityMonitor:
    """City monitor that ONLY updates the main embed - no new embeds"""

    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.weather_api_key = os.getenv('OPENWEATHER_API_KEY') or os.getenv('WEATHER_API_KEY')
        self.database_url = os.getenv('DATABASE_URL')
        self.current_city_index = 18  # Start with Seoul (index 18)
        self.rotation_interval = 240  # 4 minutes for city rotation
        self.update_interval = 120    # 2 minutes for weather/time updates
        self.main_message_id = None  # Will be loaded from database
        self.guild_id = 872042429472178208
        self.channel_id = 1373451738379583529
        self.last_update = datetime.now(timezone.utc)
        self.daytime_emoji = "🌅"  # Default fallback
        self.nighttime_emoji = "🌙"  # Default fallback

        # Animation settings for GIF creation - simplified
        self.animation_frames = 15  # Reduced frames for simpler animation
        self.animation_duration = 200  # Slower for smooth fade effect
        self.animation_cache = {}  # Cache for generated animations
        
        # Initialize world map generator if available
        if WorldMapGenerator:
            self.world_map_generator = WorldMapGenerator()
        else:
            self.world_map_generator = None

        # Cities list (21 cities total) with complete data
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

    async def fetch_weather_data(self, city: dict) -> Optional[Dict]:
        """Fetch weather data from API with proper error handling"""
        try:
            if not self.weather_api_key or len(self.weather_api_key) < 10:
                logger.warning(f"Weather API key not configured for {city['name']}")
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
                        data = await response.json()
                        logger.info(f"✅ Fetched weather for {city['name']}: {data.get('weather', [{}])[0].get('description', 'Unknown')}, {data.get('main', {}).get('temp', 0)}°C")
                        return data
                    else:
                        logger.error(f"❌ Weather API returned {response.status} for {city['name']}")
                        return None

        except Exception as e:
            logger.error(f"❌ Weather fetch error for {city['name']}: {e}")

        return None

    def get_day_period(self, hour):
        """Get appropriate time emoji based on hour"""
        if 6 <= hour < 18:
            return self.daytime_emoji
        else:
            return self.nighttime_emoji

    async def create_animated_world_gif(self, city_name: str) -> bytes:
        """Create an animated world map GIF with city highlight animation"""
        try:
            # Check cache first
            cache_key = f"world_animation_{city_name}"
            if cache_key in self.animation_cache:
                return self.animation_cache[cache_key]

            # Download the base world map image
            await self.create_session()
            if not self.session:
                logger.warning("No HTTP session available for GIF creation")
                return b''

            async with self.session.get("https://i.ibb.co/KxrZHgV9/0worldmap.jpg") as response:
                if response.status != 200:
                    logger.warning(f"Failed to download world map image: {response.status}")
                    return b''
                base_image_data = await response.read()

            # Load base image
            base_image = Image.open(io.BytesIO(base_image_data))
            width, height = base_image.size

            # Create animation frames
            frames = []
            for frame_num in range(self.animation_frames):
                # Create a copy of the base image
                frame = base_image.copy().convert('RGBA')

                # Add animated effects (fading yellow dots and particles)
                overlay = Image.new('RGBA', (width, height), (0, 0, 0, 0))
                draw = ImageDraw.Draw(overlay)

                # Calculate animation progress (0 to 1)
                progress = frame_num / self.animation_frames

                # Simple overlay to animate existing yellow dots on the base image
                # Find existing yellow/bright pixels and apply fade animation to them

                # Convert base image to pixel array for analysis
                base_pixels = base_image.load()

                # Scan for existing yellow dots (bright yellow pixels)
                yellow_positions = []
                for y in range(0, height, 4):  # Sample every 4 pixels for performance
                    for x in range(0, width, 4):
                        try:
                            pixel = base_pixels[x, y]
                            r, g, b = pixel[:3] if len(pixel) >= 3 else (0, 0, 0)
                            # Detect bright yellow/golden pixels (existing dots)
                            if r > 200 and g > 180 and b < 100:  # Yellow-ish pixels
                                yellow_positions.append((x, y))
                        except:
                            continue

                # Apply glow animation to detected yellow areas
                glow_progress = abs(math.sin(progress * math.pi * 2))  # Full pulse cycle

                for dot_x, dot_y in yellow_positions:
                    # Create glow effect from bright yellow to dark grey
                    if glow_progress > 0.5:
                        # Bright yellow phase
                        intensity = (glow_progress - 0.5) * 2  # 0 to 1
                        red = int(255 * intensity + 200 * (1 - intensity))
                        green = int(255 * intensity + 200 * (1 - intensity))
                        blue = int(50 * intensity + 0 * (1 - intensity))
                        alpha = int(180 * intensity + 120 * (1 - intensity))
                    else:
                        # Dark grey phase
                        intensity = glow_progress * 2  # 0 to 1
                        red = int(200 * intensity + 80 * (1 - intensity))
                        green = int(200 * intensity + 80 * (1 - intensity))
                        blue = int(0 * intensity + 80 * (1 - intensity))
                        alpha = int(120 * intensity + 100 * (1 - intensity))

                    # Draw main dot
                    dot_color = (red, green, blue, alpha)
                    dot_radius = 4  # Slightly larger for better visibility

                    # Add outer glow for bright phases
                    if glow_progress > 0.3:
                        glow_alpha = int(60 * (glow_progress - 0.3) * 1.43)  # Scale to 0-60
                        glow_color = (red, green, blue, glow_alpha)
                        glow_radius = dot_radius + 2

                        # Draw glow
                        draw.ellipse([
                            dot_x - glow_radius, dot_y - glow_radius,
                            dot_x + glow_radius, dot_y + glow_radius
                        ], fill=glow_color)

                    # Draw main dot
                    draw.ellipse([
                        dot_x - dot_radius, dot_y - dot_radius,
                        dot_x + dot_radius, dot_y + dot_radius
                    ], fill=dot_color)

                # Removed all particle effects as requested

                # Composite the overlay onto the frame
                frame = Image.alpha_composite(frame, overlay)

                # Convert back to RGB for GIF
                frame = frame.convert('RGB')

                # Convert to bytes
                frame_buffer = io.BytesIO()
                frame.save(frame_buffer, format='PNG')
                frames.append(frame_buffer.getvalue())

            # Create animated GIF
            gif_data = await self.create_animated_gif(frames)

            # Cache the result
            self.animation_cache[cache_key] = gif_data

            return gif_data

        except Exception as e:
            logger.error(f"Error creating animated world GIF: {e}")
            return b''

    async def create_animated_gif(self, frames: List[bytes]) -> bytes:
        """Create an animated GIF from frame data (like lootbox system)"""
        try:
            # Convert frames to PIL Images
            pil_frames = []
            for frame_data in frames:
                frame_img = Image.open(io.BytesIO(frame_data))
                pil_frames.append(frame_img)

            # Create animated GIF
            gif_buffer = io.BytesIO()

            # Save with proper timing for smooth animation
            pil_frames[0].save(
                gif_buffer,
                format='GIF',
                save_all=True,
                append_images=pil_frames[1:],
                duration=self.animation_duration,  # Duration per frame
                loop=0,  # Loop forever
                optimize=True,
                colors=128  # Good quality for world map
            )

            gif_buffer.seek(0)
            return gif_buffer.getvalue()

        except Exception as e:
            logger.error(f"Error creating animated GIF: {e}")
            # Return the last frame if GIF creation fails
            return frames[-1] if frames else b''

    async def update_main_embed(self):
        """Update ONLY the main city monitor embed with exact design from image"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                logger.error("Guild not found")
                return

            channel = guild.get_channel(self.channel_id)
            if not channel:
                logger.error("Channel not found")
                return

            # Get current city
            city = self.cities[self.current_city_index]

            # Get current time for this city
            try:
                from zoneinfo import ZoneInfo
                tz = ZoneInfo(city['timezone'])
                local_time = datetime.now(tz)

                # Format time properly for display
                time_12h = local_time.strftime("%I:%M %p")
                # Format date without leading zero for day (%-d on Linux/macOS, %#d on Windows)
                try:
                    date_formatted = local_time.strftime("%A, %B %-d, %Y")  # Unix format
                except:
                    date_formatted = local_time.strftime("%A, %B %#d, %Y")  # Windows format
                hour = local_time.hour
                is_day = 6 <= hour < 18

                # Clean up time format (remove leading zero)
                if time_12h.startswith('0'):
                    time_12h = time_12h[1:]

                time_str = time_12h
                date_str = date_formatted

                logger.info(f"🕐 Local time for {city['name']}: {time_str} ({date_str}) - Hour: {hour}")
            except Exception as e:
                logger.error(f"Time calculation error: {e}")
                time_str = "Unknown"
                date_str = "Unknown Date"
                is_day = True

            # Get weather data
            weather_data = await self.fetch_weather_data(city)

            # Weather info with proper fallbacks
            if weather_data:
                main_data = weather_data.get('main', {})
                weather_list = weather_data.get('weather', [{}])
                weather_info = weather_list[0] if weather_list else {}

                temp = int(main_data.get('temp', 20))
                desc = weather_info.get('description', 'Clear').title()
                humidity = main_data.get('humidity', 50)

                logger.info(f"🌤️ Weather data for {city['name']}: {temp}°C, {desc}, {humidity}% humidity")
            else:
                temp = 20
                desc = "Data Unavailable"
                humidity = 50
                logger.warning(f"⚠️ No weather data available for {city['name']}, using defaults")

            # Create embed with dynamic color based on day/night
            embed_color = 0xFFD700 if is_day else 0x4F5D6B  # Bright yellow for day, steel blue for night
            embed = discord.Embed(
                title=f"{city['flag_emoji']} {city['name']}",
                color=embed_color,
                timestamp=datetime.now(timezone.utc)
            )

            # Left column with all the info
            time_emoji = self.get_day_period(hour)
            embed.add_field(
                name=f"{time_emoji} Local Time",
                value=f"**{time_str}**\n{date_str}",
                inline=True
            )

            # Weather field with proper formatting
            weather_emoji = "☀️" if is_day else "🌙"
            embed.add_field(
                name="",
                value=f"{weather_emoji} **Weather**\n**{temp}°C • {desc}**\n💧 **{humidity}%**",
                inline=True
            )

            embed.add_field(
                name="✅ Airport",
                value=f"**({city['airport_code']})**\n**Operational**",
                inline=True
            )

            # Set server icon as thumbnail (right side)
            if guild and guild.icon:
                embed.set_thumbnail(url=guild.icon.url)
                logger.info(f"✅ Set server icon as thumbnail: {guild.icon.url}")
            else:
                logger.warning("❌ No server icon found")

            # Generate and save world map if available
            if self.world_map_generator:
                try:
                    # Determine if it's daytime based on local hour
                    is_daytime = 6 <= hour < 18
                    
                    # Generate world map with async support
                    if hasattr(self.world_map_generator, 'create_world_map'):
                        # Check if it's the new async generator (BaseMapOverlay, Military, AI, Crystal)
                        class_name = self.world_map_generator.__class__.__name__
                        if any(keyword in class_name for keyword in ['BaseMapOverlay', 'Military', 'AI', 'Crystal']):
                            # Use async method for advanced generators
                            map_result = self.world_map_generator.create_world_map(city['name'], is_daytime, weather_data)
                            if hasattr(map_result, '__await__'):
                                map_data = await map_result
                            else:
                                map_data = map_result
                        else:
                            # Use sync method for basic generator
                            map_data = self.world_map_generator.create_world_map(city['name'], is_daytime)
                    else:
                        map_data = None
                    if map_data:
                        # Save world map to public directory for web serving
                        import os
                        os.makedirs('public/maps', exist_ok=True)
                        map_filename = f"current_world_map.png"
                        map_path = f"public/maps/{map_filename}"
                        
                        with open(map_path, 'wb') as f:
                            f.write(map_data)
                        
                        # Use data URL approach for Discord compatibility
                        import base64
                        
                        # Convert image to base64 data URL
                        b64_data = base64.b64encode(map_data).decode('utf-8')
                        data_url = f"data:image/png;base64,{b64_data}"
                        
                        # Always use web URL for Discord compatibility (data URLs are too long)
                        replit_domain = os.getenv('REPLIT_DOMAINS') or os.getenv('REPLIT_DEV_DOMAIN') or os.getenv('REPLIT_URL') or "584296eb-5eac-40f4-a843-52352442300a-00-1g09beampx37n.janeway.replit.dev"
                        if replit_domain:
                            # Remove any protocol and ensure https
                            if replit_domain.startswith(('http://', 'https://')):
                                domain = replit_domain.split('://', 1)[1]
                            else:
                                domain = replit_domain
                            # Use random parameter for aggressive cache busting to force Discord refresh
                            import random
                            cache_bust = f"{int(datetime.now().timestamp())}{random.randint(1000,9999)}"
                            map_url = f"https://{domain}/maps/{map_filename}?v={cache_bust}"
                            embed.set_image(url=map_url)
                            logger.info(f"✅ Generated world map for {city['name']} ({'day' if is_daytime else 'night'}) at {map_url}")
                        else:
                            # Only use data URL for very small images (under 50KB to stay under Discord URL limit)
                            if len(map_data) < 50000:
                                embed.set_image(url=data_url)
                                logger.info(f"✅ Generated world map for {city['name']} ({'day' if is_daytime else 'night'}) using small data URL ({len(map_data)} bytes)")
                            else:
                                logger.warning(f"❌ World map too large ({len(map_data)} bytes) and no domain available")
                    else:
                        logger.warning(f"❌ Failed to generate world map for {city['name']}")
                except Exception as e:
                    logger.error(f"❌ Error generating world map: {e}")
            else:
                logger.info(f"✅ City embed created for {city['name']} (no world map generator)")

            # Footer without Unix timestamp
            city_number = self.current_city_index + 1
            utc_now = datetime.now(timezone.utc)
            utc_time = utc_now.strftime("%H:%M")
            embed.set_footer(text=f"{city['flag_emoji']} City {city_number} of {len(self.cities)} • Last updated: {utc_time} UTC")

            # Create the dropdown view
            view = CommunityInterestView()

            # Load message ID from database if not loaded
            if self.main_message_id is None:
                await self.load_message_id()

            # Try to edit existing message, or create new one if not found
            if self.main_message_id:
                try:
                    # Try to get and edit existing message
                    message = await channel.fetch_message(self.main_message_id)
                    await message.edit(embed=embed, view=view)
                    logger.info(f"✅ Updated city embed for {city['name']} (Message ID: {self.main_message_id})")
                    return
                except discord.NotFound:
                    logger.warning(f"Message {self.main_message_id} not found - creating new embed")
                    # Clear the invalid message ID
                    self.main_message_id = None
                    await self.store_message_id(None)
                except Exception as e:
                    logger.error(f"Failed to edit existing message: {e}")
                    # Clear the invalid message ID on error
                    self.main_message_id = None
                    await self.store_message_id(None)
            
            # Create new message if no valid message ID exists
            if not self.main_message_id:
                try:
                    message = await channel.send(embed=embed, view=view)
                    self.main_message_id = message.id
                    await self.store_message_id(self.main_message_id)
                    logger.info(f"✅ Created new city embed for {city['name']} (Message ID: {self.main_message_id})")
                    return
                except Exception as e:
                    logger.error(f"Failed to create new message: {e}")
                    return

        except Exception as e:
            logger.error(f"Error updating main embed: {e}")

    async def load_message_id(self):
        """Load stored message ID from database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                SELECT message_id, current_city_index FROM city_monitor_status
                WHERE guild_id = %s AND channel_id = %s
            """, (self.guild_id, self.channel_id))

            result = cur.fetchone()
            if result:
                self.main_message_id = result[0]
                self.current_city_index = result[1]
                logger.info(f"📋 Loaded message ID: {self.main_message_id}, city index: {self.current_city_index}")

            conn.close()

        except Exception as e:
            logger.error(f"Database load error: {e}")

    async def store_message_id(self, message_id):
        """Store message ID in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            # Insert or update the record
            cur.execute("""
                INSERT INTO city_monitor_status (guild_id, channel_id, message_id, current_city_index, last_rotation, last_update)
                VALUES (%s, %s, %s, %s, NOW(), NOW())
                ON CONFLICT (guild_id, channel_id)
                DO UPDATE SET 
                    message_id = EXCLUDED.message_id,
                    last_update = NOW()
            """, (self.guild_id, self.channel_id, message_id, self.current_city_index))

            conn.commit()
            conn.close()
            logger.info(f"✅ Stored message ID {message_id} in database")

        except Exception as e:
            logger.error(f"Database store error: {e}")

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
            logger.error(f"Database update error: {e}")

    async def send_city_rotation_notification(self, old_city_info, new_city_info):
        """Send city rotation notification to lifecycle channels"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return

            # Find lifecycle channel (council-decrees)
            lifecycle_channel = None
            for channel in guild.text_channels:
                if 'council-decrees' in channel.name.lower():
                    lifecycle_channel = channel
                    break

            if not lifecycle_channel:
                logger.warning("No lifecycle channel found for city rotation notification")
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
                value=f"**Previous:** {old_city_info['flag_emoji']} {old_city_info['name']}\n**Current:** {new_city_info['flag_emoji']} {new_city_info['name']}",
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

            await lifecycle_channel.send(embed=embed)
            logger.info(f"✅ Sent city rotation notification: {old_city_info['name']} → {new_city_info['name']}")

        except Exception as e:
            logger.error(f"Error sending city rotation notification: {e}")

    async def load_custom_emojis(self):
        """Load custom daytime and nighttime emojis from the server"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if guild:
                for emoji in guild.emojis:
                    if emoji.name == "daytime":
                        self.daytime_emoji = str(emoji)
                        logger.info(f"📅 Loaded daytime emoji: {self.daytime_emoji}")
                    elif emoji.name == "nighttime":
                        self.nighttime_emoji = str(emoji)
                        logger.info(f"🌙 Loaded nighttime emoji: {self.nighttime_emoji}")
        except Exception as e:
            logger.error(f"Error loading custom emojis: {e}")

    async def rotate_city(self):
        """Rotate to next city"""
        old_city = self.cities[self.current_city_index]['name']
        old_city_info = self.cities[self.current_city_index]
        old_index = self.current_city_index
        
        # Force rotation to next city
        self.current_city_index = (self.current_city_index + 1) % len(self.cities)
        new_city = self.cities[self.current_city_index]['name']
        new_city_info = self.cities[self.current_city_index]

        logger.info(f"🔄 ROTATING: {old_city} (index {old_index}) → {new_city} (index {self.current_city_index})")
        
        # Update database status first to persist the new city
        await self.update_database_status()
        
        # Update the embed with new city
        await self.update_main_embed()
        
        # Send rotation notification
        await self.send_city_rotation_notification(old_city_info, new_city_info)
        
        logger.info(f"✅ City rotation completed: {old_city} → {new_city}")

    async def start_monitoring(self):
        """Start the city rotation monitoring with weather updates"""
        logger.info("🌍 Starting Main City Monitor (update only, no new embeds)")

        # Load message ID from database - don't force old ID
        await self.load_message_id()

        # Initial embed update
        await self.update_main_embed()

        # Get last rotation time from database or force rotation on first run
        last_rotation_time = await self.get_last_rotation_time()
        
        # If no database record or very old, force rotation soon
        if last_rotation_time is None:
            last_rotation_time = datetime.now(timezone.utc) - timedelta(seconds=self.rotation_interval - 30)
            logger.info("🔄 No rotation history found - will rotate in 30 seconds")

        while True:
            try:
                current_time = datetime.now(timezone.utc)
                time_since_rotation = (current_time - last_rotation_time).total_seconds()

                logger.info(f"🕐 Time since last rotation: {time_since_rotation:.0f}s (rotation interval: {self.rotation_interval}s)")

                # Check if it's time to rotate city (every 4 minutes = 240 seconds)
                if time_since_rotation >= self.rotation_interval:
                    logger.info(f"🔄 Time to rotate! ({time_since_rotation:.0f}s >= {self.rotation_interval}s)")
                    await self.rotate_city()
                    last_rotation_time = current_time
                    # Update database with new rotation time
                    await self.update_rotation_time(last_rotation_time)
                else:
                    # Just update weather/time data without rotating
                    logger.info(f"📊 Updating data only (next rotation in {self.rotation_interval - time_since_rotation:.0f}s)")
                    await self.update_main_embed()

                # Sleep for 2 minutes before next update
                await asyncio.sleep(self.update_interval)

            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

    async def get_last_rotation_time(self):
        """Get the last rotation time from database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                SELECT last_rotation FROM city_monitor_status
                WHERE guild_id = %s AND channel_id = %s
            """, (self.guild_id, self.channel_id))

            result = cur.fetchone()
            conn.close()

            if result and result[0]:
                last_rotation = result[0]
                # Ensure timezone awareness
                if last_rotation.tzinfo is None:
                    last_rotation = last_rotation.replace(tzinfo=timezone.utc)
                logger.info(f"📅 Retrieved last rotation time from database: {last_rotation}")
                return last_rotation
            else:
                logger.info("📅 No rotation time found in database")
                return None

        except Exception as e:
            logger.error(f"❌ Database read error for rotation time: {e}")
            return None

    async def update_rotation_time(self, rotation_time):
        """Update the last rotation time in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                UPDATE city_monitor_status
                SET last_rotation = %s
                WHERE guild_id = %s AND channel_id = %s
            """, (rotation_time, self.guild_id, self.channel_id))

            conn.commit()
            conn.close()
            logger.info(f"✅ Updated rotation time in database: {rotation_time}")

        except Exception as e:
            logger.error(f"❌ Database write error for rotation time: {e}")

    async def store_message_id(self, message_id: int):
        """Store message ID in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            # Initialize with current time for last_rotation
            current_time = datetime.now(timezone.utc)

            cur.execute("""
                INSERT INTO city_monitor_status (guild_id, channel_id, message_id, current_city_index, last_rotation)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (guild_id, channel_id) DO UPDATE SET
                    message_id = EXCLUDED.message_id,
                    current_city_index = EXCLUDED.current_city_index,
                    last_update = NOW(),
                    last_rotation = COALESCE(city_monitor_status.last_rotation, EXCLUDED.last_rotation)
            """, (self.guild_id, self.channel_id, message_id, self.current_city_index, current_time))

            conn.commit()
            conn.close()
            logger.info(f"✅ Stored message ID {message_id} in database")

        except Exception as e:
            logger.error(f"❌ Database write error: {e}")

async def run_main_city_monitor():
    """Run the main city monitor"""
    logger.info("🚀 Starting Main City Monitor...")

    try:
        # Set up Discord intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True

        bot = discord.Client(intents=intents)

        @bot.event
        async def on_ready():
            logger.info(f"🌍 Main City Monitor connected as {bot.user}")

            try:
                # Log successful startup
                await log_workflow_start("City Monitor System", {
                    "Bot User": str(bot.user),
                    "Status": "Connected successfully"
                })

                # Initialize monitor
                monitor = MainCityMonitor(bot)

                # Load custom emojis and database info
                await monitor.load_custom_emojis()
                await monitor.load_message_id()

                # Start monitoring loop
                await monitor.start_monitoring()
            except Exception as e:
                logger.error(f"❌ City Monitor startup error: {e}")
                await log_workflow_crash("City Monitor System", e, "Startup failure")

        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN or DISCORD_BOT_TOKEN not found")

    except Exception as e:
        logger.error(f"Main city monitor error: {e}")

if __name__ == "__main__":
    asyncio.run(run_main_city_monitor())