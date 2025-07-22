#!/usr/bin/env python3
"""
Test script to debug 'star sword' search issue
"""
import asyncio
import aiohttp
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_direct_category_search():
    """Test direct category searches for 'star sword'"""
    base_url = "https://aqwwiki.wikidot.com"
    categories = ['weapons', 'swords', 'armors', 'staffs', 'helms']
    query = 'star sword'
    
    async with aiohttp.ClientSession() as session:
        for category in categories:
            try:
                url = f"{base_url}/{category}"
                print(f"\n=== Testing category: {category} ===")
                print(f"URL: {url}")
                
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Look for links that might contain "star sword"
                        links = soup.find_all('a', href=True)
                        star_sword_links = []
                        
                        for link in links:
                            text = link.get_text(strip=True).lower()
                            href = link.get('href', '')
                            
                            if 'star' in text and 'sword' in text:
                                star_sword_links.append({
                                    'text': link.get_text(strip=True),
                                    'href': href,
                                    'full_url': urljoin(base_url, href)
                                })
                            elif 'star' in text:
                                print(f"  Found 'star' item: {text}")
                        
                        if star_sword_links:
                            print(f"  ✓ Found {len(star_sword_links)} 'star sword' matches:")
                            for match in star_sword_links:
                                print(f"    - {match['text']}")
                                print(f"      URL: {match['full_url']}")
                        else:
                            print(f"  ✗ No 'star sword' matches found")
                            
                        # Also search for any items with just "star" in the name
                        star_items = []
                        for link in links:
                            text = link.get_text(strip=True).lower()
                            if 'star' in text and len(text) > 4:  # Avoid short matches
                                star_items.append(link.get_text(strip=True))
                        
                        if star_items:
                            print(f"  Found {len(star_items)} items with 'star': {star_items[:5]}")
                    else:
                        print(f"  ✗ Failed to fetch {category}: Status {response.status}")
                        
            except Exception as e:
                print(f"  ✗ Error testing {category}: {e}")

async def test_fandom_search():
    """Test Fandom wiki search"""
    print(f"\n=== Testing Fandom Wiki Search ===")
    search_url = "https://aqwwiki.fandom.com/wiki/Special:Search?search=star+sword"
    
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(search_url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for search results
                    result_links = soup.select('.unified-search__result a, .search-result-item a, .search-results a')
                    
                    if result_links:
                        print(f"✓ Found {len(result_links)} search results:")
                        for i, link in enumerate(result_links[:5], 1):
                            text = link.get_text(strip=True)
                            href = link.get('href', '')
                            print(f"  {i}. {text}")
                            print(f"     URL: {urljoin('https://aqwwiki.fandom.com', href)}")
                    else:
                        print("✗ No search results found on Fandom")
                        
                        # Debug: show page structure
                        print("Page structure analysis:")
                        divs_with_search = soup.find_all('div', class_=lambda x: x and 'search' in x.lower())
                        print(f"  Found {len(divs_with_search)} divs with 'search' in class")
                        
                else:
                    print(f"✗ Fandom search failed: Status {response.status}")
                    
        except Exception as e:
            print(f"✗ Fandom search error: {e}")

async def main():
    print("=== Star Sword Search Debug Test ===")
    await test_direct_category_search()
    await test_fandom_search()
    print("\n=== Test Complete ===")

if __name__ == "__main__":
    asyncio.run(main())