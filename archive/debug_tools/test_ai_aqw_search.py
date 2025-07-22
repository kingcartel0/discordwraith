#!/usr/bin/env python3
"""
Test script for AI-powered AQW search functionality
Tests the enhanced scraping with OpenAI integration
"""

import asyncio
import sys
import os
from utils.aqw_scraper import AQWWikiScraper

async def test_ai_extraction():
    """Test AI-powered item extraction"""
    print("Testing AI-powered AQW Wiki scraping...")
    
    try:
        async with AQWWikiScraper() as scraper:
            print(f"OpenAI client available: {scraper.openai_client is not None}")
            
            # Test item search with AI extraction
            print("\n=== Testing Item Search ===")
            results = await scraper.search_items("doom", limit=3)
            
            print(f"Found {len(results)} items:")
            for i, item in enumerate(results, 1):
                print(f"\n--- Item {i}: {item.get('name', 'Unknown')} ---")
                print(f"Category: {item.get('category', 'Unknown')}")
                print(f"Type: {item.get('type', 'Unknown')}")
                print(f"Rarity: {item.get('rarity', 'Unknown')}")
                print(f"Price: {item.get('price', 'N/A')}")
                print(f"Sellback: {item.get('sellback', 'N/A')}")
                print(f"Location: {item.get('location', 'Unknown')}")
                print(f"Description: {item.get('description', 'N/A')[:100]}...")
                print(f"Special Notes: {item.get('special_notes', 'N/A')[:100]}...")
                print(f"Stats: {item.get('stats', 'N/A')}")
                print(f"Images: {len(item.get('images', []))} found")
                print(f"URL: {item.get('url', 'N/A')}")
                
                # Test detailed extraction for first item
                if i == 1 and item.get('url'):
                    print(f"\n--- Testing detailed extraction for {item['name']} ---")
                    detailed = await scraper.get_item_by_url(item['url'])
                    if detailed:
                        print(f"Enhanced data retrieved successfully")
                        print(f"Fields available: {list(detailed.keys())}")
                    else:
                        print("Failed to get detailed data")
            
            # Test world search
            print("\n=== Testing World Search ===")
            world_results = await scraper.search_worlds("dragon", limit=2)
            
            print(f"Found {len(world_results)} worlds:")
            for i, world in enumerate(world_results, 1):
                print(f"\n--- World {i}: {world.get('name', 'Unknown')} ---")
                print(f"Level Range: {world.get('level_range', 'Unknown')}")
                print(f"NPCs: {len(world.get('npcs', []))} found")
                print(f"Description: {world.get('description', 'N/A')[:100]}...")
                print(f"URL: {world.get('url', 'N/A')}")
                
    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("Starting AI-powered AQW search test...")
    asyncio.run(test_ai_extraction())
    print("Test completed!")