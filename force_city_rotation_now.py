#!/usr/bin/env python3
"""
Force immediate city rotation for testing
"""

import asyncio
import logging
import os
import sys

# Add the parent directory to the path
sys.path.insert(0, '.')

from utils.postgresql_city_monitor import PostgreSQLCityMonitor
import discord
from discord.ext import commands

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DummyBot:
    """Dummy bot for testing city monitor"""
    def __init__(self):
        self.guilds = []

async def test_city_rotation():
    """Test the city rotation functionality"""
    try:
        logger.info("🚀 TESTING CITY ROTATION SYSTEM")
        
        # Create a dummy bot
        bot = DummyBot()
        
        # Initialize city monitor
        city_monitor = PostgreSQLCityMonitor(bot)
        
        logger.info(f"📍 Current city index: {city_monitor.current_city_index}")
        logger.info(f"🌍 Current city: {city_monitor.cities[city_monitor.current_city_index]['name']}")
        
        # Force immediate rotation
        logger.info("🔄 FORCING IMMEDIATE CITY ROTATION...")
        await city_monitor.rotate_to_next_city()
        
        logger.info(f"📍 New city index: {city_monitor.current_city_index}")
        logger.info(f"🌍 New city: {city_monitor.cities[city_monitor.current_city_index]['name']}")
        
        # Force another rotation to show it's working
        logger.info("🔄 FORCING SECOND ROTATION...")
        await city_monitor.rotate_to_next_city()
        
        logger.info(f"📍 Final city index: {city_monitor.current_city_index}")
        logger.info(f"🌍 Final city: {city_monitor.cities[city_monitor.current_city_index]['name']}")
        
        logger.info("✅ City rotation test completed successfully")
        
    except Exception as e:
        logger.error(f"❌ Error in city rotation test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_city_rotation())