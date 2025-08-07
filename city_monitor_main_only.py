#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
from datetime import datetime, timezone
import aiohttp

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

class MainCityMonitor:
    """City monitor that ONLY updates the main embed - no new embeds"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.weather_api_key = os.getenv('WEATHER_API_KEY') or os.getenv('OPENWEATHER_API_KEY')
        self.current_city_index = 18  # Start with Seoul (index 18)
        self.rotation_interval = 240  # 4 minutes
        self.update_interval = 120    # 2 minutes for weather/time updates
        self.main_message_id = 1402872920702844988
        self.guild_id = 872042429472178208
        self.channel_id = 1373451738379583529
        self.last_update = datetime.now(timezone.utc)
        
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
    
    def get_time_emoji(self, hour):
        """Get appropriate time emoji based on hour"""
        if 6 <= hour < 12:
            return "🌅"  # Morning
        elif 12 <= hour < 18:
            return "☀️"  # Afternoon
        elif 18 <= hour < 22:
            return "🌇"  # Evening
        else:
            return "🌙"  # Night
    
    async def update_main_embed(self):
        """Update ONLY the main city monitor embed"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                logger.error("Guild not found")
                return
                
            channel = guild.get_channel(self.channel_id)
            if not channel:
                logger.error("Channel not found")
                return
                
            # Fetch the main message
            message = await channel.fetch_message(self.main_message_id)
            
            # Get current city
            city = self.cities[self.current_city_index]
            
            # Create updated embed (original format)
            embed = discord.Embed(
                title=f"{city['flag_emoji']} **{city['name']}**",
                description="Are you interested in joining our Star Citizen community? Select an option below to let us know your level of interest.",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="📍 Current City",
                value=f"{city['name']}, {city['country_code']}",
                inline=True
            )
            
            embed.add_field(
                name="🌏 Global Network",
                value="21 Cities Worldwide",
                inline=True
            )
            
            embed.add_field(
                name="⏰ Local Time",
                value=f"<t:{int(datetime.now(timezone.utc).timestamp())}:F>",
                inline=True
            )
            
            embed.add_field(
                name="🚀 Organization",
                value="**CARTEL** - Elite Star Citizen Organization",
                inline=False
            )
            
            embed.add_field(
                name="🎯 What We Offer",
                value="• Premium Discord Nitro for new members\n• Elite Star Citizen operations\n• Global community network\n• Professional crew management",
                inline=False
            )
            
            embed.set_footer(text="City Monitor • Rotates every 10 minutes • Select your interest below")
            
            # Create the dropdown view
            view = CommunityInterestView()
            
            # Update the message (NOT create new)
            await message.edit(embed=embed, view=view)
            logger.info(f"✅ Updated main embed to {city['name']}")
            
        except Exception as e:
            logger.error(f"Error updating main embed: {e}")
    
    async def rotate_city(self):
        """Rotate to next city"""
        old_city = self.cities[self.current_city_index]['name']
        self.current_city_index = (self.current_city_index + 1) % len(self.cities)
        new_city = self.cities[self.current_city_index]['name']
        
        logger.info(f"🔄 Rotating: {old_city} → {new_city}")
        await self.update_main_embed()
    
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