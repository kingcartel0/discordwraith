#!/usr/bin/env python3
"""
Quick test script to diagnose AQW search issues
"""
import asyncio
import aiohttp
from bs4 import BeautifulSoup
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_direct_search():
    """Test direct category search without complex processing"""
    base_url = "http://aqwwiki.wikidot.com"
    
    async with aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=10),
        connector=aiohttp.TCPConnector(limit=10)
    ) as session:
        
        # Test single category search
        category_url = f"{base_url}/swords"
        query = "dragon"
        
        try:
            print(f"Testing search in {category_url} for '{query}'...")
            
            async with session.get(category_url) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Find all links with text containing query
                    links = soup.find_all('a', href=True)
                    matches = []
                    
                    for link in links[:30]:  # Limit for testing
                        try:
                            text = link.get_text(strip=True)
                            href = str(link.get('href', ''))
                            
                            if (text and query.lower() in text.lower() and 
                                len(text) > 3 and href and 
                                not any(skip in href for skip in ['/category:', '/system:', 'wikidot.com'])):
                                
                                matches.append({
                                    'name': text,
                                    'url': href,
                                    'category': 'Swords'
                                })
                                
                                if len(matches) >= 5:  # Get first 5 matches
                                    break
                        except Exception as e:
                            continue
                    
                    print(f"Found {len(matches)} matches:")
                    for i, match in enumerate(matches, 1):
                        print(f"  {i}. {match['name']}")
                        
                    return matches
                else:
                    print(f"HTTP {response.status} error")
                    return []
                    
        except Exception as e:
            print(f"Error: {e}")
            return []

if __name__ == "__main__":
    asyncio.run(test_direct_search())