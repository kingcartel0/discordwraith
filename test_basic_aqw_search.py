#!/usr/bin/env python3
"""
Test script for basic AQW search functionality
Tests the fallback scraping without OpenAI integration
"""

import asyncio
import sys
import os
from utils.aqw_scraper import AQWWikiScraper

async def test_basic_extraction():
    """Test basic item extraction without AI"""
    print("Testing basic AQW Wiki scraping (fallback mode)...")
    
    try:
        async with AQWWikiScraper() as scraper:
            print(f"OpenAI client available: {scraper.openai_client is not None}")
            
            # Test item search
            print("\n=== Testing Item Search ===")
            results = await scraper.search_items("sword", limit=2)
            
            print(f"Found {len(results)} items:")
            for i, item in enumerate(results, 1):
                print(f"\n--- Item {i}: {item.get('name', 'Unknown')} ---")
                print(f"Category: {item.get('category', 'Unknown')}")
                print(f"URL: {item.get('url', 'N/A')}")
                if item.get('images'):
                    print(f"Images: {len(item['images'])} found")
                    print(f"First image: {item['images'][0] if item['images'] else 'None'}")
            
            # Test world search
            print("\n=== Testing World Search ===")
            world_results = await scraper.search_worlds("town", limit=1)
            
            print(f"Found {len(world_results)} worlds:")
            for i, world in enumerate(world_results, 1):
                print(f"\n--- World {i}: {world.get('name', 'Unknown')} ---")
                print(f"URL: {world.get('url', 'N/A')}")
                
    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("Starting basic AQW search test...")
    asyncio.run(test_basic_extraction())
    print("Test completed!")