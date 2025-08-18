#!/usr/bin/env python3
"""
Start the RSI Pledge Store scraper independently
This script initializes and starts the comprehensive pledge store scraper
"""

import asyncio
import logging
from utils.rsi_pledge_scraper import rsi_pledge_scraper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    """Start the pledge store scraper"""
    logger.info("🚀 Starting RSI Pledge Store scraper...")
    
    try:
        # Start the scraper
        await rsi_pledge_scraper.start_continuous_scraping()
        
        # Keep running
        while True:
            await asyncio.sleep(60)
            
    except KeyboardInterrupt:
        logger.info("🛑 Stopping scraper...")
        await rsi_pledge_scraper.stop_continuous_scraping()
    except Exception as e:
        logger.error(f"❌ Error in scraper: {e}")

if __name__ == "__main__":
    asyncio.run(main())