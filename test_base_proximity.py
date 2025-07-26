#!/usr/bin/env python3
"""
Test military base proximity detection with full location details
"""

import discord
import asyncio
import logging
import os
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import the enhanced tracker
from enhanced_military_tracker_clean import EnhancedMilitaryTracker

async def test_base_proximity():
    """Test military base proximity detection"""
    
    # Set up Discord
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"Test bot connected as {bot.user}")
        
        # Initialize tracker
        tracker = EnhancedMilitaryTracker(bot)
        
        # Test aircraft near major military bases
        test_aircraft = [
            {
                'icao24': 'AE01CE',
                'callsign': 'RCH178',
                'registration': 'AE01CE', 
                'manufacturer': 'Boeing',
                'model': 'C-17A Globemaster III',
                'category': 'Military Transport',
                'latitude': 38.8108,   # Near Andrews AFB
                'longitude': -76.8669,
                'altitude': 5000,
                'velocity': 250,
                'heading': 270
            },
            {
                'icao24': 'AE02CF',
                'callsign': 'SPAR21',
                'registration': 'AE02CF',
                'manufacturer': 'Gulfstream',
                'model': 'C-37A',
                'category': 'VIP Transport',
                'latitude': 34.9054,   # Near Edwards AFB
                'longitude': -117.8839,
                'altitude': 35000,
                'velocity': 450,
                'heading': 90
            },
            {
                'icao24': 'AE03D0',
                'callsign': 'CONVOY',
                'registration': 'AE03D0',
                'manufacturer': 'Lockheed Martin',
                'model': 'C-130J Super Hercules',
                'category': 'Military Transport',
                'latitude': 38.7453,   # Near Cheyenne Mountain/NORAD
                'longitude': -104.8464,
                'altitude': 15000,
                'velocity': 320,
                'heading': 180
            }
        ]
        
        guild = bot.get_guild(872042429472178208)
        if guild:
            channel = guild.get_channel(1398434597968019547)  # vessel-tracking
            if channel:
                
                for aircraft in test_aircraft:
                    # Test the proximity detection
                    nearby_bases = tracker.find_nearby_military_bases(
                        aircraft['latitude'], 
                        aircraft['longitude']
                    )
                    
                    logger.info(f"\n🛩️ Testing {aircraft['callsign']} at {aircraft['latitude']}, {aircraft['longitude']}")
                    for base in nearby_bases[:3]:  # Show top 3 closest
                        logger.info(f"   📍 {base['name']} - {base['distance_km']}km - {base['operator']} - {base['state']}, {base['country']}")
                    
                    # Send full notification with base proximity
                    await tracker.send_aircraft_notification(
                        aircraft, 
                        aircraft['manufacturer'], 
                        aircraft['model'], 
                        aircraft['callsign']
                    )
                    
                    await asyncio.sleep(3)  # Brief delay between notifications
                
                logger.info("Base proximity test complete!")
        
        await bot.close()
    
    # Run bot
    bot_token = os.getenv('DISCORD_BOT_TOKEN')
    if bot_token:
        await bot.start(bot_token)
    else:
        logger.error("DISCORD_BOT_TOKEN not found")

if __name__ == "__main__":
    print("🏛️ Testing Military Base Proximity Detection...")
    asyncio.run(test_base_proximity())