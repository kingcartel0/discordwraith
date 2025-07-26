#!/usr/bin/env python3
"""
Enhanced Naval Vessel Tracker - Comprehensive Implementation
Integrates with Discord Bot for real-time notifications
"""

import asyncio
import aiohttp
import logging
import time
import json
import hashlib
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import discord
from discord.ext import commands, tasks

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EnhancedNavalTracker:
    """Enhanced naval vessel tracking with Discord integration"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        
        # API configuration with user's existing RapidAPI key
        self.rapid_api_key = "77b9100810msh57e8495de7c40b4p1e1cd1jsn003e11a5caa3"
        
        # Strategic naval monitoring zones
        self.naval_zones = {
            'strait_of_gibraltar': {
                'name': 'Strait of Gibraltar',
                'lat': 36.1300, 'lon': -5.3500, 'radius': 50,
                'priority': 'HIGH',
                'description': 'NATO-Russia naval chokepoint'
            },
            'suez_canal': {
                'name': 'Suez Canal',
                'lat': 30.4500, 'lon': 32.3500, 'radius': 30,
                'priority': 'CRITICAL',
                'description': 'Global shipping artery'
            },
            'strait_of_hormuz': {
                'name': 'Strait of Hormuz',
                'lat': 26.5667, 'lon': 56.2500, 'radius': 40,
                'priority': 'CRITICAL',
                'description': 'Oil chokepoint - Iran/US tensions'
            },
            'south_china_sea': {
                'name': 'South China Sea',
                'lat': 12.0000, 'lon': 113.0000, 'radius': 200,
                'priority': 'CRITICAL',
                'description': 'China-US naval standoff zone'
            },
            'taiwan_strait': {
                'name': 'Taiwan Strait',
                'lat': 23.5000, 'lon': 119.5000, 'radius': 100,
                'priority': 'CRITICAL',
                'description': 'China-Taiwan tensions'
            },
            'black_sea': {
                'name': 'Black Sea',
                'lat': 43.0000, 'lon': 32.0000, 'radius': 150,
                'priority': 'HIGH',
                'description': 'Russia-Ukraine naval operations'
            },
            'mediterranean_central': {
                'name': 'Central Mediterranean',
                'lat': 35.5000, 'lon': 14.5000, 'radius': 150,
                'priority': 'HIGH',
                'description': 'NATO naval exercises'
            },
            'persian_gulf': {
                'name': 'Persian Gulf',
                'lat': 26.0000, 'lon': 52.0000, 'radius': 200,
                'priority': 'HIGH',
                'description': 'Coalition naval presence'
            }
        }
        
        # Military vessel classification system
        self.vessel_classifications = {
            'aircraft_carriers': {
                'patterns': ['CARRIER', 'CVN', 'CV-', 'CHARLES DE GAULLE', 'QUEEN ELIZABETH', 
                           'GERALD R FORD', 'NIMITZ', 'ENTERPRISE', 'RONALD REAGAN'],
                'emoji': '🛩️',
                'priority': 'CRITICAL',
                'threat_level': 'EXTREME'
            },
            'destroyers': {
                'patterns': ['DESTROYER', 'DDG', 'DD-', 'ARLEIGH BURKE', 'ZUMWALT', 
                           'TYPE 45', 'HORIZON', 'KOLKATA', 'LUYANG'],
                'emoji': '⚔️',
                'priority': 'HIGH',
                'threat_level': 'HIGH'
            },
            'frigates': {
                'patterns': ['FRIGATE', 'FFG', 'FF-', 'CONSTELLATION', 'TYPE 26', 
                           'FREMM', 'ADMIRAL GORSHKOV', 'SHIVALIK'],
                'emoji': '🛡️',
                'priority': 'HIGH',
                'threat_level': 'MEDIUM'
            },
            'submarines': {
                'patterns': ['SUBMARINE', 'SSN', 'SSBN', 'SSK', 'VIRGINIA', 'ASTUTE', 
                           'YASEN', 'BOREI', 'OHIO', 'SEAWOLF'],
                'emoji': '🚤',
                'priority': 'CRITICAL',
                'threat_level': 'EXTREME'
            },
            'cruisers': {
                'patterns': ['CRUISER', 'CG-', 'TICONDEROGA', 'SLAVA', 'KIROV', 'MOSKVA'],
                'emoji': '🏛️',
                'priority': 'HIGH',
                'threat_level': 'HIGH'
            },
            'amphibious': {
                'patterns': ['AMPHIBIOUS', 'LHD', 'LHA', 'LPD', 'WASP', 'AMERICA', 
                           'JUAN CARLOS', 'MISTRAL'],
                'emoji': '🏖️',
                'priority': 'HIGH',
                'threat_level': 'MEDIUM'
            }
        }
        
        # Known naval vessel MMSI patterns by country
        self.naval_mmsi_patterns = {
            'US_NAVY': [(338000000, 338999999), (366000000, 369999999)],
            'ROYAL_NAVY': [(232000000, 232999999), (235000000, 235999999)],
            'FRENCH_NAVY': [(226000000, 226999999), (227000000, 227999999)],
            'GERMAN_NAVY': [(211000000, 211999999), (218000000, 218999999)],
            'RUSSIAN_NAVY': [(273000000, 273999999)],
            'CHINESE_NAVY': [(412000000, 412999999), (413000000, 413999999)],
            'INDIAN_NAVY': [(419000000, 419999999)],
            'JAPANESE_NAVY': [(431000000, 431999999), (432000000, 432999999)]
        }
        
        # Discord configuration
        self.guild_id = 872042429472178208  # CARTEL guild
        self.channel_id = 1398434597968019547  # vessel-tracking channel
        
        # Detection cache and rate limiting
        self.detection_cache = {}
        self.cache_duration = 900  # 15 minutes
        self.last_notification = 0
        self.notification_delay = 3  # seconds between notifications
        self.max_notifications_per_cycle = 15
        
    async def create_session(self):
        """Create HTTP session with proper headers"""
        if self.session is None or self.session.closed:
            headers = {
                'User-Agent': 'CARTEL Naval Intelligence v2.0',
                'Accept': 'application/json',
                'X-RapidAPI-Key': self.rapid_api_key,
                'X-RapidAPI-Host': 'marinetraffic8.p.rapidapi.com'
            }
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(headers=headers, timeout=timeout)
    
    async def get_marinetraffic_vessels(self, zone_name: str, zone_config: Dict) -> List[Dict]:
        """Get vessels from MarineTraffic API via RapidAPI"""
        vessels = []
        
        try:
            await self.create_session()
            
            # Calculate bounding box
            lat_min = zone_config['lat'] - (zone_config['radius'] / 111)
            lat_max = zone_config['lat'] + (zone_config['radius'] / 111)
            lon_min = zone_config['lon'] - (zone_config['radius'] / (111 * math.cos(math.radians(zone_config['lat']))))
            lon_max = zone_config['lon'] + (zone_config['radius'] / (111 * math.cos(math.radians(zone_config['lat']))))
            
            # MarineTraffic API endpoint
            url = "https://marinetraffic8.p.rapidapi.com/vessels-in-bounding-box"
            params = {
                'minlat': lat_min,
                'maxlat': lat_max,
                'minlon': lon_min,
                'maxlon': lon_max,
                'format': 'json'
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if isinstance(data, list):
                        for vessel in data:
                            vessel['zone_name'] = zone_name
                            vessel['detection_source'] = 'MarineTraffic Premium'
                            vessels.append(vessel)
                        logger.info(f"MarineTraffic: Found {len(vessels)} vessels in {zone_name}")
                else:
                    logger.warning(f"MarineTraffic API returned status {response.status} for {zone_name}")
                    
        except Exception as e:
            logger.error(f"Error fetching MarineTraffic data for {zone_name}: {e}")
        
        return vessels
    
    async def get_alternative_vessel_data(self, zone_name: str, zone_config: Dict) -> List[Dict]:
        """Get vessel data from alternative sources as backup"""
        vessels = []
        
        try:
            await self.create_session()
            
            # Calculate bounding box
            lat_min = zone_config['lat'] - (zone_config['radius'] / 111)
            lat_max = zone_config['lat'] + (zone_config['radius'] / 111)
            lon_min = zone_config['lon'] - (zone_config['radius'] / (111 * math.cos(math.radians(zone_config['lat']))))
            lon_max = zone_config['lon'] + (zone_config['radius'] / (111 * math.cos(math.radians(zone_config['lat']))))
            
            # Try MyShipTracking as fallback
            try:
                url = "https://www.myshiptracking.com/requests/vesselsonmap.php"
                params = {
                    'type': 'json',
                    'minlat': lat_min,
                    'maxlat': lat_max,
                    'minlon': lon_min,
                    'maxlon': lon_max
                }
                
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Referer': 'https://www.myshiptracking.com/',
                    'Accept': 'application/json'
                }
                
                async with self.session.get(url, params=params, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        if isinstance(data, list):
                            for vessel in data:
                                vessel['zone_name'] = zone_name
                                vessel['detection_source'] = 'MyShipTracking'
                                vessels.append(vessel)
                            logger.info(f"MyShipTracking: Found {len(data)} vessels in {zone_name}")
                            
            except Exception as e:
                logger.debug(f"MyShipTracking failed for {zone_name}: {e}")
                
        except Exception as e:
            logger.error(f"Error with alternative vessel sources for {zone_name}: {e}")
        
        return vessels
    
    def classify_vessel(self, vessel_data: Dict) -> Tuple[bool, str, str, str]:
        """
        Classify vessel as military and determine type
        Returns: (is_military, vessel_type, priority, threat_level)
        """
        vessel_name = str(vessel_data.get('SHIPNAME', vessel_data.get('shipname', ''))).upper()
        vessel_type = str(vessel_data.get('TYPE_NAME', vessel_data.get('type', ''))).upper()
        mmsi = vessel_data.get('MMSI', vessel_data.get('mmsi', 0))
        
        # Check against military vessel patterns
        for category, config in self.vessel_classifications.items():
            for pattern in config['patterns']:
                if pattern in vessel_name or pattern in vessel_type:
                    return True, category, config['priority'], config['threat_level']
        
        # Check MMSI ranges for naval vessels
        try:
            mmsi_int = int(mmsi)
            for navy, ranges in self.naval_mmsi_patterns.items():
                for start, end in ranges:
                    if start <= mmsi_int <= end:
                        return True, 'naval_vessel', 'MEDIUM', 'MEDIUM'
        except (ValueError, TypeError):
            pass
        
        # Check for military keywords
        military_keywords = [
            'NAVY', 'NAVAL', 'MILITARY', 'WARSHIP', 'PATROL', 'HMS', 'USS', 
            'USCGC', 'HMCS', 'FGS', 'ITS', 'SPS', 'HNLMS', 'COAST GUARD'
        ]
        
        for keyword in military_keywords:
            if keyword in vessel_name or keyword in vessel_type:
                return True, 'military_vessel', 'MEDIUM', 'MEDIUM'
        
        return False, 'civilian', 'NONE', 'NONE'
    
    def create_vessel_hash(self, vessel_data: Dict) -> str:
        """Create unique hash for vessel deduplication"""
        mmsi = vessel_data.get('MMSI', vessel_data.get('mmsi', 'unknown'))
        lat = vessel_data.get('LAT', vessel_data.get('lat', vessel_data.get('latitude', 0)))
        lon = vessel_data.get('LON', vessel_data.get('lon', vessel_data.get('longitude', 0)))
        
        # Round coordinates to prevent minor differences
        lat_rounded = round(float(lat), 3) if lat else 0
        lon_rounded = round(float(lon), 3) if lon else 0
        
        hash_string = f"{mmsi}_{lat_rounded}_{lon_rounded}"
        return hashlib.md5(hash_string.encode()).hexdigest()
    
    def is_duplicate_detection(self, vessel_hash: str) -> bool:
        """Check for duplicate detections"""
        current_time = time.time()
        
        # Clean expired cache entries
        expired_keys = [k for k, v in self.detection_cache.items() 
                       if current_time - v > self.cache_duration]
        for key in expired_keys:
            del self.detection_cache[key]
        
        # Check for duplicate
        if vessel_hash in self.detection_cache:
            return True
        
        # Add to cache
        self.detection_cache[vessel_hash] = current_time
        return False
    
    async def send_naval_notification(self, vessel_data: Dict, vessel_type: str, priority: str, threat_level: str):
        """Send Discord notification for naval vessel detection"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return
            
            channel = guild.get_channel(self.channel_id)
            if not channel:
                return
            
            # Rate limiting
            current_time = time.time()
            if current_time - self.last_notification < self.notification_delay:
                await asyncio.sleep(self.notification_delay)
            
            # Extract vessel information
            vessel_name = vessel_data.get('SHIPNAME', vessel_data.get('shipname', 'Unknown Vessel'))
            mmsi = vessel_data.get('MMSI', vessel_data.get('mmsi', 'Unknown'))
            lat = vessel_data.get('LAT', vessel_data.get('lat', vessel_data.get('latitude', 0)))
            lon = vessel_data.get('LON', vessel_data.get('lon', vessel_data.get('longitude', 0)))
            speed = vessel_data.get('SPEED', vessel_data.get('speed', 0))
            course = vessel_data.get('COURSE', vessel_data.get('course', 0))
            destination = vessel_data.get('DESTINATION', vessel_data.get('destination', 'Unknown'))
            flag = vessel_data.get('FLAG', vessel_data.get('flag', 'Unknown'))
            zone_name = vessel_data.get('zone_name', 'Unknown Zone')
            source = vessel_data.get('detection_source', 'Unknown Source')
            
            # Get vessel type emoji
            vessel_emoji = self.vessel_classifications.get(vessel_type, {}).get('emoji', '🚢')
            
            # Priority and threat level colors
            color_map = {
                'CRITICAL': 0xFF0000,  # Red
                'HIGH': 0xFF8000,      # Orange
                'MEDIUM': 0xFFFF00,    # Yellow
                'LOW': 0x00FF00        # Green
            }
            
            embed = discord.Embed(
                title=f"{vessel_emoji} NAVAL VESSEL DETECTED",
                description=f"**{vessel_name}** - {vessel_type.replace('_', ' ').title()}",
                color=color_map.get(priority, 0x0080FF),
                timestamp=datetime.utcnow()
            )
            
            # Vessel identification
            embed.add_field(
                name="🆔 Identification",
                value=(
                    f"**Name:** {vessel_name}\n"
                    f"**MMSI:** {mmsi}\n"
                    f"**Flag:** {flag}\n"
                    f"**Type:** {vessel_type.replace('_', ' ').title()}"
                ),
                inline=True
            )
            
            # Position and movement
            position_text = f"{lat:.4f}, {lon:.4f}" if lat and lon else "Classified"
            embed.add_field(
                name="📍 Position & Movement",
                value=(
                    f"**Location:** {position_text}\n"
                    f"**Zone:** {zone_name}\n"
                    f"**Speed:** {speed} knots\n"
                    f"**Course:** {course}°"
                ),
                inline=True
            )
            
            # Threat assessment
            embed.add_field(
                name="⚠️ Threat Assessment",
                value=(
                    f"**Priority:** {priority}\n"
                    f"**Threat Level:** {threat_level}\n"
                    f"**Destination:** {destination}\n"
                    f"**Source:** {source}"
                ),
                inline=False
            )
            
            # Zone description
            zone_info = self.naval_zones.get(zone_name.lower().replace(' ', '_'), {})
            if zone_info.get('description'):
                embed.add_field(
                    name="🌍 Strategic Context",
                    value=zone_info['description'],
                    inline=False
                )
            
            # Footer
            embed.set_footer(text="CARTEL Naval Intelligence • Real-time AIS Monitoring")
            
            # Send notification
            message = await channel.send(embed=embed)
            self.last_notification = time.time()
            
            logger.info(f"Sent naval notification: {vessel_name} ({mmsi}) - Message ID: {message.id}")
            
        except Exception as e:
            logger.error(f"Error sending naval notification: {e}")
    
    async def run_naval_monitoring_cycle(self) -> bool:
        """Run single naval monitoring cycle"""
        try:
            logger.info("🚢 Starting naval vessel monitoring cycle")
            
            all_vessels = []
            notifications_sent = 0
            
            # Monitor each strategic zone
            for zone_key, zone_config in self.naval_zones.items():
                if notifications_sent >= self.max_notifications_per_cycle:
                    break
                
                # Get vessels from multiple sources
                marinetraffic_vessels = await self.get_marinetraffic_vessels(zone_config['name'], zone_config)
                alternative_vessels = await self.get_alternative_vessel_data(zone_config['name'], zone_config)
                
                zone_vessels = marinetraffic_vessels + alternative_vessels
                all_vessels.extend(zone_vessels)
                
                # Process vessels in this zone
                for vessel in zone_vessels:
                    if notifications_sent >= self.max_notifications_per_cycle:
                        break
                    
                    # Check if vessel is military
                    is_military, vessel_type, priority, threat_level = self.classify_vessel(vessel)
                    
                    if is_military:
                        # Create hash for deduplication
                        vessel_hash = self.create_vessel_hash(vessel)
                        
                        if not self.is_duplicate_detection(vessel_hash):
                            # Send notification
                            await self.send_naval_notification(vessel, vessel_type, priority, threat_level)
                            notifications_sent += 1
                            
                            # Small delay between notifications
                            await asyncio.sleep(2)
                        
                        logger.info(f"✅ NAVAL VESSEL: {vessel.get('SHIPNAME', vessel.get('shipname', 'Unknown'))} ({vessel_type}) in {zone_config['name']}")
                
                # Small delay between zones
                await asyncio.sleep(1)
            
            logger.info(f"Naval monitoring cycle complete - {len(all_vessels)} total vessels, {notifications_sent} notifications sent")
            return True
            
        except Exception as e:
            logger.error(f"Error in naval monitoring cycle: {e}")
            return False
    
    @tasks.loop(minutes=10)  # Run every 10 minutes
    async def continuous_naval_monitoring(self):
        """Continuous naval vessel monitoring task"""
        try:
            await self.run_naval_monitoring_cycle()
        except Exception as e:
            logger.error(f"Error in continuous naval monitoring: {e}")
    
    async def start_naval_monitoring(self):
        """Start continuous naval vessel monitoring"""
        logger.info("🚢 Starting Enhanced Naval Vessel Monitoring System")
        
        if not self.continuous_naval_monitoring.is_running():
            self.continuous_naval_monitoring.start()
            logger.info("Naval monitoring task started successfully")
        else:
            logger.info("Naval monitoring task already running")

