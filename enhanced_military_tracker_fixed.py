#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
import aiohttp
import psycopg2
import random
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RealMaritimeTracker:
    """Real maritime vessel tracking using transparency-everywhere position API"""
    
    def __init__(self, bot):
        self.bot = bot
        self.position_api_base = "https://position-api.transparency-everywhere.com"
        self.session = None
        
        # Military vessel identification patterns
        self.military_vessel_types = {
            'WARSHIP', 'NAVAL', 'MILITARY', 'COAST GUARD', 'PATROL', 'FRIGATE', 
            'DESTROYER', 'CRUISER', 'SUBMARINE', 'CARRIER', 'CORVETTE', 'MINESWEEPER',
            'AMPHIBIOUS', 'SUPPORT', 'AUXILIARY', 'ICEBREAKER', 'CUTTER', 'GUNBOAT',
            'FAST ATTACK', 'MISSILE BOAT', 'TORPEDO BOAT', 'BATTLESHIP', 'LANDING CRAFT',
            'REPLENISHMENT', 'TENDER', 'HOSPITAL SHIP', 'INTELLIGENCE', 'SURVEILLANCE',
            'RECONNAISSANCE', 'TRAINING SHIP', 'HYDROGRAPHIC', 'OCEANOGRAPHIC',
            'COMMAND SHIP', 'FLAGSHIP', 'ESCORT', 'INTERCEPTOR', 'FAST PATROL',
            'LITTORAL COMBAT', 'MULTI-MISSION', 'STEALTH', 'ATTACK SUBMARINE',
            'BALLISTIC MISSILE SUB', 'NUCLEAR SUBMARINE', 'DIESEL SUBMARINE'
        }
        
        # Strategic maritime areas for monitoring
        self.maritime_areas = {
            'strait_of_gibraltar': {'lat': 36.1300, 'lon': 5.3500, 'radius': 50},
            'suez_canal': {'lat': 30.4500, 'lon': 32.3500, 'radius': 30},
            'strait_of_hormuz': {'lat': 26.5667, 'lon': 56.2500, 'radius': 40},
            'south_china_sea': {'lat': 12.0000, 'lon': 113.0000, 'radius': 200},
            'black_sea_kerch': {'lat': 45.3500, 'lon': 36.6000, 'radius': 100},
            'english_channel': {'lat': 50.2000, 'lon': 1.5000, 'radius': 50},
            'persian_gulf': {'lat': 27.0000, 'lon': 51.0000, 'radius': 150},
            'mediterranean_east': {'lat': 34.0000, 'lon': 28.0000, 'radius': 150}
        }
        
        # Channel configuration
        self.vessel_channel = 1398434597968019547  # vessel-tracking channel
        self.guild_id = 872042429472178208  # CARTEL guild
    
    async def create_session(self):
        """Create HTTP session if needed"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def get_vessels_in_area(self, area_name: str, area_config: Dict) -> List[Dict]:
        """Get real vessel data from transparency-everywhere position API"""
        vessels = []
        
        try:
            await self.create_session()
            
            # Use the transparency-everywhere position API
            url = f"{self.position_api_base}/vessels"
            params = {
                'lat': area_config['lat'],
                'lon': area_config['lon'],
                'radius': area_config['radius'],
                'format': 'json'
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Process vessel data from real API
                    if isinstance(data, dict):
                        for vessel in data.get('vessels', []):
                            # Filter for military vessels only
                            if self.is_military_vessel(vessel):
                                vessel_data = {
                                'mmsi': vessel.get('mmsi'),
                                'vessel_name': vessel.get('shipname', 'Unknown Vessel'),
                                'vessel_type': self.classify_military_vessel(vessel),
                                'flag': vessel.get('flag', 'Unknown'),
                                'latitude': vessel.get('lat'),
                                'longitude': vessel.get('lon'),
                                'speed': vessel.get('speed'),
                                'course': vessel.get('course'),
                                'destination': vessel.get('destination'),
                                'length': vessel.get('length'),
                                'width': vessel.get('width'),
                                'draught': vessel.get('draught'),
                                'source': 'Transparency Everywhere Position API',
                                'area': area_name,
                                'threat_level': self.assess_threat_level(vessel),
                                'military_classification': self.classify_military_vessel(vessel),
                                'operational_status': self.determine_operational_status(vessel)
                                }
                                vessels.append(vessel_data)
                            
                else:
                    logger.warning(f"Position API returned status {response.status} for {area_name}")
                    
        except Exception as e:
            logger.error(f"Error fetching vessels from position API for {area_name}: {e}")
            
        return vessels
    
    def is_military_vessel(self, vessel: Dict) -> bool:
        """Determine if vessel is military based on real data"""
        vessel_name = vessel.get('shipname', '').upper()
        vessel_type = vessel.get('vesselType', '').upper()
        mmsi = str(vessel.get('mmsi', ''))
        
        # Check vessel name for military indicators
        for military_term in self.military_vessel_types:
            if military_term in vessel_name or military_term in vessel_type:
                return True
        
        # Check MMSI patterns for military vessels
        # Military vessels often have specific MMSI ranges
        if mmsi.startswith(('2', '3', '4', '5', '6', '7')) and len(mmsi) == 9:
            # Additional military indicators
            if any(term in vessel_name for term in ['USS', 'HMS', 'HMCS', 'FGS', 'ITS', 'TCG']):
                return True
        
        return False
    
    def classify_military_vessel(self, vessel: Dict) -> str:
        """Classify military vessel type from real data"""
        vessel_name = vessel.get('shipname', '').upper()
        vessel_type = vessel.get('vesselType', '').upper()
        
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
        elif any(term in vessel_name or term in vessel_type for term in ['PATROL', 'CUTTER']):
            return 'Patrol Vessel'
        else:
            return 'Military Vessel'
    
    def assess_threat_level(self, vessel: Dict) -> str:
        """Assess threat level based on vessel characteristics"""
        vessel_name = vessel.get('shipname', '').upper()
        
        # High threat: Combat vessels
        if any(term in vessel_name for term in ['DESTROYER', 'CRUISER', 'FRIGATE', 'CARRIER']):
            return 'HIGH'
        # Medium threat: Support and patrol vessels
        elif any(term in vessel_name for term in ['PATROL', 'COAST GUARD', 'AUXILIARY']):
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def determine_operational_status(self, vessel: Dict) -> str:
        """Determine operational status from vessel data"""
        speed = vessel.get('speed', 0)
        
        if speed > 15:
            return 'Active Transit'
        elif speed > 5:
            return 'Patrol Movement'
        else:
            return 'Anchored/Moored'
    
    def get_vessel_emoji(self, vessel: Dict) -> str:
        """Get appropriate emoji for vessel type"""
        vessel_type = vessel.get('military_classification', '').upper()
        
        if 'DESTROYER' in vessel_type:
            return '⚔️'
        elif 'FRIGATE' in vessel_type:
            return '🛡️'
        elif 'CARRIER' in vessel_type:
            return '🚁'
        elif 'SUBMARINE' in vessel_type:
            return '🚤'
        elif 'PATROL' in vessel_type or 'COAST GUARD' in vessel_type:
            return '👮'
        else:
            return '🚢'
    
    async def monitor_all_areas(self) -> List[Dict]:
        """Monitor all strategic maritime areas for military vessels"""
        all_vessels = []
        
        for area_name, area_config in self.maritime_areas.items():
            logger.info(f"Checking {area_name} for military vessels...")
            vessels = await self.get_vessels_in_area(area_name, area_config)
            all_vessels.extend(vessels)
            
            # Rate limiting between areas
            await asyncio.sleep(2)
        
        logger.info(f"Total military vessels detected: {len(all_vessels)}")
        return all_vessels
    
    async def send_vessel_notification(self, vessel: Dict):
        """Send vessel notification to Discord"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return
            
            channel = guild.get_channel(self.vessel_channel)
            if not channel:
                return
            
            vessel_emoji = self.get_vessel_emoji(vessel)
            threat_level = vessel.get('threat_level', 'MEDIUM')
            
            # Color based on threat level
            color_map = {'HIGH': 0xff0000, 'MEDIUM': 0xff8c00, 'LOW': 0xffff00}
            color = color_map.get(threat_level, 0xff8c00)
            
            embed = discord.Embed(
                title=f"{vessel_emoji} MILITARY VESSEL DETECTED",
                description=f"**{vessel.get('vessel_name', 'Unknown Vessel')}**",
                color=color
            )
            
            # Vessel details
            embed.add_field(
                name="🚢 Vessel Information",
                value=f"**Type:** {vessel.get('military_classification', 'Unknown')}\n"
                      f"**Flag:** {vessel.get('flag', 'Unknown')}\n"
                      f"**MMSI:** {vessel.get('mmsi', 'N/A')}",
                inline=True
            )
            
            # Position and movement
            if vessel.get('latitude') and vessel.get('longitude'):
                embed.add_field(
                    name="📍 Position & Movement",
                    value=f"**Coordinates:** {vessel['latitude']:.3f}°, {vessel['longitude']:.3f}°\n"
                          f"**Speed:** {vessel.get('speed', 0):.1f} knots\n"
                          f"**Course:** {vessel.get('course', 0)}°",
                    inline=True
                )
            
            # Threat assessment
            embed.add_field(
                name="⚠️ Assessment",
                value=f"**Threat Level:** {threat_level}\n"
                      f"**Status:** {vessel.get('operational_status', 'Unknown')}\n"
                      f"**Area:** {vessel.get('area', 'Unknown').replace('_', ' ').title()}",
                inline=True
            )
            
            # Additional specs if available
            if vessel.get('length') or vessel.get('width'):
                embed.add_field(
                    name="📐 Specifications",
                    value=f"**Length:** {vessel.get('length', 'N/A')} m\n"
                          f"**Width:** {vessel.get('width', 'N/A')} m\n"
                          f"**Draught:** {vessel.get('draught', 'N/A')} m",
                    inline=True
                )
            
            embed.set_footer(
                text=f"CARTEL Maritime Intelligence • {vessel.get('source', 'Real-time AIS')}",
                icon_url=guild.icon.url if guild.icon else None
            )
            
            await channel.send(embed=embed)
            logger.info(f"Sent vessel notification for {vessel.get('vessel_name')}")
            
        except Exception as e:
            logger.error(f"Error sending vessel notification: {e}")

