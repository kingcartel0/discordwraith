#!/usr/bin/env python3
"""
RSI Continuous Scraper - Runs every 10 minutes
Continuously scrapes ALL RSI pledge store items including ships, vehicles, paints, upgrades
Maintains a complete database of all pledge store items with updates
"""

import asyncio
import os
import sys
import logging
from datetime import datetime, timedelta
from rsi_comprehensive_scraper import RSIComprehensiveScraper

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('rsi_scraper.log')
    ]
)
logger = logging.getLogger(__name__)

class RSIContinuousScraper:
    def __init__(self):
        self.scrape_interval = 600  # 10 minutes
        self.last_scrape = None
        self.is_running = False

    async def run_scraper_cycle(self):
        """Run a complete scraping cycle"""
        logger.info("🚀 Starting RSI pledge store scraping cycle...")
        
        try:
            async with RSIComprehensiveScraper() as scraper:
                # First populate manufacturers
                await self.populate_manufacturers(scraper)
                
                # Then scrape all ships and vehicles
                await scraper.scrape_all_ships()
                
                # Update last scrape time
                self.last_scrape = datetime.now()
                
                logger.info(f"✅ Scraping cycle completed at {self.last_scrape}")
                
        except Exception as e:
            logger.error(f"❌ Error in scraping cycle: {e}")

    async def populate_manufacturers(self, scraper):
        """Populate manufacturer data"""
        logger.info("🏭 Populating manufacturer data...")
        
        # Define all known manufacturers with their official data
        manufacturers = [
            {"code": "AEGS", "name": "Aegis Dynamics", "logo": "https://starcitizen.tools/images/thumb/1/10/Aegis_logo.svg/200px-Aegis_logo.svg.png"},
            {"code": "ANVL", "name": "Anvil Aerospace", "logo": "https://starcitizen.tools/images/thumb/f/f4/Anvil_logo.svg/200px-Anvil_logo.svg.png"},
            {"code": "ARGO", "name": "ARGO Astronautics", "logo": "https://starcitizen.tools/images/thumb/8/80/ARGO_logo.svg/200px-ARGO_logo.svg.png"},
            {"code": "BANU", "name": "Banu", "logo": "https://starcitizen.tools/images/thumb/a/a6/Banu_logo.svg/200px-Banu_logo.svg.png"},
            {"code": "CNOU", "name": "Consolidated Outland", "logo": "https://starcitizen.tools/images/thumb/f/f8/Consolidated_Outland_logo.svg/200px-Consolidated_Outland_logo.svg.png"},
            {"code": "CRSD", "name": "Crusader Industries", "logo": "https://starcitizen.tools/images/thumb/3/3d/Crusader_logo.svg/200px-Crusader_logo.svg.png"},
            {"code": "DRAK", "name": "Drake Interplanetary", "logo": "https://starcitizen.tools/images/thumb/6/69/Drake_logo.svg/200px-Drake_logo.svg.png"},
            {"code": "ESPR", "name": "Esperia", "logo": "https://starcitizen.tools/images/thumb/e/ea/Esperia_logo.svg/200px-Esperia_logo.svg.png"},
            {"code": "MISC", "name": "MISC", "logo": "https://starcitizen.tools/images/thumb/e/e3/MISC_logo.svg/200px-MISC_logo.svg.png"},
            {"code": "ORIG", "name": "Origin Jumpworks", "logo": "https://starcitizen.tools/images/thumb/b/bd/Origin_logo.svg/200px-Origin_logo.svg.png"},
            {"code": "RSI", "name": "Roberts Space Industries", "logo": "https://starcitizen.tools/images/thumb/c/c7/RSI_logo.svg/200px-RSI_logo.svg.png"},
            {"code": "VNDL", "name": "Vanduul", "logo": "https://starcitizen.tools/images/thumb/c/ca/Vanduul_logo.svg/200px-Vanduul_logo.svg.png"},
            {"code": "XIAN", "name": "Xi'an", "logo": "https://starcitizen.tools/images/thumb/6/6a/Xi%27an_logo.svg/200px-Xi%27an_logo.svg.png"},
            {"code": "XNAA", "name": "Aopoa", "logo": "https://starcitizen.tools/images/thumb/1/19/Aopoa_logo.svg/200px-Aopoa_logo.svg.png"},
            {"code": "TMBL", "name": "Tumbril", "logo": "https://starcitizen.tools/images/thumb/d/d7/Tumbril_logo.svg/200px-Tumbril_logo.svg.png"},
            {"code": "MRAI", "name": "Mirai", "logo": "https://starcitizen.tools/images/thumb/8/8d/Mirai_logo.svg/200px-Mirai_logo.svg.png"},
            {"code": "GRIN", "name": "Greycat Industrial", "logo": "https://starcitizen.tools/images/thumb/7/71/Greycat_logo.svg/200px-Greycat_logo.svg.png"},
        ]
        
        for manufacturer in manufacturers:
            await scraper.save_manufacturer(
                manufacturer["code"],
                manufacturer["name"],
                manufacturer["logo"]
            )
        
        logger.info(f"✅ Populated {len(manufacturers)} manufacturers")

    async def start_continuous_scraping(self):
        """Start the continuous scraping loop"""
        logger.info(f"🔄 Starting continuous RSI scraping (every {self.scrape_interval/60} minutes)")
        self.is_running = True
        
        # Run initial scrape
        await self.run_scraper_cycle()
        
        # Start continuous loop
        while self.is_running:
            try:
                # Wait for next cycle
                await asyncio.sleep(self.scrape_interval)
                
                if self.is_running:
                    await self.run_scraper_cycle()
                    
            except KeyboardInterrupt:
                logger.info("🛑 Stopping continuous scraper...")
                self.is_running = False
                break
            except Exception as e:
                logger.error(f"❌ Error in continuous loop: {e}")
                # Wait a bit before retrying
                await asyncio.sleep(60)

    def stop_scraping(self):
        """Stop the continuous scraping"""
        self.is_running = False
        logger.info("🛑 Continuous scraping stopped")

async def main():
    """Main function"""
    scraper = RSIContinuousScraper()
    
    try:
        await scraper.start_continuous_scraping()
    except KeyboardInterrupt:
        logger.info("🛑 Received interrupt signal")
    finally:
        scraper.stop_scraping()

if __name__ == "__main__":
    asyncio.run(main())