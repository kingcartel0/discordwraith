#!/usr/bin/env python3
"""
Create a new city monitoring message and start background systems
"""

import asyncio
import discord
import os
import sys
import logging

# Add the parent directory to the path
sys.path.insert(0, '.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

GUILD_ID = 872042429472178208
CHANNEL_ID = 1373451738379583529

async def create_new_city_message():
    """Create a new city monitoring message"""
    try:
        bot_token = os.getenv('DISCORD_BOT_TOKEN')
        if not bot_token:
            logger.error("No bot token found")
            return

        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)

        @client.event
        async def on_ready():
            logger.info(f"Bot connected as {client.user}")
            
            try:
                guild = client.get_guild(GUILD_ID)
                channel = guild.get_channel(CHANNEL_ID)
                
                from utils.postgresql_city_monitor import PostgreSQLCityMonitor, CityMonitoringView
                
                # Create monitor
                monitor = PostgreSQLCityMonitor(client)
                
                # Get current city (Hong Kong for example)
                city = monitor.cities[9]  # Hong Kong
                logger.info(f"Creating message for: {city['name']}")
                
                # Get real data
                weather_data = await monitor.fetch_weather_data(city)
                airport_data = await monitor.fetch_airport_data(city)
                
                # Create embed
                embed = await monitor.create_city_embed(city, weather_data, airport_data)
                view = CityMonitoringView()
                
                # Send new message
                message = await channel.send(embed=embed, view=view)
                logger.info(f"✅ New city monitoring message created: {message.id}")
                
                # Update the message ID in the database
                import psycopg2
                database_url = os.getenv('DATABASE_URL')
                conn = psycopg2.connect(database_url)
                cur = conn.cursor()
                
                # Update or insert the message record
                cur.execute("""
                    INSERT INTO city_monitoring_messages (guild_id, channel_id, message_id)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (guild_id, channel_id) 
                    DO UPDATE SET message_id = EXCLUDED.message_id, last_updated = CURRENT_TIMESTAMP
                """, (GUILD_ID, CHANNEL_ID, message.id))
                
                conn.commit()
                cur.close()
                conn.close()
                
                logger.info(f"✅ Message ID {message.id} saved to database")
                
                # Test rotation
                await asyncio.sleep(3)
                logger.info("🔄 Testing city rotation...")
                
                new_city = monitor.cities[10]  # Mumbai
                new_weather = await monitor.fetch_weather_data(new_city)
                new_airport = await monitor.fetch_airport_data(new_city)
                new_embed = await monitor.create_city_embed(new_city, new_weather, new_airport)
                
                await message.edit(embed=new_embed, view=view)
                logger.info(f"✅ Successfully rotated to {new_city['name']}")
                
            except Exception as e:
                logger.error(f"Error: {e}")
                import traceback
                traceback.print_exc()
            finally:
                await client.close()

        await client.start(bot_token)

    except Exception as e:
        logger.error(f"Critical error: {e}")

if __name__ == "__main__":
    asyncio.run(create_new_city_message())