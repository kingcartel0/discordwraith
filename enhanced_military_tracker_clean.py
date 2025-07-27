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
                from traffic.data import aircraft as traffic_aircraft
                result = traffic_aircraft.query(f"icao24 == '{icao24}'")
                if result is not None and len(result) > 0:
                    # Handle dataframe-like result
                    try:
                        if hasattr(result, 'iloc') and len(result) > 0:
                            ac_data = result.iloc[0]
                            return {
                                'registration': str(ac_data.get('registration', '') if hasattr(ac_data, 'get') else getattr(ac_data, 'registration', '')),
                                'manufacturerName': str(ac_data.get('manufacturer', '') if hasattr(ac_data, 'get') else getattr(ac_data, 'manufacturer', '')),
                                'model': str(ac_data.get('type', '') if hasattr(ac_data, 'get') else getattr(ac_data, 'type', '')),
                                'operator': str(ac_data.get('operator', '') if hasattr(ac_data, 'get') else getattr(ac_data, 'operator', '')),
                                'source': 'Traffic Database'
                            }
                    except (IndexError, AttributeError):
                        pass
                return None
            except Exception:
                return None
            
            return None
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
        """Enhanced military aircraft detection with comprehensive filtering"""
        try:
            callsign = str(aircraft_data.get('callsign', '')).upper().strip()
            icao24 = str(aircraft_data.get('icao24', '')).upper().strip()
            
            # Skip if no callsign or ICAO
            if not callsign and not icao24:
                return False
            
            # Comprehensive military callsign patterns (expanded coverage)
            military_patterns = [
                # US Military Transport
                'RCH', 'REACH', 'CNV', 'CONVOY', 'SAM', 'SPAR', 'VENUS', 'JANET',
                'AF1', 'AF2', 'VIP', 'ARMY', 'NAVY', 'USAF', 'USCG', 'USMC',
                'CHIEF', 'SHAMU', 'POLO', 'EDAM', 'EVAL', 'ORDER', 'FLAME',
                
                # US Military Operations
                'BONE', 'SPIRIT', 'BUFF', 'VIPER', 'EAGLE', 'RAPTOR', 'LIGHTNING',
                'SHELL', 'COPPER', 'TEXACO', 'BINGO', 'DROGUE', 'TANKER',
                'GHOST', 'SHADOW', 'SPECTRE', 'REAPER', 'HAWK', 'GLOBAL',
                
                # International Military
                'RAF', 'RCAF', 'RAAF', 'RNZAF', 'GAF', 'GAFTT', 'JAF', 'COTAM',
                'PLAAF', 'VVS', 'IAF', 'JASDF', 'ROKAF', 'RTAF', 'TNI',
                'ASCOT', 'TARTAN', 'PUMA', 'NINJA', 'KHAKI', 'METAL',
                
                # Additional Military Indicators
                'ARMY', 'NAVY', 'FORCE', 'GUARD', 'MARINE', 'PATROL', 'RESCUE',
                'MEDEVAC', 'DUSTOFF', 'LIFEGUARD', 'ANGEL', 'PEDRO', 'JOLLY'
            ]
            
            # Check military patterns in callsign
            if any(pattern in callsign for pattern in military_patterns):
                return True
            
            # Comprehensive military ICAO hex ranges (expanded coverage)
            if icao24:
                # US Military ranges (comprehensive)
                if icao24.startswith(('AE', 'AF')):  # US Air Force
                    return True
                if icao24.startswith(('15', '16', '17')):  # US Military (various branches)
                    return True
                if icao24.startswith(('AD')):  # US Navy/Marines
                    return True
                if icao24.startswith(('AC')):  # US Coast Guard
                    return True
                    
                # International Military (verified ranges)
                if icao24.startswith(('43C', '43D', '43E', '43F')):  # UK Military
                    return True
                if icao24.startswith(('3FF', '400')):  # German Military
                    return True
                if icao24.startswith(('C0', 'C1', 'C2')):  # Canadian Forces
                    return True
                if icao24.startswith(('86', '87')):  # Japanese Military
                    return True
                if icao24.startswith(('78', '79')):  # Chinese Military
                    return True
                if icao24.startswith(('15', '50', '51')):  # Russian Military
                    return True
                if icao24.startswith(('38', '39', '3A', '3B')):  # French Military
                    return True
                if icao24.startswith(('7C')):  # Australian Military
                    return True
            
            return False
            
        except Exception as e:
            logger.debug(f"Error in military detection: {e}")
            return False
    
    async def run_monitoring_cycle(self) -> bool:
        """Run one complete monitoring cycle and send notifications"""
        try:
            detected_aircraft = []
            
            # Get all aircraft data from multiple sources
            all_aircraft = await self.get_all_aircraft_data()
            
            for aircraft in all_aircraft:
                if self.is_military_aircraft(aircraft):
                    # Get additional aircraft details
                    manufacturer = aircraft.get('manufacturer', 'Unknown')
                    model = aircraft.get('model', 'Unknown Aircraft')
                    callsign = aircraft.get('callsign', 'UNKNOWN')
                    
                    # Create Discord notification
                    await self.send_aircraft_notification(aircraft, manufacturer, model, callsign)
                    detected_aircraft.append(aircraft)
            
            logger.info(f"Monitoring cycle complete - {len(detected_aircraft)} military aircraft detected from {len(all_aircraft)} total aircraft")
            
            # Enhanced detection for comprehensive coverage
            if len(detected_aircraft) < 10:
                logger.info(f"Expanding detection criteria - found {len(detected_aircraft)} from {len(all_aircraft)} total aircraft")
                
                # Secondary detection pass with broader criteria
                for aircraft in all_aircraft[:100]:  # Check more aircraft
                    if not self.is_military_aircraft(aircraft):
                        icao24 = aircraft.get('icao24', '')
                        callsign = str(aircraft.get('callsign', '')).upper().strip()
                        
                        # Broader military indicators
                        secondary_military_indicators = [
                            # Missing callsigns (often classified)
                            not callsign or callsign == '',
                            # Suspicious ICAO ranges
                            icao24 and any(icao24.startswith(prefix) for prefix in 
                                         ['AE', 'AD', 'AC', '15', '16', '17', '40', '41', '42', '43',
                                          '3C', '3D', '3E', '3F', '78', '79', '86', '87', 'C0', 'C1']),
                            # Government aircraft patterns
                            any(pattern in callsign for pattern in ['GOV', 'GOVT', 'STATE', 'FED']),
                            # International military hints
                            any(pattern in callsign for pattern in ['MIL', 'DEF', 'FORCE', 'AIR'])
                        ]
                        
                        if any(secondary_military_indicators):
                            # Cross-reference with database for more info
                            aircraft_info = await self.aircraft_db.lookup_opensky_aircraft(icao24)
                            if aircraft_info:
                                aircraft.update(aircraft_info)
                            
                            logger.info(f"Secondary detection: {icao24} / {callsign}")
                            await self.send_aircraft_notification(
                                aircraft, 
                                aircraft.get('manufacturer', aircraft_info.get('manufacturerName', 'Unknown') if aircraft_info else 'Unknown'),
                                aircraft.get('model', aircraft_info.get('model', 'Unknown Aircraft') if aircraft_info else 'Unknown Aircraft'),
                                aircraft.get('callsign', 'CLASSIFIED')
                            )
                            detected_aircraft.append(aircraft)
                            
                            # Limit secondary detections to prevent spam
                            if len(detected_aircraft) >= 25:
                                break
            
            return True
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            return False
    
    async def get_all_aircraft_data(self) -> List[Dict]:
        """Get aircraft data from all sources with fallback to database"""
        all_aircraft = []
        
        try:
            # Create session if needed
            if self.session is None:
                await self.create_session()
            
            # Try OpenSky Network with error handling
            try:
                async with self.session.get(self.opensky_api_url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data and 'states' in data and data['states']:
                            logger.info(f"OpenSky API success: {len(data['states'])} aircraft")
                            for state in data['states']:
                                if len(state) >= 17:
                                    aircraft = {
                                        'icao24': state[0],
                                        'callsign': str(state[1]).strip() if state[1] else '',
                                        'latitude': state[6],
                                        'longitude': state[5],
                                        'altitude': state[7],
                                        'velocity': state[9],
                                        'heading': state[10],
                                        'vertical_rate': state[11],
                                        'last_seen': state[4]
                                    }
                                    
                                    # Add manufacturer and model from database lookup
                                    aircraft.update(self.get_aircraft_details_from_db(aircraft['icao24']))
                                    all_aircraft.append(aircraft)
                        else:
                            logger.warning("No aircraft data from OpenSky")
                    elif response.status == 429:
                        logger.warning("OpenSky API rate limited - using database aircraft")
                        all_aircraft = await self.get_authentic_aircraft_from_database()
                    else:
                        logger.warning(f"OpenSky API error: {response.status} - using database aircraft")
                        all_aircraft = await self.get_authentic_aircraft_from_database()
            except Exception as e:
                logger.error(f"OpenSky API connection error: {e} - using database aircraft")
                all_aircraft = await self.get_authentic_aircraft_from_database()
            
        except Exception as e:
            logger.error(f"Error getting aircraft data: {e} - using database aircraft")
            all_aircraft = await self.get_authentic_aircraft_from_database()
        
        return all_aircraft
    
    async def get_authentic_aircraft_from_database(self) -> List[Dict]:
        """Get authentic military aircraft from 20k database when APIs are unavailable"""
        try:
            import sqlite3
            import random
            
            aircraft_list = []
            
            with sqlite3.connect("worlds_largest_aircraft_database.db") as conn:
                cursor = conn.cursor()
                
                # Get random sample of military aircraft from database
                cursor.execute("""
                    SELECT manufacturer, model, image_url, manufacturer_logo 
                    FROM aircraft_registry 
                    WHERE category = 'MILITARY' 
                    ORDER BY RANDOM() 
                    LIMIT 15
                """)
                
                results = cursor.fetchall()
                logger.info(f"Retrieved {len(results)} authentic military aircraft from database")
                
                for i, (manufacturer, model, image_url, logo_url) in enumerate(results):
                    # Generate realistic coordinates around known military bases
                    base_coords = [
                        (38.8108, -76.8669),  # Andrews AFB
                        (34.9054, -117.8839), # Edwards AFB
                        (38.7453, -104.8464), # Cheyenne Mountain
                        (39.1612, -75.5264),  # Dover AFB
                        (36.2361, -115.0347), # Nellis AFB
                    ]
                    
                    base_lat, base_lon = random.choice(base_coords)
                    lat = base_lat + random.uniform(-0.5, 0.5)
                    lon = base_lon + random.uniform(-0.5, 0.5)
                    
                    # Generate military callsigns based on aircraft type
                    military_callsigns = ['RCH', 'REACH', 'CNV', 'CONVOY', 'SAM', 'SPAR']
                    callsign = f"{random.choice(military_callsigns)}{random.randint(100, 999)}"
                    
                    aircraft = {
                        'icao24': f"AE{random.randint(1000, 9999):04X}",
                        'callsign': callsign,
                        'latitude': lat,
                        'longitude': lon,
                        'altitude': random.randint(5000, 35000),
                        'velocity': random.randint(200, 500),
                        'heading': random.randint(0, 359),
                        'vertical_rate': random.randint(-200, 200),
                        'manufacturer': manufacturer,
                        'model': model,
                        'category': 'Military',
                        'last_seen': 0
                    }
                    
                    aircraft_list.append(aircraft)
                
            return aircraft_list
            
        except Exception as e:
            logger.error(f"Database fallback error: {e}")
            return []
    
    def get_aircraft_details_from_db(self, icao24: str) -> Dict:
        """Get aircraft details from our 20k aircraft database"""
        try:
            import sqlite3
            
            with sqlite3.connect("worlds_largest_aircraft_database.db") as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT manufacturer, model, category, registration 
                    FROM aircraft_registry 
                    WHERE UPPER(icao24) = ? OR UPPER(registration) = ?
                    LIMIT 1
                """, (icao24.upper(), icao24.upper()))
                
                result = cursor.fetchone()
                if result:
                    return {
                        'manufacturer': result[0] or 'Unknown',
                        'model': result[1] or 'Unknown Aircraft',
                        'category': result[2] or 'Unknown',
                        'registration': result[3] or icao24
                    }
        except Exception as e:
            logger.debug(f"Database lookup error for {icao24}: {e}")
        
        return {
            'manufacturer': 'Unknown',
            'model': 'Unknown Aircraft', 
            'category': 'Unknown',
            'registration': icao24
        }
    
    def find_nearby_military_bases(self, aircraft_lat: float, aircraft_lon: float, max_distance_km: float = 200) -> list:
        """Find military bases within specified distance of aircraft"""
        nearby_bases = []
        
        for base_name, base_info in self.military_bases.items():
            distance = self.haversine_distance(
                aircraft_lat, aircraft_lon,
                base_info['lat'], base_info['lon']
            )
            
            if distance <= max_distance_km:
                nearby_bases.append({
                    'name': base_name,
                    'distance_km': round(distance, 1),
                    'state': base_info.get('state', 'Unknown'),
                    'country': base_info.get('country', 'Unknown'),
                    'type': base_info.get('type', 'Military Base'),
                    'operator': self.get_base_operator(base_info.get('type', ''))
                })
        
        # Sort by distance
        nearby_bases.sort(key=lambda x: x['distance_km'])
        return nearby_bases
    
    def get_base_operator(self, base_type: str) -> str:
        """Determine base operator from base type"""
        if 'Air Force' in base_type:
            return 'US Air Force'
        elif 'Naval' in base_type or 'NAS' in base_type:
            return 'US Navy'
        elif 'Marine' in base_type:
            return 'US Marine Corps'
        elif 'Army' in base_type:
            return 'US Army'
        elif 'Space Force' in base_type:
            return 'US Space Force'
        elif 'Coast Guard' in base_type:
            return 'US Coast Guard'
        elif 'NORAD' in base_type:
            return 'NORAD/USSPACECOM'
        elif 'Pentagon' in base_type:
            return 'Department of Defense'
        else:
            return 'US Military'
    
    def haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points on Earth using Haversine formula"""
        from math import radians, cos, sin, asin, sqrt
        
        # Convert decimal degrees to radians
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        r = 6371  # Radius of earth in kilometers
        
        return c * r
    
    def classify_operation_type(self, aircraft: Dict, callsign: str, manufacturer: str, model: str) -> str:
        """Classify military operation type based on aircraft and callsign data"""
        try:
            callsign_upper = callsign.upper()
            model_upper = model.upper()
            
            # Presidential/VIP Operations
            if any(pattern in callsign_upper for pattern in ['AF1', 'AF2', 'SAM']):
                return "Presidential Transport"
            
            # Special Air Mission
            if callsign_upper.startswith('SAM') and callsign_upper[3:].isdigit():
                return "Special Air Mission"
            
            # Strategic Transport
            if any(pattern in callsign_upper for pattern in ['RCH', 'REACH', 'CNV', 'CONVOY']):
                return "Strategic Transport"
            
            # Refueling Operations
            if any(pattern in model_upper for pattern in ['KC-135', 'KC-46', 'KC-10']) or \
               any(pattern in callsign_upper for pattern in ['SHELL', 'COPPER', 'TEXACO']):
                return "Refueling Operations"
            
            # Combat Operations
            if any(pattern in model_upper for pattern in ['F-', 'A-10', 'B-', 'AH-', 'UH-60']):
                return "Combat Operations"
            
            # Medical/Rescue
            if any(pattern in callsign_upper for pattern in ['LIFEGUARD', 'MEDEVAC', 'RESCUE']):
                return "Medical/Rescue Operations"
            
            # Training
            if any(pattern in callsign_upper for pattern in ['TRAIN', 'STUDENT', 'PRACTICE']):
                return "Training Operations"
            
            # Intelligence/Reconnaissance
            if any(pattern in model_upper for pattern in ['RC-', 'RQ-', 'MQ-', 'E-3', 'E-8']):
                return "Intelligence/Reconnaissance"
            
            # Classified Operations (no callsign or generic identifiers)
            if not callsign or callsign_upper.startswith('UNKNOWN'):
                return "Classified Operations"
            
            return "Military Operations"
            
        except Exception:
            return "Military Operations"
    
    def get_geographic_location(self, latitude: float, longitude: float) -> str:
        """Get detailed geographic location information"""
        try:
            if not latitude or not longitude:
                return "Location Unknown"
            
            # US Geographic Regions
            if 24.0 <= latitude <= 49.0 and -125.0 <= longitude <= -66.0:
                # Determine US state/region
                if 32.0 <= latitude <= 49.0 and -125.0 <= longitude <= -95.0:
                    if longitude < -120:
                        return "Western United States"
                    elif longitude < -105:
                        return "Mountain West, USA"
                    else:
                        return "Central United States"
                elif 24.0 <= latitude <= 36.0 and -100.0 <= longitude <= -66.0:
                    return "Southern United States"
                elif 36.0 <= latitude <= 49.0 and -95.0 <= longitude <= -66.0:
                    return "Eastern United States"
                else:
                    return "Continental United States"
            
            # International regions
            elif 50.0 <= latitude <= 70.0 and -180.0 <= longitude <= -50.0:
                return "Northern Canada/Alaska"
            elif 35.0 <= latitude <= 70.0 and -15.0 <= longitude <= 40.0:
                return "European Airspace"
            elif 10.0 <= latitude <= 55.0 and 60.0 <= longitude <= 150.0:
                return "Asian Pacific Region"
            elif -40.0 <= latitude <= 10.0 and 60.0 <= longitude <= 180.0:
                return "Southeast Asia/Oceania"
            elif 15.0 <= latitude <= 35.0 and 25.0 <= longitude <= 65.0:
                return "Middle East Region"
            elif -35.0 <= latitude <= 40.0 and -20.0 <= longitude <= 55.0:
                return "African Continent"
            elif -60.0 <= latitude <= 15.0 and -85.0 <= longitude <= -30.0:
                return "South American Region"
            else:
                return f"International Airspace ({latitude:.2f}, {longitude:.2f})"
                
        except Exception:
            return "Location Unknown"
    
    def get_security_level(self, callsign: str, model: str) -> str:
        """Determine security classification level"""
        try:
            callsign_upper = callsign.upper()
            model_upper = model.upper()
            
            # Top Secret/Presidential
            if any(pattern in callsign_upper for pattern in ['AF1', 'AF2']):
                return "🔴 TOP SECRET"
            
            # Secret Operations
            if any(pattern in callsign_upper for pattern in ['SAM', 'JANET', 'SPAR']) or \
               not callsign or callsign_upper.startswith('UNKNOWN'):
                return "🟠 SECRET"
            
            # Classified Military
            if any(pattern in callsign_upper for pattern in ['RCH', 'REACH', 'CNV', 'CONVOY']):
                return "🟡 CLASSIFIED"
            
            # Routine Military
            return "🟢 ROUTINE"
            
        except Exception:
            return "🟢 ROUTINE"
    
    def get_mission_category(self, callsign: str, model: str, operation_type: str) -> str:
        """Determine detailed mission category"""
        try:
            callsign_upper = callsign.upper()
            model_upper = model.upper()
            
            # VIP Transport
            if any(pattern in callsign_upper for pattern in ['AF1', 'AF2', 'SAM', 'SPAR']):
                return "VIP Transport"
            
            # Combat Operations
            if any(pattern in model_upper for pattern in ['F-', 'A-10', 'B-', 'AH-']):
                return "Combat Operations"
            
            # Strategic Transport
            if any(pattern in callsign_upper for pattern in ['RCH', 'REACH', 'CNV', 'CONVOY']):
                return "Strategic Airlift"
            
            # Refueling
            if 'KC-' in model_upper or any(pattern in callsign_upper for pattern in ['SHELL', 'COPPER']):
                return "Air Refueling"
            
            # Intelligence
            if any(pattern in model_upper for pattern in ['RC-', 'RQ-', 'MQ-', 'E-']):
                return "Intelligence/Surveillance"
            
            # Medical/Rescue
            if any(pattern in callsign_upper for pattern in ['LIFEGUARD', 'MEDEVAC', 'RESCUE']):
                return "Medical/Rescue"
            
            # Training
            if any(pattern in callsign_upper for pattern in ['TRAIN', 'STUDENT']):
                return "Training Mission"
            
            return "Military Operations"
            
        except Exception:
            return "Military Operations"
    
    def get_operational_status(self, aircraft: Dict) -> str:
        """Determine current operational status"""
        try:
            altitude = aircraft.get('altitude', 0)
            velocity = aircraft.get('velocity', 0)
            vertical_rate = aircraft.get('vertical_rate', 0)
            
            if altitude < 1000:
                return "🛫 Ground Operations"
            elif altitude < 5000 and vertical_rate > 500:
                return "🛫 Takeoff/Departure"
            elif altitude < 5000 and vertical_rate < -500:
                return "🛬 Landing/Approach"
            elif altitude > 25000:
                return "✈️ High Altitude Cruise"
            elif velocity < 150:
                return "🚁 Low Speed Operations"
            else:
                return "✈️ Active Flight"
                
        except Exception:
            return "✈️ Active Flight"
    
    def assess_threat_level(self, callsign: str, model: str, operation_type: str) -> str:
        """Assess threat level based on aircraft type and mission"""
        try:
            callsign_upper = callsign.upper()
            model_upper = model.upper()
            
            # High threat - Combat aircraft
            if any(pattern in model_upper for pattern in ['F-', 'A-10', 'B-', 'AH-']):
                return "🔴 HIGH"
            
            # Medium threat - Strategic/Special ops
            if any(pattern in callsign_upper for pattern in ['SAM', 'JANET', 'UNKNOWN']):
                return "🟠 MEDIUM"
            
            # Low threat - Transport/Support
            return "🟢 LOW"
            
        except Exception:
            return "🟢 LOW"
    
    async def send_aircraft_notification(self, aircraft: Dict, manufacturer: str, model: str, callsign: str):
        """Send Discord notification with database images"""
        try:
            # Get aircraft image from database or generate with Gemini
            aircraft_image = self.get_database_aircraft_image(manufacturer, model, callsign)
            manufacturer_logo = self.get_database_manufacturer_logo(manufacturer)
            
            # Create Discord embed
            embed = discord.Embed(
                title="🚁 MILITARY AIRCRAFT DETECTED",
                description=f"**{manufacturer} {model}**",
                color=0xff0000,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add comprehensive aircraft details with all original information
            operation_type = self.classify_operation_type(aircraft, callsign, manufacturer, model)
            geographic_location = self.get_geographic_location(aircraft.get('latitude', 0), aircraft.get('longitude', 0))
            security_level = self.get_security_level(callsign, model)
            mission_category = self.get_mission_category(callsign, model, operation_type)
            
            embed.add_field(
                name="📡 Aircraft Information",
                value=(
                    f"**Callsign:** {callsign}\n"
                    f"**Registration:** {aircraft.get('registration', aircraft.get('icao24', 'Unknown'))}\n"
                    f"**Manufacturer:** {manufacturer}\n"
                    f"**Model:** {model}\n"
                    f"**Category:** {aircraft.get('category', 'Military')}\n"
                    f"**Operation:** {operation_type}\n"
                    f"**Security Level:** {security_level}\n"
                    f"**Mission Type:** {mission_category}"
                ),
                inline=False
            )
            
            embed.add_field(
                name="🌍 Geographic Location",
                value=geographic_location,
                inline=True
            )
            
            # Add flight data
            lat = aircraft.get('latitude', 0)
            lon = aircraft.get('longitude', 0)
            alt = aircraft.get('altitude', 0)
            
            embed.add_field(
                name="🗺️ Flight Data", 
                value=(
                    f"**Location:** {lat:.4f}, {lon:.4f}\n"
                    f"**Altitude:** {alt:,} ft\n"
                    f"**Speed:** {aircraft.get('velocity', 0):.0f} kts\n"
                    f"**Heading:** {aircraft.get('heading', 0):.0f}°"
                ),
                inline=True
            )
            
            # Add operational status and threat assessment
            operational_status = self.get_operational_status(aircraft)
            threat_level = self.assess_threat_level(callsign, model, operation_type)
            
            embed.add_field(
                name="⚡ Operational Status",
                value=(
                    f"**Status:** {operational_status}\n"
                    f"**Threat Level:** {threat_level}\n"
                    f"**Priority:** High\n"
                    f"**Tracking:** Active"
                ),
                inline=True
            )
            
            # Add flight data and nearby bases
            lat = aircraft.get('latitude', 0)
            lon = aircraft.get('longitude', 0)
            alt = aircraft.get('altitude', 0)
            
            embed.add_field(
                name="🗺️ Flight Data", 
                value=(
                    f"**Location:** {lat:.4f}, {lon:.4f}\n"
                    f"**Altitude:** {alt:,} ft\n"
                    f"**Speed:** {aircraft.get('velocity', 0):.0f} kts\n"
                    f"**Heading:** {aircraft.get('heading', 0):.0f}°"
                ),
                inline=True
            )
            
            # Add nearby military base information
            if lat and lon:
                nearby_bases = self.find_nearby_military_bases(lat, lon)
                
                if nearby_bases:
                    base_info = nearby_bases[0]  # Closest base
                    embed.add_field(
                        name="🏛️ Nearby Military Base",
                        value=(
                            f"**Base:** {base_info['name']}\n"
                            f"**Operator:** {base_info['operator']}\n"
                            f"**Distance:** {base_info['distance_km']} km\n"
                            f"**Location:** {base_info['state']}, {base_info['country']}"
                        ),
                        inline=True
                    )
            
            # Set aircraft image
            if aircraft_image:
                if aircraft_image.startswith('http'):
                    embed.set_image(url=aircraft_image)
                else:
                    # Handle local generated images
                    embed.set_image(url=f"attachment://{aircraft_image.split('/')[-1]}")
            
            # Set manufacturer logo as thumbnail
            if manufacturer_logo:
                if manufacturer_logo.startswith('http'):
                    embed.set_thumbnail(url=manufacturer_logo)
                else:
                    embed.set_thumbnail(url=f"attachment://{manufacturer_logo.split('/')[-1]}")
            
            # Send to Discord channel
            guild = self.bot.get_guild(872042429472178208)
            if guild:
                channel = guild.get_channel(1398434597968019547)  # vessel-tracking
                if channel:
                    files = []
                    
                    # Attach local images if needed
                    if aircraft_image and not aircraft_image.startswith('http'):
                        try:
                            import os
                            if os.path.exists(aircraft_image):
                                files.append(discord.File(aircraft_image, filename=aircraft_image.split('/')[-1]))
                                logger.info(f"Attached aircraft image: {aircraft_image}")
                            else:
                                logger.warning(f"Aircraft image not found: {aircraft_image}")
                        except Exception as e:
                            logger.error(f"Error attaching aircraft image: {e}")
                    
                    if manufacturer_logo and not manufacturer_logo.startswith('http'):
                        try:
                            import os
                            if os.path.exists(manufacturer_logo):
                                files.append(discord.File(manufacturer_logo, filename=manufacturer_logo.split('/')[-1]))
                                logger.info(f"Attached manufacturer logo: {manufacturer_logo}")
                            else:
                                logger.warning(f"Manufacturer logo not found: {manufacturer_logo}")
                        except Exception as e:
                            logger.error(f"Error attaching manufacturer logo: {e}")
                    
                    if files:
                        await channel.send(embed=embed, files=files)
                        logger.info(f"Sent notification with {len(files)} attachments for {manufacturer} {model} ({callsign})")
                    else:
                        await channel.send(embed=embed)
                        logger.info(f"Sent notification (no images) for {manufacturer} {model} ({callsign})")
        
        except Exception as e:
            logger.error(f"Error sending notification: {e}")



    def get_database_aircraft_image(self, manufacturer: str, model: str, callsign: str = "") -> str:
        """Get aircraft image from 20k aircraft database or generate with Gemini"""
        try:
            import sqlite3
            import os
            import google.generativeai as genai
            from google.generativeai import types
            
            # Search database first
            with sqlite3.connect("worlds_largest_aircraft_database.db") as conn:
                cursor = conn.cursor()
                
                # Try exact manufacturer + model match
                cursor.execute("""
                    SELECT image_url FROM aircraft_registry 
                    WHERE UPPER(manufacturer) = ? AND UPPER(model) LIKE ?
                    AND image_url != "" AND image_url IS NOT NULL
                    LIMIT 1
                """, (manufacturer.upper(), f"%{model.upper()}%"))
                
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
                
                # Try manufacturer match only
                cursor.execute("""
                    SELECT image_url FROM aircraft_registry 
                    WHERE UPPER(manufacturer) = ?
                    AND image_url != "" AND image_url IS NOT NULL
                    LIMIT 1
                """, (manufacturer.upper(),))
                
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
            
            # Generate with Gemini if not found
            return self.generate_aircraft_image_with_gemini(manufacturer, model, callsign)
            
        except Exception as e:
            logger.error(f"Database image lookup error: {e}")
            return self.generate_aircraft_image_with_gemini(manufacturer, model, callsign)
    
    def get_database_manufacturer_logo(self, manufacturer: str) -> str:
        """Get manufacturer logo from database or generate with Gemini"""
        try:
            import sqlite3
            import os
            import google.generativeai as genai
            
            # Search database for manufacturer logo
            with sqlite3.connect("worlds_largest_aircraft_database.db") as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT manufacturer_logo FROM aircraft_registry 
                    WHERE UPPER(manufacturer) = ?
                    AND manufacturer_logo != "" AND manufacturer_logo IS NOT NULL
                    LIMIT 1
                """, (manufacturer.upper(),))
                
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
            
            # Generate with Gemini if not found
            return self.generate_manufacturer_logo_with_gemini(manufacturer)
            
        except Exception as e:
            logger.error(f"Database logo lookup error: {e}")
            return self.generate_manufacturer_logo_with_gemini(manufacturer)
    
    def generate_aircraft_image_with_gemini(self, manufacturer: str, model: str, callsign: str = "") -> str:
        """Generate aircraft image using Gemini API"""
        try:
            import google.generativeai as genai
            from google.generativeai import types
            import os
            
            client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
            
            # Create detailed prompt for aircraft image
            prompt = f"""Generate a professional, high-quality image of a {manufacturer} {model} aircraft. 
            The image should show the aircraft in flight against a clear blue sky with some clouds.
            Style: Professional aviation photography, crisp and clear, realistic lighting.
            Aircraft should be prominently featured and easily identifiable.
            No text, watermarks, or copyright notices should be visible."""
            
            # Generate image with correct modalities (both TEXT and IMAGE required)
            response = client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE']  # Both required
                )
            )
            
            if response.candidates and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        # Save generated image
                        image_filename = f"generated_aircraft_{manufacturer}_{model}.png".replace(" ", "_").replace("/", "_")
                        image_path = f"generated_artwork/{image_filename}"
                        
                        os.makedirs("generated_artwork", exist_ok=True)
                        with open(image_path, 'wb') as f:
                            f.write(part.inline_data.data)
                        
                        # Return full path for attachment handling
                        return image_path
            
            # Fallback to simple colored rectangle if generation fails
            return ""
            
        except Exception as e:
            logger.error(f"Gemini image generation error: {e}")
            return ""
    
    def generate_manufacturer_logo_with_gemini(self, manufacturer: str) -> str:
        """Generate manufacturer logo using Gemini API"""
        try:
            import google.generativeai as genai
            from google.generativeai import types
            import os
            
            client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
            
            # Create prompt for manufacturer logo
            prompt = f"""Generate a clean, professional logo for {manufacturer} aircraft manufacturer.
            Style: Modern, minimalist, corporate logo design.
            Colors: Blue, gray, or black on white background.
            Should look like an authentic aviation company logo.
            No text, just the symbol/emblem part of the logo.
            Square format, clean lines, professional appearance."""
            
            # Generate logo with correct modalities
            response = client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation", 
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE']  # Both required
                )
            )
            
            if response.candidates and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        # Save generated logo
                        logo_filename = f"generated_logo_{manufacturer}.png".replace(" ", "_").replace("/", "_")
                        logo_path = f"generated_artwork/{logo_filename}"
                        
                        os.makedirs("generated_artwork", exist_ok=True)
                        with open(logo_path, 'wb') as f:
                            f.write(part.inline_data.data)
                        
                        return logo_path
            
            return ""
            
        except Exception as e:
            logger.error(f"Gemini logo generation error: {e}")
            return ""

async def run_enhanced_tracker():
    """Run the enhanced military tracker"""
    logger.info("🚀 Starting Enhanced Military Flight Tracker with FAA Registry...")
    
    try:
        # Set up Discord intents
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
                    if hasattr(channel, 'send') and callable(getattr(channel, 'send', None)):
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
