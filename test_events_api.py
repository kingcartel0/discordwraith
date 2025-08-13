#!/usr/bin/env python3
"""Quick test of Star Citizen events API"""
import os
import asyncio
import aiohttp
import json

async def test_events_api():
    api_key = os.getenv('STARCITIZEN_API_KEY')
    if not api_key:
        print("❌ STARCITIZEN_API_KEY not found")
        return
        
    print(f"🔑 Using API key: {api_key[:8]}...")
    
    # Test different possible endpoints
    endpoints = [
        f"https://api.starcitizen-api.com/{api_key}/v1/live/events",
        f"https://api.starcitizen-api.com/{api_key}/v1/events", 
        f"https://api.starcitizen-api.com/{api_key}/events",
        f"https://api.starcitizen-api.com/{api_key}/live/events",
        f"https://starcitizen-api.com/{api_key}/v1/live/events",
        f"https://starcitizen-api.com/{api_key}/events"
    ]
    
    try:
        async with aiohttp.ClientSession() as session:
            for url in endpoints:
                print(f"\n📡 Testing URL: {url}")
                
                try:
                    async with session.get(url) as response:
                        print(f"📊 Status: {response.status}")
                        
                        if response.status == 200:
                            data = await response.json()
                            print(f"✅ Success! Data: {json.dumps(data, indent=2)}")
                            return
                        else:
                            text = await response.text()
                            print(f"❌ Error response: {text[:200]}...")
                            
                except Exception as e:
                    print(f"❌ Exception for {url}: {e}")
                    
    except Exception as e:
        print(f"❌ Exception: {e}")

if __name__ == "__main__":
    asyncio.run(test_events_api())