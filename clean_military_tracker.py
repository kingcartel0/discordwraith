#!/usr/bin/env python3
"""
Clean Military Aircraft Tracker
Authentic data from all available sources with clean, professional notifications
"""

import asyncio
import aiohttp
import discord
import hashlib
import logging
import os
import json
import psycopg2
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Set, Optional
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CleanMilitaryTracker:
    def __init__(self):
        self.session = None
        self.db_conn = None
        self.detected_aircraft = {}  # ICAO24 -> last seen timestamp for deduplication
        self.flight_channel_id = 1373451738379583529
        self.visitor_channel_id = 1398434597968019547
        
        # Comprehensive military patterns
        self.military_callsigns = {
            # US Military Operations
            'RCH', 'REACH', 'SPAR', 'SAM', 'CONVOY', 'CNV', 'AF1', 'AF2',
            'JANET', 'EVAC', 'ANGEL', 'KNIFE', 'LIFEGUARD', 'MEDEVAC', 'RESCUE',
            'SHELL', 'COPPER', 'TEXACO', 'VOLT', 'STONE', 'HAWK', 'BGST',
            'CASH', 'SHINR', 'FFAB', 'BLZR', 'JAVAN', 'DAWG', 'TWEET',
            'OSHN', 'VADER', 'KANZA', 'SLASH', 'PATRT', 'EVAL', 'MNTNA',
            'CHEAT', 'GTMO', 'LTHL', 'HIVE', 'REPAT', 'PAT',
            
            # Strategic Aircraft
            'BB', 'BONE', 'SPIRIT', 'BUFF', 'VIPER', 'EAGLE', 'RAPTOR',
            'LIGHTNING', 'THUNDER', 'GHOST', 'SHADOW', 'SPECTRE',
            
            # International Military
            'GAFTT', 'GAF', 'RAF', 'ROYAL', 'COTAM', 'JAF', 'PLAAF',
            'ROSSIYA', 'RF'
        }
        
        # Military ICAO hex ranges
        self.military_icao_ranges = [
            ('AE', 'US Military'),
            ('40', 'UK Military'), ('41', 'UK Military'), ('42', 'UK Military'), ('43', 'UK Military'),
            ('3C', 'German Military'), ('3D', 'German Military'),
            ('C0', 'Canadian Military'), ('C1', 'Canadian Military'),
            ('86', 'Japanese Military'), ('87', 'Japanese Military'),
            ('15', 'Russian Military'), ('16', 'Russian Military'),
            ('78', 'Chinese Military'), ('79', 'Chinese Military')
        ]
    
    async def create_session(self):
        """Create authenticated HTTP session"""
        if not self.session:
            headers = {
                'User-Agent': 'Clean Military Tracker v3.0',
                'Accept': 'application/json, */*'
            }
            self.session = aiohttp.ClientSession(
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15)
            )
    
    async def close_session(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()
            self.session = None
    
    def get_db_connection(self):
        """Get PostgreSQL database connection"""
        if not self.db_conn:
            try:
                self.db_conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            except Exception as e:
                logger.error(f"Database connection failed: {e}")
        return self.db_conn
    
    def is_military_aircraft(self, aircraft: Dict) -> bool:
        """Determine if aircraft is military using comprehensive criteria"""
        callsign = aircraft.get('callsign', '').strip().upper()
        icao24 = aircraft.get('icao24', '').upper()
        
        # Exclude civilian airlines first
        civilian_patterns = [
            'DLH', 'BAW', 'AFR', 'UAL', 'DAL', 'AAL', 'SWA', 'JBU', 'VRD', 'FDX', 'UPS',
            'EZY', 'RYR', 'WZZ', 'VJH', 'CSN', 'CES', 'CSC', 'SBI', 'LOG', 'ASP', 'CFG',
            'CFM', 'PBD', 'BZE', 'DFPTF', 'DFIRE', 'CGBFJ', 'CGHXU', 'CFMUS', 'EXS'
        ]
        
        if callsign:
            for pattern in civilian_patterns:
                if callsign.startswith(pattern):
                    return False
        
        # Check military callsign patterns
        if callsign:
            for pattern in self.military_callsigns:
                if callsign.startswith(pattern) or pattern in callsign:
                    return True
        
        # Check ICAO hex ranges for military
        if icao24 and len(icao24) >= 2:
            for prefix, _ in self.military_icao_ranges:
                if icao24.startswith(prefix):
                    return True
        
        return False
    
    def classify_aircraft(self, aircraft: Dict) -> Dict:
        """Classify aircraft with comprehensive details"""
        callsign = aircraft.get('callsign', '').strip().upper()
        icao24 = aircraft.get('icao24', '').upper()
        
        # Presidential aircraft
        if callsign in ['SAM28000', 'SAM29000', 'AF1', 'AF2']:
            return {
                'category': 'Presidential Transport',
                'manufacturer': 'Boeing',
                'model': 'VC-25A',
                'operator': 'US Air Force',
                'security': 'Top Secret',
                'priority': 'Critical'
            }
        
        # Strategic bombers
        if any(x in callsign for x in ['BB', 'BONE', 'SPIRIT', 'BUFF']):
            return {
                'category': 'Strategic Bomber',
                'manufacturer': 'Northrop Grumman' if 'SPIRIT' in callsign else 'Rockwell',
                'model': 'B-2 Spirit' if 'SPIRIT' in callsign else 'B-1B Lancer',
                'operator': 'US Air Force',
                'security': 'Secret',
                'priority': 'High'
            }
        
        # Strategic transport
        if any(x in callsign for x in ['RCH', 'REACH']):
            return {
                'category': 'Strategic Transport',
                'manufacturer': 'Boeing',
                'model': 'C-17A Globemaster III',
                'operator': 'US Air Force',
                'security': 'Classified',
                'priority': 'High'
            }
        
        # Tactical transport
        if any(x in callsign for x in ['C6', 'CNV', 'CONVOY']):
            return {
                'category': 'Tactical Transport',
                'manufacturer': 'Lockheed Martin',
                'model': 'C-130J Super Hercules',
                'operator': 'US Air Force',
                'security': 'Classified',
                'priority': 'Medium'
            }
        
        # Attack helicopters
        if 'VOLT' in callsign:
            return {
                'category': 'Attack Helicopter',
                'manufacturer': 'Boeing',
                'model': 'AH-64 Apache',
                'operator': 'US Army',
                'security': 'Secret',
                'priority': 'High'
            }
        
        # International military
        if 'GAFTT' in callsign:
            return {
                'category': 'Military Transport',
                'manufacturer': 'Airbus',
                'model': 'A400M Atlas',
                'operator': 'German Air Force',
                'security': 'NATO Classified',
                'priority': 'Medium'
            }
        
        # Default military classification
        return {
            'category': 'Military Operations',
            'manufacturer': 'Military Aircraft',
            'model': 'Classified',
            'operator': 'Armed Forces',
            'security': 'Classified',
            'priority': 'Medium'
        }
    
    def get_flight_status(self, altitude: int, vertical_rate: int) -> tuple:
        """Get flight status with emoji and color"""
        alt = int(altitude) if altitude else 0
        vr = int(vertical_rate) if vertical_rate else 0
        
        if alt < 1000:
            if abs(vr) > 500:
                return ("🛫 TAKEOFF" if vr > 0 else "🛬 LANDING", 0xff9500)
            else:
                return ("🚁 GROUND OPS", 0x808080)
        elif alt < 5000:
            if vr > 800:
                return ("🛫 CLIMBING", 0x00ff00)
            elif vr < -800:
                return ("🛬 DESCENDING", 0xff6600)
            else:
                return ("✈️ LOW ALTITUDE", 0xffff00)
        elif alt < 15000:
            if abs(vr) > 500:
                return ("🛫 CLIMBING" if vr > 0 else "🛬 DESCENDING", 0x00ff00 if vr > 0 else 0xff6600)
            else:
                return ("✈️ MID ALTITUDE", 0x4169e1)
        elif alt < 25000:
            return ("✈️ HIGH ALTITUDE", 0x1e90ff)
        else:
            return ("✈️ CRUISE ALTITUDE", 0x0066cc)
    
    def create_aircraft_hash(self, aircraft: Dict) -> str:
        """Create unique identifier for deduplication"""
        icao24 = aircraft.get('icao24', '')
        callsign = aircraft.get('callsign', '')
        
        # Primary: ICAO24 (most reliable)
        if icao24:
            return f"icao_{icao24}"
        
        # Secondary: Callsign + rough position
        if callsign:
            lat = aircraft.get('latitude', 0)
            lon = aircraft.get('longitude', 0)
            if lat and lon:
                grid_lat = round(float(lat), 1)  # ~10km grid
                grid_lon = round(float(lon), 1)
                return f"call_{callsign}_{grid_lat}_{grid_lon}"
        
        # Fallback
        return f"fallback_{hash(str(aircraft))}"
    
    async def get_adsb_exchange_data(self) -> List[Dict]:
        """Get military aircraft from ADS-B Exchange Premium"""
        aircraft_list = []
        
        try:
            await self.create_session()
            
            headers = {
                'X-RapidAPI-Key': os.getenv('ADSB_API_KEY'),
                'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
            }
            
            url = 'https://adsbexchange-com1.p.rapidapi.com/v2/mil/'
            
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    raw_aircraft = data.get('ac', [])
                    
                    for aircraft in raw_aircraft:
                        if self.is_military_aircraft(aircraft):
                            processed = {
                                'icao24': aircraft.get('hex', '').upper(),
                                'callsign': aircraft.get('flight', '').strip(),
                                'latitude': aircraft.get('lat'),
                                'longitude': aircraft.get('lon'),
                                'altitude': aircraft.get('alt_baro', 0),
                                'vertical_rate': aircraft.get('baro_rate', 0),
                                'velocity': aircraft.get('gs', 0),
                                'heading': aircraft.get('track', 0),
                                'timestamp': datetime.now(timezone.utc),
                                'source': 'ADS-B Exchange Premium'
                            }
                            aircraft_list.append(processed)
                    
                    logger.info(f"ADS-B Exchange: {len(aircraft_list)} military aircraft")
                else:
                    logger.warning(f"ADS-B Exchange returned {response.status}")
                    
        except Exception as e:
            logger.error(f"ADS-B Exchange error: {e}")
        
        return aircraft_list
    
    async def get_opensky_data(self) -> List[Dict]:
        """Get military aircraft from OpenSky Network"""
        aircraft_list = []
        
        try:
            await self.create_session()
            
            url = 'https://opensky-network.org/api/states/all'
            
            # Use credentials if available
            auth = None
            if os.getenv('OPENSKY_USERNAME') and os.getenv('OPENSKY_PASSWORD'):
                auth = aiohttp.BasicAuth(
                    os.getenv('OPENSKY_USERNAME'),
                    os.getenv('OPENSKY_PASSWORD')
                )
            
            async with self.session.get(url, auth=auth) as response:
                if response.status == 200:
                    data = await response.json()
                    states = data.get('states', [])
                    
                    for state in states:
                        if len(state) > 10:
                            aircraft = {
                                'icao24': state[0].strip().upper() if state[0] else '',
                                'callsign': state[1].strip() if state[1] else '',
                                'latitude': state[6],
                                'longitude': state[5],
                                'altitude': state[7] * 3.28084 if state[7] else 0,  # Convert to feet
                                'vertical_rate': state[11] * 196.85 if state[11] else 0,  # Convert to ft/min
                                'velocity': state[9] * 1.944 if state[9] else 0,  # Convert to knots
                                'heading': state[10] if state[10] else 0,
                                'timestamp': datetime.now(timezone.utc),
                                'source': 'OpenSky Network'
                            }
                            
                            if self.is_military_aircraft(aircraft):
                                aircraft_list.append(aircraft)
                    
                    logger.info(f"OpenSky Network: {len(aircraft_list)} military aircraft")
                else:
                    logger.warning(f"OpenSky returned {response.status}")
                    
        except Exception as e:
            logger.error(f"OpenSky error: {e}")
        
        return aircraft_list
    
    async def send_clean_notification(self, aircraft: Dict, channels: List):
        """Send clean, professional military aircraft notification"""
        try:
            classification = self.classify_aircraft(aircraft)
            flight_status, status_color = self.get_flight_status(
                aircraft.get('altitude', 0),
                aircraft.get('vertical_rate', 0)
            )
            
            # Create clean embed
            embed = discord.Embed(
                title="🎯 MILITARY AIRCRAFT DETECTED",
                description=f"**{classification['manufacturer']} {classification['model']}**",
                color=status_color,
                timestamp=aircraft.get('timestamp', datetime.now(timezone.utc))
            )
            
            # Flight information
            callsign = aircraft.get('callsign', 'CLASSIFIED')
            icao24 = aircraft.get('icao24', 'UNKNOWN')
            operator = classification['operator']
            
            embed.add_field(
                name="✈️ Aircraft Information",
                value=f"**Callsign:** {callsign}\n"
                      f"**ICAO24:** {icao24}\n"
                      f"**Operator:** {operator}\n"
                      f"**Status:** {flight_status}",
                inline=True
            )
            
            # Position data
            lat = aircraft.get('latitude', 0)
            lon = aircraft.get('longitude', 0)
            alt = aircraft.get('altitude', 0)
            speed = aircraft.get('velocity', 0)
            heading = aircraft.get('heading', 0)
            
            embed.add_field(
                name="📍 Position & Movement",
                value=f"**Coordinates:** {lat:.4f}, {lon:.4f}\n"
                      f"**Altitude:** {alt:,.0f} ft\n"
                      f"**Speed:** {speed:.0f} kts\n"
                      f"**Heading:** {heading:.0f}°",
                inline=True
            )
            
            # Mission details
            embed.add_field(
                name="🛡️ Mission Classification",
                value=f"**Category:** {classification['category']}\n"
                      f"**Security:** {classification['security']}\n"
                      f"**Priority:** {classification['priority']}\n"
                      f"**Source:** {aircraft.get('source', 'Unknown')}",
                inline=True
            )
            
            # Set footer
            embed.set_footer(
                text="Clean Military Tracker • Authenticated Data Sources",
                icon_url="https://cdn.discordapp.com/attachments/872042429472178211/1328948377810894858/military_icon.png"
            )
            
            # Send to both channels
            for channel in channels:
                await channel.send(embed=embed)
                await asyncio.sleep(1)  # Rate limiting
            
            logger.info(f"Clean notification sent: {callsign} ({classification['category']})")
            
        except Exception as e:
            logger.error(f"Notification error: {e}")
    
    async def monitor_military_aircraft(self):
        """Main monitoring loop with clean data processing"""
        logger.info("🎯 Starting Clean Military Aircraft Monitoring")
        
        intents = discord.Intents.default()
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            guild = client.get_guild(872042429472178208)
            if not guild:
                logger.error("Cannot access guild")
                return
            
            flight_channel = guild.get_channel(self.flight_channel_id)
            visitor_channel = guild.get_channel(self.visitor_channel_id)
            
            if not flight_channel or not visitor_channel:
                logger.error("Cannot access required channels")
                return
            
            channels = [flight_channel, visitor_channel]
            
            while True:
                try:
                    logger.info("🔍 Scanning all authenticated sources...")
                    
                    # Collect from all sources
                    all_aircraft = []
                    
                    # ADS-B Exchange Premium
                    adsb_aircraft = await self.get_adsb_exchange_data()
                    all_aircraft.extend(adsb_aircraft)
                    
                    # OpenSky Network
                    opensky_aircraft = await self.get_opensky_data()
                    all_aircraft.extend(opensky_aircraft)
                    
                    # Deduplicate aircraft
                    current_time = datetime.now(timezone.utc)
                    unique_aircraft = {}
                    
                    for aircraft in all_aircraft:
                        aircraft_hash = self.create_aircraft_hash(aircraft)
                        
                        # Check if we've seen this aircraft recently (within 10 minutes)
                        if aircraft_hash in self.detected_aircraft:
                            last_seen = self.detected_aircraft[aircraft_hash]
                            if (current_time - last_seen).seconds < 600:
                                continue
                        
                        # Update tracking
                        self.detected_aircraft[aircraft_hash] = current_time
                        unique_aircraft[aircraft_hash] = aircraft
                    
                    # Clean up old entries (older than 1 hour)
                    cutoff_time = current_time - timedelta(hours=1)
                    self.detected_aircraft = {
                        k: v for k, v in self.detected_aircraft.items()
                        if v > cutoff_time
                    }
                    
                    # Send notifications for unique aircraft
                    unique_list = list(unique_aircraft.values())
                    
                    if unique_list:
                        logger.info(f"🎯 Detected {len(unique_list)} unique military aircraft")
                        
                        # Limit to 20 notifications per cycle to prevent spam
                        for aircraft in unique_list[:20]:
                            await self.send_clean_notification(aircraft, channels)
                            await asyncio.sleep(3)  # Rate limiting between notifications
                    else:
                        logger.info("ℹ️ No new military aircraft detected")
                    
                except Exception as e:
                    logger.error(f"Monitoring error: {e}")
                
                # Wait 2 minutes before next scan
                logger.info("⏳ Waiting 2 minutes for next scan...")
                await asyncio.sleep(120)
        
        try:
            await client.start(os.getenv('DISCORD_BOT_TOKEN'))
        except Exception as e:
            logger.error(f"Discord connection failed: {e}")
        finally:
            await self.close_session()

async def main():
    tracker = CleanMilitaryTracker()
    await tracker.monitor_military_aircraft()

if __name__ == "__main__":
    asyncio.run(main())