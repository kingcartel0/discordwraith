#!/usr/bin/env python3
"""
Debug script to test aircraft detection directly
"""

import asyncio
import aiohttp
import json
import os

async def test_opensky_military():
    """Test OpenSky API for military aircraft"""
    try:
        async with aiohttp.ClientSession() as session:
            url = "https://opensky-network.org/api/states/all"
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and 'states' in data:
                        print(f"Total aircraft in OpenSky: {len(data['states'])}")
                        
                        military_patterns = ['SPAR', 'SAM', 'REACH', 'ARMY', 'NAVY', 'USAF', 'USMC', 'USCG', 'JANET', 'RCH', 'RAF', 'GAF']
                        
                        for state in data['states']:
                            if len(state) > 1 and state[1]:
                                callsign = state[1].strip()
                                for pattern in military_patterns:
                                    if pattern in callsign.upper():
                                        print(f"MILITARY FOUND: {callsign} - ICAO: {state[0]} - Lat: {state[6]} - Lon: {state[5]} - Alt: {state[7]}")
                        
                        # Also check for business jets (high altitude, specific patterns)
                        business_jets = 0
                        for state in data['states']:
                            if len(state) > 7 and state[7] and state[1]:
                                altitude = state[7]
                                callsign = state[1].strip()
                                velocity = state[9] if len(state) > 9 else 0
                                
                                if 35000 <= altitude <= 51000 and velocity and 400 <= velocity <= 600:
                                    if callsign.startswith('N') and any(c.isdigit() for c in callsign):
                                        business_jets += 1
                                        if business_jets <= 5:  # Show first 5
                                            print(f"BUSINESS JET: {callsign} - Alt: {altitude}ft - Speed: {velocity}kts - Lat: {state[6]} - Lon: {state[5]}")
                        
                        print(f"Total potential business jets found: {business_jets}")
                else:
                    print(f"OpenSky API error: {response.status}")
    except Exception as e:
        print(f"Error testing OpenSky: {e}")

async def test_adsb_exchange():
    """Test ADS-B Exchange API"""
    try:
        headers = {
            'X-RapidAPI-Key': os.getenv('RAPIDAPI_KEY', '77b9100810msh57e8495de7c40b4p1e1cd1jsn003e11a5caa3'),
            'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
        }
        
        async with aiohttp.ClientSession() as session:
            # Test NY area for military aircraft
            url = "https://adsbexchange-com1.p.rapidapi.com/v2/lat/40.7589/lon/-73.9851/dist/500/"
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and 'ac' in data:
                        print(f"ADS-B Exchange aircraft found: {len(data['ac'])}")
                        
                        military_patterns = ['SPAR', 'SAM', 'REACH', 'ARMY', 'NAVY', 'USAF', 'USMC', 'USCG', 'JANET', 'RCH']
                        
                        for aircraft in data['ac']:
                            flight = aircraft.get('flight', '').strip()
                            if flight:
                                for pattern in military_patterns:
                                    if pattern in flight.upper():
                                        print(f"ADS-B MILITARY: {flight} - Lat: {aircraft.get('lat')} - Lon: {aircraft.get('lon')} - Alt: {aircraft.get('alt_baro')}")
                    else:
                        print("No aircraft data in ADS-B response")
                else:
                    print(f"ADS-B Exchange API error: {response.status}")
                    print(await response.text())
    except Exception as e:
        print(f"Error testing ADS-B Exchange: {e}")

if __name__ == "__main__":
    print("=== Testing Aircraft Detection APIs ===")
    print("\n1. Testing OpenSky Network...")
    asyncio.run(test_opensky_military())
    
    print("\n2. Testing ADS-B Exchange...")
    asyncio.run(test_adsb_exchange())