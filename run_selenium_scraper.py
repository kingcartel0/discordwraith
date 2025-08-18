#!/usr/bin/env python3
"""
Run the Selenium-based RSI scraper for comprehensive ship data extraction
"""

import asyncio
import logging
from utils.selenium_rsi_scraper import SeleniumRSIScraper

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def run_selenium_scraper():
    """Run the Selenium scraper"""
    logger.info("🚀 Starting Selenium-based RSI scraping for ALL ship data, images, and specifications...")
    
    scraper = SeleniumRSIScraper()
    
    # Run comprehensive scraping
    await scraper.scrape_all_ships_selenium()
    
    logger.info("✅ Selenium RSI scraping completed!")

if __name__ == "__main__":
    asyncio.run(run_selenium_scraper())