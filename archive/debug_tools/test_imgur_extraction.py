#!/usr/bin/env python3

import asyncio
import sys
from utils.aqw_scraper import AQWWikiScraper

async def test_imgur_extraction():
    """Test imgur.com URL extraction from AQW Wiki pages"""
    scraper = AQWWikiScraper()
    
    print("Testing imgur.com URL extraction...")
    
    # Test with a simple search
    try:
        results = await scraper.search_items('dragon', timeout=10)
        
        print(f"\nFound {len(results)} results")
        
        imgur_found = False
        for i, result in enumerate(results[:3]):
            print(f"\nResult {i+1}: {result['name']}")
            print(f"Images found: {len(result['images'])}")
            
            for j, img in enumerate(result['images'][:3]):
                print(f"  Image {j+1}: {img}")
                if 'i.imgur.com' in img and any(ext in img for ext in ['.png', '.jpg', '.jpeg', '.gif']):
                    print(f"    ✓ Valid imgur.com URL with full extension")
                    imgur_found = True
                elif 'imgur.com' in img:
                    print(f"    ~ imgur.com URL (may need extension)")
                else:
                    print(f"    ✗ Not an imgur.com URL")
        
        if imgur_found:
            print("\n✅ Successfully extracting imgur.com URLs with extensions")
        else:
            print("\n⚠️  No imgur.com URLs with full extensions found")
            
    except Exception as e:
        print(f"Error during test: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_imgur_extraction())
    sys.exit(0 if success else 1)