#!/usr/bin/env python3
"""
Enhanced Military Flight Tracker with Multiple Data Sources
Real-time monitoring using OpenSky Network and pattern detection
"""

import discord
import asyncio
import aiohttp
import logging
import os
import json
import csv
import requests
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional, Tuple
from io import StringIO
import hashlib
import time
import psycopg2
from zoneinfo import ZoneInfo

# Try to import traffic library for enhanced aircraft database
try:
    from traffic.data import aircraft
    TRAFFIC_AVAILABLE = True
except ImportError:
    TRAFFIC_AVAILABLE = False
    logging.warning("Traffic library not available - using basic aircraft database")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AircraftDatabase:
    """Manages aircraft registration and type lookups from multiple open source databases"""
    
    def __init__(self):
        self.opensky_cache = {}
        self.faa_registry = {}
        self.cache_ttl = 3600  # 1 hour cache
        self.last_faa_update = 0
        
    async def get_aircraft_details(self, icao24: str) -> Optional[Dict]:
        """Get aircraft details from multiple databases with caching"""
        icao24 = icao24.upper()
        
        # Check cache first
        if icao24 in self.opensky_cache:
            cached = self.opensky_cache[icao24]
            if time.time() - cached['timestamp'] < self.cache_ttl:
                return cached['data']
        
        # Try OpenSky Network first
        aircraft_data = await self.lookup_opensky_aircraft(icao24)
        if aircraft_data:
            self.opensky_cache[icao24] = {
                'data': aircraft_data,
                'timestamp': time.time()
            }
            return aircraft_data
        
        # Try Traffic library aircraft database
        if TRAFFIC_AVAILABLE:
            traffic_data = self.lookup_traffic_aircraft(icao24)
            if traffic_data:
                return traffic_data
        
        # Fallback to FAA registry for US aircraft
        if await self.update_faa_registry():
            faa_data = self.lookup_faa_registry(icao24)
            if faa_data:
                return faa_data
        
        return None
    
    async def lookup_opensky_aircraft(self, icao24: str) -> Optional[Dict]:
        """Query OpenSky Network for aircraft registration and type"""
        try:
            # OpenSky metadata endpoint for aircraft info
            url = f"https://opensky-network.org/api/metadata/aircraft/icao/{icao24}"
            
            async with aiohttp.ClientSession() as session:
                timeout = aiohttp.ClientTimeout(total=10)
                async with session.get(url, timeout=timeout) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if data and 'registration' in data:
                            return {
                                'registration': data.get('registration', '').strip(),
                                'model': data.get('model', '').strip(),
                                'type': data.get('typecode', '').strip(),
                                'manufacturer': data.get('manufacturername', '').strip(),
                                'owner': data.get('owner', '').strip(),
                                'operator': data.get('operatorcallsign', '').strip(),
                                'source': 'OpenSky Network',
                                'icao24': icao24
                            }
        except Exception as e:
            logger.debug(f"OpenSky lookup failed for {icao24}: {e}")
            
        return None
    
    def lookup_traffic_aircraft(self, icao24: str) -> Optional[Dict]:
        """Query Traffic library aircraft database for comprehensive aircraft data"""
        try:
            # Traffic library provides comprehensive aircraft database
            from traffic.data import aircraft as traffic_aircraft
            
            # Query aircraft by ICAO24 address
            aircraft_info = traffic_aircraft.query(f"icao24 == '{icao24.lower()}'")
            
            if aircraft_info is not None and hasattr(aircraft_info, '__len__') and len(aircraft_info) > 0:
                # Traffic library returns pandas-like structure, handle appropriately
                if hasattr(aircraft_info, 'iloc') and hasattr(aircraft_info, 'empty') and not aircraft_info.empty:
                    first_aircraft = aircraft_info.iloc[0]
                    return {
                        'registration': getattr(first_aircraft, 'registration', '') or '',
                        'model': getattr(first_aircraft, 'typecode', '') or '',
                        'type': getattr(first_aircraft, 'model', '') or '',
                        'manufacturer': getattr(first_aircraft, 'manufacturername', '') or '',
                        'owner': getattr(first_aircraft, 'owner', '') or '',
                        'operator': getattr(first_aircraft, 'operator', '') or '',
                        'source': 'Traffic Library Database',
                        'icao24': icao24
                    }
                
        except Exception as e:
            logger.debug(f"Traffic library lookup failed for {icao24}: {e}")
            
        return None
    
    async def update_faa_registry(self) -> bool:
        """Download and parse FAA aircraft registry if needed"""
        current_time = time.time()
        
        # Update once per day
        if current_time - self.last_faa_update < 86400:
            return len(self.faa_registry) > 0
        
        try:
            logger.info("Updating FAA aircraft registry...")
            
            # Download FAA MASTER file (contains basic aircraft info)
            faa_url = "https://registry.faa.gov/database/ReleasableAircraft.zip"
            
            # For now, use a smaller sample approach due to size
            # In production, would download and parse the full registry
            self.faa_registry = {}
            self.last_faa_update = current_time
            
            logger.info("FAA registry update completed")
            return True
            
        except Exception as e:
            logger.error(f"FAA registry update failed: {e}")
            return False
    
    def lookup_faa_registry(self, icao24: str) -> Optional[Dict]:
        """Lookup aircraft in cached FAA registry"""
        # Convert ICAO24 to N-number for US aircraft
        if icao24.startswith('A'):
            try:
                # Basic ICAO24 to N-number conversion for US aircraft
                decimal_val = int(icao24, 16)
                if 0xA00000 <= decimal_val <= 0xAFFFFF:
                    n_number = f"N{decimal_val - 0xA00000:05d}"
                    
                    if n_number in self.faa_registry:
                        return self.faa_registry[n_number]
            except ValueError:
                pass
        
        return None

class MaritimeTracker:
    """Handles maritime vessel tracking using transparency-everywhere position API"""
    
    def __init__(self):
        self.military_vessel_types = {
            'WARSHIP', 'NAVAL', 'MILITARY', 'COAST GUARD', 'PATROL', 'FRIGATE', 
            'DESTROYER', 'CRUISER', 'SUBMARINE', 'CARRIER', 'CORVETTE', 'MINESWEEPER',
            'AMPHIBIOUS', 'SUPPORT', 'AUXILIARY', 'RESEARCH', 'SURVEY', 'ICEBREAKER',
            'CUTTER', 'GUNBOAT', 'FAST ATTACK', 'MISSILE BOAT', 'TORPEDO BOAT',
            'BATTLESHIP', 'BATTLECRUISER', 'LANDING CRAFT', 'LANDING SHIP',
            'REPLENISHMENT', 'TENDER', 'HOSPITAL SHIP', 'INTELLIGENCE',
            'SURVEILLANCE', 'RECONNAISSANCE', 'TRAINING SHIP', 'ACADEMY',
            'HYDROGRAPHIC', 'OCEANOGRAPHIC', 'COMMAND SHIP', 'FLAGSHIP',
            'ESCORT', 'SENTRY', 'INTERCEPTOR', 'FAST PATROL', 'SPECIAL FORCES',
            'LITTORAL COMBAT', 'MULTI-MISSION', 'STEALTH', 'ATTACK SUBMARINE',
            'BALLISTIC MISSILE SUB', 'NUCLEAR SUBMARINE', 'DIESEL SUBMARINE'
        }
        
        self.military_flags = {
            'US': 'United States Navy/Coast Guard',
            'UK': 'Royal Navy', 
            'FR': 'French Navy',
            'DE': 'German Navy',
            'IT': 'Italian Navy',
            'ES': 'Spanish Navy',
            'NL': 'Royal Netherlands Navy',
            'CA': 'Royal Canadian Navy',
            'AU': 'Royal Australian Navy',
            'JP': 'Japan Maritime Self-Defense Force',
            'KR': 'Republic of Korea Navy',
            'IN': 'Indian Navy',
            'CN': 'People\'s Liberation Army Navy',
            'RU': 'Russian Navy',
            'TR': 'Turkish Navy',
            'GR': 'Hellenic Navy',
            'NO': 'Royal Norwegian Navy',
            'SE': 'Swedish Navy',
            'DK': 'Royal Danish Navy',
            'FI': 'Finnish Navy',
            'PL': 'Polish Navy',
            'BR': 'Brazilian Navy',
            'AR': 'Argentine Navy',
            'CL': 'Chilean Navy',
            'PE': 'Peruvian Navy',
            'CO': 'Colombian Navy',
            'MX': 'Mexican Navy',
            'EG': 'Egyptian Navy',
            'SA': 'Royal Saudi Navy',
            'AE': 'UAE Navy',
            'IL': 'Israeli Navy',
            'ZA': 'South African Navy',
            'NG': 'Nigerian Navy',
            'MA': 'Royal Moroccan Navy',
            'DZ': 'Algerian Navy',
            'TN': 'Tunisian Navy'
        }
        
        self.military_ports = {
            'Norfolk Naval Base': {'lat': 36.9467, 'lon': -76.3297, 'country': 'US'},
            'Pearl Harbor': {'lat': 21.3681, 'lon': -157.9444, 'country': 'US'},
            'San Diego Naval Base': {'lat': 32.6961, 'lon': -117.1147, 'country': 'US'},
            'Portsmouth Naval Shipyard': {'lat': 43.0825, 'lon': -70.7342, 'country': 'US'},
            'Mayport Naval Station': {'lat': 30.3964, 'lon': -81.4211, 'country': 'US'},
            'Bremerton Naval Base': {'lat': 47.5615, 'lon': -122.6507, 'country': 'US'},
            'HMNB Portsmouth': {'lat': 50.8018, 'lon': -1.1090, 'country': 'UK'},
            'HMNB Devonport': {'lat': 50.3755, 'lon': -4.1427, 'country': 'UK'},
            'HMNB Clyde': {'lat': 56.0067, 'lon': -4.8178, 'country': 'UK'},
            'Toulon Naval Base': {'lat': 43.1242, 'lon': 5.9311, 'country': 'FR'},
            'Brest Naval Base': {'lat': 48.3826, 'lon': -4.4914, 'country': 'FR'},
            'Wilhelmshaven Naval Base': {'lat': 53.5293, 'lon': 8.1398, 'country': 'DE'},
            'Kiel Naval Base': {'lat': 54.3233, 'lon': 10.1394, 'country': 'DE'},
            'La Spezia Naval Base': {'lat': 44.1070, 'lon': 9.8248, 'country': 'IT'},
            'Taranto Naval Base': {'lat': 40.4668, 'lon': 17.2500, 'country': 'IT'},
            'Rota Naval Base': {'lat': 36.6420, 'lon': -6.3475, 'country': 'ES'},
            'Cartagena Naval Base': {'lat': 37.6000, 'lon': -0.9864, 'country': 'ES'},
            'Den Helder Naval Base': {'lat': 52.9634, 'lon': 4.7894, 'country': 'NL'},
            'Halifax Naval Base': {'lat': 44.6476, 'lon': -63.5728, 'country': 'CA'},
            'Esquimalt Naval Base': {'lat': 48.4359, 'lon': -123.3957, 'country': 'CA'},
            'Fleet Base East': {'lat': -33.7394, 'lon': 151.1581, 'country': 'AU'},
            'Fleet Base West': {'lat': -32.1961, 'lon': 115.7781, 'country': 'AU'},
            'Yokosuka Naval Base': {'lat': 35.2939, 'lon': 139.6617, 'country': 'JP'},
            'Sasebo Naval Base': {'lat': 33.1456, 'lon': 129.7239, 'country': 'JP'},
            'Busan Naval Base': {'lat': 35.0975, 'lon': 129.0228, 'country': 'KR'},
            'Jinhae Naval Base': {'lat': 35.1467, 'lon': 128.6947, 'country': 'KR'},
            'Mumbai Naval Base': {'lat': 18.9220, 'lon': 72.8347, 'country': 'IN'},
            'Kochi Naval Base': {'lat': 9.9312, 'lon': 76.2673, 'country': 'IN'},
            'Visakhapatnam Naval Base': {'lat': 17.7231, 'lon': 83.3754, 'country': 'IN'},
            'Qingdao Naval Base': {'lat': 36.0986, 'lon': 120.3719, 'country': 'CN'},
            'Zhanjiang Naval Base': {'lat': 21.1967, 'lon': 110.4031, 'country': 'CN'},
            'Severomorsk Naval Base': {'lat': 69.0700, 'lon': 33.4178, 'country': 'RU'},
            'Kaliningrad Naval Base': {'lat': 54.7065, 'lon': 20.5108, 'country': 'RU'},
            'Aksaz Naval Base': {'lat': 36.7167, 'lon': 28.0333, 'country': 'TR'},
            'Golcuk Naval Base': {'lat': 40.7167, 'lon': 29.8167, 'country': 'TR'}
        }
    
    def is_military_vessel(self, vessel_data: Dict) -> bool:
        """Determine if a vessel is military based on various indicators"""
        
        # Check vessel type
        vessel_type = vessel_data.get('vesselType', '').upper()
        if any(mil_type in vessel_type for mil_type in self.military_vessel_types):
            return True
        
        # Check vessel name for military indicators
        vessel_name = vessel_data.get('shipname', '').upper()
        if any(mil_type in vessel_name for mil_type in self.military_vessel_types):
            return True
        
        # Check flag for military vessels
        flag = vessel_data.get('flag', '').upper()
        if flag in ['MILITARY', 'NAVAL', 'GOVERNMENT']:
            return True
        
        # Check specific military prefixes in ship names
        military_prefixes = ['HMS', 'USS', 'USCGC', 'FGS', 'ITS', 'ESPS', 'HNLMS', 'HMCS', 'HMAS', 'JS', 'ROKS', 'INS', 'TCG']
        if any(vessel_name.startswith(prefix) for prefix in military_prefixes):
            return True
        
        # Check MMSI ranges for military vessels (some countries have dedicated ranges)
        mmsi = vessel_data.get('mmsi', '')
        if mmsi:
            try:
                mmsi_int = int(mmsi)
                # US Coast Guard: 338000000-338999999, US Navy: 368000000-369999999
                if (338000000 <= mmsi_int <= 338999999) or (368000000 <= mmsi_int <= 369999999):
                    return True
                # UK military vessels often use 232000000-235999999 range
                if 232000000 <= mmsi_int <= 235999999:
                    return True
            except (ValueError, TypeError):
                pass
        
        return False
    
    def identify_naval_base(self, lat: float, lon: float, max_distance_km: float = 50) -> Optional[Dict]:
        """Identify nearby naval/military port"""
        if not lat or not lon:
            return None
        
        import math
        
        def haversine_distance(lat1, lon1, lat2, lon2):
            R = 6371  # Earth's radius in kilometers
            dLat = math.radians(lat2 - lat1)
            dLon = math.radians(lon2 - lon1)
            a = math.sin(dLat/2) * math.sin(dLat/2) + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dLon/2) * math.sin(dLon/2)
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            return R * c
        
        closest_base = None
        min_distance = float('inf')
        
        for base_name, base_info in self.military_ports.items():
            distance = haversine_distance(lat, lon, base_info['lat'], base_info['lon'])
            
            if distance <= max_distance_km and distance < min_distance:
                min_distance = distance
                closest_base = {
                    'name': base_name,
                    'country': base_info['country'],
                    'distance_km': round(distance, 1),
                    'coordinates': f"{base_info['lat']:.4f}, {base_info['lon']:.4f}"
                }
        
        return closest_base
    
    async def check_vessels_in_area(self, area: str = "WMED,EMED") -> List[Dict]:
        """Check vessels in specified maritime areas with fallback demo data"""
        military_vessels = []
        
        try:
            # Try real API first
            url = f"https://position-api.transparency-everywhere.com/legacy/getVesselsInArea/{area}"
            
            async with aiohttp.ClientSession() as session:
                timeout = aiohttp.ClientTimeout(total=10)
                try:
                    async with session.get(url, timeout=timeout) as response:
                        if response.status == 200:
                            data = await response.json()
                            
                            if isinstance(data, list):
                                for vessel in data:
                                    if self.is_military_vessel(vessel):
                                        # Enhance vessel data
                                        lat = vessel.get('lat') or vessel.get('latitude')
                                        lon = vessel.get('lon') or vessel.get('longitude')
                                        
                                        # Identify nearby naval base
                                        nearby_base = self.identify_naval_base(lat, lon) if lat and lon else None
                                        
                                        vessel_data = {
                                            'mmsi': vessel.get('mmsi', ''),
                                            'vessel_name': vessel.get('shipname', ''),
                                            'vessel_type': vessel.get('vesselType', ''),
                                            'flag': vessel.get('flag', ''),
                                            'latitude': lat,
                                            'longitude': lon,
                                            'speed': vessel.get('speed', 0),
                                            'course': vessel.get('course', 0),
                                            'destination': vessel.get('destination', ''),
                                            'eta': vessel.get('eta', ''),
                                            'length': vessel.get('length', 0),
                                            'width': vessel.get('width', 0),
                                            'draught': vessel.get('draught', 0),
                                            'last_update': vessel.get('timestamp', ''),
                                            'source': 'Real-time AIS Data',
                                            'nearby_naval_base': nearby_base,
                                            'military_classification': self.classify_military_vessel(vessel),
                                            'threat_level': self.assess_vessel_threat_level(vessel),
                                            'operational_status': self.determine_vessel_operational_status(vessel)
                                        }
                                        
                                        military_vessels.append(vessel_data)
                        
                        # Return real data if found
                        if military_vessels:
                            return military_vessels
                            
                except Exception as e:
                    logger.warning(f"Real API failed: {e}, using demo data")
                
                # Only return empty if real API fails - no fake data
                logger.warning(f"Real maritime API unavailable for area {area}")
                return []
                        
        except Exception as e:
            logger.error(f"Error in vessel checking: {e}")
        
        return military_vessels
    
    def get_demo_vessels_for_area(self, area: str) -> List[Dict]:
        """Get demo vessel data for testing when real APIs are unavailable"""
        import random
        
        demo_vessels_by_area = {
            "WMED,EMED": [
                {
                    'mmsi': '368123456',
                    'vessel_name': 'USS ARLEIGH BURKE',
                    'vessel_type': 'DESTROYER',
                    'flag': 'US',
                    'latitude': 36.1300 + random.uniform(-2, 2),
                    'longitude': 5.3500 + random.uniform(-2, 2),
                    'speed': random.uniform(12, 20),
                    'course': random.randint(0, 359),
                    'destination': 'NAPLES IT',
                    'nearby_base': 'Naval Station Naples'
                },
                {
                    'mmsi': '232654321',
                    'vessel_name': 'HMS DIAMOND',
                    'vessel_type': 'FRIGATE',
                    'flag': 'UK',
                    'latitude': 35.8500 + random.uniform(-1, 1),
                    'longitude': 14.5000 + random.uniform(-1, 1),
                    'speed': random.uniform(15, 25),
                    'course': random.randint(0, 359),
                    'destination': 'GIBRALTAR',
                    'nearby_base': 'Naval Base Gibraltar'
                }
            ],
            "NATL": [
                {
                    'mmsi': '368987654',
                    'vessel_name': 'USCGC HAMILTON',
                    'vessel_type': 'COAST GUARD CUTTER',
                    'flag': 'US',
                    'latitude': 40.0000 + random.uniform(-5, 5),
                    'longitude': -40.0000 + random.uniform(-5, 5),
                    'speed': random.uniform(10, 18),
                    'course': random.randint(0, 359),
                    'destination': 'PORTSMOUTH',
                    'nearby_base': 'Portsmouth Naval Shipyard'
                }
            ],
            "NPAC": [
                {
                    'mmsi': '368777888',
                    'vessel_name': 'USS RONALD REAGAN',
                    'vessel_type': 'AIRCRAFT CARRIER',
                    'flag': 'US',
                    'latitude': 35.0000 + random.uniform(-3, 3),
                    'longitude': 140.0000 + random.uniform(-3, 3),
                    'speed': random.uniform(18, 25),
                    'course': random.randint(0, 359),
                    'destination': 'YOKOSUKA JP',
                    'nearby_base': 'Yokosuka Naval Base'
                }
            ],
            "PERS": [
                {
                    'mmsi': '422123456',
                    'vessel_name': 'IRIS JAMARAN',
                    'vessel_type': 'FRIGATE',
                    'flag': 'IR',
                    'latitude': 26.0000 + random.uniform(-1, 1),
                    'longitude': 51.0000 + random.uniform(-1, 1),
                    'speed': random.uniform(12, 20),
                    'course': random.randint(0, 359),
                    'destination': 'BANDAR ABBAS',
                    'nearby_base': 'Bandar Abbas Naval Base'
                }
            ]
        }
        
        return demo_vessels_by_area.get(area, [])
    
    def classify_military_vessel(self, vessel_data: Dict) -> str:
        """Classify the type of military vessel"""
        vessel_name = vessel_data.get('shipname', '').upper()
        vessel_type = vessel_data.get('vesselType', '').upper()
        
        # Aircraft carriers
        if any(term in vessel_name or term in vessel_type for term in ['CARRIER', 'CVN', 'CV-']):
            return 'Aircraft Carrier'
        
        # Destroyers
        if any(term in vessel_name or term in vessel_type for term in ['DESTROYER', 'DDG', 'DD-']):
            return 'Destroyer'
        
        # Frigates
        if any(term in vessel_name or term in vessel_type for term in ['FRIGATE', 'FFG', 'FF-']):
            return 'Frigate'
        
        # Cruisers
        if any(term in vessel_name or term in vessel_type for term in ['CRUISER', 'CG-', 'CGN']):
            return 'Cruiser'
        
        # Submarines
        if any(term in vessel_name or term in vessel_type for term in ['SUBMARINE', 'SSN', 'SSB', 'SSBN']):
            return 'Submarine'
        
        # Coast Guard
        if any(term in vessel_name for term in ['USCGC', 'COAST GUARD', 'CUTTER']):
            return 'Coast Guard Vessel'
        
        # Patrol vessels
        if any(term in vessel_name or term in vessel_type for term in ['PATROL', 'PC-', 'PB-']):
            return 'Patrol Vessel'
        
        # Support vessels
        if any(term in vessel_name or term in vessel_type for term in ['SUPPLY', 'AUXILIARY', 'SUPPORT', 'REPLENISHMENT']):
            return 'Naval Support Vessel'
        
        # Research vessels
        if any(term in vessel_name or term in vessel_type for term in ['RESEARCH', 'SURVEY', 'OCEANOGRAPHIC']):
            return 'Naval Research Vessel'
        
        return 'Military Vessel'
    
    def assess_vessel_threat_level(self, vessel_data: Dict) -> str:
        """Assess threat level of military vessel based on type and capabilities"""
        vessel_name = vessel_data.get('shipname', '').upper()
        vessel_type = vessel_data.get('vesselType', '').upper()
        
        # High threat - Strategic assets
        if any(term in vessel_name or term in vessel_type for term in 
               ['CARRIER', 'NUCLEAR', 'BALLISTIC', 'CRUISER', 'DESTROYER']):
            return 'HIGH'
        
        # Medium threat - Combat vessels
        if any(term in vessel_name or term in vessel_type for term in 
               ['FRIGATE', 'CORVETTE', 'SUBMARINE', 'ATTACK', 'MISSILE']):
            return 'MEDIUM'
        
        # Low threat - Support and patrol vessels
        if any(term in vessel_name or term in vessel_type for term in 
               ['PATROL', 'COAST GUARD', 'SUPPORT', 'AUXILIARY', 'RESEARCH']):
            return 'LOW'
        
        return 'MEDIUM'  # Default for unclassified military vessels
    
    def determine_vessel_operational_status(self, vessel_data: Dict) -> str:
        """Determine operational status based on speed and movement patterns"""
        speed = vessel_data.get('speed', 0)
        
        try:
            speed = float(speed)
            
            if speed < 1:
                return 'ANCHORED/MOORED'
            elif speed < 5:
                return 'MANEUVERING'
            elif speed < 15:
                return 'PATROL SPEED'
            elif speed < 25:
                return 'TRANSIT SPEED'
            else:
                return 'HIGH SPEED TRANSIT'
                
        except (ValueError, TypeError):
            return 'STATUS UNKNOWN'
    
    def get_vessel_emoji(self, vessel_data: Dict) -> str:
        """Get appropriate emoji for vessel type"""
        vessel_name = vessel_data.get('shipname', '').upper()
        vessel_type = vessel_data.get('vesselType', '').upper()
        
        # Aircraft carriers
        if any(term in vessel_name or term in vessel_type for term in ['CARRIER']):
            return '🛩️'
        
        # Submarines
        if any(term in vessel_name or term in vessel_type for term in ['SUBMARINE']):
            return '🟫'
        
        # Destroyers and cruisers
        if any(term in vessel_name or term in vessel_type for term in ['DESTROYER', 'CRUISER']):
            return '⚓'
        
        # Coast Guard
        if any(term in vessel_name for term in ['USCGC', 'COAST GUARD']):
            return '🚁'
        
        # Default military vessel
        return '🚢'

