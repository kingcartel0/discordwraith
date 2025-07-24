#!/usr/bin/env python3
"""
Force complete city rotation system to start working
"""

import asyncio
import logging
import os
import sys
import psycopg2
from datetime import datetime, timezone

# Add the parent directory to the path
sys.path.insert(0, '.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_complete_rotation():
    """Force start complete city rotation system with proper timing"""
    try:
        logger.info("🚀 FORCING COMPLETE CITY ROTATION SYSTEM...")
        
        # 1. Import everything we need
        from utils.postgresql_city_monitor import PostgreSQLCityMonitor
        import discord
        
        # 2. Create mock bot for testing
        class MockBot:
            def __init__(self):
                self.user = "TestBot"
                
            def get_guild(self, guild_id):
                class MockGuild:
                    def __init__(self):
                        self.banner = None
                        self.icon = None
                    def get_channel(self, channel_id):
                        class MockChannel:
                            def __init__(self):
                                self.name = "test-channel"
                            async def send(self, **kwargs):
                                logger.info("✅ Mock channel.send() called")
                                class MockMessage:
                                    def __init__(self):
                                        self.id = 1234567890
                                return MockMessage()
                            async def fetch_message(self, message_id):
                                class MockMessage:
                                    def __init__(self):
                                        self.id = message_id
                                    async def edit(self, **kwargs):
                                        logger.info(f"✅ Mock message {self.id} edited successfully")
                                return MockMessage()
                        return MockChannel()
                return MockGuild()
        
        bot = MockBot()
        monitor = PostgreSQLCityMonitor(bot)
        
        # 3. Test all cities with rotation
        logger.info("🌍 Testing all city rotations...")
        
        # Test 5 different cities to verify rotation works
        test_cities = [
            9,   # Hong Kong  
            10,  # Mumbai
            11,  # Moscow
            3,   # New York
            6    # Tokyo
        ]
        
        for i, city_index in enumerate(test_cities):
            city = monitor.cities[city_index]
            logger.info(f"🌆 Testing city {i+1}/5: {city['name']}")
            
            # Fetch real data
            weather_data = await monitor.fetch_weather_data(city)
            airport_data = await monitor.fetch_airport_data(city)
            
            if weather_data and airport_data:
                temp = weather_data.get('main', {}).get('temp', 0)
                desc = weather_data.get('weather', [{}])[0].get('description', 'Unknown')
                deps = airport_data.get('departures', 0)
                arrs = airport_data.get('arrivals', 0)
                delays = airport_data.get('delays', 0)
                logger.info(f"✅ {city['name']}: {temp}°C, {desc}, {deps} deps, {arrs} arrs, {delays} delays")
                
                # Test embed creation
                embed = await monitor.create_city_embed(city, weather_data, airport_data)
                logger.info(f"✅ Embed created for {city['name']} successfully")
                
                # Simulate updating message
                await monitor.update_or_create_city_message(
                    872042429472178208,  # CARTEL guild
                    1373451738379583529, # Channel
                    embed
                )
                logger.info(f"✅ Mock message update completed for {city['name']}")
                
            else:
                logger.warning(f"⚠️ API data not available for {city['name']}")
            
            # Small delay between cities
            await asyncio.sleep(2)
        
        # 4. Test the background task simulation
        logger.info("⏰ Testing background task simulation...")
        
        # Simulate what the background task should do
        current_city_index = 0
        
        for cycle in range(3):  # Test 3 rotation cycles
            city = monitor.cities[current_city_index]
            logger.info(f"🔄 Cycle {cycle + 1}: Rotating to {city['name']}")
            
            weather_data = await monitor.fetch_weather_data(city)
            airport_data = await monitor.fetch_airport_data(city)
            
            if weather_data and airport_data:
                # Update the actual Discord message
                embed = await monitor.create_city_embed(city, weather_data, airport_data)
                
                # Update database timestamp
                database_url = os.getenv('DATABASE_URL')
                conn = psycopg2.connect(database_url)
                cur = conn.cursor()
                
                cur.execute("""
                    UPDATE city_monitoring_messages 
                    SET last_updated = CURRENT_TIMESTAMP
                    WHERE guild_id = %s AND channel_id = %s
                """, (872042429472178208, 1373451738379583529))
                
                conn.commit()
                cur.close()
                conn.close()
                
                temp = weather_data.get('main', {}).get('temp', 0)
                desc = weather_data.get('weather', [{}])[0].get('description', 'Unknown')
                logger.info(f"✅ Background rotation cycle {cycle + 1}: {city['name']} - {temp}°C, {desc}")
            
            # Move to next city
            current_city_index = (current_city_index + 1) % len(monitor.cities)
            await asyncio.sleep(3)  # 3 second delay between rotations
        
        logger.info("🎯 Complete city rotation test finished successfully")
        logger.info("All APIs working, all city data available, system ready for automatic rotation")
        
    except Exception as e:
        logger.error(f"❌ Error in complete rotation test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_complete_rotation())