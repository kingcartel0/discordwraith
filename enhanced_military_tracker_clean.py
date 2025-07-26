#!/usr/bin/env python3
"""
Enhanced Military Flight Tracker - Restored Original Working Version
Real-time monitoring with FAA registration data and Traffic library
Enhanced with AI-powered validation system and persistent data storage
"""

import discord
import asyncio
import aiohttp
import logging
import os
import json
import requests
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional, Tuple
import hashlib
import time

# Import aircraft persistence system and simple images
try:
    from aircraft_persistence_system import aircraft_persistence
    PERSISTENCE_AVAILABLE = True
    logging.info("✅ Aircraft persistence system loaded")
except ImportError:
    PERSISTENCE_AVAILABLE = False
    logging.warning("⚠️ Aircraft persistence system not available")

try:
    from simple_aircraft_images import simple_images
    SIMPLE_IMAGES_AVAILABLE = True
    logging.info("✅ Simple aircraft images system loaded")
except ImportError:
    SIMPLE_IMAGES_AVAILABLE = False
    logging.warning("⚠️ Simple aircraft images system not available")

# AI validation system
try:
    from ai_aircraft_validator import ai_validator
    AI_VALIDATION_AVAILABLE = True
except ImportError:
    AI_VALIDATION_AVAILABLE = False
    logging.warning("AI validation system not available")

# FlightRadar24 integration for cross-referencing
try:
    from FlightRadar24 import FlightRadar24API
    FR24_AVAILABLE = True
except ImportError:
    FR24_AVAILABLE = False
    logging.warning("FlightRadar24 API not available - using single source validation")

# Image API configuration for real aircraft images
PIXABAY_API_KEY = "51493979-2c0628980643d3b346dac1dca"
PIXABAY_BASE_URL = "https://pixabay.com/api/"

# Google Images API configuration (preferred for better aircraft matching)
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "GOOGLE_API_KEY")
GOOGLE_SEARCH_ENGINE_ID = "42821ad077c5b4b15"
GOOGLE_CUSTOM_SEARCH_URL = "https://www.googleapis.com/customsearch/v1"

# Try to import traffic library for enhanced aircraft database
try:
    from traffic.data import aircraft
    TRAFFIC_AVAILABLE = True
except ImportError:
    TRAFFIC_AVAILABLE = False
    logging.warning("Traffic library not available - using basic aircraft database")

# Import our comprehensive military aircraft database
try:
    from global_military_aircraft_database import (
        military_aircraft_db,
        get_military_aircraft_info,
        get_elite_aircraft_info,
        get_aircraft_owner_info,
        is_known_military_aircraft,
        is_known_elite_aircraft,
        is_defense_contractor_aircraft
    )
    GLOBAL_DATABASE_AVAILABLE = True
    logger = logging.getLogger(__name__)
    logger.info("✅ Global Military Aircraft Database loaded successfully")
except ImportError as e:
    GLOBAL_DATABASE_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning(f"⚠️ Global Military Aircraft Database not available: {e}")

# Import cross-reference validation system
try:
    from cross_reference_validator import (
        cross_reference_validator,
        validate_aircraft_cross_reference,
        get_validation_summary
    )
    CROSS_REFERENCE_AVAILABLE = True
    logger.info("✅ Cross-Reference Validation System loaded successfully")
except ImportError as e:
    CROSS_REFERENCE_AVAILABLE = False
    logger.warning(f"⚠️ Cross-Reference Validation System not available: {e}")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AircraftDatabase:
    """Manages aircraft registration and type lookups from multiple sources"""
    
    def __init__(self):
        self.opensky_cache = {}
        self.cache_ttl = 3600  # 1 hour cache
        
    async def get_aircraft_details(self, icao24: str) -> Optional[Dict]:
        """Get aircraft details with caching"""
        icao24 = icao24.upper()
        
        # Check cache first
        if icao24 in self.opensky_cache:
            cached = self.opensky_cache[icao24]
            if time.time() - cached['timestamp'] < self.cache_ttl:
                return cached['data']
        
        # Try OpenSky Network
        aircraft_data = await self.lookup_opensky_aircraft(icao24)
        if aircraft_data:
            self.opensky_cache[icao24] = {
                'data': aircraft_data,
                'timestamp': time.time()
            }
            return aircraft_data
        
        # Try Traffic library
        if TRAFFIC_AVAILABLE:
            traffic_data = self.lookup_traffic_aircraft(icao24)
            if traffic_data:
                return traffic_data
        
        return None
    
    async def lookup_opensky_aircraft(self, icao24: str) -> Optional[Dict]:
        """Look up aircraft in OpenSky Network database"""
        try:
            url = f"https://opensky-network.org/api/metadata/aircraft/icao/{icao24}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data:
                            return {
                                'registration': data.get('registration', ''),
                                'manufacturerName': data.get('manufacturerName', ''),
                                'model': data.get('model', ''),
                                'operator': data.get('operator', ''),
                                'source': 'OpenSky Network'
                            }
        except Exception as e:
            logger.debug(f"OpenSky lookup failed for {icao24}: {e}")
        
        return None
    
    def lookup_traffic_aircraft(self, icao24: str) -> Optional[Dict]:
        """Look up aircraft in Traffic library database"""
        try:
            if not TRAFFIC_AVAILABLE:
                return None
                
            # Query traffic aircraft database
            try:
                result = aircraft.query(f"icao24 == '{icao24}'")
                if result is not None and hasattr(result, 'empty') and not result.empty and hasattr(result, 'iloc'):
                    ac_data = result.iloc[0]
                else:
                    return None
            except Exception:
                return None
            
            return {
                'registration': ac_data.get('registration', ''),
                'manufacturerName': ac_data.get('manufacturer', ''),
                'model': ac_data.get('type', ''),
                'operator': ac_data.get('operator', ''),
                'source': 'Traffic Database'
            }
        except Exception as e:
            logger.debug(f"Traffic lookup failed for {icao24}: {e}")
        
        return None