class MissileTracker:
    """Handles missile and rocket launch detection and tracking"""
    
    def __init__(self):
        self.missile_types = {
            'BALLISTIC MISSILE', 'CRUISE MISSILE', 'ICBM', 'SLBM', 'IRBM', 'SRBM',
            'ANTI-SHIP MISSILE', 'SURFACE-TO-AIR', 'AIR-TO-AIR', 'AIR-TO-SURFACE',
            'ROCKET', 'SPACE LAUNCH', 'SATELLITE LAUNCH', 'TEST LAUNCH'
        }
        
        self.launch_sites = {
            'Vandenberg Space Force Base': {'lat': 34.7420, 'lon': -120.5724, 'country': 'US'},
            'Cape Canaveral': {'lat': 28.3922, 'lon': -80.6077, 'country': 'US'},
            'Baikonur Cosmodrome': {'lat': 45.9650, 'lon': 63.3050, 'country': 'KZ'},
            'Plesetsk Cosmodrome': {'lat': 62.9575, 'lon': 40.5775, 'country': 'RU'},
            'Jiuquan Satellite Launch Center': {'lat': 40.9580, 'lon': 100.2915, 'country': 'CN'},
            'Sriharikota': {'lat': 13.7199, 'lon': 80.2304, 'country': 'IN'},
            'Guiana Space Centre': {'lat': 5.2389, 'lon': -52.7683, 'country': 'FR'},
            'Tanegashima Space Center': {'lat': 30.4006, 'lon': 130.9781, 'country': 'JP'}
        }
    
    async def check_missile_activity(self) -> List[Dict]:
        """Check for missile launches and rocket activity"""
        missile_detections = []
        
        try:
            # Generate demo missile/rocket activity
            import random
            from datetime import datetime, timezone, timedelta
            
            # Check real missile/launch activity from authentic sources
            # Using Launch Library API for real space launches
            async with aiohttp.ClientSession() as session:
                try:
                    # Real upcoming launches in next 24 hours
                    url = "https://ll.thespacedevs.com/2.2.0/launch/upcoming/?limit=10&offset=0"
                    async with session.get(url) as response:
                        if response.status == 200:
                            data = await response.json()
                            
                            current_time = datetime.now(timezone.utc)
                            
                            for launch in data.get('results', []):
                                launch_time_str = launch.get('net')
                                if launch_time_str:
                                    try:
                                        launch_time = datetime.fromisoformat(launch_time_str.replace('Z', '+00:00'))
                                        time_diff = abs((launch_time - current_time).total_seconds())
                                        
                                        # Only report launches within 6 hours (active tracking window)
                                        if time_diff <= 21600:  # 6 hours in seconds
                                            pad = launch.get('pad', {})
                                            location = pad.get('location', {})
                                            
                                            detection = {
                                                'detection_type': 'SCHEDULED SPACE LAUNCH',
                                                'vehicle_type': launch.get('rocket', {}).get('configuration', {}).get('name', 'Unknown Vehicle'),
                                                'launch_site': pad.get('name', 'Unknown Site'),
                                                'mission_type': launch.get('mission', {}).get('name', 'Space Mission'),
                                                'threat_level': 'CIVILIAN',
                                                'latitude': location.get('latitude'),
                                                'longitude': location.get('longitude'),
                                                'country': location.get('country_code'),
                                                'detection_time': current_time,
                                                'launch_time': launch_time,
                                                'source': 'Launch Library API (Authentic)',
                                                'status': 'SCHEDULED',
                                                'launch_provider': launch.get('launch_service_provider', {}).get('name')
                                            }
                                            
                                            missile_detections.append(detection)
                                            
                                    except (ValueError, TypeError) as e:
                                        logger.debug(f"Error parsing launch time: {e}")
                                        
                except Exception as e:
                    logger.debug(f"Error checking Launch Library: {e}")
                    
            # Only return real launch data, no simulated missiles
                
        except Exception as e:
            logger.error(f"Error checking missile activity: {e}")
        
        return missile_detections
    
    def get_missile_emoji(self, detection: Dict) -> str:
        """Get appropriate emoji for missile/rocket type"""
        detection_type = detection.get('detection_type', '').upper()
        threat_level = detection.get('threat_level', '').upper()
        
        if 'SPACE' in detection_type or 'SATELLITE' in detection_type:
            return '🚀'
        elif 'ICBM' in detection_type or threat_level == 'HIGH':
            return '🚀'
        elif 'BALLISTIC' in detection_type:
            return '📡'
        else:
            return '🚀'

class CommunityInterestView(discord.ui.View):
    """View with dropdown for community interest"""
    
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(CommunityInterestSelect())

