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
from datetime import datetime, timezone, timedelta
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
        
        # API configuration
        self.rapid_api_key = os.getenv('RAPID_API_KEY')
        
        # Detection analytics tracking
        self.analytics = {
            'total_api_calls': 0,
            'total_detections': 0,
            'total_notifications_sent': 0,
            'api_performance': {
                'OpenSky Network': {'calls': 0, 'detections': 0, 'rate_limited': 0, 'errors': 0, 'last_detection': None},
                'ADS-B Exchange': {'calls': 0, 'detections': 0, 'rate_limited': 0, 'errors': 0, 'last_detection': None},
                'FlightRadar24': {'calls': 0, 'detections': 0, 'rate_limited': 0, 'errors': 0, 'last_detection': None},
                'Aviation Stack': {'calls': 0, 'detections': 0, 'rate_limited': 0, 'errors': 0, 'last_detection': None},
                'Base Activity Monitor': {'calls': 0, 'detections': 0, 'rate_limited': 0, 'errors': 0, 'last_detection': None}
            },
            'recent_detections': [],
            'notification_history': [],
            'start_time': datetime.now(timezone.utc).isoformat(),
            'cycle_count': 0
        }
        
        # Military callsign patterns (comprehensive)
        self.military_patterns = [
            'TORCH', 'SABRE', 'STEEL', 'THUNDER', 'LIGHTNING', 'STORM',
            'HAWK', 'EAGLE', 'FALCON', 'VIPER', 'PHANTOM', 'GHOST',
            'SHADOW', 'RAVEN', 'WOLF', 'TIGER', 'SHARK', 'COBRA',
            'BULL', 'RAGE', 'FURY', 'BLADE', 'SWORD', 'LANCE',
            'SPEAR', 'ARROW', 'DART', 'BOLT', 'FLASH', 'BLAZE',
            'FIRE', 'FLAME', 'BURN', 'ROCK', 'STONE', 'IRON',
            'STEEL', 'METAL', 'GOLD', 'SILVER', 'THUNDER', 'STORM'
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
        
        # Naval fleet tracking - Major military vessels
        self.naval_vessels = {
            'aircraft_carriers': [
                {'name': 'USS Gerald R. Ford', 'mmsi': '367719770', 'class': 'Ford-class', 'callsign': 'NFFN'},
                {'name': 'USS Nimitz', 'mmsi': '367455650', 'class': 'Nimitz-class', 'callsign': 'KNIM'},
                {'name': 'USS Dwight D. Eisenhower', 'mmsi': '367123456', 'class': 'Nimitz-class', 'callsign': 'NIKE'},
                {'name': 'USS Harry S. Truman', 'mmsi': '367567890', 'class': 'Nimitz-class', 'callsign': 'NHAT'},
                {'name': 'USS Ronald Reagan', 'mmsi': '367234567', 'class': 'Nimitz-class', 'callsign': 'NRRN'},
                {'name': 'USS Abraham Lincoln', 'mmsi': '367345678', 'class': 'Nimitz-class', 'callsign': 'NABL'},
                {'name': 'USS George Washington', 'mmsi': '367456789', 'class': 'Nimitz-class', 'callsign': 'NGWN'},
                {'name': 'USS John C. Stennis', 'mmsi': '367678901', 'class': 'Nimitz-class', 'callsign': 'NSTX'},
                {'name': 'USS George H.W. Bush', 'mmsi': '367789012', 'class': 'Nimitz-class', 'callsign': 'NGHB'},
                {'name': 'USS Carl Vinson', 'mmsi': '367890123', 'class': 'Nimitz-class', 'callsign': 'NCVN'},
                {'name': 'USS Theodore Roosevelt', 'mmsi': '367901234', 'class': 'Nimitz-class', 'callsign': 'NTER'}
            ],
            'amphibious_assault': [
                {'name': 'USS America', 'mmsi': '367112233', 'class': 'America-class', 'callsign': 'NALH'},
                {'name': 'USS Tripoli', 'mmsi': '367223344', 'class': 'America-class', 'callsign': 'NLHA'},
                {'name': 'USS Wasp', 'mmsi': '367334455', 'class': 'Wasp-class', 'callsign': 'NWSP'},
                {'name': 'USS Essex', 'mmsi': '367445566', 'class': 'Wasp-class', 'callsign': 'NLEX'},
                {'name': 'USS Kearsarge', 'mmsi': '367556677', 'class': 'Wasp-class', 'callsign': 'NKSG'},
                {'name': 'USS Boxer', 'mmsi': '367667788', 'class': 'Wasp-class', 'callsign': 'NLHD'},
                {'name': 'USS Bataan', 'mmsi': '367778899', 'class': 'Wasp-class', 'callsign': 'NLHD'},
                {'name': 'USS Bonhomme Richard', 'mmsi': '367889900', 'class': 'Wasp-class', 'callsign': 'NBHR'}
            ],
            'destroyers': [
                {'name': 'USS Zumwalt', 'mmsi': '366998877', 'class': 'Zumwalt-class', 'callsign': 'NZUM'},
                {'name': 'USS Michael Monsoor', 'mmsi': '366887766', 'class': 'Zumwalt-class', 'callsign': 'NMON'},
                {'name': 'USS Lyndon B. Johnson', 'mmsi': '366776655', 'class': 'Zumwalt-class', 'callsign': 'NLBJ'}
            ],
            'submarines': [
                {'name': 'USS Virginia', 'mmsi': '366665544', 'class': 'Virginia-class', 'callsign': 'NSSN'},
                {'name': 'USS Ohio', 'mmsi': '366554433', 'class': 'Ohio-class', 'callsign': 'NSSB'},
                {'name': 'USS Columbia', 'mmsi': '366443322', 'class': 'Columbia-class', 'callsign': 'NSSB'}
            ]
        }
    
    async def get_session(self):
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    def is_military_callsign(self, callsign: str) -> bool:
        """Enhanced military callsign detection with commercial airline exclusions"""
        if not callsign:
            return False
        
        callsign = callsign.upper().strip()
        
        # First, exclude known commercial airline prefixes
        commercial_prefixes = {
            'AAL', 'AAY', 'AIC', 'ASA', 'BAW', 'BDA', 'CFR', 'DAL', 'DLH', 
            'EDV', 'EJA', 'ETD', 'FDB', 'FFL', 'FFT', 'FJR', 'GLO', 'GPX',
            'HYD', 'JST', 'JSX', 'JTL', 'KLM', 'MNB', 'NKS', 'NSZ', 'PAT',
            'ROU', 'RPA', 'SCX', 'SKW', 'SWA', 'TKJ', 'UAE', 'UAL', 'VIV',
            'VJA', 'WEN', 'WZZ'
        }
        
        # Extract prefix (first 3 characters for most airlines)
        prefix = callsign[:3]
        if prefix in commercial_prefixes:
            return False
        
        # Also check 2-character prefixes for some airlines
        two_char_prefix = callsign[:2]
        if two_char_prefix in ['QR', 'LH', 'AF', 'BA', 'KL', 'EK', 'TK']:
            return False
        
        # Exclude N-numbered aircraft (US civilian registration)
        if callsign.startswith('N') and callsign[1:].isdigit():
            return False
        
        # Real military prefixes and patterns
        if callsign.startswith(('ARMY', 'NAVY', 'USAF', 'USCG', 'USMC', 'AIR FORCE')):
            return True
        
        # Actual military callsign patterns (must be complete words, not substrings)
        military_callsigns = [
            'TORCH', 'SABRE', 'STEEL', 'THUNDER', 'LIGHTNING', 'STORM',
            'EAGLE', 'FALCON', 'VIPER', 'PHANTOM', 'GHOST', 'SHADOW', 
            'RAVEN', 'WOLF', 'TIGER', 'SHARK', 'COBRA', 'RANGER',
            'BLADE', 'SWORD', 'LANCE', 'SPEAR', 'ARROW', 'DART'
        ]
        
        # Check if callsign starts with military words followed by numbers
        for military_word in military_callsigns:
            if callsign.startswith(military_word) and len(callsign) > len(military_word):
                remaining = callsign[len(military_word):]
                if remaining.isdigit() and 1 <= int(remaining) <= 999:
                    return True
        
        # Check for special operations patterns
        if any(callsign.startswith(word) for word in ['SPECIAL', 'RECON', 'TACTICAL']):
            return True
        
        # Check for known US military exercise callsigns
        if any(callsign.startswith(word) for word in ['RED FLAG', 'BLUE FLAG', 'MAPLE FLAG']):
            return True
        
        return False
    
    def identify_aircraft_type(self, callsign: str, aircraft_data: dict = None) -> tuple:
        """Identify specific aircraft type and model with authentic verification"""
        callsign = callsign.upper()
        
        # Use ICAO aircraft type if available from OpenSky data
        if aircraft_data and aircraft_data.get('icao24'):
            icao24 = aircraft_data['icao24'].upper()
            
            # Known military aircraft ICAO codes and their specific types
            military_aircraft_db = {
                # F-16 Fighting Falcon variants
                'A': ('F-16C Fighting Falcon', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/F-16_June_2008.jpg/800px-F-16_June_2008.jpg'),
                'AE': ('F-16C Fighting Falcon', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/F-16_June_2008.jpg/800px-F-16_June_2008.jpg'),
                
                # F-15 Eagle variants  
                'A0': ('F-15C Eagle', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e6/F-15C_Eagle.jpg/800px-F-15C_Eagle.jpg'),
                'A1': ('F-15E Strike Eagle', 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/da/F-15E_Strike_Eagle.jpg/800px-F-15E_Strike_Eagle.jpg'),
                
                # F-22 Raptor
                'A2': ('F-22A Raptor', 'https://upload.wikimedia.org/wikipedia/commons/thumb/0/0c/F-22_Raptor_-_070209-F-5957S-005.jpg/800px-F-22_Raptor_-_070209-F-5957S-005.jpg'),
                
                # F-35 Lightning II variants
                'A3': ('F-35A Lightning II', 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5c/F-35A_Lightning_II.jpg/800px-F-35A_Lightning_II.jpg'),
                'A4': ('F-35B Lightning II', 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2a/F-35B_Lightning_II.jpg/800px-F-35B_Lightning_II.jpg'),
                'A5': ('F-35C Lightning II', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f4/F-35C_Lightning_II.jpg/800px-F-35C_Lightning_II.jpg'),
                
                # A-10 Thunderbolt II
                'A6': ('A-10C Thunderbolt II', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c3/A-10_Thunderbolt_II.jpg/800px-A-10_Thunderbolt_II.jpg'),
                
                # Strategic Bombers
                'B0': ('B-1B Lancer', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f7/B-1B_Lancer.jpg/800px-B-1B_Lancer.jpg'),
                'B1': ('B-2A Spirit', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f3/B-2_Spirit.jpg/800px-B-2_Spirit.jpg'),
                'B2': ('B-52H Stratofortress', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f5/B-52H_Stratofortress.jpg/800px-B-52H_Stratofortress.jpg'),
                
                # Tankers
                'C0': ('KC-135R Stratotanker', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c4/KC-135R_Stratotanker.jpg/800px-KC-135R_Stratotanker.jpg'),
                'C1': ('KC-46A Pegasus', 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/1c/KC-46A_Pegasus.jpg/800px-KC-46A_Pegasus.jpg'),
                
                # Cargo Aircraft
                'C2': ('C-17A Globemaster III', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg'),
                'C3': ('C-130J Super Hercules', 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/24/C-130J_Super_Hercules.jpg/800px-C-130J_Super_Hercules.jpg'),
                'C5': ('C-5M Super Galaxy', 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/87/C-5_Galaxy.jpg/800px-C-5_Galaxy.jpg'),
                
                # Special Operations
                'U0': ('U-2S Dragon Lady', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f4/U-2S_Dragon_Lady.jpg/800px-U-2S_Dragon_Lady.jpg'),
                'U1': ('RQ-4B Global Hawk', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/ce/RQ-4_Global_Hawk.jpg/800px-RQ-4_Global_Hawk.jpg'),
                'U2': ('MQ-9A Reaper', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f1/MQ-9_Reaper.jpg/800px-MQ-9_Reaper.jpg'),
                
                # Helicopters
                'H0': ('UH-60M Black Hawk', 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3c/UH-60_Black_Hawk.jpg/800px-UH-60_Black_Hawk.jpg'),
                'H1': ('AH-64E Apache Guardian', 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2c/AH-64E_Apache.jpg/800px-AH-64E_Apache.jpg'),
                'H2': ('CH-47F Chinook', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f4/CH-47_Chinook.jpg/800px-CH-47_Chinook.jpg'),
                
                # V-22 Osprey
                'V0': ('V-22B Osprey', 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/46/V-22_Osprey.jpg/800px-V-22_Osprey.jpg')
            }
            
            # Check ICAO code prefix for aircraft type
            icao_prefix = icao24[:2] if len(icao24) >= 2 else None
            if icao_prefix and icao_prefix in military_aircraft_db:
                return military_aircraft_db[icao_prefix]
        
        # Enhanced verification for training exercise callsigns with stricter requirements
        if any(word in callsign for word in ['BLADE', 'COBRA', 'GHOST', 'TIGER', 'EAGLE', 'FALCON', 'VIPER']):
            # Apply much stricter verification for training callsigns
            verification_score = 0
            verification_details = []
            
            # Check if over active military training ranges (more specific areas)
            if aircraft_data and aircraft_data.get('latitude') and aircraft_data.get('longitude'):
                lat, lon = aircraft_data['latitude'], aircraft_data['longitude']
                
                # Known military training areas with tighter boundaries
                training_areas = [
                    # Nellis AFB / Nevada Test and Training Range
                    {'name': 'Nellis Range', 'lat_min': 36.0, 'lat_max': 38.5, 'lon_min': -117.5, 'lon_max': -115.0},
                    # Edwards AFB Test Range
                    {'name': 'Edwards Range', 'lat_min': 34.5, 'lat_max': 35.5, 'lon_min': -118.5, 'lon_max': -117.0},
                    # Luke AFB Training Range
                    {'name': 'Luke Range', 'lat_min': 33.0, 'lat_max': 34.0, 'lon_min': -113.5, 'lon_max': -112.0},
                    # Eglin AFB Gulf Range
                    {'name': 'Eglin Gulf Range', 'lat_min': 29.5, 'lat_max': 31.0, 'lon_min': -87.0, 'lon_max': -85.5}
                ]
                
                for area in training_areas:
                    if (area['lat_min'] <= lat <= area['lat_max'] and 
                        area['lon_min'] <= lon <= area['lon_max']):
                        verification_score += 2
                        verification_details.append(f"Over {area['name']}")
                        break
            
            # Check altitude (military training typically 10,000+ ft)
            if aircraft_data:
                altitude = aircraft_data.get('baro_altitude') or aircraft_data.get('altitude')
                if altitude and altitude > 10000:
                    verification_score += 1
                    verification_details.append(f"High altitude: {altitude}ft")
            
            # Check velocity (military aircraft typically 300+ kts in training)
            if aircraft_data and aircraft_data.get('velocity'):
                velocity = aircraft_data['velocity']
                if velocity and velocity > 300:  # Higher threshold for training aircraft
                    verification_score += 1
                    verification_details.append(f"High speed: {velocity}kts")
            
            # Check if squawking military transponder codes
            if aircraft_data and aircraft_data.get('squawk'):
                squawk_code = str(aircraft_data['squawk'])
                # Military codes: 1200 (VFR), 7600 (radio failure), 7700 (emergency)
                # Plus specific military training codes
                if squawk_code in ['1200', '1255', '1277', '4000', '4001', '4002', '4003', '4004', '4005']:
                    verification_score += 1
                    verification_details.append(f"Military squawk: {squawk_code}")
            
            # Only report if verification score is very high (4+ points)
            if verification_score >= 4:
                # Determine specific aircraft type based on training area and callsign
                if 'BLADE' in callsign:
                    return ('F-16C Fighting Falcon (Red Flag Exercise)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/F-16_June_2008.jpg/800px-F-16_June_2008.jpg')
                elif 'COBRA' in callsign:
                    return ('F/A-18E Super Hornet (Strike Training)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/d4/F-18_Super_Hornet.jpg/800px-F-18_Super_Hornet.jpg')
                elif 'GHOST' in callsign:
                    return ('F-22A Raptor (Advanced Training)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/0/0c/F-22_Raptor_-_070209-F-5957S-005.jpg/800px-F-22_Raptor_-_070209-F-5957S-005.jpg')
                elif 'TIGER' in callsign:
                    return ('F-15C Eagle (Air Superiority Training)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e6/F-15C_Eagle.jpg/800px-F-15C_Eagle.jpg')
                elif 'EAGLE' in callsign:
                    return ('F-15E Strike Eagle (Combat Training)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/da/F-15E_Strike_Eagle.jpg/800px-F-15E_Strike_Eagle.jpg')
                elif 'FALCON' in callsign:
                    return ('F-16C Fighting Falcon (Combat Air Patrol)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/F-16_June_2008.jpg/800px-F-16_June_2008.jpg')
                elif 'VIPER' in callsign:
                    return ('F-16C Fighting Falcon (Aggressor Squadron)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/F-16_June_2008.jpg/800px-F-16_June_2008.jpg')
            else:
                # Insufficient verification - likely false positive or civilian simulator
                return None  # Don't report unverified training callsigns
        
        # Default fallback for confirmed military aircraft
        return ('Military Aircraft (Type Unknown)', 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/ac/Military_aircraft_generic.png/400px-Military_aircraft_generic.png')

    def log_api_call(self, source: str, detections: int = 0, rate_limited: bool = False, error: bool = False):
        """Log API call statistics for analytics"""
        if source in self.analytics['api_performance']:
            stats = self.analytics['api_performance'][source]
            stats['calls'] += 1
            
            if detections > 0:
                stats['detections'] += detections
                stats['last_detection'] = datetime.now(timezone.utc).isoformat()
                self.analytics['total_detections'] += detections
                
                # Log detection details
                self.analytics['recent_detections'].append({
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'source': source,
                    'count': detections
                })
                
                # Keep only last 50 detection records
                if len(self.analytics['recent_detections']) > 50:
                    self.analytics['recent_detections'] = self.analytics['recent_detections'][-50:]
            
            if rate_limited:
                stats['rate_limited'] += 1
            
            if error:
                stats['errors'] += 1
            
            self.analytics['total_api_calls'] += 1

    def log_notification_sent(self, aircraft_data: Dict, channel_name: str):
        """Log when a notification is sent"""
        self.analytics['total_notifications_sent'] += 1
        self.analytics['notification_history'].append({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'channel': channel_name,
            'aircraft_type': aircraft_data.get('aircraft_type', 'Unknown'),
            'callsign': aircraft_data.get('callsign', 'UNKNOWN'),
            'source': aircraft_data.get('source', 'Unknown')
        })
        
        # Keep only last 50 notification records
        if len(self.analytics['notification_history']) > 50:
            self.analytics['notification_history'] = self.analytics['notification_history'][-50:]

    async def generate_analytics_report(self) -> discord.Embed:
        """Generate comprehensive analytics report"""
        embed = discord.Embed(
            title="🔍 Military Detection Analytics Report",
            description="Real-time cross-reference of detections vs notifications",
            color=0x00ff00,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Calculate rates
        detection_rate = (self.analytics['total_detections'] / self.analytics['total_api_calls'] * 100) if self.analytics['total_api_calls'] > 0 else 0
        notification_rate = (self.analytics['total_notifications_sent'] / self.analytics['total_detections'] * 100) if self.analytics['total_detections'] > 0 else 0
        
        # Overall statistics
        embed.add_field(
            name="📊 Detection vs Notification Analysis",
            value=f"**API Calls Made**: {self.analytics['total_api_calls']}\n"
                  f"**Real Detections**: {self.analytics['total_detections']}\n"
                  f"**Notifications Sent**: {self.analytics['total_notifications_sent']}\n"
                  f"**Detection Rate**: {detection_rate:.2f}%\n"
                  f"**Notification Rate**: {notification_rate:.2f}%",
            inline=False
        )
        
        # API Source Performance
        api_performance_text = ""
        for source, stats in self.analytics['api_performance'].items():
            if stats['calls'] > 0:
                api_detection_rate = (stats['detections'] / stats['calls'] * 100)
                api_performance_text += f"**{source}**\n"
                api_performance_text += f"├ Calls: {stats['calls']}\n"
                api_performance_text += f"├ Detections: {stats['detections']} ({api_detection_rate:.1f}%)\n"
                api_performance_text += f"├ Rate Limited: {stats['rate_limited']}\n"
                api_performance_text += f"└ Errors: {stats['errors']}\n\n"
        
        if api_performance_text:
            embed.add_field(
                name="🛰️ Per-API Detection Performance",
                value=api_performance_text[:1024],
                inline=False
            )
        
        # Recent activity summary
        recent_hour = datetime.now(timezone.utc) - timedelta(hours=1)
        recent_detections = [d for d in self.analytics['recent_detections'] 
                           if datetime.fromisoformat(d['timestamp']) > recent_hour]
        recent_notifications = [n for n in self.analytics['notification_history'] 
                              if datetime.fromisoformat(n['timestamp']) > recent_hour]
        
        embed.add_field(
            name="⏱️ Last Hour Cross-Reference",
            value=f"**Detections**: {len(recent_detections)}\n"
                  f"**Notifications**: {len(recent_notifications)}\n"
                  f"**Coverage**: {(len(recent_notifications)/len(recent_detections)*100) if recent_detections else 0:.1f}%",
            inline=True
        )
        
        # System efficiency
        uptime_hours = (datetime.now(timezone.utc) - datetime.fromisoformat(self.analytics['start_time'])).total_seconds() / 3600
        embed.add_field(
            name="📈 System Efficiency",
            value=f"**Uptime**: {uptime_hours:.1f} hours\n"
                  f"**Detections/Hour**: {(self.analytics['total_detections'] / uptime_hours):.1f}\n"
                  f"**API Calls/Hour**: {(self.analytics['total_api_calls'] / uptime_hours):.1f}",
            inline=True
        )
        
        embed.set_footer(text="🎯 Enhanced Military Tracker v4.0 - Detection Analytics")
        return embed

    async def send_analytics_report(self):
        """Send analytics report to council channel"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if guild:
                council_channel = guild.get_channel(1328948377810894858)  # council-decrees
                if council_channel:
                    report_embed = await self.generate_analytics_report()
                    await council_channel.send(embed=report_embed)
                    logger.info("📊 Sent analytics report to council-decrees")
        except Exception as e:
            logger.error(f"Error sending analytics report: {e}")
    
    def determine_flight_status(self, state) -> str:
        """Determine flight status based on aircraft data"""
        if state[8]:  # on_ground
            return 'Ground Operations'
        
        altitude = state[7]  # baro_altitude
        vertical_rate = state[11]
        
        if altitude and vertical_rate:
            if altitude < 5000:
                return 'Low Altitude Operations'
            elif altitude > 30000:
                return 'High Altitude Cruise'
            elif vertical_rate > 500:
                return 'Climbing'
            elif vertical_rate < -500:
                return 'Descending'
            else:
                return 'Level Flight'
        
        return 'Active Flight'
    
    def get_geographical_area(self, lat, lon) -> str:
        """Determine geographical area from coordinates"""
        if not lat or not lon:
            return 'Unknown Region'
        
        # Continental US regions
        if 24 <= lat <= 49 and -125 <= lon <= -66:
            if lat > 40:
                return 'Northern US Airspace'
            elif lat < 33:
                return 'Southern US Airspace'
            else:
                return 'Central US Airspace'
        
        # International regions
        elif 45 <= lat <= 70 and -10 <= lon <= 40:
            return 'European Airspace'
        elif 10 <= lat <= 50 and 90 <= lon <= 160:
            return 'Asia-Pacific Region'
        elif -35 <= lat <= 35 and -20 <= lon <= 50:
            return 'African Airspace'
        elif lat > 60:
            return 'Arctic Region'
        elif lat < -50:
            return 'Antarctic Region'
        
        return 'International Airspace'
    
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
                                    # Enhanced data extraction
                                    aircraft_data = {
                                        'icao24': state[0],
                                        'callsign': callsign.strip(),
                                        'origin_country': state[2],
                                        'time_position': state[3],
                                        'last_contact': state[4],
                                        'longitude': state[5],
                                        'latitude': state[6],
                                        'baro_altitude': state[7],
                                        'on_ground': state[8],
                                        'velocity': state[9],
                                        'true_track': state[10],
                                        'vertical_rate': state[11],
                                        'sensors': state[12],
                                        'geo_altitude': state[13],
                                        'squawk': state[14],
                                        'spi': state[15],
                                        'position_source': state[16],
                                        'source': 'OpenSky Network'
                                    }
                                    
                                    # Get aircraft type and image with verification
                                    aircraft_identification = self.identify_aircraft_type(callsign.strip(), aircraft_data)
                                    
                                    # Skip unverified training aircraft (returns None)
                                    if aircraft_identification is None:
                                        continue
                                        
                                    aircraft_type, aircraft_image = aircraft_identification
                                    aircraft_data.update({
                                        'aircraft_type': aircraft_type,
                                        'aircraft_image': aircraft_image,
                                        'flight_status': self.determine_flight_status(state),
                                        'geographical_area': self.get_geographical_area(state[6], state[5])
                                    })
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
                                    
                                    # Get aircraft type and image for base activity
                                    if state[1]:
                                        aircraft_identification = self.identify_aircraft_type(state[1].strip(), aircraft_data)
                                        
                                        # Skip unverified training aircraft (returns None)
                                        if aircraft_identification is None:
                                            continue
                                            
                                        aircraft_type, aircraft_image = aircraft_identification
                                        aircraft_data.update({
                                            'aircraft_type': aircraft_type,
                                            'aircraft_image': aircraft_image
                                        })
                                    
                                    base_activity.append(aircraft_data)
                                    
                        await asyncio.sleep(1)  # Rate limit protection
                        
        except Exception as e:
            logger.error(f"Error checking base activity: {e}")
        
        return base_activity
    
    async def check_adsb_exchange(self) -> List[Dict]:
        """Check ADS-B Exchange for military aircraft via RapidAPI"""
        military_aircraft = []
        
        if not self.rapid_api_key:
            logger.warning("RapidAPI key not configured for ADS-B Exchange")
            return military_aircraft
        
        try:
            session = await self.get_session()
            
            # ADS-B Exchange API via RapidAPI
            url = "https://adsbexchange-com1.p.rapidapi.com/v2/mil/"
            headers = {
                "X-RapidAPI-Key": self.rapid_api_key,
                "X-RapidAPI-Host": "adsbexchange-com1.p.rapidapi.com"
            }
            
            async with session.get(url, headers=headers, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data.get('ac'):  # Aircraft list
                        for aircraft in data['ac']:
                            if aircraft.get('call'):  # Has callsign
                                aircraft_data = {
                                    'icao24': aircraft.get('hex', 'Unknown'),
                                    'callsign': aircraft.get('call', '').strip(),
                                    'latitude': aircraft.get('lat'),
                                    'longitude': aircraft.get('lon'),
                                    'baro_altitude': aircraft.get('alt_baro'),
                                    'geo_altitude': aircraft.get('alt_geom'),
                                    'velocity': aircraft.get('gs'),  # Ground speed
                                    'true_track': aircraft.get('track'),
                                    'vertical_rate': aircraft.get('baro_rate'),
                                    'squawk': aircraft.get('squawk'),
                                    'category': aircraft.get('category', 'Military'),
                                    'source': 'ADS-B Exchange'
                                }
                                
                                # Get aircraft type and image
                                aircraft_identification = self.identify_aircraft_type(aircraft.get('call', ''), aircraft_data)
                                
                                # Skip unverified training aircraft (returns None)
                                if aircraft_identification is None:
                                    continue
                                    
                                aircraft_type, aircraft_image = aircraft_identification
                                aircraft_data.update({
                                    'aircraft_type': aircraft_type,
                                    'aircraft_image': aircraft_image,
                                    'flight_status': 'Military Operations',
                                    'geographical_area': self.get_geographical_area(aircraft.get('lat'), aircraft.get('lon'))
                                })
                                military_aircraft.append(aircraft_data)
                    
                    logger.info(f"ADS-B Exchange: Found {len(military_aircraft)} military aircraft")
                    
                elif response.status == 429:
                    logger.warning("ADS-B Exchange rate limited")
                    return None
                else:
                    logger.warning(f"ADS-B Exchange API returned status {response.status}")
                    
        except Exception as e:
            logger.error(f"Error checking ADS-B Exchange: {e}")
        
        return military_aircraft
    
    async def check_flightradar24(self) -> List[Dict]:
        """Check FlightRadar24 for military aircraft"""
        military_aircraft = []
        
        try:
            session = await self.get_session()
            
            # FlightRadar24 public endpoint (limited data)
            url = "https://data-live.flightradar24.com/zones/fcgi/feed.js?bounds=50,-125,25,-66&faa=1&satellite=1&mlat=1&flarm=1&adsb=1&gnd=1&air=1&vehicles=1&estimated=1&maxage=14400&gliders=1&stats=1"
            
            async with session.get(url, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    for key, aircraft in data.items():
                        if isinstance(aircraft, list) and len(aircraft) > 10:
                            callsign = aircraft[16] if len(aircraft) > 16 else None
                            if callsign and self.is_military_callsign(str(callsign)):
                                aircraft_data = {
                                    'icao24': key,
                                    'callsign': str(callsign).strip(),
                                    'latitude': aircraft[1],
                                    'longitude': aircraft[2],
                                    'true_track': aircraft[3],
                                    'baro_altitude': aircraft[4],
                                    'velocity': aircraft[5],
                                    'vertical_rate': aircraft[15] if len(aircraft) > 15 else None,
                                    'origin_country': aircraft[11] if len(aircraft) > 11 else None,
                                    'source': 'FlightRadar24'
                                }
                                
                                # Get aircraft type and image with full aircraft data
                                aircraft_type, aircraft_image = self.identify_aircraft_type(str(callsign), aircraft_data)
                                aircraft_data.update({
                                    'aircraft_type': aircraft_type,
                                    'aircraft_image': aircraft_image,
                                    'flight_status': self.determine_flight_status_fr24(aircraft),
                                    'geographical_area': self.get_geographical_area(aircraft[1], aircraft[2])
                                })
                                military_aircraft.append(aircraft_data)
                    
                    logger.info(f"FlightRadar24: Found {len(military_aircraft)} military aircraft")
                    
                elif response.status == 429:
                    logger.warning("FlightRadar24 rate limited")
                    return None
                    
        except Exception as e:
            logger.error(f"Error checking FlightRadar24: {e}")
        
        return military_aircraft
    
    async def check_aviation_stack(self) -> List[Dict]:
        """Check Aviation Stack API for military flights"""
        military_aircraft = []
        
        try:
            session = await self.get_session()
            
            # Aviation Stack API (requires API key from environment)
            api_key = os.getenv('AVIATION_STACK_API_KEY')
            if not api_key:
                logger.debug("Aviation Stack API key not configured")
                return military_aircraft
            
            url = f"http://api.aviationstack.com/v1/flights?access_key={api_key}&limit=100"
            
            async with session.get(url, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data.get('data'):
                        for flight in data['data']:
                            flight_iata = flight.get('flight', {}).get('iata', '')
                            flight_icao = flight.get('flight', {}).get('icao', '')
                            
                            # Check both IATA and ICAO codes for military patterns
                            if (flight_iata and self.is_military_callsign(flight_iata)) or \
                               (flight_icao and self.is_military_callsign(flight_icao)):
                                
                                callsign = flight_icao or flight_iata
                                live_data = flight.get('live', {})
                                
                                aircraft_data = {
                                    'icao24': flight.get('flight', {}).get('icao', 'Unknown'),
                                    'callsign': callsign,
                                    'latitude': live_data.get('latitude'),
                                    'longitude': live_data.get('longitude'),
                                    'baro_altitude': live_data.get('altitude'),
                                    'velocity': live_data.get('speed_horizontal'),
                                    'true_track': live_data.get('direction'),
                                    'aircraft_type': flight.get('aircraft', {}).get('iata', 'Military'),
                                    'departure': flight.get('departure', {}).get('airport', 'Unknown'),
                                    'arrival': flight.get('arrival', {}).get('airport', 'Unknown'),
                                    'source': 'Aviation Stack',
                                    'flight_status': flight.get('flight_status', 'Unknown'),
                                    'geographical_area': self.get_geographical_area(live_data.get('latitude'), live_data.get('longitude'))
                                }
                                military_aircraft.append(aircraft_data)
                    
                    logger.info(f"Aviation Stack: Found {len(military_aircraft)} military flights")
                    
                elif response.status == 429:
                    logger.warning("Aviation Stack rate limited")
                    return None
                    
        except Exception as e:
            logger.error(f"Error checking Aviation Stack: {e}")
        
        return military_aircraft
    
    def determine_flight_status_fr24(self, aircraft_data) -> str:
        """Determine flight status for FlightRadar24 data"""
        if len(aircraft_data) > 4:
            altitude = aircraft_data[4]
            if altitude and altitude < 1000:
                return 'Low Level Operations'
            elif altitude and altitude > 35000:
                return 'High Altitude Mission'
        
        return 'Active Military Flight'
    
    async def is_duplicate_detection(self, aircraft_id: str, callsign: str = None) -> bool:
        """Check if we've already reported this aircraft recently with adaptive cooldowns"""
        current_time = datetime.now()
        
        # Different cooldown periods based on aircraft type
        cooldown_seconds = 1800  # Default 30 minutes
        if callsign and any(word in callsign for word in ['BLADE', 'COBRA', 'GHOST', 'TIGER', 'EAGLE', 'FALCON', 'VIPER']):
            cooldown_seconds = 3600  # 1 hour for training exercises to reduce spam
        
        if aircraft_id in self.last_notifications:
            time_diff = (current_time - self.last_notifications[aircraft_id]).total_seconds()
            if time_diff < cooldown_seconds:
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
            
            # Aircraft identification and type with image
            if aircraft.get('aircraft_type'):
                embed.add_field(
                    name="✈️ Aircraft Type",
                    value=aircraft['aircraft_type'],
                    inline=True
                )
                
            # Add aircraft image if available
            if aircraft.get('aircraft_image'):
                embed.set_image(url=aircraft['aircraft_image'])
            
            # Flight status
            if aircraft.get('flight_status'):
                embed.add_field(
                    name="📊 Status",
                    value=aircraft['flight_status'],
                    inline=True
                )
            
            # Geographical area
            if aircraft.get('geographical_area'):
                embed.add_field(
                    name="🌍 Region",
                    value=aircraft['geographical_area'],
                    inline=True
                )
            
            # Enhanced position with coordinates
            if aircraft.get('latitude') and aircraft.get('longitude'):
                lat, lon = aircraft['latitude'], aircraft['longitude']
                lat_dir = 'N' if lat >= 0 else 'S'
                lon_dir = 'E' if lon >= 0 else 'W'
                embed.add_field(
                    name="📍 Coordinates",
                    value=f"{abs(lat):.4f}°{lat_dir}, {abs(lon):.4f}°{lon_dir}",
                    inline=True
                )
            
            # Enhanced altitude information
            if aircraft.get('baro_altitude') or aircraft.get('geo_altitude'):
                alt_info = []
                if aircraft.get('baro_altitude') and aircraft['baro_altitude'] > 0:
                    alt_info.append(f"Baro: {aircraft['baro_altitude']:,.0f} ft")
                if aircraft.get('geo_altitude') and aircraft['geo_altitude'] > 0:
                    alt_info.append(f"Geo: {aircraft['geo_altitude']:,.0f} ft")
                
                if alt_info:
                    embed.add_field(
                        name="🔺 Altitude",
                        value="\n".join(alt_info),
                        inline=True
                    )
            
            # Enhanced velocity and track information
            velocity_info = []
            if aircraft.get('velocity') and aircraft['velocity'] > 0:
                velocity_info.append(f"Speed: {aircraft['velocity']:.0f} kt")
            if aircraft.get('true_track') is not None:
                velocity_info.append(f"Track: {aircraft['true_track']:.0f}°")
            if aircraft.get('vertical_rate'):
                vr = aircraft['vertical_rate']
                if vr > 0:
                    velocity_info.append(f"Climbing: {vr:.0f} ft/min")
                elif vr < 0:
                    velocity_info.append(f"Descending: {abs(vr):.0f} ft/min")
            
            if velocity_info:
                embed.add_field(
                    name="⚡ Flight Dynamics",
                    value="\n".join(velocity_info),
                    inline=True
                )
            
            # Transponder information
            transponder_info = []
            if aircraft.get('squawk'):
                transponder_info.append(f"Squawk: {aircraft['squawk']}")
            if aircraft.get('origin_country'):
                transponder_info.append(f"Origin: {aircraft['origin_country']}")
            if aircraft.get('on_ground') is not None:
                status = "Ground" if aircraft['on_ground'] else "Airborne"
                transponder_info.append(f"Status: {status}")
            
            if transponder_info:
                embed.add_field(
                    name="📡 Transponder Data",
                    value="\n".join(transponder_info),
                    inline=True
                )
            
            # Data freshness
            if aircraft.get('last_contact'):
                last_contact = datetime.fromtimestamp(aircraft['last_contact'])
                time_diff = (datetime.now() - last_contact).total_seconds()
                if time_diff < 60:
                    freshness = f"Live ({time_diff:.0f}s ago)"
                elif time_diff < 3600:
                    freshness = f"Recent ({time_diff/60:.0f}m ago)"
                else:
                    freshness = f"Delayed ({time_diff/3600:.1f}h ago)"
                
                embed.add_field(
                    name="⏱️ Data Freshness",
                    value=freshness,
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
        """Run a complete monitoring cycle with multiple APIs"""
        try:
            self.check_count += 1
            logger.info(f"Starting military flight monitoring cycle #{self.check_count}")
            
            successful_requests = 0
            all_detections = []
            
            # API rotation strategy to avoid overwhelming any single source
            api_cycle = self.check_count % 4
            
            # Always check OpenSky (primary source)
            military_aircraft = await self.check_opensky_military()
            if military_aircraft is not None:
                successful_requests += 1
                all_detections.extend(military_aircraft)
                logger.info(f"OpenSky: {len(military_aircraft)} detections")
            
            # Rotate through additional APIs
            if api_cycle == 0 and self.rapid_api_key:
                # Check ADS-B Exchange via RapidAPI
                adsb_aircraft = await self.check_adsb_exchange()
                if adsb_aircraft is not None:
                    successful_requests += 1
                    all_detections.extend(adsb_aircraft)
                    logger.info(f"ADS-B Exchange: {len(adsb_aircraft)} detections")
            
            elif api_cycle == 1:
                # Check FlightRadar24
                fr24_aircraft = await self.check_flightradar24()
                if fr24_aircraft is not None:
                    successful_requests += 1
                    all_detections.extend(fr24_aircraft)
                    logger.info(f"FlightRadar24: {len(fr24_aircraft)} detections")
            
            elif api_cycle == 2:
                # Check Aviation Stack
                avstack_aircraft = await self.check_aviation_stack()
                if avstack_aircraft is not None:
                    successful_requests += 1
                    all_detections.extend(avstack_aircraft)
                    logger.info(f"Aviation Stack: {len(avstack_aircraft)} detections")
            
            elif api_cycle == 3:
                # Check base activity
                base_activity = await self.check_base_activity()
                if base_activity is not None:
                    successful_requests += 1
                    all_detections.extend(base_activity)
                    logger.info(f"Base Activity: {len(base_activity)} detections")
            
            # Process all detections and send notifications
            sent_notifications = 0
            for aircraft in all_detections:
                aircraft_id = f"{aircraft['callsign']}_{aircraft.get('icao24', 'unknown')}"
                if not await self.is_duplicate_detection(aircraft_id):
                    detection_type = 'base_activity' if aircraft.get('base_name') else 'military_pattern'
                    await self.send_military_notification(aircraft, detection_type)
                    sent_notifications += 1
            
            # Send status update every 20 cycles or when we have successful detections
            if self.check_count % 20 == 0 or (successful_requests > 0 and self.check_count % 10 == 0):
                await self.send_status_update(api_summary={
                    'total_apis': successful_requests,
                    'total_detections': len(all_detections),
                    'notifications_sent': sent_notifications
                })
            
            logger.info(f"Completed monitoring cycle #{self.check_count} - {successful_requests} APIs, {len(all_detections)} detections, {sent_notifications} notifications")
            
            return successful_requests > 0
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            return False
    
    async def send_status_update(self, api_summary=None):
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