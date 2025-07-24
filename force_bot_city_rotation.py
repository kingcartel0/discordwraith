#!/usr/bin/env python3
"""
Force the live bot to rotate cities immediately
"""

import asyncio
import logging
import os
import sys

# Add the parent directory to the path  
sys.path.insert(0, '.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_live_rotation():
    """Force the live bot to rotate cities"""
    try:
        logger.info("🚀 FORCING LIVE BOT CITY ROTATION")
        
        # Import the bot module to access the global city monitor
        import bot
        
        # Check if city monitor exists
        if hasattr(bot, 'postgresql_city_monitor') and bot.postgresql_city_monitor:
            city_monitor = bot.postgresql_city_monitor
            logger.info(f"📍 Found live city monitor - Current city: {city_monitor.cities[city_monitor.current_city_index]['name']}")
            
            # Force immediate rotation
            logger.info("🔄 FORCING LIVE ROTATION...")
            await city_monitor.force_rotate_now()
            
            logger.info(f"✅ Live rotation completed - New city: {city_monitor.cities[city_monitor.current_city_index]['name']}")
            
        else:
            logger.error("❌ No live city monitor found")
            
    except Exception as e:
        logger.error(f"❌ Error forcing live rotation: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_live_rotation())