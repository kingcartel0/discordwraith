#!/usr/bin/env python3
"""
Enhanced Military Flight Tracker with Multiple Data Sources
Real-time monitoring using OpenSky Network and pattern detection
"""

import discord
import asyncio
import aiohttp
import logging
import os
import json
from datetime import datetime, timezone
from typing import List, Dict, Optional

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EnhancedMilitaryTracker:
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.check_count = 0
        self.last_notifications = {}
        
        # Military callsign patterns (comprehensive)
        self.military_patterns = [
            'TORCH', 'SABRE', 'STEEL', 'THUNDER', 'LIGHTNING', 'STORM',
            'HAWK', 'EAGLE', 'FALCON', 'VIPER', 'PHANTOM', 'GHOST',
            'SHADOW', 'RAVEN', 'WOLF', 'TIGER', 'SHARK', 'COBRA',
            'BULL', 'RAGE', 'FURY', 'BLADE', 'SWORD', 'LANCE',
            'SPEAR', 'ARROW', 'DART', 'BOLT', 'FLASH', 'BLAZE',
            'FIRE', 'FLAME', 'BURN', 'ROCK', 'STONE', 'IRON',
            'STEEL', 'METAL', 'GOLD', 'SILVER'
        ]
        
        # Military base codes and locations
        self.military_bases = {
            'KADW': {'name': 'Andrews AFB', 'coords': (38.8109, -76.8671)},
            'KEDW': {'name': 'Edwards AFB', 'coords': (34.9054, -117.8839)},
            'KWRI': {'name': 'Wright-Patterson AFB', 'coords': (39.8289, -84.0482)},
            'KNDZ': {'name': 'Nellis AFB', 'coords': (36.2362, -115.0342)},
            'KLUF': {'name': 'Luke AFB', 'coords': (33.5351, -112.3830)},
            'KDMA': {'name': 'Davis-Monthan AFB', 'coords': (32.1665, -110.8831)},
            'KBAD': {'name': 'Barksdale AFB', 'coords': (32.5018, -93.6627)},
            'KTIK': {'name': 'Tinker AFB', 'coords': (35.4148, -97.3861)},
            'KOFF': {'name': 'Offutt AFB', 'coords': (41.1182, -95.9146)},
            'KBKF': {'name': 'Buckley AFB', 'coords': (39.7016, -104.7516)}
        }
    
    async def get_session(self):
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    def is_military_callsign(self, callsign: str) -> bool:
        """Enhanced military callsign detection"""
        if not callsign:
            return False
        
        callsign = callsign.upper().strip()
        
        # Check against known military patterns
        for pattern in self.military_patterns:
            if pattern in callsign:
                return True
        
        # Check for military service prefixes
        if callsign.startswith(('ARMY', 'NAVY', 'USAF', 'USCG', 'USMC', 'AIR FORCE')):
            return True
        
        # Check for typical military numbering patterns
        if (callsign.endswith(('01', '02', '03', '04', '05')) and 
            len(callsign) >= 4 and len(callsign) <= 8):
            return True
        
        # Check for special operations patterns
        if any(word in callsign for word in ['SPECIAL', 'OPS', 'TACTICAL', 'RECON']):
            return True
        
        return False
    
    async def check_opensky_military(self) -> List[Dict]:
        """Check OpenSky Network for military aircraft"""
        military_aircraft = []
        
        try:
            session = await self.get_session()
            url = "https://opensky-network.org/api/states/all"
            
            async with session.get(url, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data.get('states'):
                        for state in data['states']:
                            if len(state) > 10:
                                callsign = state[1]
                                if callsign and self.is_military_callsign(callsign.strip()):
                                    aircraft_data = {
                                        'icao24': state[0],
                                        'callsign': callsign.strip(),
                                        'latitude': state[6],
                                        'longitude': state[5],
                                        'altitude': state[7],
                                        'velocity': state[9],
                                        'heading': state[10],
                                        'source': 'OpenSky Network'
                                    }
                                    military_aircraft.append(aircraft_data)
                                    
                    logger.info(f"Found {len(military_aircraft)} potential military aircraft on OpenSky")
                    
                elif response.status == 429:
                    logger.warning("OpenSky Network rate limited - will retry later")
                    return None  # Indicate rate limit
                else:
                    logger.warning(f"OpenSky API returned status {response.status}")
                    return None  # Indicate API error
                    
        except Exception as e:
            logger.error(f"Error checking OpenSky Network: {e}")
            return None  # Indicate connection error
        
        return military_aircraft
    
    async def check_base_activity(self) -> List[Dict]:
        """Check for aircraft activity near military bases"""
        base_activity = []
        
        try:
            session = await self.get_session()
            
            # Check a few key bases each cycle to avoid rate limits
            bases_to_check = list(self.military_bases.items())[:3]
            
            for base_code, base_info in bases_to_check:
                lat, lon = base_info['coords']
                
                # Create bounding box around base (±0.05 degrees ~ 5.5km)
                bbox_url = (f"https://opensky-network.org/api/states/all?"
                           f"lamin={lat-0.05}&lomin={lon-0.05}&"
                           f"lamax={lat+0.05}&lomax={lon+0.05}")
                
                async with session.get(bbox_url, timeout=20) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if data.get('states'):
                            for state in data['states']:
                                if len(state) > 10 and state[6] and state[5]:  # Has coordinates
                                    aircraft_data = {
                                        'icao24': state[0],
                                        'callsign': state[1].strip() if state[1] else 'UNKNOWN',
                                        'latitude': state[6],
                                        'longitude': state[5],
                                        'altitude': state[7],
                                        'velocity': state[9],
                                        'base_code': base_code,
                                        'base_name': base_info['name'],
                                        'source': 'Base Activity Monitor'
                                    }
                                    base_activity.append(aircraft_data)
                                    
                        await asyncio.sleep(1)  # Rate limit protection
                        
        except Exception as e:
            logger.error(f"Error checking base activity: {e}")
        
        return base_activity
    
    async def is_duplicate_detection(self, aircraft_id: str) -> bool:
        """Check if we've already reported this aircraft recently"""
        current_time = datetime.now()
        
        if aircraft_id in self.last_notifications:
            time_diff = (current_time - self.last_notifications[aircraft_id]).total_seconds()
            if time_diff < 1800:  # 30 minutes cooldown
                return True
        
        self.last_notifications[aircraft_id] = current_time
        return False
    
    async def send_military_notification(self, aircraft: Dict, detection_type: str):
        """Send military aircraft notification to both channels"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return
            
            # Get both channels
            visitor_channel = guild.get_channel(1373451738379583529)  # visitor-notice
            custom_channel = guild.get_channel(1393904621793312851)   # custom channel
            
            channels = [ch for ch in [visitor_channel, custom_channel] if ch is not None]
            if not channels:
                return
            
            callsign = aircraft.get('callsign', 'UNKNOWN')
            source = aircraft.get('source', 'Unknown')
            
            # Create embed based on detection type
            if detection_type == 'military_pattern':
                embed = discord.Embed(
                    title="✈️ Military Aircraft Detected",
                    description=f"**{callsign}** identified via pattern recognition",
                    color=0x2f3136,
                    timestamp=datetime.now(timezone.utc)
                )
            elif detection_type == 'base_activity':
                base_name = aircraft.get('base_name', 'Unknown Base')
                embed = discord.Embed(
                    title="🏗️ Military Base Activity",
                    description=f"Aircraft **{callsign}** near {base_name}",
                    color=0xff6b35,
                    timestamp=datetime.now(timezone.utc)
                )
            else:
                embed = discord.Embed(
                    title="📡 Military Flight Tracking",
                    description=f"**{callsign}** detected",
                    color=0x36393f,
                    timestamp=datetime.now(timezone.utc)
                )
            
            # Add position if available
            if aircraft.get('latitude') and aircraft.get('longitude'):
                lat, lon = aircraft['latitude'], aircraft['longitude']
                embed.add_field(
                    name="📍 Position",
                    value=f"{lat:.4f}°N, {lon:.4f}°W",
                    inline=True
                )
            
            # Add altitude if available
            if aircraft.get('altitude'):
                alt = aircraft['altitude']
                if isinstance(alt, (int, float)) and alt > 0:
                    embed.add_field(
                        name="🔺 Altitude",
                        value=f"{alt:,.0f} ft",
                        inline=True
                    )
            
            # Add velocity if available
            if aircraft.get('velocity'):
                vel = aircraft['velocity']
                if isinstance(vel, (int, float)) and vel > 0:
                    embed.add_field(
                        name="⚡ Speed",
                        value=f"{vel:.0f} kt",
                        inline=True
                    )
            
            # Add heading if available
            if aircraft.get('heading'):
                heading = aircraft['heading']
                if isinstance(heading, (int, float)):
                    embed.add_field(
                        name="🧭 Heading",
                        value=f"{heading:.0f}°",
                        inline=True
                    )
            
            embed.add_field(
                name="📡 Data Source",
                value=source,
                inline=False
            )
            
            embed.set_footer(text="🎯 Enhanced Military Flight Tracker")
            
            # Send to both channels
            for channel in channels:
                await channel.send(embed=embed)
            
            logger.info(f"Sent military notification to {len(channels)} channels: {callsign} ({detection_type})")
            
        except Exception as e:
            logger.error(f"Error sending military notification: {e}")
    
    async def run_monitoring_cycle(self):
        """Run a complete monitoring cycle"""
        try:
            self.check_count += 1
            logger.info(f"Starting military flight monitoring cycle #{self.check_count}")
            
            successful_requests = 0
            
            # Check OpenSky for military callsigns
            military_aircraft = await self.check_opensky_military()
            
            if military_aircraft is not None:  # None indicates rate limit, [] indicates no data
                successful_requests += 1
                for aircraft in military_aircraft:
                    aircraft_id = f"{aircraft['callsign']}_{aircraft['icao24']}"
                    if not await self.is_duplicate_detection(aircraft_id):
                        await self.send_military_notification(aircraft, 'military_pattern')
            
            # Check base activity (every other cycle to reduce load)
            if self.check_count % 2 == 0:
                base_activity = await self.check_base_activity()
                
                if base_activity is not None:
                    successful_requests += 1
                    for aircraft in base_activity:
                        aircraft_id = f"{aircraft['callsign']}_{aircraft['base_code']}"
                        if not await self.is_duplicate_detection(aircraft_id):
                            await self.send_military_notification(aircraft, 'base_activity')
            
            # Send status update every 20 cycles (40 minutes) or when APIs are working
            if self.check_count % 20 == 0 or (successful_requests > 0 and self.check_count % 10 == 0):
                await self.send_status_update()
            
            logger.info(f"Completed monitoring cycle #{self.check_count} - {successful_requests} successful API calls")
            
            return successful_requests > 0  # Return True if any APIs worked
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            return False
    
    async def send_status_update(self):
        """Send status update to lifecycle channel"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if guild:
                channel = guild.get_channel(1328948377810894858)  # council-decrees
                if channel:
                    embed = discord.Embed(
                        title="📊 Military Flight Tracker Status",
                        description="Enhanced tracking system operational",
                        color=0x2f3136
                    )
                    embed.add_field(
                        name="🔍 Monitoring Cycles",
                        value=f"Completed {self.check_count} cycles",
                        inline=True
                    )
                    embed.add_field(
                        name="📡 Data Sources",
                        value="• OpenSky Network\n• Base Activity Monitor\n• Pattern Recognition",
                        inline=False
                    )
                    embed.add_field(
                        name="🎯 Coverage",
                        value=f"• {len(self.military_patterns)} callsign patterns\n• {len(self.military_bases)} military bases\n• Dual channel notifications",
                        inline=False
                    )
                    
                    await channel.send(embed=embed)
                    logger.info("Sent status update to council-decrees")
        except Exception as e:
            logger.error(f"Error sending status update: {e}")

async def run_enhanced_tracker():
    """Run the enhanced military flight tracker"""
    logger.info("🚀 Starting Enhanced Military Flight Tracker...")
    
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
                        title="✈️ Enhanced Military Flight Tracker Online",
                        description="Multi-source real-time military aircraft monitoring",
                        color=0x2f3136
                    )
                    embed.add_field(
                        name="🎯 Capabilities",
                        value="• Pattern-based callsign detection\n• Military base activity monitoring\n• Dual channel notifications\n• Rate limit protection",
                        inline=False
                    )
                    embed.add_field(
                        name="📡 Data Sources",
                        value="• OpenSky Network API\n• Geographic base monitoring\n• Enhanced pattern recognition",
                        inline=False
                    )
                    embed.add_field(
                        name="⏰ Monitoring",
                        value="Every 2 minutes",
                        inline=True
                    )
                    
                    await channel.send(embed=embed)
                    logger.info("Sent startup notification")
            
            # Start monitoring loop with adaptive intervals
            rate_limit_count = 0
            while True:
                try:
                    success = await tracker.run_monitoring_cycle()
                    
                    if success:
                        rate_limit_count = 0
                        await asyncio.sleep(90)  # 90 second intervals when working
                    else:
                        rate_limit_count += 1
                        # Shorter backoff for more frequent attempts
                        wait_time = min(180, 30 * (2 ** min(rate_limit_count, 2)))  # Max 3 minutes
                        logger.info(f"Rate limited, waiting {wait_time}s before retry (attempt {rate_limit_count})")
                        await asyncio.sleep(wait_time)
                        
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    await asyncio.sleep(60)  # Shorter wait on error
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if not discord_token:
            logger.error("DISCORD_TOKEN not found in environment variables")
            return
        
        await bot.start(discord_token)
        
    except Exception as e:
        logger.error(f"Error running enhanced tracker: {e}")

if __name__ == "__main__":
    asyncio.run(run_enhanced_tracker())