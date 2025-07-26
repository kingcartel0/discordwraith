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
        self.api_key = os.getenv('AVIATION_EDGE_API_KEY')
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
    
    async def create_session(self):
        """Create HTTP session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def get_real_flights(self, area_name: str, area_config: Dict) -> List[Dict]:
        """Get real flight data from Aviation Edge API"""
        flights = []
        
        try:
            if not self.api_key:
                logger.error("Aviation Edge API key not available")
                return flights
            
            await self.create_session()
            
            # Get flights in the specified area
            url = f"{self.base_url}/flights"
            params = {
                'key': self.api_key,
                'limit': 100,
                'offset': 0
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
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
                                        'source': 'Aviation Edge API (Real Data)'
                                    }
                                    flights.append(flight_data)
                else:
                    logger.warning(f"Aviation Edge API returned status {response.status}")
                    
        except Exception as e:
            logger.error(f"Error fetching Aviation Edge data for {area_name}: {e}")
            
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
    """Alternative maritime tracking using MarineTraffic-like APIs"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        
        # Alternative maritime APIs to try
        self.maritime_apis = [
            "https://www.vesselfinder.com/api/v1/vessels",
            "https://services.marinetraffic.com/api/exportvessels",
            "https://api.myshiptracking.com/vessels"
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
        """Try alternative maritime APIs"""
        vessels = []
        
        # For now, return empty list as we focus on aviation data
        # Real implementation would try multiple maritime APIs
        logger.info(f"Maritime API check for {area_name} - focusing on aviation data")
        
        return vessels

class ComprehensiveMilitaryTracker:
    """Comprehensive military tracker with Aviation Edge and alternative maritime sources"""
    
    def __init__(self, bot):
        self.bot = bot
        self.aviation_tracker = AviationEdgeTracker(bot)
        self.maritime_tracker = MarineTrafficAPI(bot)
        self.missile_tracker = None  # Will initialize with Launch Library
        self.check_count = 0
        self.session = None
        self.guild_id = 872042429472178208  # CARTEL guild
    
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
        """Run maritime monitoring with alternative APIs"""
        try:
            logger.info("Starting maritime monitoring...")
            # For now, focus on aviation data since that's our verified API
            logger.info("Maritime monitoring - focusing on aviation intelligence")
            
        except Exception as e:
            logger.error(f"Error in maritime monitoring: {e}")
    
    async def run_launch_monitoring(self):
        """Run launch monitoring with Launch Library API"""
        try:
            logger.info("Starting launch monitoring...")
            
            # Use Launch Library API for real launch data
            async with aiohttp.ClientSession() as session:
                url = "https://ll.thespacedevs.com/2.2.0/launch/upcoming/"
                params = {'limit': 10}
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        current_time = datetime.now(timezone.utc)
                        launch_count = 0
                        
                        if isinstance(data, dict):
                            for launch in data.get('results', []):
                                launch_time_str = launch.get('net')
                                if launch_time_str:
                                    try:
                                        launch_time = datetime.fromisoformat(launch_time_str.replace('Z', '+00:00'))
                                        time_diff = abs((launch_time - current_time).total_seconds())
                                        
                                        # Report launches within 6 hours
                                        if time_diff <= 21600:  # 6 hours
                                            await self.send_launch_notification(launch)
                                            launch_count += 1
                                            await asyncio.sleep(2)
                                            
                                    except Exception as e:
                                        logger.debug(f"Error processing launch: {e}")
                        
                        logger.info(f"Launch monitoring complete. Processed {launch_count} launches")
                        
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
            
            # Run launch monitoring every 3 cycles
            if self.check_count % 3 == 0:
                await self.run_launch_monitoring()
            
            # Run maritime monitoring every 5 cycles (lower priority)
            if self.check_count % 5 == 0:
                await self.run_maritime_monitoring()
            
            return True
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            return False
    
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