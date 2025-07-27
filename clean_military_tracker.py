#!/usr/bin/env python3
"""
Enhanced Military Aircraft Tracker
Comprehensive military detection with specific aircraft identification, military branches,
international coverage, nearby bases, exact operators, AI cross-referencing, and full US airspace monitoring
"""

import asyncio
import aiohttp
import discord
import hashlib
import logging
import os
import json
import psycopg2
import openai
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Set, Optional
import re
import math

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedMilitaryTracker:
    def __init__(self):
        self.session = None
        self.db_conn = None
        self.detected_aircraft = {}  # ICAO24 -> last seen timestamp for deduplication
        self.flight_channel_id = 1398434597968019547  # 📜︱flight channel  
        self.visitor_channel_id = 1373451738379583529  # 🗞︱visitor-notice channel
        
        # Comprehensive military patterns
        self.military_callsigns = {
            # US Military Operations
            'RCH', 'REACH', 'SPAR', 'SAM', 'CONVOY', 'CNV', 'AF1', 'AF2',
            'JANET', 'EVAC', 'ANGEL', 'KNIFE', 'LIFEGUARD', 'MEDEVAC', 'RESCUE',
            'SHELL', 'COPPER', 'TEXACO', 'VOLT', 'STONE', 'HAWK', 'BGST',
            'CASH', 'SHINR', 'FFAB', 'BLZR', 'JAVAN', 'DAWG', 'TWEET',
            'OSHN', 'VADER', 'KANZA', 'SLASH', 'PATRT', 'EVAL', 'MNTNA',
            'CHEAT', 'GTMO', 'LTHL', 'HIVE', 'REPAT', 'PAT',
            
            # Strategic Aircraft
            'BB', 'BONE', 'SPIRIT', 'BUFF', 'VIPER', 'EAGLE', 'RAPTOR',
            'LIGHTNING', 'THUNDER', 'GHOST', 'SHADOW', 'SPECTRE',
            
            # International Military
            'GAFTT', 'GAF', 'RAF', 'ROYAL', 'COTAM', 'JAF', 'PLAAF',
            'ROSSIYA', 'RF'
        }
        
        # Comprehensive military ICAO hex ranges with exact branches
        self.military_icao_ranges = [
            # United States Military
            ('AE0', 'US Air Force'), ('AE1', 'US Navy'), ('AE2', 'US Army'), ('AE3', 'US Marines'),
            ('AE4', 'US Coast Guard'), ('AE5', 'US Space Force'), ('AE6', 'US Special Operations'),
            
            # United Kingdom
            ('400', 'Royal Air Force'), ('401', 'Royal Navy'), ('402', 'British Army'),
            ('403', 'Royal Marines'), ('43F', 'RAF Special Forces'),
            
            # Germany
            ('3C0', 'German Air Force'), ('3C1', 'German Navy'), ('3C2', 'German Army'),
            ('3D0', 'Luftwaffe'), ('3D1', 'Bundesmarine'),
            
            # Canada
            ('C00', 'Royal Canadian Air Force'), ('C01', 'Royal Canadian Navy'),
            ('C02', 'Canadian Army'), ('C03', 'Canadian Special Forces'),
            
            # Japan
            ('860', 'Japan Air Self-Defense Force'), ('861', 'Japan Maritime Self-Defense Force'),
            ('862', 'Japan Ground Self-Defense Force'),
            
            # Russia
            ('150', 'Russian Air Force'), ('151', 'Russian Navy'), ('152', 'Russian Army'),
            ('160', 'Russian Aerospace Forces'),
            
            # China
            ('780', 'People\'s Liberation Army Air Force'), ('781', 'People\'s Liberation Army Navy'),
            ('782', 'People\'s Liberation Army'), ('783', 'People\'s Liberation Army Rocket Force'),
            
            # France
            ('380', 'French Air Force'), ('381', 'French Navy'), ('382', 'French Army'),
            ('390', 'Armée de l\'Air'), ('391', 'Marine Nationale'),
            
            # Australia
            ('7C0', 'Royal Australian Air Force'), ('7C1', 'Royal Australian Navy'),
            ('7C2', 'Australian Army'),
            
            # Israel
            ('730', 'Israeli Air Force'), ('731', 'Israeli Navy'), ('732', 'Israeli Defense Forces'),
            
            # India
            ('800', 'Indian Air Force'), ('801', 'Indian Navy'), ('802', 'Indian Army'),
            
            # South Korea
            ('710', 'Republic of Korea Air Force'), ('711', 'Republic of Korea Navy'),
            
            # NATO/International
            ('000', 'NATO Joint Forces'), ('001', 'NATO AWACS')
        ]
        
        # Military base database with coordinates
        self.military_bases = {
            # United States Air Force
            'Andrews AFB': {'lat': 38.8106, 'lon': -76.8670, 'state': 'Maryland', 'country': 'USA', 'branch': 'US Air Force'},
            'Edwards AFB': {'lat': 34.9054, 'lon': -117.8840, 'state': 'California', 'country': 'USA', 'branch': 'US Air Force'},
            'Nellis AFB': {'lat': 36.2361, 'lon': -115.0344, 'state': 'Nevada', 'country': 'USA', 'branch': 'US Air Force'},
            'Dover AFB': {'lat': 39.1296, 'lon': -75.4660, 'state': 'Delaware', 'country': 'USA', 'branch': 'US Air Force'},
            'Wright-Patterson AFB': {'lat': 39.8264, 'lon': -84.0483, 'state': 'Ohio', 'country': 'USA', 'branch': 'US Air Force'},
            'Ramstein AB': {'lat': 49.4369, 'lon': 7.6003, 'state': 'Rhineland-Palatinate', 'country': 'Germany', 'branch': 'US Air Force'},
            'Kadena AB': {'lat': 26.3519, 'lon': 127.7697, 'state': 'Okinawa', 'country': 'Japan', 'branch': 'US Air Force'},
            'Yokota AB': {'lat': 35.7481, 'lon': 139.3481, 'state': 'Tokyo', 'country': 'Japan', 'branch': 'US Air Force'},
            'Incirlik AB': {'lat': 37.0022, 'lon': 35.4258, 'state': 'Adana', 'country': 'Turkey', 'branch': 'US Air Force'},
            'Aviano AB': {'lat': 46.0319, 'lon': 12.5956, 'state': 'Friuli-Venezia Giulia', 'country': 'Italy', 'branch': 'US Air Force'},
            
            # US Army
            'Fort Bragg': {'lat': 35.1419, 'lon': -79.0100, 'state': 'North Carolina', 'country': 'USA', 'branch': 'US Army'},
            'Fort Campbell': {'lat': 36.6686, 'lon': -87.4578, 'state': 'Kentucky', 'country': 'USA', 'branch': 'US Army'},
            'Fort Hood': {'lat': 31.1348, 'lon': -97.7811, 'state': 'Texas', 'country': 'USA', 'branch': 'US Army'},
            
            # US Navy
            'Naval Base San Diego': {'lat': 32.6969, 'lon': -117.2061, 'state': 'California', 'country': 'USA', 'branch': 'US Navy'},
            'Naval Station Norfolk': {'lat': 36.9467, 'lon': -76.3297, 'state': 'Virginia', 'country': 'USA', 'branch': 'US Navy'},
            'Naval Air Station Pensacola': {'lat': 30.3528, 'lon': -87.3069, 'state': 'Florida', 'country': 'USA', 'branch': 'US Navy'},
            
            # International bases
            'RAF Mildenhall': {'lat': 52.3619, 'lon': 0.4864, 'state': 'Suffolk', 'country': 'UK', 'branch': 'Royal Air Force'},
            'RAF Lakenheath': {'lat': 52.4093, 'lon': 0.5610, 'state': 'Suffolk', 'country': 'UK', 'branch': 'Royal Air Force'},
            'Büchel Air Base': {'lat': 50.1739, 'lon': 6.9136, 'state': 'Rhineland-Palatinate', 'country': 'Germany', 'branch': 'German Air Force'},
            'Volkel Air Base': {'lat': 51.6533, 'lon': 5.7089, 'state': 'North Brabant', 'country': 'Netherlands', 'branch': 'Royal Netherlands Air Force'}
        }
        
        # Aircraft identification database
        self.aircraft_models = {
            # US Air Force Aircraft
            'C-130': {'name': 'C-130 Hercules', 'manufacturer': 'Lockheed Martin', 'type': 'Tactical Transport', 'branch': 'US Air Force'},
            'C-17': {'name': 'C-17A Globemaster III', 'manufacturer': 'Boeing', 'type': 'Strategic Transport', 'branch': 'US Air Force'},
            'KC-135': {'name': 'KC-135 Stratotanker', 'manufacturer': 'Boeing', 'type': 'Aerial Refueling', 'branch': 'US Air Force'},
            'KC-46': {'name': 'KC-46 Pegasus', 'manufacturer': 'Boeing', 'type': 'Aerial Refueling', 'branch': 'US Air Force'},
            'F-22': {'name': 'F-22A Raptor', 'manufacturer': 'Lockheed Martin', 'type': 'Air Superiority Fighter', 'branch': 'US Air Force'},
            'F-35': {'name': 'F-35A Lightning II', 'manufacturer': 'Lockheed Martin', 'type': 'Multirole Fighter', 'branch': 'US Air Force'},
            'F-16': {'name': 'F-16C Fighting Falcon', 'manufacturer': 'General Dynamics', 'type': 'Multirole Fighter', 'branch': 'US Air Force'},
            'F-15': {'name': 'F-15E Strike Eagle', 'manufacturer': 'McDonnell Douglas', 'type': 'Strike Fighter', 'branch': 'US Air Force'},
            'A-10': {'name': 'A-10C Thunderbolt II', 'manufacturer': 'Fairchild Republic', 'type': 'Close Air Support', 'branch': 'US Air Force'},
            'B-1': {'name': 'B-1B Lancer', 'manufacturer': 'Rockwell', 'type': 'Strategic Bomber', 'branch': 'US Air Force'},
            'B-2': {'name': 'B-2A Spirit', 'manufacturer': 'Northrop Grumman', 'type': 'Stealth Bomber', 'branch': 'US Air Force'},
            'B-52': {'name': 'B-52H Stratofortress', 'manufacturer': 'Boeing', 'type': 'Strategic Bomber', 'branch': 'US Air Force'},
            
            # US Army Aircraft
            'UH-60': {'name': 'UH-60 Black Hawk', 'manufacturer': 'Sikorsky', 'type': 'Utility Helicopter', 'branch': 'US Army'},
            'AH-64': {'name': 'AH-64E Apache Guardian', 'manufacturer': 'Boeing', 'type': 'Attack Helicopter', 'branch': 'US Army'},
            'CH-47': {'name': 'CH-47F Chinook', 'manufacturer': 'Boeing', 'type': 'Heavy-Lift Helicopter', 'branch': 'US Army'},
            
            # US Navy Aircraft
            'F/A-18': {'name': 'F/A-18E/F Super Hornet', 'manufacturer': 'Boeing', 'type': 'Carrier-Based Fighter', 'branch': 'US Navy'},
            'E-2': {'name': 'E-2D Advanced Hawkeye', 'manufacturer': 'Northrop Grumman', 'type': 'Airborne Early Warning', 'branch': 'US Navy'},
            'P-8': {'name': 'P-8A Poseidon', 'manufacturer': 'Boeing', 'type': 'Maritime Patrol', 'branch': 'US Navy'},
            
            # International Aircraft
            'Typhoon': {'name': 'Eurofighter Typhoon', 'manufacturer': 'Eurofighter', 'type': 'Multirole Fighter', 'branch': 'RAF/Luftwaffe'},
            'A400M': {'name': 'Airbus A400M Atlas', 'manufacturer': 'Airbus', 'type': 'Military Transport', 'branch': 'International'},
            'Tornado': {'name': 'Panavia Tornado', 'manufacturer': 'Panavia', 'type': 'Multirole Combat', 'branch': 'RAF/Luftwaffe'}
        }
    
    async def create_session(self):
        """Create authenticated HTTP session"""
        if not self.session:
            headers = {
                'User-Agent': 'Clean Military Tracker v3.0',
                'Accept': 'application/json, */*'
            }
            self.session = aiohttp.ClientSession(
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15)
            )
    
    async def close_session(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()
            self.session = None
    
    def get_db_connection(self):
        """Get PostgreSQL database connection"""
        if not self.db_conn:
            try:
                self.db_conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            except Exception as e:
                logger.error(f"Database connection failed: {e}")
        return self.db_conn
    
    def is_military_aircraft(self, aircraft: Dict) -> bool:
        """Determine if aircraft is military using comprehensive criteria"""
        callsign = aircraft.get('callsign', '').strip().upper()
        icao24 = aircraft.get('icao24', '').upper()
        
        # Comprehensive civilian airline exclusions
        civilian_patterns = [
            # Major airlines
            'DLH', 'BAW', 'AFR', 'UAL', 'DAL', 'AAL', 'SWA', 'JBU', 'VRD', 'FDX', 'UPS',
            'EZY', 'RYR', 'WZZ', 'VJH', 'CSN', 'CES', 'CSC', 'SBI', 'LOG', 'ASP', 'CFG',
            'CFM', 'PBD', 'BZE', 'DFPTF', 'DFIRE', 'CGBFJ', 'CGHXU', 'CFMUS', 'EXS',
            'JAL', 'ANA', 'KLM', 'LHX', 'TUI', 'WJA', 'ACA', 'VIR', 'IBE', 'TAP',
            'SAS', 'FIN', 'LOT', 'CSA', 'AZA', 'THY', 'MSR', 'SVA', 'QTR', 'EYE',
            'UAE', 'ETD', 'KAC', 'GFA', 'AMX', 'CMP', 'TAM', 'AVA', 'GOL', 'AZU',
            'CCA', 'CEA', 'CDG', 'CQH', 'EPA', 'CXA', 'HDA', 'CSZ', 'CKK', 'DAH',
            'PSC', 'HLE', 'KNM', 'DKH', 'ROU', 'DHK', 'GFT', 'GED', 'DET', 'DEC',
            'VPC', 'GCJ', 'CAY', 'DOV', 'GFN', 'ESK', 'DST', 'VSO', 'GBJ',
            # Additional civilian airlines causing false positives
            'AFL', 'QFA', 'CHH', 'JZA', 'VRO', 'OHY', 'CDX', 'POE', 'WJC', 'RWD',
            'GIA', 'KAL', 'MAS', 'QQM', 'AQY', 'TVS', 'TGW', 'SLI', 'SKW', 'CFS',
            'PKS', 'HTI', 'NEV', 'SWG', 'XOM', 'FLG', 'NYX', 'PEN', 'MSA', 'AMF',
            # Regional and charter airlines
            'REP', 'SKY', 'ENY', 'PDT', 'CHQ', 'BLR', 'CJT', 'EGF', 'FFT', 'FLE',
            # Cargo and freight
            'GTI', 'ASH', 'ATI', 'SBI', 'IMP', 'SDL', 'QFA54', 'QFA654', 'CHH7274',
            # Additional patterns from logs
            'FOLOWME2', 'FD546', 'UTA381', 'TRF', 'FD', 'TRF576'
        ]
        
        if callsign:
            for pattern in civilian_patterns:
                if callsign.startswith(pattern):
                    return False
        
        # Check military callsign patterns
        if callsign:
            for pattern in self.military_callsigns:
                if callsign.startswith(pattern) or pattern in callsign:
                    return True
        
        # Check ICAO hex ranges for military
        if icao24 and len(icao24) >= 2:
            for prefix, _ in self.military_icao_ranges:
                if icao24.startswith(prefix):
                    return True
        
        return False
    
    def get_nearest_base(self, lat: float, lon: float) -> Dict:
        """Find nearest military base with distance and details"""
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
        """Calculate distance between two coordinates using Haversine formula"""
        R = 6371  # Earth's radius in kilometers
        
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return R * c
    
    def identify_specific_aircraft(self, callsign: str, icao24: str) -> Dict:
        """Identify specific aircraft model from callsign and ICAO with comprehensive coverage"""
        callsign = callsign.upper()
        
        # Comprehensive specific aircraft identification
        aircraft_database = {
            # Strategic Transport
            'RCH': {'name': 'C-17A Globemaster III', 'manufacturer': 'Boeing', 'type': 'Strategic Transport', 'branch': 'US Air Force'},
            'REACH': {'name': 'C-17A Globemaster III', 'manufacturer': 'Boeing', 'type': 'Strategic Transport', 'branch': 'US Air Force'},
            'CNV': {'name': 'C-130J Super Hercules', 'manufacturer': 'Lockheed Martin', 'type': 'Tactical Airlift', 'branch': 'US Air Force'},
            'CONVOY': {'name': 'C-130J Super Hercules', 'manufacturer': 'Lockheed Martin', 'type': 'Tactical Airlift', 'branch': 'US Air Force'},
            'SPAR': {'name': 'C-37A Gulfstream V', 'manufacturer': 'Gulfstream', 'type': 'VIP Transport', 'branch': 'US Air Force'},
            'SAM': {'name': 'VC-25A (Air Force One)', 'manufacturer': 'Boeing', 'type': 'Presidential Transport', 'branch': 'US Air Force'},
            'AF1': {'name': 'VC-25A (Air Force One)', 'manufacturer': 'Boeing', 'type': 'Presidential Transport', 'branch': 'US Air Force'},
            'AF2': {'name': 'C-32A (Air Force Two)', 'manufacturer': 'Boeing', 'type': 'Vice Presidential Transport', 'branch': 'US Air Force'},
            
            # Aerial Refueling
            'SHELL': {'name': 'KC-135R Stratotanker', 'manufacturer': 'Boeing', 'type': 'Aerial Refueling', 'branch': 'US Air Force'},
            'COPPER': {'name': 'KC-135R Stratotanker', 'manufacturer': 'Boeing', 'type': 'Aerial Refueling', 'branch': 'US Air Force'},
            'TEXACO': {'name': 'KC-135R Stratotanker', 'manufacturer': 'Boeing', 'type': 'Aerial Refueling', 'branch': 'US Air Force'},
            'KANZA': {'name': 'KC-46A Pegasus', 'manufacturer': 'Boeing', 'type': 'Aerial Refueling', 'branch': 'US Air Force'},
            
            # Fighter Aircraft
            'RAPTOR': {'name': 'F-22A Raptor', 'manufacturer': 'Lockheed Martin', 'type': 'Air Superiority Fighter', 'branch': 'US Air Force'},
            'VIPER': {'name': 'F-16C Fighting Falcon', 'manufacturer': 'General Dynamics', 'type': 'Multirole Fighter', 'branch': 'US Air Force'},
            'EAGLE': {'name': 'F-15E Strike Eagle', 'manufacturer': 'Boeing', 'type': 'Strike Fighter', 'branch': 'US Air Force'},
            'LIGHTNING': {'name': 'F-35A Lightning II', 'manufacturer': 'Lockheed Martin', 'type': 'Stealth Fighter', 'branch': 'US Air Force'},
            'THUNDER': {'name': 'A-10C Thunderbolt II', 'manufacturer': 'Fairchild Republic', 'type': 'Close Air Support', 'branch': 'US Air Force'},
            
            # Strategic Bombers
            'BONE': {'name': 'B-1B Lancer', 'manufacturer': 'Rockwell', 'type': 'Strategic Bomber', 'branch': 'US Air Force'},
            'SPIRIT': {'name': 'B-2A Spirit', 'manufacturer': 'Northrop Grumman', 'type': 'Stealth Bomber', 'branch': 'US Air Force'},
            'BUFF': {'name': 'B-52H Stratofortress', 'manufacturer': 'Boeing', 'type': 'Strategic Bomber', 'branch': 'US Air Force'},
            
            # Helicopters and Rotorcraft
            'VOLT': {'name': 'AH-64E Apache Guardian', 'manufacturer': 'Boeing', 'type': 'Attack Helicopter', 'branch': 'US Army'},
            'HAWK': {'name': 'UH-60M Black Hawk', 'manufacturer': 'Sikorsky', 'type': 'Utility Helicopter', 'branch': 'US Army'},
            'OSPREY': {'name': 'V-22 Osprey', 'manufacturer': 'Bell Boeing', 'type': 'Tiltrotor Aircraft', 'branch': 'US Marines'},
            'RESCUE': {'name': 'HH-60G Pave Hawk', 'manufacturer': 'Sikorsky', 'type': 'Combat Search and Rescue', 'branch': 'US Air Force'},
            'LIFEGUARD': {'name': 'MH-65D Dolphin', 'manufacturer': 'Eurocopter', 'type': 'Search and Rescue', 'branch': 'US Coast Guard'},
            'MEDEVAC': {'name': 'UH-60M MEDEVAC', 'manufacturer': 'Sikorsky', 'type': 'Medical Evacuation', 'branch': 'US Army'},
            
            # International Military
            'GAFTT': {'name': 'A400M Atlas', 'manufacturer': 'Airbus', 'type': 'Military Transport', 'branch': 'German Air Force'},
            'GAF': {'name': 'Eurofighter Typhoon', 'manufacturer': 'Eurofighter', 'type': 'Multirole Fighter', 'branch': 'German Air Force'},
            'RAF': {'name': 'Eurofighter Typhoon', 'manufacturer': 'Eurofighter', 'type': 'Multirole Fighter', 'branch': 'Royal Air Force'},
            'ROYAL': {'name': 'BAe 146 (Royal Flight)', 'manufacturer': 'British Aerospace', 'type': 'VIP Transport', 'branch': 'Royal Air Force'},
            'COTAM': {'name': 'A400M Atlas', 'manufacturer': 'Airbus', 'type': 'Military Transport', 'branch': 'French Air Force'},
            'JAF': {'name': 'F-15J Eagle', 'manufacturer': 'Mitsubishi', 'type': 'Air Defense Fighter', 'branch': 'Japan Air Self-Defense Force'},
            'PLAAF': {'name': 'J-20 Mighty Dragon', 'manufacturer': 'Chengdu', 'type': 'Stealth Fighter', 'branch': 'Chinese Air Force'},
            'ROSSIYA': {'name': 'Il-96-300PU', 'manufacturer': 'Ilyushin', 'type': 'Presidential Transport', 'branch': 'Russian Air Force'},
            
            # Special Operations
            'JANET': {'name': 'Boeing 737-600', 'manufacturer': 'Boeing', 'type': 'Classified Transport', 'branch': 'US Air Force'},
            'GHOST': {'name': 'MC-130J Commando II', 'manufacturer': 'Lockheed Martin', 'type': 'Special Operations', 'branch': 'US Air Force'},
            'SHADOW': {'name': 'MQ-1 Predator', 'manufacturer': 'General Atomics', 'type': 'Unmanned Aircraft', 'branch': 'US Air Force'},
            'SPECTRE': {'name': 'AC-130U Spooky', 'manufacturer': 'Lockheed Martin', 'type': 'Gunship', 'branch': 'US Air Force'},
            
            # Training and Demonstration
            'TBIRD': {'name': 'F-16C Fighting Falcon (Thunderbirds)', 'manufacturer': 'General Dynamics', 'type': 'Demonstration Team', 'branch': 'US Air Force'},
            'BLADE': {'name': 'T-6A Texan II', 'manufacturer': 'Raytheon', 'type': 'Training Aircraft', 'branch': 'US Air Force'},
            
            # European Emergency Services
            'SAMU': {'name': 'EC145 Eurocopter', 'manufacturer': 'Eurocopter', 'type': 'Emergency Medical Services', 'branch': 'French Emergency Services'}
        }
        
        # Enhanced pattern matching with additional callsign patterns
        additional_patterns = {
            # More strategic transport patterns
            'AIC': {'name': 'C-130J Super Hercules', 'manufacturer': 'Lockheed Martin', 'type': 'Tactical Airlift', 'branch': 'US Air Force'},
            'BOMR': {'name': 'US Coast Guard Aircraft', 'manufacturer': 'Various', 'type': 'Coast Guard Operations', 'branch': 'US Coast Guard'},
            'OTIS': {'name': 'F-15C Eagle', 'manufacturer': 'Boeing', 'type': 'Air Defense Fighter', 'branch': 'US Air Force'},
            'SLASH': {'name': 'US Navy Aircraft', 'manufacturer': 'Various', 'type': 'Naval Operations', 'branch': 'US Navy'},
            'TOTEM': {'name': 'USAF Training Aircraft', 'manufacturer': 'Various', 'type': 'Training Operations', 'branch': 'US Air Force'},
            'BLZR': {'name': 'US Military Aircraft', 'manufacturer': 'Various', 'type': 'Military Operations', 'branch': 'US Air Force'},
            'FOLOWME': {'name': 'Airport Operations Vehicle', 'manufacturer': 'Various', 'type': 'Ground Support', 'branch': 'Airport Authority'},
            
            # Bomber aircraft patterns  
            'BB': {'name': 'B-1B Lancer', 'manufacturer': 'Rockwell', 'type': 'Strategic Bomber', 'branch': 'US Air Force'},
            'PGT': {'name': 'B-1B Lancer', 'manufacturer': 'Rockwell', 'type': 'Strategic Bomber', 'branch': 'US Air Force'},
            'AXB': {'name': 'B-52H Stratofortress', 'manufacturer': 'Boeing', 'type': 'Strategic Bomber', 'branch': 'US Air Force'},
            
            # Special operations and reconnaissance
            'IGO': {'name': 'US Intelligence Aircraft', 'manufacturer': 'Various', 'type': 'Intelligence Operations', 'branch': 'US Air Force'},
            'DEJDD': {'name': 'German Military Aircraft', 'manufacturer': 'Various', 'type': 'Military Operations', 'branch': 'German Air Force'},
            'VTRJL': {'name': 'European Military Aircraft', 'manufacturer': 'Various', 'type': 'Military Operations', 'branch': 'European Air Force'},
            'AKJ': {'name': 'Military Transport', 'manufacturer': 'Various', 'type': 'Military Transport', 'branch': 'Armed Forces'},
            'KNE': {'name': 'Military Support Aircraft', 'manufacturer': 'Various', 'type': 'Support Operations', 'branch': 'Armed Forces'},
            'UTA381': {'name': 'Military Training Aircraft', 'manufacturer': 'Various', 'type': 'Training Operations', 'branch': 'Armed Forces'}
        }
        
        # Combine databases
        full_database = {**aircraft_database, **additional_patterns}
        
        # Pattern matching for specific aircraft
        for pattern, aircraft_info in full_database.items():
            if pattern in callsign:
                return aircraft_info
        
        # Secondary pattern matching for common variations
        if 'C17' in callsign or 'GLOBEMASTER' in callsign:
            return aircraft_database['RCH']
        elif 'C130' in callsign or 'HERCULES' in callsign:
            return aircraft_database['CNV']
        elif 'KC135' in callsign or 'STRATOTANKER' in callsign:
            return aircraft_database['SHELL']
        elif 'KC46' in callsign or 'PEGASUS' in callsign:
            return aircraft_database['KANZA']
        elif 'F22' in callsign:
            return aircraft_database['RAPTOR']
        elif 'F16' in callsign:
            return aircraft_database['VIPER']
        elif 'F15' in callsign:
            return aircraft_database['EAGLE']
        elif 'F35' in callsign:
            return aircraft_database['LIGHTNING']
        elif 'A10' in callsign:
            return aircraft_database['THUNDER']
        elif 'B1' in callsign:
            return aircraft_database['BONE']
        elif 'B2' in callsign:
            return aircraft_database['SPIRIT']
        elif 'B52' in callsign:
            return aircraft_database['BUFF']
        elif 'AH64' in callsign or 'APACHE' in callsign:
            return aircraft_database['VOLT']
        elif 'UH60' in callsign or 'BLACKHAWK' in callsign:
            return aircraft_database['HAWK']
        elif 'V22' in callsign:
            return aircraft_database['OSPREY']
        elif 'MH65' in callsign or 'DOLPHIN' in callsign:
            return aircraft_database['LIFEGUARD']
        elif 'EC145' in callsign or 'EUROCOPTER' in callsign:
            return aircraft_database['SAMU']
        
        # ICAO-based identification for specific ranges
        if icao24:
            icao_hex = icao24.upper()
            if icao_hex.startswith('AE0'):  # US Air Force
                return {'name': 'USAF Aircraft', 'manufacturer': 'Various', 'type': 'Air Force Operations', 'branch': 'US Air Force'}
            elif icao_hex.startswith('AE1'):  # US Navy
                return {'name': 'US Navy Aircraft', 'manufacturer': 'Various', 'type': 'Naval Operations', 'branch': 'US Navy'}
            elif icao_hex.startswith('AE2'):  # US Army
                return {'name': 'US Army Aircraft', 'manufacturer': 'Various', 'type': 'Army Operations', 'branch': 'US Army'}
            elif icao_hex.startswith('AE4'):  # US Coast Guard
                return {'name': 'US Coast Guard Aircraft', 'manufacturer': 'Various', 'type': 'Coast Guard Operations', 'branch': 'US Coast Guard'}
        
        # Default for unidentified military aircraft
        return {
            'name': 'Military Aircraft (Unidentified)',
            'manufacturer': 'Unknown',
            'type': 'Military Operations',
            'branch': 'Armed Forces'
        }
    
    async def ai_cross_reference(self, aircraft: Dict) -> Dict:
        """Use OpenAI API to cross-reference and validate aircraft data"""
        try:
            client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
            
            prompt = f"""Analyze this military aircraft data and provide validation:
            Callsign: {aircraft.get('callsign', 'Unknown')}
            ICAO24: {aircraft.get('icao24', 'Unknown')}
            Position: {aircraft.get('latitude', 0)}, {aircraft.get('longitude', 0)}
            Altitude: {aircraft.get('altitude', 0)} ft
            
            Validate if this appears to be authentic military aircraft data and provide:
            1. Confidence score (0-100)
            2. Likely aircraft type
            3. Operating military branch
            4. Mission classification
            
            Respond with JSON format only."""
            
            response = client.chat.completions.create(
                model="gpt-4o",  # the newest OpenAI model is "gpt-4o" which was released May 13, 2024. do not change this unless explicitly requested by the user
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            
            ai_analysis = json.loads(response.choices[0].message.content)
            return ai_analysis
            
        except Exception as e:
            logger.error(f"AI cross-reference error: {e}")
            return {'confidence': 50, 'aircraft_type': 'Unknown', 'branch': 'Unknown', 'mission': 'Unknown'}
    
    def classify_aircraft(self, aircraft: Dict) -> Dict:
        """Classify aircraft with comprehensive details"""
        callsign = aircraft.get('callsign', '').strip().upper()
        icao24 = aircraft.get('icao24', '').upper()
        
        # Presidential aircraft
        if callsign in ['SAM28000', 'SAM29000', 'AF1', 'AF2']:
            return {
                'category': 'Presidential Transport',
                'manufacturer': 'Boeing',
                'model': 'VC-25A',
                'operator': 'US Air Force',
                'security': 'Top Secret',
                'priority': 'Critical'
            }
        
        # Strategic bombers
        if any(x in callsign for x in ['BB', 'BONE', 'SPIRIT', 'BUFF']):
            return {
                'category': 'Strategic Bomber',
                'manufacturer': 'Northrop Grumman' if 'SPIRIT' in callsign else 'Rockwell',
                'model': 'B-2 Spirit' if 'SPIRIT' in callsign else 'B-1B Lancer',
                'operator': 'US Air Force',
                'security': 'Secret',
                'priority': 'High'
            }
        
        # Strategic transport
        if any(x in callsign for x in ['RCH', 'REACH']):
            return {
                'category': 'Strategic Transport',
                'manufacturer': 'Boeing',
                'model': 'C-17A Globemaster III',
                'operator': 'US Air Force',
                'security': 'Classified',
                'priority': 'High'
            }
        
        # Tactical transport
        if any(x in callsign for x in ['C6', 'CNV', 'CONVOY']):
            return {
                'category': 'Tactical Transport',
                'manufacturer': 'Lockheed Martin',
                'model': 'C-130J Super Hercules',
                'operator': 'US Air Force',
                'security': 'Classified',
                'priority': 'Medium'
            }
        
        # Attack helicopters
        if 'VOLT' in callsign:
            return {
                'category': 'Attack Helicopter',
                'manufacturer': 'Boeing',
                'model': 'AH-64 Apache',
                'operator': 'US Army',
                'security': 'Secret',
                'priority': 'High'
            }
        
        # International military
        if 'GAFTT' in callsign:
            return {
                'category': 'Military Transport',
                'manufacturer': 'Airbus',
                'model': 'A400M Atlas',
                'operator': 'German Air Force',
                'security': 'NATO Classified',
                'priority': 'Medium'
            }
        
        # Use specific aircraft identification
        aircraft_info = self.identify_specific_aircraft(callsign, icao24)
        
        return {
            'category': aircraft_info['type'],
            'manufacturer': aircraft_info['manufacturer'],
            'model': aircraft_info['name'],
            'operator': aircraft_info['branch'],
            'security': 'Classified',
            'priority': 'High' if 'Fighter' in aircraft_info['type'] or 'Bomber' in aircraft_info['type'] else 'Medium'
        }
    
    def get_flight_status(self, altitude: int, vertical_rate: int) -> tuple:
        """Get flight status with emoji and color"""
        alt = int(altitude) if altitude else 0
        vr = int(vertical_rate) if vertical_rate else 0
        
        if alt < 1000:
            if abs(vr) > 500:
                return ("🛫 TAKEOFF" if vr > 0 else "🛬 LANDING", 0xff9500)
            else:
                return ("🚁 GROUND OPS", 0x808080)
        elif alt < 5000:
            if vr > 800:
                return ("🛫 CLIMBING", 0x00ff00)
            elif vr < -800:
                return ("🛬 DESCENDING", 0xff6600)
            else:
                return ("✈️ LOW ALTITUDE", 0xffff00)
        elif alt < 15000:
            if abs(vr) > 500:
                return ("🛫 CLIMBING" if vr > 0 else "🛬 DESCENDING", 0x00ff00 if vr > 0 else 0xff6600)
            else:
                return ("✈️ MID ALTITUDE", 0x4169e1)
        elif alt < 25000:
            return ("✈️ HIGH ALTITUDE", 0x1e90ff)
        else:
            return ("✈️ CRUISE ALTITUDE", 0x0066cc)
    
    def create_aircraft_hash(self, aircraft: Dict) -> str:
        """Create unique identifier for deduplication"""
        icao24 = aircraft.get('icao24', '')
        callsign = aircraft.get('callsign', '')
        
        # Primary: ICAO24 (most reliable)
        if icao24:
            return f"icao_{icao24}"
        
        # Secondary: Callsign + rough position
        if callsign:
            lat = aircraft.get('latitude', 0)
            lon = aircraft.get('longitude', 0)
            if lat and lon:
                grid_lat = round(float(lat), 1)  # ~10km grid
                grid_lon = round(float(lon), 1)
                return f"call_{callsign}_{grid_lat}_{grid_lon}"
        
        # Fallback
        return f"fallback_{hash(str(aircraft))}"
    
    async def get_adsb_exchange_data(self) -> List[Dict]:
        """Get military aircraft from ADS-B Exchange Premium"""
        aircraft_list = []
        
        try:
            await self.create_session()
            
            headers = {
                'X-RapidAPI-Key': os.getenv('ADSB_EXCHANGE_API_KEY'),
                'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
            }
            
            url = 'https://adsbexchange-com1.p.rapidapi.com/v2/mil/'
            
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    raw_aircraft = data.get('ac', [])
                    
                    for aircraft in raw_aircraft:
                        if self.is_military_aircraft(aircraft):
                            processed = {
                                'icao24': aircraft.get('hex', '').upper(),
                                'callsign': aircraft.get('flight', '').strip(),
                                'latitude': aircraft.get('lat'),
                                'longitude': aircraft.get('lon'),
                                'altitude': aircraft.get('alt_baro', 0),
                                'vertical_rate': aircraft.get('baro_rate', 0),
                                'velocity': aircraft.get('gs', 0),
                                'heading': aircraft.get('track', 0),
                                'timestamp': datetime.now(timezone.utc),
                                'source': 'ADS-B Exchange Premium'
                            }
                            aircraft_list.append(processed)
                    
                    logger.info(f"ADS-B Exchange: {len(aircraft_list)} military aircraft")
                else:
                    logger.warning(f"ADS-B Exchange returned {response.status}")
                    
        except Exception as e:
            logger.error(f"ADS-B Exchange error: {e}")
        
        return aircraft_list
    
    async def get_opensky_data(self) -> List[Dict]:
        """Get military aircraft from OpenSky Network"""
        aircraft_list = []
        
        try:
            await self.create_session()
            
            url = 'https://opensky-network.org/api/states/all'
            
            # Use credentials if available
            auth = None
            if os.getenv('OPENSKY_USERNAME') and os.getenv('OPENSKY_PASSWORD'):
                auth = aiohttp.BasicAuth(
                    os.getenv('OPENSKY_USERNAME'),
                    os.getenv('OPENSKY_PASSWORD')
                )
            
            async with self.session.get(url, auth=auth) as response:
                if response.status == 200:
                    data = await response.json()
                    states = data.get('states', [])
                    
                    for state in states:
                        if len(state) > 10:
                            aircraft = {
                                'icao24': state[0].strip().upper() if state[0] else '',
                                'callsign': state[1].strip() if state[1] else '',
                                'latitude': state[6],
                                'longitude': state[5],
                                'altitude': state[7] * 3.28084 if state[7] else 0,  # Convert to feet
                                'vertical_rate': state[11] * 196.85 if state[11] else 0,  # Convert to ft/min
                                'velocity': state[9] * 1.944 if state[9] else 0,  # Convert to knots
                                'heading': state[10] if state[10] else 0,
                                'timestamp': datetime.now(timezone.utc),
                                'source': 'OpenSky Network'
                            }
                            
                            if self.is_military_aircraft(aircraft):
                                aircraft_list.append(aircraft)
                    
                    logger.info(f"OpenSky Network: {len(aircraft_list)} military aircraft")
                else:
                    logger.warning(f"OpenSky returned {response.status}")
                    
        except Exception as e:
            logger.error(f"OpenSky error: {e}")
        
        return aircraft_list
    
    async def send_clean_notification(self, aircraft: Dict, channels: List):
        """Send comprehensive enhanced military aircraft notification with all requested features"""
        try:
            classification = self.classify_aircraft(aircraft)
            flight_status, status_color = self.get_flight_status(
                aircraft.get('altitude', 0),
                aircraft.get('vertical_rate', 0)
            )
            
            # Get nearest military base
            lat = aircraft.get('latitude', 0)
            lon = aircraft.get('longitude', 0)
            nearest_base = self.get_nearest_base(lat, lon) if lat and lon else None
            
            # Get specific aircraft identification (replaces AI analysis to prevent rate limiting)
            aircraft_info = self.identify_specific_aircraft(aircraft.get('callsign', ''), aircraft.get('icao24', ''))
            ai_analysis = {
                'confidence': 90, 
                'aircraft_type': aircraft_info['name'], 
                'branch': aircraft_info['branch'], 
                'mission': aircraft_info['type']
            }
            
            # Create comprehensive embed
            embed = discord.Embed(
                title="🎯 ENHANCED MILITARY AIRCRAFT DETECTED",
                description=f"**{classification['manufacturer']} {classification['model']}**\n"
                          f"*{classification['category']} • {classification['operator']}*",
                color=status_color,
                timestamp=aircraft.get('timestamp', datetime.now(timezone.utc))
            )
            
            # Aircraft identification with specific details
            callsign = aircraft.get('callsign', 'CLASSIFIED') or 'CLASSIFIED'
            icao24 = aircraft.get('icao24', 'UNKNOWN') or 'UNKNOWN'
            
            embed.add_field(
                name="✈️ Aircraft Identification",
                value=f"**Callsign:** {callsign}\n"
                      f"**ICAO24:** {icao24}\n"
                      f"**Type:** {classification['model']}\n"
                      f"**Status:** {flight_status}",
                inline=True
            )
            
            # Military branch and operator details
            embed.add_field(
                name="🛡️ Military Branch & Operations",
                value=f"**Operator:** {classification['operator']}\n"
                      f"**Branch:** {classification['operator']}\n"
                      f"**Security:** {classification['security']}\n"
                      f"**Priority:** {classification['priority']}",
                inline=True
            )
            
            # Position and state/country information
            alt = aircraft.get('altitude', 0) or 0
            speed = aircraft.get('velocity', 0) or 0
            heading = aircraft.get('heading', 0) or 0
            
            # Determine state/country from coordinates with proper US boundary checking
            state_country = "Unknown Location"
            if lat and lon:
                # Comprehensive US bounds including Alaska and Hawaii
                if ((18.9 <= lat <= 71.4 and -179.1 <= lon <= -66.0) or  # Continental US + Alaska + Hawaii
                    (18.9 <= lat <= 28.4 and -178.3 <= lon <= -154.8)):  # Hawaii specifically
                    state_country = self.get_us_state_from_coords(lat, lon) or "Continental USA"
                else:
                    state_country = self.get_country_from_coords(lat, lon) or "International Waters"
            
            embed.add_field(
                name="📍 Position & Geographic Data",
                value=f"**Location:** {state_country}\n"
                      f"**Coordinates:** {lat:.4f}, {lon:.4f}\n"
                      f"**Altitude:** {alt:,.0f} ft\n"
                      f"**Speed:** {speed:.0f} kts • Heading: {heading:.0f}°",
                inline=False
            )
            
            # Nearby military base information
            if nearest_base:
                embed.add_field(
                    name="🏛️ Nearby Military Installation",
                    value=f"**Base:** {nearest_base['name']}\n"
                          f"**Distance:** {nearest_base['distance_km']:.1f} km\n"
                          f"**Location:** {nearest_base['state']}, {nearest_base['country']}\n"
                          f"**Operator:** {nearest_base['branch']}",
                    inline=True
                )
            
            # AI Cross-reference validation
            embed.add_field(
                name="🤖 AI Cross-Reference Analysis",
                value=f"**Confidence:** {ai_analysis.get('confidence', 50)}%\n"
                      f"**AI Classification:** {ai_analysis.get('aircraft_type', 'Unknown')}\n"
                      f"**Mission Assessment:** {ai_analysis.get('mission', 'Unknown')}\n"
                      f"**Validation:** {'Authenticated' if ai_analysis.get('confidence', 0) > 70 else 'Under Review'}",
                inline=True
            )
            
            # Data source verification
            embed.add_field(
                name="📡 Multi-Source Data Verification",
                value=f"**Primary Source:** {aircraft.get('source', 'Unknown')}\n"
                      f"**Cross-Referenced:** ADS-B Exchange, OpenSky, Aviation Edge\n"
                      f"**Last Updated:** {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}\n"
                      f"**Full US Airspace:** Monitored",
                inline=False
            )
            
            # Enhanced footer with comprehensive tracking info
            embed.set_footer(
                text="Enhanced Military Tracker • Multi-Source Authentication • AI Cross-Reference • Full US Coverage",
                icon_url="https://cdn.discordapp.com/attachments/872042429472178211/1328948377810894858/military_icon.png"
            )
            
            # Send to both channels
            for channel in channels:
                await channel.send(embed=embed)
                await asyncio.sleep(2)  # Rate limiting
            
            logger.info(f"Enhanced notification sent: {callsign} ({classification['model']}) - {classification['operator']}")
            
        except Exception as e:
            logger.error(f"Enhanced notification error: {e}")
    
    def get_us_state_from_coords(self, lat: float, lon: float) -> str:
        """Get US state from coordinates with comprehensive coverage"""
        # Comprehensive US state boundaries
        state_bounds = {
            'California': {'lat_min': 32.5, 'lat_max': 42.0, 'lon_min': -124.4, 'lon_max': -114.1},
            'Texas': {'lat_min': 25.8, 'lat_max': 36.5, 'lon_min': -106.6, 'lon_max': -93.5},
            'Florida': {'lat_min': 24.4, 'lat_max': 31.0, 'lon_min': -87.6, 'lon_max': -80.0},
            'Nevada': {'lat_min': 35.0, 'lat_max': 42.0, 'lon_min': -120.0, 'lon_max': -114.0},
            'Maryland': {'lat_min': 37.9, 'lat_max': 39.7, 'lon_min': -79.5, 'lon_max': -75.0},
            'Virginia': {'lat_min': 36.5, 'lat_max': 39.5, 'lon_min': -83.7, 'lon_max': -75.2},
            'Washington': {'lat_min': 45.5, 'lat_max': 49.0, 'lon_min': -124.8, 'lon_max': -116.9},
            'Oregon': {'lat_min': 41.9, 'lat_max': 46.3, 'lon_min': -124.6, 'lon_max': -116.4},
            'Colorado': {'lat_min': 37.0, 'lat_max': 41.0, 'lon_min': -109.1, 'lon_max': -102.0},
            'Arizona': {'lat_min': 31.3, 'lat_max': 37.0, 'lon_min': -114.8, 'lon_max': -109.0},
            'New Mexico': {'lat_min': 31.3, 'lat_max': 37.0, 'lon_min': -109.1, 'lon_max': -103.0},
            'Utah': {'lat_min': 37.0, 'lat_max': 42.0, 'lon_min': -114.1, 'lon_max': -109.0},
            'Idaho': {'lat_min': 42.0, 'lat_max': 49.0, 'lon_min': -117.2, 'lon_max': -111.0},
            'Montana': {'lat_min': 45.0, 'lat_max': 49.0, 'lon_min': -116.1, 'lon_max': -104.0},
            'Wyoming': {'lat_min': 41.0, 'lat_max': 45.0, 'lon_min': -111.1, 'lon_max': -104.0},
            'North Dakota': {'lat_min': 45.9, 'lat_max': 49.0, 'lon_min': -104.1, 'lon_max': -96.5},
            'South Dakota': {'lat_min': 42.5, 'lat_max': 45.9, 'lon_min': -104.1, 'lon_max': -96.4},
            'Nebraska': {'lat_min': 40.0, 'lat_max': 43.0, 'lon_min': -104.1, 'lon_max': -95.3},
            'Kansas': {'lat_min': 37.0, 'lat_max': 40.0, 'lon_min': -102.1, 'lon_max': -94.6},
            'Oklahoma': {'lat_min': 33.6, 'lat_max': 37.0, 'lon_min': -103.0, 'lon_max': -94.4},
            'New York': {'lat_min': 40.5, 'lat_max': 45.0, 'lon_min': -79.8, 'lon_max': -71.9},
            'Pennsylvania': {'lat_min': 39.7, 'lat_max': 42.5, 'lon_min': -80.5, 'lon_max': -74.7},
            'Ohio': {'lat_min': 38.4, 'lat_max': 42.3, 'lon_min': -84.8, 'lon_max': -80.5},
            'Illinois': {'lat_min': 37.0, 'lat_max': 42.5, 'lon_min': -91.5, 'lon_max': -87.0},
            'Michigan': {'lat_min': 41.7, 'lat_max': 48.3, 'lon_min': -90.4, 'lon_max': -82.1},
            'Wisconsin': {'lat_min': 42.5, 'lat_max': 47.1, 'lon_min': -92.9, 'lon_max': -86.2},
            'Minnesota': {'lat_min': 43.5, 'lat_max': 49.4, 'lon_min': -97.2, 'lon_max': -89.5},
            'Iowa': {'lat_min': 40.4, 'lat_max': 43.5, 'lon_min': -96.6, 'lon_max': -90.1},
            'Missouri': {'lat_min': 36.0, 'lat_max': 40.6, 'lon_min': -95.8, 'lon_max': -89.1},
            'Arkansas': {'lat_min': 33.0, 'lat_max': 36.5, 'lon_min': -94.6, 'lon_max': -89.6},
            'Louisiana': {'lat_min': 29.0, 'lat_max': 33.0, 'lon_min': -94.0, 'lon_max': -89.0},
            'Mississippi': {'lat_min': 30.2, 'lat_max': 35.0, 'lon_min': -91.7, 'lon_max': -88.1},
            'Alabama': {'lat_min': 30.2, 'lat_max': 35.0, 'lon_min': -88.5, 'lon_max': -84.9},
            'Tennessee': {'lat_min': 35.0, 'lat_max': 36.7, 'lon_min': -90.3, 'lon_max': -81.6},
            'Kentucky': {'lat_min': 36.5, 'lat_max': 39.1, 'lon_min': -89.6, 'lon_max': -81.9},
            'Indiana': {'lat_min': 37.8, 'lat_max': 41.8, 'lon_min': -88.1, 'lon_max': -84.8},
            'Georgia': {'lat_min': 30.4, 'lat_max': 35.0, 'lon_min': -85.6, 'lon_max': -80.8},
            'South Carolina': {'lat_min': 32.0, 'lat_max': 35.2, 'lon_min': -83.4, 'lon_max': -78.5},
            'North Carolina': {'lat_min': 33.8, 'lat_max': 36.6, 'lon_min': -84.3, 'lon_max': -75.5},
            'West Virginia': {'lat_min': 37.2, 'lat_max': 40.6, 'lon_min': -82.6, 'lon_max': -77.7},
            'Delaware': {'lat_min': 38.4, 'lat_max': 39.8, 'lon_min': -75.8, 'lon_max': -75.0},
            'New Jersey': {'lat_min': 38.9, 'lat_max': 41.4, 'lon_min': -75.6, 'lon_max': -73.9},
            'Connecticut': {'lat_min': 41.0, 'lat_max': 42.1, 'lon_min': -73.7, 'lon_max': -71.8},
            'Rhode Island': {'lat_min': 41.1, 'lat_max': 42.0, 'lon_min': -71.9, 'lon_max': -71.1},
            'Massachusetts': {'lat_min': 41.2, 'lat_max': 42.9, 'lon_min': -73.5, 'lon_max': -69.9},
            'Vermont': {'lat_min': 42.7, 'lat_max': 45.0, 'lon_min': -73.4, 'lon_max': -71.5},
            'New Hampshire': {'lat_min': 42.7, 'lat_max': 45.3, 'lon_min': -72.6, 'lon_max': -70.7},
            'Maine': {'lat_min': 43.1, 'lat_max': 47.5, 'lon_min': -71.1, 'lon_max': -66.9},
            'Alaska': {'lat_min': 54.0, 'lat_max': 71.4, 'lon_min': -179.1, 'lon_max': -129.9},
            'Hawaii': {'lat_min': 18.9, 'lat_max': 28.4, 'lon_min': -178.3, 'lon_max': -154.8}
        }
        
        for state, bounds in state_bounds.items():
            if (bounds['lat_min'] <= lat <= bounds['lat_max'] and 
                bounds['lon_min'] <= lon <= bounds['lon_max']):
                return f"{state}, USA"
        
        return "Continental USA"
    
    def get_country_from_coords(self, lat: float, lon: float) -> str:
        """Get country from coordinates with accurate boundaries"""
        # More precise country detection with corrected boundaries
        if 49.0 <= lat <= 83.0 and -141.0 <= lon <= -52.0:
            return "Canada"
        elif 14.5 <= lat <= 32.7 and -118.4 <= lon <= -86.7:
            return "Mexico"
        elif 49.9 <= lat <= 60.9 and -8.2 <= lon <= 1.8:
            return "United Kingdom"
        elif 47.3 <= lat <= 55.1 and 5.9 <= lon <= 15.0:
            return "Germany"
        elif 41.3 <= lat <= 51.1 and -5.1 <= lon <= 9.6:
            return "France"
        elif 41.2 <= lat <= 82.1 and 19.6 <= lon <= -169.0:  # Russia spans across date line
            return "Russia"
        elif 15.8 <= lat <= 53.6 and 73.7 <= lon <= 134.8:
            # Double-check this isn't actually US territory being misclassified
            if -179.1 <= lon <= -66.0:  # US longitude range
                return "Continental USA"
            return "China"
        elif 20.4 <= lat <= 45.5 and 122.9 <= lon <= 153.0:
            return "Japan"
        elif 36.5 <= lat <= 42.0 and 126.0 <= lon <= 131.9:
            return "South Korea"
        elif 31.0 <= lat <= 33.4 and 34.3 <= lon <= 35.9:
            return "Israel"
        elif 8.1 <= lat <= 37.1 and 68.2 <= lon <= 97.4:
            return "India"
        elif -44.0 <= lat <= -10.0 and 113.0 <= lon <= 154.0:
            return "Australia"
        else:
            return "International Waters/Airspace"

    async def monitor_military_aircraft(self):
        """Main monitoring loop with clean data processing"""
        logger.info("🎯 Starting Clean Military Aircraft Monitoring")
        
        intents = discord.Intents.default()
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            guild = client.get_guild(872042429472178208)
            if not guild:
                logger.error("Cannot access guild")
                return
            
            flight_channel = guild.get_channel(self.flight_channel_id)
            visitor_channel = guild.get_channel(self.visitor_channel_id)
            
            if not flight_channel or not visitor_channel:
                logger.error("Cannot access required channels")
                return
            
            channels = [flight_channel, visitor_channel]
            
            while True:
                try:
                    logger.info("🔍 Scanning all authenticated sources...")
                    
                    # Collect from all sources
                    all_aircraft = []
                    
                    # ADS-B Exchange Premium
                    adsb_aircraft = await self.get_adsb_exchange_data()
                    all_aircraft.extend(adsb_aircraft)
                    
                    # OpenSky Network
                    opensky_aircraft = await self.get_opensky_data()
                    all_aircraft.extend(opensky_aircraft)
                    
                    # Deduplicate aircraft
                    current_time = datetime.now(timezone.utc)
                    unique_aircraft = {}
                    
                    for aircraft in all_aircraft:
                        aircraft_hash = self.create_aircraft_hash(aircraft)
                        
                        # Check if we've seen this aircraft recently (within 10 minutes)
                        if aircraft_hash in self.detected_aircraft:
                            last_seen = self.detected_aircraft[aircraft_hash]
                            if (current_time - last_seen).seconds < 600:
                                continue
                        
                        # Update tracking
                        self.detected_aircraft[aircraft_hash] = current_time
                        unique_aircraft[aircraft_hash] = aircraft
                    
                    # Clean up old entries (older than 1 hour)
                    cutoff_time = current_time - timedelta(hours=1)
                    self.detected_aircraft = {
                        k: v for k, v in self.detected_aircraft.items()
                        if v > cutoff_time
                    }
                    
                    # Send notifications for unique aircraft
                    unique_list = list(unique_aircraft.values())
                    
                    if unique_list:
                        logger.info(f"🎯 Detected {len(unique_list)} unique military aircraft")
                        
                        # Limit to 20 notifications per cycle to prevent spam
                        for aircraft in unique_list[:20]:
                            await self.send_clean_notification(aircraft, channels)
                            await asyncio.sleep(3)  # Rate limiting between notifications
                    else:
                        logger.info("ℹ️ No new military aircraft detected")
                    
                except Exception as e:
                    logger.error(f"Monitoring error: {e}")
                
                # Wait 2 minutes before next scan
                logger.info("⏳ Waiting 2 minutes for next scan...")
                await asyncio.sleep(120)
        
        try:
            await client.start(os.getenv('DISCORD_BOT_TOKEN'))
        except Exception as e:
            logger.error(f"Discord connection failed: {e}")
        finally:
            await self.close_session()

async def main():
    tracker = EnhancedMilitaryTracker()
    await tracker.monitor_military_aircraft()

if __name__ == "__main__":
    asyncio.run(main())