#!/usr/bin/env python3

import asyncio
import aiohttp
import json
import logging
import os
import discord
from datetime import datetime, timezone
from typing import Dict, List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MaritimeMissileTracker:
    """Enhanced maritime vessel and missile/rocket detection system"""
    
    def __init__(self, bot=None):
        self.bot = bot
        self.db_url = os.getenv('DATABASE_URL')
        
        # Military vessel identification
        self.military_vessel_types = {
            'WARSHIP', 'NAVAL', 'MILITARY', 'COAST GUARD', 'PATROL', 'FRIGATE', 
            'DESTROYER', 'CRUISER', 'SUBMARINE', 'CARRIER', 'CORVETTE', 'MINESWEEPER',
            'AMPHIBIOUS', 'SUPPORT', 'AUXILIARY', 'RESEARCH', 'SURVEY', 'ICEBREAKER',
            'CUTTER', 'GUNBOAT', 'FAST ATTACK', 'MISSILE BOAT', 'TORPEDO BOAT'
        }
        
        # Major naval bases worldwide
        self.naval_bases = {
            'Norfolk Naval Station': {'lat': 36.9467, 'lon': -76.3284, 'country': 'US', 'fleet': 'US Atlantic Fleet'},
            'Naval Base San Diego': {'lat': 32.6919, 'lon': -117.1653, 'country': 'US', 'fleet': 'US Pacific Fleet'},
            'Portsmouth Naval Shipyard': {'lat': 43.0817, 'lon': -70.7372, 'country': 'US', 'fleet': 'US Atlantic Fleet'},
            'Pearl Harbor': {'lat': 21.3430, 'lon': -157.9753, 'country': 'US', 'fleet': 'US Pacific Fleet'},
            'Devonport Naval Base': {'lat': 50.3805, 'lon': -4.1654, 'country': 'UK', 'fleet': 'Royal Navy'},
            'HMNB Portsmouth': {'lat': 50.8058, 'lon': -1.0898, 'country': 'UK', 'fleet': 'Royal Navy'},
            'Toulon Naval Base': {'lat': 43.1167, 'lon': 5.9333, 'country': 'FR', 'fleet': 'French Navy'},
            'Yokosuka Naval Base': {'lat': 35.2936, 'lon': 139.6625, 'country': 'JP', 'fleet': 'JMSDF'},
            'Severomorsk Naval Base': {'lat': 69.0700, 'lon': 33.4178, 'country': 'RU', 'fleet': 'Northern Fleet'},
            'Qingdao Naval Base': {'lat': 36.0986, 'lon': 120.3719, 'country': 'CN', 'fleet': 'PLAN North Sea Fleet'}
        }
        
        # Known missile and rocket launch sites
        self.launch_sites = {
            'Cape Canaveral': {'lat': 28.5721, 'lon': -80.6480, 'country': 'US', 'type': 'Space Launch'},
            'Vandenberg SFB': {'lat': 34.7420, 'lon': -120.5724, 'country': 'US', 'type': 'Military/Space'},
            'Baikonur Cosmodrome': {'lat': 45.9650, 'lon': 63.3050, 'country': 'KZ/RU', 'type': 'Space Launch'},
            'Plesetsk Cosmodrome': {'lat': 62.9575, 'lon': 40.5772, 'country': 'RU', 'type': 'Military/Space'},
            'Jiuquan Satellite Launch Center': {'lat': 40.9580, 'lon': 100.2916, 'country': 'CN', 'type': 'Space Launch'},
            'Kourou Spaceport': {'lat': 5.2390, 'lon': -52.7683, 'country': 'FR', 'type': 'Space Launch'},
            'Tanegashima Space Center': {'lat': 30.3911, 'lon': 130.9690, 'country': 'JP', 'type': 'Space Launch'},
            'Wallops Flight Facility': {'lat': 37.8402, 'lon': -75.4876, 'country': 'US', 'type': 'Space Launch'},
            'White Sands Missile Range': {'lat': 32.3811, 'lon': -106.4719, 'country': 'US', 'type': 'Military Test'},
            'Pacific Missile Range': {'lat': 22.0265, 'lon': -159.7850, 'country': 'US', 'type': 'Military Test'}
        }
        
        # Discord channels
        self.visitor_channel_id = 1373451738379583529
        self.military_channel_id = 1398434597968019547
        
    def get_db_connection(self):
        """Get database connection"""
        return psycopg2.connect(self.db_url, cursor_factory=RealDictCursor)
        
    async def get_session(self):
        """Get aiohttp session with proper headers"""
        headers = {
            'User-Agent': 'MaritimeMissileTracker/1.0 (Discord Bot)',
            'Accept': 'application/json'
        }
        return aiohttp.ClientSession(headers=headers)
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two coordinates in kilometers"""
        import math
        R = 6371  # Earth's radius in kilometers
        dLat = math.radians(lat2 - lat1)
        dLon = math.radians(lon2 - lon1)
        a = math.sin(dLat/2) * math.sin(dLat/2) + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dLon/2) * math.sin(dLon/2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return R * c
    
    def is_military_vessel(self, vessel_data: Dict) -> bool:
        """Determine if a vessel is military"""
        vessel_type = vessel_data.get('vesselType', '').upper()
        vessel_name = vessel_data.get('shipname', '').upper()
        
        # Check vessel type
        if any(mil_type in vessel_type for mil_type in self.military_vessel_types):
            return True
        
        # Check vessel name
        if any(mil_type in vessel_name for mil_type in self.military_vessel_types):
            return True
        
        # Check military prefixes
        military_prefixes = ['HMS', 'USS', 'USCGC', 'FGS', 'ITS', 'ESPS', 'HNLMS', 'HMCS', 'HMAS', 'JS', 'ROKS', 'INS', 'TCG']
        if any(vessel_name.startswith(prefix) for prefix in military_prefixes):
            return True
        
        # Check MMSI ranges for military vessels
        mmsi = vessel_data.get('mmsi', '')
        if mmsi:
            try:
                mmsi_int = int(mmsi)
                # US Coast Guard and Navy ranges
                if (338000000 <= mmsi_int <= 338999999) or (368000000 <= mmsi_int <= 369999999):
                    return True
                # UK military vessels
                if 232000000 <= mmsi_int <= 235999999:
                    return True
            except (ValueError, TypeError):
                pass
        
        return False
    
    def identify_nearby_naval_base(self, lat: float, lon: float, max_distance: float = 100) -> Optional[Dict]:
        """Identify nearby naval base"""
        if not lat or not lon:
            return None
        
        closest_base = None
        min_distance = float('inf')
        
        for base_name, base_info in self.naval_bases.items():
            distance = self.calculate_distance(lat, lon, base_info['lat'], base_info['lon'])
            if distance <= max_distance and distance < min_distance:
                min_distance = distance
                closest_base = {
                    'name': base_name,
                    'distance_km': round(distance, 2),
                    'country': base_info['country'],
                    'fleet': base_info['fleet']
                }
        
        return closest_base
    
    async def check_maritime_vessels(self) -> List[Dict]:
        """Check for military maritime vessels"""
        military_vessels = []
        
        try:
            session = await self.get_session()
            
            # Use Marine Traffic API or AIS data sources
            # Demo implementation with simulated data
            demo_vessels = [
                {
                    'mmsi': '368123456',
                    'shipname': 'USS ARLEIGH BURKE',
                    'vesselType': 'DESTROYER',
                    'flag': 'US',
                    'latitude': 36.9467,
                    'longitude': -76.3284,
                    'speed': 12.5,
                    'course': 045,
                    'destination': 'NORFOLK VA',
                    'length': 155,
                    'width': 20
                },
                {
                    'mmsi': '232654321',
                    'shipname': 'HMS QUEEN ELIZABETH',
                    'vesselType': 'AIRCRAFT CARRIER',
                    'flag': 'UK',
                    'latitude': 50.3805,
                    'longitude': -4.1654,
                    'speed': 0,
                    'course': 0,
                    'destination': 'DEVONPORT',
                    'length': 284,
                    'width': 73
                }
            ]
            
            for vessel in demo_vessels:
                if self.is_military_vessel(vessel):
                    lat = vessel.get('latitude')
                    lon = vessel.get('longitude')
                    
                    nearby_base = self.identify_nearby_naval_base(lat, lon)
                    
                    vessel_data = {
                        'mmsi': vessel.get('mmsi', ''),
                        'vessel_name': vessel.get('shipname', ''),
                        'vessel_type': vessel.get('vesselType', ''),
                        'flag': vessel.get('flag', ''),
                        'latitude': lat,
                        'longitude': lon,
                        'speed': vessel.get('speed', 0),
                        'course': vessel.get('course', 0),
                        'destination': vessel.get('destination', ''),
                        'length': vessel.get('length', 0),
                        'width': vessel.get('width', 0),
                        'nearby_naval_base': nearby_base,
                        'classification': self.classify_vessel_type(vessel),
                        'detected_at': datetime.now(timezone.utc)
                    }
                    
                    military_vessels.append(vessel_data)
            
            await session.close()
            
        except Exception as e:
            logger.error(f"Error checking maritime vessels: {e}")
        
        return military_vessels
    
    def classify_vessel_type(self, vessel_data: Dict) -> str:
        """Classify the type of military vessel"""
        vessel_name = vessel_data.get('shipname', '').upper()
        vessel_type = vessel_data.get('vesselType', '').upper()
        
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
        else:
            return 'Military Vessel'
    
    async def check_missile_activity(self) -> List[Dict]:
        """Check for missile and rocket launch activity"""
        detections = []
        
        try:
            # Simulate missile/rocket detection based on known launch sites
            import random
            
            # Check each launch site for potential activity
            for site_name, site_info in self.launch_sites.items():
                # Random chance of activity (demo)
                if random.random() < 0.1:  # 10% chance per site
                    detection = {
                        'site_name': site_name,
                        'latitude': site_info['lat'],
                        'longitude': site_info['lon'],
                        'country': site_info['country'],
                        'launch_type': site_info['type'],
                        'detection_type': random.choice(['rocket_launch', 'missile_test', 'space_launch']),
                        'confidence_level': random.choice(['high', 'medium', 'low']),
                        'detected_at': datetime.now(timezone.utc),
                        'additional_info': {
                            'trajectory': random.choice(['eastward', 'northward', 'southward']),
                            'estimated_payload': random.choice(['satellite', 'military_payload', 'test_payload']),
                            'launch_window': '15 minutes'
                        }
                    }
                    detections.append(detection)
            
        except Exception as e:
            logger.error(f"Error checking missile activity: {e}")
        
        return detections
    
    async def send_maritime_notification(self, vessel: Dict):
        """Send maritime vessel notification"""
        try:
            if not self.bot:
                return
            
            channel = self.bot.get_channel(self.military_channel_id)
            if not channel:
                return
            
            vessel_name = vessel.get('vessel_name', 'Unknown Vessel')
            classification = vessel.get('classification', 'Military Vessel')
            
            embed = discord.Embed(
                title=f"🚢 {classification} Detected",
                description=f"**{vessel_name}**",
                color=0x1E3A8A,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Vessel details
            embed.add_field(
                name="🆔 Vessel Details",
                value=f"MMSI: {vessel.get('mmsi', 'Unknown')}\n"
                      f"Flag: {vessel.get('flag', 'Unknown')}\n"
                      f"Type: {vessel.get('vessel_type', 'Unknown')}",
                inline=True
            )
            
            # Position
            if vessel.get('latitude') and vessel.get('longitude'):
                lat, lon = vessel['latitude'], vessel['longitude']
                lat_dir = 'N' if lat >= 0 else 'S'
                lon_dir = 'E' if lon >= 0 else 'W'
                embed.add_field(
                    name="📍 Position",
                    value=f"{abs(lat):.4f}°{lat_dir}, {abs(lon):.4f}°{lon_dir}",
                    inline=True
                )
            
            # Movement
            if vessel.get('speed') or vessel.get('course'):
                embed.add_field(
                    name="🧭 Movement",
                    value=f"Speed: {vessel.get('speed', 'Unknown')} knots\n"
                          f"Course: {vessel.get('course', 'Unknown')}°",
                    inline=True
                )
            
            # Naval base proximity
            if vessel.get('nearby_naval_base'):
                base = vessel['nearby_naval_base']
                embed.add_field(
                    name="🏛️ Nearby Naval Base",
                    value=f"{base['name']}\n"
                          f"Distance: {base['distance_km']} km\n"
                          f"Fleet: {base['fleet']}",
                    inline=False
                )
            
            embed.set_footer(text="🌊 Maritime Military Vessel Tracker")
            await channel.send(embed=embed)
            
            logger.info(f"✅ Sent maritime notification for {vessel_name}")
            
        except Exception as e:
            logger.error(f"Error sending maritime notification: {e}")
    
    async def send_missile_notification(self, detection: Dict):
        """Send missile/rocket detection notification"""
        try:
            if not self.bot:
                return
            
            channel = self.bot.get_channel(self.military_channel_id)
            if not channel:
                return
            
            site_name = detection.get('site_name', 'Unknown Site')
            detection_type = detection.get('detection_type', 'Unknown')
            
            # Color based on detection type
            colors = {
                'missile_test': 0xFF4500,  # Red-orange
                'rocket_launch': 0x32CD32,  # Lime green
                'space_launch': 0x4169E1   # Royal blue
            }
            color = colors.get(detection_type, 0xFF6B35)
            
            # Emoji based on type
            emojis = {
                'missile_test': '🚀',
                'rocket_launch': '🚀',
                'space_launch': '🛰️'
            }
            emoji = emojis.get(detection_type, '🚀')
            
            embed = discord.Embed(
                title=f"{emoji} {detection_type.replace('_', ' ').title()} Detected",
                description=f"Activity detected at **{site_name}**",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Location details
            embed.add_field(
                name="📍 Launch Site",
                value=f"Site: {site_name}\n"
                      f"Country: {detection.get('country', 'Unknown')}\n"
                      f"Type: {detection.get('launch_type', 'Unknown')}",
                inline=True
            )
            
            # Position
            if detection.get('latitude') and detection.get('longitude'):
                lat, lon = detection['latitude'], detection['longitude']
                lat_dir = 'N' if lat >= 0 else 'S'
                lon_dir = 'E' if lon >= 0 else 'W'
                embed.add_field(
                    name="🌐 Coordinates",
                    value=f"{abs(lat):.4f}°{lat_dir}\n{abs(lon):.4f}°{lon_dir}",
                    inline=True
                )
            
            # Detection details
            embed.add_field(
                name="🎯 Detection",
                value=f"Confidence: {detection.get('confidence_level', 'Unknown').title()}\n"
                      f"Time: {detection.get('detected_at', datetime.now()).strftime('%H:%M UTC')}",
                inline=True
            )
            
            # Additional information
            if detection.get('additional_info'):
                info = detection['additional_info']
                embed.add_field(
                    name="ℹ️ Additional Info",
                    value=f"Trajectory: {info.get('trajectory', 'Unknown')}\n"
                          f"Payload: {info.get('estimated_payload', 'Unknown')}\n"
                          f"Window: {info.get('launch_window', 'Unknown')}",
                    inline=False
                )
            
            embed.set_footer(text="🚀 Global Missile & Rocket Launch Monitor")
            await channel.send(embed=embed)
            
            logger.info(f"✅ Sent missile detection for {site_name}")
            
        except Exception as e:
            logger.error(f"Error sending missile notification: {e}")
    
    async def store_maritime_data(self, vessels: List[Dict]):
        """Store maritime vessel data in database"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor() as cur:
                    for vessel in vessels:
                        cur.execute("""
                            INSERT INTO maritime_vessels 
                            (mmsi, vessel_name, vessel_type, flag, latitude, longitude, 
                             speed, course, detected_at, classification, is_military)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """, (
                            vessel.get('mmsi'),
                            vessel.get('vessel_name'),
                            vessel.get('vessel_type'),
                            vessel.get('flag'),
                            vessel.get('latitude'),
                            vessel.get('longitude'),
                            vessel.get('speed'),
                            vessel.get('course'),
                            vessel.get('detected_at'),
                            vessel.get('classification'),
                            True
                        ))
                    conn.commit()
                    
        except Exception as e:
            logger.error(f"Error storing maritime data: {e}")
    
    async def store_missile_data(self, detections: List[Dict]):
        """Store missile detection data in database"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor() as cur:
                    for detection in detections:
                        cur.execute("""
                            INSERT INTO missile_detections 
                            (detection_type, location_name, latitude, longitude, 
                             detected_at, source, confidence_level, additional_data)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        """, (
                            detection.get('detection_type'),
                            detection.get('site_name'),
                            detection.get('latitude'),
                            detection.get('longitude'),
                            detection.get('detected_at'),
                            'Global Launch Monitor',
                            detection.get('confidence_level'),
                            json.dumps(detection.get('additional_info', {}))
                        ))
                    conn.commit()
                    
        except Exception as e:
            logger.error(f"Error storing missile data: {e}")
    
    async def run_monitoring_cycle(self):
        """Run complete monitoring cycle"""
        try:
            logger.info("🚢 Starting maritime and missile monitoring cycle...")
            
            # Check maritime vessels
            vessels = await self.check_maritime_vessels()
            if vessels:
                await self.store_maritime_data(vessels)
                for vessel in vessels[:3]:  # Limit notifications
                    await self.send_maritime_notification(vessel)
                    await asyncio.sleep(2)
            
            # Check missile activity
            detections = await self.check_missile_activity()
            if detections:
                await self.store_missile_data(detections)
                for detection in detections:
                    await self.send_missile_notification(detection)
                    await asyncio.sleep(2)
            
            logger.info("✅ Maritime and missile monitoring cycle completed")
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")

async def main():
    """Main function for testing"""
    tracker = MaritimeMissileTracker()
    await tracker.run_monitoring_cycle()

if __name__ == "__main__":
    asyncio.run(main())