# Test function
async def test_enhanced_naval_tracking():
    """Test the enhanced naval tracking system"""
    import discord
    from discord.ext import commands
    
    # Create a mock bot for testing
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    # Create tracker
    tracker = EnhancedNavalTracker(bot)
    
    try:
        # Test one cycle
        success = await tracker.run_naval_monitoring_cycle()
        logger.info(f"Enhanced naval tracking test: {'SUCCESS' if success else 'FAILED'}")
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
    
    finally:
        # Clean up
        if tracker.session and not tracker.session.closed:
            await tracker.session.close()

async def run_standalone_naval_tracker():
    """Run naval tracker as standalone service"""
    import discord
    from discord.ext import commands
    import os
    
    # Bot setup with Discord token
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"🚢 Naval Tracker connected as {bot.user}")
        
        # Initialize and start naval tracking
        tracker = EnhancedNavalTracker(bot)
        await tracker.start_naval_monitoring()
        logger.info("Naval vessel monitoring started successfully")
    
    # Get Discord token from environment
    discord_token = os.getenv('DISCORD_TOKEN')
    if not discord_token:
        logger.error("DISCORD_TOKEN environment variable not found")
        return
    
    try:
        await bot.start(discord_token)
    except Exception as e:
        logger.error(f"Failed to start naval tracker bot: {e}")

if __name__ == "__main__":
    asyncio.run(run_standalone_naval_tracker())