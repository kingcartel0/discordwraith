#!/usr/bin/env python3
"""
Complete RSI Scraper - Get ALL 254+ Ships and 45+ Vehicles
Using the existing RSI pledge scraper with proper database connections
"""

import asyncio
import sys
import os
from datetime import datetime

# Add current directory to path
sys.path.append('.')

# Import our existing modules
from utils.database_connection import db_manager
from utils.rsi_pledge_scraper import RSIPledgeScraper

async def run_comprehensive_scraping():
    """Run comprehensive RSI scraping to get all ships and vehicles"""
    
    print("🚀 Starting Complete RSI Ship and Vehicle Scraping")
    print("🎯 Target: 254+ ships and 45+ vehicles (299+ total)")
    print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Check current database status
    try:
        result = db_manager.execute_query("SELECT COUNT(*) as count FROM ships")
        if result:
            current_count = result[0]['count'] if isinstance(result, list) else result['count']
        else:
            current_count = 0
        print(f"📊 Current ships in database: {current_count}")
    except Exception as e:
        print(f"⚠️ Error checking current count: {e}")
        current_count = 0
    
    # Initialize the RSI pledge scraper
    print("\n🔧 Initializing RSI Pledge Scraper...")
    scraper = RSIPledgeScraper()
    
    if scraper.auth_token:
        print("✅ RSI authentication token loaded")
    else:
        print("❌ No RSI authentication token - limited access")
    
    try:
        print("\n🔍 Starting comprehensive scraping of all categories...")
        
        # Run the scraper's comprehensive scraping method
        if hasattr(scraper, 'scrape_all_categories'):
            await scraper.scrape_all_categories()
        else:
            # Fallback: scrape individual categories
            print("📂 Scraping individual categories...")
            
            for category, urls in scraper.categories.items():
                print(f"\n📋 Scraping category: {category}")
                
                for url in urls:
                    full_url = scraper.base_url + url
                    print(f"  🔗 {url}")
                    
                    try:
                        # Use scraper's session if available
                        if hasattr(scraper, '_scrape_category_page'):
                            processed, added, updated = await scraper._scrape_category_page(full_url, category)
                            print(f"    ✅ Processed: {processed}, Added: {added}, Updated: {updated}")
                        
                        # Rate limiting
                        await asyncio.sleep(1)
                        
                    except Exception as e:
                        print(f"    ❌ Error: {e}")
                        continue
        
        print("\n📊 Scraping completed. Checking final results...")
        
        # Check final database status
        try:
            result = db_manager.execute_query("SELECT COUNT(*) as count FROM ships")
            if result:
                final_count = result[0]['count'] if isinstance(result, list) else result['count']
            else:
                final_count = current_count
            
            print(f"\n🎉 FINAL RESULTS:")
            print(f"Ships before scraping: {current_count}")
            print(f"Ships after scraping: {final_count}")
            print(f"New ships added: {final_count - current_count}")
            
            # Check if we're close to target
            if final_count >= 250:
                print("🚀 EXCELLENT! We're at or near the 254+ ships target!")
            elif final_count >= 200:
                print("✅ GREAT PROGRESS! We're getting close to the target!")
            elif final_count > current_count:
                print("📈 PROGRESS MADE! Added new ships to the database!")
            else:
                print("⚠️ No new ships found - may need different scraping approach")
            
            # Show sample ships by manufacturer
            try:
                manufacturers_result = db_manager.execute_query("""
                    SELECT manufacturer, COUNT(*) as count 
                    FROM ships 
                    WHERE manufacturer IS NOT NULL 
                    GROUP BY manufacturer 
                    ORDER BY count DESC
                """)
                
                if manufacturers_result:
                    print(f"\n📋 Ships by manufacturer:")
                    for row in manufacturers_result:
                        manufacturer = row['manufacturer'] if isinstance(row, dict) else row[0]
                        count = row['count'] if isinstance(row, dict) else row[1]
                        print(f"  • {manufacturer}: {count} ships")
                
            except Exception as e:
                print(f"Could not fetch manufacturer breakdown: {e}")
                
            # Show some sample ship names
            try:
                sample_result = db_manager.execute_query("""
                    SELECT name, manufacturer, type 
                    FROM ships 
                    ORDER BY name 
                    LIMIT 15
                """)
                
                if sample_result:
                    print(f"\n🎯 Sample ships in database:")
                    for row in sample_result:
                        if isinstance(row, dict):
                            name = row['name']
                            manufacturer = row.get('manufacturer', 'Unknown')
                            ship_type = row.get('type', 'ship')
                        else:
                            name = row[0]
                            manufacturer = row[1] if len(row) > 1 else 'Unknown'
                            ship_type = row[2] if len(row) > 2 else 'ship'
                        
                        print(f"  • {name} ({manufacturer}) [{ship_type}]")
                
            except Exception as e:
                print(f"Could not fetch sample ships: {e}")
                
        except Exception as e:
            print(f"❌ Error checking final results: {e}")
    
    except Exception as e:
        print(f"❌ Error during scraping: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Clean up scraper
        if hasattr(scraper, 'close'):
            try:
                await scraper.close()
            except:
                pass
        
        print(f"\n✅ Scraping completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    asyncio.run(run_comprehensive_scraping())