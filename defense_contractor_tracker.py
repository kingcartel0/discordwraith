#!/usr/bin/env python3
"""
Defense Contractor Aircraft Tracker
Monitors aircraft operated by major defense contractors
"""

import asyncio
import aiohttp
import discord
import logging
import os
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DefenseContractorTracker:
    """Track aircraft operated by defense contractors"""
    
    def __init__(self):
        self.discord_token = os.getenv('DISCORD_TOKEN')
        self.channel_id = 1398434597968019547  # vessel-tracking channel
        
        # ADS-B Exchange API configuration
        self.adsb_api_key = os.getenv('ADSB_API_KEY', '77b9100810msh57e8495de7c40b4p1e1cd1jsn003e11a5caa3')
        self.adsb_base_url = "https://adsbexchange-com1.p.rapidapi.com/v2"
        
        # Notification tracking
        self.recent_notifications = {}
        self.notification_cooldown = 900  # 15 minutes
        
        # Defense contractor patterns
        self.contractors = {
            'lockheed_martin': {
                'name': 'Lockheed Martin',
                'callsigns': ['LMT', 'LOCKHEED', 'SKUNK', 'STAR'],
                'tail_patterns': [r'N\d{3}LM', r'N\d{2}LM', r'N\d{4}'],
                'aircraft_types': ['F-35', 'F-22', 'C-130', 'P-3', 'C-5', 'U-2'],
                'color': 0x1F4B8F  # Lockheed blue
            },
            'boeing_defense': {
                'name': 'Boeing Defense',
                'callsigns': ['BOE', 'BOEING', 'PHANTOM', 'GREY'],
                'tail_patterns': [r'N\d{3}BA', r'N\d{2}BA'],
                'aircraft_types': ['F/A-18', 'KC-46', 'P-8', 'C-17', 'AH-64', 'CH-47'],
                'color': 0x0039A6  # Boeing blue
            },
            'northrop_grumman': {
                'name': 'Northrop Grumman',
                'callsigns': ['NGC', 'NORTHROP', 'SPIRIT', 'HAWK'],
                'tail_patterns': [r'N\d{3}NG', r'N\d{2}NG'],
                'aircraft_types': ['B-2', 'B-21', 'E-2', 'MQ-4', 'X-47'],
                'color': 0x003366  # Northrop navy blue
            },
            'general_dynamics': {
                'name': 'General Dynamics',
                'callsigns': ['GD', 'DYNAMICS', 'ATLAS'],
                'tail_patterns': [r'N\d{3}GD', r'N\d{2}GD'],
                'aircraft_types': ['F-16', 'F-111'],
                'color': 0x8B0000  # Dark red
            },
            'raytheon': {
                'name': 'Raytheon Technologies',
                'callsigns': ['RTN', 'RAYTHEON', 'PATRIOT'],
                'tail_patterns': [r'N\d{3}RT', r'N\d{2}RT'],
                'aircraft_types': ['Beechcraft', 'Hawker', 'Premier'],
                'color': 0x005A9B  # Raytheon blue
            }
        }
    
    async def check_defense_contractor_aircraft(self) -> List[Dict]:
        """Query ADS-B Exchange for defense contractor aircraft"""
        contractor_aircraft = []
        
        try:
            # Monitor US airspace for defense contractor test flights
            regions = [
                {'lat': 34.9, 'lon': -117.9, 'radius': 200},  # Edwards AFB / Palmdale area
                {'lat': 32.8, 'lon': -97.4, 'radius': 150},   # Fort Worth area
                {'lat': 33.9, 'lon': -84.5, 'radius': 150},   # Marietta/Dobbins area
                {'lat': 47.5, 'lon': -122.3, 'radius': 150},  # Seattle/Boeing area
                {'lat': 37.6, 'lon': -121.9, 'radius': 150}   # Bay Area defense contractors
            ]
            
            for region in regions:
                try:
                    aircraft_data = await self.query_adsb_region(region)
                    if aircraft_data:
                        for aircraft in aircraft_data:
                            contractor_info = self.identify_contractor_aircraft(aircraft)
                            if contractor_info:
                                aircraft['contractor_info'] = contractor_info
                                contractor_aircraft.append(aircraft)
                                logger.info(f"🏭 Found contractor aircraft: {aircraft.get('flight', 'N/A')} - {contractor_info['contractor']}")
                    
                    await asyncio.sleep(1)  # Rate limiting
                    
                except Exception as e:
                    logger.warning(f"Error querying region {region}: {e}")
                    continue
            
            return contractor_aircraft
            
        except Exception as e:
            logger.error(f"Error checking defense contractor aircraft: {e}")
            return []
    
    async def query_adsb_region(self, region: Dict) -> Optional[List[Dict]]:
        """Query ADS-B Exchange for a specific region"""
        try:
            headers = {
                'X-RapidAPI-Key': self.adsb_api_key,
                'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
            }
            
            params = {
                'lat': region['lat'],
                'lon': region['lon'],
                'dist': region['radius']
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.adsb_base_url}/lat/{region['lat']}/lon/{region['lon']}/dist/{region['radius']}/",
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('ac', [])
                    else:
                        logger.warning(f"ADS-B API returned status {response.status}")
                        return None
                        
        except Exception as e:
            logger.warning(f"Error querying ADS-B region: {e}")
            return None
    
    def identify_contractor_aircraft(self, aircraft: Dict) -> Optional[Dict]:
        """Identify if aircraft belongs to a defense contractor"""
        import re
        
        callsign = aircraft.get('flight', '').strip().upper()
        tail_number = aircraft.get('r', '').strip().upper()
        
        for contractor_id, contractor_data in self.contractors.items():
            # Check callsign patterns
            for pattern in contractor_data['callsigns']:
                if pattern in callsign:
                    return {
                        'contractor': contractor_data['name'],
                        'contractor_id': contractor_id,
                        'match_type': 'callsign',
                        'confidence': 0.9,
                        'color': contractor_data['color'],
                        'aircraft_types': contractor_data['aircraft_types']
                    }
            
            # Check tail number patterns
            if tail_number:
                for pattern in contractor_data['tail_patterns']:
                    if re.match(pattern, tail_number):
                        return {
                            'contractor': contractor_data['name'],
                            'contractor_id': contractor_id,
                            'match_type': 'tail_number',
                            'confidence': 0.8,
                            'color': contractor_data['color'],
                            'aircraft_types': contractor_data['aircraft_types']
                        }
        
        return None
    
    def should_notify(self, aircraft: Dict) -> bool:
        """Check if we should send a notification for this aircraft"""
        icao24 = aircraft.get('hex', '')
        current_time = time.time()
        
        # Check cooldown period
        if icao24 in self.recent_notifications:
            last_notification = self.recent_notifications[icao24]
            if current_time - last_notification < self.notification_cooldown:
                return False
        
        return True
    
    async def send_discord_notification(self, aircraft: Dict):
        """Send defense contractor aircraft notification to Discord"""
        try:
            contractor_info = aircraft.get('contractor_info', {})
            callsign = aircraft.get('flight', 'UNKNOWN').strip()
            icao24 = aircraft.get('hex', '').upper()
            tail_number = aircraft.get('r', 'Unknown')
            
            # Create embed
            embed = discord.Embed(
                title=f"🏭 DEFENSE CONTRACTOR AIRCRAFT DETECTED",
                description=f"**{contractor_info.get('contractor', 'Unknown Contractor')}**",
                color=contractor_info.get('color', 0x666666),
                timestamp=datetime.utcnow()
            )
            
            # Basic aircraft info
            embed.add_field(
                name="✈️ Aircraft Details",
                value=(
                    f"**Callsign:** {callsign}\n"
                    f"**Tail Number:** {tail_number}\n"
                    f"**ICAO24:** {icao24}\n"
                    f"**Contractor:** {contractor_info.get('contractor', 'Unknown')}"
                ),
                inline=True
            )
            
            # Position and flight data
            lat = aircraft.get('lat', 0)
            lon = aircraft.get('lon', 0)
            altitude = aircraft.get('alt_baro', 0)
            track = aircraft.get('track', 0)
            speed = aircraft.get('gs', 0)
            
            embed.add_field(
                name="📍 Position & Flight Data",
                value=(
                    f"**Latitude:** {lat:.4f}\n"
                    f"**Longitude:** {lon:.4f}\n"
                    f"**Altitude:** {altitude:,} ft\n"
                    f"**Speed:** {speed} kt\n"
                    f"**Track:** {track}°"
                ),
                inline=True
            )
            
            # Contractor information
            match_type = contractor_info.get('match_type', 'unknown')
            confidence = contractor_info.get('confidence', 0)
            
            embed.add_field(
                name="🏢 Contractor Information",
                value=(
                    f"**Company:** {contractor_info.get('contractor', 'Unknown')}\n"
                    f"**Match Type:** {match_type.title()}\n"
                    f"**Confidence:** {confidence:.1%}\n"
                    f"**Aircraft Types:** {', '.join(contractor_info.get('aircraft_types', [])[:3])}"
                ),
                inline=False
            )
            
            # Set footer
            embed.set_footer(
                text=f"Defense Contractor Tracker • {contractor_info.get('match_type', 'pattern').title()} Match",
                icon_url="https://upload.wikimedia.org/wikipedia/commons/thumb/8/89/HD_transparent_picture.png/1200px-HD_transparent_picture.png"
            )
            
            # Send to Discord
            channel = self.bot.get_channel(self.channel_id)
            if channel:
                await channel.send(embed=embed)
                
                # Update notification tracking
                self.recent_notifications[icao24] = time.time()
                
                logger.info(f"✅ Sent defense contractor notification: {callsign} ({contractor_info.get('contractor')})")
            else:
                logger.error(f"Could not find Discord channel {self.channel_id}")
                
        except Exception as e:
            logger.error(f"Error sending Discord notification: {e}")
    
    async def run(self):
        """Main tracking loop"""
        # Initialize Discord bot
        intents = discord.Intents.default()
        intents.message_content = True
        self.bot = discord.Client(intents=intents)
        
        @self.bot.event
        async def on_ready():
            logger.info(f"🏭 Defense Contractor Tracker connected as {self.bot.user}")
            
            # Start monitoring loop
            while True:
                try:
                    logger.info("🔍 Scanning for defense contractor aircraft...")
                    contractor_aircraft = await self.check_defense_contractor_aircraft()
                    
                    if contractor_aircraft:
                        logger.info(f"Found {len(contractor_aircraft)} defense contractor aircraft")
                        
                        for aircraft in contractor_aircraft:
                            if self.should_notify(aircraft):
                                await self.send_discord_notification(aircraft)
                                await asyncio.sleep(2)  # Prevent Discord rate limiting
                    else:
                        logger.info("No defense contractor aircraft detected this cycle")
                    
                    # Wait 10 minutes before next scan
                    await asyncio.sleep(600)
                    
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    await asyncio.sleep(60)  # Wait 1 minute before retrying
        
        # Start Discord bot
        await self.bot.start(self.discord_token)

if __name__ == "__main__":
    tracker = DefenseContractorTracker()
    asyncio.run(tracker.run())