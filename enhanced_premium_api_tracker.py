#!/usr/bin/env python3
"""
Enhanced Premium API Military Tracker
Maximizes paid Aviation Stack and ADS-B Exchange API usage for military aircraft detection
"""

import discord
import asyncio
import aiohttp
import logging
import os
import hashlib
import time
from datetime import datetime, timezone
from typing import List, Dict, Optional
import json

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('enhanced_premium_tracker.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EnhancedPremiumAPITracker:
    """Enhanced tracker maximizing premium API usage for military detection"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.detected_hashes = set()
        
        # Premium API Keys
        self.adsb_api_key = os.getenv('ADSB_API_KEY')
        self.aviation_stack_key1 = os.getenv('AVIATION_STACK_API_KEY_1')
        self.aviation_stack_key2 = os.getenv('AVIATION_STACK_API_KEY_2')
        self.aviation_stack_key3 = os.getenv('AVIATION_STACK_API_KEY_3')
        
        # Enhanced API endpoints for maximum coverage
        self.adsb_endpoints = [
            "https://adsbexchange-com1.p.rapidapi.com/v2/mil/",  # Military filter
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/38.8/-77.0/250/",  # Washington DC
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/35.2/-101.8/300/",  # Texas corridor
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/32.4/-86.8/200/",  # Alabama bases
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/36.6/-121.9/250/",  # California military
            "https://adsbexchange-com1.p.rapidapi.com/v2/lat/39.0/-104.9/200/",  # Colorado/NORAD
        ]
        
        # Aviation Stack strategic airports near military bases
        self.aviation_stack_airports = [
            'ADW',  # Andrews AFB
            'BWI',  # Baltimore/Washington
            'IAD',  # Dulles (near Pentagon)
            'DCA',  # Reagan National
            'LAX',  # Los Angeles (Edwards nearby)
            'LAS',  # Las Vegas (Nellis AFB)
            'COS',  # Colorado Springs (NORAD)
            'ABQ',  # Albuquerque (Kirtland AFB)
            'SAT',  # San Antonio (multiple bases)
            'ELP',  # El Paso (Fort Bliss)
            'PHX',  # Phoenix (Luke AFB)
            'TUS',  # Tucson (Davis-Monthan)
        ]
        
        # Military patterns for enhanced detection
        self.military_patterns = [
            'RCH', 'REACH', 'SPAR', 'CONVOY', 'SAM', 'AF1', 'AF2',
            'SHELL', 'COPPER', 'TEXACO', 'JANET',
            'GAF', 'GAFTT', 'RAF', 'ROYAL', 'COTAM', 'JAF',
            'VOLT', 'STONE', 'HAWK', 'BB', 'BONE'
        ]
        
        # Military ICAO ranges
        self.military_icao_ranges = [
            'AE', 'AD', 'AC', 'AB', 'AA',  # US Military
            '40', '41', '42', '43',  # UK
            '3C', '3D',  # Germany
            'C0', 'C1',  # Canada
            '86', '87',  # Japan
        ]

    async def get_session(self):
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session

    async def query_adsb_premium_comprehensive(self) -> List[Dict]:
        """Query ADS-B Exchange Premium with multiple endpoints for maximum coverage"""
        all_aircraft = []
        
        if not self.adsb_api_key:
            logger.warning("ADS-B Exchange API key not available")
            return all_aircraft
        
        session = await self.get_session()
        headers = {
            'X-RapidAPI-Key': self.adsb_api_key,
            'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
        }
        
        for i, endpoint in enumerate(self.adsb_endpoints):
            try:
                async with session.get(endpoint, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if data and 'ac' in data:
                            region_aircraft = 0
                            for aircraft in data['ac']:
                                callsign = aircraft.get('flight', '').strip().upper()
                                icao24 = aircraft.get('hex', '').upper()
                                
                                # Enhanced military filtering
                                is_military = (
                                    any(pattern in callsign for pattern in self.military_patterns) or
                                    any(icao24.startswith(prefix) for prefix in self.military_icao_ranges) or
                                    (not callsign and any(icao24.startswith(prefix) for prefix in self.military_icao_ranges))
                                )
                                
                                if is_military:
                                    aircraft_info = {
                                        'icao24': icao24,
                                        'callsign': callsign,
                                        'latitude': aircraft.get('lat'),
                                        'longitude': aircraft.get('lon'),
                                        'altitude': aircraft.get('alt_baro'),
                                        'velocity': aircraft.get('gs'),
                                        'heading': aircraft.get('track'),
                                        'registration': aircraft.get('r', ''),
                                        'type': aircraft.get('t', ''),
                                        'source': f'ADS-B Exchange Premium (Region {i+1})',
                                        'origin_country': self.determine_country_by_icao(icao24)
                                    }
                                    all_aircraft.append(aircraft_info)
                                    region_aircraft += 1
                            
                            logger.info(f"ADS-B Region {i+1}: Retrieved {region_aircraft} military aircraft")
                            
                    elif response.status == 429:
                        logger.warning(f"ADS-B Exchange rate limited for endpoint {i+1}")
                        await asyncio.sleep(2)
                    else:
                        logger.warning(f"ADS-B Exchange returned status {response.status} for endpoint {i+1}")
                        
            except Exception as e:
                logger.error(f"Error querying ADS-B endpoint {i+1}: {e}")
                continue
                
            await asyncio.sleep(1)  # Rate limiting between endpoints
        
        logger.info(f"ADS-B Exchange Premium: Total {len(all_aircraft)} military aircraft detected")
        return all_aircraft

    async def query_aviation_stack_comprehensive(self) -> List[Dict]:
        """Query Aviation Stack API with multiple keys and airports for maximum coverage"""
        all_aircraft = []
        
        # Use all available Aviation Stack keys
        api_keys = [k for k in [self.aviation_stack_key1, self.aviation_stack_key2, self.aviation_stack_key3] if k]
        
        if not api_keys:
            logger.warning("No Aviation Stack API keys available")
            return all_aircraft
        
        session = await self.get_session()
        
        for key_idx, api_key in enumerate(api_keys):
            for airport in self.aviation_stack_airports:
                try:
                    params = {
                        'access_key': api_key,
                        'dep_iata': airport,
                        'limit': 100,
                        'flight_status': 'active'
                    }
                    
                    async with session.get('http://api.aviationstack.com/v1/flights', 
                                         params=params, 
                                         timeout=aiohttp.ClientTimeout(total=15)) as response:
                        
                        if response.status == 200:
                            data = await response.json()
                            
                            if data and 'data' in data:
                                airport_military = 0
                                for flight in data['data']:
                                    callsign = flight.get('flight', {}).get('iata', '').strip().upper()
                                    icao_code = flight.get('aircraft', {}).get('icao24', '').upper()
                                    
                                    # Military detection
                                    is_military = (
                                        any(pattern in callsign for pattern in self.military_patterns) or
                                        callsign.startswith(('RCH', 'SPAR', 'SAM', 'GAF', 'RAF', 'USAF', 'USN'))
                                    )
                                    
                                    if is_military:
                                        aircraft_info = {
                                            'icao24': icao_code,
                                            'callsign': callsign,
                                            'latitude': flight.get('geography', {}).get('latitude'),
                                            'longitude': flight.get('geography', {}).get('longitude'),
                                            'altitude': flight.get('geography', {}).get('altitude'),
                                            'velocity': flight.get('speed', {}).get('horizontal'),
                                            'heading': flight.get('geography', {}).get('direction'),
                                            'registration': flight.get('aircraft', {}).get('registration', ''),
                                            'type': flight.get('aircraft', {}).get('iata', ''),
                                            'source': f'Aviation Stack API Key {key_idx+1} ({airport})',
                                            'origin_country': flight.get('geography', {}).get('country', '')
                                        }
                                        all_aircraft.append(aircraft_info)
                                        airport_military += 1
                                
                                if airport_military > 0:
                                    logger.info(f"Aviation Stack {airport}: {airport_military} military aircraft")
                                    
                        elif response.status == 429:
                            logger.warning(f"Aviation Stack API {key_idx+1} rate limited for {airport}")
                            await asyncio.sleep(3)
                            break  # Switch to next key
                        elif response.status == 403:
                            logger.warning(f"Aviation Stack API {key_idx+1} access forbidden for {airport}")
                            break  # Switch to next key
                        else:
                            logger.warning(f"Aviation Stack API {key_idx+1} returned status {response.status} for {airport}")
                            
                except Exception as e:
                    logger.error(f"Error querying Aviation Stack {airport} with key {key_idx+1}: {e}")
                    continue
                    
                await asyncio.sleep(0.5)  # Rate limiting between airports
        
        logger.info(f"Aviation Stack APIs: Total {len(all_aircraft)} military aircraft detected")
        return all_aircraft

    def determine_country_by_icao(self, icao24: str) -> str:
        """Determine country by ICAO hex code"""
        if not icao24:
            return "Unknown"
        
        icao_upper = icao24.upper()
        
        if icao_upper.startswith(('AE', 'AD', 'AC', 'AB', 'AA')):
            return "United States"
        elif icao_upper.startswith(('40', '41', '42', '43')):
            return "United Kingdom"
        elif icao_upper.startswith(('3C', '3D')):
            return "Germany"
        elif icao_upper.startswith(('C0', 'C1')):
            return "Canada"
        elif icao_upper.startswith(('86', '87')):
            return "Japan"
        else:
            return "International"

    async def send_enhanced_notification(self, aircraft: Dict):
        """Send enhanced military notification to both channels"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return

            flight_channel = guild.get_channel(1373451738379583529)
            visitor_channel = guild.get_channel(1398434597968019547)

            # Create comprehensive embed
            embed = discord.Embed(
                title="🔒 ENHANCED MILITARY DETECTION",
                description=f"**{aircraft.get('callsign', 'CLASSIFIED')}** - Premium API Source",
                color=0xff0000,
                timestamp=datetime.now(timezone.utc)
            )

            # Aircraft identification
            embed.add_field(
                name="✈️ Aircraft Identification",
                value=(
                    f"**ICAO24:** {aircraft.get('icao24', 'Unknown')}\n"
                    f"**Registration:** {aircraft.get('registration', 'Classified')}\n"
                    f"**Country:** {aircraft.get('origin_country', 'Unknown')}\n"
                    f"**Source:** {aircraft.get('source', 'Premium API')}"
                ),
                inline=True
            )

            # Position data
            lat = aircraft.get('latitude')
            lon = aircraft.get('longitude')
            alt = aircraft.get('altitude')
            vel = aircraft.get('velocity')

            embed.add_field(
                name="📍 Position & Status",
                value=(
                    f"**Location:** {lat:.4f}, {lon:.4f}\n" if lat and lon else "**Location:** Classified\n" +
                    f"**Altitude:** {int(alt):,} ft\n" if alt and str(alt).replace('.','').replace('-','').isdigit() else "**Altitude:** Unknown\n" +
                    f"**Speed:** {int(vel)} kts" if vel and str(vel).replace('.','').replace('-','').isdigit() else "**Speed:** Unknown"
                ),
                inline=True
            )

            embed.set_footer(
                text=f"Enhanced Premium Military Tracker • {datetime.now().strftime('%A at %I:%M %p')}",
                icon_url="https://cdn.discordapp.com/attachments/872042429472178211/1328948377810894858/military_icon.png"
            )

            # Send to both channels
            channels_sent = []
            for channel, name in [(flight_channel, 'flight'), (visitor_channel, 'visitor notice')]:
                if channel:
                    try:
                        await channel.send(embed=embed)
                        channels_sent.append(name)
                    except Exception as e:
                        logger.warning(f"Error sending to {name} channel: {e}")

            if channels_sent:
                logger.info(f"Enhanced notification sent for {aircraft.get('callsign', 'CLASSIFIED')} to {' and '.join(channels_sent)} channels")

        except Exception as e:
            logger.error(f"Error sending enhanced notification: {e}")

    async def run_enhanced_monitoring(self):
        """Run enhanced monitoring cycle maximizing premium API usage"""
        try:
            logger.info("🚀 Starting Enhanced Premium API Military Monitoring")
            
            # Query all premium sources simultaneously
            adsb_task = asyncio.create_task(self.query_adsb_premium_comprehensive())
            aviation_stack_task = asyncio.create_task(self.query_aviation_stack_comprehensive())
            
            # Wait for all queries to complete
            adsb_aircraft = await adsb_task
            aviation_stack_aircraft = await aviation_stack_task
            
            # Combine and deduplicate
            all_aircraft = adsb_aircraft + aviation_stack_aircraft
            unique_aircraft = []
            seen_icao = set()
            
            for aircraft in all_aircraft:
                icao = aircraft.get('icao24', '')
                if icao and icao not in seen_icao:
                    seen_icao.add(icao)
                    unique_aircraft.append(aircraft)
            
            logger.info(f"🎯 Enhanced Detection Summary: {len(unique_aircraft)} unique military aircraft from premium APIs")
            
            # Send notifications (increased limit for premium sources)
            notification_count = 0
            for aircraft in unique_aircraft[:50]:  # Increased limit for premium sources
                aircraft_hash = hashlib.md5(
                    f"{aircraft.get('icao24', '')}{aircraft.get('callsign', '')}{int(time.time() // 300)}".encode()
                ).hexdigest()
                
                if aircraft_hash not in self.detected_hashes:
                    self.detected_hashes.add(aircraft_hash)
                    await self.send_enhanced_notification(aircraft)
                    notification_count += 1
                    await asyncio.sleep(2)  # Faster notifications for premium data
            
            logger.info(f"✅ Sent {notification_count} premium military notifications to both channels")
            
        except Exception as e:
            logger.error(f"Error in enhanced monitoring: {e}")

# Discord bot setup for standalone operation
if __name__ == "__main__":
    intents = discord.Intents.default()
    intents.message_content = True
    bot = discord.Client(intents=intents)

    @bot.event
    async def on_ready():
        logger.info(f'{bot.user} connected - Enhanced Premium Military Tracker active')
        tracker = EnhancedPremiumAPITracker(bot)
        
        # Run monitoring cycles
        while True:
            try:
                await tracker.run_enhanced_monitoring()
                await asyncio.sleep(120)  # 2-minute cycles for premium data
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                await asyncio.sleep(60)

    TOKEN = os.getenv('DISCORD_BOT_TOKEN')
    if TOKEN:
        bot.run(TOKEN)
    else:
        logger.error("DISCORD_BOT_TOKEN not found")