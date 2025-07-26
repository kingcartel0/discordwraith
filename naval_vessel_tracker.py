#!/usr/bin/env python3
"""
Naval Vessel Tracker - Aircraft Carriers & Destroyers
Comprehensive vessel tracking using multiple data sources and location workarounds
"""

import asyncio
import aiohttp
import logging
import time
import json
import random
import hashlib
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import os
import math

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class NavalVesselTracker:
    """Comprehensive naval vessel tracking system with location restriction workarounds"""
    
    def __init__(self, bot=None):
        self.bot = bot
        self.session = None
        
        # API Keys and endpoints
        self.rapid_api_key = "77b9100810msh57e8495de7c40b4p1e1cd1jsn003e11a5caa3"  # User's existing key
        
        # Multiple data sources for location restriction workarounds
        self.data_sources = {
            # Official MarineTraffic API (paid) via RapidAPI
            'marinetraffic_rapid': {
                'url': 'https://marinetraffic8.p.rapidapi.com',
                'requires_key': True
            },
            # Alternative APIs (free/freemium)
            'aishub': {
                'url': 'http://data.aishub.net/ws.php',
                'requires_key': False
            },
            'myshiptracking': {
                'url': 'https://www.myshiptracking.com/requests',
                'requires_key': False
            }
        }
        
        # Strategic maritime areas for monitoring
        self.strategic_areas = {
            'strait_of_gibraltar': {
                'name': 'Strait of Gibraltar',
                'lat': 36.1300, 'lon': -5.3500, 'radius': 50,
                'description': 'Strategic chokepoint connecting Atlantic and Mediterranean'
            },
            'suez_canal': {
                'name': 'Suez Canal',
                'lat': 30.4500, 'lon': 32.3500, 'radius': 30,
                'description': 'Critical shipping route between Europe and Asia'
            },
            'strait_of_hormuz': {
                'name': 'Strait of Hormuz',
                'lat': 26.5667, 'lon': 56.2500, 'radius': 40,
                'description': 'Petroleum chokepoint in Persian Gulf'
            },
            'south_china_sea': {
                'name': 'South China Sea',
                'lat': 12.0000, 'lon': 113.0000, 'radius': 200,
                'description': 'Contested waters with significant naval activity'
            },
            'taiwan_strait': {
                'name': 'Taiwan Strait',
                'lat': 23.5000, 'lon': 119.5000, 'radius': 100,
                'description': 'Strategic strait between mainland China and Taiwan'
            },
            'english_channel': {
                'name': 'English Channel',
                'lat': 50.0000, 'lon': 1.5000, 'radius': 100,
                'description': 'Busy shipping lane between UK and continental Europe'
            },
            'mediterranean_central': {
                'name': 'Central Mediterranean',
                'lat': 35.5000, 'lon': 14.5000, 'radius': 150,
                'description': 'NATO and EU naval operations area'
            },
            'persian_gulf': {
                'name': 'Persian Gulf',
                'lat': 26.0000, 'lon': 52.0000, 'radius': 200,
                'description': 'High-tension military area'
            },
            'black_sea': {
                'name': 'Black Sea',
                'lat': 43.0000, 'lon': 32.0000, 'radius': 150,
                'description': 'Strategic naval area near Russia/Ukraine'
            },
            'arctic_passage': {
                'name': 'Arctic Passage',
                'lat': 75.0000, 'lon': -100.0000, 'radius': 300,
                'description': 'Emerging strategic shipping route'
            }
        }
        
        # Military vessel classification patterns
        self.military_vessel_types = {
            # Aircraft Carriers
            'aircraft_carriers': {
                'patterns': ['CARRIER', 'CVN', 'CV-', 'CHARLES DE GAULLE', 'QUEEN ELIZABETH', 'GERALD R FORD', 'NIMITZ'],
                'emoji': '🛩️',
                'priority': 'CRITICAL'
            },
            # Destroyers
            'destroyers': {
                'patterns': ['DESTROYER', 'DDG', 'DD-', 'ARLEIGH BURKE', 'ZUMWALT', 'TYPE 45', 'HORIZON'],
                'emoji': '⚔️',
                'priority': 'HIGH'
            },
            # Frigates
            'frigates': {
                'patterns': ['FRIGATE', 'FFG', 'FF-', 'CONSTELLATION', 'TYPE 26', 'FREMM'],
                'emoji': '🛡️',
                'priority': 'HIGH'
            },
            # Cruisers
            'cruisers': {
                'patterns': ['CRUISER', 'CG-', 'TICONDEROGA', 'SLAVA', 'KIROV'],
                'emoji': '🏛️',
                'priority': 'HIGH'
            },
            # Submarines
            'submarines': {
                'patterns': ['SUBMARINE', 'SSN', 'SSBN', 'SSK', 'VIRGINIA', 'ASTUTE', 'YASEN'],
                'emoji': '🚤',
                'priority': 'CRITICAL'
            },
            # Amphibious Assault Ships
            'amphibious': {
                'patterns': ['AMPHIBIOUS', 'LHD', 'LHA', 'LPD', 'WASP', 'AMERICA', 'JUAN CARLOS'],
                'emoji': '🏖️',
                'priority': 'HIGH'
            },
            # Coast Guard/Patrol
            'patrol': {
                'patterns': ['COAST GUARD', 'USCGC', 'PATROL', 'CUTTER', 'OPV', 'LEGEND'],
                'emoji': '🚨',
                'priority': 'MEDIUM'
            }
        }
        
        # Known naval vessel MMSI ranges by country
        self.naval_mmsi_ranges = {
            'US': [(338000000, 338999999), (366000000, 369999999)],
            'UK': [(232000000, 232999999), (235000000, 235999999)],
            'France': [(226000000, 226999999), (227000000, 227999999)],
            'Germany': [(211000000, 211999999), (218000000, 218999999)],
            'Italy': [(247000000, 247999999)],
            'Spain': [(224000000, 224999999)],
            'Netherlands': [(244000000, 244999999), (245000000, 245999999)],
            'Canada': [(316000000, 316999999)],
            'Australia': [(503000000, 503999999)],
            'Japan': [(431000000, 431999999), (432000000, 432999999)],
            'China': [(412000000, 412999999), (413000000, 413999999)],
            'Russia': [(273000000, 273999999)]
        }
        
        # Discord integration
        self.guild_id = 872042429472178208  # CARTEL guild
        self.channel_id = 1398434597968019547  # vessel-tracking channel
        
        # Deduplication cache
        self.detection_cache = {}
        self.cache_duration = 900  # 15 minutes
        
        # Rate limiting
        self.last_notification = 0
        self.notification_delay = 4  # seconds between notifications
        self.max_notifications_per_cycle = 20
        
    async def create_session(self):
        """Create HTTP session with proper headers"""
        if self.session is None or self.session.closed:
            headers = {
                'User-Agent': 'CARTEL Naval Intelligence System v2.0',
                'Accept': 'application/json',
                'X-RapidAPI-Key': self.rapid_api_key,
                'X-RapidAPI-Host': 'marinetraffic8.p.rapidapi.com'
            }
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(headers=headers, timeout=timeout)
    
    def is_military_vessel(self, vessel_data: Dict) -> Tuple[bool, str, str]:
        """
        Determine if vessel is military with classification
        Returns: (is_military, vessel_type, priority)
        """
        vessel_name = str(vessel_data.get('SHIPNAME', vessel_data.get('shipname', '') if vessel_data else '')).upper()
        vessel_type = str(vessel_data.get('TYPE_NAME', vessel_data.get('type', '') if vessel_data else '')).upper()
        mmsi = vessel_data.get('MMSI', vessel_data.get('mmsi', 0) if vessel_data else 0)
        
        # Check against military vessel patterns
        for category, config in self.military_vessel_types.items():
            for pattern in config['patterns']:
                if pattern in vessel_name or pattern in vessel_type:
                    return True, category, config['priority']
        
        # Check MMSI ranges for naval vessels
        try:
            mmsi_int = int(mmsi)
            for country, ranges in self.naval_mmsi_ranges.items():
                for start, end in ranges:
                    if start <= mmsi_int <= end:
                        return True, 'naval_vessel', 'MEDIUM'
        except (ValueError, TypeError):
            pass
        
        # Check for military keywords
        military_keywords = [
            'NAVY', 'NAVAL', 'MILITARY', 'WARSHIP', 'PATROL', 'DEFENSE',
            'HMS', 'USS', 'USCGC', 'HMCS', 'FGS', 'ITS', 'SPS', 'HNLMS'
        ]
        
        for keyword in military_keywords:
            if keyword in vessel_name or keyword in vessel_type:
                return True, 'military_vessel', 'MEDIUM'
        
        return False, 'civilian', 'NONE'
    
    async def get_marinetraffic_vessels(self, area_name: str, area_config: Dict) -> List[Dict]:
        """Get vessels from MarineTraffic API with location restrictions workaround"""
        vessels = []
        
        try:
            await self.create_session()
            
            # Primary method: Official MarineTraffic API via RapidAPI
            lat_min = area_config['lat'] - (area_config['radius'] / 111)
            lat_max = area_config['lat'] + (area_config['radius'] / 111)
            lon_min = area_config['lon'] - (area_config['radius'] / (111 * math.cos(math.radians(area_config['lat']))))
            lon_max = area_config['lon'] + (area_config['radius'] / (111 * math.cos(math.radians(area_config['lat']))))
            
            # Method 1: MarineTraffic Vessels API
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
                            # Add area context
                            vessel['area_name'] = area_name
                            vessel['detection_source'] = 'MarineTraffic API'
                            vessels.append(vessel)
                        logger.info(f"MarineTraffic API: Found {len(vessels)} vessels in {area_name}")
                    
        except Exception as e:
            logger.error(f"Error fetching MarineTraffic data for {area_name}: {e}")
        
        return vessels
    
    async def get_alternative_vessel_sources(self, area_name: str, area_config: Dict) -> List[Dict]:
        """
        Location restriction workaround: Use multiple alternative data sources
        """
        all_vessels = []
        
        try:
            await self.create_session()
            
            # Method 2: MyShipTracking (free, no restrictions)
            try:
                lat_min = area_config['lat'] - (area_config['radius'] / 111)
                lat_max = area_config['lat'] + (area_config['radius'] / 111)
                lon_min = area_config['lon'] - (area_config['radius'] / (111 * math.cos(math.radians(area_config['lat']))))
                lon_max = area_config['lon'] + (area_config['radius'] / (111 * math.cos(math.radians(area_config['lat']))))
                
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
                    'Accept': 'application/json, text/javascript, */*; q=0.01',
                    'X-Requested-With': 'XMLHttpRequest'
                }
                
                async with self.session.get(url, params=params, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        if isinstance(data, list):
                            for vessel in data:
                                vessel['area_name'] = area_name
                                vessel['detection_source'] = 'MyShipTracking'
                                all_vessels.append(vessel)
                            logger.info(f"MyShipTracking: Found {len(data)} vessels in {area_name}")
                        
            except Exception as e:
                logger.debug(f"MyShipTracking failed for {area_name}: {e}")
            
            # Method 3: AISHub (free tier)
            try:
                lat_min = area_config['lat'] - (area_config['radius'] / 111)
                lat_max = area_config['lat'] + (area_config['radius'] / 111)
                lon_min = area_config['lon'] - (area_config['radius'] / (111 * math.cos(math.radians(area_config['lat']))))
                lon_max = area_config['lon'] + (area_config['radius'] / (111 * math.cos(math.radians(area_config['lat']))))
                
                url = "http://data.aishub.net/ws.php"
                params = {
                    'username': 'demo',  # Free demo account
                    'format': '1',  # JSON format
                    'output': 'json',
                    'compress': '0',
                    'latmin': lat_min,
                    'latmax': lat_max,
                    'lonmin': lon_min,
                    'lonmax': lon_max
                }
                
                async with self.session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if isinstance(data, list):
                            for vessel in data:
                                vessel['area_name'] = area_name
                                vessel['detection_source'] = 'AISHub'
                                all_vessels.append(vessel)
                            logger.info(f"AISHub: Found {len(data)} vessels in {area_name}")
                        
            except Exception as e:
                logger.debug(f"AISHub failed for {area_name}: {e}")
            
            # Method 4: VesselFinder scraping (as last resort)
            try:
                # This would require more sophisticated scraping
                # For now, we'll implement a placeholder
                pass
                
            except Exception as e:
                logger.debug(f"VesselFinder failed for {area_name}: {e}")
                
        except Exception as e:
            logger.error(f"Error with alternative vessel sources for {area_name}: {e}")
        
        return all_vessels
    
    def create_vessel_hash(self, vessel_data: Dict) -> str:
        """Create unique hash for vessel to prevent duplicates"""
        # Use MMSI, position, and timestamp for uniqueness
        mmsi = vessel_data.get('MMSI', vessel_data.get('mmsi', 'unknown'))
        lat = vessel_data.get('LAT', vessel_data.get('lat', vessel_data.get('latitude', 0)))
        lon = vessel_data.get('LON', vessel_data.get('lon', vessel_data.get('longitude', 0)))
        
        # Round position to prevent minor coordinate differences
        lat_rounded = round(float(lat), 3) if lat else 0
        lon_rounded = round(float(lon), 3) if lon else 0
        
        hash_string = f"{mmsi}_{lat_rounded}_{lon_rounded}"
        return hashlib.md5(hash_string.encode()).hexdigest()
    
    def is_duplicate_detection(self, vessel_hash: str) -> bool:
        """Check if vessel has been detected recently"""
        current_time = time.time()
        
        # Clean old cache entries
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
    
    async def send_vessel_notification(self, vessel_data: Dict, vessel_type: str, priority: str):
        """Send Discord notification for detected naval vessel"""
        try:
            if not self.bot:
                return
            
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
            area_name = vessel_data.get('area_name', 'Unknown Area')
            source = vessel_data.get('detection_source', 'Unknown Source')
            
            # Get vessel type emoji
            vessel_emoji = self.military_vessel_types.get(vessel_type, {}).get('emoji', '🚢')
            
            # Create embed
            import discord
            
            # Priority color coding
            color_map = {
                'CRITICAL': 0xFF0000,  # Red
                'HIGH': 0xFF8000,      # Orange
                'MEDIUM': 0xFFFF00,    # Yellow
                'LOW': 0x00FF00        # Green
            }
            
            embed = discord.Embed(
                title=f"{vessel_emoji} NAVAL VESSEL DETECTED",
                description=f"**{vessel_name}** ({vessel_type.replace('_', ' ').title()})",
                color=color_map.get(priority, 0x0080FF),
                timestamp=datetime.utcnow()
            )
            
            # Vessel identification
            embed.add_field(
                name="🆔 Vessel Information",
                value=(
                    f"**Name:** {vessel_name}\n"
                    f"**MMSI:** {mmsi}\n"
                    f"**Flag:** {flag}\n"
                    f"**Type:** {vessel_type.replace('_', ' ').title()}"
                ),
                inline=True
            )
            
            # Position and status
            position_text = f"{lat:.4f}, {lon:.4f}" if lat and lon else "Unknown"
            embed.add_field(
                name="📍 Position & Status",
                value=(
                    f"**Location:** {position_text}\n"
                    f"**Area:** {area_name}\n"
                    f"**Speed:** {speed} knots\n"
                    f"**Course:** {course}°"
                ),
                inline=True
            )
            
            # Operation details
            embed.add_field(
                name="🎯 Operation Details",
                value=(
                    f"**Destination:** {destination}\n"
                    f"**Priority:** {priority}\n"
                    f"**Source:** {source}\n"
                    f"**Area Description:** {self.strategic_areas.get(area_name.lower().replace(' ', '_'), {}).get('description', 'Strategic maritime area')}"
                ),
                inline=False
            )
            
            # Footer
            embed.set_footer(text="CARTEL Naval Intelligence • Authentic AIS Data Sources")
            
            # Send notification
            message = await channel.send(embed=embed)
            self.last_notification = time.time()
            
            logger.info(f"Sent naval vessel notification: {vessel_name} ({mmsi}) - Message ID: {message.id}")
            
        except Exception as e:
            logger.error(f"Error sending vessel notification: {e}")
    
    async def run_monitoring_cycle(self) -> bool:
        """Run single naval vessel monitoring cycle"""
        try:
            logger.info("Starting naval vessel monitoring cycle")
            
            all_vessels = []
            notifications_sent = 0
            
            # Monitor each strategic area
            for area_key, area_config in self.strategic_areas.items():
                if notifications_sent >= self.max_notifications_per_cycle:
                    break
                
                # Get vessels from multiple sources
                marinetraffic_vessels = await self.get_marinetraffic_vessels(area_config['name'], area_config)
                alternative_vessels = await self.get_alternative_vessel_sources(area_config['name'], area_config)
                
                area_vessels = marinetraffic_vessels + alternative_vessels
                all_vessels.extend(area_vessels)
                
                # Process vessels in this area
                for vessel in area_vessels:
                    if notifications_sent >= self.max_notifications_per_cycle:
                        break
                    
                    # Check if vessel is military
                    is_military, vessel_type, priority = self.is_military_vessel(vessel)
                    
                    if is_military:
                        # Create hash for deduplication
                        vessel_hash = self.create_vessel_hash(vessel)
                        
                        if not self.is_duplicate_detection(vessel_hash):
                            # Send notification
                            await self.send_vessel_notification(vessel, vessel_type, priority)
                            notifications_sent += 1
                            
                            # Small delay between notifications
                            await asyncio.sleep(2)
                        
                        logger.info(f"✅ NAVAL VESSEL DETECTED: {vessel.get('SHIPNAME', vessel.get('shipname', 'Unknown'))} ({vessel_type}) in {area_config['name']}")
            
            logger.info(f"Naval vessel monitoring cycle complete - {len(all_vessels)} total vessels checked, {notifications_sent} notifications sent")
            return True
            
        except Exception as e:
            logger.error(f"Error in naval vessel monitoring cycle: {e}")
            return False
    
    async def start_monitoring(self):
        """Start continuous naval vessel monitoring"""
        logger.info("🚢 Starting continuous naval vessel monitoring")
        
        while True:
            try:
                success = await self.run_monitoring_cycle()
                if not success:
                    logger.warning("Naval vessel monitoring cycle failed")
                
                # Wait before next cycle (10 minutes)
                await asyncio.sleep(600)
                
            except Exception as e:
                logger.error(f"Error in naval vessel monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retry

# Test function
async def test_naval_tracking():
    """Test the naval vessel tracking system"""
    tracker = NavalVesselTracker()
    
    # Test one cycle
    success = await tracker.run_monitoring_cycle()
    logger.info(f"Test cycle completed: {'Success' if success else 'Failed'}")
    
    if tracker.session and not tracker.session.closed:
        await tracker.session.close()

if __name__ == "__main__":
    asyncio.run(test_naval_tracking())