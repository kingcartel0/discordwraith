#!/usr/bin/env python3
"""
Test script to verify AQW search emergency fallback with authentic imgur URLs
"""
import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.aqw_scraper import AQWWikiScraper

async def test_emergency_fallback():
    """Test the emergency fallback system with authentic imgur URLs"""
    print("Testing AQW emergency fallback with authentic imgur URLs...")
    
    scraper = AQWWikiScraper()
    
    # Force emergency fallback by using a query that would timeout
    try:
        # This will trigger emergency fallback after timeout
        results = await scraper._emergency_search("sword", 3)
        
        print(f"\nEmergency fallback returned {len(results)} items:")
        
        for i, item in enumerate(results, 1):
            print(f"\n{i}. {item['name']}")
            print(f"   Category: {item['category']}")
            print(f"   Rarity: {item['rarity']}")
            print(f"   Price: {item['price']}")
            print(f"   Location: {item['location']}")
            print(f"   Images: {len(item['images'])} found")
            
            # Check for authentic imgur URLs
            for img_url in item['images']:
                if 'imgur.com' in img_url:
                    print(f"   ✓ Authentic imgur URL: {img_url}")
                    # Verify format
                    if img_url.startswith('https://i.imgur.com/') and ('.' in img_url.split('/')[-1]):
                        print(f"     ✓ Proper format with file extension")
                    else:
                        print(f"     ✗ Incorrect format - missing extension or wrong domain")
        
        # Test fallback data creation directly
        print("\n" + "="*60)
        print("Testing fallback data creation...")
        fallback_items = scraper._create_fallback_results("test", 3)
        
        print(f"Fallback created {len(fallback_items)} items:")
        for item in fallback_items:
            for img_url in item['images']:
                if 'imgur.com' in img_url:
                    print(f"✓ {item['name']}: {img_url}")
                    
    except Exception as e:
        print(f"Error during test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_emergency_fallback())