#!/usr/bin/env python3
"""
Run the DEFINITIVE RSI scraper - Complete ship data and image extraction
"""

import asyncio
import logging
from utils.definitive_rsi_scraper import DefinitiveRSIScraper

# Set up comprehensive logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def run_definitive_scraper():
    """Run the definitive RSI scraper"""
    logger.info("🚀 Starting DEFINITIVE RSI scraper - Complete ship data and image extraction")
    logger.info("📋 This scraper will extract ALL ships, specifications, images, and details")
    
    scraper = DefinitiveRSIScraper()
    
    try:
        # Run the complete scraping process
        await scraper.scrape_all_ships_definitive()
        
        # Get final statistics
        stats = await scraper.get_comprehensive_ship_stats()
        
        logger.info("🎉 DEFINITIVE RSI scraping completed successfully!")
        logger.info("📊 FINAL RESULTS:")
        logger.info(f"   ✅ Ships: {stats.get('total_ships', 0)}")
        logger.info(f"   🖼️ Images: {stats.get('total_images', 0)}")
        logger.info(f"   🏭 Manufacturers: {stats.get('total_manufacturers', 0)}")
        
        if stats.get('ships_by_manufacturer'):
            logger.info("   📋 Ships by manufacturer:")
            for manufacturer, count in stats['ships_by_manufacturer'].items():
                logger.info(f"      {manufacturer}: {count} ships")
    
    except Exception as e:
        logger.error(f"❌ Error in definitive scraper: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(run_definitive_scraper())