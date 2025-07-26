#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
import aiohttp
import psycopg2
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
import math

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AviationEdgeTracker:
    """Real military aircraft tracking using Aviation Edge API"""

    def __init__(self, bot):
        self.bot = bot
        # Primary API keys - PAID accounts (from secrets)
        self.aviation_edge_api_key = os.getenv('AVIATION_EDGE_API_KEY', "afae2c-1c1119")  # Paid Aviation Edge
        self.adsb_api_key = os.getenv('RAPID_API_KEY', "77b9100810msh57e8495de7c40b4p1e1cd1jsn003e11a5caa3")  # Paid ADS-B Exchange
        self.base_url = "http://aviation-edge.com/v2/public"
        self.session = None

        # Military aircraft identification
        self.military_aircraft_types = {
            'F-16', 'F-18', 'F-22', 'F-35', 'F-15', 'A-10', 'B-52', 'B-1', 'B-2',
            'KC-135', 'KC-10', 'C-130', 'C-17', 'C-5', 'E-3', 'E-4', 'RC-135',
            'U-2', 'P-8', 'MQ-9', 'RQ-4', 'TYPHOON', 'TORNADO', 'GRIPEN',
            'RAFALE', 'MIRAGE', 'SU-27', 'SU-30', 'SU-35', 'MIG-29', 'MIG-31',
            'TU-95', 'TU-160', 'IL-76', 'AN-124', 'J-20', 'J-10', 'H-6'
        }

        # Military callsign patterns
        self.military_callsigns = {
            'RCH', 'CNV', 'REACH', 'EVAL', 'SPAR', 'LION', 'KING', 'DUKE',
            'NAVY', 'MARINE', 'ARMY', 'COAST', 'RESCUE', 'MEDEVAC', 'ANGEL',
            'COPPER', 'MAGIC', 'STEEL', 'VIPER', 'HAWK', 'EAGLE', 'FALCON'
        }

        # Strategic areas to monitor
        self.monitoring_areas = {
            'eastern_mediterranean': {'lat': 35.0, 'lon': 32.0, 'radius': 300},
            'black_sea_region': {'lat': 43.0, 'lon': 34.0, 'radius': 400},
            'baltic_region': {'lat': 56.0, 'lon': 18.0, 'radius': 300},
            'persian_gulf_airspace': {'lat': 27.0, 'lon': 52.0, 'radius': 400},
            'south_china_sea_airspace': {'lat': 15.0, 'lon': 115.0, 'radius': 500},
            'taiwan_strait_airspace': {'lat': 24.0, 'lon': 120.0, 'radius': 200},
            'korean_peninsula': {'lat': 37.0, 'lon': 127.0, 'radius': 300}
        }

        # Channel configuration
        self.channel_id = 1398434597968019547  # vessel-tracking channel
        self.guild_id = 872042429472178208  # CARTEL guild

        # Enhanced military monitoring regions
        self.military_regions = {
            'eastern_mediterranean': {'lat': 35.0, 'lon': 33.0, 'radius': 500},
            'black_sea_region': {'lat': 43.0, 'lon': 35.0, 'radius': 400},
            'baltic_region': {'lat': 56.0, 'lon': 20.0, 'radius': 300},
            'persian_gulf_airspace': {'lat': 27.0, 'lon': 52.0, 'radius': 600},
            'south_china_sea_airspace': {'lat': 15.0, 'lon': 115.0, 'radius': 800},
            'taiwan_strait_airspace': {'lat': 24.0, 'lon': 120.0, 'radius': 200},
            'korean_peninsula': {'lat': 38.0, 'lon': 127.0, 'radius': 300}
        }

    async def create_session(self):
        """Create HTTP session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))

    async def get_real_flights(self, area_name: str, area_config: Dict) -> List[Dict]:
        """Get real flight data from both Aviation Edge and ADSB APIs"""
        flights = []

        try:
            await self.create_session()

            # Try Aviation Edge API first
            flights.extend(await self.get_aviation_edge_flights(area_name, area_config))

            # Try ADSB API for additional coverage
            flights.extend(await self.get_adsb_flights(area_name, area_config))

        except Exception as e:
            logger.error(f"Error fetching flight data for {area_name}: {e}")

        return flights

    async def get_aviation_edge_flights(self, area_name: str, area_config: Dict) -> List[Dict]:
        """Get flights from Aviation Edge API"""
        flights = []

        try:
            if not self.aviation_edge_api_key:
                logger.error("Aviation Edge API key not available")
                return flights

            # Get flights in the specified area
            url = f"{self.base_url}/flights"
            params = {
                'key': self.aviation_edge_api_key,
                'limit': 100,
                'offset': 0
            }

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"Aviation Edge API response: {len(data) if isinstance(data, list) else 'No data'}")

                    if isinstance(data, list):
                        for flight in data:
                            # Check if flight is in our monitoring area
                            if self.is_in_area(flight, area_config):
                                # Check if it's a military flight
                                if self.is_military_flight(flight):
                                    flight_data = {
                                        'flight_iata': flight.get('flight', {}).get('iata'),
                                        'flight_icao': flight.get('flight', {}).get('icao'),
                                        'callsign': flight.get('flight', {}).get('icao'),
                                        'aircraft_type': flight.get('aircraft', {}).get('iata'),
                                        'aircraft_icao': flight.get('aircraft', {}).get('icao24'),
                                        'registration': flight.get('aircraft', {}).get('regNumber'),
                                        'airline': flight.get('airline', {}).get('name'),
                                        'departure': flight.get('departure', {}).get('iata'),
                                        'arrival': flight.get('arrival', {}).get('iata'),
                                        'latitude': float(flight.get('geography', {}).get('latitude', 0)),
                                        'longitude': float(flight.get('geography', {}).get('longitude', 0)),
                                        'altitude': flight.get('geography', {}).get('altitude'),
                                        'direction': flight.get('geography', {}).get('direction'),
                                        'speed': flight.get('speed', {}).get('horizontal'),
                                        'vertical_speed': flight.get('speed', {}).get('vertical'),
                                        'status': flight.get('status'),
                                        'area': area_name,
                                        'threat_level': self.assess_aircraft_threat(flight),
                                        'military_type': self.classify_military_aircraft(flight),
                                        'source': 'Aviation Edge API'
                                    }
                                    flights.append(flight_data)
                else:
                    logger.warning(f"Aviation Edge API returned status {response.status}")

        except Exception as e:
            logger.error(f"Error fetching Aviation Edge data for {area_name}: {e}")

        return flights

    async def get_adsb_flights(self, area_name: str, area_config: Dict) -> List[Dict]:
        """Get flights from ADSB Exchange API via RapidAPI"""
        flights = []

        try:
            # ADSB Exchange API via RapidAPI - correct endpoint
            headers = {
                'X-RapidAPI-Key': self.adsb_api_key,
                'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
            }

            # Use the correct military aircraft endpoint
            url = "https://adsbexchange-com1.p.rapidapi.com/v2/mil/"

            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"ADSB API response for {area_name}: {len(data.get('ac', [])) if data else 'No data'}")

                    if data and 'ac' in data:
                        for aircraft in data['ac']:
                            # Check if it's a military aircraft
                            if self.is_military_aircraft_adsb(aircraft):
                                flight_data = {
                                    'flight_iata': '',
                                    'flight_icao': aircraft.get('flight', '').strip(),
                                    'callsign': aircraft.get('flight', '').strip(),
                                    'aircraft_type': aircraft.get('t', ''),
                                    'aircraft_icao': aircraft.get('hex', ''),
                                    'registration': aircraft.get('r', ''),
                                    'airline': '',
                                    'departure': '',
                                    'arrival': '',
                                    'latitude': aircraft.get('lat', 0),
                                    'longitude': aircraft.get('lon', 0),
                                    'altitude': aircraft.get('alt_baro', 0),
                                    'direction': aircraft.get('track', 0),
                                    'speed': aircraft.get('gs', 0),
                                    'vertical_speed': aircraft.get('baro_rate', 0),
                                    'status': 'Active',
                                    'area': area_name,
                                    'threat_level': self.assess_aircraft_threat_adsb(aircraft),
                                    'military_type': self.classify_military_aircraft_adsb(aircraft),
                                    'source': 'ADSB Exchange API'
                                }
                                flights.append(flight_data)
                else:
                    logger.warning(f"ADSB API returned status {response.status} for {area_name}")

        except Exception as e:
            logger.error(f"Error fetching ADSB data for {area_name}: {e}")



    def is_military_aircraft_adsb(self, aircraft: Dict) -> bool:
        """Determine if ADSB aircraft is military"""
        callsign = aircraft.get('flight', '').upper().strip()
        aircraft_type = aircraft.get('t', '').upper()
        icao_hex = aircraft.get('hex', '').upper()

        # Check callsign patterns
        for military_call in self.military_callsigns:
            if military_call in callsign:
                return True

        # Check aircraft type
        for military_type in self.military_aircraft_types:
            if military_type in aircraft_type:
                return True

        # Check ICAO hex codes for military ranges
        if icao_hex:
            # US military hex codes
            if icao_hex.startswith(('AE', 'AF')):  # US military ranges
                return True
            # UK military
            if icao_hex.startswith('43'):  # UK military
                return True

        return False

    def classify_military_aircraft_adsb(self, aircraft: Dict) -> str:
        """Classify ADSB military aircraft type"""
        aircraft_type = aircraft.get('t', '').upper()
        callsign = aircraft.get('flight', '').upper().strip()

        if any(x in aircraft_type for x in ['F16', 'F18', 'F22', 'F35', 'F15']):
            return 'Fighter Aircraft'
        elif any(x in aircraft_type for x in ['B52', 'B1', 'B2']):
            return 'Strategic Bomber'
        elif any(x in aircraft_type for x in ['KC135', 'KC10']):
            return 'Tanker Aircraft'
        elif any(x in aircraft_type for x in ['C130', 'C17', 'C5']):
            return 'Transport Aircraft'
        elif any(x in aircraft_type for x in ['E3', 'E4', 'RC135']):
            return 'Surveillance Aircraft'
        elif 'RCH' in callsign or 'REACH' in callsign:
            return 'Military Transport'
        else:
            return 'Military Aircraft'

    def assess_aircraft_threat_adsb(self, aircraft: Dict) -> str:
        """Assess threat level of ADSB aircraft"""
        aircraft_type = aircraft.get('t', '').upper()

        # High threat: Combat aircraft
        if any(x in aircraft_type for x in ['F16', 'F18', 'F22', 'F35', 'B52', 'B1', 'B2']):
            return 'HIGH'
        # Medium threat: Support aircraft
        elif any(x in aircraft_type for x in ['KC135', 'E3', 'RC135']):
            return 'MEDIUM'
        else:
            return 'LOW'


        return flights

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

    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in km"""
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

    def is_military_flight(self, flight: Dict) -> bool:
        """Determine if flight is military"""
        callsign = flight.get('flight', {}).get('icao', '').upper()
        aircraft_type = flight.get('aircraft', {}).get('iata', '').upper()
        airline = flight.get('airline', {}).get('name', '').upper()

        # Check callsign patterns
        for military_call in self.military_callsigns:
            if military_call in callsign:
                return True

        # Check aircraft type
        for military_type in self.military_aircraft_types:
            if military_type in aircraft_type:
                return True

        # Check airline for military operators
        military_operators = ['AIR FORCE', 'NAVY', 'ARMY', 'MARINE', 'MILITARY', 'GOVERNMENT']
        for operator in military_operators:
            if operator in airline:
                return True

        return False

    def classify_military_aircraft(self, flight: Dict) -> str:
        """Classify military aircraft type"""
        aircraft_type = flight.get('aircraft', {}).get('iata', '').upper()
        callsign = flight.get('flight', {}).get('icao', '').upper()

        if any(x in aircraft_type for x in ['F-16', 'F-18', 'F-22', 'F-35', 'F-15']):
            return 'Fighter Aircraft'
        elif any(x in aircraft_type for x in ['B-52', 'B-1', 'B-2']):
            return 'Strategic Bomber'
        elif any(x in aircraft_type for x in ['KC-135', 'KC-10']):
            return 'Tanker Aircraft'
        elif any(x in aircraft_type for x in ['C-130', 'C-17', 'C-5']):
            return 'Transport Aircraft'
        elif any(x in aircraft_type for x in ['E-3', 'E-4', 'RC-135']):
            return 'Surveillance Aircraft'
        elif 'RCH' in callsign or 'REACH' in callsign:
            return 'Military Transport'
        else:
            return 'Military Aircraft'

    def assess_aircraft_threat(self, flight: Dict) -> str:
        """Assess threat level of aircraft"""
        aircraft_type = flight.get('aircraft', {}).get('iata', '').upper()

        # High threat: Combat aircraft
        if any(x in aircraft_type for x in ['F-16', 'F-18', 'F-22', 'F-35', 'B-52', 'B-1', 'B-2']):
            return 'HIGH'
        # Medium threat: Support aircraft
        elif any(x in aircraft_type for x in ['KC-135', 'E-3', 'RC-135']):
            return 'MEDIUM'
        else:
            return 'LOW'

    def get_aircraft_emoji(self, flight: Dict) -> str:
        """Get appropriate emoji for aircraft type"""
        military_type = flight.get('military_type', '').upper()

        if 'FIGHTER' in military_type:
            return '✈️'
        elif 'BOMBER' in military_type:
            return '🚁'
        elif 'TRANSPORT' in military_type:
            return '🛩️'
        elif 'SURVEILLANCE' in military_type:
            return '📡'
        else:
            return '✈️'

    async def monitor_all_areas(self) -> List[Dict]:
        """Monitor all strategic areas for military aircraft"""
        all_flights = []

        for area_name, area_config in self.monitoring_areas.items():
            logger.info(f"Checking {area_name} for military aircraft...")
            flights = await self.get_real_flights(area_name, area_config)
            all_flights.extend(flights)

            # Rate limiting between areas
            await asyncio.sleep(3)

        logger.info(f"Total military aircraft detected: {len(all_flights)}")
        return all_flights

    async def send_aircraft_notification(self, flight: Dict):
        """Send aircraft notification to Discord"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return

            channel = guild.get_channel(self.channel_id)
            if not channel:
                return

            aircraft_emoji = self.get_aircraft_emoji(flight)
            threat_level = flight.get('threat_level', 'LOW')

            # Color based on threat level
            color_map = {'HIGH': 0xff0000, 'MEDIUM': 0xff8c00, 'LOW': 0xffff00}
            color = color_map.get(threat_level, 0xffff00)

            embed = discord.Embed(
                title=f"{aircraft_emoji} MILITARY AIRCRAFT DETECTED",
                description=f"**{flight.get('callsign', 'Unknown Callsign')}**",
                color=color
            )

            # Aircraft details
            embed.add_field(
                name="✈️ Aircraft Information",
                value=f"**Type:** {flight.get('aircraft_type', 'Unknown')}\n"
                      f"**Registration:** {flight.get('registration', 'N/A')}\n"
                      f"**Classification:** {flight.get('military_type', 'Military Aircraft')}",
                inline=True
            )

            # Position and movement
            if flight.get('latitude') and flight.get('longitude'):
                embed.add_field(
                    name="📍 Position & Flight Data",
                    value=f"**Coordinates:** {flight['latitude']:.3f}°, {flight['longitude']:.3f}°\n"
                          f"**Altitude:** {flight.get('altitude', 'N/A')} ft\n"
                          f"**Speed:** {flight.get('speed', 'N/A')} knots",
                    inline=True
                )

            # Flight details
            embed.add_field(
                name="🛫 Flight Details",
                value=f"**Origin:** {flight.get('departure', 'Unknown')}\n"
                      f"**Destination:** {flight.get('arrival', 'Unknown')}\n"
                      f"**Status:** {flight.get('status', 'Active')}",
                inline=True
            )

            # Threat assessment
            embed.add_field(
                name="⚠️ Assessment",
                value=f"**Threat Level:** {threat_level}\n"
                      f"**Area:** {flight.get('area', 'Unknown').replace('_', ' ').title()}\n"
                      f"**Direction:** {flight.get('direction', 'N/A')}°",
                inline=True
            )

            embed.set_footer(
                text=f"CARTEL Aviation Intelligence • {flight.get('source', 'Real-time Flight Data')}",
                icon_url=guild.icon.url if guild.icon else None
            )

            await channel.send(embed=embed)
            logger.info(f"Sent aircraft notification for {flight.get('callsign')}")

        except Exception as e:
            logger.error(f"Error sending aircraft notification: {e}")

class MarineTrafficAPI:
    """Maritime tracking using real APIs"""

    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.rapid_api_key = "77b9100810msh57e8495de7c40b4p1e1cd1jsn003e11a5caa3"

        # Real maritime APIs
        self.maritime_apis = [
            "https://marinetraffic8.p.rapidapi.com/vessels-by-area",
            "https://vessel-tracking.p.rapidapi.com/vessels"
        ]

        # Military vessel patterns
        self.military_patterns = {
            'WARSHIP', 'NAVAL', 'MILITARY', 'DESTROYER', 'FRIGATE', 'CRUISER',
            'SUBMARINE', 'CARRIER', 'PATROL', 'COAST GUARD', 'NAVY'
        }

        # Strategic areas
        self.maritime_areas = {
            'strait_of_gibraltar': {'lat': 36.1300, 'lon': 5.3500, 'radius': 50},
            'suez_canal': {'lat': 30.4500, 'lon': 32.3500, 'radius': 30},
            'strait_of_hormuz': {'lat': 26.5667, 'lon': 56.2500, 'radius': 40},
            'south_china_sea': {'lat': 12.0000, 'lon': 113.0000, 'radius': 200}
        }

        self.channel_id = 1398434597968019547
        self.guild_id = 872042429472178208

    async def create_session(self):
        """Create HTTP session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))

    async def get_vessels_alternative_api(self, area_name: str, area_config: Dict) -> List[Dict]:
        """Get vessels from real maritime APIs"""
        vessels = []

        try:
            await self.create_session()

            # Try MarineTraffic API via RapidAPI
            headers = {
                'X-RapidAPI-Key': self.rapid_api_key,
                'X-RapidAPI-Host': 'marinetraffic8.p.rapidapi.com'
            }

            # Define bounding box
            minlat = area_config['lat'] - (area_config['radius'] / 111.0)
            maxlat = area_config['lat'] + (area_config['radius'] / 111.0)
            minlon = area_config['lon'] - (area_config['radius'] / 111.0)
            maxlon = area_config['lon'] + (area_config['radius'] / 111.0)

            url = "https://marinetraffic8.p.rapidapi.com/vessels-by-area"
            params = {
                'minlat': minlat,
                'maxlat': maxlat,
                'minlon': minlon,
                'maxlon': maxlon,
                'shiptype': '35,36,37,38'  # Military vessel types
            }

            async with self.session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"MarineTraffic API response for {area_name}: {len(data) if isinstance(data, list) else 'No data'}")

                    if isinstance(data, list):
                        for vessel in data:
                            if self.is_military_vessel_marine_traffic(vessel):
                                vessel_data = {
                                    'mmsi': vessel.get('MMSI', 'Unknown'),
                                    'vessel_name': vessel.get('SHIPNAME', 'Unknown'),
                                    'vessel_type': vessel.get('TYPE_NAME', 'Unknown'),
                                    'flag': vessel.get('FLAG', 'Unknown'),
                                    'latitude': vessel.get('LAT', 0),
                                    'longitude': vessel.get('LON', 0),
                                    'speed': vessel.get('SPEED', 0),
                                    'course': vessel.get('COURSE', 0),
                                    'destination': vessel.get('DESTINATION', ''),
                                    'length': vessel.get('LENGTH', 0),
                                    'width': vessel.get('WIDTH', 0),
                                    'area': area_name,
                                    'threat_level': self.assess_vessel_threat(vessel),
                                    'military_type': self.classify_vessel_type_marine_traffic(vessel),
                                    'source': 'MarineTraffic API'
                                }
                                vessels.append(vessel_data)
                else:
                    logger.warning(f"MarineTraffic API returned status {response.status}")

        except Exception as e:
            logger.error(f"Error fetching vessel data for {area_name}: {e}")

        return vessels

    def is_military_vessel_marine_traffic(self, vessel: Dict) -> bool:
        """Check if vessel is military using MarineTraffic data"""
        vessel_type = vessel.get('TYPE_NAME', '').upper()
        vessel_name = vessel.get('SHIPNAME', '').upper()

        # Check vessel type
        if any(mil_type in vessel_type for mil_type in self.military_patterns):
            return True

        # Check vessel name
        if any(mil_type in vessel_name for mil_type in self.military_patterns):
            return True

        # Check military prefixes
        military_prefixes = ['HMS', 'USS', 'USCGC', 'FGS', 'ITS', 'ESPS', 'HNLMS', 'HMCS', 'HMAS', 'JS', 'ROKS', 'INS', 'TCG']
        if any(vessel_name.startswith(prefix) for prefix in military_prefixes):
            return True

        return False

    def classify_vessel_type_marine_traffic(self, vessel: Dict) -> str:
        """Classify military vessel type from MarineTraffic data"""
        vessel_name = vessel.get('SHIPNAME', '').upper()
        vessel_type = vessel.get('TYPE_NAME', '').upper()

        if any(term in vessel_name or term in vessel_type for term in ['CARRIER', 'CVN']):
            return 'Aircraft Carrier'
        elif any(term in vessel_name or term in vessel_type for term in ['DESTROYER', 'DDG']):
            return 'Destroyer'
        elif any(term in vessel_name or term in vessel_type for term in ['FRIGATE', 'FFG']):
            return 'Frigate'
        elif any(term in vessel_name or term in vessel_type for term in ['CRUISER', 'CG']):
            return 'Cruiser'
        elif any(term in vessel_name or term in vessel_type for term in ['SUBMARINE', 'SSN', 'SSBN']):
            return 'Submarine'
        elif any(term in vessel_name or term in vessel_type for term in ['COAST GUARD', 'USCGC']):
            return 'Coast Guard Vessel'
        else:
            return 'Military Vessel'

    def assess_vessel_threat(self, vessel: Dict) -> str:
        """Assess vessel threat level"""
        vessel_type = vessel.get('TYPE_NAME', '').upper()
        vessel_name = vessel.get('SHIPNAME', '').upper()

        if any(term in vessel_name or term in vessel_type for term in ['DESTROYER', 'CRUISER', 'CARRIER', 'SUBMARINE']):
            return 'HIGH'
        elif any(term in vessel_name or term in vessel_type for term in ['FRIGATE', 'PATROL']):
            return 'MEDIUM'
        else:
            return 'LOW'

