#!/usr/bin/env python3
"""
Debug the full military aircraft detection chain
"""

import asyncio
import aiohttp
import os
import time

def full_military_detection(aircraft_data):
    """Test the complete is_military_aircraft logic"""
    try:
        callsign = str(aircraft_data.get('callsign', '')).upper().strip()
        icao24 = str(aircraft_data.get('icao24', '')).upper().strip()
        
        # Check that we have basic data
        if not callsign and not icao24:
            return False, "No callsign or ICAO24"
        
        if not callsign:
            callsign = ''
        if not icao24:
            icao24 = ''
        
        print(f"Testing aircraft: callsign='{callsign}', icao24='{icao24}'")
        
        # FIRST: Check for fresh real-time data (prevent stale aircraft like PETRO83)
        current_time = time.time()
        
        # Try multiple timestamp fields for compatibility
        last_seen = None
        timestamp_fields = ['last_seen', 'time', 'lastSeen', 'timestamp', 'updated', 'lastUpdate', 'last_contact', 'last_position_update']
        
        for field in timestamp_fields:
            if field in aircraft_data and aircraft_data[field] is not None:
                try:
                    last_seen = float(aircraft_data[field])
                    break
                except (ValueError, TypeError):
                    continue
        
        if last_seen is None:
            return False, "No valid timestamp found"
        
        # Exclude aircraft not seen in last 10 minutes (600 seconds)
        time_since_seen = current_time - last_seen
        if time_since_seen > 600:
            return False, f"Aircraft last seen {time_since_seen:.0f} seconds ago - too stale"
        
        # SECOND: Exclude test/training callsigns
        fake_test_patterns = [
            'TEST', 'DEMO', 'FAKE', 'DECOY', 'TRAINING', 'EXERCISE',
            'SIMULATION', 'SIM', 'MOCK', 'DRILL', 'PRACTICE',
            'BLADE', 'COBRA', 'GHOST', 'SHADOW', 'PHANTOM', 'VIPER',
            'EAGLE', 'HAWK', 'FALCON', 'THUNDER', 'LIGHTNING', 'STORM',
            'ALPHA', 'BRAVO', 'CHARLIE', 'DELTA', 'ECHO', 'FOXTROT',
            'GRZLY', 'PETRO'
        ]
        
        for fake_pattern in fake_test_patterns:
            if fake_pattern in callsign:
                return False, f"Excluded fake/test pattern: {fake_pattern}"
        
        # THIRD: Exclude civilian airlines
        civilian_patterns = [
            'AFR', 'AIR FRANCE', 'DLH', 'LUFTHANSA', 'BAW', 'BRITISH',
            'UAL', 'UNITED', 'AAL', 'AMERICAN', 'DAL', 'DELTA',
            'KLM', 'SWR', 'SWISS', 'ANA', 'JAL', 'CCA', 'CHINA',
            'SIA', 'SINGAPORE', 'THY', 'TURKISH', 'AFL', 'AEROFLOT',
            'EZY', 'EASYJET', 'RYR', 'RYANAIR', 'SAS', 'SCANDINAVIAN'
        ]
        
        for exclusion in civilian_patterns:
            if exclusion in callsign:
                return False, f"Excluded civilian airline: {exclusion}"
        
        # FOURTH: Check for military patterns
        authentic_military_patterns = {
            'RCH': True, 'SPAR': True, 'SAM': True, 'AF1': True, 'AF2': True,
            'CNV': True, 'C': True, 'JANET': True
        }
        
        for pattern, is_verified in authentic_military_patterns.items():
            if pattern in callsign:
                if pattern == 'SAM':
                    if callsign.startswith('SAM') and not callsign.startswith('SAMU'):
                        remaining = callsign[3:]
                        if remaining.isdigit() and 2 <= len(remaining) <= 3:
                            return True, f"SAM validation passed: {remaining}"
                elif pattern == 'SPAR':
                    if callsign.startswith('SPAR'):
                        remaining = callsign[4:]
                        if remaining.isdigit() and len(remaining) >= 2:
                            return True, f"SPAR validation passed: {remaining}"
                elif pattern == 'RCH' or pattern == 'REACH':
                    if callsign.startswith(('RCH', 'REACH')):
                        return True, f"REACH validation passed"
                elif pattern == 'C':
                    if callsign.startswith('C') and len(callsign) == 5:
                        remaining = callsign[1:]
                        if remaining.isdigit() and len(remaining) == 4:
                            return True, f"Coast Guard validation passed: {remaining}"
                else:
                    return True, f"Pattern {pattern} matched"
        
        # Check ICAO hex ranges
        verified_military_hex = [
            'AE', 'ADF',  # US Military
            'C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7',  # Canadian Military
        ]
        
        for hex_range in verified_military_hex:
            if icao24.startswith(hex_range):
                return True, f"Military ICAO hex range: {hex_range}"
        
        return False, "No military pattern matched"
        
    except Exception as e:
        return False, f"Error in detection: {e}"

async def test_live_data():
    """Test with live ADS-B Exchange data"""
    try:
        headers = {
            'X-RapidAPI-Key': '77b9100810msh57e8495de7c40b4p1e1cd1jsn003e11a5caa3',
            'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
        }
        
        async with aiohttp.ClientSession() as session:
            url = "https://adsbexchange-com1.p.rapidapi.com/v2/lat/40.7589/lon/-73.9851/dist/500/"
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and 'ac' in data:
                        print(f"Testing {len(data['ac'])} aircraft from ADS-B Exchange...")
                        
                        military_found = 0
                        for aircraft in data['ac'][:20]:  # Test first 20
                            aircraft_data = {
                                'icao24': aircraft.get('hex', ''),
                                'callsign': aircraft.get('flight', ''),
                                'latitude': aircraft.get('lat'),
                                'longitude': aircraft.get('lon'),
                                'altitude': aircraft.get('alt_baro'),
                                'velocity': aircraft.get('gs'),
                                'heading': aircraft.get('track'),
                                'last_seen': time.time(),  # Current time for testing
                                'source': 'ADS-B Exchange Premium'
                            }
                            
                            is_military, reason = full_military_detection(aircraft_data)
                            if is_military:
                                military_found += 1
                                print(f"✅ MILITARY: {aircraft_data['callsign']} - {reason}")
                            elif aircraft_data['callsign']:
                                print(f"❌ NOT MILITARY: {aircraft_data['callsign']} - {reason}")
                        
                        print(f"\nSUMMARY: Found {military_found} military aircraft out of first 20 tested")
                    else:
                        print("No aircraft data received")
                else:
                    print(f"API error: {response.status}")
    except Exception as e:
        print(f"Error testing live data: {e}")

if __name__ == "__main__":
    print("=== Testing Full Military Aircraft Detection Chain ===")
    asyncio.run(test_live_data())