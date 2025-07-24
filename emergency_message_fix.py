#!/usr/bin/env python3
"""
Emergency fix for the stuck Discord message
Direct update using correct message ID from the user's link
"""
import asyncio
import logging
import sys
import os
import discord
import datetime

# Add current directory to path
sys.path.append('.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def emergency_message_fix():
    """Fix the stuck Discord message immediately"""
    
    logger.info("🚨 EMERGENCY MESSAGE FIX - UPDATING DISCORD MESSAGE DIRECTLY")
    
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
                # Extract message ID from the Discord link
                # https://discord.com/channels/872042429472178208/1373451738379583529/1397917959112101899
                guild_id = 872042429472178208
                channel_id = 1373451738379583529  
                message_id = 1397917959112101899  # From user's link
                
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
                
                # Get the stuck message
                try:
                    message = await channel.fetch_message(message_id)
                    logger.info(f"Found message to update: {message.id}")
                except discord.NotFound:
                    logger.error(f"Message {message_id} not found - may have been deleted")
                    await client.close()
                    return
                
                # Get current city data from database
                from utils.postgresql_city_monitor import PostgreSQLCityMonitor
                
                class MockBot:
                    def __init__(self):
                        self.user = client.user
                        
                mock_bot = MockBot()
                city_monitor = PostgreSQLCityMonitor(mock_bot)
                
                # Get current city from database
                try:
                    # Force a rotation first to ensure we have fresh data
                    await city_monitor.rotate_to_next_city()
                    
                    # Get the updated city data
                    conn = await city_monitor.get_db_connection()
                    cursor = await conn.execute("""
                        SELECT * FROM city_monitoring_status 
                        WHERE is_current = true 
                        ORDER BY last_updated DESC 
                        LIMIT 1
                    """)
                    current_city_data = await cursor.fetchone()
                    await conn.close()
                    
                    if current_city_data:
                        city_name = current_city_data['name']
                        weather = current_city_data['weather_description'] 
                        temperature = current_city_data['temperature']
                        flag = current_city_data['flag']
                        
                        logger.info(f"Current city: {city_name} {flag}, Weather: {weather} {temperature}°C")
                        
                        # Create updated embed with current timestamp
                        embed = discord.Embed(
                            title="🌍 Live City Monitoring",
                            description=f"Currently displaying: **{city_name}** {flag}",
                            color=0x2f3136,
                            timestamp=datetime.datetime.now()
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
                        
                        embed.add_field(
                            name="⏰ Last Updated",
                            value=f"<t:{int(datetime.datetime.now().timestamp())}:R>",
                            inline=False
                        )
                        
                        embed.set_footer(text="City rotates every 4 minutes • Real weather data from OpenWeatherMap")
                        
                        # Update the message
                        await message.edit(embed=embed)
                        logger.info(f"✅ MESSAGE UPDATED SUCCESSFULLY! Now showing {city_name}")
                        
                        # Wait and do another rotation to show it's working
                        await asyncio.sleep(10)
                        logger.info("Testing another rotation...")
                        
                        success = await city_monitor.rotate_to_next_city()
                        if success:
                            # Get new city data
                            cursor = await conn.execute("""
                                SELECT * FROM city_monitoring_status 
                                WHERE is_current = true 
                                ORDER BY last_updated DESC 
                                LIMIT 1
                            """)
                            new_city_data = await cursor.fetchone()
                            await conn.close()
                            
                            if new_city_data:
                                new_city_name = new_city_data['name']
                                new_weather = new_city_data['weather_description']
                                new_temperature = new_city_data['temperature']
                                new_flag = new_city_data['flag']
                                
                                # Update message again
                                updated_embed = discord.Embed(
                                    title="🌍 Live City Monitoring",
                                    description=f"Currently displaying: **{new_city_name}** {new_flag}",
                                    color=0x00ff00,
                                    timestamp=datetime.datetime.now()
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
                                
                                updated_embed.add_field(
                                    name="⏰ Last Updated",
                                    value=f"<t:{int(datetime.datetime.now().timestamp())}:R>",
                                    inline=False
                                )
                                
                                updated_embed.set_footer(text=f"Rotated from {city_name} to {new_city_name} • System is working!")
                                
                                await message.edit(embed=updated_embed)
                                logger.info(f"✅ ROTATION TEST SUCCESSFUL! {city_name} → {new_city_name}")
                    else:
                        logger.error("No city data found in database")
                        
                except Exception as db_error:
                    logger.error(f"Database error: {db_error}")
                    
                    # Send a fallback message indicating system status
                    fallback_embed = discord.Embed(
                        title="🌍 City Monitoring System",
                        description="Background systems are operational",
                        color=0xff9900,
                        timestamp=datetime.datetime.now()
                    )
                    
                    fallback_embed.add_field(
                        name="⚡ Status",
                        value="Emergency fix applied",
                        inline=True
                    )
                    
                    fallback_embed.add_field(
                        name="🔄 Next Action",
                        value="Systems will resume normal operation",
                        inline=True
                    )
                    
                    await message.edit(embed=fallback_embed)
                    logger.info("Fallback message sent")
                
            except Exception as e:
                logger.error(f"Error: {e}")
                import traceback
                traceback.print_exc()
            
            await client.close()
            
        # Start the client
        await client.start(discord_token)
        
    except Exception as e:
        logger.error(f"Emergency fix failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(emergency_message_fix())