#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
import psycopg2
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import aiohttp

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CityMonitorSystem:
    """Complete city monitoring system with rotation, updates, and dropdown"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.weather_api_key = os.getenv('WEATHER_API_KEY') or os.getenv('OPENWEATHER_API_KEY')
        self.database_url = os.getenv('DATABASE_URL')
        self.current_city_index = 0
        self.rotation_interval = 600  # 10 minutes
        self.update_interval = 120    # 2 minutes
        self.last_rotation = datetime.now(timezone.utc)
        self.last_update = datetime.now(timezone.utc)
        self.message_id = None
        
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
        
        self.guild_id = 872042429472178208  # CARTEL guild
        self.channel_id = 1373451738379583529  # flight channel - per user request
    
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
            logger.error(f"Weather fetch error: {e}")
        
        return None
    
    async def create_city_embed(self, city: dict, weather_data: dict = None):
        """Create city information embed with real data"""
        # Get current time in city timezone
        city_tz = ZoneInfo(city['timezone'])
        current_time = datetime.now(city_tz)
        
        # Determine day/night  
        hour = current_time.hour
        is_day = 6 <= hour < 18
        time_emoji = "<:daytime:1396940729879756850>" if is_day else "<:nighttime:1396940719658369104>"
        
        # Real weather info from API
        if weather_data:
            temp = int(weather_data.get('main', {}).get('temp', 20))
            desc = weather_data.get('weather', [{}])[0].get('description', 'Clear').title()
            humidity = weather_data.get('main', {}).get('humidity', 50)
        else:
            # If weather API fails, show as unavailable
            temp = "N/A"
            desc = "Data Unavailable"
            humidity = "N/A"
        
        # Create embed with proper format
        embed = discord.Embed(
            title=f"{city['flag_emoji']} **{city['name']}**",
            color=0xFFD700 if is_day else 0x4F5D6B
        )
        
        # Add server icon as thumbnail and banner as image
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
            value=f"☀️ **Weather**\n**{temp}°C • {desc}**\n💧 **{humidity}%**" if weather_data else f"☀️ **Weather**\n**{temp} • {desc}**\n💧 **{humidity}**",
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
        embed.set_footer(text=f"{city['flag_emoji']} City {city_number} of {total_cities} • Last updated: {utc_now.strftime('%H:%M UTC')}")
        
        return embed
    
    async def get_stored_message_id(self):
        """Get stored message ID from database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT message_id, current_city_index FROM city_monitor_status 
                WHERE guild_id = %s AND channel_id = %s
            """, (self.guild_id, self.channel_id))
            
            result = cur.fetchone()
            conn.close()
            
            if result:
                self.message_id = result[0]
                self.current_city_index = result[1] or 0
                return result[0]
            
        except Exception as e:
            logger.error(f"Error getting stored message ID: {e}")
        
        return None
    
    async def store_message_id(self, message_id: int):
        """Store message ID in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO city_monitor_status (guild_id, channel_id, message_id, current_city_index)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (guild_id, channel_id) 
                DO UPDATE SET message_id = %s, current_city_index = %s
            """, (self.guild_id, self.channel_id, message_id, self.current_city_index, message_id, self.current_city_index))
            
            conn.commit()
            conn.close()
            self.message_id = message_id
            
        except Exception as e:
            logger.error(f"Error storing message ID: {e}")
    
    async def update_city_index(self):
        """Update current city index in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                UPDATE city_monitor_status 
                SET current_city_index = %s, last_rotation = NOW()
                WHERE guild_id = %s AND channel_id = %s
            """, (self.current_city_index, self.guild_id, self.channel_id))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating city index: {e}")
    
    async def should_rotate_city(self):
        """Check if it's time to rotate to next city"""
        now = datetime.now(timezone.utc)
        return (now - self.last_rotation).total_seconds() >= self.rotation_interval
    
    async def should_update_info(self):
        """Check if it's time to update city information"""
        now = datetime.now(timezone.utc)
        return (now - self.last_update).total_seconds() >= self.update_interval
    
    async def rotate_to_next_city(self):
        """Rotate to next city"""
        self.current_city_index = (self.current_city_index + 1) % len(self.cities)
        self.last_rotation = datetime.now(timezone.utc)
        await self.update_city_index()
        logger.info(f"Rotated to city {self.current_city_index + 1}: {self.cities[self.current_city_index]['name']}")
    
    async def update_city_monitor(self):
        """Update the city monitor message"""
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
            current_city = self.cities[self.current_city_index]
            
            # Fetch real weather data
            weather_data = await self.fetch_weather_data(current_city)
            
            # Create embed with real data
            embed = await self.create_city_embed(current_city, weather_data)
            
            # Create view with dropdown
            view = CommunityInterestView()
            
            # Get stored message ID
            stored_message_id = await self.get_stored_message_id()
            
            if stored_message_id:
                try:
                    message = await channel.fetch_message(stored_message_id)
                    # Check if we can edit this message (i.e., we authored it)
                    if message.author.id == self.bot.user.id:
                        await message.edit(embed=embed, view=view)
                        logger.info(f"Updated city monitor message for {current_city['name']}")
                    else:
                        # We can't edit this message, create a new one and delete the old one if possible
                        try:
                            await message.delete()
                        except discord.Forbidden:
                            pass  # Can't delete, just continue
                        message = await channel.send(embed=embed, view=view)
                        await self.store_message_id(message.id)
                        logger.info(f"Created new city monitor message for {current_city['name']} (replaced old message)")
                except (discord.NotFound, discord.Forbidden):
                    # Message doesn't exist or can't access it, create new one
                    message = await channel.send(embed=embed, view=view)
                    await self.store_message_id(message.id)
                    logger.info(f"Created new city monitor message for {current_city['name']}")
            else:
                # Create new message
                message = await channel.send(embed=embed, view=view)
                await self.store_message_id(message.id)
                logger.info(f"Created initial city monitor message for {current_city['name']}")
            
            self.last_update = datetime.now(timezone.utc)
            
        except Exception as e:
            logger.error(f"Error updating city monitor: {e}")
    
    async def start_monitoring(self):
        """Start the city monitoring loop"""
        # Setup database table
        await self.setup_database()
        
        # Initial update
        await self.update_city_monitor()
        
        while True:
            try:
                # Check if we need to rotate city (every 10 minutes)
                if await self.should_rotate_city():
                    await self.rotate_to_next_city()
                    await self.update_city_monitor()
                
                # Check if we need to update info (every 2 minutes)
                elif await self.should_update_info():
                    await self.update_city_monitor()
                
                # Check every 30 seconds
                await asyncio.sleep(30)
                
            except Exception as e:
                logger.error(f"Error in city monitoring loop: {e}")
                await asyncio.sleep(60)
    
    async def setup_database(self):
        """Setup database tables"""
        try:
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
            logger.info("Database setup complete")
            
        except Exception as e:
            logger.error(f"Database setup error: {e}")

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
                label="📧 Send me more info",
                description="Get information about our organization",
                value="more_info",
                emoji="📧"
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
                    title="🌟 Welcome to CARTEL!",
                    description="Thank you for your interest in joining our Star Citizen organization!",
                    color=0x00ff41
                )
                embed.add_field(
                    name="📋 Next Steps",
                    value="• Visit our website: https://joincartel.org/\n"
                          "• Check our recruitment requirements\n"
                          "• Apply through our official channels",
                    inline=False
                )
                embed.add_field(
                    name="📞 Contact Information",
                    value="Email: wealth@joincartel.org\n"
                          "Discord: Use the ticket system for direct contact",
                    inline=False
                )
                
            elif selected_value == "more_info":
                embed = discord.Embed(
                    title="📧 CARTEL Information Package",
                    description="Learn more about our organization and activities",
                    color=0x3498db
                )
                embed.add_field(
                    name="🎯 What We Do",
                    value="• Elite Star Citizen organization\n"
                          "• Military-grade operations\n"
                          "• Advanced trading networks\n"
                          "• Professional crew management",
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
                    title="👋 Thanks for Visiting!",
                    description="Feel free to explore our community anytime",
                    color=0x95a5a6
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

async def main():
    """Main function to run the city monitor system"""
    intents = discord.Intents.default()
    intents.message_content = True
    
    bot = discord.Client(intents=intents)
    city_monitor = CityMonitorSystem(bot)
    
    @bot.event
    async def on_ready():
        logger.info(f"City Monitor System connected as {bot.user}")
        await city_monitor.start_monitoring()
    
    discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not discord_token:
        logger.error("No Discord token found")
        return
    await bot.start(discord_token)

if __name__ == "__main__":
    asyncio.run(main())