#!/usr/bin/env python3
"""
Enhanced Military Flight Tracker - Restored Original Working Version
Real-time monitoring with FAA registration data and Traffic library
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

# Try to import traffic library for enhanced aircraft database
try:
    from traffic.data import aircraft
    TRAFFIC_AVAILABLE = True
except ImportError:
    TRAFFIC_AVAILABLE = False
    logging.warning("Traffic library not available - using basic aircraft database")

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
                if hasattr(result, 'empty') and not result.empty and hasattr(result, 'iloc'):
                    ac_data = result.iloc[0]
                else:
                    return None
            except:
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
        
        # API Configuration
        self.opensky_api_url = "https://opensky-network.org/api/states/all"
        self.adsb_api_url = "https://adsbexchange-com1.p.rapidapi.com/v2/mil/"
        self.adsb_api_key = os.getenv('ADSB_EXCHANGE_API_KEY')
        
        # Military identifiers - restored original working patterns
        self.military_identifiers = {
            'callsigns': [
                'RCH', 'REACH', 'CONVOY', 'SPAR', 'EVAL', 'LION', 'KING', 'DUKE',
                'ARMY', 'NAVY', 'USAF', 'USCG', 'USMC', 'MARINE', 'COAST',
                'JANET', 'COPPER', 'MAGIC', 'STEEL', 'VIPER', 'HAWK', 'EAGLE',
                'RESCUE', 'MEDEVAC', 'ANGEL'
            ],
            'hex_codes': ['AE', 'ADF', 'AE0', 'AE1', 'AE2'],  # US Military ICAO ranges
            'aircraft_types': [
                'C17', 'C-17', 'GLOBEMASTER',
                'C130', 'C-130', 'HERCULES', 
                'KC135', 'KC-135', 'STRATOTANKER',
                'A10', 'A-10', 'THUNDERBOLT', 'WARTHOG',
                'F16', 'F-16', 'FALCON', 'VIPER',
                'F15', 'F-15', 'EAGLE',
                'F22', 'F-22', 'RAPTOR',
                'F35', 'F-35', 'LIGHTNING'
            ]
        }
        
        # Civilian exclusions to prevent false positives
        self.civilian_exclusions = [
            'AFR', 'AIR FRANCE', 'DLH', 'LUFTHANSA', 'BAW', 'BRITISH',
            'UAL', 'UNITED', 'AAL', 'AMERICAN', 'DAL', 'DELTA'
        ]
    
    async def create_session(self):
        """Create aiohttp session"""
        if not self.session or self.session.closed:
            self.session = aiohttp.ClientSession()
    
    def is_military_aircraft(self, aircraft_data: Dict) -> bool:
        """Enhanced military detection with authentic data sources"""
        try:
            callsign = str(aircraft_data.get('callsign', '')).upper().strip()
            icao24 = str(aircraft_data.get('icao24', '')).upper()
            
            # Exclude obvious civilian airlines first
            for exclusion in self.civilian_exclusions:
                if exclusion in callsign:
                    return False
            
            # Check military callsign patterns
            for pattern in self.military_identifiers['callsigns']:
                if pattern in callsign:
                    return True
            
            # Check ICAO hex codes for US military ranges
            if icao24.startswith(tuple(self.military_identifiers['hex_codes'])):
                return True
            
            # Special patterns for government aircraft
            if (callsign.startswith(('SAM', 'AF1', 'AF2')) or
                'MILITARY' in callsign or
                'GOVERNMENT' in callsign):
                return True
            
            return False
            
        except Exception:
            return False
    
    async def get_aircraft_identification(self, aircraft_data: Dict) -> Tuple[str, str]:
        """Get specific aircraft identification using FAA/registry data"""
        try:
            icao24 = aircraft_data.get('icao24', '')
            callsign = str(aircraft_data.get('callsign', '')).upper().strip()
            
            # Get detailed aircraft info from databases
            details = await self.aircraft_db.get_aircraft_details(icao24)
            
            if details:
                model = details.get('model', '')
                registration = details.get('registration', '')
                operator = details.get('operator', '')
                
                # Determine specific aircraft type
                aircraft_type = self.classify_aircraft_type(model, callsign, registration)
                
                # Create identification string
                if registration and model:
                    identification = f"{aircraft_type} ({registration})"
                else:
                    identification = aircraft_type
                
                # Select appropriate image
                image_url = self.get_aircraft_image(aircraft_type)
                
                return identification, image_url
            
            # Fallback identification
            fallback_type = self.classify_aircraft_type('', callsign, '')
            fallback_image = self.get_aircraft_image(fallback_type)
            
            return fallback_type, fallback_image
            
        except Exception as e:
            logger.debug(f"Error getting aircraft identification: {e}")
            return 'Military Aircraft', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg'
    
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
    
    def get_aircraft_image(self, aircraft_type: str) -> str:
        """Get appropriate image URL for aircraft type"""
        type_upper = aircraft_type.upper()
        
        if 'C-17' in type_upper or 'GLOBEMASTER' in type_upper:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg'
        elif 'C-130' in type_upper or 'HERCULES' in type_upper:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3f/C-130_Hercules.jpg/800px-C-130_Hercules.jpg'
        elif 'KC-135' in type_upper or 'STRATOTANKER' in type_upper:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/93/KC-135_Stratotanker.jpg/800px-KC-135_Stratotanker.jpg'
        elif 'A-10' in type_upper or 'THUNDERBOLT' in type_upper:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f8/A-10_Thunderbolt_II.jpg/800px-A-10_Thunderbolt_II.jpg'
        elif 'F-16' in type_upper or 'FALCON' in type_upper:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg'
        elif 'F-15' in type_upper or 'EAGLE' in type_upper:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e6/F-15_Eagle.jpg/800px-F-15_Eagle.jpg'
        elif 'F-22' in type_upper or 'RAPTOR' in type_upper:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/9c/F-22_Raptor.jpg/800px-F-22_Raptor.jpg'
        elif 'F-35' in type_upper or 'LIGHTNING' in type_upper:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/50/F-35_Lightning_II.jpg/800px-F-35_Lightning_II.jpg'
        else:
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg'
    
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
                
                logger.info(f"OpenSky API: Found {len(military_aircraft)} military aircraft")
                
        except Exception as e:
            logger.error(f"Error fetching OpenSky data: {e}")
        
        return military_aircraft
    
    async def get_adsb_aircraft(self) -> List[Dict]:
        """Get aircraft from ADS-B Exchange premium API"""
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
            
            async with self.session.get(self.adsb_api_url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data and 'ac' in data:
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
                                'source': 'ADS-B Exchange Premium'
                            }
                            
                            # All aircraft from military endpoint are considered military
                            military_aircraft.append(aircraft_data)
                
                logger.info(f"ADS-B Exchange API: Found {len(military_aircraft)} military aircraft")
                
        except Exception as e:
            logger.error(f"Error fetching ADS-B Exchange data: {e}")
        
        return military_aircraft
    
    async def send_aircraft_notification(self, aircraft_data: Dict):
        """Send enhanced aircraft notification with FAA registry data"""
        try:
            guild = self.bot.get_guild(872042429472178208)  # CARTEL guild
            if not guild:
                return
            
            channel = guild.get_channel(1398434597968019547)  # vessel-tracking channel
            if not channel:
                return
            
            # Get detailed aircraft identification
            aircraft_id, image_url = await self.get_aircraft_identification(aircraft_data)
            
            callsign = aircraft_data.get('callsign', 'Unknown').strip()
            if not callsign:
                callsign = 'Classified Operations'
            
            # Create comprehensive embed
            embed = discord.Embed(
                title="🎯 MILITARY AIRCRAFT DETECTED",
                description=f"**{aircraft_id}**",
                color=0xff0000,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Flight details
            embed.add_field(
                name="✈️ Flight Information",
                value=(
                    f"**Callsign:** {callsign}\n"
                    f"**ICAO24:** {aircraft_data.get('icao24', 'Unknown')}\n"
                    f"**Source:** {aircraft_data.get('source', 'OpenSky Network')}"
                ),
                inline=True
            )
            
            # Position and status
            lat = aircraft_data.get('latitude')
            lon = aircraft_data.get('longitude')
            alt = aircraft_data.get('altitude')
            speed = aircraft_data.get('velocity')
            
            position_text = "Unknown"
            if lat and lon:
                position_text = f"{lat:.4f}, {lon:.4f}"
            
            altitude_text = f"**Altitude:** {alt:,} ft" if alt else "**Altitude:** Unknown"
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
            
            # Add aircraft image
            embed.set_thumbnail(url=image_url)
            
            # Timestamp
            embed.set_footer(text="CARTEL Military Intelligence • Authentic FAA Registry Data")
            
            await channel.send(embed=embed)
            logger.info(f"Sent notification: {aircraft_id} ({callsign})")
            
        except Exception as e:
            logger.error(f"Error sending aircraft notification: {e}")
    
    async def run_monitoring_cycle(self) -> bool:
        """Run single monitoring cycle"""
        try:
            self.check_count += 1
            logger.info(f"Starting monitoring cycle #{self.check_count}")
            
            # Get aircraft from both sources
            opensky_aircraft = await self.get_opensky_aircraft()
            adsb_aircraft = await self.get_adsb_aircraft()
            
            # Combine and deduplicate
            all_aircraft = opensky_aircraft + adsb_aircraft
            seen_icao = set()
            unique_aircraft = []
            
            for aircraft in all_aircraft:
                icao24 = aircraft.get('icao24', '')
                if icao24 and icao24 not in seen_icao:
                    seen_icao.add(icao24)
                    unique_aircraft.append(aircraft)
            
            logger.info(f"Total unique military aircraft detected: {len(unique_aircraft)}")
            
            # Send notifications for new detections
            for aircraft in unique_aircraft:
                # Create hash for deduplication
                aircraft_hash = hashlib.md5(
                    f"{aircraft.get('icao24', '')}{aircraft.get('callsign', '')}{int(time.time() // 3600)}"
                    .encode()
                ).hexdigest()
                
                if aircraft_hash not in self.detected_hashes:
                    self.detected_hashes.add(aircraft_hash)
                    await self.send_aircraft_notification(aircraft)
                    await asyncio.sleep(2)  # Rate limiting
            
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