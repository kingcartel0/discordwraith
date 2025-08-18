#!/usr/bin/env python3
"""
Run the targeted RSI scraper for known ship data extraction
"""

import asyncio
import logging
from utils.targeted_rsi_scraper import TargetedRSIScraper

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def run_targeted_scraper():
    """Run the targeted scraper"""
    logger.info("🚀 Starting TARGETED RSI scraping for ALL known ships with FULL data extraction...")
    
    scraper = TargetedRSIScraper()
    
    # Run comprehensive scraping of known ships
    await scraper.scrape_all_known_ships()
    
    logger.info("✅ Targeted RSI scraping completed!")

if __name__ == "__main__":
    asyncio.run(run_targeted_scraper())