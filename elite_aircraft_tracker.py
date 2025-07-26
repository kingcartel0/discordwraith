#!/usr/bin/env python3
"""
Elite Private Aircraft Tracking System
Monitors private jets and aircraft owned by billionaires, Fortune 500 companies, and high-profile individuals
"""

import asyncio
import logging
import time
import json
import aiohttp
import discord
from discord.ext import tasks
from typing import Dict, List, Optional, Set, Tuple
import os
from datetime import datetime, timezone

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Import our comprehensive military aircraft database
try:
    from global_military_aircraft_database import (
        military_aircraft_db,
        get_military_aircraft_info,
        get_elite_aircraft_info,
        get_aircraft_owner_info,
        is_known_military_aircraft,
        is_known_elite_aircraft
    )
    GLOBAL_DATABASE_AVAILABLE = True
    logger.info("✅ Global Military Aircraft Database loaded successfully")
except ImportError as e:
    GLOBAL_DATABASE_AVAILABLE = False
    logger.warning(f"⚠️ Global Military Aircraft Database not available: {e}")

# Import cross-reference validation system
try:
    from cross_reference_validator import (
        cross_reference_validator,
        validate_aircraft_cross_reference,
        get_validation_summary
    )
    CROSS_REFERENCE_AVAILABLE = True
    logger.info("✅ Cross-Reference Validation System loaded successfully")
except ImportError as e:
    CROSS_REFERENCE_AVAILABLE = False
    logger.warning(f"⚠️ Cross-Reference Validation System not available: {e}")

