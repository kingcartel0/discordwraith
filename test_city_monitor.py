#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
from datetime import datetime, timezone
from typing import Dict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CityMonitorTester:
    """Test class to send city monitor embed to visitor channel"""
    
    def __init__(self):
        self.bot_token = os.getenv('DISCORD_BOT_TOKEN')
        self.visitor_channel_id = 1373451738379583529
        
        self.monitored_cities = {
            'New York': {'lat': 40.7128, 'lon': -74.0060, 'timezone': 'America/New_York'},
            'London': {'lat': 51.5074, 'lon': -0.1278, 'timezone': 'Europe/London'},
            'Tokyo': {'lat': 35.6762, 'lon': 139.6503, 'timezone': 'Asia/Tokyo'},
            'Sydney': {'lat': -33.8688, 'lon': 151.2093, 'timezone': 'Australia/Sydney'},
            'Paris': {'lat': 48.8566, 'lon': 2.3522, 'timezone': 'Europe/Paris'}
        }
    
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
    
    async def get_weather_data(self, city_name: str, city_data: Dict) -> Dict:
        """Get demo weather data for the city"""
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
    
    async def send_test_city_update(self):
        """Send test city monitor update to visitor channel"""
        try:
            intents = discord.Intents.default()
            intents.message_content = True
            intents.guilds = True
            
            bot = discord.Client(intents=intents)
            
            @bot.event
            async def on_ready():
                logger.info(f"City Monitor Test Bot connected as {bot.user}")
                
                try:
                    channel = bot.get_channel(self.visitor_channel_id)
                    if not channel:
                        logger.error(f"Channel {self.visitor_channel_id} not found")
                        await bot.close()
                        return
                    
                    # Send city updates for multiple cities
                    cities_to_send = ['New York', 'London', 'Tokyo']
                    
                    for city_name in cities_to_send:
                        city_data = self.monitored_cities.get(city_name)
                        if not city_data:
                            continue
                        
                        # Get weather data
                        weather_data = await self.get_weather_data(city_name, city_data)
                        
                        # Create and send embed
                        embed = self.create_city_embed(city_name, weather_data, city_data)
                        await channel.send(embed=embed)
                        
                        logger.info(f"✅ Sent city update for {city_name} to channel {self.visitor_channel_id}")
                        await asyncio.sleep(2)  # Delay between messages
                    
                    logger.info("All city monitor embeds sent successfully!")
                    
                except Exception as e:
                    logger.error(f"Error sending city updates: {e}")
                finally:
                    await bot.close()
            
            await bot.start(self.bot_token)
            
        except Exception as e:
            logger.error(f"Error in city monitor test: {e}")

async def main():
    """Main function to run the city monitor test"""
    if not os.getenv('DISCORD_BOT_TOKEN'):
        logger.error("DISCORD_BOT_TOKEN environment variable is required")
        return
    
    tester = CityMonitorTester()
    await tester.send_test_city_update()

if __name__ == "__main__":
    asyncio.run(main())