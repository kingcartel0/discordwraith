#!/usr/bin/env python3
"""
Test script to verify imgur URL preservation in AQW search
"""

import asyncio
import sys
sys.path.append('.')

from utils.aqw_scraper import AQWWikiScraper

async def test_imgur_preservation():
    """Test that imgur URLs are preserved exactly as they appear"""
    print("Testing AQW imgur URL preservation...")
    
    async with AQWWikiScraper() as scraper:
        # Test search for items that typically have imgur images
        search_terms = ['star sword', 'dragon', 'armor']
        
        for term in search_terms:
            print(f"\n=== Testing search: '{term}' ===")
            try:
                results = await scraper.search_items(term, limit=2)
                
                for i, result in enumerate(results):
                    name = result.get('name', 'Unknown')
                    images = result.get('images', [])
                    
                    print(f"\nResult {i+1}: {name}")
                    print(f"Images found: {len(images)}")
                    
                    if images:
                        for j, img_url in enumerate(images[:3]):  # Show first 3
                            print(f"  Image {j+1}: {img_url}")
                            
                            # Check if imgur URLs are preserved
                            if 'imgur.com' in img_url:
                                if any(modifier in img_url for modifier in ['b.jpg', 'm.jpg', 's.jpg']):
                                    print(f"    ❌ URL was modified (contains thumbnail suffix)")
                                else:
                                    print(f"    ✅ Original imgur URL preserved")
                    else:
                        print("  No images found")
                        
            except Exception as e:
                print(f"Error testing '{term}': {e}")
    
    print("\n=== Test completed ===")

if __name__ == "__main__":
    asyncio.run(test_imgur_preservation())