#!/usr/bin/env python3
"""
Clean Military Aircraft Tracker with deduplication and enhanced embeds
"""

import asyncio
import aiohttp
import discord
import hashlib
import logging
import os
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Set
import psycopg2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CleanMilitaryTracker:
    def __init__(self):
        self.session = None
        self.detected_aircraft = {}  # ICAO24 -> aircraft data for deduplication
        self.notification_history = set()  # Track sent notifications
        self.flight_channel_id = 1373451738379583529
        self.visitor_channel_id = 1398434597968019547
        
        # Military patterns
        self.military_callsigns = {
            'RCH', 'REACH', 'SPAR', 'SAM', 'CONVOY', 'CNV', 'JANET', 'PAT', 'REPAT',
            'VOLT', 'STONE', 'HAWK', 'BGST', 'CASH', 'SHINR', 'FFAB', 'BLZR', 'JAVAN',
            'DAWG', 'TWEET', 'OSHN', 'VADER', 'KANZA', 'SLASH', 'PATRT', 'EVAL',
            'MNTNA', 'CHEAT', 'GTMO', 'LTHL', 'HIVE', 'E00', 'C6', 'BB', 'BONE',
            'SPIRIT', 'BUFF', 'VIPER', 'EAGLE', 'RAPTOR', 'LIGHTNING', 'GAFTT',
            'RAF', 'JAF', 'COTAM', 'GAF', 'ROSSIYA', 'RF'
        }
        
        # US Military ICAO hex ranges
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
        """Create HTTP session"""
        if not self.session:
            self.session = aiohttp.ClientSession(
                headers={'User-Agent': 'Military Aircraft Tracker v2.0'}
            )
    
    async def close_session(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()
            self.session = None
    
    def get_flight_status(self, altitude: int, vertical_rate: int) -> tuple:
        """Determine flight status and emoji based on altitude and vertical rate"""
        if altitude < 1000:
            if abs(vertical_rate) > 500:
                return ("🛫 TAKEOFF" if vertical_rate > 0 else "🛬 LANDING", 0xff9500)
            else:
                return ("🚁 GROUND OPS", 0x808080)
        elif altitude < 5000:
            if vertical_rate > 800:
                return ("🛫 CLIMBING", 0x00ff00)
            elif vertical_rate < -800:
                return ("🛬 DESCENDING", 0xff6600)
            else:
                return ("✈️ LOW ALTITUDE", 0xffff00)
        elif altitude < 15000:
            if abs(vertical_rate) > 500:
                return ("🛫 CLIMBING" if vertical_rate > 0 else "🛬 DESCENDING", 0x00ff00 if vertical_rate > 0 else 0xff6600)
            else:
                return ("✈️ MID ALTITUDE", 0x4169e1)
        elif altitude < 25000:
            return ("✈️ HIGH ALTITUDE", 0x1e90ff)
        else:
            return ("✈️ CRUISE ALTITUDE", 0x0066cc)
    
    def is_military_aircraft(self, aircraft: Dict) -> bool:
        """Check if aircraft is military"""
        callsign = aircraft.get('callsign', '').strip()
        icao24 = aircraft.get('icao24', '').upper()
        
        # Check callsign patterns
        if callsign and any(pattern in callsign.upper() for pattern in self.military_callsigns):
            return True
        
        # Check ICAO hex ranges
        if icao24 and len(icao24) >= 2:
            for prefix, _ in self.military_icao_ranges:
                if icao24.startswith(prefix):
                    return True
        
        return False
    
    def get_aircraft_classification(self, aircraft: Dict) -> Dict:
        """Get detailed aircraft classification"""
        callsign = aircraft.get('callsign', '').strip().upper()
        icao24 = aircraft.get('icao24', '').upper()
        
        # Presidential aircraft
        if callsign in ['SAM28000', 'SAM29000', 'AF1', 'AF2']:
            return {
                'type': 'Presidential Transport',
                'manufacturer': 'Boeing',
                'model': 'VC-25A (747-200B)',
                'operator': 'US Air Force',
                'security': 'Top Secret'
            }
        
        # Strategic bombers
        if callsign.startswith(('BB', 'BONE')):
            return {
                'type': 'Strategic Bomber',
                'manufacturer': 'Rockwell',
                'model': 'B-1B Lancer',
                'operator': 'US Air Force',
                'security': 'Secret'
            }
        
        # Transport aircraft
        if callsign.startswith(('RCH', 'REACH')):
            return {
                'type': 'Strategic Transport',
                'manufacturer': 'Boeing',
                'model': 'C-17A Globemaster III',
                'operator': 'US Air Force',
                'security': 'Classified'
            }
        
        # Tactical transport
        if callsign.startswith(('C6', 'CNV', 'CONVOY')):
            return {
                'type': 'Military Transport',
                'manufacturer': 'Lockheed Martin',
                'model': 'C-130J Super Hercules',
                'operator': 'US Air Force',
                'security': 'Classified'
            }
        
        # Attack helicopters
        if callsign.startswith('VOLT'):
            return {
                'type': 'Attack Helicopter',
                'manufacturer': 'Boeing',
                'model': 'AH-64 Apache',
                'operator': 'US Army',
                'security': 'Secret'
            }
        
        # International military
        if callsign.startswith('GAFTT'):
            return {
                'type': 'Military Transport',
                'manufacturer': 'Airbus',
                'model': 'A400M Atlas',
                'operator': 'German Air Force',
                'security': 'NATO Classified'
            }
        
        # Default military classification
        return {
            'type': 'Military Operations',
            'manufacturer': 'Military Aircraft',
            'model': 'Classified Aircraft',
            'operator': 'Armed Forces',
            'security': 'Classified'
        }
    
    def create_aircraft_hash(self, aircraft: Dict) -> str:
        """Create unique hash for aircraft to prevent duplicates"""
        icao24 = aircraft.get('icao24', '')
        callsign = aircraft.get('callsign', '')
        lat = aircraft.get('latitude', 0)
        lon = aircraft.get('longitude', 0)
        
        # Primary: ICAO24 (unique aircraft identifier)
        if icao24:
            return f"icao_{icao24}"
        
        # Secondary: Callsign + approximate position (1km grid)
        if callsign and lat and lon:
            grid_lat = round(float(lat), 2)  # ~1km precision
            grid_lon = round(float(lon), 2)
            return f"call_{callsign}_{grid_lat}_{grid_lon}"
        
        # Fallback: Position-based
        if lat and lon:
            return f"pos_{round(float(lat), 3)}_{round(float(lon), 3)}"
        
        return f"unknown_{hash(str(aircraft))}"
    
    async def get_premium_military_aircraft(self) -> List[Dict]:
        """Get military aircraft from premium ADS-B Exchange API"""
        aircraft_list = []
        
        try:
            await self.create_session()
            
            # ADS-B Exchange Premium endpoint
            headers = {
                'X-RapidAPI-Key': os.getenv('ADSB_API_KEY'),
                'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
            }
            
            url = 'https://adsbexchange-com1.p.rapidapi.com/v2/mil/'
            
            async with self.session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as response:
                if response.status == 200:
                    data = await response.json()
                    raw_aircraft = data.get('ac', [])
                    
                    for aircraft in raw_aircraft:
                        if self.is_military_aircraft(aircraft):
                            # Add required fields
                            processed_aircraft = {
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
                            aircraft_list.append(processed_aircraft)
                    
                    logger.info(f"Retrieved {len(aircraft_list)} military aircraft from ADS-B Exchange Premium")
                else:
                    logger.warning(f"ADS-B Exchange returned status {response.status}")
                    
        except Exception as e:
            logger.error(f"Error fetching premium aircraft data: {e}")
        
        return aircraft_list
    
    async def send_enhanced_notification(self, aircraft: Dict, channels: List):
        """Send enhanced military aircraft notification"""
        try:
            classification = self.get_aircraft_classification(aircraft)
            flight_status, status_color = self.get_flight_status(
                aircraft.get('altitude', 0),
                aircraft.get('vertical_rate', 0)
            )
            
            # Create beautiful embed
            embed = discord.Embed(
                title=f"🎯 MILITARY AIRCRAFT DETECTED",
                description=f"**{classification['manufacturer']} {classification['model']}**",
                color=status_color,
                timestamp=aircraft.get('timestamp', datetime.now(timezone.utc))
            )
            
            # Flight information
            embed.add_field(
                name="✈️ Flight Information",
                value=f"**Callsign:** {aircraft.get('callsign', 'CLASSIFIED')}\n"
                      f"**ICAO24:** {aircraft.get('icao24', 'UNKNOWN')}\n"
                      f"**Status:** {flight_status}\n"
                      f"**Operator:** {classification['operator']}",
                inline=True
            )
            
            # Position and movement
            lat = aircraft.get('latitude', 0)
            lon = aircraft.get('longitude', 0)
            alt = aircraft.get('altitude', 0)
            speed = aircraft.get('velocity', 0)
            heading = aircraft.get('heading', 0)
            
            embed.add_field(
                name="📍 Position & Movement",
                value=f"**Coordinates:** {lat:.4f}, {lon:.4f}\n"
                      f"**Altitude:** {alt:,} ft\n"
                      f"**Speed:** {speed} kts\n"
                      f"**Heading:** {heading}°",
                inline=True
            )
            
            # Mission classification
            embed.add_field(
                name="🛡️ Mission Classification",
                value=f"**Operation:** {classification['type']}\n"
                      f"**Security:** {classification['security']}\n"
                      f"**Aircraft Type:** Military\n"
                      f"**Priority:** High",
                inline=True
            )
            
            # Set thumbnail and footer
            embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/872042429472178211/1328948377810894858/military_icon.png")
            embed.set_footer(
                text=f"Clean Military Tracker • {aircraft.get('source', 'Unknown')}",
                icon_url="https://cdn.discordapp.com/attachments/872042429472178211/1328948377810894858/military_icon.png"
            )
            
            # Send to both channels
            for channel in channels:
                await channel.send(embed=embed)
                await asyncio.sleep(1)  # Rate limiting
            
            logger.info(f"Sent enhanced notification for {aircraft.get('callsign', 'CLASSIFIED')} to both channels")
            
        except Exception as e:
            logger.error(f"Error sending enhanced notification: {e}")
    
    async def monitor_clean_military(self):
        """Main monitoring loop with deduplication"""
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
                    logger.info("🔍 Scanning for military aircraft...")
                    
                    # Get fresh aircraft data
                    aircraft_list = await self.get_premium_military_aircraft()
                    
                    # Remove duplicates and old aircraft
                    current_time = datetime.now(timezone.utc)
                    deduplicated_aircraft = {}
                    
                    for aircraft in aircraft_list:
                        aircraft_hash = self.create_aircraft_hash(aircraft)
                        
                        # Skip if we've seen this aircraft recently (within 10 minutes)
                        if aircraft_hash in self.detected_aircraft:
                            last_seen = self.detected_aircraft[aircraft_hash].get('last_seen')
                            if last_seen and (current_time - last_seen).seconds < 600:
                                continue
                        
                        # Update or add aircraft
                        aircraft['last_seen'] = current_time
                        self.detected_aircraft[aircraft_hash] = aircraft
                        deduplicated_aircraft[aircraft_hash] = aircraft
                    
                    # Clean up old aircraft (older than 1 hour)
                    cutoff_time = current_time - timedelta(hours=1)
                    self.detected_aircraft = {
                        k: v for k, v in self.detected_aircraft.items()
                        if v.get('last_seen', cutoff_time) > cutoff_time
                    }
                    
                    # Send notifications for new/updated aircraft
                    unique_aircraft = list(deduplicated_aircraft.values())
                    
                    if unique_aircraft:
                        logger.info(f"🎯 Detected {len(unique_aircraft)} unique military aircraft")
                        
                        # Limit to 25 notifications per cycle
                        for aircraft in unique_aircraft[:25]:
                            await self.send_enhanced_notification(aircraft, channels)
                            await asyncio.sleep(2)  # Rate limiting between notifications
                    else:
                        logger.info("ℹ️ No new military aircraft detected")
                    
                except Exception as e:
                    logger.error(f"Error in military monitoring: {e}")
                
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
    await tracker.monitor_clean_military()

if __name__ == "__main__":
    asyncio.run(main())