class RealMissileTracker:
    """Real missile/rocket tracking using Launch Library API"""
    
    def __init__(self, bot):
        self.bot = bot
        self.launch_library_base = "https://ll.thespacedevs.com/2.2.0"
        self.session = None
        
        # Channel configuration
        self.vessel_channel = 1398434597968019547  # vessel-tracking channel  
        self.guild_id = 872042429472178208  # CARTEL guild
    
    async def create_session(self):
        """Create HTTP session if needed"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def check_real_launches(self) -> List[Dict]:
        """Check for real upcoming and recent launches"""
        launches = []
        
        try:
            await self.create_session()
            
            # Get upcoming launches in next 24 hours
            current_time = datetime.now(timezone.utc)
            
            # Check upcoming launches
            url = f"{self.launch_library_base}/launch/upcoming/"
            params = {'limit': 20, 'offset': 0}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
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
                                        
                                        detection = {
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
                                        
                                        launches.append(detection)
                                        
                                except (ValueError, TypeError) as e:
                                    logger.debug(f"Error parsing launch time: {e}")
                                
                else:
                    logger.warning(f"Launch Library API returned status {response.status}")
                    
        except Exception as e:
            logger.error(f"Error checking Launch Library API: {e}")
            
        return launches
    
    def get_missile_emoji(self, detection: Dict) -> str:
        """Get appropriate emoji for launch type"""
        detection_type = detection.get('detection_type', '').upper()
        
        if 'SPACE' in detection_type:
            return '🚀'
        elif 'MILITARY' in detection_type:
            return '🎯'
        else:
            return '📡'
    
    async def send_missile_notification(self, detection: Dict):
        """Send missile/launch notification to Discord"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                return
            
            channel = guild.get_channel(self.vessel_channel)
            if not channel:
                return
            
            missile_emoji = self.get_missile_emoji(detection)
            threat_level = detection.get('threat_level', 'CIVILIAN')
            
            # Color based on threat level
            color_map = {'HIGH': 0xff0000, 'MILITARY': 0xff8c00, 'CIVILIAN': 0x00ff00}
            color = color_map.get(threat_level, 0x00ff00)
            
            embed = discord.Embed(
                title=f"{missile_emoji} LAUNCH DETECTION",
                description=f"**{detection.get('detection_type', 'Unknown Launch')}**",
                color=color
            )
            
            # Launch information
            embed.add_field(
                name="🚀 Launch Information",
                value=f"**Vehicle:** {detection.get('vehicle_type', 'Unknown')}\n"
                      f"**Site:** {detection.get('launch_site', 'Unknown Location')}\n"
                      f"**Provider:** {detection.get('launch_provider', 'Unknown')}",
                inline=True
            )
            
            # Mission details
            embed.add_field(
                name="🎯 Mission",
                value=f"**Type:** {detection.get('mission_type', 'Classified')}\n"
                      f"**Status:** {detection.get('status', 'Active')}\n"
                      f"**Threat Level:** {threat_level}",
                inline=True
            )
            
            # Location and timing
            if detection.get('latitude') and detection.get('longitude'):
                embed.add_field(
                    name="📍 Location & Time",
                    value=f"**Coordinates:** {detection['latitude']:.3f}°, {detection['longitude']:.3f}°\n"
                          f"**Country:** {detection.get('country', 'Unknown')}\n"
                          f"**Launch Time:** {detection.get('launch_time', 'Unknown').strftime('%H:%M UTC') if detection.get('launch_time') else 'Unknown'}",
                    inline=True
                )
            
            # Mission description if available
            if detection.get('mission_description'):
                embed.add_field(
                    name="📝 Mission Description",
                    value=detection['mission_description'][:200] + "..." if len(detection['mission_description']) > 200 else detection['mission_description'],
                    inline=False
                )
            
            embed.set_footer(
                text=f"CARTEL Launch Intelligence • {detection.get('source', 'Real-time Launch Data')}",
                icon_url=guild.icon.url if guild.icon else None
            )
            
            await channel.send(embed=embed)
            logger.info(f"Sent launch notification for {detection.get('vehicle_type')}")
            
        except Exception as e:
            logger.error(f"Error sending launch notification: {e}")