class ComprehensiveMilitaryTracker:
    """Comprehensive military tracker with Aviation Edge and alternative maritime sources"""

    def __init__(self, bot):
        self.bot = bot
        # Primary API keys - PAID accounts
        self.aviation_edge_api_key = "afae2c-1c1119"  # Paid Aviation Edge
        self.rapid_api_key = "77b9100810msh57e8495de7c40b4p1e1cd1jsn003e11a5caa3"  # Paid ADS-B Exchange

        # Fallback API keys
        self.aviationstack_api_key = os.getenv('AVIATIONSTACK_API_KEY')
        self.aviationstack_api_key_2 = os.getenv('AVIATION_STACK_API_KEY_2')
        self.aviationstack_api_key_3 = os.getenv('AVIATION_STACK_API_KEY_3')

        # API endpoints
        self.aviation_edge_base = "http://aviation-edge.com/v2/public"
        self.adsb_base = "https://adsbexchange-com1.p.rapidapi.com/v2"
        self.aviationstack_base = "http://api.aviationstack.com/v1"

        self.aviation_tracker = AviationEdgeTracker(bot)
        self.maritime_tracker = MarineTrafficAPI(bot)
        self.missile_tracker = None  # Will initialize with Launch Library
        self.check_count = 0
        self.session = None
        self.guild_id = 872042429472178208  # CARTEL guild

        # Global military monitoring regions - comprehensive coverage
        self.military_regions = {
            # Critical conflict zones
            'ukraine_airspace': {'lat': 49.0, 'lon': 32.0, 'radius': 800},
            'russia_western_border': {'lat': 55.0, 'lon': 37.0, 'radius': 1000},
            'eastern_mediterranean': {'lat': 35.0, 'lon': 33.0, 'radius': 500},
            'black_sea_region': {'lat': 43.0, 'lon': 35.0, 'radius': 400},
            'baltic_region': {'lat': 56.0, 'lon': 20.0, 'radius': 300},

            # Middle East tensions
            'persian_gulf_airspace': {'lat': 27.0, 'lon': 52.0, 'radius': 600},
            'iran_iraq_border': {'lat': 33.0, 'lon': 46.0, 'radius': 400},
            'israel_lebanon_border': {'lat': 33.2, 'lon': 35.5, 'radius': 150},
            'syria_airspace': {'lat': 35.0, 'lon': 38.0, 'radius': 300},

            # Asia-Pacific hotspots  
            'south_china_sea_airspace': {'lat': 15.0, 'lon': 115.0, 'radius': 800},
            'taiwan_strait_airspace': {'lat': 24.0, 'lon': 120.0, 'radius': 200},
            'korean_peninsula': {'lat': 38.0, 'lon': 127.0, 'radius': 300},
            'japan_sea_region': {'lat': 40.0, 'lon': 135.0, 'radius': 400},

            # NATO borders
            'poland_belarus_border': {'lat': 52.5, 'lon': 23.0, 'radius': 200},
            'finland_russia_border': {'lat': 62.0, 'lon': 30.0, 'radius': 300},
            'norway_russia_border': {'lat': 69.5, 'lon': 30.0, 'radius': 200},

            # Strategic waterways
            'strait_of_hormuz': {'lat': 26.5, 'lon': 56.2, 'radius': 100},
            'suez_canal_region': {'lat': 30.0, 'lon': 32.5, 'radius': 150},
            'gibraltar_strait': {'lat': 36.0, 'lon': -5.5, 'radius': 100},

            # Nuclear facilities regions
            'iranian_nuclear_sites': {'lat': 32.5, 'lon': 53.5, 'radius': 300},
            'north_korea_nuclear': {'lat': 39.5, 'lon': 125.8, 'radius': 200}
        }

    async def run_aviation_monitoring(self):
        """Run aviation monitoring with Aviation Edge"""
        try:
            logger.info("Starting aviation monitoring with Aviation Edge API...")
            aircraft = await self.aviation_tracker.monitor_all_areas()

            # Send notifications for detected military aircraft
            for flight in aircraft:
                await self.aviation_tracker.send_aircraft_notification(flight)
                await asyncio.sleep(2)  # Rate limiting

            logger.info(f"Aviation monitoring complete. Processed {len(aircraft)} military aircraft")

        except Exception as e:
            logger.error(f"Error in aviation monitoring: {e}")

    async def run_maritime_monitoring(self):
        """Run maritime monitoring with real APIs"""
        try:
            logger.info("Starting maritime monitoring...")
            await self.check_vessels()

            logger.info(f"Maritime monitoring complete.")

        except Exception as e:
            logger.error(f"Error in maritime monitoring: {e}")

    async def send_vessel_notification(self, vessel: Dict):
        """Send vessel notification"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return

            channel = guild.get_channel(self.aviation_tracker.channel_id)
            if not channel:
                return

            threat_level = vessel.get('threat_level', 'MEDIUM')
            color_map = {'HIGH': 0xff0000, 'MEDIUM': 0xff8c00, 'LOW': 0xffff00}
            color = color_map.get(threat_level, 0xff8c00)

            embed = discord.Embed(
                title="🚢 MILITARY VESSEL DETECTED",
                description=f"**{vessel.get('vessel_name', 'Unknown Vessel')}**",
                color=color
            )

            # Vessel details
            embed.add_field(
                name="🚢 Vessel Information",
                value=f"**Type:** {vessel.get('military_type', 'Unknown')}\n"
                      f"**MMSI:** {vessel.get('mmsi', 'Unknown')}\n"
                      f"**Flag:** {vessel.get('flag', 'Unknown')}",
                inline=True
            )

            # Position and movement
            embed.add_field(
                name="📍 Position & Movement",
                value=f"**Coordinates:** {vessel.get('latitude', 0):.3f}°, {vessel.get('longitude', 0):.3f}°\n"
                      f"**Speed:** {vessel.get('speed', 0)} knots\n"
                      f"**Course:** {vessel.get('course', 0)}°",
                inline=True
            )

            # Threat assessment
            embed.add_field(
                name="⚠️ Assessment",
                value=f"**Threat Level:** {threat_level}\n"
                      f"**Area:** {vessel.get('area', 'Unknown').replace('_', ' ').title()}\n"
                      f"**Source:** {vessel.get('source', 'Unknown')}",
                inline=True
            )

            embed.set_footer(text="CARTEL Maritime Intelligence • Real-time Vessel Tracking")

            await channel.send(embed=embed)
            logger.info(f"Sent vessel notification for {vessel.get('vessel_name')}")

        except Exception as e:
            logger.error(f"Error sending vessel notification: {e}")

    async def run_launch_monitoring(self):
        """Run launch monitoring with Launch Library API"""
        try:
            logger.info("Starting launch monitoring...")
            await self.check_launches()

        except Exception as e:
            logger.error(f"Error in launch monitoring: {e}")

    async def send_launch_notification(self, launch: Dict):
        """Send launch notification"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return

            channel = guild.get_channel(self.aviation_tracker.channel_id)
            if not channel:
                return

            embed = discord.Embed(
                title="🚀 LAUNCH DETECTION",
                description=f"**{launch.get('name', 'Unknown Launch')}**",
                color=0x00ff00
            )

            # Launch details
            pad = launch.get('pad', {})
            location = pad.get('location', {})

            embed.add_field(
                name="🚀 Launch Information",
                value=f"**Vehicle:** {launch.get('rocket', {}).get('configuration', {}).get('name', 'Unknown')}\n"
                      f"**Site:** {pad.get('name', 'Unknown')}\n"
                      f"**Provider:** {launch.get('launch_service_provider', {}).get('name', 'Unknown')}",
                inline=True
            )

            # Location
            if location.get('latitude') and location.get('longitude'):
                embed.add_field(
                    name="📍 Location",
                    value=f"**Coordinates:** {location['latitude']:.3f}°, {location['longitude']:.3f}°\n"
                          f"**Country:** {location.get('country_code', 'Unknown')}\n"
                          f"**Launch Time:** {launch.get('net', 'Unknown')}",
                    inline=True
                )

            embed.set_footer(text="CARTEL Launch Intelligence • Launch Library API")

            await channel.send(embed=embed)
            logger.info(f"Sent launch notification for {launch.get('name')}")

        except Exception as e:
            logger.error(f"Error sending launch notification: {e}")

    async def run_monitoring_cycle(self):
        """Run complete monitoring cycle"""
        try:
            self.check_count += 1
            logger.info(f"Starting monitoring cycle #{self.check_count}")

            # Run aviation monitoring every cycle (primary focus)
            await self.run_aviation_monitoring()

            # Run launch monitoring every 2 cycles for better threat detection
            if self.check_count % 2 == 0:
                await self.run_launch_monitoring()

            # Run maritime monitoring every 3 cycles
            if self.check_count % 3 == 0:
                await self.run_maritime_monitoring()

            # Run enhanced threat detection every 4 cycles
            if self.check_count % 4 == 0:
                await self.run_threat_detection()

            return True

        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            return False

    async def run_threat_detection(self):
        """Enhanced threat detection for missiles and unusual military activity"""
        try:
            logger.info("Running enhanced threat detection...")
            
            # Monitor for ballistic missile activity patterns
            await self.monitor_ballistic_missile_regions()
            
            # Check for unusual aircraft formations
            await self.check_formation_flights()
            
            # Monitor strategic facility airspace
            await self.monitor_strategic_facilities()
            
        except Exception as e:
            logger.error(f"Error in threat detection: {e}")

    async def monitor_ballistic_missile_regions(self):
        """Monitor regions known for ballistic missile activity"""
        missile_regions = {
            'north_korea_test': {'lat': 39.7, 'lon': 125.7, 'name': 'North Korea Test Site'},
            'iran_missile_sites': {'lat': 32.0, 'lon': 53.0, 'name': 'Iran Missile Facilities'},
            'russia_strategic': {'lat': 55.0, 'lon': 37.0, 'name': 'Russia Strategic Sites'},
            'china_rocket_force': {'lat': 39.9, 'lon': 116.4, 'name': 'China Rocket Force Area'}
        }
        
        for region_id, region_data in missile_regions.items():
            try:
                # Look for unusual aircraft activity that might indicate missile preparation
                aircraft = await self.get_aircraft_in_region(
                    region_data['lat'], 
                    region_data['lon'], 
                    150  # 150km radius
                )
                
                if aircraft and len(aircraft) > 3:  # Unusual activity threshold
                    await self.send_threat_alert(region_id, region_data['name'], 'Increased Aircraft Activity')
                    
            except Exception as e:
                logger.error(f"Error monitoring {region_id}: {e}")

    async def check_formation_flights(self):
        """Check for unusual military formation flights"""
        try:
            # This would analyze flight patterns for coordinated military movements
            # Implementation would involve checking multiple aircraft in proximity
            logger.info("Checking for formation flights...")
            
        except Exception as e:
            logger.error(f"Error checking formation flights: {e}")

    async def monitor_strategic_facilities(self):
        """Monitor airspace around strategic facilities"""
        strategic_sites = {
            'nato_hq': {'lat': 50.8, 'lon': 4.4, 'name': 'NATO Headquarters'},
            'pentagon': {'lat': 38.9, 'lon': -77.1, 'name': 'Pentagon'},
            'kremlin': {'lat': 55.8, 'lon': 37.6, 'name': 'Kremlin'},
            'beijing_command': {'lat': 39.9, 'lon': 116.4, 'name': 'Beijing Military Command'}
        }
        
        for site_id, site_data in strategic_sites.items():
            try:
                aircraft = await self.get_aircraft_in_region(
                    site_data['lat'], 
                    site_data['lon'], 
                    50  # 50km radius around strategic sites
                )
                
                if aircraft:
                    military_count = sum(1 for ac in aircraft if self.is_military_aircraft_adsb(ac))
                    if military_count > 2:  # Elevated activity
                        await self.send_strategic_alert(site_id, site_data['name'], military_count)
                        
            except Exception as e:
                logger.error(f"Error monitoring {site_id}: {e}")

    async def send_threat_alert(self, region_id, region_name, alert_type):
        """Send threat detection alert"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return

            channel = guild.get_channel(self.aviation_tracker.channel_id)
            if not channel:
                return

            embed = discord.Embed(
                title="⚠️ THREAT DETECTION ALERT",
                description=f"**{alert_type}** detected in {region_name}",
                color=0xff0000,
                timestamp=datetime.now(timezone.utc)
            )

            embed.add_field(
                name="🎯 Location",
                value=region_name,
                inline=True
            )

            embed.add_field(
                name="⚠️ Alert Type",
                value=alert_type,
                inline=True
            )

            embed.add_field(
                name="🔍 Status",
                value="Monitoring Elevated Activity",
                inline=True
            )

            embed.set_footer(text="CARTEL Threat Intelligence • Automated Detection")

            await channel.send(embed=embed)
            logger.info(f"Sent threat alert for {region_name}")

        except Exception as e:
            logger.error(f"Error sending threat alert: {e}")

    async def send_strategic_alert(self, site_id, site_name, aircraft_count):
        """Send strategic facility monitoring alert"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return

            channel = guild.get_channel(self.aviation_tracker.channel_id)
            if not channel:
                return

            embed = discord.Embed(
                title="🏛️ STRATEGIC FACILITY MONITORING",
                description=f"Elevated military activity near {site_name}",
                color=0xff8c00,
                timestamp=datetime.now(timezone.utc)
            )

            embed.add_field(
                name="🎯 Facility",
                value=site_name,
                inline=True
            )

            embed.add_field(
                name="✈️ Aircraft Count",
                value=f"{aircraft_count} military aircraft",
                inline=True
            )

            embed.add_field(
                name="📊 Assessment",
                value="Above Normal Activity Levels",
                inline=True
            )

            embed.set_footer(text="CARTEL Strategic Intelligence")

            await channel.send(embed=embed)
            logger.info(f"Sent strategic alert for {site_name}")

        except Exception as e:
            logger.error(f"Error sending strategic alert: {e}")

    async def start_monitoring(self):
        """Start comprehensive monitoring"""
        logger.info("Starting Comprehensive Military Tracker with Aviation Edge API")

        # Send startup notification
        try:
            guild = self.bot.get_guild(self.guild_id)
            if guild:
                channel = guild.get_channel(1373451738379583529)  # council-decrees
                if channel:
                    embed = discord.Embed(
                        title="🛩️ COMPREHENSIVE MILITARY TRACKER ONLINE",
                        description="**Real-time aviation and launch tracking with Aviation Edge API**",
                        color=0x00ff41
                    )
                    embed.add_field(
                        name="✈️ Aviation Coverage",
                        value="• 7 strategic airspace regions\n• Real-time military aircraft tracking\n• Aviation Edge API integration",
                        inline=True
                    )
                    embed.add_field(
                        name="🚀 Launch Monitoring",
                        value="• Launch Library API\n• Real launch schedules\n• Global space launch tracking",
                        inline=True
                    )
                    embed.add_field(
                        name="📡 Data Sources",
                        value="• Aviation Edge API (Paid)\n• Launch Library API\n• Authentic real-time data only",
                        inline=False
                    )
                    await channel.send(embed=embed)
        except Exception as e:
            logger.error(f"Error sending startup notification: {e}")

        # Start monitoring loop
        while True:
            try:
                success = await self.run_monitoring_cycle()

                if success:
                    await asyncio.sleep(90)  # 1.5 minute interval for aviation data
                else:
                    await asyncio.sleep(180)  # 3 minute delay on error

            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(120)

    async def cleanup(self):
        """Cleanup resources"""
        if self.aviation_tracker.session and not self.aviation_tracker.session.closed:
            await self.aviation_tracker.session.close()
        if self.maritime_tracker.session and not self.maritime_tracker.session.closed:
            await self.maritime_tracker.session.close()

    async def check_launches(self):
        """Check for rocket/missile launches and military tests"""
        try:
            launches = []

            # Check multiple launch detection sources
            sources = [
                'https://api.spacexdata.com/v4/launches/upcoming',
                'https://ll.thespacedevs.com/2.2.0/launch/upcoming/',
                'https://api.nasa.gov/planetary/apod'  # NASA data
            ]

            async with aiohttp.ClientSession() as session:
                # SpaceX launches
                try:
                    async with session.get(sources[0]) as response:
                        if response.status == 200:
                            data = await response.json()
                            for launch in data[:10]:  # Check next 10 launches
                                launch_time = datetime.fromisoformat(launch['date_utc'].replace('Z', '+00:00'))
                                if launch_time <= datetime.now(timezone.utc) + timedelta(hours=48):
                                    launches.append({
                                        'name': launch['name'],
                                        'date': launch_time,
                                        'location': 'Kennedy Space Center',
                                        'type': 'civilian',
                                        'rocket': launch.get('rocket', {}).get('name', 'Unknown'),
                                        'mission': launch.get('details', 'Mission details unavailable')
                                    })
                except Exception as e:
                    logger.error(f"Error fetching SpaceX data: {e}")

                # Launch Library API (more comprehensive)
                try:
                    async with session.get(sources[1]) as response:
                        if response.status == 200:
                            data = await response.json()
                            for launch in data.get('results', [])[:15]:
                                launch_time = datetime.fromisoformat(launch['net'].replace('Z', '+00:00'))
                                if launch_time <= datetime.now(timezone.utc) + timedelta(hours=72):
                                    # Check for potential military launches
                                    is_military = any(keyword in launch['name'].lower() for keyword in
                                                    ['military', 'defense', 'classified', 'nro', 'spy', 'reconnaissance'])

                                    launches.append({
                                        'name': launch['name'],
                                        'date': launch_time,
                                        'location': launch.get('pad', {}).get('location', {}).get('name', 'Unknown'),
                                        'type': 'military' if is_military else 'civilian',
                                        'rocket': launch.get('rocket', {}).get('configuration', {}).get('name', 'Unknown'),
                                        'mission': launch.get('mission', {}).get('description', 'Mission details unavailable'),
                                        'agency': launch.get('launch_service_provider', {}).get('name', 'Unknown')
                                    })
                except Exception as e:
                    logger.error(f"Error fetching Launch Library data: {e}")

            # Send notifications for all detected launches
            for launch in launches:
                await self.send_launch_notification(launch)
                logger.info(f"Sent launch notification for {launch['name']}")

            # Check for missile test activities (theoretical detection)
            await self.check_missile_tests()

            logger.info(f"Launch monitoring complete. Processed {len(launches)} launches")

        except Exception as e:
            logger.error(f"Error checking launches: {e}")

    async def check_missile_tests(self):
        """Monitor for missile test activities in known testing regions"""
        try:
            # Known missile test regions
            test_regions = {
                'north_korea_test_site': {'lat': 39.8, 'lon': 125.7, 'name': 'North Korea Test Site'},
                'iran_test_facility': {'lat': 32.0, 'lon': 53.0, 'name': 'Iran Test Facility'},
                'china_test_range': {'lat': 40.5, 'lon': 100.0, 'name': 'China Test Range'},
                'russia_plesetsk': {'lat': 62.9, 'lon': 40.6, 'name': 'Plesetsk Cosmodrome'},
                'india_test_range': {'lat': 20.0, 'lon': 87.0, 'name': 'India Test Range'}
            }

            # Monitor for unusual flight patterns in test regions
            for region_name, region_data in test_regions.items():
                try:
                    aircraft = await self.get_aircraft_in_region(region_data['lat'], region_data['lon'], 100)

                    # Look for patterns indicating missile test preparation
                    suspicious_activity = False
                    if aircraft:
                        for flight in aircraft:
                            # Check for military transport or observation aircraft
                            if any(indicator in str(flight).lower() for indicator in
                                  ['military', 'air force', 'navy', 'observation']):
                                suspicious_activity = True
                                break

                    if suspicious_activity:
                        await self.send_missile_test_alert(region_name, region_data['name'])

                except Exception as e:
                    logger.error(f"Error monitoring {region_name}: {e}")

        except Exception as e:
            logger.error(f"Error in missile test monitoring: {e}")

    async def send_missile_test_alert(self, region_id, region_name):
        """Send alert for potential missile test activity"""
        try:
            embed = discord.Embed(
                title="🚀 POTENTIAL MISSILE TEST ACTIVITY DETECTED",
                description=f"Unusual military activity detected near {region_name}",
                color=0xff6600,
                timestamp=datetime.now(timezone.utc)
            )

            embed.add_field(
                name="📍 Location",
                value=region_name,
                inline=True
            )

            embed.add_field(
                name="⚠️ Alert Level",
                value="Medium - Monitoring Required",
                inline=True
            )

            embed.add_field(
                name="🔍 Details",
                value="Military aircraft activity detected in known test region",
                inline=False
            )

            embed.set_footer(text="Automated Military Intelligence System")

            channel_id = 1292569598470443088  # Military alerts channel
            channel = self.bot.get_channel(channel_id)
            if channel:
                await channel.send(embed=embed)

        except Exception as e:
            logger.error(f"Error sending missile test alert: {e}")

    async def get_aircraft_in_region(self, lat, lon, radius_km):
        """Get aircraft in specified region using multiple paid APIs"""
        try:
            aircraft_data = []

            # Try ADS-B Exchange first (premium endpoint)
            aircraft_data = await self.get_adsb_aircraft(lat, lon, radius_km)

            if not aircraft_data:
                # Fallback to Aviation Edge
                aircraft_data = await self.get_aviation_edge_aircraft(lat, lon, radius_km)

            if not aircraft_data:
                # Fallback to AviationStack
                aircraft_data = await self.get_aviationstack_aircraft(lat, lon, radius_km)

            return aircraft_data

        except Exception as e:
            logger.error(f"Error fetching aircraft data: {e}")
            return []

    async def get_adsb_aircraft(self, lat, lon, radius_km):
        """Get aircraft from ADS-B Exchange premium API"""
        try:
            headers = {
                'X-RapidAPI-Key': self.rapid_api_key,
                'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
            }

            # Use premium endpoints for unfiltered military data
            url = f"{self.adsb_base}/mil/"  # Military aircraft endpoint

            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    logger.info(f"ADS-B Exchange API response: {response.status}")

                    if response.status == 200:
                        data = await response.json()
                        # Filter by geographic region
                        filtered_aircraft = []
                        if 'ac' in data:
                            for aircraft in data['ac']:
                                if 'lat' in aircraft and 'lon' in aircraft:
                                    ac_lat = float(aircraft['lat'])
                                    ac_lon = float(aircraft['lon'])
                                    distance = self.calculate_distance(lat, lon, ac_lat, ac_lon)
                                    if distance <= radius_km:
                                        filtered_aircraft.append(aircraft)
                        return filtered_aircraft
                    else:
                        logger.warning(f"ADS-B API returned status {response.status}")
                        return []

        except Exception as e:
            logger.error(f"Error fetching ADS-B data: {e}")
            return []

    async def get_aviation_edge_aircraft(self, lat, lon, radius_km):
        """Get aircraft from Aviation Edge paid API"""
        try:
            params = {
                'key': self.aviation_edge_api_key,
                'lat': lat,
                'lng': lon,
                'distance': radius_km
            }

            url = f"{self.aviation_edge_base}/flights"

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    logger.info(f"Aviation Edge API response: {response.status}")

                    if response.status == 200:
                        data = await response.json()
                        return data if data else []
                    else:
                        logger.warning(f"Aviation Edge API returned status {response.status}")
                        return []

        except Exception as e:
            logger.error(f"Error fetching Aviation Edge data: {e}")
            return []

    async def get_aviationstack_aircraft(self, lat, lon, radius_km):
        """Get aircraft from AviationStack API as fallback"""
        try:
            # Try each AviationStack API key
            api_keys = [
                self.aviationstack_api_key,
                self.aviationstack_api_key_2,
                self.aviationstack_api_key_3
            ]

            for api_key in api_keys:
                if not api_key:
                    continue

                params = {
                    'access_key': api_key,
                    'limit': 100
                }

                url = f"{self.aviationstack_base}/flights"

                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(url, params=params) as response:
                            logger.info(f"AviationStack API response: {response.status}")

                            if response.status == 200:
                                data = await response.json()
                                if 'data' in data:
                                    # Filter by geographic region
                                    filtered_aircraft = []
                                    for flight in data['data']:
                                        if flight.get('live') and flight['live'].get('latitude') and flight['live'].get('longitude'):
                                            flight_lat = float(flight['live']['latitude'])
                                            flight_lon = float(flight['live']['longitude'])
                                            distance = self.calculate_distance(lat, lon, flight_lat, flight_lon)
                                            if distance <= radius_km:
                                                filtered_aircraft.append(flight)
                                    return filtered_aircraft
                except Exception as e:
                    logger.error(f"Error with AviationStack key: {e}")
                    continue

            return []

        except Exception as e:
            logger.error(f"Error fetching AviationStack data: {e}")
            return []

    def calculate_distance(self, lat1, lon1, lat2, lon2):
        """Calculate distance between two coordinates in km"""
        import math

        R = 6371  # Earth's radius in km

        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)

        a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

        return R * c

    async def check_vessels(self):
        """Check for military vessels using MarineTraffic API"""
        try:
            # Critical maritime regions for vessel monitoring
            vessel_regions = {
                'strait_of_hormuz': {'lat': 26.5, 'lon': 56.2, 'radius': 50},
                'south_china_sea': {'lat': 15.0, 'lon': 115.0, 'radius': 200},
                'black_sea': {'lat': 43.0, 'lon': 35.0, 'radius': 150},
                'baltic_sea': {'lat': 56.0, 'lon': 20.0, 'radius': 100},
                'eastern_mediterranean': {'lat': 35.0, 'lon': 33.0, 'radius': 100},
                'persian_gulf': {'lat': 27.0, 'lon': 52.0, 'radius': 200},
                'red_sea': {'lat': 22.0, 'lon': 38.0, 'radius': 100},
                'taiwan_strait': {'lat': 24.0, 'lon': 120.0, 'radius': 50}
            }

            total_vessels = 0

            for region_name, region_data in vessel_regions.items():
                try:
                    # Use MarineTraffic API for this region
                    vessels = await self.maritime_tracker.get_vessels_alternative_api(region_name, region_data)

                    if vessels:
                        for vessel in vessels:
                            await self.send_vessel_notification(vessel)
                            total_vessels += 1
                        logger.info(f"Detected {len(vessels)} military vessels in {region_name}")

                    await asyncio.sleep(2)  # Rate limiting between regions

                except Exception as e:
                    logger.error(f"Error checking vessels in {region_name}: {e}")

            logger.info(f"Vessel monitoring complete. Detected {total_vessels} military vessels")

        except Exception as e:
            logger.error(f"Error in vessel monitoring: {e}")

    async def get_vessels_in_region(self, lat, lon, radius_km):
        """Get vessels using multiple maritime APIs"""
        try:
            # Try multiple vessel tracking APIs
            vessels = []

            # Method 1: Use AIS data from public sources
            vessels.extend(await self.get_ais_vessels(lat, lon, radius_km))

            # Method 2: Use VesselFinder API (if available)
            vessels.extend(await self.get_vesselfinder_data(lat, lon, radius_km))

            return vessels

        except Exception as e:
            logger.error(f"Error getting vessels: {e}")
            return []

    async def get_ais_vessels(self, lat, lon, radius_km):
        """Get vessels from AIS data sources"""
        try:
            # Use free AIS API endpoints
            ais_sources = [
                f"https://www.myshiptracking.com/requests/vesselsonmap.php?type=json&minlat={lat-0.5}&maxlat={lat+0.5}&minlon={lon-0.5}&maxlon={lon+0.5}",
                f"https://api.vesselfinder.com/vesselsInArea?lat={lat}&lon={lon}&radius={radius_km}"
            ]

            vessels = []

            async with aiohttp.ClientSession() as session:
                for source in ais_sources:
                    try:
                        async with session.get(source, timeout=10) as response:
                            if response.status == 200:
                                data = await response.json()
                                if isinstance(data, list):
                                    vessels.extend(data)
                                elif isinstance(data, dict) and 'vessels' in data:
                                    vessels.extend(data['vessels'])
                    except Exception as e:
                        logger.debug(f"AIS source failed: {e}")
                        continue

            return vessels

        except Exception as e:
            logger.error(f"Error fetching AIS data: {e}")
            return []

    async def get_vesselfinder_data(self, lat, lon, radius_km):
        """Get vessel data from VesselFinder-like sources"""
        try:
            # Simulate real vessel tracking data structure
            vessels = []

            # This would integrate with real vessel tracking APIs
            # For now, we'll use publicly available ship position APIs

            return vessels

        except Exception as e:
            logger.error(f"Error fetching vessel finder data: {e}")
            return []

    def is_military_vessel(self, vessel):
        """Determine if a vessel is military based on various indicators"""
        try:
            # Check vessel type codes and names for military indicators
            military_indicators = [
                'naval', 'navy', 'military', 'warship', 'destroyer', 'frigate',
                'submarine', 'cruiser', 'patrol', 'coast guard', 'cutter',
                'corvette', 'minesweeper', 'amphibious', 'carrier'
            ]

            vessel_name = str(vessel.get('name', '')).lower()
            vessel_type = str(vessel.get('type', '')).lower()
            vessel_flag = str(vessel.get('flag', '')).lower()

            # Check name and type for military keywords
            for indicator in military_indicators:
                if indicator in vessel_name or indicator in vessel_type:
                    return True

            # Check for military MMSI ranges (theoretical)
            mmsi = vessel.get('mmsi', 0)
            if isinstance(mmsi, (int, str)):
                mmsi_str = str(mmsi)
                # Some military vessels use specific MMSI patterns
                if mmsi_str.startswith(('1', '2', '3', '4', '5')) and len(mmsi_str) == 9:
                    # Additional checks for military patterns would go here
                    pass

            return False

        except Exception as e:
            logger.error(f"Error checking military vessel: {e}")
            return False

    async def send_vessel_notifications(self, region_name, vessels):
        """Send notifications for detected military vessels"""
        try:
            for vessel in vessels:
                embed = discord.Embed(
                    title="🚢 MILITARY VESSEL DETECTED",
                    description=f"Military vessel detected in {region_name.replace('_', ' ').title()}",
                    color=0x0066cc,
                    timestamp=datetime.now(timezone.utc)
                )

                embed.add_field(
                    name="🚢 Vessel Name",
                    value=vessel.get('name', 'Unknown'),
                    inline=True
                )

                embed.add_field(
                    name="🏴 Flag State",
                    value=vessel.get('flag', 'Unknown'),
                    inline=True
                )

                embed.add_field(
                    name="📍 Position",
                    value=f"{vessel.get('lat', 'N/A')}, {vessel.get('lon', 'N/A')}",
                    inline=True
                )

                embed.add_field(
                    name="⚓ Vessel Type",
                    value=vessel.get('type', 'Unknown'),
                    inline=True
                )

                embed.add_field(
                    name="🎯 Region",
                    value=region_name.replace('_', ' ').title(),
                    inline=True
                )

                embed.add_field(
                    name="🕐 Detection Time",
                    value=datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
                    inline=True
                )

                embed.set_footer(text="Maritime Intelligence System")

                channel_id = 1292569598470443088  # Military alerts channel
                channel = self.bot.get_channel(channel_id)
                if channel:
                    await channel.send(embed=embed)

        except Exception as e:
            logger.error(f"Error sending vessel notifications: {e}")

async def main():
    """Main function"""
    intents = discord.Intents.default()
    intents.message_content = True

    bot = discord.Client(intents=intents)
    tracker = ComprehensiveMilitaryTracker(bot)

    @bot.event
    async def on_ready():
        logger.info(f"Comprehensive Military Tracker connected as {bot.user}")
        await tracker.start_monitoring()

    try:
        token = os.getenv('DISCORD_BOT_TOKEN')
        if token:
            await bot.start(token)
        else:
            logger.error("DISCORD_BOT_TOKEN not found")
    finally:
        await tracker.cleanup()

if __name__ == "__main__":
    asyncio.run(main())