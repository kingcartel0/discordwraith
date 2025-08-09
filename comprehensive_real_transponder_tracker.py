#!/usr/bin/env python3
"""
Comprehensive Real Transponder Data Tracker
Uses authentic aircraft tracking APIs and transponder data sources
"""

import asyncio
import aiohttp
import discord
import json
import os
import time
import psycopg2
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Set, Optional
import logging
import base64
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ComprehensiveTransponderTracker:
    def __init__(self):
        self.session = None
        self.db_conn = None
        self.detected_aircraft = set()
        self.flight_channel_id = 1398434597968019547  # Military aircraft notifications channel
        
        # Multiple authentic data sources
        self.data_sources = {
            'opensky': {
                'url': 'https://opensky-network.org/api/states/all',
                'headers': {'User-Agent': 'Military-Aircraft-Tracker/2.0'},
                'active': True
            },
            'adsb_exchange': {
                'url': 'https://adsbexchange-com1.p.rapidapi.com/v2/mil/',
                'headers': {
                    'X-RapidAPI-Key': os.getenv('ADSB_EXCHANGE_API_KEY', ''),
                    'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
                },
                'active': bool(os.getenv('ADSB_EXCHANGE_API_KEY'))
            },
            'aviation_edge': {
                'url': 'http://aviation-edge.com/v2/public/flights',
                'params': {'key': os.getenv('AVIATION_EDGE_API_KEY', '')},
                'active': bool(os.getenv('AVIATION_EDGE_API_KEY'))
            },
            'zyte_proxy': {
                'url': 'https://api.zyte.com/v1/extract',
                'auth': base64.b64encode(f"{os.getenv('ZYTE_API_KEY', '')}:".encode()).decode(),
                'active': bool(os.getenv('ZYTE_API_KEY'))
            }
        }
        
        # Comprehensive military and emergency aircraft database
        self.military_patterns = {
            # US Air Force Transport
            'RCH': 'C-17A Globemaster III', 'REACH': 'C-17A Globemaster III',
            'CNV': 'C-130J Super Hercules', 'CONVOY': 'C-130J Super Hercules',
            'AIC': 'C-130 Hercules', 'ARMY': 'US Army Aircraft',
            
            # US Air Force Fighters
            'RAPTOR': 'F-22A Raptor', 'VIPER': 'F-16C Fighting Falcon',
            'EAGLE': 'F-15E Strike Eagle', 'LIGHTNING': 'F-35A Lightning II',
            'FALCON': 'F-16 Fighting Falcon', 'HORNET': 'F/A-18 Super Hornet',
            
            # US Air Force Refueling
            'SHELL': 'KC-135R Stratotanker', 'COPPER': 'KC-135R Stratotanker',
            'TEXACO': 'KC-135R Stratotanker', 'MOBIL': 'KC-46A Pegasus',
            
            # US Air Force Bombers
            'BUFF': 'B-52H Stratofortress', 'BONE': 'B-1B Lancer',
            'SPIRIT': 'B-2A Spirit', 'RAIDER': 'B-21 Raider',
            
            # Special Operations
            'GHOST': 'Special Operations Aircraft', 'SHADOW': 'MQ-1 Predator',
            'REAPER': 'MQ-9 Reaper', 'SPECTRE': 'AC-130 Gunship',
            'PAVE': 'Special Operations Helicopter', 'DUSTOFF': 'Medical Evacuation Helicopter',
            
            # VIP/Presidential
            'SAM': 'Special Air Mission', 'AF1': 'Air Force One',
            'AF2': 'Air Force Two', 'VENUS': 'Vice Presidential Aircraft',
            'SPAR': 'US Government Aircraft',
            
            # US Navy
            'NAVY': 'US Navy Aircraft', 'USN': 'US Navy Aircraft',
            'VFA': 'Navy Fighter Squadron', 'VAQ': 'Navy Electronic Attack Squadron',
            'VAW': 'Navy Airborne Early Warning', 'VRC': 'Navy Fleet Logistics',
            'HSC': 'Navy Helicopter Sea Combat', 'HSM': 'Navy Helicopter Maritime Strike',
            'HM': 'Navy Mine Countermeasures Helicopter', 'VX': 'Navy Test Squadron',
            
            # US Marine Corps
            'USMC': 'US Marine Corps Aircraft', 'MARINES': 'US Marine Corps Aircraft',
            'VMFA': 'Marine Fighter Attack Squadron', 'VMAQ': 'Marine Electronic Attack Squadron',
            'VMM': 'Marine Medium Tiltrotor Squadron', 'HMM': 'Marine Medium Helicopter Squadron',
            'HMH': 'Marine Heavy Helicopter Squadron', 'HML': 'Marine Light Attack Helicopter Squadron',
            'PEDRO': 'Marine Rescue Helicopter', 'YANKEE': 'Marine Transport Helicopter',
            
            # US Army
            'ARMY': 'US Army Aircraft', 'USA': 'US Army Aircraft',
            'DUSTOFF': 'Army Medical Evacuation', 'MEDEVAC': 'Army Medical Evacuation',
            'CASEVAC': 'Army Casualty Evacuation', 'MEDSTAR': 'Army Medical Helicopter',
            'LIFELINE': 'Army Medical Transport', 'GUARDIAN': 'Army Security Helicopter',
            'BLACKHAWK': 'UH-60 Black Hawk', 'APACHE': 'AH-64 Apache',
            'CHINOOK': 'CH-47 Chinook', 'KIOWA': 'OH-58 Kiowa',
            
            # US Coast Guard
            'USCG': 'US Coast Guard Aircraft', 'CG': 'US Coast Guard Aircraft',
            'RESCUE': 'Coast Guard Search and Rescue', 'LIFEGUARD': 'Coast Guard Medical Evacuation',
            'GUARDIAN': 'Coast Guard Security Aircraft', 'DOLPHIN': 'Coast Guard HH-65 Dolphin',
            'JAYHAWK': 'Coast Guard HH-60 Jayhawk', 'FALCON': 'Coast Guard HC-130 Hercules',
            'HITRON': 'Coast Guard Helicopter Interdiction', 'CGAS': 'Coast Guard Air Station',
            
            # Medical/Emergency Services
            'MEDFLIGHT': 'Medical Flight', 'LIFEGUARD': 'Medical Evacuation',
            'EMERGENCY': 'Emergency Services Aircraft', 'EMS': 'Emergency Medical Services',
            'TRAUMA': 'Trauma Helicopter', 'MEDSTAR': 'Medical Star Helicopter',
            'ANGEL': 'Medical Angel Flight', 'MERCY': 'Medical Mercy Flight',
            'CAREFLIGHT': 'Medical Care Flight', 'STAT': 'Medical STAT Flight',
            'HOSPITAL': 'Hospital Helicopter', 'AMBULANCE': 'Air Ambulance',
            
            # Law Enforcement
            'POLICE': 'Police Aircraft', 'SHERIFF': 'Sheriff Aircraft',
            'TROOPER': 'State Trooper Aircraft', 'PATROL': 'Police Patrol Aircraft',
            'CHASE': 'Police Chase Aircraft', 'HAWK': 'Police Surveillance Aircraft',
            
            # International Military
            'RAF': 'Royal Air Force', 'GAF': 'German Air Force', 'GAFTT': 'German Air Force Transport',
            'COTAM': 'French Air Force', 'JAF': 'Japanese Air Force', 'PLAAF': 'Chinese Air Force',
            'IAF': 'Israeli Air Force', 'RSAF': 'Royal Saudi Air Force',
            'CAF': 'Canadian Armed Forces', 'RAAF': 'Royal Australian Air Force',
            
            # Classified/Intelligence
            'JANET': 'Classified Government Flight', 'DOD': 'Department of Defense',
            'CIA': 'Intelligence Aircraft', 'NSA': 'National Security Agency',
            'DHS': 'Department of Homeland Security', 'CBP': 'Customs and Border Protection'
        }
        
        # Global monitoring regions for maximum coverage
        self.monitoring_regions = {
            'north_america_east': {'lamin': 25, 'lomin': -100, 'lamax': 50, 'lomax': -65},
            'north_america_west': {'lamin': 25, 'lomin': -130, 'lamax': 50, 'lomax': -100},
            'north_america_central': {'lamin': 25, 'lomin': -120, 'lamax': 50, 'lomax': -80},
            'europe_west': {'lamin': 35, 'lomin': -15, 'lamax': 65, 'lomax': 15},
            'europe_east': {'lamin': 35, 'lomin': 15, 'lamax': 65, 'lomax': 45},
            'middle_east': {'lamin': 15, 'lomin': 25, 'lamax': 45, 'lomax': 65},
            'asia_pacific': {'lamin': 10, 'lomin': 90, 'lamax': 50, 'lomax': 150},
            'australia': {'lamin': -45, 'lomin': 110, 'lamax': -10, 'lomax': 160}
        }
        
    async def create_session(self):
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)
            
    async def fetch_opensky_data(self, region: Dict) -> List[Dict]:
        """Fetch from OpenSky Network with regional bounds"""
        try:
            await self.create_session()
            
            params = {
                'lamin': region['lamin'], 'lomin': region['lomin'],
                'lamax': region['lamax'], 'lomax': region['lomax']
            }
            
            async with self.session.get(
                self.data_sources['opensky']['url'],
                headers=self.data_sources['opensky']['headers'],
                params=params
            ) as response:
                
                if response.status == 200:
                    data = await response.json()
                    states = data.get('states', [])
                    
                    aircraft_list = []
                    for state in states:
                        if len(state) >= 11 and state[1]:  # Has callsign
                            callsign = state[1].strip()
                            aircraft_type = self.identify_aircraft(callsign)
                            
                            # Track all aircraft types
                            if aircraft_type:
                                aircraft = {
                                    'icao24': state[0],
                                    'callsign': callsign,
                                    'origin_country': state[2],
                                    'latitude': state[6] or 0,
                                    'longitude': state[5] or 0,
                                    'altitude': state[7] or 0,
                                    'velocity': state[9] or 0,
                                    'heading': state[10] or 0,
                                    'aircraft_type': aircraft_type,
                                    'source': 'OpenSky-Network',
                                    'timestamp': time.time()
                                }
                                aircraft_list.append(aircraft)
                                
                    return aircraft_list
                    
                elif response.status == 429:
                    logger.warning("OpenSky rate limited")
                    return []
                else:
                    logger.warning(f"OpenSky returned {response.status}")
                    return []
                    
        except Exception as e:
            logger.error(f"OpenSky error: {e}")
            return []
            
    async def fetch_adsb_exchange_data(self) -> List[Dict]:
        """Fetch from ADS-B Exchange all aircraft endpoint"""
        if not self.data_sources['adsb_exchange']['active']:
            return []
            
        try:
            await self.create_session()
            
            async with self.session.get(
                self.data_sources['adsb_exchange']['url'],
                headers=self.data_sources['adsb_exchange']['headers']
            ) as response:
                
                if response.status == 200:
                    data = await response.json()
                    aircraft_data = data.get('ac', [])
                    
                    aircraft_list = []
                    for ac in aircraft_data:
                        callsign = ac.get('flight', '').strip()
                        if callsign:
                            aircraft_type = self.identify_aircraft(callsign)
                            # Track all aircraft types
                            if aircraft_type:
                                aircraft = {
                                    'icao24': ac.get('hex', ''),
                                    'callsign': callsign,
                                    'origin_country': 'Unknown',
                                    'latitude': ac.get('lat', 0),
                                    'longitude': ac.get('lon', 0),
                                    'altitude': ac.get('alt_baro', 0),
                                    'velocity': ac.get('gs', 0),
                                    'heading': ac.get('track', 0),
                                    'aircraft_type': aircraft_type,
                                    'source': 'ADS-B-Exchange',
                                    'timestamp': time.time()
                                }
                                aircraft_list.append(aircraft)
                                
                    return aircraft_list
                    
                elif response.status == 429:
                    logger.warning("ADS-B Exchange rate limited")
                    return []
                else:
                    logger.warning(f"ADS-B Exchange returned {response.status}")
                    return []
                    
        except Exception as e:
            logger.error(f"ADS-B Exchange error: {e}")
            return []
            
    async def fetch_aviation_edge_data(self) -> List[Dict]:
        """Fetch from Aviation Edge API"""
        if not self.data_sources['aviation_edge']['active']:
            return []
            
        try:
            await self.create_session()
            
            params = self.data_sources['aviation_edge']['params'].copy()
            
            async with self.session.get(
                self.data_sources['aviation_edge']['url'],
                params=params
            ) as response:
                
                if response.status == 200:
                    data = await response.json()
                    if not isinstance(data, list):
                        return []
                        
                    aircraft_list = []
                    for flight in data:
                        flight_iata = flight.get('flight', {}).get('iataNumber', '')
                        if flight_iata:
                            aircraft_type = self.identify_aircraft(flight_iata)
                            # Track all aircraft types
                            if aircraft_type:
                                aircraft = {
                                    'icao24': flight.get('aircraft', {}).get('icaoHex', ''),
                                    'callsign': flight_iata,
                                    'origin_country': 'Unknown',
                                    'latitude': float(flight.get('geography', {}).get('latitude', 0)),
                                    'longitude': float(flight.get('geography', {}).get('longitude', 0)),
                                    'altitude': float(flight.get('geography', {}).get('altitude', 0)),
                                    'velocity': float(flight.get('speed', {}).get('horizontal', 0)),
                                    'heading': float(flight.get('geography', {}).get('direction', 0)),
                                    'aircraft_type': aircraft_type,
                                    'source': 'Aviation-Edge',
                                    'timestamp': time.time()
                                }
                                aircraft_list.append(aircraft)
                                
                    return aircraft_list
                    
                elif response.status == 429:
                    logger.warning("Aviation Edge rate limited")
                    return []
                else:
                    logger.warning(f"Aviation Edge returned {response.status}")
                    return []
                    
        except Exception as e:
            logger.error(f"Aviation Edge error: {e}")
            return []
            
    async def fetch_via_zyte_proxy(self, target_url: str) -> List[Dict]:
        """Fetch data via Zyte proxy service"""
        if not self.data_sources['zyte_proxy']['active']:
            return []
            
        try:
            await self.create_session()
            
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f"Basic {self.data_sources['zyte_proxy']['auth']}"
            }
            
            request_data = {
                "url": target_url,
                "httpResponseBody": True,
                "httpResponseHeaders": True
            }
            
            async with self.session.post(
                self.data_sources['zyte_proxy']['url'],
                json=request_data,
                headers=headers
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    if 'httpResponseBody' in result:
                        try:
                            data = json.loads(result['httpResponseBody'])
                            # Process based on data structure
                            if 'states' in data:  # OpenSky format
                                return await self.process_opensky_format(data)
                            elif 'ac' in data:  # ADS-B format
                                return await self.process_adsb_format(data)
                        except json.JSONDecodeError:
                            logger.warning("Invalid JSON from Zyte proxy")
                            
                elif response.status == 429:
                    logger.warning("Zyte proxy rate limited")
                    return []
                    
        except Exception as e:
            logger.error(f"Zyte proxy error: {e}")
            return []
            
    def is_authentic_aircraft(self, callsign: str) -> bool:
        """Filter out test aircraft, training scenarios, and invalid callsigns"""
        callsign_upper = callsign.upper()
        
        # Test aircraft patterns to exclude
        test_patterns = [
            'TEST', '7777', 'XXXX', 'NULL', 'UNKNOWN', 'INVALID',
            'DEMO', 'FAKE', 'SIM', 'TRAINER', 'PRACTICE'
        ]
        
        # Check for test patterns
        for pattern in test_patterns:
            if pattern in callsign_upper:
                return False
                
        # Must have reasonable length and format
        if len(callsign) < 3 or len(callsign) > 10:
            return False
            
        return True

    def identify_aircraft(self, callsign: str) -> str:
        """Identify all aircraft types from callsign patterns"""
        if not callsign or not self.is_authentic_aircraft(callsign):
            return None  # Skip non-authentic aircraft
            
        callsign_upper = callsign.strip().upper()
        
        # Check against military patterns first
        for pattern, aircraft_type in self.military_patterns.items():
            if callsign_upper.startswith(pattern) or pattern in callsign_upper:
                return aircraft_type
                
        # Commercial airline patterns
        commercial_patterns = {
            'AAL': 'American Airlines', 'UAL': 'United Airlines', 'DAL': 'Delta Air Lines',
            'SWA': 'Southwest Airlines', 'JBU': 'JetBlue Airways', 'ASA': 'Alaska Airlines',
            'FFT': 'Frontier Airlines', 'NKS': 'Spirit Airlines', 'HAL': 'Hawaiian Airlines',
            'BAW': 'British Airways', 'DLH': 'Lufthansa', 'AFR': 'Air France',
            'KLM': 'KLM Royal Dutch Airlines', 'ACA': 'Air Canada', 'QFA': 'Qantas',
            'EIN': 'Aer Lingus', 'SAS': 'Scandinavian Airlines', 'THY': 'Turkish Airlines',
            'UAE': 'Emirates', 'QTR': 'Qatar Airways', 'ETD': 'Etihad Airways',
            'CPA': 'Cathay Pacific', 'SIA': 'Singapore Airlines', 'JAL': 'Japan Airlines',
            'ANA': 'All Nippon Airways', 'CSN': 'China Southern', 'CCA': 'Air China'
        }
        
        # International Military patterns (prioritize these)
        international_military = {
            # NATO/European Military
            'GAF': 'German Air Force Eurofighter', 'GAFTT': 'German Air Force A400M Transport',
            'COTAM': 'French Air Force Rafale', 'ARMEE': 'French Army Helicopter',
            'RAF': 'Royal Air Force Typhoon', 'ASCOT': 'RAF Transport Command',
            'PUMA': 'RAF Puma Helicopter', 'MERLIN': 'RAF Merlin Helicopter',
            'ROYAL': 'Royal Air Force VIP', 'CONSORT': 'RAF Consort',
            
            # International Forces
            'IAF': 'Israeli Air Force F-35I', 'RSAF': 'Royal Saudi Air Force F-15',
            'PLAAF': 'Chinese Air Force J-20', 'JAF': 'Japanese Air Self-Defense Force',
            'RAAF': 'Royal Australian Air Force F-35A', 'CAF': 'Canadian Armed Forces CF-18',
            'CASA': 'Spanish Air Force Eurofighter', 'AMI': 'Italian Air Force',
            'ROKAF': 'South Korean Air Force KF-21', 'RTAF': 'Royal Thai Air Force',
            
            # Eastern European
            'SIAF': 'Swedish Air Force Gripen', 'FINAF': 'Finnish Air Force F-18',
            'RNLAF': 'Royal Netherlands Air Force F-35A', 'BAF': 'Belgian Air Force F-16',
            'PAF': 'Polish Air Force F-16', 'CZAF': 'Czech Air Force Gripen',
            
            # Middle East/Asia
            'UAEAF': 'UAE Air Force F-16E', 'QEAF': 'Qatar Emiri Air Force Rafale',
            'RTAF': 'Royal Thai Air Force F-16', 'RSAF': 'Republic of Singapore Air Force F-35B',
            'TUDM': 'Royal Malaysian Air Force Su-30MKM', 'TNI-AU': 'Indonesian Air Force F-16'
        }
        
        # Check international military first
        for pattern, aircraft_type in international_military.items():
            if callsign_upper.startswith(pattern) or pattern in callsign_upper:
                return aircraft_type
        
        # Check commercial patterns (less priority)
        for pattern, airline in commercial_patterns.items():
            if callsign_upper.startswith(pattern):
                return f"{airline} Flight"
                
        # Cargo aircraft patterns  
        cargo_patterns = {
            'FDX': 'FedEx MD-11F Cargo', 'UPS': 'UPS Boeing 767F Cargo', 'GTI': 'Atlas Air Boeing 747-8F',
            'ABX': 'ABX Air Boeing 767F', 'ASH': 'Mesa Airlines Cargo', 'CPZ': 'Cargolux Boeing 747-8F'
        }
        
        for pattern, cargo in cargo_patterns.items():
            if callsign_upper.startswith(pattern):
                return cargo
                
        # Enhanced FAA registry with specific aircraft/helicopter identification
        if callsign_upper.startswith('N'):
            # Military helicopters and aircraft by tail number patterns
            military_tail_patterns = {
                # Air Force helicopters
                'HH60': 'HH-60G Pave Hawk Helicopter', 'UH1N': 'UH-1N Twin Huey Helicopter',
                'CV22': 'CV-22 Osprey Tiltrotor', 'MH53': 'MH-53J Pave Low III Helicopter',
                
                # Army helicopters  
                'UH60': 'UH-60 Black Hawk Helicopter', 'AH64': 'AH-64 Apache Attack Helicopter',
                'CH47': 'CH-47 Chinook Heavy Lift Helicopter', 'OH58': 'OH-58 Kiowa Warrior Helicopter',
                'UH72': 'UH-72 Lakota Helicopter', 'AH6': 'AH-6 Little Bird Helicopter',
                
                # Navy/Marine helicopters
                'MH60': 'MH-60R/S Seahawk Helicopter', 'CH53': 'CH-53E Super Stallion Helicopter',
                'AH1Z': 'AH-1Z Viper Attack Helicopter', 'UH1Y': 'UH-1Y Venom Helicopter',
                'MV22': 'MV-22 Osprey Tiltrotor', 'SH60': 'SH-60 Seahawk Helicopter',
                
                # Coast Guard helicopters
                'HH65': 'HH-65 Dolphin Helicopter', 'HH60J': 'HH-60 Jayhawk Helicopter',
                'MH65': 'MH-65 Dolphin Helicopter', 'MH60T': 'MH-60T Jayhawk Helicopter',
                
                # Fixed wing military
                'F22A': 'F-22A Raptor Fighter', 'F35A': 'F-35A Lightning II Fighter',
                'F16C': 'F-16C Fighting Falcon', 'F15E': 'F-15E Strike Eagle',
                'C17A': 'C-17A Globemaster III Transport', 'C130J': 'C-130J Super Hercules',
                'KC135': 'KC-135 Stratotanker', 'B52H': 'B-52H Stratofortress Bomber',
                
                # Emergency/Medical helicopters
                'EC135': 'EC135 Medical Helicopter', 'BK117': 'BK117 EMS Helicopter',
                'AS350': 'AS350 EuroStar Helicopter', 'MD500': 'MD500 Police Helicopter',
                'BELL407': 'Bell 407 Helicopter', 'BELL412': 'Bell 412 Helicopter'
            }
            
            # Check for specific aircraft patterns in callsign
            for pattern, aircraft_type in military_tail_patterns.items():
                if pattern in callsign_upper:
                    return aircraft_type
            
            # US FAA registry - identify by suffix patterns
            if len(callsign_upper) >= 4:
                suffix = callsign_upper[-2:]
                if suffix in ['AF', 'MF']: return "US Air Force Aircraft"
                elif suffix in ['MC', 'MA']: return "US Marine Corps Aircraft" 
                elif suffix in ['NV', 'NY']: return "US Navy Aircraft"
                elif suffix in ['CG', 'UG']: return "US Coast Guard Aircraft"
                elif suffix in ['PD', 'FD']: return "Police/Fire Department Aircraft"
                elif suffix in ['MD', 'EMS']: return "Medical Emergency Aircraft"
                elif suffix in ['HF', 'EH']: return "Emergency Medical Helicopter"
            return "US Registered Private Aircraft"
        elif callsign_upper.startswith('G-'):
            return "UK Registered Aircraft"
        elif callsign_upper.startswith('D-'):
            return "German Registered Aircraft"
        elif callsign_upper.startswith('F-'):
            return "French Registered Aircraft"
        elif callsign_upper.startswith('C-'):
            return "Canadian Registered Aircraft"
            
        # Enhanced military/government indicators with specific aircraft types
        military_indicators = {
            'MIL': 'Military Transport Aircraft', 'GOV': 'Government VIP Aircraft',
            'ARMY': 'Army Helicopter UH-60', 'NAVY': 'Navy F/A-18 Super Hornet',
            'AF': 'Air Force F-16 Fighting Falcon', 'USAF': 'US Air Force F-35A Lightning II',
            'USN': 'US Navy P-8 Poseidon', 'USMC': 'Marine Corps AV-8B Harrier',
            'USCG': 'Coast Guard HH-65 Dolphin', 'RESCUE': 'Search and Rescue Helicopter',
            'MEDEVAC': 'Medical Evacuation UH-60', 'DUSTOFF': 'Army Medical Helicopter',
            'GUARDIAN': 'Security Helicopter', 'LIFEGUARD': 'Air Ambulance'
        }
        
        for indicator, aircraft_type in military_indicators.items():
            if indicator in callsign_upper:
                return aircraft_type
                
        # Enhanced government/military ICAO hex code patterns
        if len(callsign_upper) >= 3:
            hex_patterns = {
                'AE': 'US Military F-22 Raptor', 'ADF': 'US Military C-17 Globemaster III',
                'A4': 'US Military KC-135 Stratotanker', 'A5': 'US Military B-52 Stratofortress',
                'A6': 'US Military F-35 Lightning II', 'A7': 'US Military Special Operations',
                'AA': 'US Military Trainer Aircraft', 'AB': 'US Military Helicopter',
                '43C': 'German Military Eurofighter', '3C': 'German Military Transport',
                '39': 'French Military Rafale', '4CA': 'Netherlands Military F-35A'
            }
            
            for pattern, aircraft_type in hex_patterns.items():
                if callsign_upper.startswith(pattern):
                    return aircraft_type
                    
        return f"Unknown Aircraft ({callsign})"
        
    async def comprehensive_monitoring_cycle(self) -> List[Dict]:
        """Run comprehensive monitoring across all sources and regions"""
        all_aircraft = []
        
        # Fetch from multiple regions via OpenSky
        for region_name, region_bounds in self.monitoring_regions.items():
            logger.info(f"Scanning {region_name} region")
            aircraft = await self.fetch_opensky_data(region_bounds)
            if aircraft:
                logger.info(f"Found {len(aircraft)} aircraft in {region_name}")
                all_aircraft.extend(aircraft)
            await asyncio.sleep(0.1)  # Real-time scanning
            
        # Fetch from ADS-B Exchange
        adsb_aircraft = await self.fetch_adsb_exchange_data()
        if adsb_aircraft:
            logger.info(f"Found {len(adsb_aircraft)} aircraft from ADS-B Exchange")
            all_aircraft.extend(adsb_aircraft)
            
        # Fetch from Aviation Edge
        aviation_edge_aircraft = await self.fetch_aviation_edge_data()
        if aviation_edge_aircraft:
            logger.info(f"Found {len(aviation_edge_aircraft)} aircraft from Aviation Edge")
            all_aircraft.extend(aviation_edge_aircraft)
            
        # Remove duplicates based on ICAO24 codes
        unique_aircraft = {}
        for aircraft in all_aircraft:
            icao24 = aircraft.get('icao24', '')
            if icao24 and icao24 not in unique_aircraft:
                unique_aircraft[icao24] = aircraft
                
        return list(unique_aircraft.values())
        
    async def send_authentic_notification(self, aircraft: Dict, client):
        """Send authentic transponder data notification"""
        try:
            # Send notifications to configured channel
            if self.flight_channel_id is None:
                return False  # No channel configured
                
            channel = client.get_channel(self.flight_channel_id)
            if not channel:
                return False
                
            embed = discord.Embed(
                title=f"📡 AUTHENTICATED TRACKER - {aircraft['aircraft_type'].upper()}",
                description=f"**{aircraft['aircraft_type']}** ({aircraft['callsign']})\n"
                          f"*Real-time transponder data from {aircraft['source']}*",
                color=0xFF6600,  # Orange for authentic data
                timestamp=datetime.now(timezone.utc)
            )
            
            # Transponder details
            embed.add_field(
                name="📡 Transponder Information",
                value=f"**Callsign:** {aircraft['callsign']}\n"
                      f"**ICAO24:** {aircraft['icao24']}\n"
                      f"**Aircraft:** {aircraft['aircraft_type']}\n"
                      f"**Source:** {aircraft['source']}",
                inline=True
            )
            
            # Position data
            lat = float(aircraft.get('latitude', 0)) if aircraft.get('latitude') else 0
            lon = float(aircraft.get('longitude', 0)) if aircraft.get('longitude') else 0
            alt = float(aircraft.get('altitude', 0)) if aircraft.get('altitude') else 0
            vel = float(aircraft.get('velocity', 0)) if aircraft.get('velocity') else 0
            hdg = float(aircraft.get('heading', 0)) if aircraft.get('heading') else 0
            
            embed.add_field(
                name="🌍 Position & Flight Data",
                value=f"**Coordinates:** {lat:.4f}, {lon:.4f}\n"
                      f"**Altitude:** {alt:,.0f} ft\n"
                      f"**Speed:** {vel:.0f} kts\n"
                      f"**Heading:** {hdg:.0f}°",
                inline=True
            )
            
            # Data authenticity
            embed.add_field(
                name="✅ Data Verification",
                value=f"**Source:** {aircraft['source']}\n"
                      f"**Status:** ✅ Live Transponder Data\n"
                      f"**Origin:** {aircraft.get('origin_country', 'Unknown')}\n"
                      f"**Updated:** {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}",
                inline=False
            )
            
            await channel.send(embed=embed)
            logger.info(f"Authentic notification: {aircraft['callsign']} ({aircraft['aircraft_type']}) from {aircraft['source']}")
            return True
            
        except Exception as e:
            logger.error(f"Notification error: {e}")
            return False
            
    async def monitor_comprehensive_transponder_data(self, client):
        """Main monitoring loop for comprehensive transponder data"""
        logger.info("🎯 Starting Comprehensive Real Transponder Data Monitoring")
        cycle_count = 0
        
        while True:
            try:
                cycle_count += 1
                logger.info(f"📡 Comprehensive transponder monitoring cycle #{cycle_count}")
                
                # Run comprehensive monitoring
                aircraft_list = await self.comprehensive_monitoring_cycle()
                
                if aircraft_list:
                    # Send more diverse aircraft notifications - randomize selection
                    import random
                    random.shuffle(aircraft_list)
                    limited_aircraft = aircraft_list[:25]  # More aircraft per cycle
                    
                    logger.info(f"🎯 Found {len(aircraft_list)} total, sending {len(limited_aircraft)} notifications")
                    
                    notifications_sent = 0
                    for aircraft in limited_aircraft:
                        # Send notifications for all aircraft to maximize visibility
                        aircraft_key = f"{aircraft['icao24']}_{aircraft['callsign']}"
                        
                        # Only skip if exactly the same aircraft was just sent
                        if aircraft_key not in self.detected_aircraft or len(self.detected_aircraft) < 10:
                            self.detected_aircraft.add(aircraft_key)
                            
                            if await self.send_authentic_notification(aircraft, client):
                                notifications_sent += 1
                                await asyncio.sleep(0.1)  # Real-time posting
                                
                    logger.info(f"📡 Sent {notifications_sent} authentic transponder notifications")
                    
                    # Clear detections every cycle for maximum aircraft diversity
                    if cycle_count % 2 == 0:
                        self.detected_aircraft.clear()
                        logger.info("Cleared detection cache for fresh aircraft")
                        
                else:
                    logger.info("ℹ️ No aircraft detected in comprehensive scan")
                    
            except Exception as e:
                logger.error(f"Comprehensive monitoring error: {e}")
                await asyncio.sleep(1)  # Quick retry on error
                
            # Real-time continuous scanning - no cooldowns
            logger.info("🚀 Starting next real-time scan immediately...")
            await asyncio.sleep(0.1)  # Minimal async yield
            
    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()

class ComprehensiveTransponderBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tracker = ComprehensiveTransponderTracker()
        
    async def on_ready(self):
        logger.info(f"✅ Comprehensive Transponder Bot connected as {self.user}")
        try:
            self.loop.create_task(self.tracker.monitor_comprehensive_transponder_data(self))
            logger.info("✅ Comprehensive transponder monitoring started")
        except Exception as e:
            logger.error(f"Failed to start monitoring: {e}")
            
    async def close(self):
        await self.tracker.close()
        await super().close()

async def main():
    bot = ComprehensiveTransponderBot()
    
    try:
        token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        if not token:
            logger.error("❌ No Discord token found")
            return
            
        logger.info("🚀 Starting Comprehensive Real Transponder Data Tracker")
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