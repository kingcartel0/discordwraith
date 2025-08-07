
#!/usr/bin/env python3
"""
Send city monitor to channel 1373451738379583529 with dropdown menu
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

class CityMonitoringView(discord.ui.View):
    """View with dropdown for community interest"""
    
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(CommunityInterestSelect())

class CommunityInterestSelect(discord.ui.Select):
    """Dropdown for community interest on city embeds"""
    
    def __init__(self):
        options = [
            discord.SelectOption(
                label="✅ Yes, I'm interested in joining!",
                description="Join our exclusive Star Citizen community",
                value="interested",
                emoji="✅"
            ),
            discord.SelectOption(
                label="👀 Just browsing for now",
                description="No immediate interest",
                value="browsing",
                emoji="👀"
            ),
            discord.SelectOption(
                label="🏆 Already a member",
                description="I'm already part of CARTEL",
                value="member",
                emoji="🏆"
            ),
            discord.SelectOption(
                label="📧 Send me more info",
                description="Get information about our organization",
                value="more_info",
                emoji="📧"
            )
        ]
        
        super().__init__(
            placeholder="Are you interested in joining CARTEL?",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="persistent_interest_select"
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Handle dropdown selection"""
        try:
            selected_value = self.values[0]
            
            if selected_value == "interested":
                embed = discord.Embed(
                    title="✅ Welcome to CARTEL!",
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
                
            elif selected_value == "member":
                embed = discord.Embed(
                    title="🏆 Welcome Back, Member!",
                    description="Great to see an existing CARTEL member here",
                    color=0xf39c12
                )
                embed.add_field(
                    name="🎮 Member Resources",
                    value="• Access member-only channels\n"
                          "• Join operations and events\n"
                          "• Use the ticket system for support\n"
                          "• Check announcements regularly",
                    inline=False
                )
                
            else:  # browsing
                embed = discord.Embed(
                    title="👀 Thanks for Visiting!",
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

class CityMonitorSender:
    """Send city monitor with minimalist design"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.weather_api_key = os.getenv('WEATHER_API_KEY') or os.getenv('OPENWEATHER_API_KEY')
        self.current_city_index = 0
        self.guild_id = 872042429472178208
        self.channel_id = 1373451738379583529
        
        # 21 cities with complete data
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
    
    async def create_city_embed(self):
        """Create minimalist city embed with custom icons"""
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
        
        # Minimalist embed design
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
        
        # Time field with custom emoji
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
        embed.set_footer(text=f"{city['flag_emoji']} City {city_number} of {total_cities} • Live updates • {utc_now.strftime('%H:%M UTC')}")
        
        return embed
    
    async def send_city_monitor(self):
        """Send the city monitor to the channel"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                logger.error("Guild not found")
                return
                
            channel = guild.get_channel(self.channel_id)
            if not channel:
                logger.error("Channel not found")
                return
            
            # Create city embed
            embed = await self.create_city_embed()
            
            # Create view with dropdown
            view = CityMonitoringView()
            
            # Send message
            message = await channel.send(embed=embed, view=view)
            logger.info(f"✅ Sent city monitor for {self.cities[self.current_city_index]['name']} (Message ID: {message.id})")
            
            if self.session and not self.session.closed:
                await self.session.close()
            
        except Exception as e:
            logger.error(f"Error sending city monitor: {e}")

async def send_city_monitor_now():
    """Send the city monitor now"""
    logger.info("🌍 Sending City Monitor to Channel 1373451738379583529...")
    
    try:
        # Set up Discord intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = discord.Client(intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"🌍 City Monitor Bot connected as {bot.user}")
            
            # Initialize and send city monitor
            sender = CityMonitorSender(bot)
            await sender.send_city_monitor()
            
            # Close bot
            await bot.close()
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")
            
    except Exception as e:
        logger.error(f"City monitor sender error: {e}")

if __name__ == "__main__":
    asyncio.run(send_city_monitor_now())
