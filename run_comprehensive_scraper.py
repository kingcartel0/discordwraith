#!/usr/bin/env python3
"""
Run the comprehensive RSI scraper to extract all ship data, images, and specifications
"""

import asyncio
import logging
from utils.comprehensive_rsi_scraper import ComprehensiveRSIScraper
from utils.comprehensive_rsi_scraper_methods import RSIDataExtractorMethods

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FullRSIScraper(ComprehensiveRSIScraper, RSIDataExtractorMethods):
    """Combined scraper with all methods"""
    pass

async def run_full_scraper():
    """Run the comprehensive scraper"""
    logger.info("🚀 Starting COMPREHENSIVE RSI scraping for ALL ships, vehicles, images, and data...")
    
    scraper = FullRSIScraper()
    
    # Run comprehensive scraping
    await scraper.scrape_all_ships_comprehensive()
    
    logger.info("✅ Comprehensive RSI scraping completed!")

if __name__ == "__main__":
    asyncio.run(run_full_scraper())