#!/usr/bin/env python3
"""
Enhanced Military Flight Tracker - Original Working Version
Real-time monitoring with comprehensive embed data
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
    """Enhanced military tracker with comprehensive embed data"""
    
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
        
        # Military bases database
        self.military_bases = {
            'Andrews AFB': {'lat': 38.8108, 'lon': -76.8669, 'country': 'United States', 'state': 'Maryland'},
            'Edwards AFB': {'lat': 34.9054, 'lon': -117.8839, 'country': 'United States', 'state': 'California'},
            'Nellis AFB': {'lat': 36.2361, 'lon': -115.0342, 'country': 'United States', 'state': 'Nevada'},
            'Dover AFB': {'lat': 39.1296, 'lon': -75.4658, 'country': 'United States', 'state': 'Delaware'},
            'Travis AFB': {'lat': 38.2626, 'lon': -121.9277, 'country': 'United States', 'state': 'California'},
            'MacDill AFB': {'lat': 27.8492, 'lon': -82.5211, 'country': 'United States', 'state': 'Florida'},
            'Peterson SFB': {'lat': 38.8125, 'lon': -104.7006, 'country': 'United States', 'state': 'Colorado'},
            'Wright-Patterson AFB': {'lat': 39.8331, 'lon': -84.0487, 'country': 'United States', 'state': 'Ohio'},
            'Ramstein AB': {'lat': 49.4369, 'lon': 7.6003, 'country': 'Germany', 'state': 'Rhineland-Palatinate'},
            'RAF Mildenhall': {'lat': 52.3616, 'lon': 0.4864, 'country': 'United Kingdom', 'state': 'Suffolk'},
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

    def classify_security_level(self, aircraft: Dict) -> str:
        """Classify security level based on patterns"""
        callsign = str(aircraft.get('callsign', '')).upper().strip()
        icao24 = aircraft.get('icao24', '').upper()
        
        # Top Secret
        if any(pattern in callsign for pattern in ['AF1', 'AF2', 'SAM', 'EXEC', 'CLASSIFIED', 'BLACKOUT']):
            return "🔴 TOP SECRET"
        
        # Secret
        if any(pattern in callsign for pattern in ['GHOST', 'SHADOW', 'SPECTRE', 'SECRET', 'REDLINE']):
            return "🟠 SECRET"
        
        # Confidential
        if any(pattern in callsign for pattern in ['CONVOY', 'REACH', 'SPAR', 'MILITARY']):
            return "🟡 CONFIDENTIAL"
        
        # Restricted
        if any(pattern in callsign for pattern in ['PATROL', 'GUARD', 'RESCUE', 'MEDEVAC']):
            return "🟢 RESTRICTED"
        
        # Unclassified (but still military)
        return "⚪ UNCLASSIFIED"

    def classify_mission_type(self, aircraft: Dict) -> str:
        """Classify mission type based on patterns"""
        callsign = str(aircraft.get('callsign', '')).upper().strip()
        
        if any(pattern in callsign for pattern in ['AF1', 'AF2', 'SAM', 'EXEC']):
            return "🏛️ VIP TRANSPORT"
        elif any(pattern in callsign for pattern in ['CONVOY', 'REACH']):
            return "📦 STRATEGIC TRANSPORT"
        elif any(pattern in callsign for pattern in ['SHELL', 'COPPER', 'TEXACO', 'TANKER']):
            return "⛽ AERIAL REFUELING"
        elif any(pattern in callsign for pattern in ['RAPTOR', 'VIPER', 'EAGLE']):
            return "⚔️ FIGHTER OPERATIONS"
        elif any(pattern in callsign for pattern in ['BONE', 'SPIRIT', 'BUFF']):
            return "💥 BOMBER OPERATIONS"
        elif any(pattern in callsign for pattern in ['LIFEGUARD', 'MEDEVAC', 'RESCUE']):
            return "🚑 MEDICAL/RESCUE"
        elif any(pattern in callsign for pattern in ['PATROL', 'SCOUT', 'GUARD']):
            return "🛡️ PATROL/SURVEILLANCE"
        elif any(pattern in callsign for pattern in ['GHOST', 'SHADOW', 'SPECTRE']):
            return "🥷 SPECIAL OPERATIONS"
        else:
            return "🎯 GENERAL MILITARY"

    def get_threat_assessment(self, aircraft: Dict) -> str:
        """Assess potential threat level"""
        callsign = str(aircraft.get('callsign', '')).upper().strip()
        altitude = aircraft.get('altitude', 0) or 0
        velocity = aircraft.get('velocity', 0) or 0
        
        # High threat indicators
        if any(pattern in callsign for pattern in ['FIGHTER', 'BOMBER', 'STRIKE', 'ATTACK']):
            return "🔴 HIGH"
        
        # Medium threat indicators
        if altitude > 35000 or velocity > 250:
            return "🟡 MEDIUM"
        
        # Low threat (transport, rescue, etc.)
        if any(pattern in callsign for pattern in ['TRANSPORT', 'CARGO', 'RESCUE', 'MEDEVAC']):
            return "🟢 LOW"
        
        return "⚪ UNKNOWN"

    async def send_aircraft_notification(self, aircraft: Dict, manufacturer: str = "Unknown", model: str = "Unknown Aircraft", callsign: str = "CLASSIFIED"):
        """Send comprehensive aircraft notification with rich embed data"""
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
            
            # Get nearest military base
            nearest_base, distance, base_info = self.get_nearest_military_base(lat, lon) if lat and lon else ("Unknown", 0, {})
            
            # Classifications
            security_level = self.classify_security_level(aircraft)
            mission_type = self.classify_mission_type(aircraft)
            threat_level = self.get_threat_assessment(aircraft)
            
            # Create comprehensive embed
            embed = discord.Embed(
                title=f"🚁 MILITARY AIRCRAFT DETECTED",
                description=f"**{manufacturer} {model}**\n`{callsign}` • `{icao24}`",
                color=0xFF0000,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Flight Information
            embed.add_field(
                name="✈️ Flight Information",
                value=(
                    f"**Callsign:** `{callsign}`\n"
                    f"**ICAO24:** `{icao24}`\n"
                    f"**Altitude:** {altitude:,.0f} ft\n"
                    f"**Speed:** {velocity:.0f} m/s ({velocity * 1.944:.0f} knots)\n"
                    f"**Heading:** {heading:.0f}°\n"
                    f"**Vertical Rate:** {vertical_rate:.1f} m/s"
                ),
                inline=True
            )
            
            # Security & Mission Classification
            embed.add_field(
                name="🔒 Classification",
                value=(
                    f"**Security Level:** {security_level}\n"
                    f"**Mission Type:** {mission_type}\n"
                    f"**Threat Assessment:** {threat_level}\n"
                    f"**Operational Status:** ACTIVE"
                ),
                inline=True
            )
            
            # Location & Military Base Proximity
            if lat and lon and nearest_base:
                location_text = f"**Coordinates:** {lat:.4f}, {lon:.4f}\n"
                if distance < 200:  # Within 200km of military base
                    location_text += (
                        f"**Nearest Base:** {nearest_base}\n"
                        f"**Distance:** {distance:.1f} km\n"
                        f"**Base Location:** {base_info.get('state', 'Unknown')}, {base_info.get('country', 'Unknown')}"
                    )
                else:
                    location_text += "**Status:** En Route/Transit"
                
                embed.add_field(
                    name="📍 Location & Proximity",
                    value=location_text,
                    inline=False
                )
            
            # Aircraft Specifications
            embed.add_field(
                name="🛩️ Aircraft Specifications",
                value=(
                    f"**Manufacturer:** {manufacturer}\n"
                    f"**Model:** {model}\n"
                    f"**Category:** Military Aircraft\n"
                    f"**Registration:** {icao24}"
                ),
                inline=True
            )
            
            # Operational Context
            embed.add_field(
                name="⚡ Operational Context",
                value=(
                    f"**Detection Time:** {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}\n"
                    f"**Detection Source:** OpenSky Network\n"
                    f"**Monitoring Status:** Real-time\n"
                    f"**Data Confidence:** High"
                ),
                inline=True
            )
            
            # Add footer
            embed.set_footer(
                text=f"Enhanced Military Tracker • Detection #{self.check_count}",
                icon_url="https://cdn.discordapp.com/attachments/872042429472178211/1328948377810894858/military_icon.png"
            )
            
            await channel.send(embed=embed)
            logger.info(f"Sent comprehensive notification for {manufacturer} {model} ({callsign})")
            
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
            for aircraft in detected_aircraft[:10]:  # Limit to 10 per cycle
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
                        title="✈️ Enhanced Military Tracker Online",
                        description="Comprehensive military aircraft monitoring with rich embed data",
                        color=0x2f3136
                    )
                    embed.add_field(
                        name="🎯 Capabilities",
                        value=(
                            "• Comprehensive aircraft classification\n"
                            "• Security level assessment\n"
                            "• Mission type identification\n"
                            "• Military base proximity detection\n"
                            "• Threat assessment analysis\n"
                            "• Real-time operational status"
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