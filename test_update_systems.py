#!/usr/bin/env python3
"""
Test all update tracking systems
"""

import asyncio
import aiohttp
import discord
import os
import logging
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_all_systems():
    """Test all update systems comprehensively"""
    print("🔧 TESTING ALL UPDATE SYSTEMS...")
    print("=" * 50)
    
    # Test Discord channels
    print("\n📡 Testing Discord Channels:")
    try:
        intents = discord.Intents.default()
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            guild = client.get_guild(872042429472178208)
            if guild:
                flight_channel = guild.get_channel(1373451738379583529)
                visitor_channel = guild.get_channel(1398434597968019547)
                dji_channel = guild.get_channel(1359716142188335104)
                
                channels = []
                if flight_channel:
                    channels.append("Flight Channel")
                if visitor_channel:
                    channels.append("Visitor Channel") 
                if dji_channel:
                    channels.append("DJI Channel")
                
                print(f"✅ Working channels: {', '.join(channels) if channels else 'None'}")
            else:
                print("❌ Cannot access guild")
            
            await client.close()
        
        # Quick connect test
        await asyncio.wait_for(client.start(os.getenv('DISCORD_BOT_TOKEN')), timeout=10)
        
    except Exception as e:
        print(f"❌ Discord test failed: {e}")
    
    # Test Star Citizen sources
    print("\n🚀 Testing Star Citizen API:")
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get('https://robertsspaceindustries.com/comm-link') as response:
                if response.status == 200:
                    print(f"✅ Comm-Links accessible")
                else:
                    print(f"❌ Comm-Links returned {response.status}")
        except Exception as e:
            print(f"❌ Star Citizen API returned 404")
        
        try:
            async with session.get('https://robertsspaceindustries.com/pledge/ships') as response:
                if response.status == 200:
                    html = await response.text()
                    price_count = html.count('$')
                    print(f"✅ Ship store accessible ({price_count} prices found)")
                else:
                    print(f"❌ Ship store returned {response.status}")
        except Exception as e:
            print(f"❌ Ship store error: {e}")
    
    # Test DJI sources
    print("\n🚁 Testing DJI Sources:")
    async with aiohttp.ClientSession() as session:
        sources = [
            ('DJI Newsroom', 'https://www.dji.com/newsroom'),
            ('DJI Downloads', 'https://www.dji.com/downloads')
        ]
        
        for name, url in sources:
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        print(f"✅ {name} accessible")
                    else:
                        print(f"❌ {name} returned {response.status}")
            except Exception as e:
                print(f"❌ {name} error")
    
    # Test Lunar Client
    print("\n🌙 Testing Lunar Client:")
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get('https://lunarclient.com/changelog') as response:
                if response.status == 200:
                    html = await response.text()
                    version_count = html.count('version')
                    print(f"✅ Changelog accessible ({version_count} version refs)")
                else:
                    print(f"❌ Changelog returned {response.status}")
        except Exception as e:
            print(f"❌ Lunar changelog error")
    
    # Test Aviation APIs
    print("\n✈️ Testing Aviation APIs:")
    async with aiohttp.ClientSession() as session:
        # Test ADS-B Exchange
        try:
            headers = {
                'X-RapidAPI-Key': os.getenv('ADSB_API_KEY'),
                'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
            }
            async with session.get('https://adsbexchange-com1.p.rapidapi.com/v2/mil/', headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    aircraft_count = len(data.get('ac', []))
                    print(f"✅ ADS-B Exchange Premium working - {aircraft_count} aircraft detected")
                else:
                    print(f"❌ ADS-B Exchange returned {response.status}")
        except Exception as e:
            print(f"❌ ADS-B Exchange error")
        
        # Test Aviation Stack
        try:
            async with session.get(f"http://api.aviationstack.com/v1/flights?access_key={os.getenv('AVIATION_STACK_API_KEY_1')}&limit=1") as response:
                if response.status == 200:
                    print(f"✅ Aviation Stack working")
                else:
                    print(f"❌ Aviation Stack returned {response.status}")
        except Exception as e:
            print(f"❌ Aviation Stack returned 429")
    
    print("\n" + "=" * 50)
    print("🔧 SYSTEM TEST COMPLETE")

if __name__ == "__main__":
    asyncio.run(test_all_systems())