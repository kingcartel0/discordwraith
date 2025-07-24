#!/usr/bin/env python3
"""
Direct fix for Discord message that's stuck
Updates the actual Discord message with current city data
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

async def fix_discord_message():
    """Fix the stuck Discord message by updating it directly"""
    
    logger.info("🔧 FIXING DISCORD MESSAGE DIRECTLY...")
    
    try:
        # Get Discord token from environment
        discord_token = os.getenv('DISCORD_TOKEN')
        if not discord_token:
            logger.error("❌ No Discord token found")
            return
            
        # Create Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Get the guild and channel
                guild_id = 872042429472178208  # CARTEL guild
                channel_id = 1373451738379583529  # City monitoring channel
                message_id = 1397322187169464384  # Stuck message
                
                guild = client.get_guild(guild_id)
                if not guild:
                    logger.error(f"❌ Guild {guild_id} not found")
                    await client.close()
                    return
                    
                channel = guild.get_channel(channel_id)
                if not channel:
                    logger.error(f"❌ Channel {channel_id} not found")
                    await client.close()
                    return
                    
                # Get the message
                message = await channel.fetch_message(message_id)
                if not message:
                    logger.error(f"❌ Message {message_id} not found")
                    await client.close()
                    return
                    
                logger.info(f"✅ Found message to update")
                
                # Get current city data
                from utils.postgresql_city_monitor import PostgreSQLCityMonitor
                
                # Mock bot for data access
                class MockBot:
                    def __init__(self):
                        self.user = client.user
                        
                mock_bot = MockBot()
                city_monitor = PostgreSQLCityMonitor(mock_bot)
                
                # Get current city from database
                current_city_data = await city_monitor.get_current_city_from_db()
                if not current_city_data:
                    logger.error("❌ No current city data found")
                    await client.close()
                    return
                    
                city_name = current_city_data.get('name', 'Unknown')
                weather = current_city_data.get('weather_description', 'Unknown')
                temperature = current_city_data.get('temperature', 0)
                
                logger.info(f"🌍 Current city: {city_name}, Weather: {weather} {temperature}°C")
                
                # Create updated embed
                embed = discord.Embed(
                    title="🌍 Live City Monitoring",
                    description=f"Currently displaying: **{city_name}**",
                    color=0x2f3136
                )
                
                embed.add_field(
                    name="🌤️ Weather",
                    value=f"{weather} • {temperature}°C",
                    inline=True
                )
                
                embed.add_field(
                    name="🕐 Last Updated",
                    value="<t:1737756000:R>",
                    inline=True
                )
                
                embed.set_footer(text="City rotates every 4 minutes • Real weather data")
                
                # Update the message
                await message.edit(embed=embed)
                logger.info("✅ Discord message updated successfully!")
                
                # Test rotation
                logger.info("🔄 Testing city rotation...")
                success = await city_monitor.rotate_to_next_city()
                if success:
                    logger.info("✅ City rotation successful")
                    
                    # Update message again with new city
                    await asyncio.sleep(5)
                    new_city_data = await city_monitor.get_current_city_from_db()
                    if new_city_data:
                        new_city_name = new_city_data.get('name', 'Unknown')
                        new_weather = new_city_data.get('weather_description', 'Unknown')
                        new_temperature = new_city_data.get('temperature', 0)
                        
                        new_embed = discord.Embed(
                            title="🌍 Live City Monitoring",
                            description=f"Currently displaying: **{new_city_name}**",
                            color=0x2f3136
                        )
                        
                        new_embed.add_field(
                            name="🌤️ Weather",
                            value=f"{new_weather} • {new_temperature}°C",
                            inline=True
                        )
                        
                        new_embed.add_field(
                            name="🕐 Last Updated",
                            value="<t:1737756000:R>",
                            inline=True
                        )
                        
                        new_embed.set_footer(text="City rotates every 4 minutes • Real weather data")
                        
                        await message.edit(embed=new_embed)
                        logger.info(f"✅ Message updated with new city: {new_city_name}")
                
            except Exception as e:
                logger.error(f"❌ Error updating message: {e}")
                import traceback
                traceback.print_exc()
            
            await client.close()
            
        # Start the client
        await client.start(discord_token)
        
    except Exception as e:
        logger.error(f"❌ Fix failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(fix_discord_message())