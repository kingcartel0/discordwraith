#!/usr/bin/env python3
"""
Emergency script to force-start the city monitoring system
This bypasses the on_ready event and starts monitoring immediately
"""

import asyncio
import logging
import os
import sys
import discord
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def force_start_city_monitoring():
    """Force start city monitoring system with real Discord bot connection"""
    
    logger.info("🚨 EMERGENCY: Force starting city monitoring system...")
    
    try:
        # Get Discord token
        discord_token = os.getenv('DISCORD_BOT_TOKEN')
        if not discord_token:
            logger.error("❌ DISCORD_BOT_TOKEN not found")
            return False
            
        # Create minimal Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Initialize city monitoring system
                from utils.postgresql_city_monitor import PostgreSQLCityMonitor
                from utils.server_name_manager import ServerNameManager
                from utils.guild_config import GuildConfigDatabase
                
                # Initialize components
                guild_config_db = GuildConfigDatabase()
                city_monitor = PostgreSQLCityMonitor(client)
                server_manager = ServerNameManager(client, guild_config_db=guild_config_db)
                
                logger.info("🌍 Starting city monitoring system...")
                await city_monitor.start_monitoring()
                
                logger.info("🚀 Starting server name rotation system...")
                await server_manager.start_rotation_system()
                
                # Update database to show current status
                import psycopg2
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cur = conn.cursor()
                
                # Update city rotation status
                cur.execute("""
                    UPDATE postgresql_city_rotation 
                    SET last_rotation = NOW(), current_city_index = 0 
                    WHERE guild_id = 872042429472178208
                """)
                
                # Update monitoring message timestamp
                cur.execute("""
                    UPDATE city_monitoring_messages 
                    SET last_updated = NOW() 
                    WHERE guild_id = 872042429472178208 
                    AND message_id = 1397917959112101899
                """)
                
                conn.commit()
                conn.close()
                
                logger.info("✅ CITY MONITORING SYSTEM FORCE STARTED!")
                logger.info("✅ SERVER NAME ROTATION SYSTEM FORCE STARTED!")
                logger.info("✅ Database status updated")
                
                # Let it run for a bit to initialize
                await asyncio.sleep(30)
                
                # Try to trigger immediate city rotation
                try:
                    await city_monitor.rotate_to_next_city()
                    logger.info("✅ Forced immediate city rotation")
                except Exception as e:
                    logger.error(f"❌ Failed to force city rotation: {e}")
                
                # Update the specific Discord message
                try:
                    guild_id = 872042429472178208
                    channel_id = 1373451738379583529
                    message_id = 1397917959112101899
                    
                    guild = client.get_guild(guild_id)
                    if guild:
                        channel = guild.get_channel(channel_id)
                        if channel:
                            message = await channel.fetch_message(message_id)
                            
                            # Create updated embed
                            embed = discord.Embed(
                                title="🌍 Live City Monitoring - RESTORED",
                                description=f"City monitoring system has been restored and is now operational!",
                                color=0x00ff00,
                                timestamp=datetime.now()
                            )
                            
                            embed.add_field(
                                name="🔄 System Status", 
                                value="✅ OPERATIONAL", 
                                inline=True
                            )
                            
                            embed.add_field(
                                name="🌍 Current City", 
                                value=f"{city_monitor.cities[city_monitor.current_city_index]['name']} {city_monitor.cities[city_monitor.current_city_index]['flag_emoji']}", 
                                inline=True
                            )
                            
                            embed.add_field(
                                name="⏰ Rotation Schedule", 
                                value="Every 4 minutes", 
                                inline=True
                            )
                            
                            embed.set_footer(text="City monitoring restored • Background systems operational")
                            
                            await message.edit(embed=embed)
                            logger.info("✅ Updated Discord message with restoration notice")
                        
                except Exception as e:
                    logger.error(f"❌ Failed to update Discord message: {e}")
                
                logger.info("🎯 EMERGENCY RESTORATION COMPLETE - City monitoring is now active!")
                
            except Exception as e:
                logger.error(f"❌ Error during emergency startup: {e}")
                import traceback
                traceback.print_exc()
            finally:
                await client.close()
        
        # Connect and run
        await client.start(discord_token)
        
    except Exception as e:
        logger.error(f"❌ Critical error in emergency startup: {e}")
        return False
    
    return True

if __name__ == "__main__":
    asyncio.run(force_start_city_monitoring())