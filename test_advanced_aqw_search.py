#!/usr/bin/env python3
"""
Test script for advanced AQW Wiki search without fallback systems
Tests Wayback Machine, multiple endpoints, and comprehensive scraping
"""

import asyncio
import logging
from utils.advanced_aqw_scraper import search_aqw_items_advanced

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_advanced_search():
    """Test advanced AQW search with various queries"""
    
    test_queries = [
        ("dragonblade", "Testing weapon search"),
        ("doom", "Testing common term"),
        ("void", "Testing rare items"),
        ("shadow", "Testing dark items"),
        ("crystal", "Testing magical items"),
        ("armor", "Testing armor category"),
        ("staff", "Testing staff weapons"),
        ("helm", "Testing helm category")
    ]
    
    print("🔍 Testing Advanced AQW Wiki Search System")
    print("=" * 60)
    
    success_count = 0
    total_tests = len(test_queries)
    
    for query, description in test_queries:
        print(f"\n📋 Test: {description}")
        print(f"🔎 Query: '{query}'")
        print("-" * 40)
        
        try:
            # Test with advanced scraper
            results = await search_aqw_items_advanced(query, limit=5)
            
            if results:
                success_count += 1
                print(f"✅ SUCCESS: Found {len(results)} authentic results")
                
                # Display first result details
                first_result = results[0]
                print(f"📦 First Result:")
                print(f"   • Name: {first_result.get('name', 'N/A')}")
                print(f"   • Category: {first_result.get('category', 'N/A')}")
                print(f"   • URL: {first_result.get('url', 'N/A')}")
                print(f"   • Description: {first_result.get('description', 'N/A')[:100]}...")
                
                # Check for authentic data markers
                if first_result.get('authentic'):
                    print(f"   ✓ Marked as authentic data")
                
                if first_result.get('images'):
                    print(f"   🖼️ Images found: {len(first_result['images'])}")
                    
            else:
                print(f"❌ FAILED: No results found for '{query}'")
                
        except Exception as e:
            print(f"💥 ERROR: {str(e)}")
            logger.error(f"Error testing query '{query}': {e}")
    
    print("\n" + "=" * 60)
    print(f"📊 Test Results Summary:")
    print(f"   ✅ Successful searches: {success_count}/{total_tests}")
    print(f"   📈 Success rate: {(success_count/total_tests)*100:.1f}%")
    
    if success_count == total_tests:
        print(f"🎉 ALL TESTS PASSED - Advanced search system working perfectly!")
    elif success_count >= total_tests * 0.7:
        print(f"✨ GOOD PERFORMANCE - Most searches successful")
    else:
        print(f"⚠️ NEEDS IMPROVEMENT - Some searches failed")

async def test_specific_strategies():
    """Test specific search strategies"""
    
    print("\n🔧 Testing Individual Search Strategies")
    print("=" * 60)
    
    from utils.advanced_aqw_scraper import AdvancedAQWWikiScraper
    
    async with AdvancedAQWWikiScraper() as scraper:
        query = "dragonblade"
        
        # Test multiple endpoints
        print(f"\n1️⃣ Testing Multiple Wiki Endpoints for '{query}'")
        results = await scraper._search_wiki_multiple_endpoints(query, 3)
        print(f"   Results: {len(results)} items found")
        
        # Test Wayback Machine
        print(f"\n2️⃣ Testing Wayback Machine Search for '{query}'")
        results = await scraper._search_wayback_machine(query, 3)
        print(f"   Results: {len(results)} items found")
        
        # Test deep category search
        print(f"\n3️⃣ Testing Deep Category Search for '{query}'")
        results = await scraper._deep_category_search(query, 3)
        print(f"   Results: {len(results)} items found")
        
        # Test alternative domains
        print(f"\n4️⃣ Testing Alternative Domain Search for '{query}'")
        results = await scraper._search_alternative_domains(query, 3)
        print(f"   Results: {len(results)} items found")

async def main():
    """Main test function"""
    print("🚀 Starting Advanced AQW Search Tests")
    print("Testing real-time data retrieval without fallback systems")
    print()
    
    # Run comprehensive search tests
    await test_advanced_search()
    
    # Run strategy-specific tests
    await test_specific_strategies()
    
    print("\n🏁 Advanced search testing completed!")

if __name__ == "__main__":
    asyncio.run(main())