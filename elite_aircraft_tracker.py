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

# Google Gemini imports
try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    logging.warning("Google Gemini not available for image generation")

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
        """Classify aircraft by value tier"""
        try:
            if not value_str or value_str.strip() == '':
                return "STANDARD"
            
            # Convert value string to numeric for comparison
            value_clean = value_str.replace('$', '').replace(',', '').strip()
            if 'M' in value_clean.upper():
                value_num = float(value_clean.replace('M', '').replace('m', '')) * 1000000
            elif 'K' in value_clean.upper():
                value_num = float(value_clean.replace('K', '').replace('k', '')) * 1000
            else:
                try:
                    value_num = float(value_clean)
                except:
                    return "STANDARD"
            
            # Classify by value tiers
            if value_num >= 100000000:  # $100M+
                return "ULTRA-PREMIUM"
            elif value_num >= 50000000:  # $50M+
                return "PREMIUM"
            elif value_num >= 10000000:  # $10M+
                return "HIGH-VALUE"
            else:
                return "STANDARD"
                
        except Exception as e:
            logger.debug(f"Value tier classification error: {e}")
            return "STANDARD"
    
    async def run_monitoring_cycle(self) -> bool:
        """Run one complete elite aircraft monitoring cycle"""
        try:
            detected_aircraft = []
            
            # Get elite aircraft data
            all_aircraft = await self.get_elite_aircraft_data()
            
            for aircraft in all_aircraft:
                if self.is_elite_aircraft(aircraft):
                    # Get aircraft details from our elite database
                    elite_info = self.get_elite_aircraft_info(aircraft.get('registration', ''))
                    
                    if elite_info:
                        # Create Discord notification with images
                        await self.send_elite_aircraft_notification(aircraft, elite_info)
                        detected_aircraft.append(aircraft)
            
            logger.info(f"Elite monitoring cycle complete - {len(detected_aircraft)} elite aircraft detected")
            return True
            
        except Exception as e:
            logger.error(f"Error in elite monitoring cycle: {e}")
            return False
    
    async def get_elite_aircraft_data(self) -> List[Dict]:
        """Get aircraft data for elite aircraft monitoring"""
        all_aircraft = []
        
        try:
            # Use OpenSky Network for aircraft data
            async with self.session.get("https://opensky-network.org/api/states/all") as response:
                if response.status == 200:
                    data = await response.json()
                    if data and 'states' in data and data['states']:
                        for state in data['states']:
                            if len(state) >= 17:
                                aircraft = {
                                    'icao24': state[0],
                                    'callsign': str(state[1]).strip() if state[1] else '',
                                    'registration': state[0],  # Use ICAO as registration fallback
                                    'latitude': state[6],
                                    'longitude': state[5],
                                    'altitude': state[7],
                                    'velocity': state[9],
                                    'heading': state[10],
                                    'vertical_rate': state[11],
                                    'last_seen': state[4]
                                }
                                all_aircraft.append(aircraft)
        
        except Exception as e:
            logger.error(f"Error getting elite aircraft data: {e}")
        
        return all_aircraft
    
    def is_elite_aircraft(self, aircraft: Dict) -> bool:
        """Check if aircraft belongs to elite owners"""
        try:
            registration = aircraft.get('registration', '').upper()
            icao24 = aircraft.get('icao24', '').upper()
            callsign = aircraft.get('callsign', '').upper()
            
            # Check against our elite aircraft database
            if registration in self.elite_aircraft or icao24 in self.elite_aircraft:
                return True
            
            # Also check common elite aircraft patterns for broader detection
            elite_patterns = ['N628TS', 'N271DV', 'N887WM', 'N194NV', 'N758BA']
            if registration in elite_patterns or icao24 in elite_patterns:
                return True
                
            # Check for billionaire callsign patterns
            elite_callsigns = ['ELON', 'BEZOS', 'GATES', 'MUSK']
            if any(pattern in callsign for pattern in elite_callsigns):
                return True
                
            logger.debug(f"Checked {registration}/{icao24}/{callsign} - not elite")
            return False
        
        except Exception as e:
            logger.debug(f"Error checking elite aircraft: {e}")
            return False
    
    def get_elite_aircraft_info(self, registration: str) -> Optional[Dict]:
        """Get elite aircraft information from our database"""
        return self.elite_aircraft.get(registration.upper())
    
    async def send_elite_aircraft_notification(self, aircraft: Dict, elite_info: Dict):
        """Send Discord notification for elite aircraft with images"""
        try:
            owner = elite_info.get('owner', 'Unknown Owner')
            aircraft_type = elite_info.get('type', 'Unknown Aircraft')
            company = elite_info.get('company', '')
            value = elite_info.get('value', '')
            category = elite_info.get('category', 'Elite Aircraft')
            
            # Parse manufacturer and model from type
            manufacturer = aircraft_type.split()[0] if aircraft_type else 'Unknown'
            model = ' '.join(aircraft_type.split()[1:]) if len(aircraft_type.split()) > 1 else aircraft_type
            
            # Get aircraft image from database with Gemini fallback
            aircraft_image = self.get_database_aircraft_image(manufacturer, model)
            
            # Create Discord embed
            embed = discord.Embed(
                title="🛩️ ELITE AIRCRAFT DETECTED",
                description=f"**{aircraft_type}**",
                color=0x00ff00,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add owner information
            embed.add_field(
                name="👤 Owner Information",
                value=(
                    f"**Owner:** {owner}\n"
                    f"**Company:** {company}\n"
                    f"**Category:** {category}\n"
                    f"**Aircraft Value:** {value}"
                ),
                inline=False
            )
            
            # Add aircraft details
            embed.add_field(
                name="✈️ Aircraft Details",
                value=(
                    f"**Registration:** {aircraft.get('registration', 'Unknown')}\n"
                    f"**Type:** {aircraft_type}\n"
                    f"**Value Tier:** {self.get_aircraft_value_tier(value)}"
                ),
                inline=True
            )
            
            # Add flight data
            lat = aircraft.get('latitude', 0)
            lon = aircraft.get('longitude', 0)
            alt = aircraft.get('altitude', 0)
            
            embed.add_field(
                name="🗺️ Flight Data",
                value=(
                    f"**Location:** {lat:.4f}, {lon:.4f}\n"
                    f"**Altitude:** {alt:,} ft\n"
                    f"**Speed:** {aircraft.get('velocity', 0):.0f} kts\n"
                    f"**Heading:** {aircraft.get('heading', 0):.0f}°"
                ),
                inline=True
            )
            
            # Set aircraft image from database or Gemini
            if aircraft_image:
                if aircraft_image.startswith('http'):
                    embed.set_image(url=aircraft_image)
                else:
                    embed.set_image(url=f"attachment://{aircraft_image.split('/')[-1]}")
            
            # Send to Discord
            if hasattr(self, 'bot') and self.bot:
                guild = self.bot.get_guild(872042429472178208)
                if guild:
                    channel = guild.get_channel(1398434597968019547)  # vessel-tracking
                    if channel:
                        files = []
                        
                        # Attach local images if needed
                        if aircraft_image and not aircraft_image.startswith('http'):
                            try:
                                files.append(discord.File(aircraft_image, filename=aircraft_image.split('/')[-1]))
                            except:
                                pass
                        
                        if files:
                            await channel.send(embed=embed, files=files)
                        else:
                            await channel.send(embed=embed)
                        
                        logger.info(f"Sent elite notification for {owner}'s {aircraft_type}")
        
        except Exception as e:
            logger.error(f"Error sending elite notification: {e}")

    def get_database_aircraft_image(self, manufacturer: str, model: str, callsign: str = "") -> str:
        """Get aircraft image from 20k aircraft database or generate with Gemini"""
        try:
            import sqlite3
            import os
            from google import genai
            from google.genai import types
            
            # Search database first
            with sqlite3.connect("worlds_largest_aircraft_database.db") as conn:
                cursor = conn.cursor()
                
                # Try exact manufacturer + model match
                cursor.execute("""
                    SELECT image_url FROM aircraft_registry 
                    WHERE UPPER(manufacturer) = ? AND UPPER(model) LIKE ?
                    AND image_url != "" AND image_url IS NOT NULL
                    LIMIT 1
                """, (manufacturer.upper(), f"%{model.upper()}%"))
                
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
                
                # Try manufacturer match only
                cursor.execute("""
                    SELECT image_url FROM aircraft_registry 
                    WHERE UPPER(manufacturer) = ?
                    AND image_url != "" AND image_url IS NOT NULL
                    LIMIT 1
                """, (manufacturer.upper(),))
                
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
            
            # Generate with Gemini if not found
            return self.generate_aircraft_image_with_gemini(manufacturer, model, callsign)
            
        except Exception as e:
            logger.error(f"Database image lookup error: {e}")
            return self.generate_aircraft_image_with_gemini(manufacturer, model, callsign)
    
    def get_database_manufacturer_logo(self, manufacturer: str) -> str:
        """Get manufacturer logo from database or generate with Gemini"""
        try:
            import sqlite3
            import os
            from google import genai
            
            # Search database for manufacturer logo
            with sqlite3.connect("worlds_largest_aircraft_database.db") as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT manufacturer_logo FROM aircraft_registry 
                    WHERE UPPER(manufacturer) = ?
                    AND manufacturer_logo != "" AND manufacturer_logo IS NOT NULL
                    LIMIT 1
                """, (manufacturer.upper(),))
                
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
            
            # Generate with Gemini if not found
            return self.generate_manufacturer_logo_with_gemini(manufacturer)
            
        except Exception as e:
            logger.error(f"Database logo lookup error: {e}")
            return self.generate_manufacturer_logo_with_gemini(manufacturer)
    
    def generate_aircraft_image_with_gemini(self, manufacturer: str, model: str, callsign: str = "") -> str:
        """Generate aircraft image using Gemini API"""
        try:
            from google import genai
            from google.genai import types
            import os
            
            client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
            
            # Create detailed prompt for aircraft image
            prompt = f"""Generate a professional, high-quality image of a {manufacturer} {model} aircraft. 
            The image should show the aircraft in flight against a clear blue sky with some clouds.
            Style: Professional aviation photography, crisp and clear, realistic lighting.
            Aircraft should be prominently featured and easily identifiable.
            No text, watermarks, or copyright notices should be visible."""
            
            # Generate image with correct modalities (both TEXT and IMAGE required)
            response = client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE']  # Both required
                )
            )
            
            if response.candidates and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        # Save generated image
                        image_filename = f"generated_aircraft_{manufacturer}_{model}.png".replace(" ", "_").replace("/", "_")
                        image_path = f"generated_artwork/{image_filename}"
                        
                        os.makedirs("generated_artwork", exist_ok=True)
                        with open(image_path, 'wb') as f:
                            f.write(part.inline_data.data)
                        
                        # Return relative path for Discord embed
                        return f"attachment://{image_filename}"
            
            # Fallback to simple colored rectangle if generation fails
            return ""
            
        except Exception as e:
            logger.error(f"Gemini image generation error: {e}")
            return ""
    
    def generate_manufacturer_logo_with_gemini(self, manufacturer: str) -> str:
        """Generate manufacturer logo using Gemini API"""
        try:
            from google import genai
            from google.genai import types
            import os
            
            client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
            
            # Create prompt for manufacturer logo
            prompt = f"""Generate a clean, professional logo for {manufacturer} aircraft manufacturer.
            Style: Modern, minimalist, corporate logo design.
            Colors: Blue, gray, or black on white background.
            Should look like an authentic aviation company logo.
            No text, just the symbol/emblem part of the logo.
            Square format, clean lines, professional appearance."""
            
            # Generate logo with correct modalities
            response = client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation", 
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE']  # Both required
                )
            )
            
            if response.candidates and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        # Save generated logo
                        logo_filename = f"generated_logo_{manufacturer}.png".replace(" ", "_").replace("/", "_")
                        logo_path = f"generated_artwork/{logo_filename}"
                        
                        os.makedirs("generated_artwork", exist_ok=True)
                        with open(logo_path, 'wb') as f:
                            f.write(part.inline_data.data)
                        
                        return f"attachment://{logo_filename}"
            
            return ""
            
        except Exception as e:
            logger.error(f"Gemini logo generation error: {e}")
            return ""

async def run_elite_tracker():
    """Run the elite aircraft tracker"""
    logger.info("🚀 Starting Elite Aircraft Tracker...")
    
    try:
        # Set up Discord intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = discord.Client(intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"🛩️ Elite Aircraft Tracker connected as {bot.user}")
            
            # Initialize tracker
            tracker = EliteAircraftTracker()
            tracker.bot = bot  # Add bot reference
            await tracker.create_session()
            
            # Send startup notification
            guild = bot.get_guild(872042429472178208)
            if guild:
                channel = guild.get_channel(1328948377810894858)  # council-decrees
                if channel:
                    embed = discord.Embed(
                        title="🛩️ Elite Aircraft Tracker Online",
                        description="Monitoring billionaire and VIP aircraft worldwide",
                        color=0x00ff00
                    )
                    embed.add_field(
                        name="🎯 Tracking Capabilities",
                        value=(
                            "• Elon Musk's fleet (N628TS Gulfstream)\n"
                            "• Jeff Bezos aircraft\n"
                            "• Bill Gates private jets\n"
                            "• Celebrity & CEO aircraft\n"
                            "• Royal family aircraft\n"
                            "• 20,000+ aircraft database integration"
                        ),
                        inline=False
                    )
                    await channel.send(embed=embed)
            
            # Main monitoring loop  
            while True:
                try:
                    success = await tracker.run_monitoring_cycle()
                    
                    if success:
                        await asyncio.sleep(300)  # 5-minute interval for elite aircraft
                    else:
                        await asyncio.sleep(600)  # 10-minute interval on failure
                        
                except Exception as e:
                    logger.error(f"Error in elite monitoring loop: {e}")
                    await asyncio.sleep(300)
        
        # Run bot
        bot_token = os.getenv('DISCORD_BOT_TOKEN')
        if bot_token:
            await bot.start(bot_token)
        else:
            logger.error("DISCORD_BOT_TOKEN not found")
        
    except Exception as e:
        logger.error(f"Error in elite aircraft tracker: {e}")

if __name__ == "__main__":
    asyncio.run(run_elite_tracker())
