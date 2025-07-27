#!/usr/bin/env python3
"""
Test what Star Citizen APIs are actually available and working
"""

import asyncio
import aiohttp
import json
from bs4 import BeautifulSoup

async def test_sc_sources():
    print("🚀 TESTING STAR CITIZEN DATA SOURCES...")
    print("=" * 50)
    
    async with aiohttp.ClientSession() as session:
        
        # Test various SC endpoints
        endpoints = [
            ('Comm-Links', 'https://robertsspaceindustries.com/comm-link'),
            ('Ship Store', 'https://robertsspaceindustries.com/pledge/ships'),
            ('Status API', 'https://status.robertsspaceindustries.com/api/v2/status.json'),
            ('Community Stats', 'https://robertsspaceindustries.com/api/stats/getCommunityStats'),
            ('Telemetry', 'https://robertsspaceindustries.com/telemetry'),
            ('Patch Notes', 'https://robertsspaceindustries.com/patch-notes'),
        ]
        
        for name, url in endpoints:
            try:
                async with session.get(url) as response:
                    print(f"\n{name}: HTTP {response.status}")
                    
                    if response.status == 200:
                        if 'json' in url:
                            try:
                                data = await response.json()
                                print(f"  JSON keys: {list(data.keys()) if isinstance(data, dict) else 'Array'}")
                            except:
                                pass
                        else:
                            html = await response.text()
                            print(f"  HTML size: {len(html)} chars")
                            
                            # Look for specific content
                            if 'ship' in url.lower():
                                ships = html.count('ship-')
                                prices = html.count('$')
                                print(f"  Ships found: ~{ships}, Price tags: {prices}")
                            elif 'comm-link' in url:
                                articles = html.count('<article')
                                print(f"  Articles found: ~{articles}")
                            elif 'patch' in url:
                                patches = html.count('patch')
                                print(f"  Patch references: ~{patches}")
                    else:
                        print(f"  Error: {response.status}")
                        
            except Exception as e:
                print(f"{name}: ERROR - {e}")
    
    print("\n🌙 TESTING LUNAR CLIENT SOURCES...")
    print("=" * 50)
    
    async with aiohttp.ClientSession() as session:
        
        lunar_endpoints = [
            ('Changelog', 'https://lunarclient.com/changelog'),
            ('Download Page', 'https://lunarclient.com/download'),
            ('Store', 'https://lunarclient.com/store'),
            ('GitHub Releases', 'https://api.github.com/repos/LunarClient/Launcher/releases/latest'),
        ]
        
        for name, url in lunar_endpoints:
            try:
                async with session.get(url) as response:
                    print(f"\n{name}: HTTP {response.status}")
                    
                    if response.status == 200:
                        if 'api.github' in url:
                            try:
                                data = await response.json()
                                print(f"  Latest: {data.get('tag_name', 'N/A')} - {data.get('name', 'N/A')}")
                                print(f"  Published: {data.get('published_at', 'N/A')}")
                            except Exception as e:
                                print(f"  JSON Error: {e}")
                        else:
                            html = await response.text()
                            print(f"  HTML size: {len(html)} chars")
                            
                            if 'changelog' in url:
                                versions = html.count('version')
                                updates = html.count('update')
                                print(f"  Version refs: {versions}, Update refs: {updates}")
                    else:
                        print(f"  Error: {response.status}")
                        
            except Exception as e:
                print(f"{name}: ERROR - {e}")

if __name__ == "__main__":
    asyncio.run(test_sc_sources())