#!/usr/bin/env python3
"""
Enhanced Military Flight Tracker
Real-time monitoring of military aircraft takeoffs, landings, and special operations
"""

import discord
from discord.ext import commands, tasks
import aiohttp
import asyncio
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import logging
from datetime import datetime, timezone, timedelta
import json
import hashlib

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MilitaryFlightTracker:
    """Enhanced military flight tracking system"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db_url = os.getenv('DATABASE_URL')
        self.session = None
        
        # Enhanced API configurations with RapidAPI premium access
        self.rapid_api_key = os.getenv('RAPID_API_KEY')
        
        self.apis = {
            'adsb_exchange_premium': {
                'url': 'https://adsbexchange-com1.p.rapidapi.com/v2/aircraft/',
                'headers': {
                    'X-RapidAPI-Key': self.rapid_api_key,
                    'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
                }
            },
            'adsb_exchange_free': {
                'url': 'https://globe.adsbexchange.com/data/aircraft.json',
                'headers': {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            },
            'opensky': {
                'url': 'https://opensky-network.org/api/states/all',
                'headers': {'User-Agent': 'MilitaryFlightTracker/1.0'}
            },
            'rapidapi_flight_sim': {
                'url': 'https://adsbx-flight-sim-traffic.p.rapidapi.com/api/aircraft/json',
                'headers': {
                    'X-RapidAPI-Key': self.rapid_api_key,
                    'X-RapidAPI-Host': 'adsbx-flight-sim-traffic.p.rapidapi.com'
                }
            }
        }
        
        # Military bases and airports to monitor - EXPANDED COVERAGE
        self.military_bases = {
            # Major Air Force Bases
            'KADW': {'name': 'Andrews Air Force Base', 'coords': [38.8101, -76.8670]},
            'KEDW': {'name': 'Edwards AFB', 'coords': [34.9054, -117.8839]},
            'KWRI': {'name': 'Wright-Patterson AFB', 'coords': [39.8261, -84.0483]},
            'KBAF': {'name': 'Westover Air Reserve Base', 'coords': [42.1966, -72.5386]},
            'KTIK': {'name': 'Tinker AFB', 'coords': [35.4148, -97.3867]},
            'KOFF': {'name': 'Offutt AFB', 'coords': [41.1184, -95.9146]},
            'KNDZ': {'name': 'Nellis AFB', 'coords': [36.2361, -115.0347]},
            'KLUF': {'name': 'Luke AFB', 'coords': [33.5353, -112.3830]},
            'KDMA': {'name': 'Davis-Monthan AFB', 'coords': [32.1665, -110.8832]},
            'KBKF': {'name': 'Buckley AFB', 'coords': [39.7016, -104.7516]},
            'KEND': {'name': 'Vance AFB', 'coords': [36.3394, -97.9172]},
            'KRND': {'name': 'Randolph AFB', 'coords': [29.5297, -98.2789]},
            'KSKF': {'name': 'Lackland AFB', 'coords': [29.3844, -98.5814]},
            'KBAD': {'name': 'Barksdale AFB', 'coords': [32.5018, -93.6627]},
            'KEFD': {'name': 'Ellington AFB', 'coords': [29.6073, -95.1588]},
            'KIAH': {'name': 'Bush Intercontinental (Military)', 'coords': [29.9844, -95.3414]},
            'KNGZ': {'name': 'NAS Alameda', 'coords': [37.7861, -122.3186]},
            'KTCM': {'name': 'McChord AFB', 'coords': [47.1378, -122.4764]},
            'KFAI': {'name': 'Fairchild AFB', 'coords': [47.6153, -117.6558]},
            'KMTC': {'name': 'Selfridge ANGB', 'coords': [42.6086, -82.8419]},
            
            # Naval Air Stations & Marine Corps
            'KNGP': {'name': 'Norfolk Naval Station', 'coords': [36.9376, -76.2897]},
            'KNKX': {'name': 'Miramar MCAS', 'coords': [32.8677, -117.1417]},
            'KNIP': {'name': 'NAS Jacksonville', 'coords': [30.2356, -81.6806]},
            'KNSE': {'name': 'NAS Whidbey Island', 'coords': [48.3520, -122.6556]},
            'KNTU': {'name': 'NAS Oceana', 'coords': [36.8206, -76.0331]},
            'KNGU': {'name': 'NAS Point Mugu', 'coords': [34.1203, -119.1211]},
            'KNBC': {'name': 'NAS Corpus Christi', 'coords': [27.6927, -97.2906]},
            'KNYL': {'name': 'MCAS Yuma', 'coords': [32.6565, -114.6060]},
            'KNHK': {'name': 'MCAS New River', 'coords': [34.7082, -77.4403]},
            'KBPK': {'name': 'MCAS Beaufort', 'coords': [32.4769, -80.7234]},
            'KNQI': {'name': 'MCAS Quantico', 'coords': [38.5019, -77.3053]},
            'KNKN': {'name': 'NAS Kingsville', 'coords': [27.5072, -97.8094]},
            'KNPA': {'name': 'NAS Pensacola', 'coords': [30.3528, -87.3069]},
            
            # Army Aviation & Joint Bases
            'KFTK': {'name': 'Fort Knox Army Airfield', 'coords': [37.9070, -85.9719]},
            'KFRI': {'name': 'Pope Army Airfield', 'coords': [35.1715, -79.0145]},
            'KHLR': {'name': 'Fort Hood (Killeen)', 'coords': [31.1387, -97.7144]},
            'KCQB': {'name': 'Fort Campbell', 'coords': [36.6685, -87.4664]},
            'KGVT': {'name': 'Majors Airport (Greenville)', 'coords': [33.0678, -96.0653]},
            'KHUA': {'name': 'Redstone Arsenal', 'coords': [34.6794, -86.6886]},
            'KMLB': {'name': 'Melbourne International', 'coords': [28.1028, -80.6453]},
            
            # Coast Guard Air Stations
            'KOTH': {'name': 'CGAS North Bend', 'coords': [43.4172, -124.2469]},
            'KCQF': {'name': 'CGAS Mobile', 'coords': [30.6264, -88.0683]},
            'KPVG': {'name': 'CGAS Traverse City', 'coords': [44.7411, -85.5822]},
            'KACY': {'name': 'CGAS Atlantic City', 'coords': [39.4576, -74.5772]},
            
            # Strategic & Special Operations
            'KPSM': {'name': 'Portsmouth Naval Shipyard', 'coords': [43.0773, -70.7363]},
            'KPOB': {'name': 'Pope AAF (Special Operations)', 'coords': [35.1715, -79.0145]},
            'KCHS': {'name': 'Charleston AFB', 'coords': [32.8986, -80.0406]},
            'KBWI': {'name': 'BWI (NSA/CIA)', 'coords': [39.1754, -76.6683]},
            'KIAD': {'name': 'Dulles (CIA/Military)', 'coords': [38.9445, -77.4558]},
            
            # Training & Testing Facilities
            'KPAM': {'name': 'Tyndall AFB', 'coords': [30.0697, -85.5753]},
            'KEVB': {'name': 'New Smyrna Beach', 'coords': [29.0584, -80.9483]},
            'KEGV': {'name': 'Eagle Lake', 'coords': [27.9889, -81.7781]}
        }
        
        # Military aircraft identifiers - EXPANDED
        self.military_identifiers = {
            'callsigns': ['RCH', 'REACH', 'SAM', 'VENUS', 'KNIFE', 'SENTRY', 'COBRA', 'CASTLE', 'GRIM', 'DEATH', 
                         'TORCH', 'SABRE', 'STEEL', 'IRON', 'THUNDER', 'LIGHTNING', 'STORM', 'HAWK', 'EAGLE', 'FALCON',
                         'VIPER', 'PHANTOM', 'GHOST', 'SHADOW', 'RAVEN', 'WOLF', 'TIGER', 'LION', 'BEAR', 'SHARK',
                         'DRAGON', 'PHOENIX', 'DEMON', 'ANGEL', 'KNIGHT', 'WARRIOR', 'GUARDIAN', 'SENTINEL', 'RANGER'],
            'aircraft_types': ['C130', 'C17', 'KC135', 'KC46', 'B52', 'F16', 'F18', 'F22', 'F35', 'A10', 'CV22', 'MV22',
                              'C5', 'C141', 'KC10', 'E3', 'E4', 'E6', 'RC135', 'U2', 'B1', 'B2', 'F117', 'AC130',
                              'MC130', 'HC130', 'EC130', 'WC130', 'C12', 'C20', 'C21', 'C26', 'C27', 'C32', 'C37', 'C40'],
            'hex_codes': ['AE04', 'AE05', 'AE06', 'AE07', 'AE08', 'AE09', 'AE0A', 'AE0B', 'AE0C', 'AE0D']  # US Military hex ranges
        }
        
        # Start monitoring
        if not self.military_flight_monitor.is_running():
            self.military_flight_monitor.start()
            logger.info("✈️ Military flight monitoring started")
    
    async def get_session(self):
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
        return self.session
    
    def get_db_connection(self):
        """Get database connection"""
        return psycopg2.connect(self.db_url, cursor_factory=RealDictCursor)
    
    async def is_duplicate_flight(self, flight_id, activity_type):
        """Check if flight activity already tracked"""
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            cur.execute("""
                SELECT COUNT(*) as count FROM update_hashes 
                WHERE source = 'military_flights' 
                AND hash_value = %s
                AND created_at > NOW() - INTERVAL '6 hours'
            """, (f"{flight_id}_{activity_type}",))
            
            result = cur.fetchone()
            cur.close()
            conn.close()
            
            is_duplicate = result['count'] > 0
            
            if not is_duplicate:
                # Store new activity
                conn = self.get_db_connection()
                cur = conn.cursor()
                cur.execute("""
                    INSERT INTO update_hashes (source, hash_value, created_at)
                    VALUES ('military_flights', %s, NOW())
                """, (f"{flight_id}_{activity_type}",))
                conn.commit()
                cur.close()
                conn.close()
            
            return is_duplicate
            
        except Exception as e:
            logger.error(f"Error checking duplicate flight: {e}")
            return False
    
    @tasks.loop(minutes=2)
    async def military_flight_monitor(self):
        """Monitor military flights every 2 minutes with premium APIs"""
        try:
            logger.info("✈️ Checking military flight activity with premium APIs...")
            
            if self.rapid_api_key:
                logger.info("🎯 Using premium ADS-B Exchange data via RapidAPI")
                await self.check_adsb_premium()
                await self.check_rapidapi_flight_sim()
            else:
                logger.info("📡 Using free APIs")
                await self.check_adsb_exchange()
            
            await self.check_opensky_network()
            await self.check_base_vicinity()
            
        except Exception as e:
            logger.error(f"Error in military flight monitor: {e}")
    
    async def check_adsb_premium(self):
        """Check premium ADS-B Exchange via RapidAPI"""
        try:
            session = await self.get_session()
            
            async with session.get(self.apis['adsb_exchange_premium']['url'], 
                                 headers=self.apis['adsb_exchange_premium']['headers']) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    military_aircraft = []
                    for aircraft in data.get('ac', []):  # RapidAPI format uses 'ac' array
                        if self.is_military_aircraft_premium(aircraft):
                            military_aircraft.append(aircraft)
                    
                    logger.info(f"🎯 Found {len(military_aircraft)} military aircraft on Premium ADS-B Exchange")
                    
                    for aircraft in military_aircraft[:15]:  # Premium allows more processing
                        await self.process_military_aircraft_premium(aircraft, 'adsb_exchange_premium')
                        
                elif response.status == 429:
                    logger.warning("⚠️ RapidAPI rate limit reached, falling back to free API")
                    await self.check_adsb_exchange()
                else:
                    logger.error(f"Premium ADS-B API error: {response.status}")
                    await self.check_adsb_exchange()
                        
        except Exception as e:
            logger.error(f"Error checking premium ADS-B Exchange: {e}")
            await self.check_adsb_exchange()  # Fallback to free

    async def check_rapidapi_flight_sim(self):
        """Check RapidAPI Flight Sim Traffic for additional military data"""
        try:
            session = await self.get_session()
            
            async with session.get(self.apis['rapidapi_flight_sim']['url'], 
                                 headers=self.apis['rapidapi_flight_sim']['headers']) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    military_aircraft = []
                    for aircraft in data.get('aircraft', []):
                        if self.is_military_aircraft(aircraft):
                            military_aircraft.append(aircraft)
                    
                    logger.info(f"🛩️ Found {len(military_aircraft)} military aircraft on Flight Sim API")
                    
                    for aircraft in military_aircraft[:10]:
                        await self.process_military_aircraft(aircraft, 'rapidapi_flight_sim')
                        
        except Exception as e:
            logger.error(f"Error checking RapidAPI Flight Sim: {e}")

    async def check_adsb_exchange(self):
        """Check free ADS-B Exchange for military aircraft (fallback)"""
        try:
            session = await self.get_session()
            
            async with session.get(self.apis['adsb_exchange_free']['url'], 
                                 headers=self.apis['adsb_exchange_free']['headers']) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    military_aircraft = []
                    for aircraft in data.get('aircraft', []):
                        if self.is_military_aircraft(aircraft):
                            military_aircraft.append(aircraft)
                    
                    logger.info(f"📡 Found {len(military_aircraft)} military aircraft on Free ADS-B Exchange")
                    
                    for aircraft in military_aircraft[:10]:
                        await self.process_military_aircraft(aircraft, 'adsb_exchange_free')
                        
        except Exception as e:
            logger.error(f"Error checking free ADS-B Exchange: {e}")
    
    async def check_opensky_network(self):
        """Check OpenSky Network for military flights"""
        try:
            session = await self.get_session()
            
            async with session.get(self.apis['opensky']['url'],
                                 headers=self.apis['opensky']['headers']) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    military_flights = []
                    if data.get('states'):
                        for state in data['states']:
                            # OpenSky state vector format: [icao24, callsign, origin_country, ...]
                            if len(state) > 1:
                                callsign = state[1]
                                if callsign and self.is_military_callsign(callsign.strip()):
                                    flight_data = {
                                        'icao24': state[0],
                                        'callsign': callsign.strip(),
                                        'latitude': state[6],
                                        'longitude': state[5],
                                        'altitude': state[7],
                                        'velocity': state[9],
                                        'heading': state[10]
                                    }
                                    military_flights.append(flight_data)
                    
                    logger.info(f"Found {len(military_flights)} military flights on OpenSky")
                    
                    for flight in military_flights[:10]:
                        await self.process_military_aircraft(flight, 'opensky')
                        
        except Exception as e:
            logger.error(f"Error checking OpenSky Network: {e}")
    
    async def check_base_vicinity(self):
        """Check for aircraft near military bases"""
        try:
            session = await self.get_session()
            
            for base_code, base_info in self.military_bases.items():
                lat, lon = base_info['coords']
                
                # Use OpenSky Network with geographic bounds
                bbox_url = f"{self.apis['opensky']['url']}?lamin={lat-0.1}&lomin={lon-0.1}&lamax={lat+0.1}&lomax={lon+0.1}"
                
                async with session.get(bbox_url, headers=self.apis['opensky']['headers']) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if data.get('states'):
                            for state in data['states']:
                                if len(state) > 10:
                                    aircraft_data = {
                                        'icao24': state[0],
                                        'callsign': state[1].strip() if state[1] else 'UNKNOWN',
                                        'latitude': state[6],
                                        'longitude': state[5],
                                        'altitude': state[7],
                                        'velocity': state[9],
                                        'base_vicinity': base_info['name']
                                    }
                                    
                                    if self.is_military_aircraft(aircraft_data):
                                        await self.process_base_activity(aircraft_data, base_code, base_info)
                
                # Small delay to avoid rate limiting
                await asyncio.sleep(0.5)
                
        except Exception as e:
            logger.error(f"Error checking base vicinity: {e}")
    
    def is_military_aircraft_premium(self, aircraft):
        """Enhanced military aircraft detection for premium API format"""
        try:
            # Premium API uses different field names
            callsign = aircraft.get('call', aircraft.get('callsign', '')).upper().strip()
            icao24 = aircraft.get('hex', aircraft.get('icao24', '')).upper()
            registration = aircraft.get('reg', '').upper()
            aircraft_type = aircraft.get('t', aircraft.get('type', '')).upper()
            
            # Check callsign patterns
            if any(pattern in callsign for pattern in self.military_identifiers['callsigns']):
                return True
            
            # Check ICAO hex codes (US Military ranges)
            if icao24.startswith(tuple(self.military_identifiers['hex_codes'])):
                return True
            
            # Check aircraft type codes
            if any(mil_type in aircraft_type for mil_type in self.military_identifiers['aircraft_types']):
                return True
            
            # Check registration for military patterns
            if registration and any(pattern in registration for pattern in ['USAF', 'USN', 'USMC', 'USCG']):
                return True
            
            # Special callsign patterns
            if (callsign.startswith(('ARMY', 'NAVY', 'USAF', 'USCG', 'USMC', 'GUARD')) or
                'MILITARY' in callsign or
                'RESCUE' in callsign or
                callsign.endswith(('01', '02', '03', '04', '05')) and len(callsign) <= 6):
                return True
            
            return False
            
        except Exception:
            return False

    def is_military_aircraft(self, aircraft):
        """Enhanced military aircraft detection for standard API format"""
        try:
            callsign = aircraft.get('callsign', '').upper().strip()
            icao24 = aircraft.get('icao24', '').upper()
            
            # Check callsign patterns
            if any(pattern in callsign for pattern in self.military_identifiers['callsigns']):
                return True
            
            # Check ICAO hex codes (US Military ranges)
            if icao24.startswith(tuple(self.military_identifiers['hex_codes'])):
                return True
            
            # Check for military aircraft types in callsign
            if any(aircraft_type in callsign for aircraft_type in self.military_identifiers['aircraft_types']):
                return True
            
            # Special patterns
            if (callsign.startswith(('ARMY', 'NAVY', 'USAF', 'USCG', 'USMC')) or
                'MILITARY' in callsign or
                callsign.endswith(('01', '02', '03', '04', '05')) and len(callsign) <= 6):
                return True
            
            return False
            
        except Exception:
            return False
    
    def is_military_callsign(self, callsign):
        """Check if callsign indicates military aircraft"""
        if not callsign:
            return False
        
        callsign = callsign.upper().strip()
        return any(pattern in callsign for pattern in self.military_identifiers['callsigns'])
    
    async def process_military_aircraft_premium(self, aircraft, source):
        """Process detected military aircraft from premium API"""
        try:
            callsign = aircraft.get('call', aircraft.get('callsign', 'UNKNOWN'))
            hex_code = aircraft.get('hex', aircraft.get('icao24', 'UNKNOWN'))
            flight_id = f"{callsign}_{hex_code}"
            
            if not await self.is_duplicate_flight(flight_id, 'detection'):
                await self.send_military_detection_premium(aircraft, source)
                
        except Exception as e:
            logger.error(f"Error processing premium military aircraft: {e}")

    async def process_military_aircraft(self, aircraft, source):
        """Process detected military aircraft from standard API"""
        try:
            callsign = aircraft.get('callsign', 'UNKNOWN')
            flight_id = f"{callsign}_{aircraft.get('icao24', 'UNKNOWN')}"
            
            if not await self.is_duplicate_flight(flight_id, 'detection'):
                await self.send_military_detection(aircraft, source)
                
        except Exception as e:
            logger.error(f"Error processing military aircraft: {e}")
    
    async def process_base_activity(self, aircraft, base_code, base_info):
        """Process aircraft activity near military bases"""
        try:
            callsign = aircraft.get('callsign', 'UNKNOWN')
            altitude = aircraft.get('altitude', 0)
            
            # Determine if takeoff or landing based on altitude
            activity_type = 'takeoff' if altitude and altitude > 500 else 'landing'
            
            flight_id = f"{callsign}_{base_code}"
            
            if not await self.is_duplicate_flight(flight_id, activity_type):
                await self.send_base_activity(aircraft, base_code, base_info, activity_type)
                
        except Exception as e:
            logger.error(f"Error processing base activity: {e}")
    
    async def send_military_detection_premium(self, aircraft, source):
        """Send premium military aircraft detection notification"""
        try:
            # Send military updates to both channels
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return
                
            # Get both channels
            visitor_channel = guild.get_channel(1373451738379583529)  # visitor-notice
            custom_channel = guild.get_channel(1393904621793312851)   # custom channel
            
            channels = [ch for ch in [visitor_channel, custom_channel] if ch is not None]
            if not channels:
                return
                
                callsign = aircraft.get('call', aircraft.get('callsign', 'UNKNOWN'))
                altitude = aircraft.get('alt_baro', aircraft.get('altitude', 'Unknown'))
                velocity = aircraft.get('gs', aircraft.get('velocity', 'Unknown'))
                aircraft_type = aircraft.get('t', 'Unknown')
                registration = aircraft.get('reg', 'Unknown')
                
                # Premium APIs provide more data
                embed = discord.Embed(
                    title="🎯 Military Aircraft Detected (Premium)",
                    description=f"**{callsign}** tracked via {source.replace('_', ' ').title()}",
                    color=0xff6b35,  # Orange for premium
                    timestamp=datetime.now(timezone.utc)
                )
                
                # Position data
                lat = aircraft.get('lat', aircraft.get('latitude'))
                lon = aircraft.get('lon', aircraft.get('longitude'))
                if lat and lon:
                    embed.add_field(
                        name="📍 Position",
                        value=f"{lat:.4f}, {lon:.4f}",
                        inline=True
                    )
                
                # Aircraft details
                if aircraft_type != 'Unknown':
                    embed.add_field(name="✈️ Type", value=aircraft_type, inline=True)
                
                if registration != 'Unknown':
                    embed.add_field(name="🔖 Registration", value=registration, inline=True)
                
                # Flight data
                if altitude != 'Unknown':
                    embed.add_field(
                        name="🔺 Altitude",
                        value=f"{altitude:,} ft" if isinstance(altitude, (int, float)) else str(altitude),
                        inline=True
                    )
                
                if velocity != 'Unknown':
                    embed.add_field(
                        name="⚡ Speed",
                        value=f"{velocity:.0f} kt" if isinstance(velocity, (int, float)) else str(velocity),
                        inline=True
                    )
                
                # Track heading
                track = aircraft.get('track', aircraft.get('heading'))
                if track:
                    embed.add_field(name="🧭 Heading", value=f"{track}°", inline=True)
                
                # Add departure/arrival information if available
                route_info = []
                departure = aircraft.get('departure')
                arrival = aircraft.get('arrival')
                
                if departure and departure != 'Unknown':
                    route_info.append(f"🛫 From: {departure}")
                if arrival and arrival != 'Unknown':
                    route_info.append(f"🛬 To: {arrival}")
                
                if route_info:
                    embed.add_field(
                        name="🗺️ Route",
                        value="\n".join(route_info),
                        inline=False
                    )
                
                embed.set_footer(text="🎯 Premium Military Flight Tracker • ADS-B Exchange")
                
                # Send to both channels
                for channel in channels:
                    await channel.send(embed=embed)
                logger.info(f"🎯 Sent premium military detection to {len(channels)} channels: {callsign} ({aircraft_type})")
                
        except Exception as e:
            logger.error(f"Error sending premium military detection: {e}")

    async def send_military_detection(self, aircraft, source):
        """Send standard military aircraft detection notification"""
        try:
            # Send military updates to both channels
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
            altitude = aircraft.get('altitude', 'Unknown')
            velocity = aircraft.get('velocity', 'Unknown')
            
            embed = discord.Embed(
                    title="✈️ Military Aircraft Detected",
                    description=f"**{callsign}** tracked via {source.replace('_', ' ').title()}",
                    color=0x2f3136,
                    timestamp=datetime.now(timezone.utc)
                )
            
            if aircraft.get('latitude') and aircraft.get('longitude'):
                embed.add_field(
                        name="📍 Position",
                        value=f"{aircraft['latitude']:.4f}, {aircraft['longitude']:.4f}",
                        inline=True
                    )
            
            if altitude != 'Unknown':
                embed.add_field(
                        name="🔺 Altitude",
                        value=f"{altitude:,} ft" if isinstance(altitude, (int, float)) else str(altitude),
                        inline=True
                    )
                
                if velocity != 'Unknown':
                    embed.add_field(
                        name="⚡ Speed",
                        value=f"{velocity:.0f} kt" if isinstance(velocity, (int, float)) else str(velocity),
                        inline=True
                    )
            
            # Add departure/arrival information if available
            route_info = []
            departure = aircraft.get('departure')
            arrival = aircraft.get('arrival')
            
            if departure and departure != 'Unknown':
                route_info.append(f"🛫 From: {departure}")
            if arrival and arrival != 'Unknown':
                route_info.append(f"🛬 To: {arrival}")
            
            if route_info:
                embed.add_field(
                    name="🗺️ Route",
                    value="\n".join(route_info),
                    inline=False
                )
                
            embed.set_footer(text="📡 Military Flight Tracker")
            
            # Send to both channels
            for channel in channels:
                await channel.send(embed=embed)
            logger.info(f"Sent military detection to {len(channels)} channels: {callsign}")
                
        except Exception as e:
            logger.error(f"Error sending military detection: {e}")
    
    async def send_base_activity(self, aircraft, base_code, base_info, activity_type):
        """Send military base activity notification"""
        try:
            # Send military updates to both channels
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
            base_name = base_info['name']
            
            activity_emoji = "🛫" if activity_type == "takeoff" else "🛬"
            
            embed = discord.Embed(
                title=f"{activity_emoji} Military Base Activity",
                description=f"**{callsign}** {activity_type} at {base_name}",
                color=0xff6b35 if activity_type == "takeoff" else 0x4CAF50,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🏛️ Base",
                value=f"{base_name} ({base_code})",
                inline=True
            )
            
            if aircraft.get('altitude'):
                embed.add_field(
                    name="🔺 Altitude",
                    value=f"{aircraft['altitude']:,} ft",
                    inline=True
                )
            
            embed.add_field(
                name="🕐 Time",
                value=f"<t:{int(datetime.now().timestamp())}:R>",
                inline=True
            )
            
            # Add departure/arrival information if available
            route_info = []
            departure = aircraft.get('departure')
            arrival = aircraft.get('arrival')
            
            if departure and departure != 'Unknown':
                route_info.append(f"🛫 From: {departure}")
            if arrival and arrival != 'Unknown':
                route_info.append(f"🛬 To: {arrival}")
            
            if route_info:
                embed.add_field(
                    name="🗺️ Route",
                    value="\n".join(route_info),
                    inline=False
                )
            
            embed.set_footer(text="🎯 Military Base Monitor")
            
            # Send to both channels
            for channel in channels:
                await channel.send(embed=embed)
            logger.info(f"Sent base activity to {len(channels)} channels: {callsign} {activity_type} at {base_code}")
                
        except Exception as e:
            logger.error(f"Error sending base activity: {e}")
    
    async def get_guilds_with_updates(self):
        """Get guilds configured for updates"""
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            cur.execute("""
                SELECT guild_id, updates_channel_id 
                FROM guild_configurations 
                WHERE updates_channel_id IS NOT NULL
            """)
            
            guilds = cur.fetchall()
            cur.close()
            conn.close()
            
            return [(guild['guild_id'], guild['updates_channel_id']) for guild in guilds]
            
        except Exception as e:
            logger.error(f"Error getting guilds with updates: {e}")
            return []

async def run_military_tracker():
    """Run the military flight tracker service"""
    logger.info("🚀 Starting Military Flight Tracker Service...")
    
    try:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = commands.Bot(command_prefix='!', intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"✈️ Military Flight Tracker connected as {bot.user}")
            
            # Initialize tracker
            tracker = MilitaryFlightTracker(bot)
            
            logger.info("✅ Military Flight Tracker service online")
            logger.info("🎯 Monitoring military bases:")
            for code, info in tracker.military_bases.items():
                logger.info(f"   {code}: {info['name']}")
            
            # Send startup notification
            guild_id = 872042429472178208
            channel_id = 1328948377810894858  # council-decrees (correct ID)
            
            guild = bot.get_guild(guild_id)
            if guild:
                channel = guild.get_channel(channel_id)
                if channel:
                    embed = discord.Embed(
                        title="✈️ Military Flight Tracker Online",
                        description="Real-time monitoring of military aircraft activity",
                        color=0x2f3136
                    )
                    embed.add_field(
                        name="🎯 Monitoring",
                        value="• Military base takeoffs/landings\n• Special operations flights\n• ADS-B Exchange data\n• OpenSky Network feed",
                        inline=False
                    )
                    embed.add_field(
                        name="⏰ Check Interval",
                        value="Every 2 minutes",
                        inline=True
                    )
                    embed.add_field(
                        name="📡 API Status",
                        value="Premium RapidAPI + Free OpenSky",
                        inline=True
                    )
                    embed.set_footer(text="Military Flight Tracker Service")
                    
                    await channel.send(embed=embed)
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")
            
    except Exception as e:
        logger.error(f"Military tracker error: {e}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == "__main__":
    asyncio.run(run_military_tracker())