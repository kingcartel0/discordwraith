#!/usr/bin/env python3

import asyncio
import aiohttp
import json
from datetime import datetime

# Test military base detection functionality
class TestBaseDetection:
    def __init__(self):
        # Comprehensive military base codes and locations
        self.military_bases = {
            # Major Air Force Bases
            'KADW': {'name': 'Andrews AFB', 'coords': (38.8109, -76.8671), 'type': 'Air Force', 'country': 'USA'},
            'KEDW': {'name': 'Edwards AFB', 'coords': (34.9054, -117.8839), 'type': 'Air Force', 'country': 'USA'},
            'KWRI': {'name': 'Wright-Patterson AFB', 'coords': (39.8289, -84.0482), 'type': 'Air Force', 'country': 'USA'},
            'KNDZ': {'name': 'Nellis AFB', 'coords': (36.2362, -115.0342), 'type': 'Air Force', 'country': 'USA'},
            'KLUF': {'name': 'Luke AFB', 'coords': (33.5351, -112.3830), 'type': 'Air Force', 'country': 'USA'},
            'PHIK': {'name': 'Hickam AFB', 'coords': (21.3186, -157.9486), 'type': 'Air Force', 'country': 'USA'},
        }
    
    def calculate_distance(self, lat1, lon1, lat2, lon2):
        """Calculate distance between two coordinates in kilometers using Haversine formula"""
        import math
        
        # Convert latitude and longitude from degrees to radians
        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        # Radius of earth in kilometers
        r = 6371
        return c * r
    
    def identify_nearby_military_base(self, aircraft_lat, aircraft_lon, max_distance_km=100):
        """Identify the nearest military base to aircraft coordinates"""
        if not aircraft_lat or not aircraft_lon:
            return None
        
        try:
            # Convert to float if needed
            if isinstance(aircraft_lat, str):
                aircraft_lat = float(aircraft_lat)
            if isinstance(aircraft_lon, str):
                aircraft_lon = float(aircraft_lon)
        except (ValueError, TypeError):
            return None
        
        nearest_base = None
        min_distance = float('inf')
        
        for base_code, base_data in self.military_bases.items():
            base_lat, base_lon = base_data['coords']
            distance = self.calculate_distance(aircraft_lat, aircraft_lon, base_lat, base_lon)
            
            if distance < max_distance_km and distance < min_distance:
                min_distance = distance
                nearest_base = {
                    'code': base_code,
                    'name': base_data['name'],
                    'type': base_data['type'],
                    'country': base_data['country'],
                    'distance_km': round(distance, 1)
                }
        
        return nearest_base

async def test_current_aircraft():
    """Test with current military aircraft"""
    tester = TestBaseDetection()
    
    print("🧪 Testing Military Base Detection System")
    print("=" * 50)
    
    # Test with known coordinates near military bases
    test_cases = [
        ("Near Andrews AFB", 38.82, -76.85),
        ("Near Nellis AFB", 36.24, -115.03),
        ("Near Edwards AFB", 34.91, -117.88),
        ("Near Hickam AFB", 21.32, -157.95),
        ("Middle of Pacific", 30.0, -150.0),  # Should find no base
    ]
    
    for name, lat, lon in test_cases:
        base = tester.identify_nearby_military_base(lat, lon)
        if base:
            print(f"✅ {name}: Found {base['name']} ({base['code']}) - {base['distance_km']}km away")
        else:
            print(f"❌ {name}: No military base found within 50km")
    
    print("\n" + "=" * 50)
    
    # Test with real aircraft from OpenSky
    try:
        async with aiohttp.ClientSession() as session:
            url = "https://opensky-network.org/api/states/all"
            async with session.get(url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('states'):
                        print(f"📡 Checking {len(data['states'])} live aircraft for military base activity...")
                        
                        base_detections = 0
                        for state in data['states'][:20]:  # Check first 20 aircraft
                            if len(state) > 6 and state[6] and state[5]:  # Has coordinates
                                lat, lon = state[6], state[5]
                                callsign = state[1].strip() if state[1] else f"UNKNOWN_{state[0][-6:]}"
                                
                                base = tester.identify_nearby_military_base(lat, lon)
                                if base:
                                    base_detections += 1
                                    print(f"✈️  {callsign} near {base['name']} ({base['distance_km']}km)")
                        
                        if base_detections == 0:
                            print("ℹ️  No aircraft found within 50km of monitored military bases")
                        else:
                            print(f"🎯 Found {base_detections} aircraft near military bases")
                    else:
                        print("❌ No aircraft data received from OpenSky")
                else:
                    print(f"❌ OpenSky API returned status {response.status}")
    except Exception as e:
        print(f"❌ Error checking live aircraft: {e}")

if __name__ == "__main__":
    asyncio.run(test_current_aircraft())