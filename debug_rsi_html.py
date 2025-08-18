#!/usr/bin/env python3
"""Debug RSI HTML structure"""
import os
import asyncio
import aiohttp
from bs4 import BeautifulSoup

async def debug_rsi_structure():
    auth_token = os.getenv('RSI_AUTH_TOKEN')
    cookies = {}
    if auth_token:
        for pair in auth_token.split(';'):
            if '=' in pair:
                key, value = pair.strip().split('=', 1)
                cookies[key] = value
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    }
    
    async with aiohttp.ClientSession(headers=headers, cookies=cookies) as session:
        url = "https://robertsspaceindustries.com/pledge/ships"
        async with session.get(url) as response:
            html = await response.text()
            
        soup = BeautifulSoup(html, 'html.parser')
        
        print(f"Page title: {soup.title.string if soup.title else 'None'}")
        print(f"HTML length: {len(html)} characters")
        
        # Look for different ship/product selectors
        selectors_to_test = [
            '.js-pledge-item',
            '.pledge-item',
            '.ship-item',
            '.product-item', 
            '.item-card',
            '[data-product-id]',
            '[data-item-id]',
            'a[href*="/pledge/"]',
            'a[href*="/ships/"]',
            '.c-game-item',
            '.hover-item',
            '.product-card'
        ]
        
        for selector in selectors_to_test:
            elements = soup.select(selector)
            if elements:
                print(f"\n✅ Found {len(elements)} elements with selector: {selector}")
                for i, elem in enumerate(elements[:3]):  # Show first 3
                    href = elem.get('href') if elem.name == 'a' else elem.find('a', href=True)
                    href = href.get('href') if hasattr(href, 'get') else href
                    text = elem.get_text(strip=True)[:100]
                    print(f"  {i+1}. Text: '{text}' | Href: {href}")
            else:
                print(f"❌ No elements found for: {selector}")
        
        # Look for JSON data
        scripts = soup.find_all('script')
        for i, script in enumerate(scripts):
            if script.string and ('ship' in script.string.lower() or 'product' in script.string.lower()):
                content = script.string[:200]
                print(f"\n📜 Script {i+1} contains ship/product data: {content}...")

if __name__ == "__main__":
    asyncio.run(debug_rsi_structure())