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
        
        # Military aircraft patterns for identification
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
            'COPPER', 'MAGIC', 'STEEL', 'VIPER', 'HAWK', 'EAGLE', 'FALCON',
            'SAM', 'JANET', 'CONVOY', 'USAF', 'USCG', 'USMC'
        }
        
        # Strategic monitoring areas
        self.monitoring_areas = {
            'eastern_mediterranean': {'lat': 35.0, 'lon': 32.0, 'radius': 300},
            'black_sea_region': {'lat': 43.0, 'lon': 34.0, 'radius': 400},
            'baltic_region': {'lat': 56.0, 'lon': 18.0, 'radius': 300},
            'persian_gulf_airspace': {'lat': 27.0, 'lon': 52.0, 'radius': 400},
            'south_china_sea_airspace': {'lat': 15.0, 'lon': 115.0, 'radius': 500},
            'taiwan_strait_airspace': {'lat': 24.0, 'lon': 120.0, 'radius': 200},
            'korean_peninsula': {'lat': 37.0, 'lon': 127.0, 'radius': 300}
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
            
        # Get all relevant identifiers
        flight_data = flight.get('flight', {})
        aircraft_data = flight.get('aircraft', {})
        airline_data = flight.get('airline', {})
        
        callsign_icao = str(flight_data.get('icaoNumber', '')).upper()
        callsign_iata = str(flight_data.get('iataNumber', '')).upper()
        aircraft_type = str(aircraft_data.get('iataCode', '')).upper()
        aircraft_icao = str(aircraft_data.get('icaoCode', '')).upper()
        registration = str(aircraft_data.get('regNumber', '')).upper()
        airline_iata = str(airline_data.get('iataCode', '')).upper()
        airline_icao = str(airline_data.get('icaoCode', '')).upper()
        
        # Enhanced military detection
        all_identifiers = [callsign_icao, callsign_iata, registration, airline_iata, airline_icao]
        
        # Check callsign patterns (more comprehensive)
        for identifier in all_identifiers:
            if identifier:
                for military_call in self.military_callsigns:
                    if military_call in identifier:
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
            if code in airline_icao or code in airline_iata or code in callsign_icao:
                return True
        
        # Check aircraft type for military variants
        for military_type in self.military_aircraft_types:
            if military_type in aircraft_type or military_type in aircraft_icao:
                return True
        
        # Check registration patterns for military aircraft
        military_reg_patterns = ['USAF', 'USN', 'USMC', 'USCG', 'RAF', 'GAF', 'FAB', 'CAF']
        for pattern in military_reg_patterns:
            if pattern in registration:
                return True
        
        # Check for government/military flight numbers
        if any(num in callsign_icao for num in ['SAM', 'AF1', 'AF2', 'VIP']):
            return True
            
        return False
    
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
    
    def classify_military_aircraft(self, flight: Dict) -> str:
        """Classify military aircraft type"""
        aircraft_type = str(flight.get('aircraft', {}).get('iata', '')).upper()
        callsign = str(flight.get('flight', {}).get('icao', '')).upper()
        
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
        elif 'SAM' in callsign:
            return 'VIP Transport'
        else:
            return 'Military Aircraft'
    
    def assess_aircraft_threat(self, flight: Dict) -> str:
        """Assess threat level of aircraft"""
        aircraft_type = str(flight.get('aircraft', {}).get('iata', '')).upper()
        
        # High threat: Combat aircraft
        if any(x in aircraft_type for x in ['F-16', 'F-18', 'F-22', 'F-35', 'B-52', 'B-1', 'B-2']):
            return 'HIGH'
        # Medium threat: Support aircraft
        elif any(x in aircraft_type for x in ['KC-135', 'E-3', 'RC-135']):
            return 'MEDIUM'
        else:
            return 'LOW'
    
    async def get_aviation_edge_flights(self, area_name: str, area_config: Dict) -> List[Dict]:
        """Get flights from Aviation Edge API"""
        flights = []
        
        try:
            if not self.aviation_edge_api_key:
                logger.warning("Aviation Edge API key not available")
                return flights
            
            await self.create_session()
            
            # Aviation Edge API endpoint
            url = "http://aviation-edge.com/v2/public/flights"
            params = {
                'key': self.aviation_edge_api_key,
                'limit': 100,
                'offset': 0
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"Aviation Edge API response: {len(data) if isinstance(data, list) else 'Invalid data'}")
                    
                    if isinstance(data, list):
                        for flight in data:
                            if flight and isinstance(flight, dict):
                                # Check if flight is in our monitoring area
                                if self.is_in_area(flight, area_config):
                                    # Check if it's a military flight
                                    if self.is_military_flight(flight):
                                        try:
                                            flight_data = {
                                                'flight_iata': flight.get('flight', {}).get('iata', 'Unknown'),
                                                'flight_icao': flight.get('flight', {}).get('icao', 'Unknown'),
                                                'callsign': flight.get('flight', {}).get('icao', 'Unknown'),
                                                'aircraft_type': flight.get('aircraft', {}).get('iata', 'Unknown'),
                                                'aircraft_icao': flight.get('aircraft', {}).get('icao24', 'Unknown'),
                                                'registration': flight.get('aircraft', {}).get('regNumber', 'Unknown'),
                                                'airline': flight.get('airline', {}).get('name', 'Unknown'),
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
            
            try:
                async with self.session.get(url, headers=headers) as response:
                        if response.status == 200:
                            data = await response.json()
                            logger.info(f"ADSB API response for {area_name}: {len(data.get('aircraft', [])) if isinstance(data, dict) else 'Invalid data'}")
                            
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
                                                            'source': 'ADS-B Exchange Free API (Real Data)',
                                                            'detection_time': datetime.now(timezone.utc)
                                                        }
                                                        flights.append(flight_data)
                                                    except Exception as e:
                                                        logger.debug(f"Error processing ADS-B aircraft data: {e}")
                            
                            # If we got valid data, break out of the loop
                            if isinstance(data, dict) and 'aircraft' in data:
                                break
                                
                        elif response.status == 402:
                            logger.warning(f"ADS-B Exchange requires paid subscription for endpoint: {endpoint_url}")
                        else:
                            logger.warning(f"ADS-B Exchange API returned status {response.status} for {endpoint_url}")
                            
                except Exception as e:
                    logger.debug(f"Error with endpoint {endpoint_url}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error fetching ADS-B data for {area_name}: {e}")
            
        return flights
    
    async def get_space_launches(self) -> List[Dict]:
        """Get upcoming space launches from Launch Library API"""
        launches = []
        
        try:
            await self.create_session()
            
            url = "https://ll.thespacedevs.com/2.2.0/launch/upcoming/"
            params = {'limit': 10}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    current_time = datetime.now(timezone.utc)
                    
                    if isinstance(data, dict):
                        for launch in data.get('results', []):
                            launch_time_str = launch.get('net')
                            if launch_time_str:
                                try:
                                    launch_time = datetime.fromisoformat(launch_time_str.replace('Z', '+00:00'))
                                    time_diff = abs((launch_time - current_time).total_seconds())
                                    
                                    # Report launches within 6 hours
                                    if time_diff <= 21600:  # 6 hours
                                        pad = launch.get('pad', {})
                                        location = pad.get('location', {})
                                        rocket = launch.get('rocket', {})
                                        mission = launch.get('mission', {})
                                        
                                        launch_data = {
                                            'detection_type': 'SCHEDULED SPACE LAUNCH',
                                            'vehicle_type': rocket.get('configuration', {}).get('name', 'Unknown Vehicle'),
                                            'launch_site': pad.get('name', 'Unknown Site'),
                                            'mission_type': mission.get('name', 'Space Mission'),
                                            'threat_level': 'CIVILIAN',
                                            'latitude': location.get('latitude'),
                                            'longitude': location.get('longitude'),
                                            'country': location.get('country_code'),
                                            'detection_time': current_time,
                                            'launch_time': launch_time,
                                            'source': 'Launch Library API (Real Data)',
                                            'status': 'SCHEDULED',
                                            'launch_provider': launch.get('launch_service_provider', {}).get('name'),
                                            'mission_description': mission.get('description')
                                        }
                                        
                                        launches.append(launch_data)
                                        
                                except (ValueError, TypeError) as e:
                                    logger.debug(f"Error parsing launch time: {e}")
                                    
        except Exception as e:
            logger.error(f"Error fetching launch data: {e}")
            
        return launches
    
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
            
            embed = discord.Embed(
                title="✈️ MILITARY AIRCRAFT DETECTED",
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
                      f"**Source:** {flight.get('source', 'Real-time Data')}",
                inline=False
            )
            
            embed.set_footer(
                text=f"CARTEL Military Intelligence • Detected at {flight.get('detection_time', datetime.now()).strftime('%H:%M:%S UTC')}",
                icon_url=guild.icon.url if guild.icon else None
            )
            
            await channel.send(embed=embed)
            logger.info(f"Sent aircraft notification for {flight.get('callsign')}")
            
        except Exception as e:
            logger.error(f"Error sending aircraft notification: {e}")
    
    async def send_launch_notification(self, launch: Dict):
        """Send launch notification to Discord"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return
            
            channel = guild.get_channel(self.channel_id)
            if not channel:
                return
            
            embed = discord.Embed(
                title="🚀 SPACE LAUNCH DETECTION",
                description=f"**{launch.get('vehicle_type', 'Unknown Vehicle')}**",
                color=0x00ff00
            )
            
            # Launch details
            embed.add_field(
                name="🚀 Launch Information",
                value=f"**Vehicle:** {launch.get('vehicle_type', 'Unknown')}\n"
                      f"**Site:** {launch.get('launch_site', 'Unknown')}\n"
                      f"**Provider:** {launch.get('launch_provider', 'Unknown')}",
                inline=True
            )
            
            # Location and timing
            if launch.get('latitude') and launch.get('longitude'):
                embed.add_field(
                    name="📍 Location & Timing",
                    value=f"**Coordinates:** {launch['latitude']:.3f}°, {launch['longitude']:.3f}°\n"
                          f"**Country:** {launch.get('country', 'Unknown')}\n"
                          f"**Launch Time:** {launch.get('launch_time', 'Unknown')}",
                    inline=True
                )
            
            # Mission details
            embed.add_field(
                name="🎯 Mission",
                value=f"**Type:** {launch.get('mission_type', 'Unknown')}\n"
                      f"**Status:** {launch.get('status', 'Unknown')}\n"
                      f"**Threat Level:** {launch.get('threat_level', 'CIVILIAN')}",
                inline=False
            )
            
            embed.set_footer(
                text=f"CARTEL Space Intelligence • {launch.get('source', 'Real Launch Data')}",
                icon_url=guild.icon.url if guild.icon else None
            )
            
            await channel.send(embed=embed)
            logger.info(f"Sent launch notification for {launch.get('vehicle_type')}")
            
        except Exception as e:
            logger.error(f"Error sending launch notification: {e}")
    
    async def run_monitoring_cycle(self):
        """Run complete monitoring cycle"""
        try:
            self.check_count += 1
            logger.info(f"Starting monitoring cycle #{self.check_count}")
            
            # Track all detections
            all_aircraft = []
            
            # Monitor all strategic areas for aircraft
            for area_name, area_config in self.monitoring_areas.items():
                logger.info(f"Checking {area_name} for military aircraft...")
                
                # Get aircraft from both APIs
                aviation_edge_flights = await self.get_aviation_edge_flights(area_name, area_config)
                adsb_flights = await self.get_adsb_flights(area_name, area_config)
                
                all_aircraft.extend(aviation_edge_flights)
                all_aircraft.extend(adsb_flights)
                
                # Rate limiting between areas
                await asyncio.sleep(3)
            
            logger.info(f"Total military aircraft detected: {len(all_aircraft)}")
            
            # Send notifications for aircraft (limit to prevent spam)
            for i, flight in enumerate(all_aircraft[:15]):  # Limit to 15 notifications per cycle
                await self.send_aircraft_notification(flight)
                await asyncio.sleep(2)  # Rate limiting between notifications
            
            # Check for space launches every 3 cycles
            if self.check_count % 3 == 0:
                logger.info("Checking for upcoming space launches...")
                launches = await self.get_space_launches()
                
                for launch in launches:
                    await self.send_launch_notification(launch)
                    await asyncio.sleep(2)
            
            return True
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            return False
    
    async def start_monitoring(self):
        """Start comprehensive monitoring"""
        logger.info("Starting Comprehensive Military Tracker with premium APIs")
        
        # Send startup notification
        try:
            guild = self.bot.get_guild(self.guild_id)
            if guild:
                channel = guild.get_channel(1373451738379583529)  # council-decrees
                if channel:
                    embed = discord.Embed(
                        title="🛩️ COMPREHENSIVE MILITARY TRACKER ONLINE",
                        description="**Real-time military tracking with premium APIs**",
                        color=0x00ff41
                    )
                    embed.add_field(
                        name="✈️ Aviation Coverage",
                        value="• 7 strategic airspace regions\n• Aviation Edge API (Paid)\n• ADS-B Exchange API (Paid)",
                        inline=True
                    )
                    embed.add_field(
                        name="🚀 Launch Monitoring",
                        value="• Launch Library API\n• Real launch schedules\n• Global space launch tracking",
                        inline=True
                    )
                    embed.add_field(
                        name="📡 Data Sources",
                        value="• ONLY authentic real-time data\n• NO fake/mock/demo data\n• Premium API access",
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
                    await asyncio.sleep(120)  # 2 minute interval for comprehensive coverage
                else:
                    await asyncio.sleep(300)  # 5 minute delay on error
                    
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(180)
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.session and not self.session.closed:
            await self.session.close()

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