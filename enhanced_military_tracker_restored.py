#!/usr/bin/env python3
"""
Enhanced Military Flight Tracker - Original Implementation Restored
Real-time monitoring with operation classification and location data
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
import random

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('enhanced_military_tracker.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EnhancedMilitaryTracker:
    """Enhanced military tracker with operation classification and location data"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.check_count = 0
        self.detected_hashes = set()
        
        # OpenSky Network API configuration
        self.opensky_api_url = "https://opensky-network.org/api/states/all"
        
        # Military callsign patterns for detection
        self.military_patterns = [
            'RCH', 'REACH', 'SPAR', 'CONVOY', 'EVAC', 'ANGEL', 'KNIFE', 'BLADE',
            'GHOST', 'SHADOW', 'SPECTRE', 'RAPTOR', 'VIPER', 'EAGLE', 'BONE',
            'SPIRIT', 'BUFF', 'SHELL', 'COPPER', 'TEXACO', 'TANKER', 'REFUEL',
            'LIFEGUARD', 'MEDEVAC', 'RESCUE', 'GUARD', 'PATROL', 'SCOUT',
            'MILITARY', 'NAVY', 'ARMY', 'MARINES', 'AIRFORCE', 'COAST',
            'SAM', 'AF1', 'AF2', 'EXEC', 'VIP', 'PRIORITY', 'URGENT',
            'SECRET', 'CLASSIFIED', 'BLACKOUT', 'REDLINE', 'ALPHA', 'BRAVO',
            'CHARLIE', 'DELTA', 'ECHO', 'FOXTROT', 'GOLF', 'HOTEL',
            'GAF', 'GAFTT', 'RAF', 'ROYAL', 'COTAM', 'JAF', 'PLAAF',
            'ROSSIYA', 'RF', 'UAF', 'IDF', 'IAF', 'RCAF'
        ]
        
        # Military ICAO hex ranges
        self.military_icao_ranges = [
            # US Military
            'AE', 'AD', 'AC', 'AB', 'AA',
            # International Military
            '40', '41', '42', '43',  # UK
            '3C', '3D', '3E', '3F',  # Germany
            '78', '79',              # China
            '15', '16', '17',        # Russia
            '86', '87',              # Japan
            'C0', 'C1',              # Canada
            '38', '39', '3A', '3B',  # France
            '7C',                    # Australia
            '73',                    # Israel
        ]
        
        # Comprehensive US Military Bases Database with State Information
        self.military_bases = {
            # CALIFORNIA
            'Edwards AFB': {'lat': 34.9054, 'lon': -117.8839, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Air Force Base'},
            'Travis AFB': {'lat': 38.2626, 'lon': -121.9277, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Air Force Base'},
            'Vandenberg SFB': {'lat': 34.7420, 'lon': -120.5724, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Space Force Base'},
            'March ARB': {'lat': 33.8976, 'lon': -117.2594, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Air Reserve Base'},
            'Beale AFB': {'lat': 39.1361, 'lon': -121.4369, 'country': 'United States', 'state': 'California', 'region': 'North America', 'type': 'Air Force Base'},
            
            # COLORADO
            'Peterson SFB': {'lat': 38.8125, 'lon': -104.7006, 'country': 'United States', 'state': 'Colorado', 'region': 'North America', 'type': 'Space Force Base'},
            'Schriever SFB': {'lat': 38.8051, 'lon': -104.5307, 'country': 'United States', 'state': 'Colorado', 'region': 'North America', 'type': 'Space Force Base'},
            'Cheyenne Mountain': {'lat': 38.7453, 'lon': -104.8464, 'country': 'United States', 'state': 'Colorado', 'region': 'North America', 'type': 'NORAD/USSPACECOM'},
            'Buckley SFB': {'lat': 39.7017, 'lon': -104.7519, 'country': 'United States', 'state': 'Colorado', 'region': 'North America', 'type': 'Space Force Base'},
            
            # MARYLAND
            'Andrews AFB': {'lat': 38.8108, 'lon': -76.8669, 'country': 'United States', 'state': 'Maryland', 'region': 'North America', 'type': 'Air Force Base'},
            
            # NEVADA
            'Nellis AFB': {'lat': 36.2361, 'lon': -115.0342, 'country': 'United States', 'state': 'Nevada', 'region': 'North America', 'type': 'Air Force Base'},
            'Creech AFB': {'lat': 36.5842, 'lon': -115.6719, 'country': 'United States', 'state': 'Nevada', 'region': 'North America', 'type': 'Air Force Base'},
            
            # DELAWARE
            'Dover AFB': {'lat': 39.1296, 'lon': -75.4658, 'country': 'United States', 'state': 'Delaware', 'region': 'North America', 'type': 'Air Force Base'},
            
            # FLORIDA
            'MacDill AFB': {'lat': 27.8492, 'lon': -82.5211, 'country': 'United States', 'state': 'Florida', 'region': 'North America', 'type': 'Air Force Base'},
            'Eglin AFB': {'lat': 30.4833, 'lon': -86.5250, 'country': 'United States', 'state': 'Florida', 'region': 'North America', 'type': 'Air Force Base'},
            'Hurlburt Field': {'lat': 30.4281, 'lon': -86.6897, 'country': 'United States', 'state': 'Florida', 'region': 'North America', 'type': 'Air Force Base'},
            
            # OHIO
            'Wright-Patterson AFB': {'lat': 39.8331, 'lon': -84.0487, 'country': 'United States', 'state': 'Ohio', 'region': 'North America', 'type': 'Air Force Base'},
            
            # NEBRASKA
            'Offutt AFB': {'lat': 41.1183, 'lon': -95.9056, 'country': 'United States', 'state': 'Nebraska', 'region': 'North America', 'type': 'Air Force Base'},
            
            # LOUISIANA
            'Barksdale AFB': {'lat': 32.5017, 'lon': -93.6625, 'country': 'United States', 'state': 'Louisiana', 'region': 'North America', 'type': 'Air Force Base'},
            
            # INTERNATIONAL
            'Ramstein AB': {'lat': 49.4369, 'lon': 7.6003, 'country': 'Germany', 'state': 'Rhineland-Palatinate', 'region': 'Europe', 'type': 'Air Base'},
            'RAF Mildenhall': {'lat': 52.3616, 'lon': 0.4864, 'country': 'United Kingdom', 'state': 'Suffolk', 'region': 'Europe', 'type': 'Royal Air Force Base'},
        }

    async def create_session(self):
        """Create aiohttp session if needed"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()

    def is_military_aircraft(self, aircraft: Dict) -> bool:
        """Check if aircraft matches military patterns"""
        icao24 = aircraft.get('icao24', '').upper()
        callsign = str(aircraft.get('callsign', '')).upper().strip()
        
        # Check ICAO hex ranges
        for range_prefix in self.military_icao_ranges:
            if icao24.startswith(range_prefix):
                return True
        
        # Check callsign patterns
        for pattern in self.military_patterns:
            if pattern in callsign:
                return True
        
        # Check for classified/blank callsigns (often military)
        if not callsign or callsign in ['', 'N/A', 'BLOCKED', 'CLASSIFIED']:
            # Additional checks for likely military ICAO ranges
            if any(icao24.startswith(prefix) for prefix in ['AE', 'AD', 'AC']):
                return True
        
        return False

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

    def get_geographic_location(self, lat: float, lon: float) -> str:
        """Get geographic location description"""
        if not lat or not lon:
            return "Unknown Location"
            
        try:
            # US coordinates
            if 24.396308 <= lat <= 49.384358 and -125.0 <= lon <= -66.93457:
                # Determine US state/region
                if 32.0 <= lat <= 42.0 and -124.0 <= lon <= -114.0:
                    return "California, USA"
                elif 37.0 <= lat <= 41.0 and -109.0 <= lon <= -102.0:
                    return "Colorado, USA"
                elif 38.0 <= lat <= 40.0 and -77.0 <= lon <= -75.0:
                    return "Maryland/Delaware, USA"
                elif 35.0 <= lat <= 37.5 and -116.0 <= lon <= -114.0:
                    return "Nevada, USA"
                elif 25.0 <= lat <= 31.0 and -87.5 <= lon <= -80.0:
                    return "Florida, USA"
                else:
                    return "Continental United States"
            
            # International locations
            elif 49.0 <= lat <= 55.0 and 6.0 <= lon <= 8.0:
                return "Germany, Europe"
            elif 50.0 <= lat <= 55.0 and -2.0 <= lon <= 2.0:
                return "United Kingdom, Europe"
            elif 30.0 <= lat <= 40.0 and 110.0 <= lon <= 125.0:
                return "China, Asia"
            elif 55.0 <= lat <= 70.0 and 30.0 <= lon <= 170.0:
                return "Russia, Asia/Europe"
            else:
                return f"International ({lat:.1f}°, {lon:.1f}°)"
                
        except Exception:
            return "Unknown Location"

    def get_security_level(self, callsign: str, model: str) -> str:
        """Get security level classification"""
        callsign_upper = callsign.upper()
        
        if any(pattern in callsign_upper for pattern in ['AF1', 'AF2', 'SAM', 'CLASSIFIED']):
            return "🔴 TOP SECRET"
        elif any(pattern in callsign_upper for pattern in ['GHOST', 'SHADOW', 'SPECTRE']):
            return "🟠 SECRET"
        elif any(pattern in callsign_upper for pattern in ['CONVOY', 'REACH', 'SPAR']):
            return "🟡 CONFIDENTIAL"
        elif any(pattern in callsign_upper for pattern in ['PATROL', 'GUARD', 'RESCUE']):
            return "🟢 RESTRICTED"
        else:
            return "⚪ UNCLASSIFIED"

    def get_mission_category(self, callsign: str, model: str, operation_type: str) -> str:
        """Get mission category classification"""
        callsign_upper = callsign.upper()
        
        if "Presidential" in operation_type:
            return "🏛️ VIP TRANSPORT"
        elif "Strategic Transport" in operation_type:
            return "📦 STRATEGIC AIRLIFT"
        elif "Refueling" in operation_type:
            return "⛽ AERIAL REFUELING"
        elif "Combat" in operation_type:
            return "⚔️ COMBAT OPERATIONS"
        elif "Medical" in operation_type or "Rescue" in operation_type:
            return "🚑 MEDICAL/RESCUE"
        elif "Intelligence" in operation_type or "Reconnaissance" in operation_type:
            return "🕵️ INTELLIGENCE"
        elif "Training" in operation_type:
            return "🎯 TRAINING"
        else:
            return "🎯 GENERAL MILITARY"

    def get_operational_status(self, aircraft: Dict) -> str:
        """Get operational status based on flight data"""
        altitude = aircraft.get('altitude', 0) or 0
        velocity = aircraft.get('velocity', 0) or 0
        
        if altitude > 30000 and velocity > 200:
            return "✈️ EN ROUTE"
        elif altitude < 5000 and velocity < 100:
            return "🛬 APPROACH/DEPARTURE"
        elif altitude == 0 and velocity == 0:
            return "🅿️ GROUND/PARKED"
        else:
            return "🚁 OPERATIONAL"

    def assess_threat_level(self, callsign: str, model: str, operation_type: str) -> str:
        """Assess threat level based on aircraft type and mission"""
        callsign_upper = callsign.upper()
        
        if "Combat" in operation_type or any(pattern in callsign_upper for pattern in ['FIGHTER', 'BOMBER']):
            return "🔴 HIGH"
        elif "Presidential" in operation_type or "SECRET" in callsign_upper:
            return "🟠 ELEVATED"
        elif "Transport" in operation_type or "Refueling" in operation_type:
            return "🟡 MEDIUM"
        elif "Medical" in operation_type or "Rescue" in operation_type:
            return "🟢 LOW"
        else:
            return "⚪ UNKNOWN"

    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in kilometers"""
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371  # Earth's radius in kilometers
        
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c

    def get_nearest_military_base(self, aircraft_lat: float, aircraft_lon: float) -> Tuple[str, float, Dict]:
        """Find nearest military base to aircraft"""
        min_distance = float('inf')
        nearest_base = None
        base_info = {}
        
        for base_name, base_data in self.military_bases.items():
            distance = self.calculate_distance(
                aircraft_lat, aircraft_lon,
                base_data['lat'], base_data['lon']
            )
            
            if distance < min_distance:
                min_distance = distance
                nearest_base = base_name
                base_info = base_data
        
        return nearest_base, min_distance, base_info

    async def send_aircraft_notification(self, aircraft: Dict, manufacturer: str, model: str, callsign: str):
        """Send comprehensive aircraft notification with operation classification and location data"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return
                
            channel = guild.get_channel(1398434597968019547)  # vessel-tracking
            if not channel:
                return

            # Aircraft data
            icao24 = aircraft.get('icao24', 'Unknown')
            lat = aircraft.get('latitude', 0)
            lon = aircraft.get('longitude', 0)
            altitude = aircraft.get('altitude', 0) or 0
            velocity = aircraft.get('velocity', 0) or 0
            heading = aircraft.get('heading', 0) or 0
            vertical_rate = aircraft.get('vertical_rate', 0) or 0
            
            # Get comprehensive classifications
            operation_type = self.classify_operation_type(aircraft, callsign, manufacturer, model)
            geographic_location = self.get_geographic_location(lat, lon)
            security_level = self.get_security_level(callsign, model)
            mission_category = self.get_mission_category(callsign, model, operation_type)
            operational_status = self.get_operational_status(aircraft)
            threat_level = self.assess_threat_level(callsign, model, operation_type)
            
            # Get nearest military base
            nearest_base, distance, base_info = self.get_nearest_military_base(lat, lon) if lat and lon else ("Unknown", 0, {})
            
            # Create comprehensive embed
            embed = discord.Embed(
                title="🚁 MILITARY AIRCRAFT DETECTED",
                description=f"**{manufacturer} {model}**",
                color=0xff0000,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Aircraft Information
            embed.add_field(
                name="📡 Aircraft Information",
                value=(
                    f"**Callsign:** {callsign}\n"
                    f"**Registration:** {aircraft.get('registration', icao24)}\n"
                    f"**Manufacturer:** {manufacturer}\n"
                    f"**Model:** {model}\n"
                    f"**Category:** Military\n"
                    f"**Operation:** {operation_type}\n"
                    f"**Security Level:** {security_level}\n"
                    f"**Mission Type:** {mission_category}"
                ),
                inline=False
            )
            
            # Geographic Location
            embed.add_field(
                name="🌍 Geographic Location",
                value=geographic_location,
                inline=True
            )
            
            # Flight Data
            embed.add_field(
                name="🗺️ Flight Data", 
                value=(
                    f"**Location:** {lat:.4f}, {lon:.4f}\n"
                    f"**Altitude:** {altitude:,} ft\n"
                    f"**Speed:** {velocity:.0f} kts\n"
                    f"**Heading:** {heading:.0f}°"
                ),
                inline=True
            )
            
            # Operational Status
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
            
            # Military Base Proximity (if within reasonable distance)
            if lat and lon and nearest_base and distance < 200:
                embed.add_field(
                    name="🏭 Military Base Proximity",
                    value=(
                        f"**Nearest Base:** {nearest_base}\n"
                        f"**Distance:** {distance:.1f} km\n"
                        f"**Base Type:** {base_info.get('type', 'Unknown')}\n"
                        f"**Location:** {base_info.get('state', 'Unknown')}, {base_info.get('country', 'Unknown')}"
                    ),
                    inline=False
                )
            
            # Add footer
            embed.set_footer(
                text=f"Enhanced Military Tracker • Detection #{self.check_count}",
                icon_url="https://cdn.discordapp.com/attachments/872042429472178211/1328948377810894858/military_icon.png"
            )
            
            await channel.send(embed=embed)
            logger.info(f"Sent comprehensive notification for {manufacturer} {model} ({callsign}) - {operation_type}")
            
        except Exception as e:
            logger.error(f"Error sending notification: {e}")

    async def run_monitoring_cycle(self) -> bool:
        """Run one monitoring cycle"""
        try:
            self.check_count += 1
            logger.info(f"Starting monitoring cycle #{self.check_count}")
            
            # Get aircraft data
            all_aircraft = await self.get_all_aircraft_data()
            
            if not all_aircraft:
                logger.warning("No aircraft data received")
                return False
            
            # Detect military aircraft
            detected_aircraft = []
            for aircraft in all_aircraft:
                if self.is_military_aircraft(aircraft):
                    detected_aircraft.append(aircraft)
            
            logger.info(f"Detected {len(detected_aircraft)} military aircraft from {len(all_aircraft)} total")
            
            # Send notifications for detected aircraft (limit to prevent spam)
            notification_count = 0
            for aircraft in detected_aircraft[:15]:  # Limit to 15 per cycle
                # Create unique hash for deduplication
                aircraft_hash = hashlib.md5(
                    f"{aircraft.get('icao24', '')}{aircraft.get('callsign', '')}{int(time.time() // 300)}".encode()
                ).hexdigest()
                
                if aircraft_hash not in self.detected_hashes:
                    self.detected_hashes.add(aircraft_hash)
                    
                    # Clean old hashes (keep only last hour)
                    if len(self.detected_hashes) > 500:
                        self.detected_hashes.clear()
                    
                    await self.send_aircraft_notification(
                        aircraft,
                        "Unknown Manufacturer",
                        "Military Aircraft",
                        aircraft.get('callsign', 'CLASSIFIED')
                    )
                    
                    notification_count += 1
                    await asyncio.sleep(2)  # Prevent rate limiting
            
            logger.info(f"Sent {notification_count} notifications")
            return True
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            return False

    async def get_all_aircraft_data(self) -> List[Dict]:
        """Get aircraft data from OpenSky Network"""
        try:
            if self.session is None:
                await self.create_session()
            
            async with self.session.get(self.opensky_api_url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and 'states' in data and data['states']:
                        aircraft_list = []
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
                                aircraft_list.append(aircraft)
                        
                        logger.info(f"Retrieved {len(aircraft_list)} aircraft from OpenSky")
                        return aircraft_list
                else:
                    logger.warning(f"OpenSky API error: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error fetching aircraft data: {e}")
        
        return []

async def main():
    """Main function"""
    try:
        # Set up Discord bot
        intents = discord.Intents.default()
        intents.message_content = True
        bot = discord.Client(intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"Enhanced Military Tracker connected as {bot.user}")
            
            # Initialize tracker
            tracker = EnhancedMilitaryTracker(bot)
            
            # Send startup notification
            guild = bot.get_guild(872042429472178208)
            if guild:
                channel = guild.get_channel(1328948377810894858)  # council-decrees
                if channel and hasattr(channel, 'send'):
                    embed = discord.Embed(
                        title="✈️ Enhanced Military Tracker Restored",
                        description="Original implementation with operation classification and location data",
                        color=0x2f3136
                    )
                    embed.add_field(
                        name="🎯 Original Features Restored",
                        value=(
                            "• Operation type classification\n"
                            "• Geographic location data\n"
                            "• Security level assessment\n"
                            "• Mission category identification\n"
                            "• Military base proximity detection\n"
                            "• Comprehensive operational status\n"
                            "• Threat level assessment"
                        ),
                        inline=False
                    )
                    await channel.send(embed=embed)
            
            # Main monitoring loop
            while True:
                try:
                    success = await tracker.run_monitoring_cycle()
                    
                    if success:
                        await asyncio.sleep(120)  # 2-minute interval
                    else:
                        await asyncio.sleep(300)  # 5-minute interval on error
                        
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
    asyncio.run(main())