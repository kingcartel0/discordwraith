#!/usr/bin/env python3
"""
Force start the active update tracker system
"""

import asyncio
import discord
from discord.ext import commands
import os
import logging
import psycopg2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def setup_and_start_tracker():
    """Setup and start the active update tracker"""
    
    logger.info("🚀 FORCE STARTING ACTIVE UPDATE TRACKER...")
    
    try:
        # Create database tables first
        db_url = os.getenv('DATABASE_URL')
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        
        # Create update_hashes table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS update_hashes (
                id SERIAL PRIMARY KEY,
                source VARCHAR(100) NOT NULL,
                hash_value VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(source, hash_value)
            );
        """)
        
        # Create guild_configurations table if not exists
        cur.execute("""
            CREATE TABLE IF NOT EXISTS guild_configurations (
                guild_id BIGINT PRIMARY KEY,
                updates_channel_id BIGINT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Setup CARTEL guild with council-decrees channel
        cartel_guild_id = 872042429472178208
        council_channel_id = 1373516463158116403  # council-decrees channel
        
        cur.execute("""
            INSERT INTO guild_configurations (guild_id, updates_channel_id)
            VALUES (%s, %s)
            ON CONFLICT (guild_id) DO UPDATE SET
                updates_channel_id = EXCLUDED.updates_channel_id,
                updated_at = NOW()
        """, (cartel_guild_id, council_channel_id))
        
        conn.commit()
        cur.close()
        conn.close()
        
        logger.info("✅ Database tables setup complete")
        
        # Initialize Discord bot for testing
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = commands.Bot(command_prefix='!', intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"✅ Connected as {bot.user}")
            
            try:
                # Initialize the active update tracker
                from active_update_tracker import ActiveUpdateTracker
                
                tracker = ActiveUpdateTracker(bot)
                await tracker.setup_database_tables()
                
                logger.info("✅ Active Update Tracker initialized")
                
                # Send test notification to verify it works
                guild = bot.get_guild(cartel_guild_id)
                if guild:
                    channel = guild.get_channel(council_channel_id)
                    if channel:
                        embed = discord.Embed(
                            title="🚀 Active Update Tracker Started",
                            description="Now monitoring for real-time updates",
                            color=0x00ff00
                        )
                        
                        embed.add_field(
                            name="🌟 Star Citizen Monitoring",
                            value="• Comm-Link posts (15min intervals)\n• Spectrum developer posts\n• Patch notes\n• Ship sales",
                            inline=False
                        )
                        
                        embed.add_field(
                            name="🌙 Lunar Client Monitoring", 
                            value="• GitHub releases (10min intervals)\n• Apollo updates\n• Blog posts\n• Version changes",
                            inline=False
                        )
                        
                        embed.add_field(
                            name="✈️ Military Flight Monitoring",
                            value="• Andrews AFB takeoffs/landings (5min intervals)\n• Norfolk Naval Station\n• Special operations flights\n• Military transport tracking",
                            inline=False
                        )
                        
                        embed.set_footer(text="All monitoring systems are now active")
                        
                        await channel.send(embed=embed)
                        logger.info("✅ Test notification sent to council-decrees")
                
                # Test immediate updates
                logger.info("🔧 Testing Star Citizen update check...")
                await tracker.check_sc_comm_links()
                
                logger.info("🔧 Testing Lunar Client update check...")
                await tracker.check_lunar_releases()
                
                logger.info("🔧 Testing Military flight check...")
                await tracker.check_military_departures()
                
                logger.info("✅ ALL UPDATE TRACKERS ARE NOW ACTIVE!")
                logger.info("⏰ Monitoring intervals:")
                logger.info("   📡 Star Citizen: Every 15 minutes")
                logger.info("   🌙 Lunar Client: Every 10 minutes") 
                logger.info("   ✈️ Military Flights: Every 5 minutes")
                
                # Keep running for a bit to test
                await asyncio.sleep(30)
                
            except Exception as e:
                logger.error(f"Error initializing tracker: {e}")
                import traceback
                logger.error(traceback.format_exc())
            
            await bot.close()
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")
            
    except Exception as e:
        logger.error(f"Setup error: {e}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == "__main__":
    asyncio.run(setup_and_start_tracker())