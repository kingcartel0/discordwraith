#!/usr/bin/env python3
"""
Complete Ship Scraper - Get ALL 254+ Ships and Vehicles
Run comprehensive scraping to populate the database with all ships from RSI pledge store
"""

import asyncio
import sys
import os
sys.path.append('.')

from utils.rsi_pledge_scraper import RSIPledgeScraper
from utils.database_connection import db_manager
from utils.rsi_ship_database import RSIShipDatabase

async def run_complete_scraping():
    """Run complete scraping operation to get all ships"""
    
    print("🚀 Starting COMPLETE RSI Pledge Store Scraping...")
    print("🎯 Target: All 254+ ships and vehicles")
    
    # Initialize scraper
    scraper = RSIPledgeScraper()
    ship_db = RSIShipDatabase()
    
    try:
        # Check current database status
        current_count = 0
        try:
            result = db_manager.execute_query("SELECT COUNT(*) as count FROM ships", fetch_one=True)
            if result:
                current_count = result['count']
        except Exception as e:
            print(f"Error checking current ship count: {e}")
        
        print(f"📊 Current ships in database: {current_count}")
        print(f"📊 Target ships to find: 254+")
        
        # Run comprehensive scraping
        print("\n🔍 Running comprehensive scraping...")
        
        # Use the existing scraper's comprehensive scraping method
        if hasattr(scraper, 'run_comprehensive_scraping'):
            await scraper.run_comprehensive_scraping()
        else:
            # If method doesn't exist, run individual category scraping
            for category, urls in scraper.categories.items():
                print(f"\n📂 Scraping category: {category}")
                for url in urls:
                    full_url = scraper.base_url + url
                    print(f"  🔗 Scraping: {full_url}")
                    try:
                        items = await scraper.scrape_category_page(full_url, category)
                        if items:
                            print(f"    ✅ Found {len(items)} items")
                            # Save items to database
                            for item in items:
                                await scraper.save_item_to_database(item)
                        else:
                            print(f"    ❌ No items found")
                    except Exception as e:
                        print(f"    ❌ Error scraping {url}: {e}")
        
        # Check final count
        try:
            result = db_manager.execute_query("SELECT COUNT(*) as count FROM ships", fetch_one=True)
            final_count = result['count'] if result else 0
        except:
            # Try the pledge items table
            try:
                result = db_manager.execute_query("SELECT COUNT(*) as count FROM rsi_pledge_items WHERE type IN ('ship', 'vehicle')", fetch_one=True)
                final_count = result['count'] if result else 0
            except Exception as e:
                print(f"Error checking final count: {e}")
                final_count = 0
        
        print(f"\n📊 FINAL RESULTS:")
        print(f"Ships before scraping: {current_count}")
        print(f"Ships after scraping: {final_count}")
        print(f"New ships added: {final_count - current_count}")
        
        if final_count >= 200:
            print(f"🎉 SUCCESS! Found {final_count} ships - we're close to the 254+ target!")
        elif final_count > current_count:
            print(f"✅ Progress! Added {final_count - current_count} new ships")
        else:
            print(f"⚠️ Need to enhance scraping - target is 254+ ships")
            
        # Show some sample ships
        try:
            sample_ships = db_manager.execute_query("SELECT name, manufacturer FROM ships ORDER BY name LIMIT 10")
            if sample_ships:
                print(f"\n📋 Sample ships in database:")
                for ship in sample_ships:
                    print(f"  • {ship['name']} ({ship.get('manufacturer', 'Unknown')})")
        except:
            try:
                sample_ships = db_manager.execute_query("SELECT name, manufacturer FROM rsi_pledge_items WHERE type IN ('ship', 'vehicle') ORDER BY name LIMIT 10")
                if sample_ships:
                    print(f"\n📋 Sample ships in database:")
                    for ship in sample_ships:
                        print(f"  • {ship['name']} ({ship.get('manufacturer', 'Unknown')})")
            except Exception as e:
                print(f"Could not fetch sample ships: {e}")
        
    except Exception as e:
        print(f"❌ Error during scraping: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        if hasattr(scraper, 'close'):
            await scraper.close()

if __name__ == "__main__":
    asyncio.run(run_complete_scraping())