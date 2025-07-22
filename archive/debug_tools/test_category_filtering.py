#!/usr/bin/env python3
"""
Test script to verify AQW search only shows individual items/locations/quests, not categories
"""

import asyncio
import logging
from utils.optimized_aqw_scraper import search_aqw_items_optimized

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_category_filtering():
    """Test that search only returns individual items, not categories"""
    
    test_queries = [
        "dragon blade",
        "star sword", 
        "armor",
        "battleon",
        "necromancer",
        "weapon",
        "locations"
    ]
    
    for query in test_queries:
        print(f"\n{'='*50}")
        print(f"Testing query: '{query}'")
        print(f"{'='*50}")
        
        try:
            results = await search_aqw_items_optimized(query, limit=5)
            
            if results:
                print(f"Found {len(results)} results:")
                
                for i, item in enumerate(results, 1):
                    name = item.get('name', 'Unknown')
                    category = item.get('category', 'Unknown')
                    url = item.get('url', 'No URL')
                    
                    print(f"\n{i}. {name}")
                    print(f"   Category: {category}")
                    print(f"   URL: {url}")
                    
                    # Check if this looks like a category page
                    is_category_like = any(cat_word in name.lower() for cat_word in [
                        'weapons', 'armors', 'swords', 'staffs', 'helms',
                        'all weapons', 'all armors', 'categories', 'list'
                    ])
                    
                    if is_category_like:
                        print(f"   ⚠️  WARNING: This looks like a category page!")
                    else:
                        print(f"   ✅ Good: Individual item/location/quest")
            else:
                print("No results found")
                
        except Exception as e:
            print(f"Error testing '{query}': {e}")
        
        # Small delay between requests
        await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(test_category_filtering())