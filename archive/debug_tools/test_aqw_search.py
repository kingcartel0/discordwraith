#!/usr/bin/env python3
"""
Quick test script to verify AQW Wiki search functionality
"""
import asyncio
import sys
from utils.aqw_scraper import search_aqw_items

async def test_aqw_search():
    """Test AQW search with various queries"""
    test_queries = [
        "sword",
        "dragon", 
        "blade",
        "armor",
        "staff"
    ]
    
    print("Testing AQW Wiki search functionality...")
    
    for query in test_queries:
        print(f"\nSearching for: '{query}'")
        try:
            results = await search_aqw_items(query, limit=3)
            print(f"Results found: {len(results)}")
            
            for i, item in enumerate(results, 1):
                print(f"  {i}. {item.get('name', 'Unknown')} - {item.get('category', 'Unknown')}")
                
        except Exception as e:
            print(f"Error searching for '{query}': {e}")
    
    print("\nTest completed.")

if __name__ == "__main__":
    asyncio.run(test_aqw_search())