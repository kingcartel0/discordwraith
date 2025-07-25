#!/usr/bin/env python3
"""
Run the active update tracker as a standalone service
"""

import asyncio
import discord
from discord.ext import commands
import os
import logging
from active_update_tracker import ActiveUpdateTracker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def run_tracker():
    """Run the active update tracker service"""
    
    logger.info("🚀 Starting Active Update Tracker Service...")
    
    try:
        # Initialize Discord bot
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = commands.Bot(command_prefix='!', intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"✅ Update Tracker connected as {bot.user}")
            
            # Initialize the active update tracker
            tracker = ActiveUpdateTracker(bot)
            await tracker.setup_database_tables()
            
            logger.info("✅ Active Update Tracker service is running")
            logger.info("📡 Monitoring Star Citizen updates every 15 minutes")
            logger.info("🌙 Monitoring Lunar Client updates every 10 minutes") 
            logger.info("✈️ Monitoring military flights every 5 minutes")
            
            # Send service started notification
            guild_id = 872042429472178208
            channel_id = 1373516463158116403  # council-decrees
            
            guild = bot.get_guild(guild_id)
            if guild:
                channel = guild.get_channel(channel_id)
                if channel:
                    embed = discord.Embed(
                        title="🚀 Update Tracker Service Online",
                        description="Active monitoring for Star Citizen, Lunar Client, and Military flight updates",
                        color=0x00ff00
                    )
                    embed.add_field(name="Status", value="All monitoring systems active", inline=False)
                    embed.set_footer(text="Update Tracker Service")
                    
                    await channel.send(embed=embed)
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")
            
    except Exception as e:
        logger.error(f"Tracker service error: {e}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == "__main__":
    asyncio.run(run_tracker())