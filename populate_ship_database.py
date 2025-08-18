#!/usr/bin/env python3
"""
Populate Ship Database - Complete ship data population script
"""

import asyncio
import logging
from utils.ship_data_populator import ShipDataPopulator

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def populate_database():
    """Run the ship database population"""
    logger.info("🚀 Starting COMPLETE ship database population")
    logger.info("📋 This will populate ships, images, manufacturers, and specifications")
    
    populator = ShipDataPopulator()
    
    try:
        # Run the complete population process
        stats = await populator.populate_ship_database()
        
        logger.info("🎉 Ship database population completed successfully!")
        logger.info("📊 FINAL RESULTS:")
        logger.info(f"   ✅ Ships: {stats.get('total_ships', 0)}")
        logger.info(f"   🖼️ Images: {stats.get('total_images', 0)}")
        logger.info(f"   🏭 Manufacturers: {stats.get('total_manufacturers', 0)}")
        
        if stats.get('ships_by_manufacturer'):
            logger.info("   📋 Ships by manufacturer:")
            for manufacturer, count in stats['ships_by_manufacturer'].items():
                logger.info(f"      {manufacturer}: {count} ships")
    
    except Exception as e:
        logger.error(f"❌ Error in database population: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(populate_database())