#!/usr/bin/env python3
"""
Direct force update of Discord message 1397322187169464384 with city data
"""

import asyncio
import discord
import os
import sys
import logging
from datetime import datetime, timezone

# Add the parent directory to the path
sys.path.insert(0, '.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Discord configuration
GUILD_ID = 872042429472178208
CHANNEL_ID = 1373451738379583529
MESSAGE_ID = 1397322187169464384

async def force_update_city_message():
    """Force update the city monitoring message with real data"""
    try:
        # Get bot token
        bot_token = os.getenv('DISCORD_BOT_TOKEN')
        if not bot_token:
            logger.error("No bot token found")
            return

        # Create bot client
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)

        @client.event
        async def on_ready():
            logger.info(f"Bot connected as {client.user}")
            
            try:
                # Get guild and channel
                guild = client.get_guild(GUILD_ID)
                if not guild:
                    logger.error(f"Guild {GUILD_ID} not found")
                    return
                
                channel = guild.get_channel(CHANNEL_ID)
                if not channel:
                    logger.error(f"Channel {CHANNEL_ID} not found")
                    return
                
                # Fetch the message
                message = await channel.fetch_message(MESSAGE_ID)
                logger.info(f"Found message {MESSAGE_ID}")
                
                # Import city monitor for embed creation
                from utils.postgresql_city_monitor import PostgreSQLCityMonitor
                
                # Create city monitor instance
                monitor = PostgreSQLCityMonitor(client)
                
                # Get current city data
                city = monitor.cities[monitor.current_city_index]
                logger.info(f"Current city: {city['name']}")
                
                # Fetch real weather data
                weather_data = await monitor.fetch_weather_data(city)
                airport_data = await monitor.fetch_airport_data(city)
                
                # Create embed
                embed = await monitor.create_city_embed(city, weather_data, airport_data)
                
                # Create view with buttons
                from utils.postgresql_city_monitor import CityMonitoringView
                view = CityMonitoringView()
                
                # Update message
                await message.edit(embed=embed, view=view)
                logger.info("✅ Message updated successfully!")
                
                # Force rotate to next city
                logger.info("🔄 Rotating to next city...")
                monitor.current_city_index = (monitor.current_city_index + 1) % len(monitor.cities)
                
                # Update again with new city
                new_city = monitor.cities[monitor.current_city_index]
                new_weather = await monitor.fetch_weather_data(new_city)
                new_airport = await monitor.fetch_airport_data(new_city)
                new_embed = await monitor.create_city_embed(new_city, new_weather, new_airport)
                
                await asyncio.sleep(5)  # Wait 5 seconds
                await message.edit(embed=new_embed, view=view)
                logger.info(f"✅ Rotated to {new_city['name']} successfully!")
                
            except Exception as e:
                logger.error(f"Error updating message: {e}")
                import traceback
                traceback.print_exc()
            finally:
                await client.close()

        # Start the client
        await client.start(bot_token)

    except Exception as e:
        logger.error(f"Critical error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_update_city_message())