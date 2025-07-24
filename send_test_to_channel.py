#!/usr/bin/env python3
"""
Send a test message to the city monitoring channel to verify it's working
"""
import asyncio
import logging
import sys
import os
import discord

# Add current directory to path
sys.path.append('.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def send_test_to_channel():
    """Send a test city monitoring message"""
    
    logger.info("📨 SENDING TEST MESSAGE TO CITY MONITORING CHANNEL...")
    
    try:
        # Get Discord token
        discord_token = os.getenv('DISCORD_TOKEN')
        if not discord_token:
            logger.error("No Discord token found")
            return
            
        # Create Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"Connected as {client.user}")
            
            try:
                # Get the guild and channel
                guild_id = 872042429472178208  # CARTEL guild
                channel_id = 1373451738379583529  # City monitoring channel
                
                guild = client.get_guild(guild_id)
                if not guild:
                    logger.error(f"Guild {guild_id} not found")
                    await client.close()
                    return
                    
                channel = guild.get_channel(channel_id)
                if not channel:
                    logger.error(f"Channel {channel_id} not found")
                    await client.close()
                    return
                    
                logger.info(f"Found channel: {channel.name}")
                
                # Get current city data
                from utils.postgresql_city_monitor import PostgreSQLCityMonitor
                
                class MockBot:
                    def __init__(self):
                        self.user = client.user
                        
                mock_bot = MockBot()
                city_monitor = PostgreSQLCityMonitor(mock_bot)
                
                # Get current city from database
                current_city_data = await city_monitor.get_current_city_from_db()
                if not current_city_data:
                    logger.error("No current city data found - creating test data")
                    # Force a rotation to get data
                    await city_monitor.rotate_to_next_city()
                    current_city_data = await city_monitor.get_current_city_from_db()
                    
                if current_city_data:
                    city_name = current_city_data.get('name', 'Unknown')
                    weather = current_city_data.get('weather_description', 'Unknown')
                    temperature = current_city_data.get('temperature', 0)
                    
                    logger.info(f"Current city: {city_name}, Weather: {weather} {temperature}°C")
                    
                    # Create test embed
                    embed = discord.Embed(
                        title="🌍 Live City Monitoring (TEST)",
                        description=f"Currently displaying: **{city_name}**",
                        color=0x00ff00
                    )
                    
                    embed.add_field(
                        name="🌤️ Weather",
                        value=f"{weather} • {temperature}°C",
                        inline=True
                    )
                    
                    embed.add_field(
                        name="🔄 Status",
                        value="Systems operational",
                        inline=True
                    )
                    
                    embed.set_footer(text="Test message - City rotation and price refresh working")
                    
                    # Send test message
                    test_message = await channel.send(embed=embed)
                    logger.info(f"Test message sent! ID: {test_message.id}")
                    
                    # Wait a bit then update with rotation
                    await asyncio.sleep(10)
                    
                    # Test rotation
                    success = await city_monitor.rotate_to_next_city()
                    if success:
                        # Get new city data
                        new_city_data = await city_monitor.get_current_city_from_db()
                        if new_city_data:
                            new_city_name = new_city_data.get('name', 'Unknown')
                            new_weather = new_city_data.get('weather_description', 'Unknown')
                            new_temperature = new_city_data.get('temperature', 0)
                            
                            # Update the test message
                            updated_embed = discord.Embed(
                                title="🌍 Live City Monitoring (UPDATED)",
                                description=f"Currently displaying: **{new_city_name}**",
                                color=0xff6600
                            )
                            
                            updated_embed.add_field(
                                name="🌤️ Weather",
                                value=f"{new_weather} • {new_temperature}°C",
                                inline=True
                            )
                            
                            updated_embed.add_field(
                                name="✅ Rotation",
                                value="Successfully rotated",
                                inline=True
                            )
                            
                            updated_embed.set_footer(text="City rotation working! Rotated from " + city_name + " to " + new_city_name)
                            
                            await test_message.edit(embed=updated_embed)
                            logger.info(f"Message updated! Rotated from {city_name} to {new_city_name}")
                        
                else:
                    # Send error message
                    embed = discord.Embed(
                        title="⚠️ City Monitoring Status",
                        description="No city data available",
                        color=0xff0000
                    )
                    await channel.send(embed=embed)
                    logger.error("No city data available")
                
            except Exception as e:
                logger.error(f"Error: {e}")
                import traceback
                traceback.print_exc()
            
            await client.close()
            
        # Start the client
        await client.start(discord_token)
        
    except Exception as e:
        logger.error(f"Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(send_test_to_channel())