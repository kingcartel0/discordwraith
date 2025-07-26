#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
import aiohttp
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
import math

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ComprehensiveMilitaryTracker:
    """Comprehensive military tracker with premium APIs"""
    
    def __init__(self, bot):
        self.bot = bot
        self.aviation_edge_api_key = os.getenv('AVIATION_EDGE_API_KEY')
        self.adsb_api_key = os.getenv('ADSB_EXCHANGE_API_KEY')
        self.session = None
        self.check_count = 0
        
        # Guild configuration
        self.guild_id = 872042429472178208  # CARTEL guild
        self.channel_id = 1398434597968019547  # vessel-tracking channel
        
        # Maritime tracking configuration
        self.marinetraffic_api_key = os.getenv('MARINETRAFFIC_API_KEY')
        self.vesselfinder_api_key = os.getenv('VESSELFINDER_API_KEY')
        
        # Comprehensive military aircraft types (essential for detecting aircraft without callsigns)
        self.military_aircraft_types = {
            # US Military Aircraft with multiple name variants
            'F16', 'F-16', 'FALCON', 'FIGHTING FALCON', 'VIPER',
            'F15', 'F-15', 'EAGLE', 'STRIKE EAGLE',
            'F22', 'F-22', 'RAPTOR',
            'F35', 'F-35', 'LIGHTNING', 'LIGHTNING II',
            'F18', 'F-18', 'HORNET', 'SUPER HORNET',
            'A10', 'A-10', 'THUNDERBOLT', 'WARTHOG',
            'C130', 'C-130', 'HERCULES',
            'C17', 'C-17', 'GLOBEMASTER',
            'KC135', 'KC-135', 'STRATOTANKER',
            'KC46', 'KC-46', 'PEGASUS',
            'KC10', 'KC-10', 'EXTENDER',
            'B1', 'B-1', 'LANCER',
            'B2', 'B-2', 'SPIRIT',
            'B52', 'B-52', 'STRATOFORTRESS',
            'C5', 'C-5', 'GALAXY', 'SUPER GALAXY',
            'MQ9', 'MQ-9', 'REAPER',
            'RQ4', 'RQ-4', 'GLOBAL HAWK',
            'UH60', 'UH-60', 'BLACK HAWK', 'BLACKHAWK',
            'AH64', 'AH-64', 'APACHE',
            'CH47', 'CH-47', 'CHINOOK',
            'V22', 'V-22', 'OSPREY',
            'P8', 'P-8', 'POSEIDON',
            'E3', 'E-3', 'SENTRY', 'AWACS',
            'E2', 'E-2', 'HAWKEYE',
            'E4', 'E-4', 'NIGHTWATCH',
            'RC135', 'RC-135', 'RIVET JOINT',
            'U2', 'U-2', 'DRAGON LADY',
            'EA18', 'EA-18', 'GROWLER',
            'MH60', 'MH-60', 'SEAHAWK', 'JAYHAWK',
            'MH65', 'MH-65', 'DOLPHIN',
            # International Military Aircraft
            'RAFALE', 'MIRAGE', 'EUROFIGHTER', 'TYPHOON', 'TORNADO', 'GRIPEN',
            'SU27', 'SU-27', 'FLANKER',
            'SU30', 'SU-30', 'SU35', 'SU-35',
            'MIG29', 'MIG-29', 'FULCRUM',
            'MIG31', 'MIG-31', 'FOXHOUND',
            'TU95', 'TU-95', 'BEAR',
            'TU160', 'TU-160', 'BLACKJACK',
            'IL76', 'IL-76', 'CANDID',
            'AN124', 'AN-124', 'RUSLAN',
            'J20', 'J-20', 'J10', 'J-10', 'H6', 'H-6'
        }
        
        # Precise military callsign patterns (must be exact matches or specific patterns)
        self.military_callsigns = {
            'RCH', 'CNV', 'REACH', 'EVAL', 'SPAR', 'LION', 'KING', 'DUKE',
            'NAVY', 'MARINE', 'ARMY', 'COAST', 'RESCUE', 'MEDEVAC', 'ANGEL',
            'COPPER', 'MAGIC', 'STEEL', 'VIPER', 'HAWK', 'EAGLE', 'FALCON',
            'JANET', 'CONVOY', 'USAF', 'USCG', 'USMC'
        }
        
        # Special military callsign patterns that need exact matching
        self.special_military_patterns = {
            'SAM': lambda x: x.startswith('SAM') and len(x) >= 4 and x[3:].isdigit(),  # SAM + numbers only
            'AF1': lambda x: x == 'AF1',  # Exact match only
            'AF2': lambda x: x == 'AF2',  # Exact match only
            'ARMY': lambda x: x.startswith('ARMY') and len(x) > 4,
            'NAVY': lambda x: x.startswith('NAVY') and len(x) > 4
        }
        
        # Civilian airline codes to exclude (prevent false positives)
        self.civilian_airline_codes = {
            'AFR', 'AIR FRANCE', 'DLH', 'LUFTHANSA', 'BAW', 'BRITISH AIRWAYS',
            'UAL', 'UNITED', 'AAL', 'AMERICAN', 'DAL', 'DELTA', 'SWA', 'SOUTHWEST',
            'JBU', 'JETBLUE', 'VIR', 'VIRGIN', 'EZY', 'EASYJET', 'RYR', 'RYANAIR'
        }
        
        # Global monitoring areas for worldwide military detection
        self.monitoring_areas = {
            'north_america_east': {'lat': 40.0, 'lon': -74.0, 'radius': 800},
            'north_america_west': {'lat': 37.0, 'lon': -122.0, 'radius': 800},
            'north_america_central': {'lat': 39.0, 'lon': -98.0, 'radius': 800},
            'europe_west': {'lat': 51.0, 'lon': 2.0, 'radius': 600},
            'europe_east': {'lat': 52.0, 'lon': 20.0, 'radius': 600},
            'middle_east': {'lat': 31.0, 'lon': 35.0, 'radius': 700},
            'asia_pacific': {'lat': 35.0, 'lon': 139.0, 'radius': 800},
            'southeast_asia': {'lat': 14.0, 'lon': 121.0, 'radius': 700},
            'australia_oceania': {'lat': -25.0, 'lon': 133.0, 'radius': 800},
            'south_america': {'lat': -15.0, 'lon': -56.0, 'radius': 800},
            'africa': {'lat': 0.0, 'lon': 20.0, 'radius': 800},
            'arctic_region': {'lat': 75.0, 'lon': 0.0, 'radius': 1000}
        }
        
        # Naval vessel types for military identification
        self.military_vessel_types = {
            'DESTROYER', 'FRIGATE', 'CORVETTE', 'CARRIER', 'AIRCRAFT CARRIER',
            'CRUISER', 'BATTLESHIP', 'SUBMARINE', 'PATROL VESSEL', 'GUNBOAT',
            'LANDING CRAFT', 'AMPHIBIOUS', 'MINESWEEPER', 'NAVAL', 'WARSHIP',
            'MILITARY', 'COAST GUARD', 'NAVAL AUXILIARY', 'SUPPLY SHIP',
            'REPLENISHMENT', 'TENDER', 'HOSPITAL SHIP', 'RESEARCH VESSEL'
        }
        
        # Military vessel identification patterns
        self.military_vessel_names = {
            'USS', 'HMS', 'USNS', 'USCGC', 'FGS', 'HDMS', 'HNLMS', 'INS',
            'HMAS', 'HMCS', 'JDS', 'ROK', 'PLA', 'PLAN', 'IRIS', 'TCG'
        }
        
        # Strategic maritime zones for vessel monitoring
        self.maritime_zones = {
            'strait_of_hormuz': {'lat': 26.5667, 'lon': 56.25, 'radius': 100},
            'suez_canal': {'lat': 30.5, 'lon': 32.3, 'radius': 50},
            'strait_of_malacca': {'lat': 4.0, 'lon': 100.0, 'radius': 200},
            'gibraltar_strait': {'lat': 36.1408, 'lon': -5.3536, 'radius': 50},
            'bosphorus_strait': {'lat': 41.1171, 'lon': 29.0362, 'radius': 30},
            'taiwan_strait': {'lat': 24.0, 'lon': 120.0, 'radius': 100},
            'south_china_sea': {'lat': 15.0, 'lon': 115.0, 'radius': 500},
            'persian_gulf': {'lat': 27.0, 'lon': 52.0, 'radius': 400},
            'black_sea': {'lat': 43.0, 'lon': 34.0, 'radius': 300},
            'baltic_sea': {'lat': 56.0, 'lon': 18.0, 'radius': 250},
            'north_sea': {'lat': 56.0, 'lon': 3.0, 'radius': 200},
            'mediterranean': {'lat': 35.0, 'lon': 18.0, 'radius': 400}
        }
    
    async def create_session(self):
        """Create HTTP session with proper timeout"""
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in km using Haversine formula"""
        R = 6371  # Earth's radius in km
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        a = (math.sin(delta_lat / 2) ** 2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) *
             math.sin(delta_lon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    def is_in_area(self, flight: Dict, area_config: Dict) -> bool:
        """Check if flight is within monitoring area"""
        try:
            flight_lat = float(flight.get('geography', {}).get('latitude', 0))
            flight_lon = float(flight.get('geography', {}).get('longitude', 0))
            
            if flight_lat == 0 and flight_lon == 0:
                return False
            
            # Calculate distance from area center
            distance = self.calculate_distance(
                flight_lat, flight_lon,
                area_config['lat'], area_config['lon']
            )
            
            return distance <= area_config['radius']
            
        except (ValueError, TypeError):
            return False
    
    def is_military_flight(self, flight: Dict) -> bool:
        """Determine if flight is military based on multiple criteria"""
        if not flight:
            return False
        
        # Debug logging to see what data we're getting
        logger.debug(f"Checking flight: {flight}")
        
        # Get all relevant identifiers with better error handling
        flight_data = flight.get('flight', {}) or {}
        aircraft_data = flight.get('aircraft', {}) or {}
        airline_data = flight.get('airline', {}) or {}
        
        # Handle different API response formats
        callsign_icao = str(flight_data.get('icaoNumber') or flight_data.get('icao') or '').upper()
        callsign_iata = str(flight_data.get('iataNumber') or flight_data.get('iata') or '').upper()
        aircraft_type = str(aircraft_data.get('iataCode') or aircraft_data.get('iata') or '').upper()
        aircraft_icao = str(aircraft_data.get('icaoCode') or aircraft_data.get('icao') or '').upper()
        registration = str(aircraft_data.get('regNumber') or aircraft_data.get('registration') or '').upper()
        airline_iata = str(airline_data.get('iataCode') or airline_data.get('iata') or '').upper()
        airline_icao = str(airline_data.get('icaoCode') or airline_data.get('icao') or '').upper()
        
        # Also check airline name
        airline_name = str(airline_data.get('name', '')).upper()
        
        # Enhanced military detection - check all identifiers
        all_identifiers = [callsign_icao, callsign_iata, registration, airline_iata, airline_icao, airline_name]
        
        # First, exclude obvious civilian airlines to prevent false positives like AFR226
        for identifier in [callsign_icao, callsign_iata, airline_iata, airline_icao]:
            if identifier:
                # Only exclude if it's an exact match or starts with civilian code + numbers
                for civilian_code in self.civilian_airline_codes:
                    if (identifier == civilian_code or 
                        (identifier.startswith(civilian_code) and len(identifier) > len(civilian_code) and identifier[len(civilian_code):].isdigit())):
                        logger.debug(f"Civilian airline detected: {identifier}")
                        return False
        
        # Check special military patterns first (most precise)
        for identifier in [callsign_icao, callsign_iata]:
            if identifier:
                for pattern_name, pattern_func in self.special_military_patterns.items():
                    if pattern_func(identifier):
                        logger.info(f"Military flight detected by special pattern: {identifier} matches {pattern_name}")
                        return True
        
        # Check standard military callsign patterns (broader matching like before)
        for identifier in all_identifiers:
            if identifier:
                for military_call in self.military_callsigns:
                    if military_call in identifier:
                        logger.info(f"Military flight detected by callsign: {identifier} contains {military_call}")
                        return True
        
        # Check for specific military airline codes
        military_airline_codes = {
            'RCH': 'US Air Force', 'AMC': 'US Air Mobility Command', 'CNV': 'US Convoy',
            'USN': 'US Navy', 'USMC': 'US Marines', 'USCG': 'US Coast Guard',
            'RAF': 'Royal Air Force', 'RRR': 'Royal Air Force', 'RAFAIR': 'Royal Air Force',
            'GAF': 'German Air Force', 'BAF': 'Belgian Air Force', 'FAF': 'French Air Force',
            'FAB': 'Brazilian Air Force', 'CAF': 'Canadian Air Force', 'RCAF': 'Royal Canadian Air Force'
        }
        
        for code in military_airline_codes:
            for identifier in all_identifiers:
                if code in identifier:
                    logger.info(f"Military flight detected by airline code: {identifier} contains {code}")
                    return True
        
        # Check aircraft type for military aircraft (CRITICAL for detecting aircraft without callsigns)
        aircraft_data = flight.get('aircraft', {})
        if aircraft_data:
            aircraft_type = str(aircraft_data.get('iataCode', '')).upper()
            aircraft_icao = str(aircraft_data.get('icaoCode', '')).upper()
            
            # Enhanced military aircraft detection
            for military_type in self.military_aircraft_types:
                if military_type in aircraft_type or military_type in aircraft_icao:
                    logger.info(f"Military flight detected by aircraft type: {aircraft_type} or {aircraft_icao} contains {military_type}")
                    return True
        
        # Additional detection for aircraft without callsigns but from military operators
        if not callsign_icao and not callsign_iata:
            # Check if airline is military/government
            if airline_name and any(mil_term in airline_name for mil_term in ['FORCE', 'MILITARY', 'GOVERNMENT', 'DEFENSE', 'ARMY', 'NAVY', 'AIR WING']):
                logger.info(f"Military flight detected by operator: {airline_name} (no callsign)")
                return True
            
            # Check registration patterns for government/military aircraft without callsigns
            if registration:
                # US military registration patterns
                if any(pattern in registration for pattern in ['AF', 'ARMY', 'NAVY', 'CG', 'USAF']):
                    logger.info(f"Military flight detected by registration pattern: {registration} (no callsign)")
                    return True
        
        # Check registration patterns for military aircraft
        military_reg_patterns = ['USAF', 'USN', 'USMC', 'USCG', 'RAF', 'GAF', 'FAB', 'CAF']
        for pattern in military_reg_patterns:
            if pattern in registration:
                logger.info(f"Military flight detected by registration: {registration} contains {pattern}")
                return True
        
        # Check for VIP flights (not covered by special patterns)
        for identifier in [callsign_icao, callsign_iata]:
            if 'VIP' in identifier:
                logger.info(f"Military VIP flight detected: {identifier}")
                return True
        
        # Also check for common military terms in airline name
        military_terms = ['AIR FORCE', 'NAVY', 'MILITARY', 'GOVERNMENT', 'COAST GUARD']
        for term in military_terms:
            if term in airline_name:
                logger.info(f"Military flight detected by airline name: {airline_name} contains {term}")
                return True
            
        return False
    
    def assess_aircraft_threat(self, flight: Dict) -> str:
        """Assess threat level based on flight characteristics"""
        try:
            altitude = flight.get('geography', {}).get('altitude', 0)
            speed = flight.get('speed', {}).get('horizontal', 0)
            callsign = str(flight.get('flight', {}).get('icaoNumber', '')).upper()
            
            # High threat indicators
            if any(pattern in callsign for pattern in ['SAM', 'JANET', 'CONVOY']):
                return 'HIGH'
            elif altitude > 35000 and speed > 450:
                return 'MEDIUM'
            else:
                return 'LOW'
        except:
            return 'LOW'
    
    def classify_military_aircraft(self, flight: Dict) -> str:
        """Classify military aircraft type"""
        try:
            callsign = str(flight.get('flight', {}).get('icaoNumber', '')).upper()
            aircraft_type = str(flight.get('aircraft', {}).get('iataCode', '')).upper()
            
            # Transport aircraft
            if any(pattern in callsign for pattern in ['REACH', 'CNV', 'CONVOY']):
                return 'Military Transport'
            elif 'SAM' in callsign:
                return 'VIP Transport'
            elif 'JANET' in callsign:
                return 'Classified Operations'
            elif any(fighter in aircraft_type for fighter in ['F16', 'F15', 'F22', 'F35']):
                return 'Fighter Aircraft'
            elif any(bomber in aircraft_type for bomber in ['B1', 'B2', 'B52']):
                return 'Strategic Bomber'
            else:
                return 'Military Aircraft'
        except:
            return 'Military Aircraft'
    
    async def get_aviation_edge_flights(self, area_name: str, area_config: Dict) -> List[Dict]:
        """Get flights from Aviation Edge API worldwide and filter for military"""
        flights = []
        
        try:
            if not self.aviation_edge_api_key:
                logger.warning("Aviation Edge API key not available")
                return flights
            
            await self.create_session()
            
            # Get more flights with multiple requests for global coverage
            for offset in [0, 100, 200]:
                url = "http://aviation-edge.com/v2/public/flights"
                params = {
                    'key': self.aviation_edge_api_key,
                    'limit': 100,
                    'offset': offset
                }
                
                async with self.session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if isinstance(data, list):
                            for flight in data:
                                if flight and isinstance(flight, dict):
                                    # Check if it's a military flight first (more efficient)
                                    is_military = self.is_military_flight(flight)
                                    if is_military:
                                        flight_id = flight.get('flight', {})
                                        if flight_id:
                                            logger.info(f"Military flight found: {flight_id.get('icaoNumber', 'Unknown')}")
                                        else:
                                            logger.info(f"Military flight found: Unknown ID")
                                        # Then check if it's in our monitoring area
                                        if self.is_in_area(flight, area_config):
                                            try:
                                                flight_data = {
                                                    'flight_iata': flight.get('flight', {}).get('iataNumber', 'Unknown'),
                                                    'flight_icao': flight.get('flight', {}).get('icaoNumber', 'Unknown'),
                                                    'callsign': flight.get('flight', {}).get('icaoNumber', 'Unknown'),
                                                    'aircraft_type': flight.get('aircraft', {}).get('iataCode', 'Unknown'),
                                                    'aircraft_icao': flight.get('aircraft', {}).get('icaoCode', 'Unknown'),
                                                    'registration': flight.get('aircraft', {}).get('regNumber', 'Unknown'),
                                                    'airline_iata': flight.get('airline', {}).get('iataCode', 'Unknown'),
                                                    'airline_icao': flight.get('airline', {}).get('icaoCode', 'Unknown'),
                                                    'departure': flight.get('departure', {}).get('iata', 'Unknown'),
                                                    'arrival': flight.get('arrival', {}).get('iata', 'Unknown'),
                                                    'latitude': float(flight.get('geography', {}).get('latitude', 0)),
                                                    'longitude': float(flight.get('geography', {}).get('longitude', 0)),
                                                    'altitude': flight.get('geography', {}).get('altitude', 0),
                                                    'direction': flight.get('geography', {}).get('direction', 0),
                                                    'speed': flight.get('speed', {}).get('horizontal', 0),
                                                    'vertical_speed': flight.get('speed', {}).get('vertical', 0),
                                                    'status': flight.get('status', 'Active'),
                                                    'area': area_name,
                                                    'threat_level': self.assess_aircraft_threat(flight),
                                                    'military_type': self.classify_military_aircraft(flight),
                                                    'source': 'Aviation Edge API (Real Data)',
                                                    'detection_time': datetime.now(timezone.utc)
                                                }
                                                flights.append(flight_data)
                                            except Exception as e:
                                                logger.debug(f"Error processing flight data: {e}")
                    else:
                        logger.warning(f"Aviation Edge API returned status {response.status}")
                        break  # Stop if API is failing
                    
        except Exception as e:
            logger.error(f"Error fetching Aviation Edge data for {area_name}: {e}")
            
        return flights
    
    async def get_adsb_flights(self, area_name: str, area_config: Dict) -> List[Dict]:
        """Get flights from paid ADS-B Exchange RapidAPI"""
        flights = []
        
        try:
            if not self.adsb_api_key:
                logger.warning("ADS-B Exchange API key not available")
                return flights
                
            await self.create_session()
            
            # Use paid RapidAPI ADS-B Exchange endpoint
            url = f"https://adsbexchange-com1.p.rapidapi.com/v2/lat/{area_config['lat']}/lon/{area_config['lon']}/dist/{area_config['radius']}/"
            
            headers = {
                'X-RapidAPI-Key': self.adsb_api_key,
                'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com',
                'User-Agent': 'CARTEL Military Tracker v2.0'
            }
            
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    aircraft_count = len(data.get('aircraft', []))
                    logger.info(f"ADSB API response for {area_name}: {aircraft_count}")
                    
                    if isinstance(data, dict) and 'aircraft' in data:
                        for aircraft in data['aircraft']:
                            if aircraft and isinstance(aircraft, dict):
                                # Check if aircraft is in our monitoring area first
                                lat = float(aircraft.get('lat', 0))
                                lon = float(aircraft.get('lon', 0))
                                
                                if lat != 0 and lon != 0:
                                    distance = self.calculate_distance(
                                        lat, lon, area_config['lat'], area_config['lon']
                                    )
                                    
                                    if distance <= area_config['radius']:
                                        # Check if it's a military aircraft
                                        callsign = str(aircraft.get('flight', '')).strip().upper()
                                        hex_code = str(aircraft.get('hex', '')).upper()
                                        reg = str(aircraft.get('r', '')).upper()
                                        aircraft_type = str(aircraft.get('t', '')).upper()
                                        
                                        # Enhanced military identification
                                        is_military = False
                                        
                                        # Check callsign patterns
                                        if callsign:
                                            for military_call in self.military_callsigns:
                                                if military_call in callsign:
                                                    is_military = True
                                                    break
                                        
                                        # Check aircraft type patterns
                                        if aircraft_type:
                                            for mil_type in self.military_aircraft_types:
                                                if mil_type in aircraft_type:
                                                    is_military = True
                                                    break
                                        
                                        # Check for military registration patterns
                                        military_reg_patterns = ['USAF', 'USN', 'USMC', 'USCG', 'RAF', 'FAB', 'CAF']
                                        if reg:
                                            for pattern in military_reg_patterns:
                                                if pattern in reg:
                                                    is_military = True
                                                    break
                                        
                                        if is_military:
                                            try:
                                                flight_data = {
                                                    'callsign': callsign or f"MILITARY_{hex_code}",
                                                    'hex_code': hex_code,
                                                    'latitude': lat,
                                                    'longitude': lon,
                                                    'altitude': aircraft.get('alt_baro', 0),
                                                    'speed': aircraft.get('gs', 0),
                                                    'track': aircraft.get('track', 0),
                                                    'vertical_rate': aircraft.get('baro_rate', 0),
                                                    'aircraft_type': aircraft_type or 'Unknown',
                                                    'registration': reg or 'Unknown',
                                                    'area': area_name,
                                                    'threat_level': self.assess_aircraft_threat_adsb(aircraft),
                                                    'military_type': self.classify_military_aircraft_adsb(aircraft),
                                                    'source': 'ADS-B Exchange API (Real Data)',
                                                    'detection_time': datetime.now(timezone.utc)
                                                }
                                                flights.append(flight_data)
                                            except Exception as e:
                                                logger.debug(f"Error processing ADS-B aircraft data: {e}")
                    
                elif response.status == 402:
                    logger.warning(f"ADS-B Exchange requires paid subscription")
                else:
                    logger.warning(f"ADS-B Exchange API returned status {response.status}")
                    
        except Exception as e:
            logger.error(f"Error fetching ADS-B data for {area_name}: {e}")
            
        return flights
    
    def assess_aircraft_threat_adsb(self, aircraft: Dict) -> str:
        """Assess threat level for ADS-B aircraft"""
        altitude = aircraft.get('alt_baro', 0)
        speed = aircraft.get('gs', 0)
        callsign = str(aircraft.get('flight', '')).upper()
        
        # High threat indicators
        if any(pattern in callsign for pattern in ['SAM', 'JANET', 'CONVOY']):
            return 'HIGH'
        elif altitude > 35000 and speed > 450:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def classify_military_aircraft_adsb(self, aircraft: Dict) -> str:
        """Classify military aircraft type from ADS-B data"""
        callsign = str(aircraft.get('flight', '')).upper()
        aircraft_type = str(aircraft.get('t', '')).upper()
        
        # Transport aircraft
        if any(pattern in callsign for pattern in ['REACH', 'CNV', 'CONVOY']):
            return 'Military Transport'
        elif 'SAM' in callsign:
            return 'VIP Transport'
        elif 'JANET' in callsign:
            return 'Classified Operations'
        elif any(fighter in aircraft_type for fighter in ['F16', 'F15', 'F22', 'F35']):
            return 'Fighter Aircraft'
        elif any(bomber in aircraft_type for bomber in ['B1', 'B2', 'B52']):
            return 'Strategic Bomber'
        else:
            return 'Military Aircraft'
    
    async def get_marine_traffic_vessels(self, zone_name: str, zone_config: Dict) -> List[Dict]:
        """Get vessels from MarineTraffic API"""
        vessels = []
        
        try:
            if not self.marinetraffic_api_key:
                logger.warning("MarineTraffic API key not available")
                return vessels
            
            await self.create_session()
            
            # MarineTraffic API endpoint for vessel positions
            url = "https://services.marinetraffic.com/api/exportvessels/v:8"
            params = {
                'key': self.marinetraffic_api_key,
                'protocol': 'jsono',
                'minlat': zone_config['lat'] - (zone_config['radius'] / 111),
                'maxlat': zone_config['lat'] + (zone_config['radius'] / 111),
                'minlon': zone_config['lon'] - (zone_config['radius'] / (111 * math.cos(math.radians(zone_config['lat'])))),
                'maxlon': zone_config['lon'] + (zone_config['radius'] / (111 * math.cos(math.radians(zone_config['lat']))))
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if isinstance(data, list):
                        for vessel in data:
                            if self.is_military_vessel(vessel):
                                vessel_data = {
                                    'vessel_name': vessel.get('SHIPNAME', 'Unknown'),
                                    'mmsi': vessel.get('MMSI', 'Unknown'),
                                    'imo': vessel.get('IMO', 'Unknown'),
                                    'vessel_type': vessel.get('TYPE_NAME', 'Unknown'),
                                    'flag': vessel.get('FLAG', 'Unknown'),
                                    'latitude': float(vessel.get('LAT', 0)),
                                    'longitude': float(vessel.get('LON', 0)),
                                    'speed': vessel.get('SPEED', 0),
                                    'course': vessel.get('COURSE', 0),
                                    'heading': vessel.get('HEADING', 0),
                                    'length': vessel.get('LENGTH', 0),
                                    'width': vessel.get('WIDTH', 0),
                                    'zone': zone_name,
                                    'threat_level': self.assess_vessel_threat(vessel),
                                    'vessel_class': self.classify_military_vessel(vessel),
                                    'source': 'MarineTraffic API (Real Data)',
                                    'detection_time': datetime.now(timezone.utc)
                                }
                                vessels.append(vessel_data)
                    
                    logger.info(f"MarineTraffic API response for {zone_name}: {len(vessels)} military vessels")
                    
                else:
                    logger.warning(f"MarineTraffic API returned status {response.status}")
                    
        except Exception as e:
            logger.error(f"Error fetching MarineTraffic data for {zone_name}: {e}")
            
        return vessels
    
    async def get_free_maritime_data(self, zone_name: str, zone_config: Dict) -> List[Dict]:
        """Get vessels from free AIS data sources as fallback"""
        vessels = []
        
        try:
            await self.create_session()
            
            # Try AISHub free API (requires registration but has free tier)
            lat_min = zone_config['lat'] - (zone_config['radius'] / 111)
            lat_max = zone_config['lat'] + (zone_config['radius'] / 111)
            lon_min = zone_config['lon'] - (zone_config['radius'] / (111 * math.cos(math.radians(zone_config['lat']))))
            lon_max = zone_config['lon'] + (zone_config['radius'] / (111 * math.cos(math.radians(zone_config['lat']))))
            
            # Try MyShipTracking free endpoint
            url = "https://www.myshiptracking.com/requests/vesselsonmap.php"
            params = {
                'type': 'json',
                'minlat': lat_min,
                'maxlat': lat_max,
                'minlon': lon_min,
                'maxlon': lon_max
            }
            
            headers = {
                'User-Agent': 'CARTEL Maritime Tracker v1.0',
                'Referer': 'https://www.myshiptracking.com/'
            }
            
            async with self.session.get(url, params=params, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if isinstance(data, list):
                        for vessel in data:
                            if self.is_military_vessel_free(vessel):
                                vessel_data = {
                                    'vessel_name': vessel.get('shipname', 'Unknown'),
                                    'mmsi': vessel.get('mmsi', 'Unknown'),
                                    'imo': vessel.get('imo', 'Unknown'),
                                    'vessel_type': vessel.get('ship_type', 'Unknown'),
                                    'flag': vessel.get('flag', 'Unknown'),
                                    'latitude': float(vessel.get('lat', 0)),
                                    'longitude': float(vessel.get('lon', 0)),
                                    'speed': vessel.get('speed', 0),
                                    'course': vessel.get('course', 0),
                                    'heading': vessel.get('heading', 0),
                                    'length': vessel.get('length', 0),
                                    'width': vessel.get('width', 0),
                                    'zone': zone_name,
                                    'threat_level': self.assess_vessel_threat_free(vessel),
                                    'vessel_class': self.classify_military_vessel_free(vessel),
                                    'source': 'Free AIS Data (Real Data)',
                                    'detection_time': datetime.now(timezone.utc)
                                }
                                vessels.append(vessel_data)
                    
                    logger.info(f"Free maritime API response for {zone_name}: {len(vessels)} military vessels")
                    
                else:
                    logger.debug(f"Free maritime API returned status {response.status}")
                    
        except Exception as e:
            logger.debug(f"Error fetching free maritime data for {zone_name}: {e}")
            
        return vessels
    
    def is_military_vessel_free(self, vessel: Dict) -> bool:
        """Check if vessel is military using free API data format"""
        if not vessel:
            return False
        
        vessel_name = str(vessel.get('shipname', '')).upper()
        vessel_type = str(vessel.get('ship_type', '')).upper()
        
        # Check vessel name prefixes
        for military_prefix in self.military_vessel_names:
            if vessel_name.startswith(military_prefix):
                return True
        
        # Check vessel type
        for military_type in self.military_vessel_types:
            if military_type in vessel_type:
                return True
        
        return False
    
    def assess_vessel_threat_free(self, vessel: Dict) -> str:
        """Assess threat for free API vessels"""
        vessel_type = str(vessel.get('ship_type', '')).upper()
        speed = vessel.get('speed', 0)
        
        if any(threat_type in vessel_type for threat_type in ['DESTROYER', 'CRUISER', 'CARRIER']):
            return 'HIGH'
        elif any(threat_type in vessel_type for threat_type in ['FRIGATE', 'CORVETTE', 'PATROL']):
            return 'MEDIUM'
        elif speed > 20:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def classify_military_vessel_free(self, vessel: Dict) -> str:
        """Classify military vessel from free API"""
        vessel_name = str(vessel.get('shipname', '')).upper()
        vessel_type = str(vessel.get('ship_type', '')).upper()
        
        if 'CARRIER' in vessel_type or 'CARRIER' in vessel_name:
            return 'Aircraft Carrier'
        elif 'DESTROYER' in vessel_type:
            return 'Destroyer'
        elif 'FRIGATE' in vessel_type:
            return 'Frigate'
        elif 'PATROL' in vessel_type:
            return 'Patrol Vessel'
        else:
            return 'Military Vessel'
    
    def is_military_vessel(self, vessel: Dict) -> bool:
        """Determine if vessel is military based on multiple criteria"""
        if not vessel:
            return False
        
        vessel_name = str(vessel.get('SHIPNAME', '')).upper()
        vessel_type = str(vessel.get('TYPE_NAME', '')).upper()
        flag = str(vessel.get('FLAG', '')).upper()
        
        # Check vessel name prefixes
        for military_prefix in self.military_vessel_names:
            if vessel_name.startswith(military_prefix):
                return True
        
        # Check vessel type
        for military_type in self.military_vessel_types:
            if military_type in vessel_type:
                return True
        
        # Check for specific military vessel keywords
        military_keywords = ['NAVY', 'NAVAL', 'MILITARY', 'COAST GUARD', 'WARSHIP', 'PATROL']
        for keyword in military_keywords:
            if keyword in vessel_name or keyword in vessel_type:
                return True
        
        return False
    
    def assess_vessel_threat(self, vessel: Dict) -> str:
        """Assess threat level for naval vessels"""
        vessel_name = str(vessel.get('SHIPNAME', '')).upper()
        vessel_type = str(vessel.get('TYPE_NAME', '')).upper()
        speed = vessel.get('SPEED', 0)
        
        # High threat indicators
        if any(threat_type in vessel_type for threat_type in ['DESTROYER', 'CRUISER', 'CARRIER', 'SUBMARINE']):
            return 'HIGH'
        elif any(threat_type in vessel_type for threat_type in ['FRIGATE', 'CORVETTE', 'PATROL']):
            return 'MEDIUM'
        elif speed > 20:  # High speed vessels
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def classify_military_vessel(self, vessel: Dict) -> str:
        """Classify military vessel type"""
        vessel_name = str(vessel.get('SHIPNAME', '')).upper()
        vessel_type = str(vessel.get('TYPE_NAME', '')).upper()
        
        if 'CARRIER' in vessel_type or 'CARRIER' in vessel_name:
            return 'Aircraft Carrier'
        elif 'DESTROYER' in vessel_type:
            return 'Destroyer'
        elif 'CRUISER' in vessel_type:
            return 'Cruiser'
        elif 'FRIGATE' in vessel_type:
            return 'Frigate'
        elif 'CORVETTE' in vessel_type:
            return 'Corvette'
        elif 'SUBMARINE' in vessel_type:
            return 'Submarine'
        elif 'PATROL' in vessel_type:
            return 'Patrol Vessel'
        elif 'COAST GUARD' in vessel_type or 'USCGC' in vessel_name:
            return 'Coast Guard Vessel'
        else:
            return 'Military Vessel'
    
    async def send_vessel_notification(self, vessel: Dict):
        """Send vessel notification to Discord"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return
            
            channel = guild.get_channel(self.channel_id)
            if not channel:
                return
            
            threat_level = vessel.get('threat_level', 'LOW')
            
            # Color based on threat level
            color_map = {'HIGH': 0xff0000, 'MEDIUM': 0xff8c00, 'LOW': 0x0099ff}
            color = color_map.get(threat_level, 0x0099ff)
            
            # Create comprehensive embed
            embed = discord.Embed(
                title=f"⚓ MILITARY VESSEL DETECTED",
                description=f"**{vessel.get('vessel_class', 'Military Vessel')}** - {threat_level} THREAT",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Vessel identification
            embed.add_field(
                name="🚢 Vessel Identification",
                value=(
                    f"**Name:** {vessel.get('vessel_name', 'Unknown')}\n"
                    f"**Type:** {vessel.get('vessel_type', 'Unknown')}\n"
                    f"**Flag:** {vessel.get('flag', 'Unknown')}\n"
                    f"**MMSI:** {vessel.get('mmsi', 'Unknown')}"
                ),
                inline=True
            )
            
            # Position and status
            embed.add_field(
                name="📍 Position & Status",
                value=(
                    f"**Zone:** {vessel.get('zone', 'Unknown')}\n"
                    f"**Speed:** {vessel.get('speed', 0)} knots\n"
                    f"**Course:** {vessel.get('course', 0)}°\n"
                    f"**Length:** {vessel.get('length', 0)}m"
                ),
                inline=True
            )
            
            # Source information
            embed.add_field(
                name="📡 Source",
                value=f"**API:** {vessel.get('source', 'Unknown')}\n**Time:** <t:{int(vessel.get('detection_time', datetime.now()).timestamp())}:R>",
                inline=False
            )
            
            embed.set_footer(text="CARTEL Naval Intelligence • Authentic Real-Time Data")
            
            await channel.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error sending vessel notification: {e}")
    
    def assess_combined_threat(self, aircraft_count: int, vessel_count: int, zone: str) -> str:
        """Assess combined threat level from aircraft and vessels"""
        total_military_assets = aircraft_count + vessel_count
        
        # Strategic zones have higher threat multipliers
        strategic_zones = ['strait_of_hormuz', 'taiwan_strait', 'south_china_sea', 'persian_gulf']
        
        if zone in strategic_zones:
            if total_military_assets >= 5:
                return 'CRITICAL'
            elif total_military_assets >= 3:
                return 'HIGH'
            elif total_military_assets >= 1:
                return 'MEDIUM'
        else:
            if total_military_assets >= 8:
                return 'CRITICAL'
            elif total_military_assets >= 5:
                return 'HIGH'
            elif total_military_assets >= 2:
                return 'MEDIUM'
        
        return 'LOW'
    
    async def send_aircraft_notification(self, flight: Dict):
        """Send aircraft notification to Discord"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return
            
            channel = guild.get_channel(self.channel_id)
            if not channel:
                return
            
            threat_level = flight.get('threat_level', 'LOW')
            
            # Color based on threat level
            color_map = {'HIGH': 0xff0000, 'MEDIUM': 0xff8c00, 'LOW': 0xffff00}
            color = color_map.get(threat_level, 0xffff00)
            
            # Create comprehensive embed
            embed = discord.Embed(
                title=f"🎯 MILITARY AIRCRAFT DETECTED",
                description=f"**{flight.get('military_type', 'Military Aircraft')}** - {threat_level} THREAT",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Flight identification
            embed.add_field(
                name="✈️ Aircraft Identification",
                value=(
                    f"**Callsign:** {flight.get('callsign', 'Unknown')}\n"
                    f"**Type:** {flight.get('aircraft_type', 'Unknown')}\n"
                    f"**Registration:** {flight.get('registration', 'Unknown')}"
                ),
                inline=True
            )
            
            # Position and status
            embed.add_field(
                name="📍 Position & Status",
                value=(
                    f"**Area:** {flight.get('area', 'Unknown')}\n"
                    f"**Altitude:** {flight.get('altitude', 0):,} ft\n"
                    f"**Speed:** {flight.get('speed', 0)} kts"
                ),
                inline=True
            )
            
            # Source information
            embed.add_field(
                name="📡 Source",
                value=f"**API:** {flight.get('source', 'Unknown')}\n**Time:** <t:{int(flight.get('detection_time', datetime.now()).timestamp())}:R>",
                inline=False
            )
            
            embed.set_footer(text="CARTEL Military Intelligence • Authentic Real-Time Data")
            
            await channel.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error sending aircraft notification: {e}")
    
    async def run_monitoring_cycle(self):
        """Run one complete monitoring cycle for aircraft and vessels"""
        try:
            self.check_count += 1
            logger.info(f"Starting comprehensive monitoring cycle #{self.check_count}")
            
            all_aircraft_detections = []
            all_vessel_detections = []
            
            # Check each airspace monitoring area
            for area_name, area_config in self.monitoring_areas.items():
                logger.info(f"Checking {area_name} for military aircraft...")
                
                # Get flights from both APIs
                aviation_edge_flights = await self.get_aviation_edge_flights(area_name, area_config)
                adsb_flights = await self.get_adsb_flights(area_name, area_config)
                
                # Log API response counts
                logger.info(f"Aviation Edge API response: {len(aviation_edge_flights)}")
                logger.info(f"ADSB API response for {area_name}: {len(adsb_flights)}")
                
                # Combine and deduplicate flights
                area_flights = aviation_edge_flights + adsb_flights
                all_aircraft_detections.extend(area_flights)
            
            # Check each maritime monitoring zone
            for zone_name, zone_config in self.maritime_zones.items():
                logger.info(f"Checking {zone_name} for military vessels...")
                
                # Get vessels from maritime APIs (premium and free)
                marine_vessels = await self.get_marine_traffic_vessels(zone_name, zone_config)
                free_vessels = await self.get_free_maritime_data(zone_name, zone_config)
                
                # Combine vessel data
                all_zone_vessels = marine_vessels + free_vessels
                
                logger.info(f"MarineTraffic API response for {zone_name}: {len(marine_vessels)}")
                logger.info(f"Free maritime API response for {zone_name}: {len(free_vessels)}")
                all_vessel_detections.extend(all_zone_vessels)
            
            # Send notifications for detected military assets
            logger.info(f"Total military aircraft detected: {len(all_aircraft_detections)}")
            logger.info(f"Total military vessels detected: {len(all_vessel_detections)}")
            
            # Send aircraft notifications
            for flight in all_aircraft_detections:
                await self.send_aircraft_notification(flight)
                await asyncio.sleep(2)  # Rate limiting between notifications
            
            # Send vessel notifications  
            for vessel in all_vessel_detections:
                await self.send_vessel_notification(vessel)
                await asyncio.sleep(2)  # Rate limiting between notifications
            
            # Send combined threat assessment if significant activity detected
            if len(all_aircraft_detections) + len(all_vessel_detections) >= 3:
                await self.send_threat_assessment(all_aircraft_detections, all_vessel_detections)
                
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
    
    async def send_threat_assessment(self, aircraft: List[Dict], vessels: List[Dict]):
        """Send combined threat assessment notification"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return
            
            channel = guild.get_channel(self.channel_id)
            if not channel:
                return
            
            total_assets = len(aircraft) + len(vessels)
            
            # Determine overall threat level
            if total_assets >= 10:
                threat_level = 'CRITICAL'
                color = 0x8B0000  # Dark red
            elif total_assets >= 6:
                threat_level = 'HIGH'
                color = 0xff0000  # Red
            elif total_assets >= 3:
                threat_level = 'ELEVATED'
                color = 0xff8c00  # Orange
            else:
                threat_level = 'MODERATE'
                color = 0xffff00  # Yellow
            
            embed = discord.Embed(
                title=f"🚨 COMPREHENSIVE THREAT ASSESSMENT",
                description=f"**{threat_level} THREAT LEVEL** - Multiple Military Assets Detected",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Asset breakdown
            embed.add_field(
                name="📊 Asset Summary",
                value=(
                    f"**Aircraft:** {len(aircraft)}\n"
                    f"**Vessels:** {len(vessels)}\n"
                    f"**Total Assets:** {total_assets}"
                ),
                inline=True
            )
            
            # Geographic distribution
            aircraft_areas = set(flight.get('area', 'Unknown') for flight in aircraft)
            vessel_zones = set(vessel.get('zone', 'Unknown') for vessel in vessels)
            
            embed.add_field(
                name="🌍 Geographic Scope",
                value=(
                    f"**Aircraft Areas:** {len(aircraft_areas)}\n"
                    f"**Maritime Zones:** {len(vessel_zones)}\n"
                    f"**Regions Affected:** {len(aircraft_areas | vessel_zones)}"
                ),
                inline=True
            )
            
            # Threat analysis
            high_threat_aircraft = len([f for f in aircraft if f.get('threat_level') == 'HIGH'])
            high_threat_vessels = len([v for v in vessels if v.get('threat_level') == 'HIGH'])
            
            embed.add_field(
                name="⚠️ High-Threat Assets",
                value=(
                    f"**High-Threat Aircraft:** {high_threat_aircraft}\n"
                    f"**High-Threat Vessels:** {high_threat_vessels}\n"
                    f"**Combined Assessment:** {threat_level}"
                ),
                inline=False
            )
            
            embed.set_footer(text="CARTEL Intelligence Command • Multi-Domain Threat Assessment")
            
            await channel.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error sending threat assessment: {e}")
    
    async def start_monitoring(self):
        """Start continuous monitoring"""
        logger.info("Starting Comprehensive Military Tracker with premium APIs")
        
        while True:
            try:
                await self.run_monitoring_cycle()
                await asyncio.sleep(300)  # 5 minute intervals
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)  # Shorter delay on error

async def main():
    """Main function to run the military tracker"""
    # Bot setup
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f'Comprehensive Military Tracker connected as {bot.user}')
        
        # Initialize and start military tracker
        tracker = ComprehensiveMilitaryTracker(bot)
        await tracker.start_monitoring()
    
    # Start bot
    token = os.getenv("DISCORD_BOT_TOKEN")
    if token:
        await bot.start(token)
    else:
        logger.error("DISCORD_BOT_TOKEN not found")

if __name__ == "__main__":
    asyncio.run(main())