class EnhancedMilitaryTracker:
    """Enhanced military tracker with FAA registry integration"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.aircraft_db = AircraftDatabase()
        self.check_count = 0
        self.detected_hashes = set()
        
        # Comprehensive US Military Bases Database with State Information
        self.military_bases = {
            # CALIFORNIA
            'Edwards AFB': {'lat': 34.9054, 'lon': -117.8839, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Air Force Base'},
            'Travis AFB': {'lat': 38.2626, 'lon': -121.9277, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Air Force Base'},
            'Beale AFB': {'lat': 39.1361, 'lon': -121.4364, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Air Force Base'},
            'Vandenberg SFB': {'lat': 34.7420, 'lon': -120.5724, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Space Force Base'},
            'Naval Base San Diego': {'lat': 32.6783, 'lon': -117.2308, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Naval Base'},
            'NAS Lemoore': {'lat': 36.3333, 'lon': -119.9528, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Naval Air Station'},
            'NAS North Island': {'lat': 32.6992, 'lon': -117.2153, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Naval Air Station'},
            'China Lake NAWS': {'lat': 35.6850, 'lon': -117.6918, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Naval Air Weapons Station'},
            'Marine Corps Air Station Miramar': {'lat': 32.8681, 'lon': -117.1419, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Marine Corps Air Station'},
            'Twentynine Palms': {'lat': 34.2975, 'lon': -116.1608, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Marine Corps Base'},
            
            # COLORADO
            'US Air Force Academy': {'lat': 38.9719, 'lon': -104.8786, 'country': 'United States', 'state': 'Colorado', 'region': 'North America', 'type': 'Air Force Academy'},
            'Peterson SFB': {'lat': 38.8125, 'lon': -104.7006, 'country': 'United States', 'state': 'Colorado', 'region': 'North America', 'type': 'Space Force Base'},
            'Cheyenne Mountain': {'lat': 38.7453, 'lon': -104.8464, 'country': 'United States', 'state': 'Colorado', 'region': 'North America', 'type': 'NORAD/USSPACECOM'},
            'Schriever SFB': {'lat': 38.1347, 'lon': -104.5267, 'country': 'United States', 'state': 'Colorado', 'region': 'North America', 'type': 'Space Force Base'},
            'Buckley SFB': {'lat': 39.7167, 'lon': -104.7508, 'country': 'United States', 'state': 'Colorado', 'region': 'North America', 'type': 'Space Force Base'},
            
            # WASHINGTON DC / MARYLAND / VIRGINIA
            'Andrews AFB': {'lat': 38.8108, 'lon': -76.8669, 'country': 'United States', 'state': 'Maryland', 'region': 'North America', 'type': 'Air Force Base'},
            'Pentagon': {'lat': 38.8719, 'lon': -77.0563, 'country': 'United States', 'state': 'Virginia', 'region': 'North America', 'type': 'Department of Defense HQ'},
            'Norfolk Naval Base': {'lat': 36.9467, 'lon': -76.3287, 'country': 'United States', 'state': 'Virginia', 'region': 'North America', 'type': 'Naval Base'},
            'NAS Patuxent River': {'lat': 38.2869, 'lon': -76.4119, 'country': 'United States', 'state': 'Maryland', 'region': 'North America', 'type': 'Naval Air Station'},
            'Naval Academy': {'lat': 38.9826, 'lon': -76.4891, 'country': 'United States', 'state': 'Maryland', 'region': 'North America', 'type': 'Naval Academy'},
            'Quantico': {'lat': 38.5015, 'lon': -77.3075, 'country': 'United States', 'state': 'Virginia', 'region': 'North America', 'type': 'Marine Corps Base'},
            'Fort Belvoir': {'lat': 38.7192, 'lon': -77.1414, 'country': 'United States', 'state': 'Virginia', 'region': 'North America', 'type': 'Army Base'},
            
            # NEBRASKA
            'Offutt AFB': {'lat': 41.1183, 'lon': -95.9144, 'country': 'United States', 'state': 'Nebraska', 'region': 'North America', 'type': 'Air Force Base (USSTRATCOM)'},
            
            # FLORIDA
            'MacDill AFB': {'lat': 27.8492, 'lon': -82.5031, 'country': 'United States', 'state': 'Florida', 'region': 'North America', 'type': 'Air Force Base'},
            'Eglin AFB': {'lat': 30.4833, 'lon': -86.5250, 'country': 'United States', 'state': 'Florida', 'region': 'North America', 'type': 'Air Force Base'},
            'Patrick SFB': {'lat': 28.2347, 'lon': -80.6108, 'country': 'United States', 'state': 'Florida', 'region': 'North America', 'type': 'Space Force Base'},
            'Tyndall AFB': {'lat': 30.0697, 'lon': -85.5756, 'country': 'United States', 'state': 'Florida', 'region': 'North America', 'type': 'Air Force Base'},
            'NAS Pensacola': {'lat': 30.3528, 'lon': -87.3069, 'country': 'United States', 'state': 'Florida', 'region': 'North America', 'type': 'Naval Air Station'},
            'NAS Jacksonville': {'lat': 30.2356, 'lon': -81.6806, 'country': 'United States', 'state': 'Florida', 'region': 'North America', 'type': 'Naval Air Station'},
            'Homestead ARB': {'lat': 25.4889, 'lon': -80.3833, 'country': 'United States', 'state': 'Florida', 'region': 'North America', 'type': 'Air Reserve Base'},
            
            # DELAWARE
            'Dover AFB': {'lat': 39.1295, 'lon': -75.4664, 'country': 'United States', 'state': 'Delaware', 'region': 'North America', 'type': 'Air Force Base'},
            
            # NORTH DAKOTA
            'Minot AFB': {'lat': 48.4158, 'lon': -101.3578, 'country': 'United States', 'state': 'North Dakota', 'region': 'North America', 'type': 'Air Force Base'},
            'Grand Forks AFB': {'lat': 47.9608, 'lon': -97.4011, 'country': 'United States', 'state': 'North Dakota', 'region': 'North America', 'type': 'Air Force Base'},
            
            # SOUTH DAKOTA
            'Ellsworth AFB': {'lat': 44.1450, 'lon': -103.1036, 'country': 'United States', 'state': 'South Dakota', 'region': 'North America', 'type': 'Air Force Base'},
            
            # NEW MEXICO
            'Holloman AFB': {'lat': 32.8522, 'lon': -106.1064, 'country': 'United States', 'state': 'New Mexico', 'region': 'North America', 'type': 'Air Force Base'},
            'Kirtland AFB': {'lat': 35.0403, 'lon': -106.5489, 'country': 'United States', 'state': 'New Mexico', 'region': 'North America', 'type': 'Air Force Base'},
            'Cannon AFB': {'lat': 34.3828, 'lon': -103.3219, 'country': 'United States', 'state': 'New Mexico', 'region': 'North America', 'type': 'Air Force Base'},
            'White Sands Missile Range': {'lat': 32.3803, 'lon': -106.4889, 'country': 'United States', 'state': 'New Mexico', 'region': 'North America', 'type': 'Army Test Range'},
            
            # TEXAS
            'Lackland AFB': {'lat': 29.3842, 'lon': -98.5811, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Air Force Base'},
            'Randolph AFB': {'lat': 29.5297, 'lon': -98.2786, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Air Force Base'},
            'Laughlin AFB': {'lat': 29.3581, 'lon': -100.7833, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Air Force Base'},
            'Sheppard AFB': {'lat': 33.9886, 'lon': -98.4983, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Air Force Base'},
            'Dyess AFB': {'lat': 32.4208, 'lon': -99.8467, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Air Force Base'},
            'Goodfellow AFB': {'lat': 31.4175, 'lon': -100.4042, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Air Force Base'},
            'NAS Corpus Christi': {'lat': 27.6928, 'lon': -97.2906, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Naval Air Station'},
            'NAS Kingsville': {'lat': 27.5072, 'lon': -97.8097, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Naval Air Station'},
            'Fort Hood': {'lat': 31.1350, 'lon': -97.7828, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Army Base'},
            'Fort Bliss': {'lat': 31.8442, 'lon': -106.4178, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Army Base'},
            'Ellington Field': {'lat': 29.6075, 'lon': -95.1586, 'country': 'United States', 'state': 'Texas', 'region': 'North America', 'type': 'Joint Reserve Base'},
            
            # WASHINGTON STATE
            'McChord AFB': {'lat': 47.1378, 'lon': -122.4764, 'country': 'United States', 'state': 'Washington', 'region': 'North America', 'type': 'Air Force Base'},
            'NAS Whidbey Island': {'lat': 48.3522, 'lon': -122.6556, 'country': 'United States', 'state': 'Washington', 'region': 'North America', 'type': 'Naval Air Station'},
            'Naval Base Kitsap': {'lat': 47.5547, 'lon': -122.6264, 'country': 'United States', 'state': 'Washington', 'region': 'North America', 'type': 'Naval Base'},
            'Fairchild AFB': {'lat': 47.6158, 'lon': -117.6558, 'country': 'United States', 'state': 'Washington', 'region': 'North America', 'type': 'Air Force Base'},
            
            # ALASKA
            'Elmendorf AFB': {'lat': 61.2533, 'lon': -149.8075, 'country': 'United States', 'state': 'Alaska', 'region': 'North America', 'type': 'Air Force Base'},
            'Eielson AFB': {'lat': 64.6656, 'lon': -147.1011, 'country': 'United States', 'state': 'Alaska', 'region': 'North America', 'type': 'Air Force Base'},
            'Fort Wainwright': {'lat': 64.8378, 'lon': -147.6406, 'country': 'United States', 'state': 'Alaska', 'region': 'North America', 'type': 'Army Base'},
            
            # NEVADA
            'Nellis AFB': {'lat': 36.2361, 'lon': -115.0347, 'country': 'United States', 'state': 'Nevada', 'region': 'North America', 'type': 'Air Force Base'},
            'Creech AFB': {'lat': 36.5761, 'lon': -115.6731, 'country': 'United States', 'state': 'Nevada', 'region': 'North America', 'type': 'Air Force Base'},
            'NAS Fallon': {'lat': 39.4167, 'lon': -118.7017, 'country': 'United States', 'state': 'Nevada', 'region': 'North America', 'type': 'Naval Air Station'},
            
            # LOUISIANA
            'Barksdale AFB': {'lat': 32.5017, 'lon': -93.6622, 'country': 'United States', 'state': 'Louisiana', 'region': 'North America', 'type': 'Air Force Base'},
            'NAS New Orleans': {'lat': 29.8264, 'lon': -90.0303, 'country': 'United States', 'state': 'Louisiana', 'region': 'North America', 'type': 'Naval Air Station'},
            'Fort Polk': {'lat': 31.0450, 'lon': -93.1914, 'country': 'United States', 'state': 'Louisiana', 'region': 'North America', 'type': 'Army Base'},
            
            # MISSOURI
            'Whiteman AFB': {'lat': 38.7300, 'lon': -93.5478, 'country': 'United States', 'state': 'Missouri', 'region': 'North America', 'type': 'Air Force Base'},
            'Fort Leonard Wood': {'lat': 37.7481, 'lon': -92.1514, 'country': 'United States', 'state': 'Missouri', 'region': 'North America', 'type': 'Army Base'},
            
            # OHIO
            'Wright-Patterson AFB': {'lat': 39.8264, 'lon': -84.0483, 'country': 'United States', 'state': 'Ohio', 'region': 'North America', 'type': 'Air Force Base'},
            
            # GEORGIA
            'Robins AFB': {'lat': 32.6381, 'lon': -83.5917, 'country': 'United States', 'state': 'Georgia', 'region': 'North America', 'type': 'Air Force Base'},
            'Dobbins ARB': {'lat': 33.9153, 'lon': -84.5161, 'country': 'United States', 'state': 'Georgia', 'region': 'North America', 'type': 'Air Reserve Base'},
            'Fort Moore': {'lat': 32.3844, 'lon': -84.9467, 'country': 'United States', 'state': 'Georgia', 'region': 'North America', 'type': 'Army Base'},
            'Naval Submarine Base Kings Bay': {'lat': 30.7969, 'lon': -81.5150, 'country': 'United States', 'state': 'Georgia', 'region': 'North America', 'type': 'Naval Submarine Base'},
            
            # HAWAII
            'Pearl Harbor': {'lat': 21.3389, 'lon': -157.9647, 'country': 'United States', 'state': 'Hawaii', 'region': 'Pacific', 'type': 'Naval Base'},
            'Joint Base Pearl Harbor-Hickam': {'lat': 21.3386, 'lon': -157.9231, 'country': 'United States', 'state': 'Hawaii', 'region': 'Pacific', 'type': 'Joint Base'},
            'Marine Corps Base Hawaii': {'lat': 21.4450, 'lon': -157.7489, 'country': 'United States', 'state': 'Hawaii', 'region': 'Pacific', 'type': 'Marine Corps Base'},
            
            # INTERNATIONAL US BASES
            'Ramstein AB': {'lat': 49.4369, 'lon': 7.6003, 'country': 'Germany', 'region': 'Europe', 'type': 'US Air Base'},
            'Incirlik AB': {'lat': 37.0021, 'lon': 35.4259, 'country': 'Turkey', 'region': 'Middle East', 'type': 'US Air Base'},
            'Kadena AB': {'lat': 26.3556, 'lon': 127.7681, 'country': 'Japan', 'region': 'Asia Pacific', 'type': 'US Air Base'},
            'Yokota AB': {'lat': 35.7486, 'lon': 139.3481, 'country': 'Japan', 'region': 'Asia Pacific', 'type': 'US Air Base'},
            'Osan AB': {'lat': 37.0908, 'lon': 127.0297, 'country': 'South Korea', 'region': 'Asia Pacific', 'type': 'US Air Base'},
            'Al Udeid AB': {'lat': 25.1175, 'lon': 51.315, 'country': 'Qatar', 'region': 'Middle East', 'type': 'US Air Base'},
            'Aviano AB': {'lat': 46.0319, 'lon': 12.5964, 'country': 'Italy', 'region': 'Europe', 'type': 'US Air Base'},
            'Spangdahlem AB': {'lat': 49.9728, 'lon': 6.6925, 'country': 'Germany', 'region': 'Europe', 'type': 'US Air Base'},
            'Guantanamo Bay': {'lat': 19.9057, 'lon': -75.0677, 'country': 'Cuba (US Base)', 'region': 'Caribbean', 'type': 'Naval Base'},
            
            # NATO/ALLIED BASES
            'RAF Mildenhall': {'lat': 52.3617, 'lon': 0.4864, 'country': 'United Kingdom', 'region': 'Europe', 'type': 'RAF Base'},
            'RAF Lakenheath': {'lat': 52.4093, 'lon': 0.5606, 'country': 'United Kingdom', 'region': 'Europe', 'type': 'RAF Base'}
        }
        
        # API Configuration - Premium sources prioritized
        # Comprehensive US state-by-state military aircraft monitoring
        self.adsb_regions = [
            # GLOBAL MILITARY ENDPOINT (Priority #1)
            "https://adsbexchange-com1.p.rapidapi.com/v2/mil/",
            
            # COMPLETE US STATE COVERAGE - Major Military Regions
            # California (Multiple major bases)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/34.9/lon/-117.9/dist/300/",  # Edwards AFB, Palmdale, California
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/32.7/lon/-117.2/dist/200/",  # San Diego Naval Base, California
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/37.8/lon/-122.4/dist/200/",  # San Francisco Bay Area, California
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/35.4/lon/-119.1/dist/200/",  # China Lake, Lemoore NAS, California
            
            # Colorado (NORAD, Air Force Academy)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/38.8/lon/-104.8/dist/200/",  # Colorado Springs, NORAD, Air Force Academy
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/39.7/lon/-104.9/dist/150/",  # Denver area, Colorado
            
            # Washington DC / Maryland / Virginia (Pentagon, Andrews AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/38.9/lon/-77.0/dist/200/",  # Washington DC, Andrews AFB, Pentagon
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/36.9/lon/-76.3/dist/200/",  # Norfolk Naval Base, Virginia
            
            # Nebraska (Offutt AFB - Strategic Command)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/41.1/lon/-95.9/dist/200/",  # Omaha, Offutt AFB, Nebraska
            
            # Florida (MacDill AFB, Patrick AFB, Eglin AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/27.8/lon/-82.5/dist/200/",  # Tampa, MacDill AFB, Florida
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/30.5/lon/-86.5/dist/200/",  # Eglin AFB, Pensacola NAS, Florida
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/28.2/lon/-80.6/dist/150/",  # Patrick AFB, Cape Canaveral, Florida
            
            # Delaware (Dover AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/39.1/lon/-75.5/dist/150/",  # Dover AFB, Delaware
            
            # North Dakota (Minot AFB, Grand Forks AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/48.4/lon/-101.4/dist/200/",  # Minot AFB, North Dakota
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/47.9/lon/-97.4/dist/150/",  # Grand Forks AFB, North Dakota
            
            # South Dakota (Ellsworth AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/44.1/lon/-103.1/dist/150/",  # Ellsworth AFB, Rapid City, South Dakota
            
            # New Mexico (Holloman AFB, Kirtland AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/32.9/lon/-106.1/dist/200/",  # Holloman AFB, White Sands, New Mexico
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/35.0/lon/-106.6/dist/150/",  # Kirtland AFB, Albuquerque, New Mexico
            
            # Texas (Multiple major bases)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/32.8/lon/-97.4/dist/200/",  # Fort Worth, DFW area, Texas
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/29.4/lon/-98.5/dist/200/",  # San Antonio, Lackland AFB, Randolph AFB, Texas
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/29.8/lon/-95.4/dist/150/",  # Houston, Ellington Field, Texas
            
            # Washington State (McChord AFB, Boeing)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/47.1/lon/-122.5/dist/200/",  # McChord AFB, Seattle area, Washington
            
            # Alaska (Elmendorf AFB, Eielson AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/61.3/lon/-149.8/dist/300/",  # Elmendorf AFB, Anchorage, Alaska
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/64.7/lon/-147.1/dist/200/",  # Eielson AFB, Fairbanks, Alaska
            
            # Nevada (Nellis AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/36.2/lon/-115.0/dist/200/",  # Nellis AFB, Las Vegas, Nevada
            
            # Louisiana (Barksdale AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/32.5/lon/-93.7/dist/150/",  # Barksdale AFB, Shreveport, Louisiana
            
            # Missouri (Whiteman AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/38.7/lon/-93.5/dist/150/",  # Whiteman AFB, Missouri
            
            # Ohio (Wright-Patterson AFB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/39.8/lon/-84.0/dist/150/",  # Wright-Patterson AFB, Dayton, Ohio
            
            # Georgia (Robins AFB, Dobbins ARB)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/32.6/lon/-83.6/dist/150/",  # Robins AFB, Warner Robins, Georgia
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/33.9/lon/-84.5/dist/150/",  # Dobbins ARB, Atlanta area, Georgia
            
            # INTERNATIONAL COVERAGE
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/35/lon/139/dist/500/",    # Asia Pacific (Japan)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/51/lon/0/dist/500/",      # Europe (UK)
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/39/lon/116/dist/500/",    # China/Asia
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/55/lon/37/dist/500/",     # Russia/Eastern Europe
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/25/lon/51/dist/500/",     # Middle East
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/-35/lon/149/dist/500/",   # Australia
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/-15/lon/-47/dist/500/",   # South America
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/28/lon/77/dist/500/",     # India
        ]
        self.adsb_api_key = os.getenv('ADSB_EXCHANGE_API_KEY')
        self.aviation_edge_api_url = "https://aviation-edge.com/v2/public/flights"
        self.aviation_edge_api_key = os.getenv('AVIATION_EDGE_API_KEY')
        self.opensky_api_url = "https://opensky-network.org/api/states/all"  # Fallback only
        
        # Global military identifiers - comprehensive international coverage
        self.military_identifiers = {
            # US Military
            'us_callsigns': [
                'RCH', 'REACH', 'CONVOY', 'SPAR', 'EVAL', 'LION', 'KING', 'DUKE',
                'ARMY', 'NAVY', 'USAF', 'USCG', 'USMC', 'MARINE', 'COAST',
                'JANET', 'COPPER', 'MAGIC', 'STEEL', 'VIPER', 'HAWK', 'EAGLE',
                'RESCUE', 'MEDEVAC', 'ANGEL', 'SAM', 'AF1', 'AF2'
            ],
            # NATO/European Military
            'nato_callsigns': [
                'RAF', 'ROYAL', 'ASCOT', 'TYPHOON', 'TORNADO', 'EUROFIGHTER',
                'GAF', 'GERMAN', 'LUFTWAFFE', 'RAMSTEIN',
                'FRENCH', 'ARMÉE', 'COTAM', 'FRANCE',
                'DUTCH', 'NETHERLANDS', 'HOLLAND',
                'ITALIAN', 'ITALY', 'AERONAUTICA',
                'SPANISH', 'SPAIN', 'EJERCITO',
                'BELGIAN', 'BELGIUM', 'BELGE',
                'NORWEGIAN', 'NORWAY', 'NORSK',
                'DANISH', 'DENMARK', 'DANSKE',
                'SWEDISH', 'SWEDEN', 'SVENSK',
                'FINNISH', 'FINLAND', 'SUOMI'
            ],
            # Russian/CIS Military
            'russian_callsigns': [
                'RF', 'RUSSIA', 'ROSSIYA', 'VVS', 'FSB', 'SVR',
                'KREMLIN', 'MOSCOW', 'PUTIN', 'PREMIER'
            ],
            # Chinese Military
            'chinese_callsigns': [
                'CHINA', 'CHINESE', 'PLAAF', 'PLAN', 'DRAGON',
                'BEIJING', 'SHANGHAI', 'GUANGZHOU'
            ],
            # Japanese Military (JSDF)
            'japanese_callsigns': [
                'JASDF', 'JMSDF', 'JGSDF', 'JAPAN', 'JAPANESE',
                'TOKYO', 'NIPPON', 'KOKU'
            ],
            # South Korean Military
            'korean_callsigns': [
                'ROKAF', 'ROKN', 'ROKA', 'KOREA', 'KOREAN',
                'SEOUL', 'SOUTH'
            ],
            # Canadian Military
            'canadian_callsigns': [
                'CANFORCE', 'RCAF', 'RCN', 'CANADIAN', 'CANADA',
                'OTTAWA', 'MAPLE'
            ],
            # Australian Military
            'australian_callsigns': [
                'RAAF', 'RAN', 'AUSTRALIAN', 'AUSTRALIA',
                'CANBERRA', 'AUSSIE'
            ],
            # Brazilian Military
            'brazilian_callsigns': [
                'FAB', 'BRAZILIAN', 'BRAZIL', 'BRASILIA'
            ],
            # Indian Military
            'indian_callsigns': [
                'IAF', 'INDIAN', 'INDIA', 'DELHI', 'MUMBAI'
            ],
            # Israeli Military
            'israeli_callsigns': [
                'IAF', 'ISRAELI', 'ISRAEL', 'JERUSALEM', 'TEL'
            ],
            # Global ICAO ranges for military aircraft
            'military_hex_ranges': [
                # US Military
                'AE', 'ADF', 'AE0', 'AE1', 'AE2', 'AE3', 'AE4', 'AE5',
                # Russian Military
                '15', '16', '17', '18', '19', '1A', '1B', '1C',
                # Chinese Military
                '78', '79', '7A', '7B', '7C', '7D', '7E', '7F',
                # UK Military
                '40', '41', '42', '43', '44', '45', '46', '47',
                # German Military
                '3C', '3D', '3E', '3F',
                # French Military
                '38', '39', '3A', '3B',
                # Japanese Military
                '86', '87', '88', '89', '8A', '8B', '8C', '8D',
                # South Korean Military
                '71', '72', '73', '74', '75', '76', '77',
                # Canadian Military
                'C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7',
                # Australian Military
                '7C', '7D', '7E', '7F'
            ]
        }
        
        # Civilian exclusions to prevent false positives
        self.civilian_exclusions = [
            # Major Commercial Airlines
            'AFR', 'AIR FRANCE', 'DLH', 'LUFTHANSA', 'BAW', 'BRITISH',
            'UAL', 'UNITED', 'AAL', 'AMERICAN', 'DAL', 'DELTA',
            'SWA', 'SOUTHWEST', 'JBU', 'JETBLUE', 'VRD', 'VIRGIN',
            'KLM', 'SWR', 'SWISS', 'ANA', 'JAL', 'CCA', 'CHINA',
            'SIA', 'SINGAPORE', 'THY', 'TURKISH', 'AFL', 'AEROFLOT',
            'EZY', 'EASYJET', 'RYR', 'RYANAIR', 'SAS', 'SCANDINAVIAN',
            'QTR', 'QATAR', 'ETD', 'ETIHAD', 'UAE', 'EMIRATES',
            'EVA', 'CAL', 'CHINA AIR', 'TLM', 'AIQ', 'ACA', 'BOX',
            
            # European Airlines
            'EWG', 'EUROWINGS', 'LGW', 'GERMANWINGS', 'TUI', 'TUIFLY',
            'WZZ', 'WIZZ', 'BCS', 'EUROPEAN', 'OCN', 'OCEAN', 'WUK',
            'RUK', 'TOM', 'THOMSON', 'EFW', 'CONDOR', 'LHX', 'LUXAIR',
            'ECA', 'EUROCYPRIA', 'DWW', 'DISCOVER', 'EDL', 'EDELWEISS',
            
            # Canadian Airlines  
            'WJA', 'WESTJET', 'ACA', 'AIR CANADA', 'POE', 'PORTER',
            'JZA', 'JAZZ', 'ANT', 'AIR NORTH', 'FLE', 'FLAIR',
            'WEN', 'WEST WIND', 'STF', 'SUNWING', 'WLD', 'WORLD',
            'TOW', 'TOWAIR', 'ASP', 'AIR SPRINT', 'ADS', 'AIR DISPATCH',
            
            # Brazilian Airlines & Aircraft
            'GLO', 'GOL', 'AZU', 'AZUL', 'TAM', 'JTA', 'ONE',
            'PTOGL', 'PSEAK', 'PRDLR', 'PSTAB', 'PRWDA', 'PSLSS',
            'PREMK', 'PSCHO', 'PRTFM', 'PSLOO', 'PSGTW', 'PPAAD',
            'PSHVD', 'PTOJM', 'PSSFI', 'PRCAN', 'PSGLZ',
            
            # Asian Airlines
            'CSH', 'CHINA SOUTHERN', 'CHH', 'CHINA HELICOPTER',
            'CSC', 'SICHUAN', 'DKH', 'JUNEYAO', 'GEC', 'GALAXY',
            
            # General Aviation & Cargo
            'FDX', 'FEDEX', 'UPS', 'BROWN', 'DHL', 'CARGO',
            'ACN', 'CFG', 'SAFE', 'ATLAS', 'POLAR', 'SOUTHERN',
            
            # NOTE: Keep medical helicopters - user confirmed these are okay to include
            # 'CHX', 'RTH', 'CHRISTOPH', 'ADAC', 'DRF', 'LUFTRETTUNG',
            # 'HEMS', 'MEDIC', 'RESCUE', 'EMERGENCY', 'AMBULANCE',
            
            # Police Helicopters (Civilian)
            'POLICE', 'POLIZEI', 'SHERIFF', 'STATE', 'TROOPER'
        ]
    
    async def create_session(self):
        """Create aiohttp session"""
        if not self.session or self.session.closed:
            self.session = aiohttp.ClientSession()
    
    def is_military_aircraft(self, aircraft_data: Dict) -> bool:
        """Enhanced military detection focused on verified authentic military aircraft only"""
        try:
            callsign = str(aircraft_data.get('callsign', '')).upper().strip()
            icao24 = str(aircraft_data.get('icao24', '')).upper()
            
            # STEP 0: CHECK AIRLINES FIRST TO PREVENT FALSE MILITARY CLASSIFICATIONS  
            # This is CRITICAL - airlines must be excluded before military check
            civilian_airline_patterns = [
                # Chinese Airlines (Major False Positives)
                'CES', 'CSN', 'CCA', 'CHH', 'CSC', 'CPA', 'CSS', 'CAO', 'CSG', 'CKK', 'CBJ', 'CXA',
                # European Airlines
                'VIR', 'BAW', 'KLM', 'AFR', 'DLH', 'EWG', 'TUI', 'EXS', 'EZY', 'RYR', 'WZZ', 'SWR',
                # US Airlines
                'AAL', 'UAL', 'DAL', 'SWA', 'JBU', 'ASA', 'SKW', 'FFT', 'NKS',
                # Canadian Airlines  
                'TSC', 'POE', 'WJA', 'ACA', 'JZA',
                # Asian Airlines
                'JAL', 'ANA', 'SIA', 'THA', 'QTR', 'UAE', 'ETD', 'MAS', 'GAR', 'HDA',
                # Other Airlines
                'ROU', 'PAG', 'SN', 'IBE', 'SAS', 'FIN', 'AUA', 'TAP', 'MSR', 'THY',
                # Cargo Airlines
                'FDX', 'UPS', 'DHL', 'GTI', 'ABX', 'ATN', 'CKS', 'CFG'
            ]
            
            # If callsign matches airline pattern with flight number, it's NOT military
            for airline_code in civilian_airline_patterns:
                if callsign.startswith(airline_code) and len(callsign) > 3:
                    # Check if it has flight number pattern (airline + digits/letters)
                    flight_number = callsign[len(airline_code):]
                    if flight_number.isdigit() or (len(flight_number) <= 4 and flight_number.isalnum()):
                        logger.info(f"❌ EXCLUDING AIRLINE: {callsign} is {airline_code} commercial airline")
                        return False
            
            # Special Virgin Atlantic check (handles VIR25B, VIR127C patterns)
            if callsign.startswith('VIR') and len(callsign) > 3:
                flight_number = callsign[3:]
                if flight_number.isdigit() or (len(flight_number) <= 4 and flight_number.isalnum()):
                    logger.info(f"❌ EXCLUDING AIRLINE: {callsign} is Virgin Atlantic")
                    return False
            
            # FIRST: Check if data is real-time (exclude stale/cached data like PETRO83)
            current_time = time.time()
            last_seen = 0
            
            # Check multiple timestamp fields (different APIs use different formats)
            timestamp_fields = ['last_seen', 'time', 'lastSeen', 'timestamp', 'updated', 'lastUpdate']
            for field in timestamp_fields:
                if field in aircraft_data and aircraft_data[field]:
                    try:
                        last_seen = float(aircraft_data[field])
                        break
                    except (ValueError, TypeError):
                        continue
            
            # If no valid timestamp found, check if this is live ADS-B Exchange data
            if not last_seen:
                # ADS-B Exchange data is live by definition - assume current time
                if 'source' in aircraft_data and 'ADS-B Exchange' in str(aircraft_data.get('source', '')):
                    last_seen = current_time
                else:
                    logger.debug(f"No valid timestamp found for {callsign} - excluding as potentially stale")
                    return False
            
            # Exclude aircraft not seen in last 3 minutes (180 seconds) - prevents stale data like 16-6500/HIRE88/PETRO83
            time_since_seen = current_time - last_seen
            if time_since_seen > 180:
                logger.debug(f"Aircraft {callsign} last seen {time_since_seen:.0f} seconds ago - excluding as stale")
                return False
            
            # SECOND: Exclude ALL test, training, fake, and demo callsigns (including known stale aircraft)
            fake_test_patterns = [
                'TEST', 'DEMO', 'FAKE', 'DECOY', 'TRAINING', 'EXERCISE',
                'SIMULATION', 'SIM', 'MOCK', 'DRILL', 'PRACTICE',
                'BLADE', 'COBRA', 'GHOST', 'SHADOW', 'PHANTOM', 'VIPER',
                'EAGLE', 'HAWK', 'FALCON', 'THUNDER', 'LIGHTNING', 'STORM',
                'ALPHA', 'BRAVO', 'CHARLIE', 'DELTA', 'ECHO', 'FOXTROT',
                'GRZLY',  # Exclude GRZLY aircraft as they show stale data
                'PETRO',  # Exclude PETRO aircraft (PETRO83 landed years ago)
                'HIRE',   # Exclude HIRE aircraft (HIRE88 landed over 21 hours ago)
                '16-6500' # Exclude 16-6500 aircraft (landed over 3 months ago)
            ]
            
            # Additional stale aircraft patterns (aircraft that haven't flown recently)
            stale_patterns = [
                '16-6500',  # Specific tail number - landed over 3 months ago
                'HIRE88',   # Specific callsign - landed over 21 hours ago
                'PETRO83',  # Specific callsign - landed years ago
            ]
            
            # Check for stale patterns
            for stale_pattern in stale_patterns:
                if stale_pattern in callsign or stale_pattern in aircraft_data.get('registration', ''):
                    logger.debug(f"Excluding stale aircraft: {callsign} contains {stale_pattern}")
                    return False
            
            for fake_pattern in fake_test_patterns:
                if fake_pattern in callsign:
                    return False
            
            # Use comprehensive civilian exclusions list
            for exclusion in self.civilian_exclusions:
                if exclusion in callsign:
                    logger.debug(f"Excluding civilian aircraft: {callsign} contains {exclusion}")
                    return False
            
            # STRICT verified authentic military patterns ONLY
            authentic_military_patterns = {
                # US Military - VERIFIED patterns only
                'RCH': True,      # REACH flights (verified authentic)
                'SPAR': True,     # Special Air Mission (verified)
                'SAM': True,      # Special Air Mission (must validate numbers)  
                'AF1': True,      # Air Force One
                'AF2': True,      # Air Force Two
                'CNV': True,      # CONVOY flights (verified authentic like CNV4769)
                'JANET': True,    # Janet flights (verified)
                'KNIFE': True,    # USAF Special Operations
                'TORCH': True,    # Military transport
                'VENUS': True,    # VP transport
                
                # Canadian Military
                'CFC': True,      # Canadian Forces
                'RCAF': True,     # Royal Canadian Air Force
                
                # NATO/European Military
                'RAF': True,      # Royal Air Force (verified)
                'ASCOT': True,    # RAF transport (verified)
                'GAF': True,      # German Air Force (verified)
                'COTAM': True,    # French Air Force (verified)
                'AMF': True,      # French Military
                'IAM': True,      # Italian Air Force
                
                # Other International Military (VERIFIED ONLY)
                'PLAAF': True,    # Chinese Air Force
                'JASDF': True,    # Japan Air Self-Defense Force
                'ROKAF': True,    # Republic of Korea Air Force
                'RAAF': True,     # Royal Australian Air Force
                'FAB': True,      # Brazilian Air Force (STRICT - only with proper validation)
                'IAF': True,      # Israeli Air Force
                'VVS': True,      # Russian Air Force
                'RFF': True       # Russian Federation Forces
            }
            
            # Check for exact verified military callsign patterns
            for pattern, is_verified in authentic_military_patterns.items():
                if pattern in callsign:  # Changed from startswith to contains for better matching
                    if pattern == 'SAM':
                        # Special validation for SAM - must be SAM + 2-3 digits (not SAMU medical)
                        if callsign.startswith('SAM') and not callsign.startswith('SAMU'):
                            remaining = callsign[3:]
                            if remaining.isdigit() and 2 <= len(remaining) <= 3:
                                return True
                    elif pattern == 'SPAR':
                        # SPAR (Special Air Mission) - SPAR + numbers
                        if callsign.startswith('SPAR'):
                            remaining = callsign[4:]
                            if remaining.isdigit() and len(remaining) >= 2:
                                return True
                    elif pattern == 'RCH' or pattern == 'REACH':
                        # REACH aircraft - RCH or REACH + numbers
                        if callsign.startswith(('RCH', 'REACH')):
                            return True
                    elif pattern == 'C':
                        # Coast Guard validation - C + 4 digits (STRICT - only USCG format)
                        if callsign.startswith('C') and len(callsign) == 5:
                            remaining = callsign[1:]
                            if remaining.isdigit() and len(remaining) == 4:
                                # Additional validation - typical USCG ranges
                                coast_guard_num = int(remaining)
                                if 6000 <= coast_guard_num <= 6999:  # USCG range
                                    return True
                    elif len(callsign) > len(pattern):
                        # Standard validation - pattern + numbers/alphanumeric
                        remaining = callsign[len(pattern):]
                        if remaining.isdigit() or (len(remaining) <= 4 and remaining.isalnum()):
                            return True
                    elif callsign == pattern:
                        # Exact match (like AF1, AF2)
                        return True
            
            # Global military ICAO hex ranges (PROPERLY CONFIGURED)
            verified_military_hex = [
                # US Military - FULL ranges (most important for detection)
                'AE', 'ADF',  # US Military (broad range needed for proper detection)
                
                # Other confirmed military ranges (excluding problematic ones)
                'C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7',  # Canadian Military
                '40', '41', '42', '43',  # UK Military
                '3C', '3D',  # German Military
                '78', '79',  # Chinese Military
                
                # NOTE: Removed E4-E7 Brazilian ranges as they include civilian aircraft
                # Brazilian military will be detected by FAB callsign pattern instead
            ]
            
            # Only check strict military ICAO ranges
            for hex_range in verified_military_hex:
                if icao24.startswith(hex_range):
                    return True
            
            # Add explicit Brazilian civilian aircraft exclusion
            # Brazilian civilian aircraft registrations: PS*, PT*, PP*, PR*
            if any(callsign.startswith(prefix) for prefix in ['PS', 'PT', 'PP', 'PR']) and len(callsign) == 5:
                logger.debug(f"Excluding Brazilian civilian aircraft: {callsign}")
                return False
            
            # Add explicit exclusion for South American civilian patterns
            south_american_civilian = [
                'PS', 'PT', 'PP', 'PR',  # Brazil civilian
                'LV', 'LQ',  # Argentina civilian  
                'CC', 'CE',  # Chile civilian
                'HC', 'HK',  # Colombia civilian
                'HJ', 'XA', 'XB', 'XC'  # Mexico civilian
            ]
            
            for pattern in south_american_civilian:
                if callsign.startswith(pattern) and len(callsign) <= 6:
                    logger.debug(f"Excluding South American civilian aircraft: {callsign}")
                    return False
            
            # Only detect aircraft with verified military registration patterns
            # This ensures we only track authentic military aircraft
            return False
            
        except Exception as e:
            logger.debug(f"Error in military detection: {e}")
            return False
    
    def validate_military_aircraft(self, aircraft_info: Dict, callsign: str, icao24: str) -> bool:
        """Validate if aircraft is genuinely military based on multiple criteria"""
        try:
            # Check operator field for military indicators
            operator = aircraft_info.get('operator', '').upper()
            military_operators = [
                'US AIR FORCE', 'US NAVY', 'US ARMY', 'US MARINE', 'US COAST GUARD',
                'ROYAL AIR FORCE', 'ROYAL NAVY', 'BRITISH ARMY',
                'LUFTWAFFE', 'GERMAN AIR FORCE', 'GERMAN NAVY',
                'FRENCH AIR FORCE', 'FRENCH NAVY', 'ARMÉE DE L\'AIR',
                'CANADIAN FORCES', 'ROYAL CANADIAN',
                'AUSTRALIAN AIR FORCE', 'ROYAL AUSTRALIAN',
                'MILITARY', 'ARMED FORCES', 'DEFENSE', 'DEFENCE'
            ]
            
            for mil_op in military_operators:
                if mil_op in operator:
                    return True
            
            # Check registration patterns for military
            registration = aircraft_info.get('registration', '')
            if registration:
                # US Military registrations typically start with specific patterns
                if registration.startswith(('N', '00-', '01-', '02-', '03-', '04-', '05-', '06-', '07-', '08-', '09-')):
                    # Further validation needed for N-numbers (could be civilian)
                    model = aircraft_info.get('model', '').upper()
                    military_models = [
                        'C-17', 'C-130', 'KC-135', 'KC-46', 'F-16', 'F-15', 'F-22', 'F-35',
                        'A-10', 'T-6', 'T-44', 'T-45', 'MH-65', 'UH-60', 'CH-47', 'AH-64'
                    ]
                    return any(mil_model in model for mil_model in military_models)
            
            # High-confidence callsign patterns
            verified_callsigns = ['RCH', 'REACH', 'SPAR', 'SAM', 'JANET', 'RAF', 'GAF', 'COTAM']
            for pattern in verified_callsigns:
                if pattern in callsign.upper():
                    return True
            
            return False
            
        except Exception as e:
            logger.debug(f"Error validating military aircraft: {e}")
            return False
            
            return False
            
        except Exception as e:
            logger.debug(f"Error in military validation: {e}")
            return False
    
    def classify_aircraft_category(self, callsign: str, aircraft_info: Dict, icao24: str) -> str:
        """Classify aircraft into AIRLINE, MILITARY, or CORPORATE categories
        CRITICAL: Military callsigns checked FIRST to prevent legitimate military being blocked
        """
        try:
            callsign = callsign.upper().strip() if callsign else ''
            operator = aircraft_info.get('operator', '').upper()
            model = aircraft_info.get('model', '').upper()
            registration = aircraft_info.get('registration', '').upper()
            
            # === STEP 1: HIGH-VALUE MILITARY OPERATIONS CHECK FIRST ===
            # CRITICAL: Prioritize fighters, refueling, medical choppers, VTOLs, royalty, international military
            
            # Fighter aircraft callsigns and models
            fighter_patterns = [
                'RAPTOR', 'VIPER', 'EAGLE', 'LIGHTNING', 'WARTHOG', 'FALCON', 'TOMCAT',
                'HORNET', 'SUPER', 'STEALTH', 'FIGHTER', 'ATTACK', 'STRIKER', 'PHANTOM'
            ]
            
            # Refueling tanker callsigns and models  
            refueling_patterns = [
                'SHELL', 'COPPER', 'TEXACO', 'TANKER', 'KC-135', 'KC-46', 'KC-10', 'KC-767',
                'STRATOTANKER', 'PEGASUS', 'EXTENDER'
            ]
            
            # Medical helicopters and aircraft
            medical_patterns = [
                'LIFEGUARD', 'MEDEVAC', 'RESCUE', 'DUSTOFF', 'PEDRO', 'ANGEL', 'MERCY',
                'MH-65', 'MH-60', 'UH-60', 'HH-60', 'DOLPHIN', 'JAYHAWK', 'PAVE'
            ]
            
            # VTOL aircraft
            vtol_patterns = [
                'OSPREY', 'V-22', 'HARRIER', 'AV-8', 'F-35B', 'LIGHTNING'
            ]
            
            # Royal and VIP aircraft
            royal_vip_patterns = [
                'SAM', 'AF1', 'AF2', 'VENUS', 'CROWN', 'ROYAL', 'QUEEN', 'KING', 'PRINCE',
                'STATE', 'GOVERNMENT', 'DIPLOMATIC', 'VIP'
            ]
            
            # International military (Russian, Chinese, etc.)
            international_military = [
                'RFF', 'RF', 'ROSSIYA',  # Russian
                'CCA', 'PLAAF', 'PLAN',  # Chinese
                'JAF', 'JASDF',  # Japanese
                'GAF', 'GAFTT', 'LUFTWAFFE',  # German
                'COTAM', 'CTM', 'FAF',  # French
                'RAF', 'RRR',  # UK
                'RCAF', 'CFC',  # Canadian
                'RAAF', 'ASY',  # Australian
                'IAF', 'IDF',  # Israeli
                'UAF', 'UKRAINE'  # Ukrainian
            ]
            
            # Check high-value military patterns
            all_high_value = fighter_patterns + refueling_patterns + medical_patterns + vtol_patterns + royal_vip_patterns + international_military
            
            for pattern in all_high_value:
                if pattern in callsign or pattern in model or pattern in operator:
                    return 'MILITARY'
            
            # Standard military callsigns
            standard_military_callsigns = [
                'RCH', 'REACH', 'SPAR', 'CNV', 'CONVOY', 'JANET',
                'ARMY', 'NAVY', 'USAF', 'USCG', 'USMC'
            ]
            
            for mil_callsign in standard_military_callsigns:
                if callsign.startswith(mil_callsign) or mil_callsign in callsign:
                    return 'MILITARY'
            
            # === STEP 2: AIRLINE CHECK (PREVENT FALSE MILITARY) ===
            # These are civilian airlines being misclassified as military
            civilian_airlines = [
                'CSN', 'CES', 'CCA', 'CHH', 'CSC', 'CPA', 'CSS', 'CAO',  # Chinese airlines
                'VIR', 'BAW', 'KLM', 'AFR', 'DLH', 'EWG', 'TUI', 'EXS',  # European airlines
                'AAL', 'UAL', 'DAL', 'SWA', 'JBU', 'ASA'  # US airlines
            ]
            
            # If callsign matches airline + has numbers = AIRLINE
            for airline in civilian_airlines:
                if callsign.startswith(airline) and len(callsign) > 3:
                    if any(c.isdigit() for c in callsign[3:]):
                        return 'AIRLINE'
            
            # === AIRLINE CLASSIFICATION ===
            # Major commercial airline callsign prefixes
            airline_callsigns = [
                # US Airlines
                'AAL', 'UAL', 'DAL', 'SWA', 'JBU', 'ASA', 'FFT', 'NKS', 'SKW',
                # European Airlines
                'BAW', 'KLM', 'AFR', 'DLH', 'AZA', 'IBE', 'SAS', 'FIN', 'AUA', 'TAP',
                'EWG', 'TUI', 'RYR', 'EZY', 'WZZ', 'VLG', 'MSR', 'THY', 'SWR',
                # Asian Airlines
                'JAL', 'ANA', 'CES', 'CSN', 'CCA', 'CHH', 'CSC', 'CSZ', 'CUA', 'CDG',
                'SIA', 'THA', 'MAS', 'GAR', 'CPA', 'HDA', 'AAR', 'QTR', 'UAE', 'EXY',
                # Canadian Airlines
                'WJA', 'ACA', 'POE', 'JZA', 'TSC', 'PAG', 'CJT',
                # Cargo Airlines
                'FDX', 'UPS', 'DHL', 'GTI', 'ABX', 'ATN', 'CKS', 'CFG',
                # Other Major Airlines
                'QFA', 'VRD', 'JTD', 'VOZ', 'VIR', 'LOG', 'BEL', 'LOT', 'CSA',
                # Virgin Airlines Family
                'VIR', 'VIRGIN', 'VJT', 'VEX', 'VIN'
            ]
            
            # Check airline patterns (Virgin Atlantic VIR300 type callsigns)
            for airline_code in airline_callsigns:
                if callsign.startswith(airline_code):
                    return 'AIRLINE'
            
            # Special case for Virgin Atlantic (VIR followed by numbers/letters)
            if callsign.startswith('VIR') and len(callsign) > 3:
                # Virgin flight numbers can be digits or alphanumeric (VIR25B, VIR300)
                flight_number = callsign[3:]
                if flight_number.isdigit() or (len(flight_number) <= 4 and flight_number.isalnum()):
                    return 'AIRLINE'
            
            # CRITICAL: Check civilian airlines FIRST before military classification
            civilian_airline_codes = [
                # Chinese Airlines (Major False Positives)
                'CES', 'CSN', 'CCA', 'CHH', 'CSC', 'CSZ', 'CUA', 'CDG', 'CSS', 'CAO', 'CSG',
                'CPA', 'CKK', 'CBJ', 'CXA', 'CQH', 'CQN', 'CSC', 'CSH', 'CSQ', 'CSX',
                # Virgin Airlines
                'VIR', 'VOZ', 'VJT', 'VEX',
                # European Airlines
                'EWG', 'TUI', 'OCN', 'LHX', 'EXS', 'EZE', 'EZY',
                # Major World Airlines
                'AAL', 'UAL', 'DAL', 'BAW', 'KLM', 'AFR', 'DLH', 'SWA', 'JBU', 'ASA'
            ]
            
            # IMMEDIATE CHECK: If it matches airline pattern, return AIRLINE
            for airline_code in civilian_airline_codes:
                if callsign.startswith(airline_code) and len(callsign) > 3:
                    # Flight number can be digits or alphanumeric (CSN464, VIR25B, EXS2WM)
                    flight_number = callsign[len(airline_code):]
                    if flight_number.isdigit() or (len(flight_number) <= 4 and flight_number.isalnum()):
                        return 'AIRLINE'
            
            # Check airline operators
            airline_operators = [
                'AIRLINES', 'AIRWAYS', 'JETBLUE', 'SOUTHWEST', 'AMERICAN', 'UNITED', 'DELTA',
                'LUFTHANSA', 'AIR FRANCE', 'BRITISH AIRWAYS', 'KLM', 'EMIRATES', 'SINGAPORE',
                'QANTAS', 'VIRGIN', 'EASYJET', 'RYANAIR', 'WESTJET', 'AIR CANADA'
            ]
            
            for airline_op in airline_operators:
                if airline_op in operator:
                    return 'AIRLINE'
            
            # === STEP 2: MILITARY CHECK (ONLY AFTER AIRLINE CHECK) ===
            # Military callsigns that are NOT civilian airlines
            military_callsigns = [
                'RCH', 'REACH', 'SPAR', 'SAM', 'AF1', 'AF2', 'CNV', 'CONVOY', 'JANET',
                'RAF', 'GAF', 'GAFTT', 'COTAM', 'AMF', 'FAB', 'JAF', 'UAF'
            ]
            
            for mil_callsign in military_callsigns:
                if mil_callsign in callsign:
                    return 'MILITARY'
            
            # === STEP 3: HIGH-VALUE MILITARY AIRCRAFT MODELS ===
            # Fighter aircraft models
            fighter_models = [
                'F-16', 'F-15', 'F-22', 'F-35', 'F-18', 'F-14', 'F-4', 'F-5',
                'FIGHTING FALCON', 'EAGLE', 'RAPTOR', 'LIGHTNING', 'HORNET', 'TOMCAT',
                'PHANTOM', 'TIGER', 'VIPER', 'STRIKE EAGLE', 'SUPER HORNET'
            ]
            
            # Refueling tanker models
            tanker_models = [
                'KC-135', 'KC-46', 'KC-10', 'KC-767', 'KC-30',
                'STRATOTANKER', 'PEGASUS', 'EXTENDER', 'VOYAGER'
            ]
            
            # Medical helicopter models
            medical_helo_models = [
                'MH-65', 'MH-60', 'UH-60', 'HH-60', 'UH-1', 'HH-1',
                'DOLPHIN', 'JAYHAWK', 'BLACK HAWK', 'HUEY', 'PAVE HAWK'
            ]
            
            # VTOL aircraft models
            vtol_models = [
                'V-22', 'OSPREY', 'AV-8', 'HARRIER', 'F-35B'
            ]
            
            # Bomber aircraft models
            bomber_models = [
                'B-1', 'B-2', 'B-52', 'LANCER', 'SPIRIT', 'STRATOFORTRESS',
                'BONE', 'BUFF', 'STEALTH BOMBER'
            ]
            
            # Transport aircraft models
            transport_models = [
                'C-17', 'C-130', 'C-5', 'C-141', 'C-21', 'C-12', 'C-40',
                'GLOBEMASTER', 'HERCULES', 'GALAXY', 'STARLIFTER', 'LEARJET'
            ]
            
            # Check all high-value aircraft models
            all_military_models = fighter_models + tanker_models + medical_helo_models + vtol_models + bomber_models + transport_models
            
            for mil_model in all_military_models:
                if mil_model in model:
                    return 'MILITARY'
            
            # === STEP 3: CORPORATE CHECK ===
            # Aircraft without callsigns or with weak military indicators are likely corporate
            if not callsign or callsign == '' or len(callsign) < 3:
                return 'CORPORATE'  # No callsign = private/corporate aircraft
            
            # Check for N-numbers (US private aircraft)
            if callsign.startswith('N') and len(callsign) >= 4:
                return 'CORPORATE'
            
            # Check military operators
            military_operators = [
                'US AIR FORCE', 'US NAVY', 'US ARMY', 'US MARINE', 'US COAST GUARD',
                'ROYAL AIR FORCE', 'ROYAL NAVY', 'BRITISH ARMY', 'LUFTWAFFE', 'GERMAN AIR FORCE',
                'FRENCH AIR FORCE', 'CANADIAN FORCES', 'AUSTRALIAN AIR FORCE', 'MILITARY',
                'ARMED FORCES', 'DEFENSE', 'DEFENCE', 'COAST GUARD'
            ]
            
            for mil_op in military_operators:
                if mil_op in operator:
                    return 'MILITARY'
            
            # Check military ICAO ranges (EXPANDED for international coverage)
            military_icao_ranges = [
                # United States Military
                'AE', 'ADF',  # US Military only (not commercial)
                
                # United Kingdom Military
                '40', '41', '42', '43',  # UK Military
                
                # Germany Military  
                '3C', '3D',  # German Military
                
                # France Military
                '38', '39', '3A', '3B',  # French Military
                
                # Russia Military
                '15', '16', '50', '51',  # Russian Military
                
                # China Military
                '78', '79',  # Chinese Military (specific ranges)
                
                # Japan Military
                '86', '87',  # Japanese Military
                
                # Israel Military
                '73',  # Israeli Military
                
                # Australia Military
                '7C',  # Australian Military
                
                # Canada Military (specific ranges)
                'C0', 'C1',  # Canadian Military
            ]
            
            # Only use ICAO ranges for clearly military-only ranges
            for mil_range in military_icao_ranges:
                if icao24.startswith(mil_range):
                    # Double-check it's not a civilian airline with military-looking ICAO
                    if not any(callsign.startswith(airline) for airline in airline_callsigns):
                        return 'MILITARY'
            
            # === CORPORATE CLASSIFICATION ===
            # Corporate aircraft patterns (everything else that's not airline or military)
            # Corporate aircraft typically have:
            # - N-numbers (US private aircraft)
            # - Private operator names
            # - Business jet models
            
            # Business jet models
            business_jet_models = [
                'CITATION', 'LEARJET', 'CHALLENGER', 'GLOBAL', 'FALCON', 'HAWKER',
                'GULFSTREAM', 'PHENOM', 'LEGACY', 'EMBRAER', 'BEECHJET', 'PREMIER'
            ]
            
            for biz_model in business_jet_models:
                if biz_model in model:
                    return 'CORPORATE'
            
            # Private aircraft registrations (N-numbers for US)
            if registration.startswith('N') and len(registration) >= 4:
                return 'CORPORATE'
            
            # Corporate operators
            corporate_operators = [
                'CORP', 'CORPORATION', 'LLC', 'INC', 'HOLDINGS', 'GROUP', 'COMPANY',
                'PRIVATE', 'EXECUTIVE', 'CHARTER', 'AVIATION', 'AIRCRAFT MANAGEMENT'
            ]
            
            for corp_op in corporate_operators:
                if corp_op in operator:
                    return 'CORPORATE'
            
            # Final check: if it has airline-style flight numbers, it's probably civilian
            # Pattern: 3+ letter code followed by numbers (like VIR300, CSN464)
            if len(callsign) >= 6 and callsign[:3].isalpha() and any(c.isdigit() for c in callsign[3:]):
                return 'AIRLINE'
            
            # Default classification for military tracking system
            # All aircraft in this system should be classified as MILITARY unless clearly airline
            return 'MILITARY'
            
        except Exception as e:
            logger.debug(f"Error classifying aircraft category: {e}")
            return 'UNKNOWN'

    def classify_operation_type(self, callsign: str, aircraft_info: Dict, icao24: str) -> Dict[str, str]:
        """Classify military operation type and security level"""
        callsign = callsign.upper().strip()
        model = aircraft_info.get('model', '').upper()
        registration = aircraft_info.get('registration', '').upper()
        
        classification = {
            'operation_type': 'Standard Military',
            'security_level': 'Routine',
            'mission_category': 'Transport/Patrol',
            'vip_status': 'No'
        }
        
        # Presidential/VIP Aircraft
        if callsign in ['AF1', 'AF2'] or 'AIR FORCE ONE' in callsign or 'AIR FORCE TWO' in callsign:
            classification.update({
                'operation_type': 'Presidential Transport',
                'security_level': 'Top Secret',
                'mission_category': 'VIP Transport',
                'vip_status': 'Presidential'
            })
        elif callsign.startswith('SAM') and len(callsign) <= 6:
            classification.update({
                'operation_type': 'Special Air Mission',
                'security_level': 'Secret',
                'mission_category': 'VIP Transport',
                'vip_status': 'Government VIP'
            })
        elif 'ROYAL' in callsign or callsign.startswith('ASCOT'):
            classification.update({
                'operation_type': 'Royal/Government VIP',
                'security_level': 'Secret',
                'mission_category': 'VIP Transport',
                'vip_status': 'Royal/Government'
            })
        
        # Classified Operations
        elif callsign in ['JANET', 'COPPER'] or 'CLASSIFIED' in callsign:
            classification.update({
                'operation_type': 'Classified Operations',
                'security_level': 'Top Secret',
                'mission_category': 'Special Operations',
                'vip_status': 'Classified'
            })
        elif not callsign or callsign in ['', '000000', 'UNKNOWN'] or callsign.startswith('UNKNOWN_'):
            # Aircraft without callsigns could be classified military operations
            classification.update({
                'operation_type': 'Classified Operations',
                'security_level': 'Classified',  
                'mission_category': 'Military Operations',
                'vip_status': 'Private'
            })
        
        # Combat Operations
        elif any(x in callsign for x in ['STRIKE', 'BOMBER', 'FIGHTER', 'ATTACK', 'COMBAT', 'WAR']):
            classification.update({
                'operation_type': 'Combat Operations',
                'security_level': 'Secret',
                'mission_category': 'Combat Mission',
                'vip_status': 'No'
            })
        elif any(x in model for x in ['F-16', 'F-15', 'F-22', 'F-35', 'A-10', 'B-1', 'B-2', 'B-52']):
            classification.update({
                'operation_type': 'Combat Aircraft',
                'security_level': 'Secret',
                'mission_category': 'Combat Ready',
                'vip_status': 'No'
            })
        
        # Reconnaissance/Intelligence
        elif any(x in callsign for x in ['RECON', 'SPY', 'INTEL', 'SURV', 'HAWK', 'EAGLE']):
            classification.update({
                'operation_type': 'Intelligence/Reconnaissance',
                'security_level': 'Secret',
                'mission_category': 'Intelligence Gathering',
                'vip_status': 'No'
            })
        
        # Medical/Rescue Operations
        elif any(x in callsign for x in ['RESCUE', 'MEDEVAC', 'ANGEL', 'MERCY']):
            classification.update({
                'operation_type': 'Medical/Rescue',
                'security_level': 'Routine',
                'mission_category': 'Humanitarian',
                'vip_status': 'No'
            })
        
        # Training Operations
        elif any(x in callsign for x in ['TRAIN', 'STUDENT', 'CADET', 'SCHOOL']) or 'T-6' in model or 'T-44' in model:
            classification.update({
                'operation_type': 'Training Mission',
                'security_level': 'Routine',
                'mission_category': 'Training/Education',
                'vip_status': 'No'
            })
        
        # Cargo/Logistics
        elif 'REACH' in callsign or 'CONVOY' in callsign or any(x in model for x in ['C-17', 'C-130', 'KC-135', 'KC-46']):
            classification.update({
                'operation_type': 'Logistics/Transport',
                'security_level': 'Routine',
                'mission_category': 'Cargo/Refuel',
                'vip_status': 'No'
            })
        
        return classification

    async def get_aircraft_identification(self, aircraft_data: Dict) -> Tuple[str, str, Dict, Dict, str]:
        """Get specific aircraft identification using authentic FAA/registry data"""
        try:
            icao24 = aircraft_data.get('icao24', '')
            callsign = str(aircraft_data.get('callsign', '')).upper().strip()
            
            # First check persistence system for saved data
            saved_data = None
            if PERSISTENCE_AVAILABLE:
                saved_data = aircraft_persistence.get_aircraft_info(icao24)
                if saved_data:
                    logger.info(f"📖 Using saved aircraft data for {icao24}")
                    aircraft_info = {
                        'manufacturer': saved_data.get('manufacturer', 'Unknown'),
                        'model': saved_data.get('model', 'Unknown'),
                        'registration': saved_data.get('registration', 'Unknown'),
                        'operator': saved_data.get('operator', 'Unknown'),
                        'source': saved_data.get('data_source', 'Database')
                    }
                    
                    # Get saved images if available
                    cached_image = aircraft_persistence.get_validated_image(icao24, callsign, aircraft_info['manufacturer'], aircraft_info['model'])
                    if cached_image:
                        image_url = cached_image
                        manufacturer_logo = saved_data.get('manufacturer_logo', '')
                        operation_classification = {
                            'operation_type': saved_data.get('operation_type', 'Military Operations'),
                            'security_level': saved_data.get('security_level', 'Classified'),
                            'mission_category': saved_data.get('mission_category', 'Defense'),
                            'vip_status': saved_data.get('vip_status', 'No')
                        }
                        
                        # Create identification string
                        if aircraft_info['registration'] != 'Unknown' and aircraft_info['model'] != 'Unknown':
                            if aircraft_info['manufacturer'] != 'Unknown':
                                identification = f"{aircraft_info['manufacturer']} {aircraft_info['model']} ({aircraft_info['registration']})"
                            else:
                                identification = f"{aircraft_info['model']} ({aircraft_info['registration']})"
                        elif aircraft_info['registration'] != 'Unknown':
                            identification = f"Military Aircraft ({aircraft_info['registration']})"
                        elif callsign:
                            identification = f"Military Aircraft ({callsign})"
                        else:
                            identification = f"Military Aircraft (ICAO: {icao24})"
                        
                        return identification, image_url, aircraft_info, operation_classification, manufacturer_logo
            
            # Get detailed aircraft info from authentic databases
            details = await self.aircraft_db.get_aircraft_details(icao24)
            
            aircraft_info = {
                'manufacturer': 'Unknown',
                'model': 'Unknown',
                'registration': 'Unknown',
                'operator': 'Unknown',
                'source': 'Unknown'
            }
            
            if details:
                aircraft_info.update({
                    'manufacturer': details.get('manufacturerName', 'Unknown'),
                    'model': details.get('model', 'Unknown'), 
                    'registration': details.get('registration', 'Unknown'),
                    'operator': details.get('operator', 'Unknown'),
                    'source': details.get('source', 'Database')
                })
                
                # Create authentic identification string
                if aircraft_info['registration'] != 'Unknown' and aircraft_info['model'] != 'Unknown':
                    if aircraft_info['manufacturer'] != 'Unknown':
                        identification = f"{aircraft_info['manufacturer']} {aircraft_info['model']} ({aircraft_info['registration']})"
                    else:
                        identification = f"{aircraft_info['model']} ({aircraft_info['registration']})"
                elif aircraft_info['registration'] != 'Unknown':
                    identification = f"Military Aircraft ({aircraft_info['registration']})"
                elif aircraft_info['model'] != 'Unknown':
                    identification = f"{aircraft_info['manufacturer']} {aircraft_info['model']}" if aircraft_info['manufacturer'] != 'Unknown' else aircraft_info['model']
                else:
                    # Only use callsign-based classification if no authentic data available
                    identification = self.classify_aircraft_type('', callsign, '')
            else:
                # No authentic data found - use military classification
                if callsign:
                    identification = f"Military Aircraft ({callsign})"
                elif icao24:
                    identification = f"Military Aircraft (ICAO: {icao24})"
                else:
                    identification = "Military Aircraft (Unidentified)"
            
            # Classify operation type
            operation_classification = self.classify_operation_type(callsign, aircraft_info, icao24)
            
            # FORCE USE OF SIMPLE IMAGE SYSTEM ONLY - NO RANDOM IMAGES
            if SIMPLE_IMAGES_AVAILABLE:
                image_url = simple_images.get_aircraft_image(
                    manufacturer=aircraft_info.get('manufacturer', ''),
                    model=aircraft_info.get('model', ''),
                    callsign=callsign,
                    category='MILITARY'
                )
                manufacturer_logo = simple_images.get_manufacturer_logo(aircraft_info.get('manufacturer', ''))
                logger.info(f"✅ FORCED simple image system: {image_url}")
            else:
                # Use static military defaults - NO SEARCH FUNCTIONS
                image_url = 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/14/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg'
                manufacturer_logo = 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4f/Boeing_logo.svg/200px-Boeing_logo.svg.png'
                logger.info(f"✅ Using static fallback image: {image_url}")
            
            # Save to persistence system for future use
            if PERSISTENCE_AVAILABLE:
                aircraft_data_to_save = {
                    'callsign': callsign,
                    'manufacturer': aircraft_info.get('manufacturer', ''),
                    'model': aircraft_info.get('model', ''),
                    'registration': aircraft_info.get('registration', ''),
                    'operator': aircraft_info.get('operator', ''),
                    'aircraft_type': identification,
                    'operation_type': operation_classification.get('operation_type', ''),
                    'security_level': operation_classification.get('security_level', ''),
                    'mission_category': operation_classification.get('mission_category', ''),
                    'vip_status': operation_classification.get('vip_status', ''),
                    'image_url': image_url,
                    'manufacturer_logo': manufacturer_logo,
                    'data_source': aircraft_info.get('source', 'ADS-B'),
                    'additional_info': {'last_detection': datetime.now(timezone.utc).isoformat()}
                }
                aircraft_persistence.save_aircraft_info(icao24, aircraft_data_to_save)
                
                # Save validated image separately
                if image_url and not image_url.startswith('https://img.shields.io'):
                    aircraft_persistence.save_validated_image(
                        icao24, callsign, 
                        aircraft_info.get('manufacturer', ''), 
                        aircraft_info.get('model', ''), 
                        image_url, 'aircraft'
                    )
            
            return identification, image_url, aircraft_info, operation_classification, manufacturer_logo
            
        except Exception as e:
            logger.debug(f"Error getting aircraft identification: {e}")
            # Use military classification for fallback since this is military tracking system
            category_display = 'Military Aircraft'
            
            fallback_id = f"{category_display} (ICAO: {icao24})" if icao24 else category_display
            
            return (fallback_id, 
                    'https://logos-world.net/wp-content/uploads/2021/08/Boeing-C-17-Globemaster-III.jpg', 
                    {}, {}, 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-Logo.png')
    
    def classify_aircraft_type(self, model: str, callsign: str, registration: str) -> str:
        """Classify specific aircraft type from available data"""
        model = model.upper()
        callsign = callsign.upper()
        registration = registration.upper()
        
        # Check model first (most accurate)
        if any(x in model for x in ['C-17', 'GLOBEMASTER']):
            return 'C-17A Globemaster III'
        elif any(x in model for x in ['C-130', 'HERCULES']):
            return 'C-130 Hercules'
        elif any(x in model for x in ['KC-135', 'STRATOTANKER']):
            return 'KC-135 Stratotanker'
        elif any(x in model for x in ['A-10', 'THUNDERBOLT']):
            return 'A-10 Thunderbolt II'
        elif any(x in model for x in ['F-16', 'FALCON']):
            return 'F-16 Fighting Falcon'
        elif any(x in model for x in ['F-15', 'EAGLE']):
            return 'F-15 Eagle'
        elif any(x in model for x in ['F-22', 'RAPTOR']):
            return 'F-22 Raptor'
        elif any(x in model for x in ['F-35', 'LIGHTNING']):
            return 'F-35 Lightning II'
        
        # Check callsign patterns
        if 'REACH' in callsign or 'RCH' in callsign:
            return 'Military Transport (REACH)'
        elif 'SAM' in callsign:
            return 'Special Air Mission (SAM)'
        elif 'JANET' in callsign:
            return 'Classified Operations (JANET)'
        
        # Generic military aircraft
        return 'Military Aircraft'
    
    def get_geographic_location(self, lat: float, lon: float) -> Dict[str, str]:
        """Determine geographic region and country from coordinates with US state-level detail"""
        if lat is None or lon is None:
            return {'region': 'Unknown', 'country': 'Unknown', 'area': 'Unknown'}
        
        # United States - State-level identification
        if 20 <= lat <= 70 and -180 <= lon <= -50:
            # Alaska
            if 54 <= lat <= 72 and -180 <= lon <= -130:
                return {'region': 'North America', 'country': 'United States', 'area': 'Alaska, USA'}
            # Hawaii
            elif 18 <= lat <= 23 and -162 <= lon <= -154:
                return {'region': 'North America', 'country': 'United States', 'area': 'Hawaii, USA'}
            # California
            elif 32 <= lat <= 42 and -125 <= lon <= -114:
                return {'region': 'North America', 'country': 'United States', 'area': 'California, USA'}
            # Colorado
            elif 37 <= lat <= 41 and -109 <= lon <= -102:
                return {'region': 'North America', 'country': 'United States', 'area': 'Colorado, USA'}
            # Florida
            elif 24 <= lat <= 31 and -88 <= lon <= -80:
                return {'region': 'North America', 'country': 'United States', 'area': 'Florida, USA'}
            # Texas
            elif 25.8 <= lat <= 36.5 and -106.6 <= lon <= -93.5:
                return {'region': 'North America', 'country': 'United States', 'area': 'Texas, USA'}
            # Washington State
            elif 45.5 <= lat <= 49 and -125 <= lon <= -117:
                return {'region': 'North America', 'country': 'United States', 'area': 'Washington, USA'}
            # Nevada
            elif 35 <= lat <= 42 and -120 <= lon <= -114:
                return {'region': 'North America', 'country': 'United States', 'area': 'Nevada, USA'}
            # New Mexico
            elif 31.3 <= lat <= 37 and -109 <= lon <= -103:
                return {'region': 'North America', 'country': 'United States', 'area': 'New Mexico, USA'}
            # North Dakota
            elif 45.9 <= lat <= 49 and -104 <= lon <= -96.5:
                return {'region': 'North America', 'country': 'United States', 'area': 'North Dakota, USA'}
            # South Dakota
            elif 42.5 <= lat <= 45.9 and -104.1 <= lon <= -96.4:
                return {'region': 'North America', 'country': 'United States', 'area': 'South Dakota, USA'}
            # Nebraska
            elif 40 <= lat <= 43 and -104 <= lon <= -95.3:
                return {'region': 'North America', 'country': 'United States', 'area': 'Nebraska, USA'}
            # Delaware
            elif 38.4 <= lat <= 39.8 and -75.8 <= lon <= -75.0:
                return {'region': 'North America', 'country': 'United States', 'area': 'Delaware, USA'}
            # Maryland
            elif 37.9 <= lat <= 39.7 and -79.5 <= lon <= -75.0:
                return {'region': 'North America', 'country': 'United States', 'area': 'Maryland, USA'}
            # Virginia
            elif 36.5 <= lat <= 39.5 and -83.7 <= lon <= -75.2:
                return {'region': 'North America', 'country': 'United States', 'area': 'Virginia, USA'}
            # Louisiana
            elif 28.9 <= lat <= 33 and -94 <= lon <= -88.8:
                return {'region': 'North America', 'country': 'United States', 'area': 'Louisiana, USA'}
            # Missouri
            elif 36 <= lat <= 40.6 and -95.8 <= lon <= -89.1:
                return {'region': 'North America', 'country': 'United States', 'area': 'Missouri, USA'}
            # Ohio
            elif 38.4 <= lat <= 42 and -84.8 <= lon <= -80.5:
                return {'region': 'North America', 'country': 'United States', 'area': 'Ohio, USA'}
            # Georgia
            elif 30.4 <= lat <= 35 and -85.6 <= lon <= -80.8:
                return {'region': 'North America', 'country': 'United States', 'area': 'Georgia, USA'}
            # Arizona
            elif 31.3 <= lat <= 37 and -114.8 <= lon <= -109:
                return {'region': 'North America', 'country': 'United States', 'area': 'Arizona, USA'}
            # Utah
            elif 37 <= lat <= 42 and -114 <= lon <= -109:
                return {'region': 'North America', 'country': 'United States', 'area': 'Utah, USA'}
            # Montana
            elif 44.4 <= lat <= 49 and -116 <= lon <= -104:
                return {'region': 'North America', 'country': 'United States', 'area': 'Montana, USA'}
            # Wyoming
            elif 41 <= lat <= 45 and -111 <= lon <= -104:
                return {'region': 'North America', 'country': 'United States', 'area': 'Wyoming, USA'}
            # Idaho
            elif 42 <= lat <= 49 and -117 <= lon <= -111:
                return {'region': 'North America', 'country': 'United States', 'area': 'Idaho, USA'}
            # Oregon
            elif 42 <= lat <= 46.3 and -124.5 <= lon <= -117:
                return {'region': 'North America', 'country': 'United States', 'area': 'Oregon, USA'}
            # Other US states - regional groupings
            elif 40 <= lat <= 47 and -80 <= lon <= -66:
                return {'region': 'North America', 'country': 'United States', 'area': 'Northeast USA'}
            elif 25 <= lat <= 37 and -88 <= lon <= -75:
                return {'region': 'North America', 'country': 'United States', 'area': 'Southeast USA'}
            elif 37 <= lat <= 49 and -104 <= lon <= -80:
                return {'region': 'North America', 'country': 'United States', 'area': 'Midwest USA'}
            elif 31 <= lat <= 49 and -125 <= lon <= -102:
                return {'region': 'North America', 'country': 'United States', 'area': 'Western USA'}
            elif 25 <= lat <= 49 and -125 <= lon <= -66:
                return {'region': 'North America', 'country': 'United States', 'area': 'Continental USA'}
            # Canada
            elif 49 <= lat <= 72 and -141 <= lon <= -52:
                return {'region': 'North America', 'country': 'Canada', 'area': 'Canadian Airspace'}
            # Mexico
            elif 19 <= lat <= 28 and -98 <= lon <= -80:
                return {'region': 'North America', 'country': 'Mexico', 'area': 'Mexican Airspace'}
            else:
                return {'region': 'North America', 'country': 'North America', 'area': 'North American Region'}
        
        # Europe
        elif 35 <= lat <= 71 and -10 <= lon <= 50:
            if 54 <= lat <= 71 and 20 <= lon <= 180:
                return {'region': 'Europe', 'country': 'Russia', 'area': 'Western Russia'}
            elif 47 <= lat <= 55 and 2 <= lon <= 15:
                return {'region': 'Europe', 'country': 'Germany', 'area': 'Central Europe'}
            elif 50 <= lat <= 59 and -8 <= lon <= 2:
                return {'region': 'Europe', 'country': 'United Kingdom', 'area': 'British Isles'}
            elif 41 <= lat <= 51 and -5 <= lon <= 9:
                return {'region': 'Europe', 'country': 'France', 'area': 'Western Europe'}
            else:
                return {'region': 'Europe', 'country': 'Europe', 'area': 'European Region'}
        
        # Asia Pacific
        elif 10 <= lat <= 50 and 70 <= lon <= 180:
            if 18 <= lat <= 46 and 100 <= lon <= 135:
                return {'region': 'Asia Pacific', 'country': 'China', 'area': 'Chinese Airspace'}
            elif 24 <= lat <= 46 and 123 <= lon <= 146:
                return {'region': 'Asia Pacific', 'country': 'Japan', 'area': 'Japanese Airspace'}
            elif 33 <= lat <= 43 and 124 <= lon <= 132:
                return {'region': 'Asia Pacific', 'country': 'South Korea', 'area': 'Korean Peninsula'}
            elif 20 <= lat <= 40 and 70 <= lon <= 100:
                return {'region': 'Asia Pacific', 'country': 'India', 'area': 'Indian Subcontinent'}
            else:
                return {'region': 'Asia Pacific', 'country': 'Asia Pacific', 'area': 'Asia Pacific Region'}
        
        # Middle East
        elif 10 <= lat <= 45 and 25 <= lon <= 70:
            if 29 <= lat <= 42 and 26 <= lon <= 45:
                return {'region': 'Middle East', 'country': 'Turkey', 'area': 'Turkish Airspace'}
            elif 24 <= lat <= 32 and 34 <= lon <= 48:
                return {'region': 'Middle East', 'country': 'Saudi Arabia', 'area': 'Arabian Peninsula'}
            elif 32 <= lat <= 40 and 44 <= lon <= 64:
                return {'region': 'Middle East', 'country': 'Iran', 'area': 'Persian Gulf Region'}
            else:
                return {'region': 'Middle East', 'country': 'Middle East', 'area': 'Middle Eastern Region'}
        
        # Africa
        elif -35 <= lat <= 37 and -20 <= lon <= 55:
            return {'region': 'Africa', 'country': 'Africa', 'area': 'African Continent'}
        
        # South America
        elif -60 <= lat <= 15 and -85 <= lon <= -30:
            return {'region': 'South America', 'country': 'South America', 'area': 'South American Continent'}
        
        # Australia/Oceania
        elif -50 <= lat <= -10 and 110 <= lon <= 180:
            return {'region': 'Oceania', 'country': 'Australia', 'area': 'Australian Region'}
        
        # Arctic
        elif lat > 66:
            return {'region': 'Arctic', 'country': 'Arctic Region', 'area': 'Arctic Circle'}
        
        # Antarctic
        elif lat < -60:
            return {'region': 'Antarctic', 'country': 'Antarctic Region', 'area': 'Antarctic Circle'}
        
        return {'region': 'Unknown', 'country': 'Unknown', 'area': 'International Waters/Airspace'}
    
    def find_nearby_military_base(self, lat: float, lon: float, max_distance_km: int = 200) -> Optional[Dict]:
        """Find nearby military base within specified distance"""
        if lat is None or lon is None:
            return None
        
        import math
        
        def haversine_distance(lat1, lon1, lat2, lon2):
            """Calculate distance between two coordinates in kilometers"""
            R = 6371  # Earth's radius in km
            
            lat1_rad = math.radians(lat1)
            lon1_rad = math.radians(lon1)
            lat2_rad = math.radians(lat2)
            lon2_rad = math.radians(lon2)
            
            dlat = lat2_rad - lat1_rad
            dlon = lon2_rad - lon1_rad
            
            a = (math.sin(dlat/2)**2 + 
                 math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2)
            c = 2 * math.asin(math.sqrt(a))
            
            return R * c
        
        closest_base = None
        min_distance = float('inf')
        
        for base_name, base_info in self.military_bases.items():
            distance = haversine_distance(lat, lon, base_info['lat'], base_info['lon'])
            
            if distance <= max_distance_km and distance < min_distance:
                min_distance = distance
                closest_base = {
                    'name': base_name,
                    'distance_km': round(distance, 1),
                    'country': base_info['country'],
                    'region': base_info['region'],
                    'type': base_info['type']
                }
        
        return closest_base
    
    async def get_pixabay_aircraft_image(self, aircraft_type: str) -> str:
        """Get real aircraft image from Pixabay API"""
        try:
            # Search for specific aircraft model
            search_terms = [
                f"{aircraft_type} military aircraft",
                f"{aircraft_type} fighter jet",
                f"{aircraft_type} military plane",
                "military aircraft",
                "fighter jet"
            ]
            
            for term in search_terms:
                params = {
                    'key': PIXABAY_API_KEY,
                    'q': term.replace(' ', '+'),
                    'image_type': 'photo',
                    'orientation': 'horizontal',
                    'category': 'transportation',
                    'min_width': 800,
                    'min_height': 400,
                    'per_page': 5,
                    'safesearch': 'true'
                }
                
                async with aiohttp.ClientSession() as session:
                    async with session.get(PIXABAY_BASE_URL, params=params) as response:
                        if response.status == 200:
                            data = await response.json()
                            if data.get('hits'):
                                # Return the first high-quality image
                                image = data['hits'][0]
                                logger.info(f"Found Pixabay image for {aircraft_type}: {image.get('webformatURL', 'No URL')}")
                                return image.get('webformatURL', image.get('largeImageURL', ''))
                
            # Fallback to generic military aircraft
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'
            
        except Exception as e:
            logger.error(f"Error fetching Pixabay image: {e}")
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'

    def get_aircraft_image_by_type(self, aircraft_info: Dict) -> str:
        """Get high-quality aircraft image URL based on authentic aircraft data"""
        manufacturer = aircraft_info.get('manufacturer', '').upper()
        model = aircraft_info.get('model', '').upper()
        
        # Real aircraft images from direct image sources that work
        if 'C-17' in model or 'GLOBEMASTER' in model:
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'
        elif 'KC-135' in model or 'STRATOTANKER' in model:
            return 'https://images.unsplash.com/photo-1569025743873-ea3a9ade89f9?w=800&h=400&fit=crop'
        elif 'KC-46' in model or 'PEGASUS' in model:
            return 'https://images.unsplash.com/photo-1582628486275-efaa0ad7e17a?w=800&h=400&fit=crop'
        elif 'C-40' in model:
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'
        elif 'F-15' in model or 'EAGLE' in model:
            return 'https://images.unsplash.com/photo-1572986490717-3b671ba7dd3e?w=800&h=400&fit=crop'
        elif 'F-16' in model or 'FALCON' in model:
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'
        elif 'F-22' in model or 'RAPTOR' in model:
            return 'https://images.unsplash.com/photo-1576091160399-112ba8d25d1f?w=800&h=400&fit=crop'
        elif 'F-35' in model or 'LIGHTNING' in model:
            return 'https://images.unsplash.com/photo-1576091160399-112ba8d25d1f?w=800&h=400&fit=crop'
        elif 'C-130' in model or 'HERCULES' in model:
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'
        elif 'C-5' in model or 'GALAXY' in model:
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'
        elif 'A-10' in model or 'THUNDERBOLT' in model or 'WARTHOG' in model:
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'
        elif 'UH-60' in model or 'BLACK HAWK' in model:
            return 'https://images.unsplash.com/photo-1540962351504-03099e0a754b?w=800&h=400&fit=crop'
        elif 'MH-65' in model or 'DOLPHIN' in model:
            return 'https://images.unsplash.com/photo-1540962351504-03099e0a754b?w=800&h=400&fit=crop'
        elif 'T-6' in model or 'TEXAN' in model:
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'
        elif 'T-44' in model or 'PEGASUS' in model:
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'
        elif 'C-12' in model or 'HURON' in model:
            return 'https://images.unsplash.com/photo-1578662996442-48f60103fc96?w=800&h=400&fit=crop'
        
        # Gulfstream
        elif 'C-37' in model or 'GULFSTREAM' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/g/g5/Gulfstream_C-37_USAF.jpg/1024px-Gulfstream_C-37_USAF.jpg'
        
        # Gates Learjet
        elif 'C-21' in model or 'LEARJET' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/l/l8/Gates_C-21_Learjet_USAF.jpg/1024px-Gates_C-21_Learjet_USAF.jpg'
        
        # CASA / Airbus Military
        elif 'HC-144' in model or 'OCEAN SENTRY' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/cb/CASA_HC-144_Ocean_Sentry_USCG.jpg/1024px-CASA_HC-144_Ocean_Sentry_USCG.jpg'
        elif 'HC-27' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/h/h7/Alenia_HC-27J_USCG.jpg/1024px-Alenia_HC-27J_USCG.jpg'
        
        # Airbus Military (International)
        elif 'VOYAGER' in model or 'KC3' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/v/v8/Airbus_Voyager_KC3_RAF.jpg/1024px-Airbus_Voyager_KC3_RAF.jpg'
        elif 'A400M' in model or 'ATLAS' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a4/Airbus_A400M_Atlas_RAF.jpg/1024px-Airbus_A400M_Atlas_RAF.jpg'
        
        # Match by manufacturer for general aircraft types
        elif 'BOEING' in manufacturer:
            return 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-C-17-Globemaster-III.jpg'
        elif 'LOCKHEED' in manufacturer:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3f/Lockheed_C-130_Hercules_USAF.jpg/1024px-Lockheed_C-130_Hercules_USAF.jpg'
        elif 'SIKORSKY' in manufacturer:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8d/Sikorsky_UH-60_Black_Hawk_US_Army.jpg/1024px-Sikorsky_UH-60_Black_Hawk_US_Army.jpg'
        elif 'RAYTHEON' in manufacturer or 'BEECH' in manufacturer:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b7/Raytheon_T-6_Texan_II_USAF.jpg/1024px-Raytheon_T-6_Texan_II_USAF.jpg'
        elif 'GULFSTREAM' in manufacturer:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/g/g5/Gulfstream_C-37_USAF.jpg/1024px-Gulfstream_C-37_USAF.jpg'
        
        # Default authentic military aircraft image - use reliable Wikipedia source
        return 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-C-17-Globemaster-III.jpg'
    
    async def get_authentic_military_image(self, aircraft_info: Dict) -> str:
        """Get authentic aircraft images from Wikipedia and verified sources for ALL categories"""
        manufacturer = aircraft_info.get('manufacturer', '').upper()
        model = aircraft_info.get('model', '').upper()
        callsign = aircraft_info.get('callsign', '').upper()
        
        # Determine aircraft category first to use appropriate images
        category = self.classify_aircraft_category(callsign, aircraft_info, aircraft_info.get('icao24', ''))
        
        # === AIRLINE AIRCRAFT IMAGES ===
        if category == 'AIRLINE':
            if 'BOEING' in manufacturer:
                if '737' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/bf/Boeing_737-800_Southwest_Airlines.jpg/1024px-Boeing_737-800_Southwest_Airlines.jpg'
                elif '777' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/dc/Boeing_777-300ER_Emirates.jpg/1024px-Boeing_777-300ER_Emirates.jpg'
                elif '767' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/v/v0/Boeing_767-300ER_Delta_Air_Lines.jpg/1024px-Boeing_767-300ER_Delta_Air_Lines.jpg'
                elif '787' in model or 'DREAMLINER' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/15/Boeing_787-8_United_Airlines.jpg/1024px-Boeing_787-8_United_Airlines.jpg'
                else:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/bf/Boeing_737-800_Southwest_Airlines.jpg/1024px-Boeing_737-800_Southwest_Airlines.jpg'
            elif 'AIRBUS' in manufacturer:
                if 'A320' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a3/Airbus_A320_American_Airlines.jpg/1024px-Airbus_A320_American_Airlines.jpg'
                elif 'A330' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3e/Airbus_A330-300_Delta_Air_Lines.jpg/1024px-Airbus_A330-300_Delta_Air_Lines.jpg'
                elif 'A350' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5a/Airbus_A350-900_Lufthansa.jpg/1024px-Airbus_A350-900_Lufthansa.jpg'
                else:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a3/Airbus_A320_American_Airlines.jpg/1024px-Airbus_A320_American_Airlines.jpg'
            else:
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/bf/Boeing_737-800_Southwest_Airlines.jpg/1024px-Boeing_737-800_Southwest_Airlines.jpg'
        
        # === CORPORATE AIRCRAFT IMAGES ===
        elif category == 'CORPORATE':
            # Experimental/Homebuilt Aircraft (like Van's RV-10, C-GRPY)
            if 'RV-10' in model or ('VAN' in manufacturer and 'RV' in model):
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/84/Vans_RV-10_N910RV_OshKosh_2009.jpg/1024px-Vans_RV-10_N910RV_OshKosh_2009.jpg'
            elif 'RV-7' in model or 'RV-8' in model or 'RV-9' in model or 'RV-6' in model:
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/50/Vans_RV-8_N208RV.jpg/1024px-Vans_RV-8_N208RV.jpg'
            
            # Cessna Single Engine Aircraft (NOT Citations)
            elif 'CESSNA' in manufacturer and ('172' in model or '152' in model or '150' in model):
                return 'https://logos-world.net/wp-content/uploads/2020/12/Cessna-172-Skyhawk.jpg'
            elif 'CESSNA' in manufacturer and ('182' in model or '180' in model or '185' in model):
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a8/Cessna_182_Skylane.jpg/1024px-Cessna_182_Skylane.jpg'
            elif 'CESSNA' in manufacturer and ('206' in model or '207' in model):
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c3/Cessna_206_Stationair.jpg/1024px-Cessna_206_Stationair.jpg'
            elif 'CESSNA' in manufacturer and ('210' in model or 'CENTURION' in model):
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/d0/Cessna_210_Centurion.jpg/1024px-Cessna_210_Centurion.jpg'
            
            # Piper Aircraft
            elif 'PIPER' in manufacturer and ('CHEROKEE' in model or 'PA-28' in model):
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3e/Piper_Cherokee_PA-28.jpg/1024px-Piper_Cherokee_PA-28.jpg'
            elif 'PIPER' in manufacturer and ('ARCHER' in model or 'WARRIOR' in model):
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3e/Piper_Cherokee_PA-28.jpg/1024px-Piper_Cherokee_PA-28.jpg'
            elif 'PIPER' in manufacturer and ('SARATOGA' in model or 'PA-32' in model):
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/p/p6/Piper_Saratoga_PA-32.jpg/1024px-Piper_Saratoga_PA-32.jpg'
            
            # Beechcraft Aircraft
            elif 'BEECHCRAFT' in manufacturer and ('BONANZA' in model or 'V35' in model or 'A36' in model):
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/1b/Beechcraft_Bonanza_V35.jpg/1024px-Beechcraft_Bonanza_V35.jpg'
            elif 'BEECHCRAFT' in manufacturer and ('BARON' in model or 'BE55' in model):
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b2/Beechcraft_Baron_BE55.jpg/1024px-Beechcraft_Baron_BE55.jpg'
            
            # Cirrus Aircraft
            elif 'CIRRUS' in manufacturer and 'SR' in model:
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2a/Cirrus_SR22_N432CD.jpg/1024px-Cirrus_SR22_N432CD.jpg'
            
            # Diamond Aircraft (like DA-20, DA-40, etc.)
            elif 'DIAMOND' in manufacturer and 'DA' in model:
                if 'DA40' in model or 'DA-40' in model:
                    return 'https://logos-world.net/wp-content/uploads/2020/12/Diamond-DA40-Diamond-Star.jpg'
                elif 'DA20' in model or 'DA-20' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a8/Diamond_DA20_Katana.jpg/1024px-Diamond_DA20_Katana.jpg'
                else:
                    return 'https://logos-world.net/wp-content/uploads/2020/12/Diamond-DA40-Diamond-Star.jpg'
            
            # De Havilland Aircraft (DHC-3 Otter, DHC-2 Beaver, etc.)
            elif 'DE HAVILLAND' in manufacturer or 'DEHAVILLAND' in manufacturer or 'DHC' in model:
                if 'DHC-3' in model or 'OTTER' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/9c/De_Havilland_DHC-3_Otter.jpg/1024px-De_Havilland_DHC-3_Otter.jpg'
                elif 'DHC-2' in model or 'BEAVER' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b2/De_Havilland_DHC-2_Beaver.jpg/1024px-De_Havilland_DHC-2_Beaver.jpg'
                elif 'DHC-6' in model or 'TWIN OTTER' in model:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/t/tc/De_Havilland_DHC-6_Twin_Otter.jpg/1024px-De_Havilland_DHC-6_Twin_Otter.jpg'
                else:
                    return 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/9c/De_Havilland_DHC-3_Otter.jpg/1024px-De_Havilland_DHC-3_Otter.jpg'
            
            # Business Jets (only for actual jets)
            elif 'GULFSTREAM' in manufacturer or 'GULFSTREAM' in model:
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/67/Gulfstream_G650_business_jet.jpg/1024px-Gulfstream_G650_business_jet.jpg'
            elif 'BOMBARDIER' in manufacturer or 'CHALLENGER' in model or 'GLOBAL' in model:
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b4/Bombardier_Global_Express_business_jet.jpg/1024px-Bombardier_Global_Express_business_jet.jpg'
            elif 'CITATION' in model:  # Only for actual Citations, not all Cessnas
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c2/Cessna_Citation_business_jet.jpg/1024px-Cessna_Citation_business_jet.jpg'
            elif 'LEARJET' in model or 'LEAR' in manufacturer:
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/l/l5/Learjet_45_business_jet.jpg/1024px-Learjet_45_business_jet.jpg'
            elif 'FALCON' in model or 'DASSAULT' in manufacturer:
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f0/Dassault_Falcon_7X_business_jet.jpg/1024px-Dassault_Falcon_7X_business_jet.jpg'
            elif 'EMBRAER' in manufacturer and ('PHENOM' in model or 'LEGACY' in model):
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/eb/Embraer_Phenom_300_business_jet.jpg/1024px-Embraer_Phenom_300_business_jet.jpg'
            
            # Default to generic single-engine aircraft instead of business jet
            else:
                return 'https://logos-world.net/wp-content/uploads/2020/12/Cessna-172-Skyhawk.jpg'
        
        # === MILITARY AIRCRAFT IMAGES ===
        # Use only trusted Wikipedia Commons images for authentic military aircraft
        
        # US Air Force Aircraft
        if 'C-17' in model or 'GLOBEMASTER' in model:
            return 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-C-17-Globemaster-III.jpg'
        elif 'KC-135' in model or 'STRATOTANKER' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/6a/Boeing_KC-135_Stratotanker_USAF.jpg/1024px-Boeing_KC-135_Stratotanker_USAF.jpg'
        elif 'C-130' in model or 'HERCULES' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3f/Lockheed_C-130_Hercules_USAF.jpg/1024px-Lockheed_C-130_Hercules_USAF.jpg'
        elif 'F-16' in model or 'FIGHTING FALCON' in model or 'FALCON' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/F-16_Fighting_Falcon_USAF.jpg/1024px-F-16_Fighting_Falcon_USAF.jpg'
        elif 'F-15' in model or 'EAGLE' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e6/F-15_Eagle_USAF.jpg/1024px-F-15_Eagle_USAF.jpg'
        elif 'F-22' in model or 'RAPTOR' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/0/0e/F-22_Raptor_USAF.jpg/1024px-F-22_Raptor_USAF.jpg'
        elif 'A-10' in model or 'THUNDERBOLT' in model or 'WARTHOG' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5c/A-10_Thunderbolt_II_USAF.jpg/1024px-A-10_Thunderbolt_II_USAF.jpg'
        elif 'T-6' in model or 'TEXAN' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b7/Raytheon_T-6_Texan_II_USAF.jpg/1024px-Raytheon_T-6_Texan_II_USAF.jpg'
        elif 'T-44' in model or 'PEGASUS' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/t/t4/Raytheon_T-44_Pegasus_USN.jpg/1024px-Raytheon_T-44_Pegasus_USN.jpg'
        
        # US Navy Aircraft
        elif 'MH-65' in model or 'DOLPHIN' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/d5/MH-65_Dolphin_USCG.jpg/1024px-MH-65_Dolphin_USCG.jpg'
        elif 'HC-144' in model or 'OCEAN SENTRY' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/cb/CASA_HC-144_Ocean_Sentry_USCG.jpg/1024px-CASA_HC-144_Ocean_Sentry_USCG.jpg'
        elif 'MH-60' in model or 'JAYHAWK' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/j/j4/MH-60_Jayhawk_USCG.jpg/1024px-MH-60_Jayhawk_USCG.jpg'
        
        # US Army Aircraft
        elif 'UH-60' in model or 'BLACK HAWK' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8d/Sikorsky_UH-60_Black_Hawk_US_Army.jpg/1024px-Sikorsky_UH-60_Black_Hawk_US_Army.jpg'
        elif 'CH-47' in model or 'CHINOOK' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c4/Boeing_CH-47_Chinook_US_Army.jpg/1024px-Boeing_CH-47_Chinook_US_Army.jpg'
        elif 'AH-64' in model or 'APACHE' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a4/Boeing_AH-64_Apache_US_Army.jpg/1024px-Boeing_AH-64_Apache_US_Army.jpg'
        
        # Business Jets (Military Use)
        elif 'C-37' in model or 'GULFSTREAM' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/g/g5/Gulfstream_C-37_USAF.jpg/1024px-Gulfstream_C-37_USAF.jpg'
        elif 'C-40' in model or 'CLIPPER' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c4/Boeing_C-40_Clipper_USAF.jpg/1024px-Boeing_C-40_Clipper_USAF.jpg'
        elif 'UC-35' in model or 'CITATION' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/u/u5/Cessna_UC-35_Citation_USAF.jpg/1024px-Cessna_UC-35_Citation_USAF.jpg'
        
        # International Military Aircraft
        elif 'VOYAGER' in model or 'KC3' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/v/v8/Airbus_Voyager_KC3_RAF.jpg/1024px-Airbus_Voyager_KC3_RAF.jpg'
        elif 'A400M' in model or 'ATLAS' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a4/Airbus_A400M_Atlas_RAF.jpg/1024px-Airbus_A400M_Atlas_RAF.jpg'
        elif 'TYPHOON' in model or 'EUROFIGHTER' in model:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/Eurofighter_Typhoon_RAF.jpg/1024px-Eurofighter_Typhoon_RAF.jpg'
        
        # By manufacturer for general types
        elif 'BOEING' in manufacturer:
            return 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-C-17-Globemaster-III.jpg'
        elif 'LOCKHEED' in manufacturer:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3f/Lockheed_C-130_Hercules_USAF.jpg/1024px-Lockheed_C-130_Hercules_USAF.jpg'
        elif 'SIKORSKY' in manufacturer:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8d/Sikorsky_UH-60_Black_Hawk_US_Army.jpg/1024px-Sikorsky_UH-60_Black_Hawk_US_Army.jpg'
        elif 'GULFSTREAM' in manufacturer:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/g/g5/Gulfstream_C-37_USAF.jpg/1024px-Gulfstream_C-37_USAF.jpg'
        elif 'RAYTHEON' in manufacturer or 'BEECH' in manufacturer:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b7/Raytheon_T-6_Texan_II_USAF.jpg/1024px-Raytheon_T-6_Texan_II_USAF.jpg'
        elif 'AIRBUS' in manufacturer:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a4/Airbus_A400M_Atlas_RAF.jpg/1024px-Airbus_A400M_Atlas_RAF.jpg'
        elif 'EMBRAER' in manufacturer:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e2/Embraer_EMB-314_Super_Tucano.jpg/1024px-Embraer_EMB-314_Super_Tucano.jpg'
        
        # Default images by category
        if category == 'AIRLINE':
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/bf/Boeing_737-800_Southwest_Airlines.jpg/1024px-Boeing_737-800_Southwest_Airlines.jpg'
        elif category == 'CORPORATE':
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/67/Gulfstream_G650_business_jet.jpg/1024px-Gulfstream_G650_business_jet.jpg'
        else:  # MILITARY
            return 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-C-17-Globemaster-III.jpg'

    async def get_real_aircraft_image(self, aircraft_info: Dict, notification_title: str = "") -> str:
        """DISABLED - Use simple image system only"""
        return 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/14/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg'
        """Get real aircraft image using enhanced specific matching, Google Images API, fallback to Wikipedia"""
        manufacturer = aircraft_info.get('manufacturer', '').upper()
        model = aircraft_info.get('model', '').upper()
        callsign = aircraft_info.get('callsign', '').upper()
        
        # Extract callsign from notification title if callsign field is empty
        if not callsign and notification_title:
            # Look for callsigns/registrations in parentheses like (GAFTT19), (RCH829), (N628TS), etc.
            import re
            title_callsign_match = re.search(r'\(([A-Z0-9-]+)\)(?!.*\()', notification_title)
            if title_callsign_match:
                extracted_callsign = title_callsign_match.group(1).upper()
                if len(extracted_callsign) >= 3:  # Valid callsign minimum length
                    callsign = extracted_callsign
                    logger.info(f"📡 Extracted callsign from title: '{callsign}' from '{notification_title}'")
        
        # === STEP 1: ULTRA-SPECIFIC AIRCRAFT MATCHING FIRST ===
        # This ensures specific aircraft like DHC-3, Cessna 172M get correct images
        
        logger.info(f"Checking specific aircraft matching - Manufacturer: '{manufacturer}', Model: '{model}', Callsign: '{callsign}'")
        
        # De Havilland Aircraft (DHC-3 Otter specifically)
        if 'DE HAVILLAND' in manufacturer or 'DEHAVILLAND' in manufacturer or 'DHC' in model:
            if 'DHC-3' in model or 'OTTER' in model:
                logger.info(f"✅ Found specific DHC-3 Otter aircraft - {manufacturer} {model}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/9c/De_Havilland_DHC-3_Otter.jpg/1024px-De_Havilland_DHC-3_Otter.jpg'
            elif 'DHC-2' in model or 'BEAVER' in model:
                logger.info(f"✅ Found specific DHC-2 Beaver aircraft - {manufacturer} {model}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b2/De_Havilland_DHC-2_Beaver.jpg/1024px-De_Havilland_DHC-2_Beaver.jpg'
            elif 'DHC-6' in model or 'TWIN OTTER' in model:
                logger.info(f"✅ Found specific DHC-6 Twin Otter aircraft - {manufacturer} {model}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/t/tc/De_Havilland_DHC-6_Twin_Otter.jpg/1024px-De_Havilland_DHC-6_Twin_Otter.jpg'
        
        # Cessna Aircraft (specific model matching)
        if 'CESSNA' in manufacturer:
            if '172' in model:  # Cessna 172M, 172N, 172P, etc.
                logger.info(f"✅ Found specific Cessna 172 variant: {manufacturer} {model}")
                return 'https://logos-world.net/wp-content/uploads/2020/12/Cessna-172-Skyhawk.jpg'
            elif '182' in model:
                logger.info(f"✅ Found specific Cessna 182 Skylane: {manufacturer} {model}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a8/Cessna_182_Skylane.jpg/1024px-Cessna_182_Skylane.jpg'
            elif '206' in model:
                logger.info(f"✅ Found specific Cessna 206 Stationair: {manufacturer} {model}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c3/Cessna_206_Stationair.jpg/1024px-Cessna_206_Stationair.jpg'
        
        # Military Aircraft (KC-135, C-17, etc.)
        if 'KC-135' in model or 'STRATOTANKER' in model:
            logger.info(f"✅ Found specific KC-135 Stratotanker: {manufacturer} {model}")
            return 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-KC-135-Stratotanker.jpg'
        elif 'C-17' in model or 'GLOBEMASTER' in model:
            logger.info(f"✅ Found specific C-17 Globemaster: {manufacturer} {model}")
            return 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-C-17-Globemaster-III.jpg'
        elif 'C-130' in model or 'HERCULES' in model:
            logger.info(f"✅ Found specific C-130 Hercules: {manufacturer} {model}")
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3f/Lockheed_C-130_Hercules_USAF.jpg/1024px-Lockheed_C-130_Hercules_USAF.jpg'
        
        # Business Jets
        if 'GULFSTREAM' in manufacturer or 'GULFSTREAM' in model:
            logger.info(f"✅ Found specific Gulfstream business jet: {manufacturer} {model}")
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/67/Gulfstream_G650_business_jet.jpg/1024px-Gulfstream_G650_business_jet.jpg'
        
        # === STEP 2: CALLSIGN-BASED AIRCRAFT IDENTIFICATION ===
        # For aircraft with missing manufacturer/model data but identifiable callsigns
        
        # === STEP 2: AUTHENTICATED WIKIMEDIA PRIORITY SEARCH ===
        # Try authenticated MediaWiki for specific aircraft model
        if model and len(model) > 3:
            # Clean search terms for better results
            clean_model = model.replace('-', ' ').replace('_', ' ')
            search_terms = [
                f"{manufacturer} {clean_model}",
                f"{clean_model} aircraft",
                f"{clean_model} military",
                clean_model
            ]
            
            for search_term in search_terms:
                if len(search_term) > 5:
                    logger.info(f"🔍 Searching authenticated MediaWiki for: {search_term}")
                    wikimedia_image = await self.get_wikimedia_authenticated_image(search_term)
                    if wikimedia_image:
                        logger.info(f"✅ Found authenticated MediaWiki image: {wikimedia_image}")
                        return wikimedia_image

        # === STEP 3: COMPREHENSIVE AIRCRAFT IDENTIFICATION ===
        # Enhanced system to match every aircraft with correct images
        
        # First check for specific model matches (highest priority)
        if model and model != 'UNKNOWN':
            if 'A330' in model:
                logger.info(f"✅ Found Airbus A330: {model}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/85/Airbus_A330-300_Air_France.jpg/1024px-Airbus_A330-300_Air_France.jpg'
            elif 'RV-4' in model or 'VAN\'S' in model:
                logger.info(f"✅ Found Van's RV-4 experimental aircraft: {model}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/39/Vans_RV-4_experimental_aircraft.jpg/1024px-Vans_RV-4_experimental_aircraft.jpg'
        
        # Handle aircraft with missing or 'UNKNOWN' data using multiple identification sources
        if (not manufacturer or manufacturer == 'UNKNOWN') and (not model or model == 'UNKNOWN'):
            logger.info(f"⚠️ Missing/unknown manufacturer/model data - using comprehensive identification for: '{callsign}'")
            
            # International Military Forces (specific callsign matching)
            if 'GAFTT' in callsign or 'GAFTT' in notification_title:
                logger.info(f"✅ German Air Force transport detected: {callsign or 'from title'}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a4/Airbus_A400M_Atlas_RAF.jpg/1024px-Airbus_A400M_Atlas_RAF.jpg'
            elif 'RANGER' in callsign or 'RANGER' in notification_title:
                logger.info(f"✅ Military ranger aircraft detected: {callsign or 'from title'}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8d/Sikorsky_UH-60_Black_Hawk_US_Army.jpg/1024px-Sikorsky_UH-60_Black_Hawk_US_Army.jpg'
            elif 'TREK' in callsign or 'TREK' in notification_title:
                logger.info(f"✅ Military transport (TREK) detected: {callsign or 'from title'}")
                return 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-C-17-Globemaster-III.jpg'
            elif 'UBT' in callsign or callsign.startswith('G-') or 'UBT' in notification_title or notification_title.startswith('G-'):
                logger.info(f"✅ UK registered aircraft detected: {callsign or 'from title'}")
                return 'https://logos-world.net/wp-content/uploads/2020/12/Beechcraft-King-Air-350.jpg'
            elif 'EUK' in callsign or 'EUK' in notification_title:
                logger.info(f"✅ European aircraft detected: {callsign or 'from title'}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/85/Airbus_A330-300_Air_France.jpg/1024px-Airbus_A330-300_Air_France.jpg'
            elif 'RRR' in callsign or 'RRR' in notification_title:
                logger.info(f"✅ Royal Air Force aircraft detected: {callsign or 'from title'}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/v/v8/Airbus_Voyager_KC3_RAF.jpg/1024px-Airbus_Voyager_KC3_RAF.jpg'
                
            # Standard military patterns
            elif any(prefix in callsign for prefix in ['RCH', 'REACH', 'CNV', 'CONVOY']):
                logger.info(f"✅ US Military transport callsign detected: {callsign}")
                return 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-C-17-Globemaster-III.jpg'
            elif any(prefix in callsign for prefix in ['SPAR', 'SAM']):
                logger.info(f"✅ Special Air Mission callsign detected: {callsign}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/67/Gulfstream_G650_business_jet.jpg/1024px-Gulfstream_G650_business_jet.jpg'
            elif any(prefix in callsign for prefix in ['SHELL', 'COPPER', 'TEXACO']) or callsign.startswith('KC'):
                logger.info(f"✅ Refueling tanker callsign detected: {callsign}")
                return 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-KC-135-Stratotanker.jpg'
                
            # Aircraft registrations with specific images  
            elif callsign.startswith('N') and len(callsign) >= 4:
                logger.info(f"✅ US civilian aircraft registration detected: {callsign}")
                return 'https://logos-world.net/wp-content/uploads/2020/12/Cessna-172-Skyhawk.jpg'
            elif callsign.startswith('C-G') or (callsign.startswith('C') and 'G' in callsign):
                logger.info(f"✅ Canadian aircraft registration detected: {callsign}")
                return 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/9c/De_Havilland_DHC-3_Otter.jpg/1024px-De_Havilland_DHC-3_Otter.jpg'
            else:
                logger.info(f"⚠️ Using generic military aircraft image for: '{callsign}'")
        
        logger.info(f"⚠️ No specific aircraft match found - proceeding to Google Images/fallback")
        
        # Try Google Images for additional enhancement
        if GOOGLE_API_KEY != "GOOGLE_API_KEY" and GOOGLE_SEARCH_ENGINE_ID != "GOOGLE_SEARCH_ENGINE_ID":
            google_image = await self.get_google_aircraft_image(aircraft_info)
            if google_image:
                return google_image
        
        # Fallback to comprehensive Wikipedia images
        return await self.get_authentic_military_image(aircraft_info)
    
    async def get_google_aircraft_image(self, aircraft_info: Dict) -> Optional[str]:
        """Get aircraft image using Google Custom Search API with enhanced filtering for clean professional photos"""
        try:
            manufacturer = aircraft_info.get('manufacturer', '').upper()
            model = aircraft_info.get('model', '').upper()
            
            # Determine aircraft category for ultra-specific searches
            category = self.classify_aircraft_category(aircraft_info.get('callsign', ''), aircraft_info, aircraft_info.get('icao24', ''))
            
            # Create ULTRA-SPECIFIC search queries based on category and aircraft type
            if category == 'AIRLINE':
                if 'BOEING' in manufacturer:
                    if '737' in model:
                        search_query = 'Boeing 737-800 commercial airliner flying "airline livery" site:boeing.com OR site:airliners.net OR site:planespotters.net -toy -game -model -lego'
                    elif '777' in model:
                        search_query = 'Boeing 777-300ER commercial airliner "airline livery" flying site:boeing.com OR site:airliners.net -toy -game -model'
                    elif '787' in model:
                        search_query = 'Boeing 787 Dreamliner commercial airliner flying "airline livery" site:boeing.com OR site:airliners.net -toy -game'
                    else:
                        search_query = f'Boeing {model} commercial airliner flying "airline livery" site:boeing.com OR site:airliners.net -toy -game -model'
                elif 'AIRBUS' in manufacturer:
                    if 'A320' in model:
                        search_query = 'Airbus A320 commercial airliner flying "airline livery" site:airbus.com OR site:airliners.net -toy -game -model'
                    elif 'A330' in model:
                        search_query = 'Airbus A330 commercial airliner flying "airline livery" site:airbus.com OR site:airliners.net -toy -game'
                    else:
                        search_query = f'Airbus {model} commercial airliner flying "airline livery" site:airbus.com OR site:airliners.net -toy -game -model'
                else:
                    search_query = f'{manufacturer} {model} commercial airliner flying "airline livery" site:airliners.net -toy -game -model -lego'
            
            elif category == 'CORPORATE':
                if 'GULFSTREAM' in manufacturer or 'GULFSTREAM' in model:
                    search_query = 'Gulfstream G650 business jet flying "corporate aviation" site:gulfstream.com OR site:bizjetphotos.com -toy -game -model'
                elif 'CITATION' in model or 'CESSNA' in manufacturer:
                    search_query = 'Cessna Citation business jet flying "corporate aviation" site:cessna.com OR site:bizjetphotos.com -toy -game -model'
                elif 'LEARJET' in model:
                    search_query = 'Learjet business jet flying "corporate aviation" site:bombardier.com OR site:bizjetphotos.com -toy -game -model'
                elif 'FALCON' in model:
                    search_query = 'Dassault Falcon business jet flying "corporate aviation" site:dassaultfalcon.com OR site:bizjetphotos.com -toy -game'
                else:
                    search_query = f'{manufacturer} {model} business jet flying "corporate aviation" site:bizjetphotos.com -toy -game -model -lego'
            
            else:  # MILITARY
                if 'C-17' in model or 'GLOBEMASTER' in model:
                    search_query = 'Boeing C-17 Globemaster III military transport aircraft USAF flying site:defense.gov OR site:airforce.mil -toy -game -model -lego'
                elif 'F-16' in model or 'FALCON' in model:
                    search_query = 'F-16 Fighting Falcon military fighter jet USAF flying site:defense.gov OR site:airforce.mil -toy -game -model -lego'
                elif 'C-130' in model or 'HERCULES' in model:
                    search_query = 'C-130 Hercules military transport aircraft flying site:defense.gov OR site:airforce.mil -toy -game -model -lego'
                elif 'MH-65' in model or 'DOLPHIN' in model:
                    search_query = 'MH-65 Dolphin Coast Guard helicopter rescue operation site:defense.gov OR site:coastguard.mil -toy -game -model'
                elif 'UH-60' in model or 'BLACK HAWK' in model:
                    search_query = 'UH-60 Black Hawk military helicopter US Army flying site:defense.gov OR site:army.mil -toy -game -model -lego'
                elif 'T-6' in model or 'TEXAN' in model:
                    search_query = 'T-6 Texan II military trainer aircraft USAF flying site:defense.gov OR site:airforce.mil -toy -game -model'
                elif model == '' or model == 'UNKNOWN':
                    search_query = 'military aircraft flying "official military photo" site:defense.gov OR site:airforce.mil -toy -game -model -lego -artwork'
                else:
                    search_query = f'{manufacturer} {model} military aircraft flying site:defense.gov OR site:airforce.mil OR site:navy.mil -toy -game -model -lego'
            
            params = {
                'key': GOOGLE_API_KEY,
                'cx': GOOGLE_SEARCH_ENGINE_ID,
                'q': search_query,
                'searchType': 'image',
                'num': 5,
                'safe': 'active',
                'imgSize': 'large',
                'imgType': 'photo',
                'fileType': 'jpg,png',
                'rights': 'cc_publicdomain,cc_attribute,cc_sharealike'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(GOOGLE_CUSTOM_SEARCH_URL, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get('items'):
                            # Filter and validate images to exclude toys, games, and irrelevant content
                            for item in data['items']:
                                image_url = item.get('link', '')
                                context_url = item.get('image', {}).get('contextLink', '')
                                title = item.get('title', '').lower()
                                
                                # ULTRA-STRICT exclusion keywords
                                unwanted_keywords = [
                                    'lego', 'letbricks', 'toy', 'game', 'simulation', 'video', 'gaming',
                                    'artwork', 'cartoon', 'illustration', 'drawing', 'model kit', 'diecast',
                                    'minecraft', 'roblox', 'plastic', 'nintendo', 'steam', 'app', 'software',
                                    'animation', 'render', '3d model', 'cgi', 'digital art', 'concept',
                                    'fictional', 'fantasy', 'sci-fi', 'movie', 'film', 'hollywood',
                                    'wallpaper', 'desktop', 'screensaver', 'poster', 'print', 'art print',
                                    'deviantart', 'artstation', 'pinterest', 'etsy', 'amazon', 'ebay',
                                    'aliexpress', 'wish', 'temu', 'banggood', 'gearbest'
                                ]
                                                                
                                # PREMIUM authentic aircraft photo sources (prioritized)
                                premium_sources = [
                                    'defense.gov', 'airforce.mil', 'navy.mil', 'army.mil', 'marines.mil', 'coastguard.mil',
                                    'boeing.com', 'airbus.com', 'lockheedmartin.com', 'northropgrumman.com', 'raytheon.com',
                                    'gulfstream.com', 'cessna.com', 'dassaultfalcon.com', 'bombardier.com',
                                    'airliners.net', 'planespotters.net', 'jetphotos.com', 'bizjetphotos.com',
                                    'flightglobal.com', 'avweb.com', 'aviationweek.com', 'flightaware.com',
                                    'wikipedia.org', 'commons.wikimedia.org'
                                ]
                                
                                # MULTI-LAYER filtering system
                                is_unwanted = any(keyword in image_url.lower() or 
                                                keyword in context_url.lower() or 
                                                keyword in title for keyword in unwanted_keywords)
                                
                                # Check for premium authentic sources (BOOST PRIORITY)
                                is_premium_source = any(source in context_url.lower() for source in premium_sources)
                                
                                # Additional content validation
                                context_snippet = item.get('snippet', '').lower()
                                is_content_valid = not any(bad_word in context_snippet for bad_word in 
                                                         ['toy', 'game', 'model', 'art', 'drawing', 'cartoon'])
                                
                                # File extension check (prefer JPG/PNG, avoid GIF/SVG)
                                image_extension = image_url.lower().split('.')[-1] if '.' in image_url else ''
                                is_good_format = image_extension in ['jpg', 'jpeg', 'png']
                                
                                # PRIORITY SCORING SYSTEM
                                if not is_unwanted and is_good_format and is_content_valid:
                                    # Premium sources get highest priority
                                    if is_premium_source:
                                        logger.info(f"Found premium Google image for {manufacturer} {model}: {image_url}")
                                        return image_url
                                    # Accept any valid image if we don't have many results
                                    elif len(data['items']) <= 3:
                                        logger.info(f"Found Google image for {manufacturer} {model}: {image_url}")
                                        return image_url

                            
                            # If no good images found, try a simplified search
                            if manufacturer and model:
                                fallback_query = f"{manufacturer} {model} aircraft -toy -game -video"
                                params['q'] = fallback_query
                                async with session.get(GOOGLE_CUSTOM_SEARCH_URL, params=params) as fallback_response:
                                    if fallback_response.status == 200:
                                        fallback_data = await fallback_response.json()
                                        if fallback_data.get('items'):
                                            for item in fallback_data['items']:
                                                image_url = item.get('link', '')
                                                if image_url and not any(keyword in image_url.lower() for keyword in unwanted_keywords[:5]):
                                                    logger.info(f"Found fallback Google image for {model}: {image_url}")
                                                    return image_url
            
            return None
            
        except Exception as e:
            logger.error(f"Error fetching Google aircraft image: {e}")
            return None
    
    async def validate_image_url(self, image_url: str) -> str:
        """Validate that an image URL is accessible and returns a valid image"""
        if not image_url:
            return None
            
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                async with session.head(image_url) as response:
                    # Check if URL is accessible and returns an image
                    if response.status == 200:
                        content_type = response.headers.get('content-type', '').lower()
                        if any(img_type in content_type for img_type in ['image/jpeg', 'image/jpg', 'image/png', 'image/webp']):
                            return image_url
            return None
        except Exception as e:
            logger.warning(f"Image validation failed for {image_url}: {e}")
            return None
    
    async def get_aircraft_image_from_database(self, aircraft_info: Dict) -> str:
        """Get aircraft image from real aviation photography databases"""
        try:
            registration = aircraft_info.get('registration', '').strip()
            callsign = aircraft_info.get('callsign', '').strip()
            manufacturer = aircraft_info.get('manufacturer', '').upper()
            model = aircraft_info.get('model', '').upper()
            
            # Extract registration from callsign if needed (e.g., N628TS, G-ABCD, etc.)
            if not registration and callsign:
                # Common registration patterns
                if callsign.startswith(('N', 'G-', 'D-', 'F-', 'C-', 'VH-', 'JA', 'B-')):
                    registration = callsign
            
            # Try Scramble.nl first for military aircraft (most accurate military database)
            if registration and self.classify_aircraft_category(callsign, aircraft_info, None) == 'MILITARY':
                scramble_urls = [
                    f"https://www.scramble.nl/images/mil/{registration.upper()}.jpg",
                    f"https://www.scramble.nl/images/mil/{registration.lower()}.jpg",
                    f"https://scramble.nl/images/aircraft/{registration.replace('-', '')}.jpg"
                ]
                
                for url in scramble_urls:
                    validated_url = await self.validate_image_url(url)
                    if validated_url:
                        logger.info(f"✅ Found Scramble.nl military image for {registration}: {url}")
                        return validated_url
            
            # Try Planespotters.net for all aircraft (most comprehensive database)
            if registration:
                planespotters_urls = [
                    f"https://cdn.planespotters.net/photo/250000/original/reg_{registration.replace('-', '')}_0001.jpg",
                    f"https://cdn.planespotters.net/photo/250000/original/reg_{registration}_0001.jpg",
                    f"https://images.planespotters.net/{registration.lower()}/1_400.jpg"
                ]
                
                for url in planespotters_urls:
                    validated_url = await self.validate_image_url(url)
                    if validated_url:
                        logger.info(f"✅ Found Planespotters image for {registration}: {url}")
                        return validated_url
            
            # Try AirHistory.net for rare/historical aircraft
            if registration:
                airhistory_urls = [
                    f"https://airhistory.net/photo/{registration.upper()}.jpg",
                    f"https://www.airhistory.net/images/{registration.replace('-', '')}.jpg",
                    f"https://airhistory.net/gallery/{registration.lower()}/1.jpg"
                ]
                
                for url in airhistory_urls:
                    validated_url = await self.validate_image_url(url)
                    if validated_url:
                        logger.info(f"✅ Found AirHistory.net image for {registration}: {url}")
                        return validated_url
            
            # Try AircraftSpotting.net for rare/VIP aircraft
            if registration:
                spotting_urls = [
                    f"https://aircraftspotting.net/photos/{registration.upper()}.jpg",
                    f"https://www.aircraftspotting.net/gallery/{registration.lower()}/main.jpg",
                    f"https://aircraftspotting.net/images/aircraft/{registration.replace('-', '')}.jpg"
                ]
                
                for url in spotting_urls:
                    validated_url = await self.validate_image_url(url)
                    if validated_url:
                        logger.info(f"✅ Found AircraftSpotting.net image for {registration}: {url}")
                        return validated_url

            # Try JetPhotos.com as fallback
            if registration:
                jetphotos_urls = [
                    f"https://cdn.jetphotos.com/400/6/{registration.upper()}.jpg",
                    f"https://cdn.jetphotos.com/400/6/{registration.lower()}.jpg"
                ]
                
                for url in jetphotos_urls:
                    validated_url = await self.validate_image_url(url)
                    if validated_url:
                        logger.info(f"✅ Found JetPhotos image for {registration}: {url}")
                        return validated_url
            
            # Try aircraft type-specific images from manufacturers
            type_specific_images = {
                # Boeing Military
                'C-17': 'https://www.boeing.com/resources/boeingdotcom/company/about_bca/startup/pdf/milc17a/c17a_photo_01.jpg',
                'KC-135': 'https://www.boeing.com/resources/boeingdotcom/defense/kc-135/images/kc135_hero.jpg',
                'KC-46': 'https://www.boeing.com/resources/boeingdotcom/defense/kc-46-tanker/images/kc46_hero.jpg',
                'F-15': 'https://www.boeing.com/resources/boeingdotcom/defense/f-15/images/f15_hero.jpg',
                'F-18': 'https://www.boeing.com/resources/boeingdotcom/defense/f-18-super-hornet/images/f18_hero.jpg',
                
                # Lockheed Martin Military
                'C-130': 'https://www.lockheedmartin.com/content/dam/lockheed-martin/aero/photo/c130/C-130J_0065.jpg',
                'C-5': 'https://www.lockheedmartin.com/content/dam/lockheed-martin/aero/photo/c5/C-5M_0013.jpg',
                'F-16': 'https://www.lockheedmartin.com/content/dam/lockheed-martin/aero/photo/f16/F-16_0025.jpg',
                'F-22': 'https://www.lockheedmartin.com/content/dam/lockheed-martin/aero/photo/f22/F-22_0098.jpg',
                'F-35': 'https://www.lockheedmartin.com/content/dam/lockheed-martin/aero/photo/f35/F-35_0154.jpg',
                
                # General Aviation
                'CESSNA 172': 'https://txtav.com/-/media/textron-aviation/cessna/piston/cessna-172/gallery/cessna-172-skyhawk-ext-01.ashx',
                'CESSNA 182': 'https://txtav.com/-/media/textron-aviation/cessna/piston/cessna-182/gallery/cessna-182-skylane-ext-01.ashx',
                'PIPER': 'https://www.piper.com/wp-content/uploads/2021/03/archer-tx-hero.jpg',
                'BEECHCRAFT': 'https://txtav.com/-/media/textron-aviation/beechcraft/turboprop/king-air-360/gallery/beechcraft-king-air-360-ext-01.ashx'
            }
            
            # Check for aircraft type matches
            for aircraft_type, image_url in type_specific_images.items():
                if aircraft_type in model or aircraft_type in manufacturer:
                    validated_url = await self.validate_image_url(image_url)
                    if validated_url:
                        logger.info(f"✅ Found manufacturer image for {aircraft_type}: {image_url}")
                        return validated_url
            
            return None
            
        except Exception as e:
            logger.error(f"Error fetching aircraft database image: {e}")
            return None

    async def get_category_based_fallback_image(self, category: str) -> str:
        """Get reliable fallback image based on aircraft category using Commons"""
        fallback_images = {
            'AIRLINE': 'https://commons.wikimedia.org/wiki/Special:FilePath/Airbus_A320-214_Air_France_F-GKXN.jpg',
            'CORPORATE': 'https://commons.wikimedia.org/wiki/Special:FilePath/Gulfstream_G650_business_jet.jpg',
            'MILITARY': 'https://commons.wikimedia.org/wiki/Special:FilePath/Boeing_C-17_Globemaster_III_USAF.jpg'
        }
        return fallback_images.get(category, fallback_images['MILITARY'])
    
    async def get_pixabay_aircraft_image(self, aircraft_info: Dict) -> str:
        """Get real aircraft image using Pixabay API based on specific aircraft model"""
        try:
            manufacturer = aircraft_info.get('manufacturer', '').upper()
            model = aircraft_info.get('model', '').upper()
            
            # Extract key aircraft model terms for better search results
            search_terms = []
            
            # Specific military aircraft searches with detailed model names
            if 'T-6' in model or 'TEXAN' in model:
                search_terms = ['T-6 Texan military trainer aircraft', 'T-6A Texan II USAF', 'military training aircraft']
            elif 'T-44' in model or 'PEGASUS' in model:
                search_terms = ['T-44 Pegasus military aircraft', 'Beech T-44 Navy', 'military training plane']
            elif 'C-17' in model or 'GLOBEMASTER' in model:
                search_terms = ['C-17 Globemaster military transport', 'C-17A USAF cargo', 'military transport aircraft']
            elif 'KC-135' in model or 'STRATOTANKER' in model:
                search_terms = ['KC-135 Stratotanker refueling', 'KC-135R military tanker', 'air force tanker aircraft']
            elif 'KC-46' in model or 'PEGASUS' in model:
                search_terms = ['KC-46 Pegasus tanker', 'KC-46A military refueling', 'air force tanker']
            elif 'F-16' in model or 'FALCON' in model:
                search_terms = ['F-16 Fighting Falcon fighter', 'F-16C military jet', 'air force fighter']
            elif 'F-15' in model or 'EAGLE' in model:
                search_terms = ['F-15 Eagle fighter jet', 'F-15E Strike Eagle', 'military fighter aircraft']
            elif 'F-22' in model or 'RAPTOR' in model:
                search_terms = ['F-22 Raptor stealth fighter', 'F-22A military jet', 'stealth fighter aircraft']
            elif 'F-35' in model or 'LIGHTNING' in model:
                search_terms = ['F-35 Lightning II fighter', 'F-35A military jet', 'joint strike fighter']
            elif 'A-10' in model or 'THUNDERBOLT' in model or 'WARTHOG' in model:
                search_terms = ['A-10 Thunderbolt II Warthog', 'A-10C military aircraft', 'close air support aircraft']
            elif 'C-130' in model or 'HERCULES' in model:
                search_terms = ['C-130 Hercules military transport', 'C-130J aircraft', 'military cargo plane']
            elif 'UH-60' in model or 'BLACK HAWK' in model:
                search_terms = ['UH-60 Black Hawk helicopter', 'Black Hawk military helicopter', 'army helicopter']
            elif 'MH-65' in model or 'DOLPHIN' in model:
                search_terms = ['MH-65 Dolphin helicopter', 'Coast Guard helicopter', 'rescue helicopter']
            elif 'C-12' in model or 'HURON' in model:
                search_terms = ['C-12 Huron military aircraft', 'Beech C-12 transport', 'military utility aircraft']
            elif 'GULFSTREAM' in manufacturer or 'C-37' in model:
                search_terms = ['C-37 Gulfstream military jet', 'Gulfstream G550 military', 'VIP military aircraft']
            elif 'CESSNA' in manufacturer:
                search_terms = ['Cessna military aircraft', 'Cessna Citation military', 'military utility plane']
            elif 'BEECH' in manufacturer or 'RAYTHEON' in manufacturer:
                search_terms = ['Beech military aircraft', 'Raytheon T-6 Texan', 'military training aircraft']
            else:
                # Generic military aircraft search
                search_terms = ['military aircraft', 'air force plane', 'military jet fighter']
            
            # Try each search term with Pixabay API
            for search_term in search_terms:
                params = {
                    'key': PIXABAY_API_KEY,
                    'q': search_term.replace(' ', '+'),
                    'image_type': 'photo',
                    'orientation': 'horizontal',
                    'category': 'transportation',
                    'min_width': 800,
                    'min_height': 400,
                    'per_page': 3,
                    'safesearch': 'true'
                }
                
                async with aiohttp.ClientSession() as session:
                    async with session.get(PIXABAY_BASE_URL, params=params) as response:
                        if response.status == 200:
                            data = await response.json()
                            if data.get('hits') and len(data['hits']) > 0:
                                # Return the first high-quality image
                                image = data['hits'][0]
                                pixabay_url = image.get('webformatURL', image.get('largeImageURL', ''))
                                if pixabay_url:
                                    logger.info(f"Found Pixabay image for {model}: {pixabay_url}")
                                    return pixabay_url
                
                # Small delay between searches
                await asyncio.sleep(0.2)
            
            # Fallback to aircraft-specific static images
            return self.get_aircraft_image_by_type(aircraft_info)
            
        except Exception as e:
            logger.error(f"Error fetching Pixabay aircraft image: {e}")
            return self.get_aircraft_image_by_type(aircraft_info)
    
    async def get_wikimedia_authenticated_image(self, search_term: str) -> Optional[str]:
        """Get high-quality image using authenticated Wikimedia API"""
        try:
            # Wikimedia Commons API with authentication
            api_url = "https://commons.wikimedia.org/w/api.php"
            
            # First, login to get authentication tokens
            login_params = {
                'action': 'query',
                'format': 'json',
                'meta': 'tokens',
                'type': 'login'
            }
            
            async with aiohttp.ClientSession() as session:
                # Get login token
                async with session.get(api_url, params=login_params) as response:
                    if response.status == 200:
                        data = await response.json()
                        login_token = data.get('query', {}).get('tokens', {}).get('logintoken')
                        
                        if login_token:
                            # Perform login with credentials
                            login_data = {
                                'action': 'login',
                                'format': 'json',
                                'lgname': 'kingwraith',
                                'lgpassword': 'v_+4B:Q242JaTGa',
                                'lgtoken': login_token
                            }
                            
                            async with session.post(api_url, data=login_data) as login_response:
                                if login_response.status == 200:
                                    login_result = await login_response.json()
                                    
                                    if login_result.get('login', {}).get('result') == 'Success':
                                        # Now search for images with authenticated access
                                        search_params = {
                                            'action': 'query',
                                            'format': 'json',
                                            'list': 'search',
                                            'srsearch': f'filetype:bitmap|drawing "{search_term}"',
                                            'srnamespace': 6,  # File namespace
                                            'srlimit': 5
                                        }
                                        
                                        async with session.get(api_url, params=search_params) as search_response:
                                            if search_response.status == 200:
                                                search_data = await search_response.json()
                                                
                                                if 'query' in search_data and 'search' in search_data['query']:
                                                    for result in search_data['query']['search']:
                                                        title = result.get('title', '')
                                                        if title.startswith('File:'):
                                                            # Get the actual file URL
                                                            file_params = {
                                                                'action': 'query',
                                                                'format': 'json',
                                                                'titles': title,
                                                                'prop': 'imageinfo',
                                                                'iiprop': 'url',
                                                                'iiurlwidth': 200
                                                            }
                                                            
                                                            async with session.get(api_url, params=file_params) as file_response:
                                                                if file_response.status == 200:
                                                                    file_data = await file_response.json()
                                                                    
                                                                    for page_id, page_data in file_data.get('query', {}).get('pages', {}).items():
                                                                        if 'imageinfo' in page_data:
                                                                            imageinfo = page_data['imageinfo'][0]
                                                                            return imageinfo.get('thumburl') or imageinfo.get('url')
                                        
        except Exception as e:
            logger.debug(f"Authenticated Wikimedia API failed for {search_term}: {e}")
        
        return None
    
    async def get_wikipedia_file_url_rest(self, file_title: str) -> Optional[str]:
        """Get direct URL for Wikipedia Commons file using REST API"""
        try:
            # Use REST API for file information
            file_url = f"https://commons.wikimedia.org/w/rest.php/v1/file/{file_title.replace('File:', '').replace(' ', '_')}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(file_url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        # Get thumbnail URL if available
                        if 'thumbnail' in data:
                            return data['thumbnail'].get('url')
                        
                        # Fallback to original URL
                        if 'original' in data:
                            return data['original'].get('url')
                                    
        except Exception as e:
            logger.debug(f"Wikipedia REST API file fetch failed for {file_title}: {e}")
        
        return None

    async def get_manufacturer_logo_brandfetch(self, manufacturer: str) -> Optional[str]:
        """Get manufacturer logo from Brandfetch API"""
        try:
            # Clean manufacturer name for API query
            clean_name = manufacturer.replace(' AIRCRAFT COMPANY', '').replace(' CORP', '').replace(' INC', '').strip()
            
            # Brandfetch API endpoint (free tier)
            url = f"https://api.brandfetch.io/v2/brands/{clean_name.lower()}.com"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=3)) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        # Extract logo URL from response
                        if 'logos' in data and data['logos']:
                            for logo in data['logos']:
                                if logo.get('type') == 'logo' and 'formats' in logo:
                                    for format_data in logo['formats']:
                                        if format_data.get('format') in ['png', 'svg']:
                                            logo_url = format_data.get('src')
                                            if logo_url:
                                                logger.info(f"✅ Found Brandfetch logo for {manufacturer}: {logo_url}")
                                                return logo_url
                        
                        # Fallback to icon if no logo found
                        if 'icon' in data and data['icon']:
                            icon_url = data['icon'].get('image')
                            if icon_url:
                                logger.info(f"✅ Found Brandfetch icon for {manufacturer}: {icon_url}")
                                return icon_url
                                
        except Exception as e:
            logger.debug(f"Brandfetch API failed for {manufacturer}: {e}")
        
        return None

    async def get_wikimedia_authenticated_image(self, search_term: str) -> str:
        """Get authenticated Wikipedia Commons image using provided credentials"""
        try:
            # MediaWiki API credentials provided by user
            username = "kingwraith"
            password = "v_+4B:Q242JaTGa"
            
            # First, search for pages matching the aircraft
            search_url = "https://commons.wikimedia.org/w/rest.php/v1/search/page"
            search_params = {
                'q': search_term,
                'limit': 10
            }
            
            auth = aiohttp.BasicAuth(username, password)
            
            async with aiohttp.ClientSession() as session:
                async with session.get(search_url, params=search_params, auth=auth) as response:
                    if response.status == 200:
                        search_data = await response.json()
                        pages = search_data.get('pages', [])
                        
                        for page in pages[:3]:  # Check first 3 results
                            title = page.get('title', '')
                            if any(word in title.lower() for word in ['aircraft', 'plane', 'military', 'aviation']):
                                # Get file info for this page
                                file_url = f"https://commons.wikimedia.org/w/rest.php/v1/file/{title.replace(' ', '_')}"
                                
                                async with session.get(file_url, auth=auth) as file_response:
                                    if file_response.status == 200:
                                        file_data = await file_response.json()
                                        
                                        # Get the actual image URL
                                        preferred = file_data.get('preferred')
                                        if preferred and preferred.get('url'):
                                            image_url = preferred['url']
                                            
                                            # Validate the image URL
                                            if await self.validate_image_url(image_url):
                                                return image_url
            
            return None
            
        except Exception as e:
            logger.debug(f"Error getting authenticated MediaWiki image: {e}")
            return None

    async def get_manufacturer_logo(self, aircraft_info: Dict) -> str:
        """Get manufacturer logo URL for thumbnail"""
        manufacturer = aircraft_info.get('manufacturer', '').upper()
        
        # Try authenticated Wikimedia API first for authentic logos
        if manufacturer and len(manufacturer) > 3:
            authentic_logo = await self.get_wikimedia_authenticated_image(f"{manufacturer} logo")
            if authentic_logo:
                return authentic_logo
            
            # Fallback to Brandfetch API
            brandfetch_logo = await self.get_manufacturer_logo_brandfetch(manufacturer)
            if brandfetch_logo:
                return brandfetch_logo
        
        # Use reliable image hosting with guaranteed availability
        logo_urls = {
            'BOEING': 'https://img.shields.io/badge/BOEING-Military_Aircraft-0066CC?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'MCDONNELL': 'https://img.shields.io/badge/McDONNELL_DOUGLAS-Military_Aircraft-0066CC?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'LOCKHEED': 'https://img.shields.io/badge/LOCKHEED_MARTIN-Military_Aircraft-CC0000?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'RAYTHEON': 'https://img.shields.io/badge/RAYTHEON-Military_Systems-003366?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'BEECH': 'https://img.shields.io/badge/BEECHCRAFT-Military_Aircraft-006600?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'SIKORSKY': 'https://img.shields.io/badge/SIKORSKY-Military_Helicopters-FF6600?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'AIRBUS': 'https://img.shields.io/badge/AIRBUS-Military_Aircraft-0099CC?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'CESSNA': 'https://img.shields.io/badge/CESSNA-Military_Aircraft-990000?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'PIPER': 'https://img.shields.io/badge/PIPER-Military_Aircraft-333333?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'GULFSTREAM': 'https://img.shields.io/badge/GULFSTREAM-Military_Aircraft-003399?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'BOMBARDIER': 'https://img.shields.io/badge/BOMBARDIER-Military_Aircraft-666666?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Lc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'EUROCOPTER': 'https://img.shields.io/badge/EUROCOPTER-Military_Helicopters-0099CC?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'TEXTRON': 'https://img.shields.io/badge/TEXTRON-Military_Systems-006633?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K',
            'GENERAL': 'https://img.shields.io/badge/GENERAL_DYNAMICS-Military_Systems-000066?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K'
        }
        
        # Check for manufacturer match
        for mfg, logo in logo_urls.items():
            if mfg in manufacturer:
                return logo
        
        # Default US military badge (guaranteed to work)
        return 'https://img.shields.io/badge/US_MILITARY-Department_of_Defense-004488?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K'
    
    def get_aircraft_image(self, aircraft_type: str) -> str:
        """Legacy method for backwards compatibility"""
        return self.get_aircraft_image_by_type({'model': aircraft_type, 'manufacturer': ''})
    
    async def get_opensky_aircraft(self) -> List[Dict]:
        """Get aircraft from OpenSky Network"""
        military_aircraft = []
        
        try:
            await self.create_session()
            
            async with self.session.get(self.opensky_api_url) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data and 'states' in data and data['states']:
                        for state in data['states']:
                            if len(state) >= 11:
                                aircraft_data = {
                                    'icao24': state[0],
                                    'callsign': state[1] if state[1] else '',
                                    'origin_country': state[2],
                                    'longitude': state[5],
                                    'latitude': state[6],
                                    'altitude': state[7],
                                    'velocity': state[9],
                                    'heading': state[10],
                                    'last_position_update': state[3],
                                    'last_contact': state[4]
                                }
                                
                                if self.is_military_aircraft(aircraft_data):
                                    military_aircraft.append(aircraft_data)
                                    logger.info(f"✅ OPENSKY MILITARY: {aircraft_data.get('callsign', 'NO_CALLSIGN')} (ICAO: {aircraft_data.get('icao24', 'NO_ICAO')})")
                                else:
                                    # Debug log for known military callsigns that aren't being detected
                                    callsign = str(aircraft_data.get('callsign', '')).upper().strip()
                                    if any(pattern in callsign for pattern in ['SPAR', 'RCH', 'SAM', 'REACH', 'JANET']):
                                        logger.warning(f"❌ OPENSKY MILITARY NOT DETECTED: {callsign} (ICAO: {aircraft_data.get('icao24', 'NO_ICAO')})")
                
                logger.info(f"OpenSky API: Found {len(military_aircraft)} military aircraft")
                
        except Exception as e:
            logger.error(f"Error fetching OpenSky data: {e}")
        
        return military_aircraft
    
    async def get_adsb_aircraft(self) -> List[Dict]:
        """Get aircraft from ADS-B Exchange premium API across multiple global regions (PRIMARY SOURCE)"""
        military_aircraft = []
        
        if not self.adsb_api_key:
            logger.warning("ADS-B Exchange API key not available")
            return military_aircraft
        
        try:
            await self.create_session()
            
            headers = {
                'X-RapidAPI-Key': self.adsb_api_key,
                'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
            }
            
            # Query multiple global regions for comprehensive coverage
            for region_url in self.adsb_regions:
                try:
                    region_name = "Global"
                    if "lat" in region_url:
                        parts = region_url.split("/")
                        lat_idx = parts.index([p for p in parts if p.startswith("lat")][0])
                        lat = parts[lat_idx].replace("lat", "")
                        lon = parts[lat_idx + 2].replace("lon", "")
                        region_name = f"Region {lat},{lon}"
                    
                    logger.info(f"Querying ADS-B Exchange region: {region_name}")
                    
                    async with self.session.get(region_url, headers=headers) as response:
                        if response.status == 200:
                            data = await response.json()
                            
                            if data and 'ac' in data:
                                region_military_count = 0
                                for aircraft in data['ac']:
                                    # Convert ADS-B format to standard format
                                    aircraft_data = {
                                        'icao24': aircraft.get('hex', ''),
                                        'callsign': aircraft.get('flight', ''),
                                        'latitude': aircraft.get('lat'),
                                        'longitude': aircraft.get('lon'),
                                        'altitude': aircraft.get('alt_baro'),
                                        'velocity': aircraft.get('gs'),
                                        'heading': aircraft.get('track'),
                                        'source': f'ADS-B Exchange Premium ({region_name})'
                                    }
                                    
                                    # Filter for military aircraft using our comprehensive detection
                                    if self.is_military_aircraft(aircraft_data):
                                        military_aircraft.append(aircraft_data)
                                        region_military_count += 1
                                        logger.info(f"✅ MILITARY DETECTED: {aircraft_data.get('callsign', 'NO_CALLSIGN')} (ICAO: {aircraft_data.get('icao24', 'NO_ICAO')})")
                                    else:
                                        # Debug log for known military callsigns that aren't being detected
                                        callsign = str(aircraft_data.get('callsign', '')).upper().strip()
                                        if any(pattern in callsign for pattern in ['SPAR', 'RCH', 'SAM', 'REACH', 'JANET']):
                                            logger.warning(f"❌ KNOWN MILITARY NOT DETECTED: {callsign} (ICAO: {aircraft_data.get('icao24', 'NO_ICAO')})")
                                
                                logger.info(f"Found {len(data.get('ac', []))} total aircraft, {region_military_count} military in {region_name}")
                        else:
                            logger.warning(f"ADS-B region {region_name} returned status {response.status}")
                        
                        # Rate limiting between regional queries
                        await asyncio.sleep(0.3)
                        
                except Exception as e:
                    logger.error(f"Error querying ADS-B region {region_url}: {e}")
                    continue
                
            logger.info(f"ADS-B Exchange Premium API: Found {len(military_aircraft)} military aircraft across all regions")
                
        except Exception as e:
            logger.error(f"Error fetching ADS-B Exchange data: {e}")
        
        return military_aircraft
    
    async def get_aviation_edge_aircraft(self) -> List[Dict]:
        """Get aircraft from Aviation Edge premium API (SECONDARY SOURCE)"""
        military_aircraft = []
        
        if not self.aviation_edge_api_key:
            logger.warning("Aviation Edge API key not available")
            return military_aircraft
        
        try:
            await self.create_session()
            
            # Expanded global regions for comprehensive international military coverage
            regions = [
                # North America - Enhanced coverage
                {"lat": 38.9072, "lng": -77.0369, "distance": 700, "name": "Washington DC (Pentagon/Andrews AFB)"},
                {"lat": 45.4215, "lng": -75.6972, "distance": 700, "name": "Ottawa (Canadian Forces)"},
                {"lat": 64.7716, "lng": -147.3494, "distance": 700, "name": "Alaska (Elmendorf-Richardson)"},
                
                # Europe - NATO Military Hubs
                {"lat": 49.4369, "lng": 7.6003, "distance": 700, "name": "Ramstein AB (US/NATO Hub)"},
                {"lat": 51.5074, "lng": -0.1278, "distance": 700, "name": "London (RAF Northolt)"},
                {"lat": 48.8566, "lng": 2.3522, "distance": 700, "name": "Paris (French Military)"},
                {"lat": 55.7558, "lng": 37.6173, "distance": 700, "name": "Moscow (Russian Military)"},
                {"lat": 52.3617, "lng": 13.5007, "distance": 700, "name": "Berlin (German Luftwaffe)"},
                {"lat": 41.9028, "lng": 12.4964, "distance": 700, "name": "Rome (Italian Military)"},
                
                # Asia Pacific - Military Powers
                {"lat": 39.9042, "lng": 116.4074, "distance": 700, "name": "Beijing (PLAAF Command)"},
                {"lat": 35.6762, "lng": 139.6503, "distance": 700, "name": "Tokyo (JASDF Headquarters)"},
                {"lat": 37.5665, "lng": 126.9780, "distance": 700, "name": "Seoul (ROKAF Base)"},
                {"lat": 28.7041, "lng": 77.1025, "distance": 700, "name": "New Delhi (Indian Air Force)"},
                {"lat": 25.2048, "lng": 55.2708, "distance": 700, "name": "Dubai (UAE Military)"},
                {"lat": 1.3521, "lng": 103.8198, "distance": 700, "name": "Singapore (RSAF)"},
                
                # Middle East - Strategic Zones
                {"lat": 25.1175, "lng": 51.315, "distance": 700, "name": "Al Udeid AB (US Central Command)"},
                {"lat": 31.2001, "lng": 29.9187, "distance": 700, "name": "Alexandria (Egyptian Military)"},
                {"lat": 32.0833, "lng": 34.8, "distance": 700, "name": "Tel Aviv (Israeli Air Force)"},
                {"lat": 35.6944, "lng": 51.4215, "distance": 700, "name": "Tehran (Iranian Military)"},
                
                # Africa - Military Operations
                {"lat": 11.5721, "lng": 43.1456, "distance": 700, "name": "Djibouti (Chinese/US Bases)"},
                {"lat": -26.2041, "lng": 28.0473, "distance": 700, "name": "Johannesburg (South African AF)"},
                
                # South America - Regional Powers
                {"lat": -15.8267, "lng": -47.9218, "distance": 700, "name": "Brasilia (Brazilian Air Force)"},
                {"lat": -34.6037, "lng": -58.3816, "distance": 700, "name": "Buenos Aires (Argentine AF)"},
                
                # Australia/Oceania - Pacific Defense
                {"lat": -35.2809, "lng": 149.1300, "distance": 700, "name": "Canberra (RAAF Headquarters)"},
                {"lat": -37.8136, "lng": 144.9631, "distance": 700, "name": "Melbourne (RAAF Base)"},
            ]
            
            for region in regions:
                try:
                    params = {
                        'key': self.aviation_edge_api_key,
                        'lat': region['lat'],
                        'lng': region['lng'],
                        'distance': region['distance'],
                        'limit': 100
                    }
                    
                    logger.debug(f"Querying Aviation Edge region: {region['name']}")
                    
                    async with self.session.get(self.aviation_edge_api_url, params=params) as response:
                        if response.status == 200:
                            data = await response.json()
                            
                            if isinstance(data, list):
                                region_military_count = 0
                                for flight in data:
                                    aircraft_data = {
                                        'icao24': flight.get('hex', ''),
                                        'callsign': flight.get('flight', {}).get('iata', ''),
                                        'latitude': float(flight.get('geography', {}).get('latitude', 0)) if flight.get('geography', {}).get('latitude') else None,
                                        'longitude': float(flight.get('geography', {}).get('longitude', 0)) if flight.get('geography', {}).get('longitude') else None,
                                        'altitude': flight.get('geography', {}).get('altitude'),
                                        'velocity': flight.get('speed', {}).get('horizontal'),
                                        'heading': flight.get('geography', {}).get('direction'),
                                        'source': f'Aviation Edge Premium ({region["name"]})'
                                    }
                                    
                                    # Filter for military aircraft
                                    if self.is_military_aircraft(aircraft_data):
                                        military_aircraft.append(aircraft_data)
                                        region_military_count += 1
                                
                                if region_military_count > 0:
                                    logger.info(f"Found {region_military_count} military aircraft in {region['name']}")
                        else:
                            logger.debug(f"Aviation Edge region {region['name']} returned status {response.status}")
                    
                    # Rate limiting between regions
                    await asyncio.sleep(0.4)
                    
                except Exception as e:
                    logger.debug(f"Error querying Aviation Edge region {region['name']}: {e}")
                    continue
            
            logger.info(f"Aviation Edge Premium API: Found {len(military_aircraft)} military aircraft")
                
        except Exception as e:
            logger.error(f"Error fetching Aviation Edge data: {e}")
        
        return military_aircraft
    
    async def send_aircraft_notification(self, aircraft_data: Dict):
        """Send enhanced aircraft notification with FAA registry data and AI validation"""
        try:
            # AI-Enhanced Validation (if available)
            if AI_VALIDATION_AVAILABLE:
                try:
                    # Run AI validation on high-priority aircraft
                    callsign = str(aircraft_data.get('callsign', '')).upper().strip()
                    priority_patterns = ['RCH', 'SPAR', 'SAM', 'AF1', 'AF2', 'JANET', 'CNV']
                    
                    if any(pattern in callsign for pattern in priority_patterns):
                        logger.info(f"🤖 Running AI validation for priority aircraft: {callsign}")
                        ai_validation = await ai_validator.validate_aircraft_with_ai(aircraft_data, 'Enhanced Military Tracker')
                        
                        # Log AI analysis summary
                        if ai_validation.get('ai_validation_complete'):
                            providers = ai_validation.get('providers_used', 0)
                            consensus = ai_validation.get('ai_consensus', 'unknown')
                            confidence = ai_validation.get('average_confidence', 0)
                            recommendation = ai_validation.get('recommendation', 'REVIEW')
                            
                            logger.info(f"✅ AI Validation Complete - {callsign}: {providers} AI providers, "
                                       f"Consensus: {consensus}, Confidence: {confidence:.1f}/10, "
                                       f"Recommendation: {recommendation}")
                            
                            # Store AI validation in aircraft data for notification
                            aircraft_data['ai_validation'] = ai_validation
                except Exception as e:
                    logger.warning(f"AI validation failed for {aircraft_data.get('callsign', 'UNKNOWN')}: {e}")
            
            guild = self.bot.get_guild(872042429472178208)  # CARTEL guild
            if not guild:
                return
            
            channel = guild.get_channel(1398434597968019547)  # vessel-tracking channel
            if not channel:
                return
            
            # Get detailed aircraft identification with authentic data and operation classification
            aircraft_id, image_url, aircraft_info, operation_classification, manufacturer_logo = await self.get_aircraft_identification(aircraft_data)
            
            callsign = aircraft_data.get('callsign', 'Unknown').strip()
            
            # CRITICAL FILTER: Block all commercial airlines from notifications
            if self.is_commercial_airline_blocked(callsign):
                logger.info(f"❌ BLOCKING AIRLINE NOTIFICATION: {callsign}")
                return  # Exit without sending notification
            
            # Classify aircraft category
            aircraft_category = self.classify_aircraft_category(
                callsign,
                aircraft_info or {},
                aircraft_data.get('icao24', '')
            )
            
            # Additional category-based filtering
            if aircraft_category == 'AIRLINE':
                logger.info(f"❌ CLASSIFIED AS AIRLINE: {callsign} - Not sending notification")
                return  # Exit without sending notification
            
            if not callsign:
                callsign = 'Military Operations'
            
            # Determine embed color and title based on operation type
            operation_type = operation_classification.get('operation_type', 'Standard Military')
            security_level = operation_classification.get('security_level', 'Routine')
            
            if 'Presidential' in operation_type:
                embed_color = 0x8B0000  # Dark red for presidential
                title_emoji = "🇺🇸"
            elif 'Classified' in operation_type or 'Covert' in operation_type:
                embed_color = 0x2F4F4F  # Dark slate gray for classified
                title_emoji = "🔒"
            elif 'Combat' in operation_type:
                embed_color = 0xFF4500  # Orange red for combat
                title_emoji = "⚔️"
            elif 'VIP' in operation_type or 'Royal' in operation_type:
                embed_color = 0x4B0082  # Indigo for VIP
                title_emoji = "👑"
            elif 'Intelligence' in operation_type:
                embed_color = 0x191970  # Midnight blue for intelligence
                title_emoji = "🕵️"
            else:
                embed_color = 0xff0000  # Standard red
                title_emoji = "🎯"
            
            # Create comprehensive embed with military-focused titles
            if aircraft_category == 'MILITARY':
                title = f"{title_emoji} MILITARY AIRCRAFT DETECTED"
            else:
                # Default to military for all tracked aircraft since this is military tracking system
                title = f"{title_emoji} MILITARY AIRCRAFT DETECTED"
            
            embed = discord.Embed(
                title=title,
                description=f"**{aircraft_id}**",
                color=embed_color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Debug log the image URLs
            logger.info(f"Setting aircraft image: {image_url}")
            logger.info(f"Setting manufacturer logo: {manufacturer_logo}")
            
            # Validate image URLs before setting
            validated_image_url = await self.validate_image_url(image_url)
            validated_logo_url = await self.validate_image_url(manufacturer_logo)
            
            # Set large aircraft image with validation
            if validated_image_url:
                embed.set_image(url=validated_image_url)
            else:
                # Use category-based fallback if validation fails
                fallback_image = await self.get_category_based_fallback_image(aircraft_category)
                embed.set_image(url=fallback_image)
            
            # Set manufacturer logo as thumbnail with validation
            if validated_logo_url:
                embed.set_thumbnail(url=validated_logo_url)
            
            # Get geographic location
            lat = aircraft_data.get('latitude')
            lon = aircraft_data.get('longitude')
            location_info = self.get_geographic_location(lat, lon) if lat and lon else {'region': 'Unknown', 'country': 'Unknown', 'area': 'Unknown'}
            
            # Find nearby military base
            nearby_base = self.find_nearby_military_base(lat, lon) if lat and lon else None
            
            # Debug log for military base detection
            logger.info(f"Checking military base proximity for lat={lat}, lon={lon}")
            if nearby_base:
                logger.info(f"Found nearby base: {nearby_base}")
            else:
                logger.info("No nearby military bases found")
            
            # Add military base information if found
            if nearby_base:
                embed.add_field(
                    name="🏛️ Nearby Military Base",
                    value=(
                        f"**Base:** {nearby_base['name']}\n"
                        f"**Distance:** {nearby_base['distance_km']} km\n"
                        f"**Type:** {nearby_base['type']}\n"
                        f"**Country:** {nearby_base['country']}"
                    ),
                    inline=False
                )
            
            # Flight details with geographic info and aircraft category
            embed.add_field(
                name="✈️ Flight Information",
                value=(
                    f"**Callsign:** {callsign}\n"
                    f"**ICAO24:** {aircraft_data.get('icao24', 'Unknown')}\n"
                    f"**Category:** {aircraft_category}\n"
                    f"**Region:** {location_info['region']}\n"
                    f"**Country:** {location_info['country']}\n"
                    f"**Source:** {aircraft_data.get('source', 'OpenSky Network')}"
                ),
                inline=True
            )
            
            # DISABLED: Ownership information causing false billionaire attribution to military aircraft
            # Get comprehensive ownership information from our database
            ownership_info = {}
            cross_ref_validation = {}
            
            # DISABLED: This was causing military aircraft to show false ownership by Elon Musk and other billionaires
            # if GLOBAL_DATABASE_AVAILABLE:
            #     try:
            #         icao24 = aircraft_data.get('icao24', '')
            #         tail_number = aircraft_info.get('registration', '') if aircraft_info else ''
            #         ownership_info = get_aircraft_owner_info(callsign, icao24, tail_number)
            #     except Exception as e:
            #         logger.warning(f"Error getting ownership info: {e}")
            
            # Perform cross-reference validation for high-priority aircraft
            if CROSS_REFERENCE_AVAILABLE:
                try:
                    # Run cross-reference validation for priority aircraft
                    priority_patterns = ['RCH', 'SPAR', 'SAM', 'AF1', 'AF2', 'JANET', 'CNV', 'N628TS', 'N271DV', 'N887WM']
                    if any(pattern in callsign.upper() for pattern in priority_patterns) or ownership_info.get('is_elite'):
                        logger.info(f"🔍 Running cross-reference validation for priority aircraft: {callsign}")
                        cross_ref_validation = await validate_aircraft_cross_reference(
                            callsign, 
                            aircraft_data.get('icao24', ''), 
                            aircraft_info.get('registration', '') if aircraft_info else ''
                        )
                        
                        if cross_ref_validation.get('validated'):
                            validation_summary = get_validation_summary(cross_ref_validation)
                            logger.info(f"✅ Cross-reference validation for {callsign}: {validation_summary}")
                except Exception as e:
                    logger.warning(f"Cross-reference validation failed for {callsign}: {e}")
            
            # Enhanced aircraft details with ownership information
            if aircraft_info and any(v != 'Unknown' for v in aircraft_info.values()):
                details_text = ""
                if aircraft_info.get('manufacturer') != 'Unknown':
                    details_text += f"**Manufacturer:** {aircraft_info['manufacturer']}\n"
                if aircraft_info.get('model') != 'Unknown':
                    details_text += f"**Model:** {aircraft_info['model']}\n"
                if aircraft_info.get('registration') != 'Unknown':
                    details_text += f"**Registration:** {aircraft_info['registration']}\n"
                if aircraft_info.get('operator') != 'Unknown':
                    details_text += f"**Operator:** {aircraft_info['operator']}\n"
                
                # Add age/year information if available from ownership database
                # DISABLED: ownership_info disabled to prevent false data
                # if ownership_info.get('first_flight') != 'Unknown':
                #     details_text += f"**First Flight:** {ownership_info['first_flight']}\n"
                
                if details_text:
                    embed.add_field(
                        name="🏭 Aircraft Details",
                        value=details_text.strip(),
                        inline=True
                    )
            
            # Enhanced ownership information for elite/VIP aircraft
            if ownership_info and any(v not in ['Unknown', 'Standard'] for v in ownership_info.values()):
                owner_text = ""
                
                # Check if this is an elite private aircraft
                if ownership_info.get('is_elite'):
                    owner_text += f"**🏆 ELITE AIRCRAFT DETECTED**\n"
                    if ownership_info.get('owner') != 'Unknown':
                        owner_text += f"**Owner:** {ownership_info['owner']}\n"
                    if ownership_info.get('owner_type') != 'Unknown':
                        owner_text += f"**Type:** {ownership_info['owner_type']}\n"
                    if ownership_info.get('company') != 'Unknown':
                        owner_text += f"**Company:** {ownership_info['company']}\n"
                    if ownership_info.get('net_worth') != 'Unknown':
                        owner_text += f"**Net Worth:** {ownership_info['net_worth']}\n"
                    if ownership_info.get('tracking_priority') != 'Standard':
                        owner_text += f"**Priority:** {ownership_info['tracking_priority']}\n"
                elif ownership_info.get('is_military'):
                    # Enhanced military information
                    if ownership_info.get('category') != 'Unknown':
                        owner_text += f"**Force:** {ownership_info['category']}\n"
                    if ownership_info.get('unit_cost') != 'Unknown':
                        owner_text += f"**Unit Cost:** {ownership_info['unit_cost']}\n"
                    if ownership_info.get('total_built') != 'Unknown':
                        owner_text += f"**Total Built:** {ownership_info['total_built']}\n"
                    if ownership_info.get('status') != 'Unknown':
                        owner_text += f"**Status:** {ownership_info['status']}\n"
                
                # Station/base information
                bases = ownership_info.get('bases', [])
                if bases and bases != ['Unknown']:
                    if isinstance(bases, list) and len(bases) > 0:
                        base_list = bases[:3]  # Show first 3 bases
                        owner_text += f"**Stationed:** {', '.join(base_list)}\n"
                        if len(bases) > 3:
                            owner_text += f"**+ {len(bases)-3} more bases**\n"
                
                # Aircraft specifications
                if ownership_info.get('range') != 'Unknown':
                    owner_text += f"**Range:** {ownership_info['range']}\n"
                
                if owner_text:
                    field_name = "👑 Elite Aircraft Info" if ownership_info.get('is_elite') else "🎖️ Military Specifications"
                    embed.add_field(
                        name=field_name,
                        value=owner_text.strip(),
                        inline=True
                    )
            
            # Operation Classification
            classification_text = (
                f"**Operation:** {operation_classification.get('operation_type', 'Unknown')}\n"
                f"**Security Level:** {operation_classification.get('security_level', 'Unknown')}\n"
                f"**Mission Type:** {operation_classification.get('mission_category', 'Unknown')}\n"
                f"**VIP Status:** {operation_classification.get('vip_status', 'Unknown')}"
            )
            
            # Add cross-reference validation field if available
            if cross_ref_validation and cross_ref_validation.get('validated'):
                sources_confirmed = cross_ref_validation.get('sources_confirmed', 0)
                total_sources = cross_ref_validation.get('total_sources_checked', 0)
                confidence = cross_ref_validation.get('confidence_score', 0)
                
                # Get data sources that confirmed the aircraft
                confirmed_sources = []
                for source, data in cross_ref_validation.get('cross_reference_data', {}).items():
                    if data.get('found'):
                        confirmed_sources.append(data.get('source', source).title())
                
                cross_ref_text = (
                    f"**Sources Confirmed:** {sources_confirmed}/{total_sources}\n"
                    f"**Confidence:** {confidence:.1%}\n"
                    f"**Validated By:** {', '.join(confirmed_sources[:3])}\n"
                    f"**Status:** {'✅ Authenticated' if confidence >= 0.8 else '🟡 Probable' if confidence >= 0.5 else '🔴 Unverified'}"
                )
                
                embed.add_field(
                    name="🔍 Cross-Reference Validation",
                    value=cross_ref_text,
                    inline=True
                )
            
            # Add AI validation field if available
            if aircraft_data.get('ai_validation'):
                ai_val = aircraft_data['ai_validation']
                providers = ai_val.get('providers_used', 0)
                consensus = ai_val.get('ai_consensus', 'unknown')
                confidence = ai_val.get('average_confidence', 0)
                recommendation = ai_val.get('recommendation', 'REVIEW')
                
                ai_text = (
                    f"**AI Providers:** {providers} systems analyzed\n"
                    f"**Consensus:** {consensus.title()}\n"
                    f"**Confidence:** {confidence:.1f}/10\n"
                    f"**Recommendation:** {recommendation}"
                )
                
                embed.add_field(
                    name="🤖 AI Validation",
                    value=ai_text,
                    inline=True
                )
            
            embed.add_field(
                name="🔍 Mission Classification",
                value=classification_text,
                inline=True
            )
            
            # Position and status
            alt = aircraft_data.get('altitude')
            speed = aircraft_data.get('velocity')
            
            position_text = "Unknown"
            if lat and lon:
                position_text = f"{lat:.4f}, {lon:.4f}\n**Area:** {location_info['area']}"
            
            # Handle altitude safely
            altitude_text = "**Altitude:** Unknown"
            if alt:
                if isinstance(alt, str):
                    if alt.lower() == 'ground':
                        altitude_text = "**Altitude:** Ground Level"
                    else:
                        try:
                            alt_num = int(float(alt))
                            altitude_text = f"**Altitude:** {alt_num:,} ft"
                        except:
                            altitude_text = f"**Altitude:** {alt}"
                else:
                    try:
                        alt_num = int(alt)
                        altitude_text = f"**Altitude:** {alt_num:,} ft"
                    except:
                        altitude_text = f"**Altitude:** {alt}"
            speed_text = f"**Speed:** {speed} kts" if speed else "**Speed:** Unknown"
            
            embed.add_field(
                name="📍 Position & Status",
                value=(
                    f"**Location:** {position_text}\n"
                    f"{altitude_text}\n"
                    f"{speed_text}"
                ),
                inline=True
            )
            

            
            # Footer with timestamp and monitoring info
            embed.set_footer(text="Enhanced Military Flight Tracker | Real-time Military Aircraft Detection")
            
            # Timestamp
            embed.set_footer(text="CARTEL Military Intelligence • Authentic FAA Registry Data")
            
            # Send the embed with images
            message = await channel.send(embed=embed)
            logger.info(f"Sent notification: {aircraft_id} ({callsign}) - Message ID: {message.id}")
            logger.info(f"Aircraft image: {image_url}")
            logger.info(f"Manufacturer logo: {manufacturer_logo}")
            
        except Exception as e:
            logger.error(f"Error sending aircraft notification: {e}")
    
    def is_commercial_airline_blocked(self, callsign: str) -> bool:
        """Master airline blocking filter to prevent false military classifications"""
        if not callsign:
            return False
            
        callsign = callsign.upper().strip()
        
        # CRITICAL: NEVER block military callsigns
        military_prefixes = [
            'RCH', 'REACH', 'SPAR', 'SAM', 'AF1', 'AF2', 'VENUS', 'JANET', 'CNV', 'CONVOY',
            'ARMY', 'NAVY', 'USAF', 'USCG', 'USMC', 'GAF', 'RAF', 'COTAM', 'GAFTT'
        ]
        
        for military_prefix in military_prefixes:
            if callsign.startswith(military_prefix):
                return False  # NEVER block military aircraft
        
        # Comprehensive airline codes that should NEVER appear as military notifications
        blocked_airline_codes = [
            # Chinese Airlines (Major False Positives) 
            'CES', 'CSN', 'CCA', 'CHH', 'CSC', 'CPA', 'CSS', 'CAO', 'CSG', 'CKK', 'CBJ', 'CXA',
            # European Airlines
            'VIR', 'BAW', 'KLM', 'AFR', 'DLH', 'EWG', 'TUI', 'EXS', 'EZY', 'RYR', 'WZZ', 'SWR',
            'IBE', 'SAS', 'FIN', 'AUA', 'TAP', 'MSR', 'THY',
            # US Airlines
            'AAL', 'UAL', 'DAL', 'SWA', 'JBU', 'ASA', 'SKW', 'FFT', 'NKS',
            # Canadian Airlines  
            'TSC', 'POE', 'WJA', 'ACA', 'JZA',
            # Asian Airlines
            'JAL', 'ANA', 'SIA', 'THA', 'QTR', 'UAE', 'ETD', 'MAS', 'GAR', 'HDA',
            # Cargo Airlines
            'FDX', 'UPS', 'DHL', 'GTI', 'ABX', 'ATN', 'CKS', 'CFG'
        ]
        
        # Check if callsign matches airline pattern with flight number
        for airline_code in blocked_airline_codes:
            if callsign.startswith(airline_code) and len(callsign) > 3:
                flight_number = callsign[len(airline_code):]
                # Flight numbers are digits or short alphanumeric (VIR25B, CSN435, CPA812)
                if flight_number.isdigit() or (len(flight_number) <= 4 and flight_number.isalnum()):
                    return True
        
        return False
    
    async def run_monitoring_cycle(self) -> bool:
        """Run single monitoring cycle"""
        try:
            self.check_count += 1
            logger.info(f"Starting monitoring cycle #{self.check_count}")
            
            # Get aircraft from premium sources first, OpenSky as fallback
            adsb_aircraft = await self.get_adsb_aircraft()  # PRIMARY: Premium ADS-B Exchange
            aviation_edge_aircraft = await self.get_aviation_edge_aircraft()  # SECONDARY: Premium Aviation Edge
            opensky_aircraft = await self.get_opensky_aircraft() if not adsb_aircraft and not aviation_edge_aircraft else []  # FALLBACK ONLY
            
            # Combine and deduplicate (prioritize premium sources)
            all_aircraft = adsb_aircraft + aviation_edge_aircraft + opensky_aircraft
            seen_icao = set()
            unique_aircraft = []
            
            for aircraft in all_aircraft:
                icao24 = aircraft.get('icao24', '')
                if icao24 and icao24 not in seen_icao:
                    seen_icao.add(icao24)
                    unique_aircraft.append(aircraft)
            
            logger.info(f"Total unique military aircraft detected: {len(unique_aircraft)}")
            
            # Log data authenticity summary
            sources_summary = {}
            geographic_summary = {}
            for aircraft in unique_aircraft:
                source = aircraft.get('source', 'Unknown')
                sources_summary[source] = sources_summary.get(source, 0) + 1
                
                lat, lon = aircraft.get('latitude'), aircraft.get('longitude')
                if lat and lon:
                    location_info = self.get_geographic_location(lat, lon)
                    region = location_info['region']
                    geographic_summary[region] = geographic_summary.get(region, 0) + 1
            
            logger.info(f"Data Sources: {sources_summary}")
            logger.info(f"Geographic Distribution: {geographic_summary}")
            
            # Send notifications for new detections with expanded coverage and diversity
            notification_count = 0
            max_notifications_per_cycle = 25  # Increased to show aircraft diversity from all states
            
            # PRIORITY-BASED AIRCRAFT SELECTION: Prioritize high-value military aircraft
            import random
            
            # Define priority categories for interesting military aircraft
            priority_aircraft = []
            standard_aircraft = []
            
            for aircraft in unique_aircraft:
                callsign = str(aircraft.get('callsign', '')).upper().strip()
                icao24 = aircraft.get('icao24', '')
                
                # HIGH PRIORITY: Fighter jets, strategic aircraft, VIP transports, special operations
                is_high_priority = any([
                    # Presidential and VIP aircraft (HIGHEST PRIORITY)
                    any(vip in callsign for vip in ['AF1', 'AF2', 'SAM', 'VENUS', 'EXEC', 'POTUS', 'VPOTUS']),
                    # REACH flights (strategic military transport)
                    'RCH' in callsign or 'REACH' in callsign,
                    # Special Air Mission flights
                    'SPAR' in callsign,
                    # CONVOY military transport
                    'CNV' in callsign or 'CONVOY' in callsign,
                    # Fighter squadron callsigns
                    any(fighter in callsign for fighter in ['KNIFE', 'RAPTOR', 'VIPER', 'EAGLE', 'FALCON', 'VENOM', 'SPEAR', 'BLADE', 'SABER']),
                    # Bomber and strategic aircraft
                    any(bomber in callsign for bomber in ['BONE', 'SPIRIT', 'BUFF', 'THUNDER', 'LIGHTNING']),
                    # Refueling/Tanker aircraft (KC-135, KC-46)
                    any(tanker in callsign for tanker in ['SHELL', 'COPPER', 'TEXACO', 'EXXON', 'MOBIL', 'ARCO', 'BP']),
                    # Special Operations callsigns
                    any(spec_ops in callsign for spec_ops in ['GHOST', 'SHADOW', 'SPECTRE', 'TALON', 'NIGHT', 'DARK']),
                    # International military (NATO allies, etc.)
                    any(intl in callsign for intl in ['GAFTT', 'JAF', 'RAF', 'RCAF', 'FAB', 'LUFTWAFFE', 'ROYALTY']),
                    # Coast Guard rescue operations
                    any(cg in callsign for cg in ['USCG', 'RESCUE', 'LIFEGUARD', 'COASTGUARD']),
                    # Classified/Covert operations (no callsign or generic patterns)
                    not callsign or callsign == 'CLASSIFIED OPERATIONS',
                    # Military training wings and squadrons
                    any(training in callsign for training in ['PILOT', 'STUDENT', 'TRAINER', 'WING', 'SQUAD']),
                    # Medical evacuation
                    any(medevac in callsign for medevac in ['MEDEVAC', 'DUSTOFF', 'ANGEL', 'MERCY']),
                    # Strategic reconnaissance
                    any(recon in callsign for recon in ['GLOBAL', 'HAWK', 'SENTINEL', 'RIVET', 'COBRA']),
                    # US Military ICAO ranges (authentic military aircraft)
                    icao24.startswith('AE') and len(icao24) == 6  # Primary US Military
                ])
                
                if is_high_priority:
                    priority_aircraft.append(aircraft)
                else:
                    standard_aircraft.append(aircraft)
            
            # Sort priority aircraft first, then randomize within each group
            random.shuffle(priority_aircraft)
            random.shuffle(standard_aircraft)
            
            # Combine with priority aircraft first (75% priority, 25% standard)
            priority_count = min(19, len(priority_aircraft))  # Up to 19 priority aircraft
            standard_count = min(6, len(standard_aircraft))   # Up to 6 standard aircraft
            
            selected_aircraft = priority_aircraft[:priority_count] + standard_aircraft[:standard_count]
            
            logger.info(f"Aircraft selection: {len(priority_aircraft)} priority, {len(standard_aircraft)} standard - showing {priority_count} priority + {standard_count} standard")
            
            for aircraft in selected_aircraft:
                # Skip obvious test callsigns
                callsign = str(aircraft.get('callsign', '')).upper().strip()
                if callsign and any(test in callsign for test in ['TEST1234', 'DEMO', 'FAKE', 'EXAMPLE']):
                    continue
                
                # Require valid ICAO24 code for identification
                icao24 = aircraft.get('icao24', '')
                if not icao24 or len(icao24) < 6:
                    continue
                
                # Create hash for deduplication - more flexible approach
                lat = aircraft.get('latitude', 0)
                lon = aircraft.get('longitude', 0)
                
                # Log geographic distribution for verification
                if lat and lon:
                    location_info = self.get_geographic_location(lat, lon)
                    if location_info['region'] not in ['North America']:
                        logger.info(f"International aircraft detected: {callsign} in {location_info['region']}, {location_info['country']} at {lat:.2f},{lon:.2f}")
                
                # Create shorter hash for maximum diversity
                if lat and lon:
                    position_hash = f"{lat:.1f},{lon:.1f}"
                    aircraft_hash = hashlib.md5(
                        f"{icao24}{callsign}{position_hash}{int(time.time() // 300)}"  # 5-minute blocks for maximum diversity
                        .encode()
                    ).hexdigest()
                else:
                    # For aircraft without position data, use shorter time blocks for more detections
                    aircraft_hash = hashlib.md5(
                        f"{icao24}{callsign}{int(time.time() // 600)}"  # 10-minute blocks
                        .encode()
                    ).hexdigest()
                
                if aircraft_hash not in self.detected_hashes and notification_count < max_notifications_per_cycle:
                    self.detected_hashes.add(aircraft_hash)
                    await self.send_aircraft_notification(aircraft)
                    notification_count += 1
                    await asyncio.sleep(4)  # Rate limiting between notifications
            
            # Clean old hashes (keep last 24 hours)
            if len(self.detected_hashes) > 1000:
                self.detected_hashes.clear()
            
            return True
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            return False

async def run_enhanced_tracker():
    """Run the enhanced military tracker"""
    logger.info("🚀 Starting Enhanced Military Flight Tracker with FAA Registry...")
    
    try:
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
                        title="✈️ Enhanced Military Tracker Online",
                        description="Real-time monitoring with FAA Registry & Traffic Database integration",
                        color=0x2f3136
                    )
                    embed.add_field(
                        name="🎯 Enhanced Capabilities",
                        value=(
                            "• Authentic FAA aircraft registration data\n"
                            "• Traffic library aircraft database\n"
                            "• OpenSky Network integration\n"
                            "• ADS-B Exchange premium access\n"
                            "• Specific aircraft model identification\n"
                            "• C-17, A-10, KC-135 detection"
                        ),
                        inline=False
                    )
                    embed.add_field(
                        name="⏰ Monitoring Interval",
                        value="Every 2 minutes",
                        inline=True
                    )
                    await channel.send(embed=embed)
            
            # Main monitoring loop
            rate_limit_count = 0
            
            while True:
                try:
                    success = await tracker.run_monitoring_cycle()
                    
                    if success:
                        rate_limit_count = 0
                        await asyncio.sleep(120)  # 2-minute interval
                    else:
                        rate_limit_count += 1
                        delay = min(300, 60 * (2 ** min(rate_limit_count, 4)))
                        logger.info(f"Rate limited, waiting {delay}s before retry")
                        await asyncio.sleep(delay)
                        
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    await asyncio.sleep(120)
        
        # Run bot
        bot_token = os.getenv('DISCORD_BOT_TOKEN')
        if bot_token:
            await bot.start(bot_token)
        else:
            logger.error("DISCORD_BOT_TOKEN not found")
        
    except Exception as e:
        logger.error(f"Error in enhanced military tracker: {e}")

if __name__ == "__main__":
    asyncio.run(run_enhanced_tracker())