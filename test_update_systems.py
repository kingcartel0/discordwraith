#!/usr/bin/env python3
"""
Test all update systems to verify they're actually working
"""

import asyncio
import aiohttp
import discord
import os
import json
from datetime import datetime

async def test_discord_channels():
    """Test if we can actually send to Discord channels"""
    intents = discord.Intents.default()
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        try:
            guild = client.get_guild(872042429472178208)
            if not guild:
                print("❌ Cannot access guild")
                await client.close()
                return
            
            flight_channel = guild.get_channel(1373451738379583529)
            visitor_channel = guild.get_channel(1398434597968019547)
            dji_channel = guild.get_channel(1359716142188335104)
            
            # Test sending messages
            test_embed = discord.Embed(
                title="🔧 SYSTEM TEST",
                description="Testing update notification system",
                color=0x00ff00,
                timestamp=datetime.now()
            )
            
            channels_working = []
            
            if flight_channel:
                try:
                    await flight_channel.send(embed=test_embed)
                    channels_working.append("Flight Channel")
                    print("✅ Flight channel working")
                except Exception as e:
                    print(f"❌ Flight channel error: {e}")
            
            if visitor_channel:
                try:
                    await visitor_channel.send(embed=test_embed)
                    channels_working.append("Visitor Channel")
                    print("✅ Visitor channel working")
                except Exception as e:
                    print(f"❌ Visitor channel error: {e}")
            
            if dji_channel:
                try:
                    await dji_channel.send(embed=test_embed)
                    channels_working.append("DJI Channel")
                    print("✅ DJI channel working")
                except Exception as e:
                    print(f"❌ DJI channel error: {e}")
            
            print(f"✅ Working channels: {', '.join(channels_working)}")
            
        except Exception as e:
            print(f"❌ Discord test failed: {e}")
        
        await client.close()
    
    try:
        await client.start(os.getenv('DISCORD_BOT_TOKEN'))
    except Exception as e:
        print(f"❌ Discord connection failed: {e}")

async def test_star_citizen_api():
    """Test Star Citizen API connectivity"""
    try:
        async with aiohttp.ClientSession() as session:
            # Test RSI API
            async with session.get('https://robertsspaceindustries.com/api/stats/getCommunityStats') as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Star Citizen API working - {data.get('data', {}).get('fans', 'Unknown')} citizens")
                else:
                    print(f"❌ Star Citizen API returned {response.status}")
    except Exception as e:
        print(f"❌ Star Citizen API test failed: {e}")

async def test_dji_sources():
    """Test DJI data sources"""
    try:
        async with aiohttp.ClientSession() as session:
            # Test DJI newsroom
            async with session.get('https://www.dji.com/newsroom') as response:
                if response.status == 200:
                    print("✅ DJI Newsroom accessible")
                else:
                    print(f"❌ DJI Newsroom returned {response.status}")
                    
            # Test DJI downloads
            async with session.get('https://www.dji.com/downloads') as response:
                if response.status == 200:
                    print("✅ DJI Downloads accessible")
                else:
                    print(f"❌ DJI Downloads returned {response.status}")
    except Exception as e:
        print(f"❌ DJI sources test failed: {e}")

async def test_aviation_apis():
    """Test aviation API connectivity"""
    adsb_key = os.getenv('ADSB_API_KEY')
    aviation_stack_key = os.getenv('AVIATION_STACK_API_KEY_1')
    
    try:
        async with aiohttp.ClientSession() as session:
            if adsb_key:
                headers = {
                    'X-RapidAPI-Key': adsb_key,
                    'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
                }
                async with session.get('https://adsbexchange-com1.p.rapidapi.com/v2/mil/', headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        aircraft_count = len(data.get('ac', []))
                        print(f"✅ ADS-B Exchange Premium working - {aircraft_count} aircraft detected")
                    else:
                        print(f"❌ ADS-B Exchange returned {response.status}")
            else:
                print("❌ ADS-B API key not found")
            
            if aviation_stack_key:
                params = {'access_key': aviation_stack_key, 'limit': 1}
                async with session.get('http://api.aviationstack.com/v1/flights', params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        print(f"✅ Aviation Stack API working")
                    else:
                        print(f"❌ Aviation Stack returned {response.status}")
            else:
                print("❌ Aviation Stack API key not found")
                
    except Exception as e:
        print(f"❌ Aviation APIs test failed: {e}")

async def main():
    print("🔧 TESTING ALL UPDATE SYSTEMS...")
    print("=" * 50)
    
    print("\n📡 Testing Discord Channels:")
    await test_discord_channels()
    
    print("\n🚀 Testing Star Citizen API:")
    await test_star_citizen_api()
    
    print("\n🚁 Testing DJI Sources:")
    await test_dji_sources()
    
    print("\n✈️ Testing Aviation APIs:")
    await test_aviation_apis()
    
    print("\n" + "=" * 50)
    print("🔧 SYSTEM TEST COMPLETE")

if __name__ == "__main__":
    asyncio.run(main())