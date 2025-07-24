#!/usr/bin/env python3
"""
Force start the background systems including city rotation
"""

import asyncio
import logging
import os
import sys

# Add the parent directory to the path
sys.path.insert(0, '.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_start_city_monitor():
    """Force start the city monitoring system"""
    try:
        logger.info("🚀 FORCE STARTING CITY MONITORING SYSTEM")
        
        # Import the city monitor
        from utils.postgresql_city_monitor import PostgreSQLCityMonitor
        
        # Create a dummy bot class
        class DummyBot:
            def __init__(self):
                self.guilds = []
                
            def get_guild(self, guild_id):
                # Mock guild for testing
                class MockGuild:
                    def __init__(self):
                        self.id = guild_id
                        self.banner = None
                        self.icon = None
                        
                    def get_channel(self, channel_id):
                        # Mock channel
                        class MockChannel:
                            def __init__(self):
                                self.id = channel_id
                                self.name = "status-updates"
                                
                            async def fetch_message(self, message_id):
                                # Mock message
                                class MockMessage:
                                    def __init__(self):
                                        self.id = message_id
                                        
                                    async def edit(self, embed=None, view=None):
                                        logger.info(f"✅ Updated message {self.id} with new city data")
                                        
                                return MockMessage()
                                
                        return MockChannel()
                        
                return MockGuild()
        
        # Initialize with dummy bot
        bot = DummyBot()
        city_monitor = PostgreSQLCityMonitor(bot)
        
        logger.info(f"📍 Starting with city: {city_monitor.cities[city_monitor.current_city_index]['name']}")
        
        # Start monitoring system
        await city_monitor.start_monitoring()
        
        # Let it run for a few minutes to test rotation
        logger.info("🔄 Monitoring system started - will test for 5 minutes...")
        await asyncio.sleep(300)  # 5 minutes
        
        await city_monitor.stop_monitoring()
        logger.info("✅ City monitoring test completed")
        
    except Exception as e:
        logger.error(f"❌ Error starting city monitor: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_start_city_monitor())