#!/usr/bin/env python3
"""
Test enhanced search functionality for 'star sword'
"""
import asyncio
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))

from optimized_aqw_scraper import search_aqw_items_optimized

async def test_enhanced_search():
    """Test the enhanced search with 'star sword'"""
    print("=== Testing Enhanced Star Sword Search ===")
    
    try:
        results = await search_aqw_items_optimized('star sword', limit=10)
        
        if results:
            print(f"✓ Found {len(results)} results for 'star sword':")
            for i, item in enumerate(results, 1):
                print(f"\n{i}. {item.get('name', 'Unknown')}")
                print(f"   Category: {item.get('category', 'Unknown')}")
                print(f"   Source: {item.get('source', 'Unknown')}")
                print(f"   Match Score: {item.get('match_score', 'N/A')}")
                print(f"   URL: {item.get('url', 'None')}")
                
                # Show images if available
                images = item.get('images', [])
                if images:
                    print(f"   Images: {len(images)} found")
                    for img_url in images[:2]:  # Show first 2 images
                        print(f"     - {img_url}")
        else:
            print("✗ No results found for 'star sword'")
            
        # Also test just "star" to see if items exist
        print("\n=== Testing 'star' search ===")
        star_results = await search_aqw_items_optimized('star', limit=5)
        
        if star_results:
            print(f"✓ Found {len(star_results)} results for 'star':")
            for i, item in enumerate(star_results, 1):
                print(f"{i}. {item.get('name', 'Unknown')} (Score: {item.get('match_score', 'N/A')})")
        else:
            print("✗ No results found for 'star'")
            
    except Exception as e:
        print(f"✗ Error during search: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_enhanced_search())