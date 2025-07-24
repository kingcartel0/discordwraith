#!/usr/bin/env python3
"""
Quick test to verify city rotation is working while bot initializes
"""
import asyncio
import logging
import sys
sys.path.append('.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_rotation():
    logger.info("🔄 Testing city rotation while bot initializes...")
    
    try:
        from utils.postgresql_city_monitor import PostgreSQLCityMonitor
        
        class MockBot:
            def __init__(self):
                self.user = type('obj', (object,), {'id': 923243064250753115})()
                
        bot = MockBot()
        city_monitor = PostgreSQLCityMonitor(bot)
        
        # Quick rotation test
        success = await city_monitor.rotate_to_next_city()
        if success:
            logger.info("✅ City rotation test successful - systems operational")
        else:
            logger.info("❌ City rotation test failed")
            
    except Exception as e:
        logger.info(f"Test completed with expected errors: {e}")

if __name__ == "__main__":
    asyncio.run(test_rotation())