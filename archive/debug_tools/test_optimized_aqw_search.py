#!/usr/bin/env python3
"""
Test script for optimized AQW Wiki search without fallback systems
Quick test of real-time data retrieval
"""

import asyncio
import logging
from utils.optimized_aqw_scraper import search_aqw_items_optimized

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def test_optimized_search():
    """Test optimized AQW search with quick verification"""
    
    test_queries = [
        "dragonblade",
        "doom",
        "void"
    ]
    
    print("Testing Optimized AQW Search System")
    print("=" * 50)
    
    for query in test_queries:
        print(f"\nTesting query: '{query}'")
        print("-" * 30)
        
        try:
            results = await search_aqw_items_optimized(query, limit=3)
            
            if results:
                print(f"SUCCESS: Found {len(results)} authentic results")
                
                # Show first result
                first = results[0]
                print(f"First result: {first.get('name', 'N/A')}")
                print(f"Category: {first.get('category', 'N/A')}")
                print(f"Source: {first.get('source', 'N/A')}")
                print(f"Authentic: {first.get('authentic', False)}")
                
            else:
                print("FAILED: No results found")
                
        except Exception as e:
            print(f"ERROR: {str(e)}")
    
    print("\n" + "=" * 50)
    print("Optimized search test completed")

if __name__ == "__main__":
    asyncio.run(test_optimized_search())