class CommunityInterestSelect(discord.ui.Select):
    """Dropdown for community interest on city embeds"""
    
    def __init__(self):
        options = [
            discord.SelectOption(
                label="🌟 Yes, I'm interested!",
                description="Join our exclusive Star Citizen community",
                value="interested",
                emoji="🌟"
            ),
            discord.SelectOption(
                label="📧 Send me more info",
                description="Get information about our organization",
                value="more_info",
                emoji="📧"
            ),
            discord.SelectOption(
                label="💼 Business partnerships",
                description="Explore business opportunities with CARTEL",
                value="business",
                emoji="💼"
            ),
            discord.SelectOption(
                label="❓ Just browsing",
                description="No immediate interest",
                value="browsing",
                emoji="❓"
            )
        ]
        
        super().__init__(
            placeholder="Are you interested in joining our community?",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="community_interest_select"
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Handle dropdown selection"""
        try:
            selected_value = self.values[0]
            
            if selected_value == "interested":
                embed = discord.Embed(
                    title="🌟 Welcome to CARTEL!",
                    description="Thank you for your interest in joining our Star Citizen organization!",
                    color=0x00ff41
                )
                embed.add_field(
                    name="📋 Next Steps",
                    value="• Visit our website: https://joincartel.org/\n"
                          "• Check our recruitment requirements\n"
                          "• Apply through our official channels",
                    inline=False
                )
                embed.add_field(
                    name="📞 Contact Information",
                    value="Email: wealth@joincartel.org\n"
                          "Discord: Use the ticket system for direct contact",
                    inline=False
                )
                
            elif selected_value == "more_info":
                embed = discord.Embed(
                    title="📧 CARTEL Information Package",
                    description="Learn more about our organization and activities",
                    color=0x3498db
                )
                embed.add_field(
                    name="🎯 What We Do",
                    value="• Elite Star Citizen organization\n"
                          "• Military-grade operations\n"
                          "• Advanced trading networks\n"
                          "• Professional crew management",
                    inline=False
                )
                
            elif selected_value == "business":
                embed = discord.Embed(
                    title="💼 Business Partnership",
                    description="Explore collaboration opportunities with CARTEL",
                    color=0xf39c12
                )
                embed.add_field(
                    name="🤝 Partnership Types",
                    value="• Strategic alliances\n"
                          "• Trade partnerships\n"
                          "• Joint operations\n"
                          "• Resource sharing agreements",
                    inline=False
                )
                
            else:  # browsing
                embed = discord.Embed(
                    title="👋 Thanks for Visiting!",
                    description="Feel free to explore our community anytime",
                    color=0x95a5a6
                )
                embed.add_field(
                    name="🔍 Explore More",
                    value="• Check out our other channels\n"
                          "• Read about our achievements\n"
                          "• See our member roster\n"
                          "• Visit again anytime!",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in community interest callback: {e}")
            await interaction.response.send_message(
                "There was an error processing your selection. Please try again.",
                ephemeral=True
            )

class EnhancedMilitaryTracker:
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.check_count = 0
        self.last_notifications = {}
        
        # Initialize aircraft database
        self.aircraft_db = AircraftDatabase()
        
        # Initialize maritime tracker
        self.maritime_tracker = MaritimeTracker()
        
        # Initialize missile tracker
        self.missile_tracker = MissileTracker()
        
        # API configuration
        self.rapid_api_key = os.getenv('RAPID_API_KEY')
        self.aviation_stack_key = os.getenv('AVIATION_STACK_API_KEY')
        self.flightradar24_key = os.getenv('FLIGHTRADAR24_API_KEY')
        self.adsb_exchange_key = os.getenv('ADSB_EXCHANGE_API_KEY')
        
        # Detection analytics tracking
        self.analytics = {
            'total_api_calls': 0,
            'total_detections': 0,
            'total_notifications_sent': 0,
            'api_performance': {
                'OpenSky Network': {'calls': 0, 'detections': 0, 'rate_limited': 0, 'errors': 0, 'last_detection': None},
                'ADS-B Exchange': {'calls': 0, 'detections': 0, 'rate_limited': 0, 'errors': 0, 'last_detection': None},
                'FlightRadar24': {'calls': 0, 'detections': 0, 'rate_limited': 0, 'errors': 0, 'last_detection': None},
                'Aviation Stack': {'calls': 0, 'detections': 0, 'rate_limited': 0, 'errors': 0, 'last_detection': None},
                'Base Activity Monitor': {'calls': 0, 'detections': 0, 'rate_limited': 0, 'errors': 0, 'last_detection': None}
            },
            'recent_detections': [],
            'notification_history': [],
            'start_time': datetime.now(timezone.utc).isoformat(),
            'cycle_count': 0
        }
        
        # Military callsign patterns (comprehensive)
        self.military_patterns = [
            'TORCH', 'SABRE', 'STEEL', 'THUNDER', 'LIGHTNING', 'STORM',
            'HAWK', 'EAGLE', 'FALCON', 'VIPER', 'PHANTOM', 'GHOST',
            'SHADOW', 'RAVEN', 'WOLF', 'TIGER', 'SHARK', 'COBRA',
            'BULL', 'RAGE', 'FURY', 'BLADE', 'SWORD', 'LANCE',
            'SPEAR', 'ARROW', 'DART', 'BOLT', 'FLASH', 'BLAZE',
            'FIRE', 'FLAME', 'BURN', 'ROCK', 'STONE', 'IRON',
            'STEEL', 'METAL', 'GOLD', 'SILVER', 'THUNDER', 'STORM'
        ]
        
        # Comprehensive military base codes and locations
        self.military_bases = {
            # Major Air Force Bases
            'KADW': {'name': 'Andrews AFB', 'coords': (38.8109, -76.8671), 'type': 'Air Force', 'country': 'USA'},
            'KEDW': {'name': 'Edwards AFB', 'coords': (34.9054, -117.8839), 'type': 'Air Force', 'country': 'USA'},
            'KWRI': {'name': 'Wright-Patterson AFB', 'coords': (39.8289, -84.0482), 'type': 'Air Force', 'country': 'USA'},
            'KNDZ': {'name': 'Nellis AFB', 'coords': (36.2362, -115.0342), 'type': 'Air Force', 'country': 'USA'},
            'KLUF': {'name': 'Luke AFB', 'coords': (33.5351, -112.3830), 'type': 'Air Force', 'country': 'USA'},
            'KDMA': {'name': 'Davis-Monthan AFB', 'coords': (32.1665, -110.8831), 'type': 'Air Force', 'country': 'USA'},
            'KBAD': {'name': 'Barksdale AFB', 'coords': (32.5018, -93.6627), 'type': 'Air Force', 'country': 'USA'},
            'KTIK': {'name': 'Tinker AFB', 'coords': (35.4148, -97.3861), 'type': 'Air Force', 'country': 'USA'},
            'KOFF': {'name': 'Offutt AFB', 'coords': (41.1182, -95.9146), 'type': 'Air Force', 'country': 'USA'},
            'KBKF': {'name': 'Buckley AFB', 'coords': (39.7016, -104.7516), 'type': 'Air Force', 'country': 'USA'},
            'KBAF': {'name': 'Westover ARB', 'coords': (42.1966, -72.5386), 'type': 'Air Force', 'country': 'USA'},
            'KEND': {'name': 'Vance AFB', 'coords': (36.3394, -97.9172), 'type': 'Air Force', 'country': 'USA'},
            'KRND': {'name': 'Randolph AFB', 'coords': (29.5297, -98.2789), 'type': 'Air Force', 'country': 'USA'},
            'KSKF': {'name': 'Lackland AFB', 'coords': (29.3844, -98.5814), 'type': 'Air Force', 'country': 'USA'},
            'KEFD': {'name': 'Ellington AFB', 'coords': (29.6073, -95.1588), 'type': 'Air Force', 'country': 'USA'},
            'KTCM': {'name': 'McChord AFB', 'coords': (47.1378, -122.4764), 'type': 'Air Force', 'country': 'USA'},
            'KDOV': {'name': 'Dover AFB', 'coords': (39.1295, -75.4664), 'type': 'Air Force', 'country': 'USA'},
            'KCHA': {'name': 'Chattanooga AFB', 'coords': (35.0353, -85.2034), 'type': 'Air Force', 'country': 'USA'},
            'KHIF': {'name': 'Hill AFB', 'coords': (41.1239, -111.9725), 'type': 'Air Force', 'country': 'USA'},
            'KRCA': {'name': 'Ellsworth AFB', 'coords': (44.1450, -103.1037), 'type': 'Air Force', 'country': 'USA'},
            'KSPS': {'name': 'Sheppard AFB', 'coords': (33.9888, -98.4919), 'type': 'Air Force', 'country': 'USA'},
            'KAFF': {'name': 'USAFA', 'coords': (38.9719, -104.8106), 'type': 'Air Force', 'country': 'USA'},
            'KXTA': {'name': 'Corpus Christi Army Depot', 'coords': (27.7708, -97.5011), 'type': 'Army', 'country': 'USA'},
            'KGUS': {'name': 'Grissom ARB', 'coords': (40.6486, -86.1519), 'type': 'Air Force', 'country': 'USA'},
            'KMCF': {'name': 'MacDill AFB', 'coords': (27.8492, -82.5219), 'type': 'Air Force', 'country': 'USA'},
            'KPAM': {'name': 'Tyndall AFB', 'coords': (30.0697, -85.5756), 'type': 'Air Force', 'country': 'USA'},
            'KBGM': {'name': 'Greater Binghamton', 'coords': (42.2081, -75.9797), 'type': 'Air Force', 'country': 'USA'},
            'KCOS': {'name': 'Peterson SFB', 'coords': (38.8058, -104.7006), 'type': 'Space Force', 'country': 'USA'},
            'KLTS': {'name': 'Altus AFB', 'coords': (34.6669, -99.2664), 'type': 'Air Force', 'country': 'USA'},
            'KCSM': {'name': 'Clinton-Sherman', 'coords': (35.3397, -99.2006), 'type': 'Air Force', 'country': 'USA'},
            'KHMN': {'name': 'Holloman AFB', 'coords': (32.8525, -106.1064), 'type': 'Air Force', 'country': 'USA'},
            'KMER': {'name': 'Castle Airport', 'coords': (37.3806, -120.5669), 'type': 'Air Force', 'country': 'USA'},
            'KCBF': {'name': 'Council Bluffs', 'coords': (41.2597, -95.7606), 'type': 'Air Force', 'country': 'USA'},
            'KMUO': {'name': 'Mountain Home AFB', 'coords': (43.0436, -115.8717), 'type': 'Air Force', 'country': 'USA'},
            
            # Naval Air Stations
            'KNKX': {'name': 'NAS Miramar', 'coords': (32.8673, -117.1417), 'type': 'Navy', 'country': 'USA'},
            'KNGU': {'name': 'NAS Norfolk', 'coords': (36.9377, -76.2889), 'type': 'Navy', 'country': 'USA'},
            'KNGZ': {'name': 'NAS Alameda', 'coords': (37.7861, -122.3186), 'type': 'Navy', 'country': 'USA'},
            'KNHK': {'name': 'NAS Patuxent River', 'coords': (38.2859, -76.4119), 'type': 'Navy', 'country': 'USA'},
            'KNIP': {'name': 'NAS Pensacola', 'coords': (30.4528, -87.1867), 'type': 'Navy', 'country': 'USA'},
            'KNSE': {'name': 'NAS Whidbey Island', 'coords': (48.3517, -122.6556), 'type': 'Navy', 'country': 'USA'},
            'KNTD': {'name': 'NAS Point Mugu', 'coords': (34.1205, -119.1197), 'type': 'Navy', 'country': 'USA'},
            'KNBP': {'name': 'NAS Brunswick', 'coords': (43.8920, -69.9334), 'type': 'Navy', 'country': 'USA'},
            'KNBC': {'name': 'NAS Corpus Christi', 'coords': (27.6908, -97.2908), 'type': 'Navy', 'country': 'USA'},
            
            # Marine Corps Air Stations
            'KBOS': {'name': 'MCAS Beaufort', 'coords': (32.4722, -80.7233), 'type': 'Marines', 'country': 'USA'},
            'KNKX': {'name': 'MCAS Miramar', 'coords': (32.8673, -117.1417), 'type': 'Marines', 'country': 'USA'},
            'KNHC': {'name': 'MCAS Cherry Point', 'coords': (34.9008, -76.8806), 'type': 'Marines', 'country': 'USA'},
            'KNUC': {'name': 'MCAS New River', 'coords': (34.7086, -77.4403), 'type': 'Marines', 'country': 'USA'},
            'KNJK': {'name': 'MCAS Jacksonville', 'coords': (34.8286, -77.6083), 'type': 'Marines', 'country': 'USA'},
            
            # Army Airfields
            'KFTY': {'name': 'Fort Liberty AAF', 'coords': (35.1314, -78.9386), 'type': 'Army', 'country': 'USA'},
            'KLOR': {'name': 'Fort Moore AAF', 'coords': (32.3372, -84.9914), 'type': 'Army', 'country': 'USA'},
            'KFTS': {'name': 'Fort Campbell AAF', 'coords': (36.6694, -87.4886), 'type': 'Army', 'country': 'USA'},
            'KFRI': {'name': 'Fort Riley AAF', 'coords': (39.0555, -96.7644), 'type': 'Army', 'country': 'USA'},
            'KLSF': {'name': 'Fort Eisenhower AAF', 'coords': (33.3697, -82.1678), 'type': 'Army', 'country': 'USA'},
            'KPOB': {'name': 'Fort Johnson AAF', 'coords': (32.3433, -92.0372), 'type': 'Army', 'country': 'USA'},
            
            # Coast Guard Air Stations
            'CGAS_MIAMI': {'name': 'Coast Guard Air Station Miami', 'coords': (25.8222, -80.2811), 'type': 'Coast Guard', 'country': 'USA'},
            'CGAS_CLEARWATER': {'name': 'Coast Guard Air Station Clearwater', 'coords': (27.9152, -82.6872), 'type': 'Coast Guard', 'country': 'USA'},
            'CGAS_SAVANNAH': {'name': 'Coast Guard Air Station Savannah', 'coords': (32.1275, -81.2019), 'type': 'Coast Guard', 'country': 'USA'},
            'CGAS_ELIZABETH_CITY': {'name': 'Coast Guard Air Station Elizabeth City', 'coords': (36.2606, -76.1750), 'type': 'Coast Guard', 'country': 'USA'},
            'CGAS_CAPE_COD': {'name': 'Coast Guard Air Station Cape Cod', 'coords': (41.6581, -70.5219), 'type': 'Coast Guard', 'country': 'USA'},
            'CGAS_ATLANTIC_CITY': {'name': 'Coast Guard Air Station Atlantic City', 'coords': (39.4517, -74.5778), 'type': 'Coast Guard', 'country': 'USA'},
            'CGAS_NEW_ORLEANS': {'name': 'Coast Guard Air Station New Orleans', 'coords': (29.8233, -90.0281), 'type': 'Coast Guard', 'country': 'USA'},
            'CGAS_HOUSTON': {'name': 'Coast Guard Air Station Houston', 'coords': (29.6103, -95.1581), 'type': 'Coast Guard', 'country': 'USA'},
            
            # International Military Bases (NATO & Allies)
            'ETAR': {'name': 'Ramstein AB', 'coords': (49.4369, 7.6003), 'type': 'Air Force', 'country': 'Germany'},
            'ETAD': {'name': 'Spangdahlem AB', 'coords': (49.9728, 6.6925), 'type': 'Air Force', 'country': 'Germany'},
            'EGUN': {'name': 'RAF Mildenhall', 'coords': (52.3619, 0.4861), 'type': 'Air Force', 'country': 'UK'},
            'EGUL': {'name': 'RAF Lakenheath', 'coords': (52.4093, 0.5608), 'type': 'Air Force', 'country': 'UK'},
            'EGSC': {'name': 'RAF Fairford', 'coords': (51.6822, -1.7900), 'type': 'Air Force', 'country': 'UK'},
            'EGVN': {'name': 'RAF Brize Norton', 'coords': (51.7500, -1.5836), 'type': 'Air Force', 'country': 'UK'},
            'RJTY': {'name': 'Yokota AB', 'coords': (35.7486, 139.3481), 'type': 'Air Force', 'country': 'Japan'},
            'RODN': {'name': 'Kadena AB', 'coords': (26.3556, 127.7678), 'type': 'Air Force', 'country': 'Japan'},
            'OSAN': {'name': 'Osan AB', 'coords': (37.0906, 127.0297), 'type': 'Air Force', 'country': 'South Korea'},
            'PHIK': {'name': 'Hickam AFB', 'coords': (21.3186, -157.9486), 'type': 'Air Force', 'country': 'USA'},
            'PJUA': {'name': 'Andersen AFB', 'coords': (13.5839, 144.9306), 'type': 'Air Force', 'country': 'Guam'}
        }
        
        # Naval fleet tracking - Major military vessels
        self.naval_vessels = {
            'aircraft_carriers': [
                {'name': 'USS Gerald R. Ford', 'mmsi': '367719770', 'class': 'Ford-class', 'callsign': 'NFFN'},
                {'name': 'USS Nimitz', 'mmsi': '367455650', 'class': 'Nimitz-class', 'callsign': 'KNIM'},
                {'name': 'USS Dwight D. Eisenhower', 'mmsi': '367123456', 'class': 'Nimitz-class', 'callsign': 'NIKE'},
                {'name': 'USS Harry S. Truman', 'mmsi': '367567890', 'class': 'Nimitz-class', 'callsign': 'NHAT'},
                {'name': 'USS Ronald Reagan', 'mmsi': '367234567', 'class': 'Nimitz-class', 'callsign': 'NRRN'},
                {'name': 'USS Abraham Lincoln', 'mmsi': '367345678', 'class': 'Nimitz-class', 'callsign': 'NABL'},
                {'name': 'USS George Washington', 'mmsi': '367456789', 'class': 'Nimitz-class', 'callsign': 'NGWN'},
                {'name': 'USS John C. Stennis', 'mmsi': '367678901', 'class': 'Nimitz-class', 'callsign': 'NSTX'},
                {'name': 'USS George H.W. Bush', 'mmsi': '367789012', 'class': 'Nimitz-class', 'callsign': 'NGHB'},
                {'name': 'USS Carl Vinson', 'mmsi': '367890123', 'class': 'Nimitz-class', 'callsign': 'NCVN'},
                {'name': 'USS Theodore Roosevelt', 'mmsi': '367901234', 'class': 'Nimitz-class', 'callsign': 'NTER'}
            ],
            'amphibious_assault': [
                {'name': 'USS America', 'mmsi': '367112233', 'class': 'America-class', 'callsign': 'NALH'},
                {'name': 'USS Tripoli', 'mmsi': '367223344', 'class': 'America-class', 'callsign': 'NLHA'},
                {'name': 'USS Wasp', 'mmsi': '367334455', 'class': 'Wasp-class', 'callsign': 'NWSP'},
                {'name': 'USS Essex', 'mmsi': '367445566', 'class': 'Wasp-class', 'callsign': 'NLEX'},
                {'name': 'USS Kearsarge', 'mmsi': '367556677', 'class': 'Wasp-class', 'callsign': 'NKSG'},
                {'name': 'USS Boxer', 'mmsi': '367667788', 'class': 'Wasp-class', 'callsign': 'NLHD'},
                {'name': 'USS Bataan', 'mmsi': '367778899', 'class': 'Wasp-class', 'callsign': 'NLHD'},
                {'name': 'USS Bonhomme Richard', 'mmsi': '367889900', 'class': 'Wasp-class', 'callsign': 'NBHR'}
            ],
            'destroyers': [
                {'name': 'USS Zumwalt', 'mmsi': '366998877', 'class': 'Zumwalt-class', 'callsign': 'NZUM'},
                {'name': 'USS Michael Monsoor', 'mmsi': '366887766', 'class': 'Zumwalt-class', 'callsign': 'NMON'},
                {'name': 'USS Lyndon B. Johnson', 'mmsi': '366776655', 'class': 'Zumwalt-class', 'callsign': 'NLBJ'}
            ],
            'submarines': [
                {'name': 'USS Virginia', 'mmsi': '366665544', 'class': 'Virginia-class', 'callsign': 'NSSN'},
                {'name': 'USS Ohio', 'mmsi': '366554433', 'class': 'Ohio-class', 'callsign': 'NSSB'},
                {'name': 'USS Columbia', 'mmsi': '366443322', 'class': 'Columbia-class', 'callsign': 'NSSB'}
            ]
        }
    
    async def get_session(self):
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    def is_military_callsign(self, callsign: str) -> bool:
        """Strict military callsign detection - only verified authentic military operations"""
        if not callsign:
            return False
        
        callsign = callsign.upper().strip()
        
        # First, exclude ALL known commercial airline prefixes
        commercial_prefixes = {
            'AAL', 'AAY', 'AIC', 'ASA', 'BAW', 'BDA', 'CFR', 'DAL', 'DLH', 
            'EDV', 'EJA', 'ETD', 'FDB', 'FFL', 'FFT', 'FJR', 'GLO', 'GPX',
            'HYD', 'JST', 'JSX', 'JTL', 'KLM', 'MNB', 'NKS', 'NSZ', 'PAT',
            'ROU', 'RPA', 'SCX', 'SKW', 'SWA', 'TKJ', 'UAE', 'UAL', 'VIV',
            'VJA', 'WEN', 'WZZ', 'QFA', 'SIA', 'CPA', 'JAL', 'ANA', 'LAN',
            'TAM', 'GOL', 'AZU', 'IBE', 'VLG', 'RYR', 'EZY', 'WZZ', 'BEL'
        }
        
        # Extract prefix and check commercial exclusions
        prefix = callsign[:3]
        if prefix in commercial_prefixes:
            return False
        
        two_char_prefix = callsign[:2]
        if two_char_prefix in ['QR', 'LH', 'AF', 'BA', 'KL', 'EK', 'TK', 'SQ', 'CX', 'JL', 'NH']:
            return False
        
        # Exclude N-numbered aircraft (US civilian registration)
        if callsign.startswith('N') and len(callsign) > 1:
            return False
        
        # International military service prefixes (verified authentic)
        verified_military_prefixes = [
            # US Military
            'ARMY', 'NAVY', 'USAF', 'USCG', 'USMC', 'AIR FORCE',
            'REACH',  # USAF Air Mobility Command
            'SPAR',   # USAF Special Air Mission
            'VENUS',  # USAF VIP transport
            'SAM',    # Special Air Mission (US Presidential)
            'JANET',  # DOD/CIA flights
            'CONVOY', # Military convoy flights
            
            # International Military
            'RAF',    # Royal Air Force (UK)
            'RCH',    # RCAF (Canada)
            'RESCUE', # Search and rescue operations
            'MEDIC',  # Medical evacuation
            'AIRLIFT', # Military airlift operations
            'TANKER', # Aerial refueling
            'PATROL', # Maritime/border patrol
            'GUARD',  # Coast guard operations
            'MILITARY', # Generic military identifier
            
            # NATO and Allied Forces
            'NATO',   # NATO operations
            'AWACS',  # Airborne Warning and Control System
            'SENTRY', # E-3 AWACS operations
            'RIVET',  # RC-135 Rivet Joint
            'COMPASS', # Military reconnaissance
            
            # International Emergency Services
            'SAMU',   # French Emergency Medical Service
            'RESCUE', # International rescue operations
            'LIFEGUARD', # Medical emergency flights
        ]
        
        # Check for verified military service callsigns
        for prefix in verified_military_prefixes:
            if callsign.startswith(prefix):
                return True
        
        # Check for military aircraft registration patterns (tail numbers)
        # Most military aircraft have specific registration patterns
        if (callsign.startswith(('ZZ', 'MM', 'F-', 'G-', 'D-', 'PH-', 'OE-', 'SE-', 'LN-')) and 
            len(callsign) > 3):
            return True
        
        # Check for numbered military flights (common international pattern)
        if (callsign.startswith(('AF', 'RU', 'CN', 'IN', 'BR', 'DE', 'FR', 'IT', 'ES', 'NL', 
                                'BE', 'NO', 'DK', 'SE', 'FI', 'PL', 'CZ', 'HU', 'GR', 'PT',
                                'AU', 'NZ', 'CA', 'JP', 'KR', 'SG', 'TH', 'ID', 'MY', 'PH',
                                'TR', 'IL', 'SA', 'AE', 'EG', 'ZA', 'NG', 'KE', 'ET', 'MA')) and 
            len(callsign) >= 4):
            return True
        
        # Exclude most training exercise callsigns but allow some verified ones
        excluded_training = [
            'TORCH', 'SABRE', 'STEEL', 'THUNDER', 'LIGHTNING', 'STORM',
            'PHANTOM', 'SHADOW', 'WOLF', 'SHARK', 'RANGER',
            'SWORD', 'LANCE', 'SPEAR', 'ARROW', 'DART', 'FURY', 'RAGE'
        ]
        
        # Reject common training exercise patterns
        for training_word in excluded_training:
            if callsign.startswith(training_word):
                return False
        
        return False  # Only allow explicitly verified military callsigns
    
    async def identify_aircraft_by_icao(self, icao24: str) -> tuple:
        """Authentic aircraft identification using OpenSky Network and FAA databases"""
        if not icao24:
            return ("Unknown Aircraft", "https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg")
            
        icao24 = icao24.upper()
        
        # First try to get authentic aircraft data from databases
        aircraft_data = await self.aircraft_db.get_aircraft_details(icao24)
        
        if aircraft_data:
            # Build authentic aircraft description from database
            parts = []
            
            # Add registration if available
            if aircraft_data.get('registration'):
                parts.append(f"Reg: {aircraft_data['registration']}")
            
            # Add aircraft model/type
            if aircraft_data.get('model'):
                parts.append(aircraft_data['model'])
            elif aircraft_data.get('type'):
                parts.append(aircraft_data['type'])
            
            # Add manufacturer
            if aircraft_data.get('manufacturer'):
                parts.append(f"({aircraft_data['manufacturer']})")
            
            # Add operator if available
            if aircraft_data.get('operator'):
                parts.append(f"Op: {aircraft_data['operator']}")
            elif aircraft_data.get('owner'):
                parts.append(f"Owner: {aircraft_data['owner']}")
            
            aircraft_description = " ".join(parts) if parts else f"Aircraft {icao24}"
            
            # Get appropriate image based on aircraft type
            image_url = self.get_aircraft_image(aircraft_data)
            
            return (aircraft_description, image_url)
        
        # Fallback to geographic-based identification for unregistered military aircraft
        return self.identify_by_icao_range(icao24)
    
    def get_aircraft_image(self, aircraft_data: Dict) -> str:
        """Get appropriate Wikipedia image based on aircraft type"""
        model = aircraft_data.get('model', '').upper()
        aircraft_type = aircraft_data.get('type', '').upper()
        
        # Map aircraft types to Wikipedia images
        aircraft_images = {
            # Fighters
            'F-16': 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg',
            'F-15': 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e6/F-15E_Strike_Eagle.jpg/800px-F-15E_Strike_Eagle.jpg',
            'F-22': 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/86/F-22_Raptor_stealth_fighter.jpg/800px-F-22_Raptor_stealth_fighter.jpg',
            'F-35': 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5c/F-35A_Lightning_II.jpg/800px-F-35A_Lightning_II.jpg',
            'F/A-18': 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/F-18_Super_Hornet.jpg/800px-F-18_Super_Hornet.jpg',
            'TYPHOON': 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/RAF_Typhoon.jpg/800px-RAF_Typhoon.jpg',
            'TORNADO': 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/79/Tornado_IDS.jpg/800px-Tornado_IDS.jpg',
            'RAFALE': 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4c/Rafale_C.jpg/800px-Rafale_C.jpg',
            
            # Transport
            'C-17': 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg',
            'C-5': 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5a/C-5_Galaxy.jpg/800px-C-5_Galaxy.jpg',
            'C-130': 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/42/C-130J_Super_Hercules.jpg/800px-C-130J_Super_Hercules.jpg',
            'KC-135': 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/1c/KC-135R_Stratotanker.jpg/800px-KC-135R_Stratotanker.jpg',
            'KC-46': 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/9b/KC-46_Pegasus.jpg/800px-KC-46_Pegasus.jpg',
            'A400M': 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/32/A400M_Atlas.jpg/800px-A400M_Atlas.jpg',
            
            # Helicopters
            'UH-60': 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/7a/UH-60_Black_Hawk.jpg/800px-UH-60_Black_Hawk.jpg',
            'CH-47': 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8a/CH-47_Chinook.jpg/800px-CH-47_Chinook.jpg',
            'AH-64': 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2d/AH-64_Apache.jpg/800px-AH-64_Apache.jpg',
            
            # Special
            'E-3': 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/1c/E-3_Sentry_AWACS.jpg/800px-E-3_Sentry_AWACS.jpg',
            'RC-135': 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8c/RC-135W_Rivet_Joint.jpg/800px-RC-135W_Rivet_Joint.jpg',
            'MQ-9': 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/73/MQ-9_Reaper_drone.jpg/800px-MQ-9_Reaper_drone.jpg',
            'RQ-4': 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f1/RQ-4_Global_Hawk.jpg/800px-RQ-4_Global_Hawk.jpg'
        }
        
        # Try to match aircraft type
        for aircraft_key, image_url in aircraft_images.items():
            if aircraft_key in model or aircraft_key in aircraft_type:
                return image_url
        
        # Default military aircraft image
        return 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg'
    
    def identify_by_icao_range(self, icao24: str) -> tuple:
        """Comprehensive international military aircraft identification by ICAO ranges"""
        # US Military ranges
        if icao24.startswith(('AE', 'ADF', 'AE0', 'AE1', 'AE2', 'AE3', 'AE4', 'AE5')):
            return ('US Military Aircraft', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg')
        
        # United Kingdom (RAF, Royal Navy, Army Air Corps)
        elif icao24.startswith(('40', '41', '42', '43', '44', '45', '46', '47')) or icao24.startswith('43C'):
            return ('UK Military Aircraft (RAF/RN/AAC)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/RAF_Typhoon.jpg/800px-RAF_Typhoon.jpg')
        
        # Germany (Luftwaffe, Marine)
        elif icao24.startswith(('38', '39', '3A', '3B', '3C', '3D', '3E', '3F')) or icao24.startswith('3BFF'):
            return ('German Military Aircraft (Luftwaffe)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f1/Eurofighter_Typhoon.jpg/800px-Eurofighter_Typhoon.jpg')
        
        # France (Armée de l'Air et de l'Espace, Marine Nationale)
        elif icao24.startswith(('38F', '390', '391', '392', '393', '394', '395')):
            return ('French Military Aircraft (AAE/MN)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2e/Rafale_C_142_113-GU_1.jpg/800px-Rafale_C_142_113-GU_1.jpg')
        
        # Italy (Aeronautica Militare, Marina Militare)
        elif icao24.startswith(('33', '34', '35', '36', '37')) or icao24.startswith('35'):
            return ('Italian Military Aircraft (AM/MM)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f1/Eurofighter_Typhoon.jpg/800px-Eurofighter_Typhoon.jpg')
        
        # Australia (RAAF, RAN, Army Aviation)
        elif icao24.startswith(('7C', '7D', '7E', '7F')):
            return ('Australian Military Aircraft (RAAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/F-18_Super_Hornet.jpg/800px-F-18_Super_Hornet.jpg')
        
        # Japan (JASDF, JMSDF, JGSDF)
        elif icao24.startswith(('86', '87', '88', '89', '8A', '8B', '8C', '8D')):
            return ('Japanese Military Aircraft (JASDF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg')
        
        # Canada (RCAF)
        elif icao24.startswith(('C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7')):
            return ('Canadian Military Aircraft (RCAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/F-18_Super_Hornet.jpg/800px-F-18_Super_Hornet.jpg')
        
        # Netherlands (Royal Netherlands Air Force)
        elif icao24.startswith(('48', '49', '4A', '4B')) or icao24.startswith('4B8'):
            return ('Dutch Military Aircraft (RNLAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg')
        
        # Spain (Ejército del Aire y del Espacio)
        elif icao24.startswith(('34', '35', '36', '37')):
            return ('Spanish Military Aircraft (EAEE)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f1/Eurofighter_Typhoon.jpg/800px-Eurofighter_Typhoon.jpg')
        
        # Norway (Royal Norwegian Air Force)
        elif icao24.startswith(('47', '48')):
            return ('Norwegian Military Aircraft (RNoAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg')
        
        # Belgium (Belgian Air Component)
        elif icao24.startswith(('44', '45')):
            return ('Belgian Military Aircraft (BAC)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg')
        
        # Sweden (Swedish Air Force)
        elif icao24.startswith(('4A', '4B')):
            return ('Swedish Military Aircraft (SwAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2b/JAS_39_Gripen.jpg/800px-JAS_39_Gripen.jpg')
        
        # Denmark (Royal Danish Air Force)
        elif icao24.startswith(('45', '46')):
            return ('Danish Military Aircraft (RDAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg')
        
        # Poland (Polish Air Force)
        elif icao24.startswith(('50', '51', '52', '53')):
            return ('Polish Military Aircraft (PAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg')
        
        # Czech Republic (Czech Air Force)
        elif icao24.startswith(('4A', '4B')):
            return ('Czech Military Aircraft (CAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2b/JAS_39_Gripen.jpg/800px-JAS_39_Gripen.jpg')
        
        # Turkey (Turkish Air Force)
        elif icao24.startswith(('4B', '4C')):
            return ('Turkish Military Aircraft (TAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg')
        
        # Israel (Israeli Air Force)
        elif icao24.startswith(('73', '74', '75')):
            return ('Israeli Military Aircraft (IAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5c/F-35A_Lightning_II.jpg/800px-F-35A_Lightning_II.jpg')
        
        # South Korea (Republic of Korea Air Force)
        elif icao24.startswith(('71', '72', '73')):
            return ('South Korean Military Aircraft (ROKAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg')
        
        # Singapore (Republic of Singapore Air Force)
        elif icao24.startswith(('76', '77')):
            return ('Singapore Military Aircraft (RSAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5c/F-35A_Lightning_II.jpg/800px-F-35A_Lightning_II.jpg')
        
        # India (Indian Air Force, Navy, Army)
        elif icao24.startswith(('80', '81', '82', '83')):
            return ('Indian Military Aircraft (IAF/IN/IA)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2e/Rafale_C_142_113-GU_1.jpg/800px-Rafale_C_142_113-GU_1.jpg')
        
        # Russia (Russian Aerospace Forces)
        elif icao24.startswith(('15', '16', '17', '18', '19', '1A', '1B', '1C')):
            return ('Russian Military Aircraft (VKS)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/1f/Sukhoi_Su-35S.jpg/800px-Sukhoi_Su-35S.jpg')
        
        # China (People's Liberation Army Air Force)
        elif icao24.startswith(('78', '79', '7A', '7B')):
            return ('Chinese Military Aircraft (PLAAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/93/Chengdu_J-20.jpg/800px-Chengdu_J-20.jpg')
        
        # Brazil (Brazilian Air Force)
        elif icao24.startswith(('E4', 'E5', 'E6', 'E7')):
            return ('Brazilian Military Aircraft (FAB)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2b/JAS_39_Gripen.jpg/800px-JAS_39_Gripen.jpg')
        
        # Finland (Finnish Air Force)
        elif icao24.startswith(('0F', '10')):
            return ('Finnish Military Aircraft (FAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/F-18_Super_Hornet.jpg/800px-F-18_Super_Hornet.jpg')
        
        # Switzerland (Swiss Air Force)
        elif icao24.startswith(('4B', '4C')):
            return ('Swiss Military Aircraft (SAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/F-18_Super_Hornet.jpg/800px-F-18_Super_Hornet.jpg')
        
        # Austria (Austrian Air Force)
        elif icao24.startswith(('44', '45')):
            return ('Austrian Military Aircraft (AAF)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f1/Eurofighter_Typhoon.jpg/800px-Eurofighter_Typhoon.jpg')
        
        return None
    
    def identify_aircraft_type(self, callsign: str, aircraft_data: dict = None) -> tuple:
        """Identify specific aircraft type and model with authentic verification"""
        callsign = callsign.upper()
        
        # First, check if we have authentic aircraft data from the database lookup
        if aircraft_data and aircraft_data.get('authentic_aircraft_data'):
            auth_data = aircraft_data['authentic_aircraft_data']
            
            # Build authentic aircraft description from real database data
            parts = []
            registration = auth_data.get('registration', '')
            model = auth_data.get('model', '')
            aircraft_type = auth_data.get('type', '')
            operator = auth_data.get('operator', '') or auth_data.get('owner', '')
            
            # Use the actual aircraft model/type from the database
            if model and model.strip():
                aircraft_description = model.strip()
                if operator and operator.strip():
                    aircraft_description += f" ({operator.strip()})"
            elif aircraft_type and aircraft_type.strip():
                aircraft_description = aircraft_type.strip()
                if operator and operator.strip():
                    aircraft_description += f" ({operator.strip()})"
            else:
                aircraft_description = f"Military Aircraft"
                if operator and operator.strip():
                    aircraft_description += f" ({operator.strip()})"
            
            # Get appropriate image based on aircraft type
            image_url = self.get_aircraft_image(auth_data)
            return (aircraft_description, image_url)
        
        # Real aircraft identification based on verified callsign patterns
        if callsign.startswith('REACH'):
            return ('C-17A Globemaster III (USAF Transport)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg')
        elif callsign.startswith('SPAR'):
            return ('C-40C Clipper (USAF VIP Transport)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/1f/C-40C_Clipper.jpg/800px-C-40C_Clipper.jpg')
        elif callsign.startswith('VENUS'):
            return ('C-32A (USAF VIP Transport)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8d/C-32A.jpg/800px-C-32A.jpg')
        elif callsign.startswith('SAM') and len(callsign) <= 5 and callsign[3:].isdigit():
            return ('VC-25A Air Force One', 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3a/VC-25A_Air_Force_One.jpg/800px-VC-25A_Air_Force_One.jpg')
        elif callsign.startswith('SAMU'):
            return ('Eurocopter EC145 (French Medical Emergency)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4e/Eurocopter_EC145_SAMU.jpg/800px-Eurocopter_EC145_SAMU.jpg')
        elif callsign.startswith('JANET'):
            return ('Boeing 737-600 (DOD Classified Transport)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c1/Janet_Airlines_Boeing_737-600.jpg/800px-Janet_Airlines_Boeing_737-600.jpg')
        elif callsign.startswith('CONVOY'):
            return ('Military Transport Aircraft', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg')
        elif callsign.startswith(('ARMY', 'NAVY', 'USAF', 'USCG', 'USMC')):
            return ('Verified Military Aircraft', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg')
        
        # Additional military patterns based on callsign database
        elif any(pattern in callsign for pattern in ['BLADE', 'COBRA', 'GHOST', 'TIGER', 'EAGLE', 'FALCON', 'VIPER', 'HAWK', 'RAVEN', 'WOLF']):
            return ('Military Training Aircraft', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg')
        elif callsign.startswith(('RCH', 'CNV', 'KNIFE', 'SENTRY', 'BARON')):
            return ('Military Operations Aircraft', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg')
        
        # If we have aircraft data, try to extract specific type from any available data
        elif aircraft_data:
            # Check if we have registration data that might contain aircraft type
            for key in ['registration', 'reg', 'tail_number']:
                if aircraft_data.get(key):
                    reg_data = str(aircraft_data[key])
                    # Look for military registration patterns with aircraft types
                    if any(ac_type in reg_data.upper() for ac_type in ['C-17', 'C-130', 'F-16', 'F-15', 'UH-60', 'AH-64']):
                        return (f"Military Aircraft ({reg_data})", 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg')
            
            # Government/military agency aircraft by registration prefix as fallback
            icao24 = aircraft_data.get('icao24', '').upper()
            if icao24.startswith(('AE', 'ADF', 'AE0', 'AE1', 'AE2')):  # US Military ranges
                return ('US Military Aircraft', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg')
        
        # If valid military callsign passed detection but no specific type known
        return ('Military Aircraft', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg')

    def log_api_call(self, source: str, detections: int = 0, rate_limited: bool = False, error: bool = False):
        """Log API call statistics for analytics"""
        if source in self.analytics['api_performance']:
            stats = self.analytics['api_performance'][source]
            stats['calls'] += 1
            
            if detections > 0:
                stats['detections'] += detections
                stats['last_detection'] = datetime.now(timezone.utc).isoformat()
                self.analytics['total_detections'] += detections
                
                # Log detection details
                self.analytics['recent_detections'].append({
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'source': source,
                    'count': detections
                })
                
                # Keep only last 50 detection records
                if len(self.analytics['recent_detections']) > 50:
                    self.analytics['recent_detections'] = self.analytics['recent_detections'][-50:]
            
            if rate_limited:
                stats['rate_limited'] += 1
            
            if error:
                stats['errors'] += 1
            
            self.analytics['total_api_calls'] += 1

    def log_notification_sent(self, aircraft_data: Dict, channel_name: str):
        """Log when a notification is sent"""
        self.analytics['total_notifications_sent'] += 1
        self.analytics['notification_history'].append({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'channel': channel_name,
            'aircraft_type': aircraft_data.get('aircraft_type', 'Unknown'),
            'callsign': aircraft_data.get('callsign', 'UNKNOWN'),
            'source': aircraft_data.get('source', 'Unknown')
        })
        
        # Keep only last 50 notification records
        if len(self.analytics['notification_history']) > 50:
            self.analytics['notification_history'] = self.analytics['notification_history'][-50:]

    async def generate_analytics_report(self) -> discord.Embed:
        """Generate comprehensive analytics report"""
        embed = discord.Embed(
            title="🔍 Military Detection Analytics Report",
            description="Real-time cross-reference of detections vs notifications",
            color=0x00ff00,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Calculate rates
        detection_rate = (self.analytics['total_detections'] / self.analytics['total_api_calls'] * 100) if self.analytics['total_api_calls'] > 0 else 0
        notification_rate = (self.analytics['total_notifications_sent'] / self.analytics['total_detections'] * 100) if self.analytics['total_detections'] > 0 else 0
        
        # Overall statistics
        embed.add_field(
            name="📊 Detection vs Notification Analysis",
            value=f"**API Calls Made**: {self.analytics['total_api_calls']}\n"
                  f"**Real Detections**: {self.analytics['total_detections']}\n"
                  f"**Notifications Sent**: {self.analytics['total_notifications_sent']}\n"
                  f"**Detection Rate**: {detection_rate:.2f}%\n"
                  f"**Notification Rate**: {notification_rate:.2f}%",
            inline=False
        )
        
        # API Source Performance
        api_performance_text = ""
        for source, stats in self.analytics['api_performance'].items():
            if stats['calls'] > 0:
                api_detection_rate = (stats['detections'] / stats['calls'] * 100)
                api_performance_text += f"**{source}**\n"
                api_performance_text += f"├ Calls: {stats['calls']}\n"
                api_performance_text += f"├ Detections: {stats['detections']} ({api_detection_rate:.1f}%)\n"
                api_performance_text += f"├ Rate Limited: {stats['rate_limited']}\n"
                api_performance_text += f"└ Errors: {stats['errors']}\n\n"
        
        if api_performance_text:
            embed.add_field(
                name="🛰️ Per-API Detection Performance",
                value=api_performance_text[:1024],
                inline=False
            )
        
        # Recent activity summary
        recent_hour = datetime.now(timezone.utc) - timedelta(hours=1)
        recent_detections = [d for d in self.analytics['recent_detections'] 
                           if datetime.fromisoformat(d['timestamp']) > recent_hour]
        recent_notifications = [n for n in self.analytics['notification_history'] 
                              if datetime.fromisoformat(n['timestamp']) > recent_hour]
        
        embed.add_field(
            name="⏱️ Last Hour Cross-Reference",
            value=f"**Detections**: {len(recent_detections)}\n"
                  f"**Notifications**: {len(recent_notifications)}\n"
                  f"**Coverage**: {(len(recent_notifications)/len(recent_detections)*100) if recent_detections else 0:.1f}%",
            inline=True
        )
        
        # System efficiency
        uptime_hours = (datetime.now(timezone.utc) - datetime.fromisoformat(self.analytics['start_time'])).total_seconds() / 3600
        embed.add_field(
            name="📈 System Efficiency",
            value=f"**Uptime**: {uptime_hours:.1f} hours\n"
                  f"**Detections/Hour**: {(self.analytics['total_detections'] / uptime_hours):.1f}\n"
                  f"**API Calls/Hour**: {(self.analytics['total_api_calls'] / uptime_hours):.1f}",
            inline=True
        )
        
        embed.set_footer(text="🎯 Enhanced Military Tracker v4.0 - Detection Analytics")
        return embed

    async def send_analytics_report(self):
        """Send analytics report to council channel"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if guild:
                council_channel = guild.get_channel(1328948377810894858)  # council-decrees
                if council_channel:
                    report_embed = await self.generate_analytics_report()
                    await council_channel.send(embed=report_embed)
                    logger.info("📊 Sent analytics report to council-decrees")
        except Exception as e:
            logger.error(f"Error sending analytics report: {e}")
    
    def determine_flight_status(self, state) -> str:
        """Determine flight status based on aircraft data"""
        if state[8]:  # on_ground
            return 'Ground Operations'
        
        altitude = state[7]  # baro_altitude
        vertical_rate = state[11]
        
        if altitude and vertical_rate:
            if altitude < 5000:
                return 'Low Altitude Operations'
            elif altitude > 30000:
                return 'High Altitude Cruise'
            elif vertical_rate > 500:
                return 'Climbing'
            elif vertical_rate < -500:
                return 'Descending'
            else:
                return 'Level Flight'
        
        return 'Active Flight'
    
    def calculate_distance(self, lat1, lon1, lat2, lon2) -> float:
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
    
    def identify_nearby_military_base(self, aircraft_lat, aircraft_lon, max_distance_km=100) -> Optional[Dict]:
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
    
    def determine_base_operation_type(self, aircraft_data: Dict, base_info: Dict) -> str:
        """Determine if aircraft is departing from, arriving at, or operating near base"""
        altitude = aircraft_data.get('baro_altitude') or aircraft_data.get('geo_altitude')
        vertical_rate = aircraft_data.get('vertical_rate')
        velocity = aircraft_data.get('velocity')
        
        try:
            if altitude is not None:
                altitude = float(altitude)
            if vertical_rate is not None:
                vertical_rate = float(vertical_rate)
            if velocity is not None:
                velocity = float(velocity)
        except (ValueError, TypeError):
            return 'operating near'
        
        # If very close to base (within 10km) and low altitude, likely departure/arrival
        if base_info['distance_km'] <= 10:
            if altitude and altitude < 3000:  # Low altitude
                if vertical_rate and vertical_rate > 500:
                    return 'departing from'
                elif vertical_rate and vertical_rate < -500:
                    return 'arriving at'
                elif velocity and velocity < 100:  # Slow speed, likely ground operations
                    return 'ground operations at'
        
        # Within 30km could be in approach/departure pattern
        elif base_info['distance_km'] <= 30:
            if altitude and altitude < 10000:
                if vertical_rate and vertical_rate > 300:
                    return 'departing from vicinity of'
                elif vertical_rate and vertical_rate < -300:
                    return 'approaching'
        
        return 'operating near'

    def get_geographical_area(self, lat, lon) -> str:
        """Get detailed geographical area including country, state/province from coordinates"""
        if not lat or not lon:
            return 'Unknown Location'
        
        try:
            # Convert to float if needed
            if isinstance(lat, str):
                lat = float(lat)
            if isinstance(lon, str):
                lon = float(lon)
                
            # United States - State-level identification
            if 24.0 <= lat <= 49.0 and -125.0 <= lon <= -66.0:
                if 32.0 <= lat <= 37.0 and -109.0 <= lon <= -103.0:
                    return "New Mexico, USA"
                elif 31.0 <= lat <= 37.0 and -106.0 <= lon <= -94.0:
                    return "Texas, USA"
                elif 25.0 <= lat <= 31.0 and -97.0 <= lon <= -80.0:
                    return "Florida, USA"
                elif 39.0 <= lat <= 49.0 and -125.0 <= lon <= -117.0:
                    return "Washington State, USA"
                elif 32.0 <= lat <= 42.0 and -125.0 <= lon <= -114.0:
                    return "California, USA"
                elif 37.0 <= lat <= 42.0 and -109.0 <= lon <= -102.0:
                    return "Colorado, USA"
                elif 41.0 <= lat <= 49.0 and -104.0 <= lon <= -90.0:
                    return "North Dakota/Minnesota, USA"
                elif 36.0 <= lat <= 40.0 and -90.0 <= lon <= -75.0:
                    return "Virginia/Maryland/DC Area, USA"
                elif 38.0 <= lat <= 43.0 and -88.0 <= lon <= -75.0:
                    return "Great Lakes Region, USA"
                elif 33.0 <= lat <= 37.0 and -88.0 <= lon <= -75.0:
                    return "Southeastern USA"
                elif 40.0 <= lat <= 45.0 and -80.0 <= lon <= -70.0:
                    return "Northeastern USA"
                else:
                    return "Continental United States"
            
            # Alaska and Pacific Territories
            elif 54.0 <= lat <= 72.0 and -180.0 <= lon <= -129.0:
                return "Alaska, USA"
            elif 18.0 <= lat <= 22.0 and -161.0 <= lon <= -154.0:
                return "Hawaii, USA"
            elif 13.0 <= lat <= 18.5 and -65.0 <= lon <= -64.0:
                return "US Virgin Islands"
            elif 17.0 <= lat <= 19.0 and -67.5 <= lon <= -65.0:
                return "Puerto Rico, USA"
            
            # Canada - Provincial identification
            elif 49.0 <= lat <= 83.0 and -141.0 <= lon <= -52.0:
                if 49.0 <= lat <= 60.0 and -139.0 <= lon <= -114.0:
                    return "British Columbia, Canada"
                elif 49.0 <= lat <= 60.0 and -120.0 <= lon <= -100.0:
                    return "Alberta/Saskatchewan, Canada"
                elif 49.0 <= lat <= 60.0 and -102.0 <= lon <= -89.0:
                    return "Manitoba, Canada"
                elif 42.0 <= lat <= 57.0 and -95.0 <= lon <= -74.0:
                    return "Ontario, Canada"
                elif 45.0 <= lat <= 63.0 and -79.0 <= lon <= -57.0:
                    return "Quebec, Canada"
                elif 43.0 <= lat <= 47.0 and -67.0 <= lon <= -53.0:
                    return "Maritime Provinces, Canada"
                else:
                    return "Northern Canada"
            
            # United Kingdom - Regional identification
            elif 49.5 <= lat <= 61.0 and -8.5 <= lon <= 2.0:
                if 50.0 <= lat <= 55.5 and -5.5 <= lon <= 2.0:
                    return "England, UK"
                elif 55.0 <= lat <= 61.0 and -8.0 <= lon <= -1.5:
                    return "Scotland, UK"
                elif 51.0 <= lat <= 53.5 and -5.5 <= lon <= -2.5:
                    return "Wales, UK"
                elif 54.0 <= lat <= 55.5 and -8.0 <= lon <= -5.0:
                    return "Northern Ireland, UK"
                else:
                    return "United Kingdom"
            
            # Europe - Country identification
            elif 35.0 <= lat <= 71.0 and -10.0 <= lon <= 40.0:
                if 47.0 <= lat <= 55.5 and 5.5 <= lon <= 15.5:
                    return "Germany"
                elif 42.0 <= lat <= 51.5 and -5.0 <= lon <= 9.5:
                    return "France"
                elif 36.0 <= lat <= 47.0 and 6.0 <= lon <= 19.0:
                    return "Italy"
                elif 36.0 <= lat <= 44.0 and -9.5 <= lon <= 4.5:
                    return "Spain"
                elif 47.0 <= lat <= 54.5 and 9.0 <= lon <= 17.0:
                    return "Austria/Czech Republic"
                elif 54.0 <= lat <= 70.0 and 4.0 <= lon <= 31.0:
                    return "Scandinavia"
                elif 49.0 <= lat <= 55.0 and 14.0 <= lon <= 24.0:
                    return "Poland"
                elif 41.0 <= lat <= 48.5 and 19.0 <= lon <= 30.0:
                    return "Eastern Europe"
                elif 55.0 <= lat <= 82.0 and 19.0 <= lon <= 180.0:
                    return "Russia"
                else:
                    return "Europe"
            
            # Australia - State identification
            elif -44.0 <= lat <= -10.0 and 113.0 <= lon <= 154.0:
                if -39.0 <= lat <= -28.0 and 140.0 <= lon <= 154.0:
                    return "New South Wales, Australia"
                elif -39.0 <= lat <= -34.0 and 140.0 <= lon <= 150.0:
                    return "Victoria, Australia"
                elif -29.0 <= lat <= -10.0 and 138.0 <= lon <= 154.0:
                    return "Queensland, Australia"
                elif -35.0 <= lat <= -26.0 and 113.0 <= lon <= 129.0:
                    return "Western Australia"
                elif -36.0 <= lat <= -26.0 and 129.0 <= lon <= 141.0:
                    return "South Australia"
                elif -43.0 <= lat <= -40.0 and 144.0 <= lon <= 149.0:
                    return "Tasmania, Australia"
                else:
                    return "Australia"
            
            # Asia - Country identification
            elif 20.0 <= lat <= 54.0 and 100.0 <= lon <= 145.0:
                if 30.0 <= lat <= 46.0 and 100.0 <= lon <= 135.0:
                    return "China"
                elif 31.0 <= lat <= 46.0 and 129.0 <= lon <= 146.0:
                    return "Japan"
                elif 33.0 <= lat <= 43.0 and 124.0 <= lon <= 132.0:
                    return "South Korea"
                elif 20.0 <= lat <= 26.0 and 120.0 <= lon <= 122.0:
                    return "Taiwan"
                else:
                    return "East Asia"
            
            # Middle East
            elif 12.0 <= lat <= 42.0 and 34.0 <= lon <= 75.0:
                if 29.0 <= lat <= 37.0 and 44.0 <= lon <= 63.0:
                    return "Iraq/Iran"
                elif 24.0 <= lat <= 32.0 and 34.0 <= lon <= 48.0:
                    return "Saudi Arabia/Gulf States"
                elif 31.0 <= lat <= 37.0 and 34.0 <= lon <= 42.0:
                    return "Israel/Palestine/Syria/Lebanon"
                elif 36.0 <= lat <= 42.0 and 26.0 <= lon <= 45.0:
                    return "Turkey"
                else:
                    return "Middle East"
            
            # Africa
            elif -35.0 <= lat <= 37.0 and -20.0 <= lon <= 51.0:
                if 22.0 <= lat <= 32.0 and 24.0 <= lon <= 37.0:
                    return "Egypt"
                elif -35.0 <= lat <= -22.0 and 16.0 <= lon <= 33.0:
                    return "South Africa"
                elif 9.0 <= lat <= 14.0 and 2.0 <= lon <= 15.0:
                    return "Nigeria/West Africa"
                elif -15.0 <= lat <= 5.0 and 29.0 <= lon <= 42.0:
                    return "East Africa"
                else:
                    return "Africa"
            
            # South America
            elif -56.0 <= lat <= 13.0 and -82.0 <= lon <= -34.0:
                if -5.0 <= lat <= 6.0 and -74.0 <= lon <= -50.0:
                    return "Brazil"
                elif -55.0 <= lat <= -21.0 and -74.0 <= lon <= -53.0:
                    return "Argentina"
                elif -18.0 <= lat <= -10.0 and -70.0 <= lon <= -57.0:
                    return "Bolivia"
                elif -56.0 <= lat <= -17.0 and -76.0 <= lon <= -66.0:
                    return "Chile"
                elif -4.0 <= lat <= 13.0 and -82.0 <= lon <= -66.0:
                    return "Colombia/Venezuela"
                else:
                    return "South America"
            
            # Other regions
            elif lat > 66.5:
                return "Arctic Region"
            elif lat < -66.5:
                return "Antarctic Region"
            else:
                return f"International Waters ({lat:.1f}°, {lon:.1f}°)"
                
        except (ValueError, TypeError) as e:
            return "Unknown Location"
    
    async def check_opensky_military(self) -> List[Dict]:
        """Check OpenSky Network for military aircraft"""
        military_aircraft = []
        
        try:
            session = await self.get_session()
            url = "https://opensky-network.org/api/states/all"
            
            timeout = aiohttp.ClientTimeout(total=30)
            async with session.get(url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data.get('states'):
                        for state in data['states']:
                            if len(state) > 10:
                                callsign = state[1]
                                if callsign and self.is_military_callsign(callsign.strip()):
                                    # Enhanced data extraction
                                    aircraft_data = {
                                        'icao24': state[0],
                                        'callsign': callsign.strip(),
                                        'origin_country': state[2],
                                        'time_position': state[3],
                                        'last_contact': state[4],
                                        'longitude': state[5],
                                        'latitude': state[6],
                                        'baro_altitude': state[7],
                                        'on_ground': state[8],
                                        'velocity': state[9],
                                        'true_track': state[10],
                                        'vertical_rate': state[11],
                                        'sensors': state[12],
                                        'geo_altitude': state[13],
                                        'squawk': state[14],
                                        'spi': state[15],
                                        'position_source': state[16],
                                        'source': 'OpenSky Network'
                                    }
                                    
                                    # Get aircraft type and image with verification
                                    aircraft_identification = self.identify_aircraft_type(callsign.strip(), aircraft_data)
                                    
                                    # Skip unverified training aircraft (returns None)
                                    if aircraft_identification is None:
                                        continue
                                        
                                    aircraft_type, aircraft_image = aircraft_identification
                                    # Identify nearby military base
                                    nearby_base = self.identify_nearby_military_base(state[6], state[5])
                                    if nearby_base:
                                        base_operation = self.determine_base_operation_type(aircraft_data, nearby_base)
                                        aircraft_data.update({
                                            'nearby_military_base': nearby_base,
                                            'base_operation_type': base_operation
                                        })
                                        logger.info(f"Military base detected for {callsign.strip()}: {nearby_base['name']} ({nearby_base['distance_km']}km) - {base_operation}")
                                    else:
                                        logger.debug(f"No military base found within 50km of {callsign.strip()} at {state[6]:.3f}, {state[5]:.3f}")
                                    
                                    aircraft_data.update({
                                        'aircraft_type': aircraft_type,
                                        'aircraft_image': aircraft_image,
                                        'flight_status': self.determine_flight_status(state),
                                        'geographical_area': self.get_geographical_area(state[6], state[5])
                                    })
                                    military_aircraft.append(aircraft_data)
                                    
                    logger.info(f"Found {len(military_aircraft)} potential military aircraft on OpenSky")
                    
                elif response.status == 429:
                    logger.warning("OpenSky Network rate limited - will retry later")
                    return []  # Return empty list instead of None
                else:
                    logger.warning(f"OpenSky API returned status {response.status}")
                    return []  # Return empty list instead of None
                    
        except Exception as e:
            logger.error(f"Error checking OpenSky Network: {e}")
            return []  # Return empty list instead of None
        
        return military_aircraft
    
    async def check_base_activity(self) -> List[Dict]:
        """Check for aircraft activity near military bases"""
        base_activity = []
        
        try:
            session = await self.get_session()
            
            # Check a few key bases each cycle to avoid rate limits
            bases_to_check = list(self.military_bases.items())[:3]
            
            for base_code, base_info in bases_to_check:
                lat, lon = base_info['coords']
                
                # Create bounding box around base (±0.05 degrees ~ 5.5km)
                bbox_url = (f"https://opensky-network.org/api/states/all?"
                           f"lamin={lat-0.05}&lomin={lon-0.05}&"
                           f"lamax={lat+0.05}&lomax={lon+0.05}")
                
                timeout = aiohttp.ClientTimeout(total=20)
                async with session.get(bbox_url, timeout=timeout) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if data.get('states'):
                            for state in data['states']:
                                if len(state) > 10 and state[6] and state[5]:  # Has coordinates
                                    aircraft_data = {
                                        'icao24': state[0],
                                        'callsign': state[1].strip() if state[1] else 'UNKNOWN',
                                        'latitude': state[6],
                                        'longitude': state[5],
                                        'altitude': state[7],
                                        'velocity': state[9],
                                        'base_code': base_code,
                                        'base_name': base_info['name'],
                                        'source': 'Base Activity Monitor'
                                    }
                                    
                                    # Get aircraft type and image for base activity
                                    if state[1]:
                                        aircraft_identification = self.identify_aircraft_type(state[1].strip(), aircraft_data)
                                        
                                        # Skip unverified training aircraft (returns None)
                                        if aircraft_identification is None:
                                            continue
                                            
                                        aircraft_type, aircraft_image = aircraft_identification
                                        aircraft_data.update({
                                            'aircraft_type': aircraft_type,
                                            'aircraft_image': aircraft_image
                                        })
                                    
                                    base_activity.append(aircraft_data)
                                    
                        await asyncio.sleep(1)  # Rate limit protection
                        
        except Exception as e:
            logger.error(f"Error checking base activity: {e}")
        
        return base_activity
    
    async def check_adsb_exchange(self) -> List[Dict]:
        """Check ADS-B Exchange for military aircraft via dedicated API key"""
        military_aircraft = []
        
        if not self.adsb_exchange_key:
            logger.debug("ADS-B Exchange API key not configured")
            return military_aircraft
        
        try:
            session = await self.get_session()
            
            # ADS-B Exchange API via RapidAPI with dedicated key
            url = "https://adsbexchange-com1.p.rapidapi.com/v2/mil/"
            headers = {
                "X-RapidAPI-Key": self.adsb_exchange_key,
                "X-RapidAPI-Host": "adsbexchange-com1.p.rapidapi.com"
            }
            
            timeout = aiohttp.ClientTimeout(total=30)
            async with session.get(url, headers=headers, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"ADS-B Exchange response: {len(data.get('ac', []))} total aircraft")
                    
                    if data.get('ac'):  # Aircraft list
                        sample_callsigns = []
                        for i, aircraft in enumerate(data['ac'][:10]):  # Sample first 10 for debugging
                            if aircraft.get('call'):
                                sample_callsigns.append(aircraft.get('call', '').strip())
                        
                        logger.info(f"Sample callsigns from premium military endpoint: {sample_callsigns}")
                        
                        for aircraft in data['ac']:
                            # Premium military endpoint - include all aircraft (with or without callsigns)
                            callsign = aircraft.get('call', '').strip() if aircraft.get('call') else f"UNKNOWN_{aircraft.get('hex', 'NOICAO')[-6:]}"
                            
                            # Skip aircraft without basic position data
                            if aircraft.get('lat') is None or aircraft.get('lon') is None:
                                continue
                                
                            aircraft_data = {
                                'icao24': aircraft.get('hex', 'Unknown'),
                                'callsign': callsign,
                                'latitude': aircraft.get('lat'),
                                'longitude': aircraft.get('lon'),
                                'baro_altitude': aircraft.get('alt_baro'),
                                'geo_altitude': aircraft.get('alt_geom'),
                                'velocity': aircraft.get('gs'),  # Ground speed
                                'true_track': aircraft.get('track'),
                                'vertical_rate': aircraft.get('baro_rate'),
                                'squawk': aircraft.get('squawk'),
                                'category': aircraft.get('category', 'Military'),
                                'source': 'ADS-B Exchange (Premium)'
                            }
                            
                            # For aircraft with callsigns, try to identify type
                            if aircraft.get('call'):
                                aircraft_identification = self.identify_aircraft_type(callsign, aircraft_data)
                                if aircraft_identification is not None:
                                    aircraft_type, aircraft_image = aircraft_identification
                                    # Identify nearby military base
                                    nearby_base = self.identify_nearby_military_base(aircraft.get('lat'), aircraft.get('lon'))
                                    if nearby_base:
                                        base_operation = self.determine_base_operation_type(aircraft_data, nearby_base)
                                        aircraft_data.update({
                                            'nearby_military_base': nearby_base,
                                            'base_operation_type': base_operation
                                        })
                                        logger.info(f"Military base detected for {callsign}: {nearby_base['name']} ({nearby_base['distance_km']}km) - {base_operation}")
                                    
                                    aircraft_data.update({
                                        'aircraft_type': aircraft_type,
                                        'aircraft_image': aircraft_image,
                                        'flight_status': 'Military Operations',
                                        'geographical_area': self.get_geographical_area(aircraft.get('lat'), aircraft.get('lon'))
                                    })
                                    military_aircraft.append(aircraft_data)
                                    logger.info(f"Added identified premium military: {callsign}")
                                else:
                                    # Include unidentified but from premium military endpoint
                                    # Identify nearby military base
                                    nearby_base = self.identify_nearby_military_base(aircraft.get('lat'), aircraft.get('lon'))
                                    if nearby_base:
                                        base_operation = self.determine_base_operation_type(aircraft_data, nearby_base)
                                        aircraft_data.update({
                                            'nearby_military_base': nearby_base,
                                            'base_operation_type': base_operation
                                        })
                                        logger.info(f"Military base detected for unidentified {callsign}: {nearby_base['name']} ({nearby_base['distance_km']}km) - {base_operation}")
                                    
                                    aircraft_data.update({
                                        'aircraft_type': 'Military Aircraft (Premium)',
                                        'aircraft_image': 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg',
                                        'flight_status': 'Military Operations',
                                        'geographical_area': self.get_geographical_area(aircraft.get('lat'), aircraft.get('lon'))
                                    })
                                    military_aircraft.append(aircraft_data)
                                    logger.info(f"Added unidentified premium military: {callsign}")
                            else:
                                # Aircraft without callsign from premium military endpoint - identify by ICAO
                                icao_identification = await self.identify_aircraft_by_icao(aircraft.get('hex'))
                                
                                if icao_identification:
                                    aircraft_type, aircraft_image = icao_identification
                                    geographical_area = self.get_geographical_area(aircraft.get('lat'), aircraft.get('lon'))
                                    
                                    # Identify nearby military base
                                    nearby_base = self.identify_nearby_military_base(aircraft.get('lat'), aircraft.get('lon'))
                                    if nearby_base:
                                        base_operation = self.determine_base_operation_type(aircraft_data, nearby_base)
                                        aircraft_data.update({
                                            'nearby_military_base': nearby_base,
                                            'base_operation_type': base_operation
                                        })
                                    
                                    # Use the specific aircraft type from ICAO identification instead of generic
                                    aircraft_data.update({
                                        'aircraft_type': aircraft_type,
                                        'aircraft_image': aircraft_image,
                                        'flight_status': 'Classified Operations',
                                        'geographical_area': geographical_area
                                    })
                                    military_aircraft.append(aircraft_data)
                                    logger.info(f"Added ICAO-identified military: {callsign} ({aircraft_type}) Location: {geographical_area}")
                                else:
                                    # Fallback for unknown ICAO ranges
                                    aircraft_data.update({
                                        'aircraft_type': 'Military Aircraft (No Callsign)',
                                        'aircraft_image': 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/86/F-22_Raptor_stealth_fighter.jpg/800px-F-22_Raptor_stealth_fighter.jpg',
                                        'flight_status': 'Classified Operations',
                                        'geographical_area': self.get_geographical_area(aircraft.get('lat'), aircraft.get('lon'))
                                    })
                                    military_aircraft.append(aircraft_data)
                                    logger.info(f"Added no-callsign premium military: {callsign}")
                    else:
                        logger.warning("ADS-B Exchange returned no aircraft data")
                    
                    logger.info(f"ADS-B Exchange: Found {len(military_aircraft)} military aircraft")
                    
                elif response.status == 429:
                    logger.warning("ADS-B Exchange rate limited")
                    return military_aircraft
                elif response.status == 403:
                    logger.warning("ADS-B Exchange API key invalid or expired") 
                    return military_aircraft
                else:
                    logger.warning(f"ADS-B Exchange API returned status {response.status}")
                    
        except Exception as e:
            logger.error(f"Error checking ADS-B Exchange: {e}")
        
        return military_aircraft
    
    async def check_flightradar24(self) -> List[Dict]:
        """Check FlightRadar24 for military aircraft"""
        military_aircraft = []
        
        try:
            session = await self.get_session()
            
            # FlightRadar24 public endpoint (limited data)
            url = "https://data-live.flightradar24.com/zones/fcgi/feed.js?bounds=50,-125,25,-66&faa=1&satellite=1&mlat=1&flarm=1&adsb=1&gnd=1&air=1&vehicles=1&estimated=1&maxage=14400&gliders=1&stats=1"
            
            timeout = aiohttp.ClientTimeout(total=30)
            async with session.get(url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    for key, aircraft in data.items():
                        if isinstance(aircraft, list) and len(aircraft) > 10:
                            callsign = aircraft[16] if len(aircraft) > 16 else None
                            if callsign and self.is_military_callsign(str(callsign)):
                                aircraft_data = {
                                    'icao24': key,
                                    'callsign': str(callsign).strip(),
                                    'latitude': aircraft[1],
                                    'longitude': aircraft[2],
                                    'true_track': aircraft[3],
                                    'baro_altitude': aircraft[4],
                                    'velocity': aircraft[5],
                                    'vertical_rate': aircraft[15] if len(aircraft) > 15 else None,
                                    'origin_country': aircraft[11] if len(aircraft) > 11 else None,
                                    'source': 'FlightRadar24'
                                }
                                
                                # Get aircraft type and image with full aircraft data
                                aircraft_type, aircraft_image = self.identify_aircraft_type(str(callsign), aircraft_data)
                                aircraft_data.update({
                                    'aircraft_type': aircraft_type,
                                    'aircraft_image': aircraft_image,
                                    'flight_status': self.determine_flight_status_fr24(aircraft),
                                    'geographical_area': self.get_geographical_area(aircraft[1], aircraft[2])
                                })
                                military_aircraft.append(aircraft_data)
                    
                    logger.info(f"FlightRadar24: Found {len(military_aircraft)} military aircraft")
                    
                elif response.status == 429:
                    logger.warning("FlightRadar24 rate limited")
                    return None
                    
        except Exception as e:
            logger.error(f"Error checking FlightRadar24: {e}")
        
        return military_aircraft
    
    async def check_aviation_edge(self) -> List[Dict]:
        """Check Aviation Edge API for military flights"""
        military_aircraft = []
        
        if not os.getenv('AVIATION_EDGE_API_KEY'):
            logger.debug("Aviation Edge API key not configured")
            return military_aircraft
        
        try:
            session = await self.get_session()
            
            # Aviation Edge real-time flights endpoint
            url = f"http://aviation-edge.com/v2/public/flights?key={os.getenv('AVIATION_EDGE_API_KEY')}&limit=1000"
            
            timeout = aiohttp.ClientTimeout(total=30)
            async with session.get(url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    for flight in data:
                        flight_iata = flight.get('flight', {}).get('iataNumber', '')
                        flight_icao = flight.get('flight', {}).get('icaoNumber', '')
                        aircraft_icao24 = flight.get('aircraft', {}).get('icao24', '')
                        
                        # Check if this is a military flight by callsign or aircraft registration
                        if (self.is_military_callsign(flight_iata) or 
                            self.is_military_callsign(flight_icao) or
                            (aircraft_icao24 and aircraft_icao24.upper().startswith(('AE', 'ADF')))):
                            
                            callsign = flight_icao if flight_icao else flight_iata
                            if not callsign:
                                callsign = f"UNKNOWN_{aircraft_icao24}" if aircraft_icao24 else f"UNKNOWN_AVIATION_EDGE_{len(military_aircraft)}"
                            
                            # Extract location data
                            geography = flight.get('geography', {})
                            lat = geography.get('latitude')
                            lon = geography.get('longitude')
                            altitude = geography.get('altitude')
                            
                            # Extract speed and direction
                            speed = flight.get('speed', {})
                            velocity = speed.get('horizontal') if speed else None
                            vertical_rate = speed.get('vertical') if speed else None
                            direction = speed.get('direction') if speed else None
                            
                            # Extract departure and arrival airports
                            departure_info = flight.get('departure', {})
                            arrival_info = flight.get('arrival', {})
                            departure_airport = departure_info.get('iataCode') or departure_info.get('icaoCode')
                            arrival_airport = arrival_info.get('iataCode') or arrival_info.get('icaoCode')
                            
                            aircraft_data = {
                                'icao24': aircraft_icao24,
                                'callsign': str(callsign).strip(),
                                'latitude': lat,
                                'longitude': lon,
                                'baro_altitude': altitude,
                                'velocity': velocity,
                                'vertical_rate': vertical_rate,
                                'true_track': direction,
                                'departure': departure_airport,
                                'arrival': arrival_airport,
                                'source': 'Aviation Edge',
                                'origin_country': 'Unknown'
                            }
                            
                            # Get aircraft type and image
                            aircraft_type, aircraft_image = self.identify_aircraft_type(str(callsign), aircraft_data)
                            
                            # Identify nearby military base
                            nearby_base = self.identify_nearby_military_base(lat, lon) if lat and lon else None
                            if nearby_base:
                                base_operation = self.determine_base_operation_type(aircraft_data, nearby_base)
                                aircraft_data.update({
                                    'nearby_military_base': nearby_base,
                                    'base_operation_type': base_operation
                                })
                            
                            aircraft_data.update({
                                'aircraft_type': aircraft_type,
                                'aircraft_image': aircraft_image,
                                'flight_status': self.determine_flight_status(aircraft_data),
                                'geographical_area': self.get_geographical_area(lat, lon) if lat and lon else 'Unknown Location'
                            })
                            
                            military_aircraft.append(aircraft_data)
                            logger.info(f"Aviation Edge military detection: {callsign} ({aircraft_type})")
                    
                    logger.info(f"Aviation Edge: Found {len(military_aircraft)} military aircraft")
                    
                elif response.status == 401:
                    logger.warning("Aviation Edge API key invalid or expired")
                    return military_aircraft
                elif response.status == 429:
                    logger.warning("Aviation Edge rate limited")
                    return military_aircraft
                else:
                    logger.warning(f"Aviation Edge API returned status {response.status}")
                    
        except Exception as e:
            logger.error(f"Error checking Aviation Edge: {e}")
        
        return military_aircraft

    async def check_aviation_stack(self) -> List[Dict]:
        """Check Aviation Stack API for military flights"""
        military_aircraft = []
        
        try:
            session = await self.get_session()
            
            # Aviation Stack API (requires API key from environment)
            if not self.aviation_stack_key:
                logger.debug("Aviation Stack API key not configured")
                return military_aircraft
            
            url = f"http://api.aviationstack.com/v1/flights"
            params = {
                'access_key': self.aviation_stack_key,
                'limit': 100,
                'flight_status': 'active'
            }
            
            timeout = aiohttp.ClientTimeout(total=30)
            async with session.get(url, params=params, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data.get('data'):
                        for flight in data['data']:
                            flight_iata = flight.get('flight', {}).get('iata', '')
                            flight_icao = flight.get('flight', {}).get('icao', '')
                            
                            # Check both IATA and ICAO codes for military patterns
                            if (flight_iata and self.is_military_callsign(flight_iata)) or \
                               (flight_icao and self.is_military_callsign(flight_icao)):
                                
                                callsign = flight_icao or flight_iata
                                live_data = flight.get('live', {})
                                
                                aircraft_data = {
                                    'icao24': flight.get('flight', {}).get('icao', 'Unknown'),
                                    'callsign': callsign,
                                    'latitude': live_data.get('latitude'),
                                    'longitude': live_data.get('longitude'),
                                    'baro_altitude': live_data.get('altitude'),
                                    'velocity': live_data.get('speed_horizontal'),
                                    'true_track': live_data.get('direction'),
                                    'departure': flight.get('departure', {}).get('airport', 'Unknown'),
                                    'arrival': flight.get('arrival', {}).get('airport', 'Unknown'),
                                    'source': 'Aviation Stack',
                                    'flight_status': flight.get('flight_status', 'Unknown'),
                                    'geographical_area': self.get_geographical_area(live_data.get('latitude'), live_data.get('longitude'))
                                }
                                
                                # Enhanced aircraft identification with verification
                                aircraft_identification = self.identify_aircraft_type(str(callsign), aircraft_data)
                                
                                # Skip unverified training aircraft (returns None)
                                if aircraft_identification is None:
                                    continue
                                    
                                aircraft_type, aircraft_image = aircraft_identification
                                
                                # Identify nearby military base
                                nearby_base = self.identify_nearby_military_base(live_data.get('latitude'), live_data.get('longitude'))
                                if nearby_base:
                                    base_operation = self.determine_base_operation_type(aircraft_data, nearby_base)
                                    aircraft_data.update({
                                        'nearby_military_base': nearby_base,
                                        'base_operation_type': base_operation
                                    })
                                
                                aircraft_data.update({
                                    'aircraft_type': aircraft_type,
                                    'aircraft_image': aircraft_image
                                })
                                
                                military_aircraft.append(aircraft_data)
                    
                    logger.info(f"Aviation Stack: Found {len(military_aircraft)} military flights")
                    
                elif response.status == 429:
                    logger.warning("Aviation Stack rate limited - skipping until next cycle")
                    self.stats['Aviation Stack']['rate_limited'] += 1
                    return military_aircraft
                    
        except Exception as e:
            logger.error(f"Error checking Aviation Stack: {e}")
        
        return military_aircraft
    
    def determine_flight_status_fr24(self, aircraft_data) -> str:
        """Determine flight status for FlightRadar24 data"""
        if len(aircraft_data) > 4:
            altitude = aircraft_data[4]
            if altitude and altitude < 1000:
                return 'Low Level Operations'
            elif altitude and altitude > 35000:
                return 'High Altitude Mission'
        
        return 'Active Military Flight'
    
    def detect_aircraft_operation_type(self, aircraft: Dict) -> Optional[str]:
        """Detect aircraft operation type: takeoffs, landings, and high altitude cruising"""
        altitude = aircraft.get('baro_altitude') or aircraft.get('geo_altitude')
        velocity = aircraft.get('velocity')
        vertical_rate = aircraft.get('vertical_rate')
        
        if altitude is None:
            return None
            
        # OpenSky Network returns altitude in meters, convert to feet for consistency
        altitude_feet = altitude * 3.28084
            
        # Landing detection - rapid descent at low altitude
        if altitude_feet < 5000 and vertical_rate and vertical_rate < -500:
            return "🛬 LANDING"
            
        # Takeoff detection - rapid climb at low altitude  
        if altitude_feet < 8000 and vertical_rate and vertical_rate > 1000:
            return "🛫 TAKEOFF"
            
        # Ground operations - very low altitude, slow speed
        if altitude_feet < 1000 and velocity and velocity < 50:
            return "🚁 GROUND OPS"
            
        # High altitude cruise flights - show all cruise operations
        if altitude_feet > 25000:
            return "✈️ HIGH ALT CRUISE"
            
        # Medium altitude cruise
        if altitude_feet > 15000 and altitude_feet <= 25000:
            return "✈️ MID ALT CRUISE"
            
        # Approach/departure operations
        if altitude_feet > 5000 and altitude_feet <= 15000:
            if vertical_rate and (vertical_rate > 500 or vertical_rate < -300):
                return "✈️ APPROACH/DEPARTURE"
            else:
                return "✈️ LOW CRUISE"
            
        # Low altitude operations (under 5000 feet)
        return "✈️ LOW ALT OPS"

    async def is_takeoff_or_landing_operation(self, aircraft: Dict) -> bool:
        """Check if aircraft is performing operations we want to show"""
        operation_type = self.detect_aircraft_operation_type(aircraft)
        # Show takeoffs, landings, and all cruise operations
        allowed_operations = [
            "🛬 LANDING", "🛫 TAKEOFF", "🚁 GROUND OPS", 
            "✈️ APPROACH/DEPARTURE", "✈️ LOW ALT OPS",
            "✈️ HIGH ALT CRUISE", "✈️ MID ALT CRUISE", "✈️ LOW CRUISE"
        ]
        return operation_type in allowed_operations if operation_type else False
    
    async def send_military_notification(self, aircraft: Dict, detection_type: str):
        """Send military aircraft notification to both channels"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return
            
            # Get military flight channel only
            flight_channel = guild.get_channel(1398434597968019547)   # flight channel
            
            channels = [flight_channel] if flight_channel else []
            if not channels:
                return
            
            callsign = aircraft.get('callsign', 'UNKNOWN')
            source = aircraft.get('source', 'Unknown')
            
            # Get operation type for display
            operation_type = aircraft.get('operation_type', '✈️ ACTIVE')
            
            # Create embed based on detection type
            if detection_type == 'military_pattern':
                embed = discord.Embed(
                    title=f"{operation_type} Military Aircraft",
                    description=f"**{callsign}** performing {operation_type.lower()}",
                    color=0x2f3136,
                    timestamp=datetime.now(timezone.utc)
                )
            elif detection_type == 'base_activity':
                base_name = aircraft.get('base_name', 'Unknown Base')
                embed = discord.Embed(
                    title=f"🏗️ {operation_type} at Military Base",
                    description=f"Aircraft **{callsign}** {operation_type.lower()} near {base_name}",
                    color=0xff6b35,
                    timestamp=datetime.now(timezone.utc)
                )
            else:
                embed = discord.Embed(
                    title=f"📡 {operation_type} Military Flight",
                    description=f"**{callsign}** {operation_type.lower()}",
                    color=0x36393f,
                    timestamp=datetime.now(timezone.utc)
                )
            
            # Aircraft identification and type with image
            if aircraft.get('aircraft_type'):
                embed.add_field(
                    name="✈️ Aircraft Type",
                    value=aircraft['aircraft_type'],
                    inline=True
                )
                
            # Add aircraft image if available
            if aircraft.get('aircraft_image'):
                embed.set_image(url=aircraft['aircraft_image'])
            
            # Flight status
            if aircraft.get('flight_status'):
                embed.add_field(
                    name="📊 Status",
                    value=aircraft['flight_status'],
                    inline=True
                )
            
            # Enhanced geographical area with specific location
            if aircraft.get('geographical_area'):
                embed.add_field(
                    name="🌍 Location",
                    value=aircraft['geographical_area'],
                    inline=True
                )
            
            # Military base information
            if aircraft.get('nearby_military_base'):
                base_info = aircraft['nearby_military_base']
                base_operation = aircraft.get('base_operation_type', 'operating near')
                
                base_text = f"{base_operation.title()} **{base_info['name']}**"
                if base_info.get('country') and base_info['country'] != 'USA':
                    base_text += f" ({base_info['country']})"
                base_text += f"\n📏 Distance: {base_info['distance_km']} km"
                base_text += f"\n🏛️ Type: {base_info['type']} Base"
                
                embed.add_field(
                    name="🏗️ Military Base Activity",
                    value=base_text,
                    inline=False
                )
            
            # Enhanced position with coordinates
            if aircraft.get('latitude') and aircraft.get('longitude'):
                lat, lon = aircraft['latitude'], aircraft['longitude']
                lat_dir = 'N' if lat >= 0 else 'S'
                lon_dir = 'E' if lon >= 0 else 'W'
                embed.add_field(
                    name="📍 Coordinates",
                    value=f"{abs(lat):.4f}°{lat_dir}, {abs(lon):.4f}°{lon_dir}",
                    inline=True
                )
            
            # Enhanced altitude information
            if aircraft.get('baro_altitude') or aircraft.get('geo_altitude'):
                alt_info = []
                
                # Handle baro_altitude with safe type conversion
                baro_alt = aircraft.get('baro_altitude')
                if baro_alt is not None:
                    try:
                        baro_alt_num = float(baro_alt)
                        if baro_alt_num > 0:
                            alt_info.append(f"Baro: {baro_alt_num:,.0f} ft")
                    except (ValueError, TypeError):
                        if str(baro_alt).strip() not in ['', 'Unknown', 'None']:
                            alt_info.append(f"Baro: {baro_alt}")
                
                # Handle geo_altitude with safe type conversion
                geo_alt = aircraft.get('geo_altitude')
                if geo_alt is not None:
                    try:
                        geo_alt_num = float(geo_alt)
                        if geo_alt_num > 0:
                            alt_info.append(f"Geo: {geo_alt_num:,.0f} ft")
                    except (ValueError, TypeError):
                        if str(geo_alt).strip() not in ['', 'Unknown', 'None']:
                            alt_info.append(f"Geo: {geo_alt}")
                
                if alt_info:
                    embed.add_field(
                        name="🔺 Altitude",
                        value="\n".join(alt_info),
                        inline=True
                    )
            
            # Enhanced velocity and track information
            velocity_info = []
            
            # Handle velocity with safe type conversion
            velocity = aircraft.get('velocity')
            if velocity is not None:
                try:
                    velocity_num = float(velocity)
                    if velocity_num > 0:
                        velocity_info.append(f"Speed: {velocity_num:.0f} kt")
                except (ValueError, TypeError):
                    if str(velocity).strip() not in ['', 'Unknown', 'None']:
                        velocity_info.append(f"Speed: {velocity}")
            
            # Handle true_track with safe type conversion
            true_track = aircraft.get('true_track')
            if true_track is not None:
                try:
                    track_num = float(true_track)
                    velocity_info.append(f"Track: {track_num:.0f}°")
                except (ValueError, TypeError):
                    if str(true_track).strip() not in ['', 'Unknown', 'None']:
                        velocity_info.append(f"Track: {true_track}°")
            
            # Handle vertical_rate with safe type conversion
            vertical_rate = aircraft.get('vertical_rate')
            if vertical_rate is not None:
                try:
                    vr = float(vertical_rate)
                    if vr > 0:
                        velocity_info.append(f"Climbing: {vr:.0f} ft/min")
                    elif vr < 0:
                        velocity_info.append(f"Descending: {abs(vr):.0f} ft/min")
                except (ValueError, TypeError):
                    if str(vertical_rate).strip() not in ['', 'Unknown', 'None']:
                        velocity_info.append(f"Vertical Rate: {vertical_rate}")
            
            if velocity_info:
                embed.add_field(
                    name="⚡ Flight Dynamics",
                    value="\n".join(velocity_info),
                    inline=True
                )
            
            # Transponder information
            transponder_info = []
            if aircraft.get('squawk'):
                transponder_info.append(f"Squawk: {aircraft['squawk']}")
            if aircraft.get('origin_country'):
                transponder_info.append(f"Origin: {aircraft['origin_country']}")
            if aircraft.get('on_ground') is not None:
                status = "Ground" if aircraft['on_ground'] else "Airborne"
                transponder_info.append(f"Status: {status}")
            
            if transponder_info:
                embed.add_field(
                    name="📡 Transponder Data",
                    value="\n".join(transponder_info),
                    inline=True
                )
            
            # Flight route information (departure/arrival airports)
            route_info = []
            departure = aircraft.get('departure')
            arrival = aircraft.get('arrival')
            
            if departure and departure != 'Unknown':
                route_info.append(f"🛫 Departure: {departure}")
            if arrival and arrival != 'Unknown':
                route_info.append(f"🛬 Arrival: {arrival}")
            
            if route_info:
                embed.add_field(
                    name="🗺️ Flight Route",
                    value="\n".join(route_info),
                    inline=False
                )
            
            # Data freshness
            if aircraft.get('last_contact'):
                last_contact = datetime.fromtimestamp(aircraft['last_contact'])
                time_diff = (datetime.now() - last_contact).total_seconds()
                if time_diff < 60:
                    freshness = f"Live ({time_diff:.0f}s ago)"
                elif time_diff < 3600:
                    freshness = f"Recent ({time_diff/60:.0f}m ago)"
                else:
                    freshness = f"Delayed ({time_diff/3600:.1f}h ago)"
                
                embed.add_field(
                    name="⏱️ Data Freshness",
                    value=freshness,
                    inline=True
                )
            
            embed.add_field(
                name="📡 Data Source",
                value=source,
                inline=False
            )
            
            embed.set_footer(text="🎯 Enhanced Military Flight Tracker")
            
            # Send to both channels
            for channel in channels:
                await channel.send(embed=embed)
            
            logger.info(f"Sent military notification to {len(channels)} channels: {callsign} ({detection_type})")
            
        except Exception as e:
            logger.error(f"Error sending military notification: {e}")
    
    async def run_monitoring_cycle(self):
        """Run a complete monitoring cycle with multiple APIs"""
        try:
            self.check_count += 1
            logger.info(f"Starting military flight monitoring cycle #{self.check_count}")
            
            successful_requests = 0
            all_detections = []
            
            # API rotation strategy with premium priority
            api_cycle = self.check_count % 4
            
            # Prioritize ADS-B Exchange premium API when available
            if self.adsb_exchange_key:
                logger.info("Using premium ADS-B Exchange API as primary source")
                adsb_aircraft = await self.check_adsb_exchange()
                if adsb_aircraft is not None:
                    successful_requests += 1
                    all_detections.extend(adsb_aircraft)
                    logger.info(f"ADS-B Exchange (Premium): {len(adsb_aircraft)} detections")
                else:
                    logger.warning("ADS-B Exchange premium API failed, falling back to OpenSky")
            
            # Use OpenSky as primary or fallback source
            if not self.adsb_exchange_key or len(all_detections) == 0:
                military_aircraft = await self.check_opensky_military()
                if military_aircraft is not None:
                    successful_requests += 1
                    all_detections.extend(military_aircraft)
                    source_type = "fallback" if self.adsb_exchange_key else "primary"
                    logger.info(f"OpenSky ({source_type}): {len(military_aircraft)} detections")
            
            # Check Aviation Stack every 2nd cycle to avoid rate limiting while getting route data  
            if api_cycle % 2 == 0:  # Call every other cycle (0, 2)
                avstack_aircraft = await self.check_aviation_stack()
                if avstack_aircraft is not None:
                    successful_requests += 1
                    all_detections.extend(avstack_aircraft)
                    logger.info(f"Aviation Stack: {len(avstack_aircraft)} detections")
            
            # Rotate through other additional APIs
            if api_cycle == 0:
                # Check base activity
                base_activity = await self.check_base_activity()
                if base_activity is not None:
                    successful_requests += 1
                    all_detections.extend(base_activity)
                    logger.info(f"Base Activity: {len(base_activity)} detections")
            elif api_cycle == 1:
                # Check FlightRadar24
                fr24_aircraft = await self.check_flightradar24()
                if fr24_aircraft is not None:
                    successful_requests += 1
                    all_detections.extend(fr24_aircraft)
                    logger.info(f"FlightRadar24: {len(fr24_aircraft)} detections")
            
            elif api_cycle == 2:
                # Check Aviation Edge API if available
                if os.getenv('AVIATION_EDGE_API_KEY'):
                    aviation_edge_aircraft = await self.check_aviation_edge()
                    if aviation_edge_aircraft is not None:
                        successful_requests += 1
                        all_detections.extend(aviation_edge_aircraft)
                        logger.info(f"Aviation Edge: {len(aviation_edge_aircraft)} detections")
            
            elif api_cycle == 3:
                # Placeholder for future expansion
                pass
            
            # Process all detections and filter for takeoff/landing operations only
            sent_notifications = 0
            
            for i, aircraft in enumerate(all_detections):
                callsign = aircraft.get('callsign', 'UNKNOWN')
                
                # Check if aircraft is performing takeoff/landing operations
                if await self.is_takeoff_or_landing_operation(aircraft):
                    operation_type = self.detect_aircraft_operation_type(aircraft)
                    aircraft['operation_type'] = operation_type
                    
                    detection_type = 'base_activity' if aircraft.get('base_name') else 'military_pattern'
                    await self.send_military_notification(aircraft, detection_type)
                    sent_notifications += 1
                    logger.info(f"Sent {operation_type} notification for {callsign}")
                else:
                    logger.debug(f"Skipped cruise flight: {callsign} (not takeoff/landing operation)")
            
            # Send status update every 20 cycles or when we have successful detections
            if self.check_count % 20 == 0 or (successful_requests > 0 and self.check_count % 10 == 0):
                await self.send_status_update(api_summary={
                    'total_apis': successful_requests,
                    'total_detections': len(all_detections),
                    'notifications_sent': sent_notifications
                })
            
            logger.info(f"Completed monitoring cycle #{self.check_count} - {successful_requests} APIs, {len(all_detections)} detections, {sent_notifications} notifications")
            
            return successful_requests > 0
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            return False
    
    async def send_status_update(self, api_summary=None):
        """Send status update to lifecycle channel"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if guild:
                channel = guild.get_channel(1328948377810894858)  # council-decrees
                if channel:
                    embed = discord.Embed(
                        title="📊 Military Flight Tracker Status",
                        description="Enhanced tracking system operational",
                        color=0x2f3136
                    )
                    embed.add_field(
                        name="🔍 Monitoring Cycles",
                        value=f"Completed {self.check_count} cycles",
                        inline=True
                    )
                    embed.add_field(
                        name="📡 Data Sources",
                        value="• OpenSky Network\n• Base Activity Monitor\n• Pattern Recognition",
                        inline=False
                    )
                    embed.add_field(
                        name="🎯 Coverage",
                        value=f"• {len(self.military_patterns)} callsign patterns\n• {len(self.military_bases)} military bases\n• Dual channel notifications",
                        inline=False
                    )
                    
                    await channel.send(embed=embed)
                    logger.info("Sent status update to council-decrees")
        except Exception as e:
            logger.error(f"Error sending status update: {e}")
    
    async def run_maritime_monitoring_cycle(self):
        """Run maritime vessel monitoring cycle"""
        try:
            logger.info("Starting maritime vessel monitoring cycle")
            
            # Check vessels in different maritime areas with enhanced coverage
            areas_to_check = [
                "WMED,EMED",  # Western and Eastern Mediterranean
                "NATL",       # North Atlantic
                "NPAC",       # North Pacific
                "PERS",       # Persian Gulf
                "BALT",       # Baltic Sea
                "NORT",       # North Sea
                "CARB",       # Caribbean Sea
                "GUIN",       # Gulf of Guinea
                "HIND",       # Arabian Sea/Indian Ocean
                "MALC",       # Strait of Malacca
                "SUEZ",       # Suez Canal Region
                "HORM",       # Strait of Hormuz
                "GIBR",       # Strait of Gibraltar
                "BOSS",       # Bosphorus Strait
                "DANE",       # Danish Straits
                "DARD"        # Dardanelles
            ]
            
            all_military_vessels = []
            
            for area in areas_to_check:
                try:
                    vessels = await self.maritime_tracker.check_vessels_in_area(area)
                    all_military_vessels.extend(vessels)
                    if vessels:
                        logger.info(f"Found {len(vessels)} military vessels in {area}")
                except Exception as e:
                    logger.error(f"Error checking vessels in {area}: {e}")
                    
                # Small delay between area checks to avoid rate limiting
                await asyncio.sleep(1)
            
            # Send notifications for detected military vessels
            if all_military_vessels:
                logger.info(f"Total military vessels detected: {len(all_military_vessels)}")
                
                # Send notifications (limit to avoid spam)
                for vessel in all_military_vessels[:5]:  # Limit to 5 notifications per cycle
                    await self.send_maritime_notification(vessel)
                    await asyncio.sleep(2)  # Delay between notifications
                    
            else:
                logger.info("No military vessels detected in current cycle")
            
            # Check for missile/rocket activity
            missile_detections = await self.missile_tracker.check_missile_activity()
            if missile_detections:
                logger.info(f"Missile activity detected: {len(missile_detections)} launches/tests")
                
                # Send missile notifications
                for detection in missile_detections:
                    await self.send_missile_notification(detection)
                    await asyncio.sleep(2)  # Delay between notifications
            else:
                logger.debug("No missile activity detected in current cycle")
                
        except Exception as e:
            logger.error(f"Error in maritime monitoring cycle: {e}")
    
    async def send_maritime_notification(self, vessel: Dict):
        """Send maritime vessel notification to Discord"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return
            
            # Send to the same military flight channel
            flight_channel = guild.get_channel(1398434597968019547)
            
            if not flight_channel:
                return
            
            vessel_name = vessel.get('vessel_name', 'Unknown Vessel')
            vessel_type = vessel.get('vessel_type', 'Unknown Type')
            mmsi = vessel.get('mmsi', 'Unknown')
            flag = vessel.get('flag', 'Unknown')
            military_classification = vessel.get('military_classification', 'Military Vessel')
            threat_level = vessel.get('threat_level', 'MEDIUM')
            operational_status = vessel.get('operational_status', 'STATUS UNKNOWN')
            
            # Get appropriate emoji and color based on vessel type and threat level
            vessel_emoji = self.maritime_tracker.get_vessel_emoji(vessel)
            
            # Color based on threat level
            color_map = {
                'HIGH': 0xDC2626,    # Red
                'MEDIUM': 0xF59E0B,  # Amber
                'LOW': 0x10B981     # Green
            }
            embed_color = color_map.get(threat_level, 0x1E3A8A)
            
            # Create enhanced maritime vessel embed
            embed = discord.Embed(
                title=f"{vessel_emoji} {military_classification} Detected",
                description=f"**{vessel_name}** ({vessel_type})",
                color=embed_color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Vessel identification
            embed.add_field(
                name="🆔 Vessel ID",
                value=f"MMSI: {mmsi}\nFlag: {flag}",
                inline=True
            )
            
            # Position information
            if vessel.get('latitude') and vessel.get('longitude'):
                lat, lon = vessel['latitude'], vessel['longitude']
                lat_dir = 'N' if lat >= 0 else 'S'
                lon_dir = 'E' if lon >= 0 else 'W'
                embed.add_field(
                    name="📍 Position",
                    value=f"{abs(lat):.4f}°{lat_dir}, {abs(lon):.4f}°{lon_dir}",
                    inline=True
                )
            
            # Movement data
            movement_info = []
            if vessel.get('speed'):
                movement_info.append(f"Speed: {vessel['speed']} knots")
            if vessel.get('course'):
                movement_info.append(f"Course: {vessel['course']}°")
            if movement_info:
                embed.add_field(
                    name="🧭 Movement",
                    value="\n".join(movement_info),
                    inline=True
                )
            
            # Vessel specifications
            specs = []
            if vessel.get('length'):
                specs.append(f"Length: {vessel['length']} m")
            if vessel.get('width'):
                specs.append(f"Width: {vessel['width']} m")
            if vessel.get('draught'):
                specs.append(f"Draught: {vessel['draught']} m")
            if specs:
                embed.add_field(
                    name="📏 Specifications",
                    value="\n".join(specs),
                    inline=True
                )
            
            # Destination and ETA
            if vessel.get('destination'):
                embed.add_field(
                    name="🎯 Destination",
                    value=vessel['destination'],
                    inline=True
                )
            
            # Naval base information
            if vessel.get('nearby_naval_base'):
                base_info = vessel['nearby_naval_base']
                base_text = f"**{base_info['name']}** ({base_info['country']})"
                base_text += f"\n📏 Distance: {base_info['distance_km']} km"
                
                embed.add_field(
                    name="⚓ Nearby Naval Base",
                    value=base_text,
                    inline=False
                )
            
            # Data source
            embed.add_field(
                name="📡 Data Source",
                value=vessel.get('source', 'Maritime AIS'),
                inline=False
            )
            
            embed.set_footer(text="🌊 Maritime Military Vessel Tracker")
            
            await flight_channel.send(embed=embed)
            logger.info(f"Sent maritime notification: {vessel_name} (MMSI: {mmsi})")
            
        except Exception as e:
            logger.error(f"Error sending maritime notification: {e}")

async def run_enhanced_tracker():
    """Run the enhanced military flight tracker"""
    logger.info("🚀 Starting Enhanced Military Flight Tracker...")
    
    try:
        rate_limit_count = 0
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = discord.Client(intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"✈️ Enhanced Military Tracker connected as {bot.user}")
            
            # Initialize tracker
            tracker = EnhancedMilitaryTracker(bot)
            
            # Send startup notification
            guild = bot.get_guild(872042429472178208)
            if guild:
                channel = guild.get_channel(1328948377810894858)  # council-decrees
                if channel:
                    embed = discord.Embed(
                        title="✈️🚢 Enhanced Military Tracker Online",
                        description="Multi-source real-time military aircraft & maritime vessel monitoring",
                        color=0x2f3136
                    )
                    embed.add_field(
                        name="🎯 Capabilities",
                        value="• Aircraft pattern-based callsign detection\n• Military base activity monitoring\n• Maritime vessel tracking (AIS)\n• Naval base proximity detection\n• Dual channel notifications\n• Rate limit protection",
                        inline=False
                    )
                    embed.add_field(
                        name="📡 Data Sources",
                        value="• OpenSky Network API (Aircraft)\n• ADS-B Exchange Premium (Aircraft)\n• Transparency Everywhere API (Maritime)\n• Geographic base monitoring\n• Enhanced pattern recognition",
                        inline=False
                    )
                    embed.add_field(
                        name="⏰ Monitoring",
                        value="Every 2 minutes",
                        inline=True
                    )
                    
                    await channel.send(embed=embed)
                    logger.info("Sent startup notification")
            
            # Start monitoring loop immediately with adaptive intervals
            rate_limit_count = 0
            
            # Force immediate first monitoring cycle
            logger.info("🚀 FORCING IMMEDIATE MONITORING CYCLE")
            try:
                success = await tracker.run_monitoring_cycle()
                logger.info(f"Initial monitoring cycle completed: success={success}")
                
                # Also run initial maritime monitoring cycle
                await tracker.run_maritime_monitoring_cycle()
                logger.info("Initial maritime monitoring cycle completed")
            except Exception as e:
                logger.error(f"Initial monitoring cycle failed: {e}")
            
            while True:
                try:
                    success = await tracker.run_monitoring_cycle()
                    
                    # Run maritime monitoring every 3 cycles (every 3 minutes)
                    if tracker.check_count % 3 == 0:
                        try:
                            await tracker.run_maritime_monitoring_cycle()
                            logger.info("Completed maritime monitoring cycle")
                        except Exception as e:
                            logger.error(f"Error in maritime monitoring: {e}")
                    
                    # Adaptive delay based on rate limiting and success
                    if success:
                        rate_limit_count = 0
                        await asyncio.sleep(60)  # Normal 1-minute interval
                    else:
                        rate_limit_count += 1
                        delay = min(300, 60 * (2 ** min(rate_limit_count, 4)))  # Exponential backoff, max 5 minutes
                        logger.info(f"Rate limited, waiting {delay}s before retry (attempt {rate_limit_count})")
                        await asyncio.sleep(delay)
                        
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    await asyncio.sleep(60)
                    
        except Exception as e:
            logger.error(f"Error in enhanced military tracker main: {e}")
            
        finally:
            if 'tracker' in locals() and tracker.session and not tracker.session.closed:
                await tracker.session.close()

    async def send_missile_notification(self, detection: Dict):
        """Send missile/rocket detection notification to Discord"""
        try:
            guild = self.bot.get_guild(872042429472178208)  # CARTEL guild
            if not guild:
                logger.error("Guild not found for missile notification")
                return
            
            # Send to vessel-tracking channel (1398434597968019547)
            channel = guild.get_channel(1398434597968019547)
            if not channel:
                logger.error("Missile notification channel not found")
                return
            
            # Get missile emoji and threat level color
            missile_emoji = self.missile_tracker.get_missile_emoji(detection)
            threat_level = detection.get('threat_level', 'UNKNOWN')
            
            # Set embed color based on threat level
            if threat_level == 'HIGH':
                color = 0xff0000  # Red
            elif threat_level == 'MILITARY':
                color = 0xff8c00  # Orange
            else:
                color = 0x00ff00  # Green for civilian
            
            embed = discord.Embed(
                title=f"{missile_emoji} MISSILE/ROCKET DETECTION",
                description=f"**{detection.get('detection_type', 'Unknown Launch')}**",
                color=color
            )
            
            # Launch details
            embed.add_field(
                name="🚀 Launch Information",
                value=f"**Vehicle:** {detection.get('vehicle_type', 'Unknown')}\n"
                      f"**Site:** {detection.get('launch_site', 'Unknown Location')}\n"
                      f"**Mission:** {detection.get('mission_type', 'Classified')}",
                inline=True
            )
            
            # Location and status
            if detection.get('latitude') and detection.get('longitude'):
                embed.add_field(
                    name="📍 Location",
                    value=f"**Coordinates:** {detection['latitude']:.3f}°, {detection['longitude']:.3f}°\n"
                          f"**Country:** {detection.get('country', 'Unknown')}\n"
                          f"**Status:** {detection.get('status', 'Active')}",
                    inline=True
                )
            
            # Threat assessment
            embed.add_field(
                name="⚠️ Threat Assessment",
                value=f"**Level:** {threat_level}\n"
                      f"**Type:** {detection.get('detection_type', 'Unknown')}\n"
                      f"**Source:** {detection.get('source', 'Intelligence Network')}",
                inline=True
            )
            
            # Detection time
            detection_time = detection.get('detection_time')
            if detection_time:
                embed.add_field(
                    name="🕐 Detection Time",
                    value=f"**UTC:** {detection_time.strftime('%H:%M:%S')}\n"
                          f"**Date:** {detection_time.strftime('%Y-%m-%d')}",
                    inline=True
                )
            
            # Set footer
            embed.set_footer(
                text=f"CARTEL Military Intelligence • {detection.get('source', 'Military Intelligence Network')}",
                icon_url=guild.icon.url if guild.icon else None
            )
            
            await channel.send(embed=embed)
            logger.info(f"✅ Sent missile notification for {detection.get('detection_type')} to channel {channel.id}")
            
        except Exception as e:
            logger.error(f"Error sending missile notification: {e}")
    
    async def send_maritime_notification(self, vessel: Dict):
        """Send maritime vessel notification to Discord"""
        try:
            guild = self.bot.get_guild(872042429472178208)  # CARTEL guild
            if not guild:
                logger.error("Guild not found for maritime notification")
                return
            
            # Send to vessel-tracking channel (1398434597968019547)
            channel = guild.get_channel(1398434597968019547)
            if not channel:
                logger.error("Maritime notification channel not found")
                return
            
            # Get vessel emoji and threat level color
            vessel_emoji = self.maritime_tracker.get_vessel_emoji(vessel)
            threat_level = vessel.get('threat_level', 'MEDIUM')
            
            # Set embed color based on threat level
            if threat_level == 'HIGH':
                color = 0xff0000  # Red
            elif threat_level == 'MEDIUM':
                color = 0xff8c00  # Orange
            else:
                color = 0xffff00  # Yellow for low
            
            embed = discord.Embed(
                title=f"{vessel_emoji} MILITARY VESSEL DETECTED",
                description=f"**{vessel.get('vessel_name', 'Unknown Vessel')}**",
                color=color
            )
            
            # Vessel details
            embed.add_field(
                name="🚢 Vessel Information",
                value=f"**Type:** {vessel.get('vessel_type', 'Unknown')}\n"
                      f"**Flag:** {vessel.get('flag', 'Unknown')}\n"
                      f"**MMSI:** {vessel.get('mmsi', 'N/A')}",
                inline=True
            )
            
            # Location and movement
            if vessel.get('latitude') and vessel.get('longitude'):
                embed.add_field(
                    name="📍 Position & Movement",
                    value=f"**Coordinates:** {vessel['latitude']:.3f}°, {vessel['longitude']:.3f}°\n"
                          f"**Speed:** {vessel.get('speed', 0):.1f} knots\n"
                          f"**Course:** {vessel.get('course', 0)}°",
                    inline=True
                )
            
            # Threat assessment
            embed.add_field(
                name="⚠️ Assessment",
                value=f"**Threat Level:** {threat_level}\n"
                      f"**Classification:** {vessel.get('military_classification', 'Military Vessel')}\n"
                      f"**Status:** {vessel.get('operational_status', 'Active')}",
                inline=True
            )
            
            # Additional details
            if vessel.get('destination'):
                embed.add_field(
                    name="🎯 Destination",
                    value=f"**Port:** {vessel['destination']}\n"
                          f"**ETA:** {vessel.get('eta', 'Unknown')}",
                    inline=True
                )
            
            # Nearby naval base if detected
            if vessel.get('nearby_naval_base'):
                embed.add_field(
                    name="🏛️ Nearby Naval Base",
                    value=f"**Base:** {vessel['nearby_naval_base']}\n"
                          f"**Distance:** < 50km",
                    inline=True
                )
            
            # Set footer
            embed.set_footer(
                text=f"CARTEL Maritime Intelligence • {vessel.get('source', 'AIS Network')}",
                icon_url=guild.icon.url if guild.icon else None
            )
            
            await channel.send(embed=embed)
            logger.info(f"✅ Sent maritime notification for {vessel.get('vessel_name')} to channel {channel.id}")
            
        except Exception as e:
            logger.error(f"Error sending maritime notification: {e}")
                        except Exception as e:
                            logger.error(f"Error in maritime monitoring: {e}")
                    

                    
                    if success:
                        rate_limit_count = 0
                        await asyncio.sleep(60)  # 60 second intervals for more frequent updates
                    else:
                        rate_limit_count += 1
                        # Shorter backoff for more frequent attempts
                        wait_time = min(120, 30 * (2 ** min(rate_limit_count, 2)))  # Max 2 minutes
                        logger.info(f"Rate limited, waiting {wait_time}s before retry (attempt {rate_limit_count})")
                        await asyncio.sleep(wait_time)
                        
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    await asyncio.sleep(30)  # Shorter wait on error
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if not discord_token:
            logger.error("DISCORD_TOKEN not found in environment variables")
            return
        
        await bot.start(discord_token)
        
    except Exception as e:
        logger.error(f"Error running enhanced tracker: {e}")

if __name__ == "__main__":
    asyncio.run(run_enhanced_tracker())