class EnhancedMilitaryTracker:
    """Main enhanced military tracker with real data sources"""
    
    def __init__(self, bot):
        self.bot = bot
        self.maritime_tracker = RealMaritimeTracker(bot)
        self.missile_tracker = RealMissileTracker(bot)
        self.check_count = 0
        self.session = None
    
    async def create_session(self):
        """Create HTTP session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def run_maritime_monitoring(self):
        """Run maritime monitoring cycle"""
        try:
            logger.info("Starting maritime monitoring cycle...")
            vessels = await self.maritime_tracker.monitor_all_areas()
            
            # Send notifications for detected vessels
            for vessel in vessels:
                await self.maritime_tracker.send_vessel_notification(vessel)
                await asyncio.sleep(2)  # Rate limiting
            
            logger.info(f"Maritime monitoring complete. Processed {len(vessels)} vessels")
            
        except Exception as e:
            logger.error(f"Error in maritime monitoring: {e}")
    
    async def run_missile_monitoring(self):
        """Run missile/launch monitoring cycle"""
        try:
            logger.info("Starting missile/launch monitoring cycle...")
            launches = await self.missile_tracker.check_real_launches()
            
            # Send notifications for detected launches
            for launch in launches:
                await self.missile_tracker.send_missile_notification(launch)
                await asyncio.sleep(2)  # Rate limiting
            
            logger.info(f"Launch monitoring complete. Processed {len(launches)} launches")
            
        except Exception as e:
            logger.error(f"Error in launch monitoring: {e}")
    
    async def run_monitoring_cycle(self):
        """Run complete monitoring cycle"""
        try:
            self.check_count += 1
            logger.info(f"Starting monitoring cycle #{self.check_count}")
            
            # Run maritime monitoring every cycle
            await self.run_maritime_monitoring()
            
            # Run missile monitoring every 3 cycles (every 3 minutes)
            if self.check_count % 3 == 0:
                await self.run_missile_monitoring()
            
            return True
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            return False
    
    async def start_monitoring(self):
        """Start the monitoring loop"""
        logger.info("Starting Enhanced Military Tracker with real data sources")
        
        # Send startup notification
        try:
            guild = self.bot.get_guild(872042429472178208)
            if guild:
                channel = guild.get_channel(1373451738379583529)  # council-decrees
                if channel:
                    embed = discord.Embed(
                        title="🌊 ENHANCED MILITARY TRACKER ONLINE",
                        description="**Real-time maritime vessel and launch tracking activated**",
                        color=0x00ff41
                    )
                    embed.add_field(
                        name="🚢 Maritime Coverage",
                        value="• 8 strategic maritime areas\n• Real-time AIS data\n• Military vessel classification",
                        inline=True
                    )
                    embed.add_field(
                        name="🚀 Launch Monitoring",
                        value="• Real launch schedules\n• Space launch tracking\n• Threat assessment",
                        inline=True
                    )
                    embed.add_field(
                        name="📡 Data Sources",
                        value="• Transparency Everywhere API\n• Launch Library API\n• Authentic real-time data only",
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
                    await asyncio.sleep(60)  # 1 minute interval
                else:
                    await asyncio.sleep(120)  # 2 minute delay on error
                    
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.session and not self.session.closed:
            await self.session.close()
        if self.maritime_tracker.session and not self.maritime_tracker.session.closed:
            await self.maritime_tracker.session.close()
        if self.missile_tracker.session and not self.missile_tracker.session.closed:
            await self.missile_tracker.session.close()

async def main():
    """Main function"""
    intents = discord.Intents.default()
    intents.message_content = True
    
    bot = discord.Client(intents=intents)
    tracker = EnhancedMilitaryTracker(bot)
    
    @bot.event
    async def on_ready():
        logger.info(f"Enhanced Military Tracker connected as {bot.user}")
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