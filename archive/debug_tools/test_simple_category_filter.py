#!/usr/bin/env python3
"""
Simple test to verify category filtering works
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.optimized_aqw_scraper import OptimizedAQWWikiScraper

def test_category_filter():
    """Test the _is_category_page method"""
    scraper = OptimizedAQWWikiScraper()
    
    # Test cases - should be blocked (return True)
    category_pages = [
        ("/weapons", "Weapons"),
        ("/armors", "Armors"),
        ("/category:items", "Items Category"),
        ("/list-of-weapons", "List of Weapons"),
        ("/all-swords", "All Swords"),
        ("", "weapons"),
        ("", "all weapons"),
        ("", "weapon list"),
        ("", "categories")
    ]
    
    # Test cases - should be allowed (return False)  
    individual_items = [
        ("/dragon-blade", "Dragon Blade"),
        ("/necromancer-armor", "Necromancer Armor"),
        ("/battleon-town", "Battleon Town"),
        ("/mogloween-quest", "Mogloween Quest"),
        ("/star-sword", "Star Sword"),
        ("/shadowscythe-general", "ShadowScythe General")
    ]
    
    print("Testing category filtering...")
    print("\nShould be BLOCKED (category pages):")
    for href, text in category_pages:
        result = scraper._is_category_page(href, text)
        status = "✅ BLOCKED" if result else "❌ ALLOWED"
        print(f"  {status}: '{text}' ({href})")
    
    print("\nShould be ALLOWED (individual items/locations/quests):")
    for href, text in individual_items:
        result = scraper._is_category_page(href, text)
        status = "❌ BLOCKED" if result else "✅ ALLOWED"
        print(f"  {status}: '{text}' ({href})")
    
    print("\nCategory filtering test complete!")

if __name__ == "__main__":
    test_category_filter()