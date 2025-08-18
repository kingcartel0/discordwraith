#!/usr/bin/env python3
"""
Test RSI scraper with authentication
"""
import os
import asyncio
import aiohttp
from utils.authenticated_rsi_scraper import AuthenticatedRSIScraper

async def test_authenticated_scraper():
    """Test the authenticated RSI scraper"""
    auth_token = os.getenv('RSI_AUTH_TOKEN')
    if not auth_token:
        print("❌ No RSI_AUTH_TOKEN found")
        return
    
    print(f"🔑 Testing with auth token (length: {len(auth_token)})")
    
    scraper = AuthenticatedRSIScraper(auth_token)
    
    # Test URLs to scrape
    test_urls = [
        "https://robertsspaceindustries.com/pledge/ships",
        "https://robertsspaceindustries.com/pledge/ships/carrack/Carrack",
        "https://robertsspaceindustries.com/pledge/ships/cutlass-black/Cutlass-Black"
    ]
    
    async with aiohttp.ClientSession() as session:
        for url in test_urls:
            print(f"\n🔍 Testing: {url}")
            html, status = await scraper.fetch_with_auth(session, url)
            
            if html:
                print(f"✅ Success (Status: {status}, Length: {len(html)} chars)")
                if "carrack" in html.lower() or "cutlass" in html.lower() or "pledge" in html.lower():
                    print("🎯 Found ship data in response")
                else:
                    print("⚠️ No obvious ship data found")
            else:
                print(f"❌ Failed (Status: {status})")

if __name__ == "__main__":
    asyncio.run(test_authenticated_scraper())