#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
from datetime import datetime, timezone
import aiohttp
import psycopg2
import io
from PIL import Image, ImageDraw, ImageFont
import random
import math
from typing import List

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
        self.weather_api_key = os.getenv('WEATHER_API_KEY') or os.getenv('OPENWEATHER_API_KEY')
        self.database_url = os.getenv('DATABASE_URL')
        self.current_city_index = 18  # Start with Seoul (index 18)
        self.rotation_interval = 120  # 2 minutes
        self.update_interval = 120    # 2 minutes for weather/time updates
        self.main_message_id = None  # Will be loaded from database
        self.guild_id = 872042429472178208
        self.channel_id = 1373451738379583529
        self.last_update = datetime.now(timezone.utc)
        self.daytime_emoji = "🌅"  # Default fallback
        self.nighttime_emoji = "🌙"  # Default fallback
        
        # Animation settings for GIF creation
        self.animation_frames = 30  # More frames for smoother animation
        self.animation_duration = 80   # Faster frame rate for more dynamic feel
        self.animation_cache = {}  # Cache for generated animations
        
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
            
            await self.create_session()
            if self.session:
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
                
                # Enhanced strategic city locations with realistic positioning
                city_positions = [
                    (int(width * 0.15), int(height * 0.35)),  # North America
                    (int(width * 0.15), int(height * 0.65)),  # South America  
                    (int(width * 0.52), int(height * 0.28)),  # Europe
                    (int(width * 0.55), int(height * 0.55)),  # Africa
                    (int(width * 0.75), int(height * 0.25)),  # Asia
                    (int(width * 0.82), int(height * 0.75)),  # Australia
                    (int(width * 0.68), int(height * 0.40)),  # Middle East
                    (int(width * 0.45), int(height * 0.15)),  # Russia/Arctic
                ]
                
                for pos_idx, (dot_x, dot_y) in enumerate(city_positions):
                    # Each dot pulses and fades at different phases for wave effect
                    dot_phase = (progress + pos_idx * 0.15) % 1.0
                    
                    # Advanced pulsing with multiple color stages
                    if dot_phase <= 0.3:  # Bright pulse phase
                        pulse_progress = dot_phase / 0.3
                        # Bright yellow to orange pulse
                        red = int(255 * (1 + 0.2 * math.sin(pulse_progress * math.pi * 4)))
                        green = int(255 * (0.8 + 0.2 * math.sin(pulse_progress * math.pi * 4)))
                        blue = int(30 * pulse_progress)
                        alpha = int(255 * (0.9 + 0.1 * math.sin(pulse_progress * math.pi * 2)))
                        dot_radius = int(12 + 4 * math.sin(pulse_progress * math.pi * 3))
                    elif dot_phase <= 0.7:  # Fade to amber phase  
                        fade_progress = (dot_phase - 0.3) / 0.4
                        red = int(255 * (1 - fade_progress * 0.4))
                        green = int(200 * (1 - fade_progress * 0.3))
                        blue = int(0 + fade_progress * 40)
                        alpha = int(255 * (1 - fade_progress * 0.6))
                        dot_radius = int(10 + 2 * (1 - fade_progress))
                    else:  # Dark grey dormant phase
                        dormant_progress = (dot_phase - 0.7) / 0.3
                        red = green = blue = int(64 + 20 * (1 - dormant_progress))
                        alpha = int(120 * (1 - dormant_progress * 0.5))
                        dot_radius = 8
                    
                    # Ensure values are within valid range
                    red = max(0, min(255, red))
                    green = max(0, min(255, green))
                    blue = max(0, min(255, blue))
                    alpha = max(0, min(255, alpha))
                    
                    dot_color = (red, green, blue, alpha)
                    
                    # Draw outer glow effect for brighter phases
                    if dot_phase <= 0.5:
                        glow_radius = dot_radius + 6
                        glow_alpha = int(alpha * 0.3)
                        glow_color = (red, green, blue, glow_alpha)
                        draw.ellipse([
                            dot_x - glow_radius, dot_y - glow_radius,
                            dot_x + glow_radius, dot_y + glow_radius
                        ], fill=glow_color)
                    
                    # Draw main dot
                    draw.ellipse([
                        dot_x - dot_radius, dot_y - dot_radius,
                        dot_x + dot_radius, dot_y + dot_radius
                    ], fill=dot_color)
                
                # Enhanced particle system with multiple types and behaviors
                total_particles = 25
                
                # Data stream particles (connection lines between cities)
                for stream_idx in range(8):
                    stream_progress = (progress + stream_idx * 0.2) % 1.0
                    
                    # Connect major city positions with data streams
                    start_pos = city_positions[stream_idx % len(city_positions)]
                    end_pos = city_positions[(stream_idx + 1) % len(city_positions)]
                    
                    # Interpolate along connection line
                    stream_x = int(start_pos[0] + (end_pos[0] - start_pos[0]) * stream_progress)
                    stream_y = int(start_pos[1] + (end_pos[1] - start_pos[1]) * stream_progress)
                    
                    # Stream particle properties
                    stream_alpha = int(180 * (1 - stream_progress) * (0.5 + 0.5 * math.sin(stream_progress * math.pi * 3)))
                    
                    if stream_alpha > 30:
                        stream_color = (0, 255, 200, stream_alpha)  # Cyan data streams
                        stream_size = 3
                        
                        # Draw stream particle with motion blur effect
                        for trail_offset in range(3):
                            trail_alpha = int(stream_alpha * (0.3 - trail_offset * 0.1))
                            if trail_alpha > 0:
                                trail_x = int(stream_x - (end_pos[0] - start_pos[0]) * 0.02 * trail_offset)
                                trail_y = int(stream_y - (end_pos[1] - start_pos[1]) * 0.02 * trail_offset)
                                trail_color = (0, 255, 200, trail_alpha)
                                
                                draw.ellipse([
                                    trail_x - stream_size, trail_y - stream_size,
                                    trail_x + stream_size, trail_y + stream_size
                                ], fill=trail_color)
                
                # Floating ambient particles
                for particle_idx in range(total_particles - 8):
                    particle_progress = (progress + particle_idx * 0.08) % 1.0
                    
                    # Orbital movement around invisible centers
                    orbit_center_x = width * 0.3 + (particle_idx * 67) % int(width * 0.4)
                    orbit_center_y = height * 0.3 + (particle_idx * 149) % int(height * 0.4)
                    orbit_radius = 40 + (particle_idx * 23) % 60
                    
                    # Orbital position with some chaos
                    angle = particle_progress * 2 * math.pi + particle_idx * 0.5
                    chaos_factor = 0.3 * math.sin(particle_progress * math.pi * 4)
                    
                    particle_x = int(orbit_center_x + orbit_radius * math.cos(angle) * (1 + chaos_factor))
                    particle_y = int(orbit_center_y + orbit_radius * math.sin(angle) * (1 + chaos_factor))
                    
                    # Keep particles in bounds with wrapping
                    particle_x = max(10, min(width - 10, particle_x))
                    particle_y = max(10, min(height - 10, particle_y))
                    
                    # Particle lifecycle with pulsing
                    base_alpha = 120 * (1 - particle_progress) 
                    pulse_alpha = base_alpha * (0.7 + 0.3 * math.sin(particle_progress * math.pi * 6))
                    particle_alpha = int(max(0, min(255, pulse_alpha)))
                    
                    if particle_alpha > 15:
                        # Different particle types
                        if particle_idx % 3 == 0:
                            particle_color = (255, 255, 150, particle_alpha)  # Warm yellow
                            particle_size = 2
                        elif particle_idx % 3 == 1: 
                            particle_color = (150, 255, 255, particle_alpha)  # Cool cyan
                            particle_size = 1
                        else:
                            particle_color = (255, 200, 100, particle_alpha)  # Orange
                            particle_size = 2
                            
                        draw.ellipse([
                            particle_x - particle_size, particle_y - particle_size,
                            particle_x + particle_size, particle_y + particle_size
                        ], fill=particle_color)
                
                # Add subtle grid overlay effect
                grid_alpha = int(40 * (0.5 + 0.5 * math.sin(progress * math.pi * 2)))
                if grid_alpha > 20:
                    grid_color = (100, 200, 255, grid_alpha)
                    
                    # Vertical grid lines
                    for x in range(int(width * 0.2), int(width * 0.8), 80):
                        draw.line([x, int(height * 0.1), x, int(height * 0.9)], 
                                 fill=grid_color, width=1)
                    
                    # Horizontal grid lines  
                    for y in range(int(height * 0.2), int(height * 0.8), 60):
                        draw.line([int(width * 0.1), y, int(width * 0.9), y], 
                                 fill=grid_color, width=1)
                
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
                import pytz
                tz = pytz.timezone(city['timezone'])
                local_time = datetime.now(tz)
                time_str = local_time.strftime("%I:%M %p")
                date_str = local_time.strftime("%A, %B %d")
                hour = local_time.hour
            except Exception as e:
                logger.error(f"Time calculation error: {e}")
                time_str = "Unknown"
                date_str = "Unknown Date"
                hour = 12
            
            # Get weather data
            weather_data = await self.fetch_weather_data(city)
            if weather_data:
                temp = weather_data['temp']
                desc = weather_data['description']
                humidity = weather_data['humidity']
            else:
                # Realistic fallback data based on city and season
                temp = 15 if city['name'] == 'São Paulo' else 20
                desc = "Broken Clouds"
                humidity = 93 if city['name'] == 'São Paulo' else 65
            
            # Create embed exactly like the image
            embed = discord.Embed(
                title=f"{city['flag_emoji']} {city['name']}",
                color=0x2f3136,  # Dark Discord color
                timestamp=datetime.now(timezone.utc)
            )
            
            # Left column with all the info  
            time_emoji = self.get_day_period(hour)
            embed.add_field(
                name=f"{time_emoji} Local Time",
                value=f"**{time_str}**\n{date_str}",
                inline=True
            )
            
            embed.add_field(
                name="☀️ Weather", 
                value=f"**{temp}°C • {desc}**\n💧 **{humidity}%**",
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
            
            # Create and use animated world map GIF
            animated_gif_data = await self.create_animated_world_gif(city['name'])
            gif_file = None
            
            if animated_gif_data and len(animated_gif_data) > 0:
                # Create Discord file for animated GIF
                gif_file = discord.File(io.BytesIO(animated_gif_data), filename=f"world_animation_{city['name']}.gif")
                embed.set_image(url=f"attachment://world_animation_{city['name']}.gif")
                logger.info(f"✅ Set animated world GIF as main banner for {city['name']}")
            else:
                # Fallback to static image if animation creation fails
                embed.set_image(url="https://i.ibb.co/KxrZHgV9/0worldmap.jpg")
                logger.warning("⚠️ Failed to create animated GIF, using static fallback image")
            
            # Footer exactly like the image
            city_number = self.current_city_index + 1
            utc_time = datetime.now(timezone.utc).strftime("%H:%M")
            embed.set_footer(text=f"{city['flag_emoji']} City {city_number} of {len(self.cities)} • Last updated: {utc_time} UTC")
            
            # Create the dropdown view
            view = CommunityInterestView()
            
            # Load message ID from database if not loaded
            if self.main_message_id is None:
                await self.load_message_id()
            
            # Try to update existing message
            if self.main_message_id:
                try:
                    message = await channel.fetch_message(self.main_message_id)
                    # Update message with or without file attachment
                    if gif_file:
                        await message.edit(embed=embed, view=view, attachments=[gif_file])
                    else:
                        await message.edit(embed=embed, view=view)
                    logger.info(f"✅ Updated city embed to {city['name']}")
                    await self.update_database_status()
                    return
                except discord.NotFound:
                    logger.warning("Stored message not found")
                    self.main_message_id = None
            
            # Only create new message if absolutely necessary (no existing message)
            logger.warning("No existing city monitor message found - city monitor will only update existing messages")
            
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
                value=f"**Interval:** Every 2 minutes\n**Next City:** {self.cities[(self.current_city_index + 1) % len(self.cities)]['name']}",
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
        self.current_city_index = (self.current_city_index + 1) % len(self.cities)
        new_city = self.cities[self.current_city_index]['name']
        new_city_info = self.cities[self.current_city_index]
        
        logger.info(f"🔄 Rotating: {old_city} → {new_city}")
        await self.update_main_embed()
        await self.send_city_rotation_notification(old_city_info, new_city_info)
    
    async def start_monitoring(self):
        """Start the city rotation monitoring"""
        logger.info("🌍 Starting Main City Monitor (update only, no new embeds)")
        
        while True:
            try:
                await self.rotate_city()
                await asyncio.sleep(self.rotation_interval)
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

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
            
            # Initialize monitor
            monitor = MainCityMonitor(bot)
            
            # Load custom emojis and database info
            await monitor.load_custom_emojis()
            await monitor.load_message_id()
            
            # Start monitoring loop
            await monitor.start_monitoring()
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")
            
    except Exception as e:
        logger.error(f"Main city monitor error: {e}")

if __name__ == "__main__":
    asyncio.run(run_main_city_monitor())