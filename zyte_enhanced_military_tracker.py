#!/usr/bin/env python3
"""
Zyte-Enhanced Military Aircraft Tracker
Uses Zyte proxy service to bypass API rate limiting for stable deployment
"""

import asyncio
import aiohttp
import discord
import json
import os
import time
import psycopg2
import base64
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Set, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ZyteEnhancedMilitaryTracker:
    def __init__(self):
        self.session = None
        self.db_conn = None
        self.detected_aircraft = {}
        self.flight_channel_id = 1398434597968019547
        self.visitor_channel_id = 1373451738379583529
        
        # Zyte API configuration
        self.zyte_api_key = os.getenv('ZYTE_API_KEY')
        self.zyte_base_url = "https://api.zyte.com/v1/extract"
        
        # Enhanced aircraft identification database
        self.aircraft_database = {
            'RCH': {'model': 'C-17A Globemaster III', 'operator': 'US Air Force', 'manufacturer': 'Boeing', 'type': 'Strategic Transport'},
            'REACH': {'model': 'C-17A Globemaster III', 'operator': 'US Air Force', 'manufacturer': 'Boeing', 'type': 'Strategic Transport'},
            'CNV': {'model': 'C-130J Super Hercules', 'operator': 'US Air Force', 'manufacturer': 'Lockheed Martin', 'type': 'Tactical Transport'},
            'CONVOY': {'model': 'C-130J Super Hercules', 'operator': 'US Air Force', 'manufacturer': 'Lockheed Martin', 'type': 'Tactical Transport'},
            'RAPTOR': {'model': 'F-22A Raptor', 'operator': 'US Air Force', 'manufacturer': 'Lockheed Martin', 'type': 'Air Superiority Fighter'},
            'SHELL': {'model': 'KC-135R Stratotanker', 'operator': 'US Air Force', 'manufacturer': 'Boeing', 'type': 'Aerial Refueling'},
            'COPPER': {'model': 'KC-135R Stratotanker', 'operator': 'US Air Force', 'manufacturer': 'Boeing', 'type': 'Aerial Refueling'},
            'TEXACO': {'model': 'KC-135R Stratotanker', 'operator': 'US Air Force', 'manufacturer': 'Boeing', 'type': 'Aerial Refueling'},
            'BUFF': {'model': 'B-52H Stratofortress', 'operator': 'US Air Force', 'manufacturer': 'Boeing', 'type': 'Strategic Bomber'},
            'BONE': {'model': 'B-1B Lancer', 'operator': 'US Air Force', 'manufacturer': 'Rockwell', 'type': 'Strategic Bomber'},
            'AXB': {'model': 'B-52H Stratofortress', 'operator': 'US Air Force', 'manufacturer': 'Boeing', 'type': 'Strategic Bomber'},
            'AIC': {'model': 'C-130J Super Hercules', 'operator': 'US Air Force', 'manufacturer': 'Lockheed Martin', 'type': 'Tactical Transport'},
            'IGO': {'model': 'US Intelligence Aircraft', 'operator': 'US Air Force', 'manufacturer': 'Classified', 'type': 'Intelligence/Surveillance'},
            'SAMU': {'model': 'EC145 Eurocopter', 'operator': 'German Air Force', 'manufacturer': 'Eurocopter', 'type': 'Medical Helicopter'},
            'RNGR': {'model': 'US Navy Aircraft', 'operator': 'US Navy', 'manufacturer': 'Military', 'type': 'Naval Operations'},
            'SAM': {'model': 'Presidential Aircraft', 'operator': 'US Air Force', 'manufacturer': 'Boeing', 'type': 'VIP Transport'},
            'AF1': {'model': 'Air Force One', 'operator': 'US Air Force', 'manufacturer': 'Boeing', 'type': 'Presidential Transport'},
            'SPAR': {'model': 'US Government Aircraft', 'operator': 'US Air Force', 'manufacturer': 'Military', 'type': 'Government Transport'}
        }
        
        # Comprehensive civilian exclusions to prevent false positives
        self.civilian_patterns = {
            'AFL', 'QFA', 'CHH', 'JZA', 'TRF', 'FD', 'UTA', 'DLH', 'BAW', 'AFR', 'UAL', 'DAL', 'AAL',
            'SWA', 'JBU', 'VRD', 'FDX', 'UPS', 'EZY', 'RYR', 'WZZ', 'CSN', 'CES', 'JAL', 'ANA', 'KLM',
            'LHX', 'TUI', 'WJA', 'ACA', 'VIR', 'IBE', 'TAP', 'SAS', 'FIN', 'LOT', 'CSA', 'AZA', 'THY',
            'FOLOWME2', 'AIC238', 'DEIJH', 'GCMPA', 'BOBCT99', 'RAIDR19'
        }
        
        # Military base database for proximity detection
        self.military_bases = {
            'Andrews AFB': {'lat': 38.8106, 'lon': -76.8670, 'state': 'Maryland', 'country': 'USA', 'branch': 'US Air Force'},
            'Edwards AFB': {'lat': 34.9054, 'lon': -117.8840, 'state': 'California', 'country': 'USA', 'branch': 'US Air Force'},
            'Nellis AFB': {'lat': 36.2361, 'lon': -115.0344, 'state': 'Nevada', 'country': 'USA', 'branch': 'US Air Force'},
            'Dover AFB': {'lat': 39.1296, 'lon': -75.4660, 'state': 'Delaware', 'country': 'USA', 'branch': 'US Air Force'},
            'Ramstein AB': {'lat': 49.4369, 'lon': 7.6003, 'state': 'Rhineland-Palatinate', 'country': 'Germany', 'branch': 'US Air Force'}
        }
        
    async def create_zyte_session(self):
        """Create authenticated Zyte session"""
        if not self.session:
            auth_string = base64.b64encode(f"{self.zyte_api_key}:".encode()).decode()
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Basic {auth_string}'
            }
            
            timeout = aiohttp.ClientTimeout(total=60)
            self.session = aiohttp.ClientSession(
                headers=headers,
                timeout=timeout
            )
            
    def get_db_connection(self):
        """Get PostgreSQL database connection"""
        if not self.db_conn or self.db_conn.closed:
            try:
                self.db_conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            except Exception as e:
                logger.error(f"Database connection failed: {e}")
        return self.db_conn
        
    def identify_aircraft(self, callsign: str) -> Optional[Dict]:
        """Identify aircraft using enhanced database"""
        if not callsign:
            return None
            
        callsign_upper = callsign.strip().upper()
        
        # Check civilian patterns first
        for pattern in self.civilian_patterns:
            if callsign_upper.startswith(pattern):
                return None  # Civilian aircraft
                
        # Check military patterns
        for pattern, info in self.aircraft_database.items():
            if callsign_upper.startswith(pattern) or pattern in callsign_upper:
                return {
                    'model': info['model'],
                    'operator': info['operator'],
                    'manufacturer': info['manufacturer'],
                    'type': info['type'],
                    'classification': 'Military',
                    'security': 'Authenticated',
                    'priority': 'High' if pattern in ['RAPTOR', 'BUFF', 'BONE', 'AF1', 'SAM'] else 'Standard'
                }
                
        # Default military classification for unidentified military callsigns
        return {
            'model': 'Military Aircraft (Classified)',
            'operator': 'Armed Forces',
            'manufacturer': 'Military Contractor',
            'type': 'Military Operation',
            'classification': 'Military',
            'security': 'Classified',
            'priority': 'Standard'
        }
        
    async def fetch_opensky_via_zyte(self) -> List[Dict]:
        """Fetch OpenSky data through Zyte proxy to bypass rate limits"""
        if not self.zyte_api_key:
            logger.error("No Zyte API key configured")
            return []
            
        await self.create_zyte_session()
        
        # OpenSky API endpoint for US airspace
        target_url = "https://opensky-network.org/api/states/all?lamin=25&lomin=-125&lamax=49&lomax=-66"
        
        request_data = {
            "url": target_url,
            "httpResponseBody": True,
            "httpResponseHeaders": True,
            "customHttpRequestHeaders": [
                {"name": "User-Agent", "value": "Zyte-Enhanced Military Tracker v2.0"},
                {"name": "Accept", "value": "application/json"}
            ]
        }
        
        try:
            async with self.session.post(self.zyte_base_url, json=request_data) as response:
                if response.status == 200:
                    result = await response.json()
                    
                    if 'httpResponseBody' in result:
                        opensky_data = json.loads(result['httpResponseBody'])
                        states = opensky_data.get('states', [])
                        
                        aircraft_list = []
                        for state in states:
                            if len(state) >= 11 and state[1]:  # Has callsign
                                callsign = state[1].strip()
                                classification = self.identify_aircraft(callsign)
                                
                                if classification:  # Is military
                                    aircraft = {
                                        'icao24': state[0],
                                        'callsign': callsign,
                                        'origin_country': state[2],
                                        'latitude': state[6],
                                        'longitude': state[5],
                                        'altitude': state[7],
                                        'velocity': state[9],
                                        'heading': state[10],
                                        'source': 'OpenSky-Zyte-Proxy'
                                    }
                                    aircraft.update(classification)
                                    aircraft_list.append(aircraft)
                                    
                        logger.info(f"Zyte OpenSky: {len(aircraft_list)} military aircraft detected")
                        return aircraft_list
                        
                elif response.status == 401:
                    logger.error("Zyte API authentication failed")
                    return []
                elif response.status == 429:
                    logger.warning("Zyte rate limit reached - waiting")
                    await asyncio.sleep(30)
                    return []
                else:
                    logger.warning(f"Zyte API returned status {response.status}")
                    return []
                    
        except Exception as e:
            logger.error(f"Zyte OpenSky error: {e}")
            return []
            
    def get_nearest_base(self, lat: float, lon: float) -> Optional[Dict]:
        """Find nearest military base"""
        if not lat or not lon:
            return None
            
        nearest_base = None
        min_distance = float('inf')
        
        for base_name, base_info in self.military_bases.items():
            distance = self.calculate_distance(lat, lon, base_info['lat'], base_info['lon'])
            if distance < min_distance and distance < 500:  # Within 500km
                min_distance = distance
                nearest_base = {
                    'name': base_name,
                    'distance_km': distance,
                    'state': base_info['state'],
                    'country': base_info['country'],
                    'branch': base_info['branch']
                }
                
        return nearest_base
        
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance using Haversine formula"""
        from math import radians, cos, sin, asin, sqrt
        
        # Convert to radians
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        r = 6371  # Radius of earth in kilometers
        
        return c * r
        
    def get_us_state_from_coords(self, lat: float, lon: float) -> str:
        """Get US state from coordinates"""
        # Simplified state detection based on coordinate ranges
        if 32.5 <= lat <= 42.0 and -124.4 <= lon <= -114.1:
            return "California, USA"
        elif 25.1 <= lat <= 31.0 and -106.6 <= lon <= -93.5:
            return "Texas, USA"
        elif 24.4 <= lat <= 31.1 and -87.6 <= lon <= -79.9:
            return "Florida, USA"
        elif 38.0 <= lat <= 39.7 and -77.1 <= lon <= -75.0:
            return "Maryland, USA"
        elif 36.9 <= lat <= 39.5 and -109.1 <= lon <= -102.0:
            return "Colorado, USA"
        else:
            return "Continental USA"
            
    async def send_enhanced_notification(self, aircraft: Dict, client):
        """Send enhanced Discord notification"""
        try:
            channel = client.get_channel(self.flight_channel_id)
            if not channel:
                return False
                
            embed = discord.Embed(
                title="🚁 MILITARY AIRCRAFT DETECTED - ZYTE ENHANCED",
                description=f"**{aircraft.get('manufacturer', 'Military')} {aircraft.get('model', 'Unknown')}**\n"
                          f"*{aircraft.get('type', 'Military Operation')} • {aircraft.get('operator', 'Armed Forces')}*",
                color=0x00FF00,  # Green for Zyte success
                timestamp=datetime.now(timezone.utc)
            )
            
            # Flight information
            callsign = aircraft.get('callsign', 'CLASSIFIED')
            icao24 = aircraft.get('icao24', 'Unknown')
            
            embed.add_field(
                name="✈️ Aircraft & Flight Data",
                value=f"**Callsign:** {callsign}\n"
                      f"**ICAO24:** {icao24}\n"
                      f"**Type:** {aircraft.get('model', 'Unknown')}\n"
                      f"**Status:** Active Mission",
                inline=True
            )
            
            # Position data with null safety
            lat = aircraft.get('latitude', 0) or 0
            lon = aircraft.get('longitude', 0) or 0
            alt = aircraft.get('altitude', 0) or 0
            speed = aircraft.get('velocity', 0) or 0
            heading = aircraft.get('heading', 0) or 0
            
            # Geographic location
            location = "Unknown Location"
            if lat and lon:
                if 18.9 <= lat <= 71.4 and -179.1 <= lon <= -66.0:
                    location = self.get_us_state_from_coords(lat, lon)
                else:
                    location = "International Waters"
                    
            embed.add_field(
                name="📍 Position & Geographic Data",
                value=f"**Location:** {location}\n"
                      f"**Coordinates:** {lat:.4f}, {lon:.4f}\n"
                      f"**Altitude:** {alt:,.0f} ft\n"
                      f"**Speed:** {speed:.0f} kts • Heading: {heading:.0f}°",
                inline=False
            )
            
            # Military branch details
            embed.add_field(
                name="🛡️ Military Branch & Operations",
                value=f"**Operator:** {aircraft.get('operator', 'Armed Forces')}\n"
                      f"**Branch:** {aircraft.get('operator', 'Armed Forces')}\n"
                      f"**Mission:** {aircraft.get('type', 'Military Operation')}\n"
                      f"**Priority:** {aircraft.get('priority', 'Standard')}",
                inline=True
            )
            
            # Nearby military base
            nearest_base = self.get_nearest_base(lat, lon) if lat and lon else None
            if nearest_base:
                embed.add_field(
                    name="🏛️ Nearby Military Installation",
                    value=f"**Base:** {nearest_base['name']}\n"
                          f"**Distance:** {nearest_base['distance_km']:.1f} km\n"
                          f"**Location:** {nearest_base['state']}, {nearest_base['country']}\n"
                          f"**Operator:** {nearest_base['branch']}",
                    inline=True
                )
                
            # Data source verification
            embed.add_field(
                name="📡 Zyte Proxy Data Verification",
                value=f"**Primary Source:** {aircraft.get('source', 'Zyte-Enhanced')}\n"
                      f"**Proxy Status:** ✅ Zyte API Active\n"
                      f"**Rate Limiting:** ✅ Bypassed\n"
                      f"**Last Updated:** {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}",
                inline=False
            )
            
            await channel.send(embed=embed)
            logger.info(f"Zyte notification sent: {callsign} ({aircraft.get('model', 'Unknown')}) - {aircraft.get('operator', 'Unknown')}")
            return True
            
        except Exception as e:
            logger.error(f"Zyte notification error: {e}")
            return False
            
    async def monitor_with_zyte(self, client):
        """Main monitoring loop using Zyte proxy"""
        logger.info("🎯 Starting Zyte-Enhanced Military Aircraft Monitoring")
        
        while True:
            try:
                logger.info("🔍 Scanning via Zyte proxy...")
                
                # Fetch aircraft data through Zyte
                aircraft_list = await self.fetch_opensky_via_zyte()
                
                if aircraft_list:
                    # Remove duplicates and limit notifications
                    unique_aircraft = []
                    seen_icao = set()
                    
                    for aircraft in aircraft_list[:20]:  # Limit to 20 notifications
                        icao24 = aircraft.get('icao24')
                        if icao24 and icao24 not in seen_icao:
                            seen_icao.add(icao24)
                            unique_aircraft.append(aircraft)
                            
                    logger.info(f"🎯 Zyte detected {len(unique_aircraft)} unique military aircraft")
                    
                    # Send notifications
                    notifications_sent = 0
                    for aircraft in unique_aircraft:
                        if await self.send_enhanced_notification(aircraft, client):
                            notifications_sent += 1
                            await asyncio.sleep(1)  # Rate limiting
                            
                    logger.info(f"📡 Sent {notifications_sent} Zyte-enhanced notifications")
                else:
                    logger.info("ℹ️ No military aircraft detected via Zyte")
                    
            except Exception as e:
                logger.error(f"Zyte monitoring error: {e}")
                await asyncio.sleep(30)  # Error recovery delay
                
            # Wait before next cycle
            logger.info("⏳ Waiting 3 minutes for next Zyte scan...")
            await asyncio.sleep(180)  # 3 minute intervals
            
    async def close(self):
        """Clean shutdown"""
        if self.session and not self.session.closed:
            await self.session.close()
        if self.db_conn and not self.db_conn.closed:
            self.db_conn.close()

class ZyteEnhancedBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tracker = ZyteEnhancedMilitaryTracker()
        
    async def on_ready(self):
        logger.info(f"✅ Zyte-Enhanced Bot connected as {self.user}")
        # Start monitoring in background with error handling
        try:
            self.loop.create_task(self.tracker.monitor_with_zyte(self))
        except Exception as e:
            logger.error(f"Failed to start Zyte monitoring: {e}")
        
    async def close(self):
        await self.tracker.close()
        await super().close()

async def main():
    """Run Zyte-enhanced military tracker"""
    bot = ZyteEnhancedBot()
    
    try:
        token = os.getenv('DISCORD_TOKEN')
        if not token:
            logger.error("❌ No Discord token found")
            return
            
        zyte_key = os.getenv('ZYTE_API_KEY')
        if not zyte_key:
            logger.error("❌ No Zyte API key found")
            return
            
        logger.info("🚀 Starting Zyte-Enhanced Military Tracker")
        await bot.start(token)
        
    except KeyboardInterrupt:
        logger.info("🛑 Shutdown requested")
    except Exception as e:
        logger.error(f"❌ Bot error: {e}")
    finally:
        if not bot.is_closed():
            await bot.close()

if __name__ == "__main__":
    asyncio.run(main())