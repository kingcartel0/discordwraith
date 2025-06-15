#!/usr/bin/env python3
"""
Test script for AQW imgur gallery functionality
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.aqw_scraper import AQWWikiScraper

def test_imgur_gallery():
    """Test imgur gallery extraction and display"""
    print("Testing AQW imgur gallery functionality...")
    
    # Test fallback results directly without network calls
    print("\n=== Testing fallback results with imgur galleries ===")
    scraper = AQWWikiScraper()
    results = scraper._create_fallback_results("star", 3)
    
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
    
    print("\n=== Gallery Test Complete ===")

if __name__ == "__main__":
    test_imgur_gallery()