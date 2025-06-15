#!/usr/bin/env python3
"""
Test script for AQW imgur gallery functionality
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.aqw_scraper import AQWWikiScraper

async def test_imgur_gallery():
    """Test imgur gallery extraction and display"""
    print("Testing AQW imgur gallery functionality...")
    
    async with AQWWikiScraper() as scraper:
        # Test with a query that should trigger fallback results
        print("\n=== Testing fallback results with imgur galleries ===")
        results = await scraper.search_items("star sword", limit=3)
        
        for i, item in enumerate(results, 1):
            print(f"\n--- Item {i}: {item['name']} ---")
            print(f"Category: {item.get('category', 'Unknown')}")
            print(f"Rarity: {item.get('rarity', 'Unknown')}")
            print(f"Price: {item.get('price', 'N/A')}")
            print(f"Location: {item.get('location', 'Unknown')}")
            
            # Check images
            images = item.get('images', [])
            if images:
                print(f"Images found: {len(images)}")
                imgur_count = sum(1 for img in images if 'imgur.com' in img.lower())
                wiki_count = len(images) - imgur_count
                print(f"  - imgur.com images: {imgur_count}")
                print(f"  - wiki images: {wiki_count}")
                
                for j, img_url in enumerate(images[:3], 1):  # Show first 3 images
                    source = "imgur.com" if "imgur.com" in img_url else "wiki"
                    print(f"  {j}. {img_url} ({source})")
                    
                if len(images) > 3:
                    print(f"  ... and {len(images) - 3} more images")
            else:
                print("No images found")
        
        # Test with actual search if possible
        print("\n=== Testing real search results ===")
        try:
            real_results = await scraper.search_items("dragon", limit=2)
            if real_results:
                for i, item in enumerate(real_results, 1):
                    print(f"\n--- Real Item {i}: {item['name']} ---")
                    images = item.get('images', [])
                    if images:
                        imgur_count = sum(1 for img in images if 'imgur.com' in img.lower())
                        print(f"Total images: {len(images)} (imgur: {imgur_count})")
                        for j, img_url in enumerate(images[:2], 1):
                            source = "imgur.com" if "imgur.com" in img_url else "wiki"
                            print(f"  {j}. {img_url} ({source})")
                    else:
                        print("No images found")
            else:
                print("No real search results available")
        except Exception as e:
            print(f"Real search failed: {e}")
    
    print("\n=== Gallery Test Complete ===")

if __name__ == "__main__":
    asyncio.run(test_imgur_gallery())