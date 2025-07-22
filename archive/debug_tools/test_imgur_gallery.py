#!/usr/bin/env python3
"""
Test script for imgur.com gallery functionality in AQW search
Verifies that imgur URLs are extracted exactly as they appear and displayed in gallery format
"""

import asyncio
import logging
from utils.optimized_aqw_scraper import search_aqw_items_optimized

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def test_imgur_gallery():
    """Test imgur.com gallery extraction and display"""
    
    # Test queries likely to have imgur.com images
    test_queries = [
        "blade",
        "armor", 
        "sword"
    ]
    
    print("Testing Imgur.com Gallery System")
    print("=" * 50)
    
    for query in test_queries:
        print(f"\nTesting query: '{query}'")
        print("-" * 30)
        
        try:
            results = await search_aqw_items_optimized(query, limit=5)
            
            if results:
                print(f"Found {len(results)} results")
                
                # Check for items with images
                items_with_images = [r for r in results if r.get('images')]
                imgur_items = [r for r in results if r.get('imgur_count', 0) > 0]
                
                print(f"Items with images: {len(items_with_images)}")
                print(f"Items with imgur.com images: {len(imgur_items)}")
                
                # Show details for first item with imgur images
                if imgur_items:
                    item = imgur_items[0]
                    print(f"\nFirst imgur item: {item.get('name', 'N/A')}")
                    print(f"Total images: {len(item.get('images', []))}")
                    print(f"Imgur count: {item.get('imgur_count', 0)}")
                    print(f"Wiki count: {item.get('wiki_count', 0)}")
                    
                    # Show actual imgur URLs (without modification)
                    images = item.get('images', [])
                    imgur_urls = [img for img in images if 'imgur.com' in img]
                    if imgur_urls:
                        print(f"Imgur URLs found:")
                        for i, url in enumerate(imgur_urls[:3], 1):
                            print(f"  {i}. {url}")
                
            else:
                print("No results found")
                
        except Exception as e:
            print(f"ERROR: {str(e)}")
    
    print("\n" + "=" * 50)
    print("Imgur gallery test completed")

if __name__ == "__main__":
    asyncio.run(test_imgur_gallery())