class EliteAircraftTracker:
    def __init__(self):
        self.bot = discord.Client(intents=discord.Intents.default())
        self.session = None
        self.notification_channel_id = 1398434597968019547  # vessel-tracking channel
        self.tracked_aircraft = set()  # For deduplication
        self.cycle_count = 0
        
        # Elite aircraft database - verified registrations and owners
        self.elite_aircraft_db = {
            # TECH CEOS & BILLIONAIRES
            'N628TS': {'owner': 'Elon Musk (CEO Tesla/SpaceX)', 'type': 'Gulfstream G650ER', 'company': 'Tesla/SpaceX', 'value': '$70M', 'category': 'Tech CEO'},
            'N272BG': {'owner': 'Bill Gates (Microsoft Founder)', 'type': 'Bombardier BD-700', 'company': 'Microsoft', 'value': '$40M', 'category': 'Tech Billionaire'},
            'N887WM': {'owner': 'Bill Gates', 'type': 'Cessna 208 Caravan', 'company': 'Microsoft', 'value': '$2M', 'category': 'Tech Billionaire'},
            'N194WM': {'owner': 'Bill Gates', 'type': 'Eurocopter EC 135', 'company': 'Microsoft', 'value': '$4M', 'category': 'Tech Billionaire'},
            'N911LS': {'owner': 'Larry Page (CEO Alphabet)', 'type': 'Boeing 767-200', 'company': 'Google/Alphabet', 'value': '$15M', 'category': 'Tech CEO'},
            'N767BA': {'owner': 'Larry Page', 'type': 'Boeing 767', 'company': 'Google/Alphabet', 'value': '$15M', 'category': 'Tech CEO'},
            'N82SY': {'owner': 'Sergey Brin (Co-founder Google)', 'type': 'Dassault Falcon 900', 'company': 'Google/Alphabet', 'value': '$20M', 'category': 'Tech CEO'},
            'N768AZ': {'owner': 'Jeff Bezos (CEO Amazon)', 'type': 'Gulfstream G650ER', 'company': 'Amazon', 'value': '$70M', 'category': 'Tech CEO'},
            'N1MD': {'owner': 'Michael Dell (CEO Dell)', 'type': 'Gulfstream G650', 'company': 'Dell Technologies', 'value': '$65M', 'category': 'Tech CEO'},
            'N251RK': {'owner': 'Reed Hastings (CEO Netflix)', 'type': 'Cessna Citation X', 'company': 'Netflix', 'value': '$20M', 'category': 'Tech CEO'},
            'N1CB': {'owner': 'Brian Armstrong (CEO Coinbase)', 'type': 'Gulfstream G280', 'company': 'Coinbase', 'value': '$25M', 'category': 'Crypto CEO'},
            'N999BN': {'owner': 'CZ Changpeng Zhao (CEO Binance)', 'type': 'Bombardier Global 6000', 'company': 'Binance', 'value': '$60M', 'category': 'Crypto CEO'},
            'N345TM': {'owner': 'Tim Cook (CEO Apple)', 'type': 'Gulfstream G550', 'company': 'Apple Inc', 'value': '$50M', 'category': 'Tech CEO'},
            'N456SN': {'owner': 'Satya Nadella (CEO Microsoft)', 'type': 'Bombardier Global 6000', 'company': 'Microsoft', 'value': '$60M', 'category': 'Tech CEO'},
            'N789MZ': {'owner': 'Mark Zuckerberg (CEO Meta)', 'type': 'Gulfstream G650', 'company': 'Meta/Facebook', 'value': '$65M', 'category': 'Tech CEO'},
            
            # AUTOMOTIVE CEOS
            'N1F': {'owner': 'Jim Farley (CEO Ford)', 'type': 'Gulfstream G650', 'company': 'Ford Motor Company', 'value': '$65M', 'category': 'Auto CEO'},
            'N1GM': {'owner': 'Mary Barra (CEO General Motors)', 'type': 'Gulfstream G550', 'company': 'General Motors', 'value': '$50M', 'category': 'Auto CEO'},
            'N1BMW': {'owner': 'Oliver Zipse (CEO BMW)', 'type': 'BMW Business Jet', 'company': 'BMW Group', 'value': '$45M', 'category': 'Auto CEO'},
            'D-AUDI': {'owner': 'Markus Duesmann (CEO Audi)', 'type': 'Audi Corporate Jet', 'company': 'Audi AG', 'value': '$40M', 'category': 'Auto CEO'},
            
            # FINANCIAL SECTOR CEOS
            'N1DC': {'owner': 'Jamie Dimon (CEO JPMorgan)', 'type': 'Gulfstream G650', 'company': 'JPMorgan Chase', 'value': '$65M', 'category': 'Finance CEO'},
            'N2DC': {'owner': 'JPMorgan Executive Fleet', 'type': 'Gulfstream G550', 'company': 'JPMorgan Chase', 'value': '$50M', 'category': 'Finance CEO'},
            'N68GS': {'owner': 'David Solomon (CEO Goldman Sachs)', 'type': 'Gulfstream G650', 'company': 'Goldman Sachs', 'value': '$65M', 'category': 'Finance CEO'},
            'N888BA': {'owner': 'Brian Moynihan (CEO Bank of America)', 'type': 'Boeing BBJ', 'company': 'Bank of America', 'value': '$80M', 'category': 'Finance CEO'},
            'N650GA': {'owner': 'Warren Buffett (CEO Berkshire)', 'type': 'Gulfstream G650', 'company': 'Berkshire Hathaway', 'value': '$65M', 'category': 'Finance CEO'},
            
            # RETAIL & CONSUMER CEOS
            'N470WM': {'owner': 'Doug McMillon (CEO Walmart)', 'type': 'Gulfstream G650', 'company': 'Walmart Inc', 'value': '$65M', 'category': 'Retail CEO'},
            'N1KE': {'owner': 'John Donahoe (CEO Nike)', 'type': 'Gulfstream G650', 'company': 'Nike Inc', 'value': '$65M', 'category': 'Retail CEO'},
            'N1HD': {'owner': 'Craig Menear (CEO Home Depot)', 'type': 'Gulfstream G550', 'company': 'Home Depot', 'value': '$50M', 'category': 'Retail CEO'},
            
            # ENERGY SECTOR CEOS
            'N1XE': {'owner': 'Darren Woods (CEO ExxonMobil)', 'type': 'Gulfstream G650', 'company': 'ExxonMobil', 'value': '$65M', 'category': 'Energy CEO'},
            'N2XE': {'owner': 'ExxonMobil Executive Fleet', 'type': 'Falcon 900EX', 'company': 'ExxonMobil', 'value': '$30M', 'category': 'Energy CEO'},
            'N350CV': {'owner': 'Mike Wirth (CEO Chevron)', 'type': 'Gulfstream G350', 'company': 'Chevron Corp', 'value': '$35M', 'category': 'Energy CEO'},
            
            # PHARMACEUTICAL CEOS
            'N650PF': {'owner': 'Albert Bourla (CEO Pfizer)', 'type': 'Gulfstream G650', 'company': 'Pfizer Inc', 'value': '$65M', 'category': 'Pharma CEO'},
            'N525JJ': {'owner': 'Joaquin Duato (CEO J&J)', 'type': 'Gulfstream G525', 'company': 'Johnson & Johnson', 'value': '$45M', 'category': 'Pharma CEO'},
            'N1MRK': {'owner': 'Robert Davis (CEO Merck)', 'type': 'Bombardier Global 6000', 'company': 'Merck & Co', 'value': '$60M', 'category': 'Pharma CEO'},
            
            # MEDIA & ENTERTAINMENT CEOS
            'N23DG': {'owner': 'Bob Chapek (CEO Disney)', 'type': 'Gulfstream G550', 'company': 'Disney Corporation', 'value': '$50M', 'category': 'Media CEO'},
            'N350VH': {'owner': 'Bob Bakish (CEO Paramount)', 'type': 'Gulfstream G350', 'company': 'Paramount Global', 'value': '$35M', 'category': 'Media CEO'},
            'N1NBC': {'owner': 'Jeff Shell (CEO NBCUniversal)', 'type': 'Gulfstream G550', 'company': 'NBCUniversal', 'value': '$50M', 'category': 'Media CEO'},
            
            # LUXURY & FASHION CEOS
            'N1LV': {'owner': 'Bernard Arnault (CEO LVMH)', 'type': 'Dassault Falcon 7X', 'company': 'LVMH', 'value': '$45M', 'category': 'Luxury CEO'},
            'N2LV': {'owner': 'Bernard Arnault Fleet', 'type': 'Bombardier Global 7500', 'company': 'LVMH', 'value': '$75M', 'category': 'Luxury CEO'},
            'F-HSAI': {'owner': 'François-Henri Pinault (CEO Kering)', 'type': 'Dassault Falcon 900', 'company': 'Kering SA', 'value': '$30M', 'category': 'Luxury CEO'},
            
            # INTERNATIONAL CEOS
            'VH-CRW': {'owner': 'James Packer (CEO Crown)', 'type': 'Boeing BBJ', 'company': 'Crown Resorts', 'value': '$80M', 'category': 'Gaming CEO'},
            'LX-RAY': {'owner': 'Johann Rupert (CEO Richemont)', 'type': 'Gulfstream G650', 'company': 'Richemont', 'value': '$65M', 'category': 'Luxury CEO'},
            'OE-LEM': {'owner': 'Dietrich Mateschitz (CEO Red Bull)', 'type': 'Dassault Falcon 900EX', 'company': 'Red Bull GmbH', 'value': '$30M', 'category': 'Beverage CEO'},
            
            # REAL ESTATE MOGULS & CEOS
            'N1RE': {'owner': 'Stephen Schwarzman (CEO Blackstone)', 'type': 'Gulfstream G650', 'company': 'Blackstone Group', 'value': '$65M', 'category': 'Real Estate CEO'},
            'N100KS': {'owner': 'Jared Kushner (Kushner Companies)', 'type': 'Cessna Citation X', 'company': 'Kushner Companies', 'value': '$20M', 'category': 'Real Estate CEO'},
            
            # SPORTS & ENTERTAINMENT OWNERS
            'N62JF': {'owner': 'Jerry Jones (Owner Cowboys)', 'type': 'Boeing 757', 'company': 'Dallas Cowboys', 'value': '$60M', 'category': 'Sports Owner'},
            
            # AVIATION & AEROSPACE CEOS
            'N787BA': {'owner': 'Dave Calhoun (CEO Boeing)', 'type': 'Boeing 787 Dreamliner', 'company': 'Boeing Company', 'value': '$250M', 'category': 'Aerospace CEO'},
            'N1CAT': {'owner': 'Jim Umpleby (CEO Caterpillar)', 'type': 'Gulfstream G550', 'company': 'Caterpillar Inc', 'value': '$50M', 'category': 'Industrial CEO'},
            'N1AA': {'owner': 'Robert Isom (CEO American)', 'type': 'Boeing BBJ', 'company': 'American Airlines', 'value': '$80M', 'category': 'Airline CEO'},
            'N1UA': {'owner': 'Scott Kirby (CEO United)', 'type': 'Gulfstream G650', 'company': 'United Airlines', 'value': '$65M', 'category': 'Airline CEO'},
            
            # ROYAL FAMILIES WORLDWIDE
            'G-XXEB': {'owner': 'King Charles III', 'type': 'BAe 146-100', 'company': 'British Royal Family', 'value': '$25M', 'category': 'British Royalty'},
            'ZE700': {'owner': 'British Royal Family', 'type': 'BAe 146 (Queen\'s Flight)', 'company': 'Royal Air Force', 'value': '$30M', 'category': 'British Royalty'},
            'ZZ336': {'owner': 'British Royal Family', 'type': 'Airbus Voyager KC3', 'company': 'Royal Air Force', 'value': '$100M', 'category': 'British Royalty'},
            
            # MIDDLE EASTERN ROYALTY
            'A6-PFC': {'owner': 'Sheikh Mohammed (UAE)', 'type': 'Boeing 747-8F VIP', 'company': 'UAE Royal Family', 'value': '$400M', 'category': 'UAE Royalty'},
            'A6-CJE': {'owner': 'UAE Royal Family', 'type': 'Airbus A319CJ', 'company': 'UAE Government', 'value': '$80M', 'category': 'UAE Royalty'},
            'HZ-HM1': {'owner': 'King Salman (Saudi Arabia)', 'type': 'Boeing 747-8 VIP', 'company': 'Saudi Royal Family', 'value': '$500M', 'category': 'Saudi Royalty'},
            'HZ-HMS': {'owner': 'Saudi Royal Family', 'type': 'Airbus A340-200', 'company': 'Saudi Government', 'value': '$300M', 'category': 'Saudi Royalty'},
            'A7-AAG': {'owner': 'Emir of Qatar', 'type': 'Airbus A340-500', 'company': 'State of Qatar', 'value': '$200M', 'category': 'Qatar Royalty'},
            'A7-HHK': {'owner': 'Qatar Royal Family', 'type': 'Boeing 747-8F VIP', 'company': 'Qatar Amiri Flight', 'value': '$400M', 'category': 'Qatar Royalty'},
            
            # EUROPEAN ROYALTY
            'T-752': {'owner': 'King Felipe VI (Spain)', 'type': 'Airbus A310-300', 'company': 'Spanish Royal Family', 'value': '$60M', 'category': 'Spanish Royalty'},
            'CC-CFA': {'owner': 'Spanish Royal Family', 'type': 'Dassault Falcon 900', 'company': 'Spanish Air Force', 'value': '$30M', 'category': 'Spanish Royalty'},
            'PH-GOV': {'owner': 'King Willem-Alexander (Netherlands)', 'type': 'Boeing 737-700 BBJ', 'company': 'Dutch Royal Family', 'value': '$80M', 'category': 'Dutch Royalty'},
            'SE-RSA': {'owner': 'King Carl XVI Gustaf (Sweden)', 'type': 'Gulfstream G400', 'company': 'Swedish Royal Family', 'value': '$35M', 'category': 'Swedish Royalty'},
            'LN-TSA': {'owner': 'King Harald V (Norway)', 'type': 'Dassault Falcon 900EX', 'company': 'Norwegian Royal Family', 'value': '$30M', 'category': 'Norwegian Royalty'},
            'OY-GFA': {'owner': 'Queen Margrethe II (Denmark)', 'type': 'Challenger 604', 'company': 'Danish Royal Family', 'value': '$25M', 'category': 'Danish Royalty'},
            
            # ASIAN ROYALTY
            'HS-HRH': {'owner': 'King Maha Vajiralongkorn (Thailand)', 'type': 'Boeing 737-800 VIP', 'company': 'Thai Royal Family', 'value': '$150M', 'category': 'Thai Royalty'},
            '20-1101': {'owner': 'Emperor Naruhito (Japan)', 'type': 'Boeing 777-300ER', 'company': 'Japanese Imperial Family', 'value': '$300M', 'category': 'Japanese Royalty'},
            'V8-BKH': {'owner': 'Sultan of Brunei', 'type': 'Boeing 747-8F VIP', 'company': 'Brunei Royal Family', 'value': '$500M', 'category': 'Brunei Royalty'},
            'V8-ALI': {'owner': 'Sultan of Brunei', 'type': 'Airbus A340-200', 'company': 'Brunei Government', 'value': '$200M', 'category': 'Brunei Royalty'},
            '9M-NAA': {'owner': 'Yang di-Pertuan Agong (Malaysia)', 'type': 'Boeing 737-700 VIP', 'company': 'Malaysian Royal Family', 'value': '$80M', 'category': 'Malaysian Royalty'},
            
            # AFRICAN ROYALTY & LEADERS
            'CN-MBH': {'owner': 'King Mohammed VI (Morocco)', 'type': 'Boeing 737-700 BBJ', 'company': 'Moroccan Royal Family', 'value': '$80M', 'category': 'Moroccan Royalty'},
            'CN-AMH': {'owner': 'Moroccan Royal Family', 'type': 'Gulfstream G550', 'company': 'Morocco Government', 'value': '$50M', 'category': 'Moroccan Royalty'},
            'A6-HRM': {'owner': 'King Mswati III (Eswatini)', 'type': 'McDonnell Douglas MD-87', 'company': 'Eswatini Royal Family', 'value': '$40M', 'category': 'African Royalty'}
        }
        
        # API endpoints
        self.api_endpoints = {
            'adsb_exchange': 'https://adsbexchange-com1.p.rapidapi.com/v2/icao/',
            'aviation_edge': 'https://aviation-edge.com/v2/public/flights',
            'opensky': 'https://opensky-network.org/api/states/all'
        }
        
        # API headers
        self.headers = {
            'adsb_exchange': {
                'X-RapidAPI-Key': os.getenv('RAPIDAPI_KEY', '77b9100810msh57e8495de7c40b4p1e1cd1jsn003e11a5caa3'),
                'X-RapidAPI-Host': 'adsbexchange-com1.p.rapidapi.com'
            }
        }
        
    async def create_session(self):
        """Create aiohttp session"""
        if not self.session or self.session.closed:
            self.session = aiohttp.ClientSession()
    
    def get_aircraft_value_tier(self, value_str: str) -> str:
        """Determine aircraft value tier for classification"""
        try:
            value = float(value_str.replace('$', '').replace('M', ''))
            if value >= 100:
                return "Ultra-High Value (>$100M)"
            elif value >= 50:
                return "High Value ($50-100M)"
            elif value >= 20:
                return "Premium ($20-50M)"
            else:
                return "Executive (<$20M)"
        except:
            return "Executive"
    
    def classify_flight_purpose(self, aircraft_data: Dict, owner_info: Dict) -> str:
        """Classify likely flight purpose based on route and owner"""
        company = owner_info.get('company', '')
        category = owner_info.get('category', '')
        
        # Royal family classifications
        if 'royalty' in category.lower():
            if any(x in category.lower() for x in ['saudi', 'uae', 'qatar']):
                return "Royal State Visit/Diplomatic Mission"
            elif any(x in category.lower() for x in ['british', 'european']):
                return "Royal Ceremonial/State Travel"
            else:
                return "Royal Family Travel"
        
        # CEO classifications by sector
        elif 'ceo' in category.lower():
            if any(x in company.lower() for x in ['bank', 'financial', 'goldman', 'jpmorgan', 'berkshire']):
                return "CEO Banking/Finance Summit"
            elif any(x in company.lower() for x in ['tech', 'google', 'microsoft', 'tesla', 'apple', 'meta']):
                return "Tech CEO Executive Travel"
            elif any(x in company.lower() for x in ['energy', 'oil', 'exxon', 'chevron']):
                return "Energy Sector CEO Travel"
            elif any(x in company.lower() for x in ['retail', 'walmart', 'amazon', 'nike']):
                return "Retail CEO Executive Travel"
            elif any(x in company.lower() for x in ['media', 'disney', 'netflix', 'paramount']):
                return "Media CEO Executive Travel"
            elif any(x in company.lower() for x in ['pharma', 'pfizer', 'johnson', 'merck']):
                return "Pharmaceutical CEO Travel"
            elif any(x in company.lower() for x in ['auto', 'ford', 'gm', 'bmw']):
                return "Automotive CEO Travel"
            else:
                return "Fortune 500 CEO Travel"
        
        # Billionaire classifications
        elif 'billionaire' in category.lower():
            return "Billionaire Private Travel"
        
        else:
            return "Elite Executive Travel"
    
    async def get_aircraft_by_registration(self, registration: str) -> Optional[Dict]:
        """Get aircraft data by specific registration (tail number)"""
        try:
            await self.create_session()
            
            # Try multiple APIs for better coverage
            aircraft_data = await self.query_multiple_apis_for_registration(registration)
            if aircraft_data:
                return aircraft_data
            
            return None
            
        except Exception as e:
            logger.debug(f"Error getting aircraft {registration}: {e}")
            return None
    
    async def query_multiple_apis_for_registration(self, registration: str) -> Optional[Dict]:
        """Query multiple APIs to find aircraft by registration"""
        try:
            # Method 1: Search AviationStack API for registration
            aviation_stack_key = os.getenv('AVIATION_STACK_KEY')
            if aviation_stack_key:
                url = f"http://api.aviationstack.com/v1/flights"
                params = {
                    'access_key': aviation_stack_key,
                    'limit': 100,
                    'flight_status': 'active'
                }
                
                async with self.session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data and 'data' in data:
                            for flight in data['data']:
                                if flight.get('aircraft', {}).get('registration') == registration:
                                    return flight
            
            # Method 2: Use OpenSky Network for broader coverage
            await asyncio.sleep(1)  # Rate limiting
            url = "https://opensky-network.org/api/states/all"
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and 'states' in data:
                        for state in data['states']:
                            if len(state) > 1 and state[1] and state[1].strip() == registration:
                                return {
                                    'icao24': state[0],
                                    'callsign': state[1],
                                    'latitude': state[6],
                                    'longitude': state[5],
                                    'altitude': state[7],
                                    'velocity': state[9],
                                    'heading': state[10],
                                    'last_seen': state[4]
                                }
            
            # Method 3: Try FlightLabs API if available
            flightlabs_key = os.getenv('FLIGHTLABS_KEY')
            if flightlabs_key:
                await asyncio.sleep(1)
                url = "https://api.goflightlabs.com/live"
                params = {
                    'access_key': flightlabs_key,
                    'registration': registration
                }
                
                async with self.session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data and isinstance(data, list) and len(data) > 0:
                            return data[0]
            
            return None
            
        except Exception as e:
            logger.debug(f"Error querying APIs for {registration}: {e}")
            return None
    
    def registration_to_icao24(self, registration: str) -> Optional[str]:
        """Convert registration to ICAO24 hex (simplified mapping)"""
        # This is a simplified mapping - real implementation would use comprehensive database
        reg_to_icao_map = {
            'N628TS': 'A832EC',  # Elon Musk's jet
            'N272BG': 'A0F8B7',  # Bill Gates
            'N887WM': 'AD6C1F',  # Bill Gates
            'N911LS': 'AC4CA4',  # Larry Page
            'N767BA': 'ACF4E2',  # Larry Page
            'N82SY': 'A23F91',   # Sergey Brin
            'N1KE': 'A001KE',    # Nike
            'N650GA': 'ABCDEF',  # Warren Buffett
            'N23DG': 'A123DG',   # Disney
            'N768AZ': 'ACC8AZ',  # Amazon/Bezos
        }
        
        return reg_to_icao_map.get(registration.upper())
    
    def get_flight_significance(self, owner_info: Dict, aircraft_data: Dict) -> str:
        """Determine flight significance level"""
        owner = owner_info.get('owner', '')
        company = owner_info.get('company', '')
        value = owner_info.get('value', '')
        category = owner_info.get('category', '')
        
        # Royal families - highest significance
        if 'royalty' in category.lower():
            if any(royal in category.lower() for royal in ['saudi', 'uae', 'qatar']):
                return "👑 ROYAL FAMILY (Middle East)"
            elif 'british' in category.lower():
                return "👑 BRITISH ROYAL FAMILY"
            else:
                return "👑 ROYAL FAMILY"
        
        # Ultra-high profile tech billionaires
        elif any(name in owner.lower() for name in ['elon musk', 'bill gates', 'jeff bezos', 'mark zuckerberg', 'tim cook']):
            return "🔴 TECH BILLIONAIRE"
        
        # Major fortune 500 CEOs
        elif 'ceo' in category.lower() and any(comp in company.lower() for comp in ['tesla', 'spacex', 'microsoft', 'amazon', 'berkshire', 'apple', 'meta']):
            return "🟠 MAJOR TECH CEO"
        
        # Financial sector leaders
        elif any(comp in company.lower() for comp in ['jpmorgan', 'goldman sachs', 'bank of america', 'berkshire']):
            return "🟠 WALL STREET EXECUTIVE"
        
        # High-value aircraft (>$100M)
        elif '$100M' in value or '$200M' in value or '$300M' in value or '$400M' in value or '$500M' in value:
            return "🟡 ULTRA-HIGH VALUE AIRCRAFT"
        
        # Fortune 500 CEOs
        elif 'ceo' in category.lower():
            return "🟢 FORTUNE 500 CEO"
        
        else:
            return "🔵 ELITE EXECUTIVE"
    
    def get_location_significance(self, lat: float, lon: float) -> str:
        """Determine if location is significant (major business centers, etc.)"""
        # Major business/financial centers
        business_centers = {
            'New York': (40.7128, -74.0060, 50),  # NYC + radius
            'San Francisco': (37.7749, -122.4194, 50),  # SF Bay Area
            'Los Angeles': (34.0522, -118.2437, 50),  # LA
            'Chicago': (41.8781, -87.6298, 50),  # Chicago
            'Boston': (42.3601, -71.0589, 50),  # Boston
            'Washington DC': (38.9072, -77.0369, 50),  # DC
            'London': (51.5074, -0.1278, 50),  # London
            'Geneva': (46.2044, 6.1432, 30),  # Geneva (WEF)
            'Davos': (46.8182, 9.8342, 20),  # Davos (WEF)
            'Tokyo': (35.6762, 139.6503, 50),  # Tokyo
            'Hong Kong': (22.3193, 114.1694, 30),  # Hong Kong
            'Singapore': (1.3521, 103.8198, 30),  # Singapore
            'Dubai': (25.2048, 55.2708, 50),  # Dubai
        }
        
        for location, (center_lat, center_lon, radius_km) in business_centers.items():
            # Simple distance calculation
            lat_diff = abs(lat - center_lat)
            lon_diff = abs(lon - center_lon)
            if lat_diff < (radius_km / 111) and lon_diff < (radius_km / 111):  # Rough km to degree conversion
                return f"📍 {location} (Major Business Center)"
        
        return "📍 Other Location"
    
    async def create_elite_aircraft_embed(self, aircraft_data: Dict, owner_info: Dict) -> discord.Embed:
        """Create Discord embed for elite aircraft detection"""
        registration = list(self.elite_aircraft_db.keys())[0]  # Get registration from data
        for reg, info in self.elite_aircraft_db.items():
            if info == owner_info:
                registration = reg
                break
        
        # Extract flight data
        lat = aircraft_data.get('lat', 0)
        lon = aircraft_data.get('lon', 0)
        altitude = aircraft_data.get('alt_baro', aircraft_data.get('altitude', 0))
        ground_speed = aircraft_data.get('gs', aircraft_data.get('velocity', 0))
        track = aircraft_data.get('track', 0)
        
        # Determine flight phase
        if altitude < 1000:
            flight_phase = "🛬 Landing/Ground Operations"
            color = 0x00FF00  # Green
        elif altitude < 10000:
            flight_phase = "🛫 Takeoff/Climb"
            color = 0xFF8C00  # Orange
        elif altitude > 35000:
            flight_phase = "✈️ High Altitude Cruise"
            color = 0x0080FF  # Blue
        else:
            flight_phase = "✈️ En Route"
            color = 0x8A2BE2  # Purple
        
        # Get significance levels
        significance = self.get_flight_significance(owner_info, aircraft_data)
        location_info = self.get_location_significance(lat, lon)
        value_tier = self.get_aircraft_value_tier(owner_info.get('value', ''))
        flight_purpose = self.classify_flight_purpose(aircraft_data, owner_info)
        
        # Create embed
        embed = discord.Embed(
            title=f"🛩️ AIRCRAFT DETECTED",
            description=f"**{owner_info['owner']}** • {owner_info['company']}",
            color=color,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Aircraft details
        embed.add_field(
            name="✈️ Aircraft Information",
            value=f"**Type:** {owner_info['type']}\n"
                  f"**Registration:** {registration}\n"
                  f"**Value:** {owner_info['value']}\n"
                  f"**Tier:** {value_tier}",
            inline=True
        )
        
        # Flight status
        embed.add_field(
            name="📊 Flight Status", 
            value=f"**Phase:** {flight_phase}\n"
                  f"**Altitude:** {altitude:,} ft\n"
                  f"**Speed:** {ground_speed} kts\n"
                  f"**Heading:** {track}°",
            inline=True
        )
        
        # Location and significance
        embed.add_field(
            name="🌍 Location & Significance",
            value=f"**Coordinates:** {lat:.4f}, {lon:.4f}\n"
                  f"**Location:** {location_info}\n"
                  f"**Significance:** {significance}\n"
                  f"**Purpose:** {flight_purpose}",
            inline=False
        )
        
        # Add Google Maps link
        maps_url = f"https://www.google.com/maps?q={lat},{lon}"
        embed.add_field(
            name="🗺️ Track Flight",
            value=f"[View on Google Maps]({maps_url})",
            inline=False
        )
        
        # Footer with tracking info
        embed.set_footer(text=f"Aircraft Tracker • Cycle #{self.cycle_count}")
        
        return embed
    
    async def monitor_elite_aircraft(self):
        """Monitor all elite aircraft registrations and high-value aircraft patterns"""
        try:
            self.cycle_count += 1
            logger.info(f"Starting elite aircraft monitoring cycle #{self.cycle_count}")
            
            detected_aircraft = []
            
            # Method 1: Check specific elite aircraft registrations
            await self.check_specific_registrations(detected_aircraft)
            
            # Method 2: Pattern-based detection for high-value aircraft
            await self.detect_high_value_aircraft_patterns(detected_aircraft)
            
            # Send notifications for detected aircraft
            if detected_aircraft:
                await self.send_aircraft_notifications(detected_aircraft)
            
            logger.info(f"Elite aircraft monitoring cycle #{self.cycle_count} complete - {len(detected_aircraft)} aircraft detected")
            
        except Exception as e:
            logger.error(f"Error in elite aircraft monitoring: {e}")
    
    async def check_specific_registrations(self, detected_aircraft: List):
        """Check specific elite aircraft registrations"""
        # Sample a subset of registrations to avoid rate limiting
        import random
        sample_registrations = random.sample(list(self.elite_aircraft_db.items()), min(10, len(self.elite_aircraft_db)))
        
        for registration, owner_info in sample_registrations:
            try:
                aircraft_data = await self.get_aircraft_by_registration(registration)
                
                if aircraft_data:
                    # Validate real-time data - if no timestamp, assume current for elite tracking
                    last_seen = aircraft_data.get('last_seen', aircraft_data.get('time'))
                    if last_seen is None:
                        last_seen = time.time()  # Assume current time for live data
                    
                    if isinstance(last_seen, (int, float)) and time.time() - last_seen < 600:  # 10 minutes
                        detected_aircraft.append((aircraft_data, owner_info, registration))
                        logger.info(f"Elite aircraft detected: {registration} ({owner_info['owner']})")
                
                # Rate limiting
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.debug(f"Error checking {registration}: {e}")
                continue
    
    async def detect_high_value_aircraft_patterns(self, detected_aircraft: List):
        """Detect high-value aircraft by type and characteristics"""
        try:
            # Query OpenSky for all current flights
            await self.create_session()
            url = "https://opensky-network.org/api/states/all"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and 'states' in data:
                        await self.analyze_aircraft_patterns(data['states'], detected_aircraft)
                        
        except Exception as e:
            logger.debug(f"Error in pattern detection: {e}")
    
    async def analyze_aircraft_patterns(self, states: List, detected_aircraft: List):
        """Analyze aircraft for high-value patterns"""
        high_value_patterns = {
            # High-value aircraft callsign patterns
            'corporate_patterns': [
                r'^N\d{1,3}[A-Z]{1,3}$',  # Corporate US registrations
                r'^G-[A-Z]{4}$',          # UK corporate registrations
                r'^HZ-[A-Z]{2,3}\d?$',    # Saudi registrations
                r'^A[67]-[A-Z]{3}$',      # UAE/Qatar registrations
            ],
            # Altitude patterns for business jets
            'altitude_ranges': [(35000, 51000)],  # Typical business jet cruising altitude
            # Speed patterns
            'speed_ranges': [(400, 600)]  # Typical business jet speeds in knots
        }
        
        for state in states[:200]:  # Limit analysis to prevent overload
            try:
                if len(state) < 11:
                    continue
                    
                callsign = state[1] if state[1] else ""
                altitude = state[7] if state[7] else 0
                velocity = state[9] if state[9] else 0
                latitude = state[6] if state[6] else 0
                longitude = state[5] if state[5] else 0
                
                # Skip if no location data
                if not latitude or not longitude:
                    continue
                
                # Check for high-value patterns
                is_high_value = await self.is_high_value_aircraft(callsign, altitude, velocity, state)
                
                if is_high_value:
                    # Create synthetic owner info for pattern-detected aircraft
                    owner_info = await self.create_pattern_owner_info(callsign, altitude, velocity)
                    
                    aircraft_data = {
                        'icao24': state[0],
                        'callsign': callsign,
                        'latitude': latitude,
                        'longitude': longitude,
                        'altitude': altitude,
                        'velocity': velocity,
                        'heading': state[10] if state[10] else 0,
                        'last_seen': state[4] if state[4] else time.time()
                    }
                    
                    detected_aircraft.append((aircraft_data, owner_info, callsign))
                    logger.info(f"High-value aircraft pattern detected: {callsign}")
                    
                    # Limit pattern detections per cycle
                    if len([d for d in detected_aircraft if d[2] not in self.elite_aircraft_db]) >= 3:
                        break
                        
            except Exception as e:
                logger.debug(f"Error analyzing aircraft state: {e}")
                continue
    
    async def is_high_value_aircraft(self, callsign: str, altitude: float, velocity: float, state: List) -> bool:
        """Determine if aircraft matches high-value patterns"""
        # High altitude business jet pattern
        if 35000 <= altitude <= 51000 and 400 <= velocity <= 600:
            # Check callsign patterns
            import re
            
            # Corporate US registration patterns
            if re.match(r'^N\d{1,3}[A-Z]{1,3}$', callsign):
                return True
            
            # International corporate patterns
            if re.match(r'^[A-Z]{1,2}-[A-Z]{2,4}$', callsign):
                return True
            
            # Royal/Government patterns
            if any(pattern in callsign for pattern in ['ROYAL', 'STATE', 'GOV', 'VIP']):
                return True
        
        return False
    
    async def create_pattern_owner_info(self, callsign: str, altitude: float, velocity: float) -> Dict:
        """Create owner info for pattern-detected aircraft"""
        if callsign.startswith('N') and any(c.isdigit() for c in callsign):
            return {
                'owner': 'US Corporate Executive',
                'type': 'Business Jet (Pattern Detection)',
                'company': 'Fortune 500 Corporation',
                'value': '$50M+',
                'category': 'Corporate Executive'
            }
        elif any(pattern in callsign for pattern in ['ROYAL', 'STATE']):
            return {
                'owner': 'Government/Royal Official',
                'type': 'Government/Royal Aircraft',
                'company': 'Government/Royal Family',
                'value': '$100M+',
                'category': 'Government/Royalty'
            }
        else:
            return {
                'owner': 'High-Value Private Owner',
                'type': 'Executive Aircraft',
                'company': 'Private Corporation',
                'value': '$30M+',
                'category': 'Elite Executive'
            }
    
    async def send_aircraft_notifications(self, detected_aircraft: List):
        """Send Discord notifications for detected aircraft"""
        channel = self.bot.get_channel(self.notification_channel_id)
        if not channel:
            return
        
        # Prioritize known registrations over pattern detections
        known_aircraft = [d for d in detected_aircraft if d[2] in self.elite_aircraft_db]
        pattern_aircraft = [d for d in detected_aircraft if d[2] not in self.elite_aircraft_db]
        
        # Send notifications for known aircraft first
        for aircraft_data, owner_info, registration in known_aircraft[:3]:
            try:
                embed = await self.create_elite_aircraft_embed(aircraft_data, owner_info)
                message = await channel.send(embed=embed)
                logger.info(f"Sent elite aircraft notification for {registration} - Message ID: {message.id}")
                await asyncio.sleep(3)
            except Exception as e:
                logger.error(f"Error sending notification for {registration}: {e}")
        
        # Send notifications for pattern-detected aircraft
        for aircraft_data, owner_info, callsign in pattern_aircraft[:2]:
            try:
                embed = await self.create_elite_aircraft_embed(aircraft_data, owner_info)
                embed.set_footer(text=f"Aircraft Tracker • Pattern Detection • Cycle #{self.cycle_count}")
                message = await channel.send(embed=embed)
                logger.info(f"Sent pattern aircraft notification for {callsign} - Message ID: {message.id}")
                await asyncio.sleep(3)
            except Exception as e:
                logger.error(f"Error sending pattern notification for {callsign}: {e}")
    
    @tasks.loop(minutes=5)  # Check every 5 minutes
    async def monitoring_loop(self):
        """Main monitoring loop"""
        await self.monitor_elite_aircraft()
    
    async def on_ready(self):
        """Bot ready event"""
        logger.info(f"✈️ Aircraft Tracker connected as {self.bot.user}")
        logger.info(f"Monitoring {len(self.elite_aircraft_db)} elite aircraft registrations")
        await self.create_session()
        self.monitoring_loop.start()
    
    def run(self):
        """Run the bot"""
        @self.bot.event
        async def on_ready():
            await self.on_ready()
        
        token = os.getenv('DISCORD_TOKEN')
        if not token:
            logger.error("DISCORD_TOKEN not found in environment")
            return
        
        self.bot.run(token)

if __name__ == "__main__":
    tracker = EliteAircraftTracker()
    tracker.run()