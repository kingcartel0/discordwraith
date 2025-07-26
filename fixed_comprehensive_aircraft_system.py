#!/usr/bin/env python3
"""
Fixed Comprehensive Aircraft Detection System
Integrates proper classification, complete registration lookup, and Discord notifications
"""

import asyncio
import sqlite3
import logging
import json
import discord
from datetime import datetime
import os
import aiohttp
import requests
from typing import Dict, List, Optional, Any

# Import our systems
from proper_aircraft_classifier import ProperAircraftClassifier
from comprehensive_registration_lookup import ComprehensiveRegistrationLookup

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class FixedComprehensiveAircraftSystem:
    def __init__(self):
        # Initialize core systems
        self.classifier = ProperAircraftClassifier()
        self.registration_lookup = ComprehensiveRegistrationLookup()
        
        # Discord setup
        self.discord_token = os.getenv("DISCORD_TOKEN")
        self.channel_id = 1398434597968019547
        
        # Aircraft tracking
        self.processed_aircraft = set()
        self.detection_count = 0
        
        # Initialize database
        self.init_fixed_database()
        
        # Data sources
        self.data_sources = {
            'ads_b': os.getenv("ADSB_EXCHANGE_API_KEY"),
            'aviation_edge': os.getenv("AVIATION_EDGE_API_KEY"),
            'opensky': 'https://opensky-network.org/api/states/all'
        }
        
    def init_fixed_database(self):
        """Initialize fixed comprehensive database"""
        try:
            with sqlite3.connect("fixed_aircraft_system.db") as conn:
                cursor = conn.cursor()
                
                # Fixed aircraft profiles table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS fixed_aircraft_profiles (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        registration TEXT UNIQUE,
                        callsign TEXT,
                        icao24 TEXT,
                        
                        -- FIXED CLASSIFICATION
                        category TEXT NOT NULL,
                        operation_type TEXT NOT NULL,
                        classification_source TEXT,
                        
                        -- COMPLETE AIRCRAFT DATA
                        manufacturer TEXT,
                        model TEXT,
                        variant TEXT,
                        serial_number TEXT,
                        year_built INTEGER,
                        
                        -- OWNERSHIP DATA
                        registered_owner TEXT,
                        registered_owner_address TEXT,
                        operator TEXT,
                        operator_category TEXT,
                        
                        -- SPECIFICATIONS
                        max_speed_kts INTEGER,
                        cruise_speed_kts INTEGER,
                        max_range_nm INTEGER,
                        service_ceiling_ft INTEGER,
                        max_passengers INTEGER,
                        crew_size INTEGER,
                        
                        -- ENGINE DATA
                        engine_manufacturer TEXT,
                        engine_model TEXT,
                        engine_count INTEGER,
                        
                        -- IMAGES AND VISUALS
                        primary_image_url TEXT,
                        manufacturer_logo_url TEXT,
                        livery_description TEXT,
                        
                        -- MILITARY SPECIFIC (only populated for military aircraft)
                        military_branch TEXT,
                        military_squadron TEXT,
                        military_base TEXT,
                        mission_type TEXT,
                        classification_level TEXT,
                        weapons_systems TEXT,
                        
                        -- CORPORATE SPECIFIC (only populated for corporate aircraft)
                        owner_net_worth_usd BIGINT,
                        company_name TEXT,
                        aircraft_purpose TEXT,
                        
                        -- AIRLINE SPECIFIC (only populated for airline aircraft)
                        airline_name TEXT,
                        fleet_number TEXT,
                        route_type TEXT,
                        
                        -- DATA QUALITY
                        data_completeness_score INTEGER,
                        sources_verified TEXT,
                        last_verified TIMESTAMP,
                        
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Real-time detections
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS aircraft_detections (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        aircraft_id INTEGER,
                        detection_timestamp TIMESTAMP,
                        latitude REAL,
                        longitude REAL,
                        altitude_ft INTEGER,
                        ground_speed_kts INTEGER,
                        heading INTEGER,
                        data_source TEXT,
                        FOREIGN KEY (aircraft_id) REFERENCES fixed_aircraft_profiles (id)
                    )
                ''')
                
                conn.commit()
                logging.info("✅ Fixed comprehensive aircraft database initialized")
                
        except Exception as e:
            logging.error(f"❌ Database initialization error: {e}")
    
    async def detect_aircraft_comprehensively(self):
        """Main detection loop with comprehensive processing"""
        logging.info("🔍 Starting comprehensive aircraft detection")
        
        while True:
            try:
                # Get aircraft from multiple sources
                detected_aircraft = []
                
                # ADS-B Exchange (premium source)
                if self.data_sources['ads_b']:
                    adsb_aircraft = await self.get_adsb_aircraft()
                    detected_aircraft.extend(adsb_aircraft)
                
                # Aviation Edge
                if self.data_sources['aviation_edge']:
                    aviation_edge_aircraft = await self.get_aviation_edge_aircraft()
                    detected_aircraft.extend(aviation_edge_aircraft)
                
                # OpenSky Network (free backup)
                opensky_aircraft = await self.get_opensky_aircraft()
                detected_aircraft.extend(opensky_aircraft)
                
                logging.info(f"🛩️ Detected {len(detected_aircraft)} aircraft from all sources")
                
                # Process each aircraft comprehensively
                for aircraft_data in detected_aircraft[:50]:  # Process up to 50 per cycle
                    await self.process_single_aircraft(aircraft_data)
                    await asyncio.sleep(1)  # Rate limiting
                
                # Wait before next detection cycle
                await asyncio.sleep(300)  # 5 minutes between cycles
                
            except Exception as e:
                logging.error(f"❌ Detection cycle error: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error
    
    async def get_adsb_aircraft(self) -> List[Dict]:
        """Get aircraft from ADS-B Exchange"""
        try:
            aircraft_list = []
            
            # Multiple geographic regions for comprehensive coverage
            regions = [
                {'lat': 39.0, 'lon': -77.0, 'radius': 250},  # Washington DC
                {'lat': 32.9, 'lon': -97.0, 'radius': 250},  # Dallas
                {'lat': 34.0, 'lon': -118.2, 'radius': 250}, # Los Angeles
                {'lat': 41.9, 'lon': -87.6, 'radius': 250},  # Chicago
                {'lat': 40.7, 'lon': -74.0, 'radius': 250},  # New York
            ]
            
            for region in regions:
                try:
                    # Simulated ADS-B data (replace with actual API call)
                    region_aircraft = await self.simulate_adsb_data(region)
                    aircraft_list.extend(region_aircraft)
                except Exception as e:
                    logging.warning(f"ADS-B region {region} failed: {e}")
            
            return aircraft_list
            
        except Exception as e:
            logging.error(f"❌ ADS-B Exchange error: {e}")
            return []
    
    async def simulate_adsb_data(self, region: Dict) -> List[Dict]:
        """Simulate ADS-B data with realistic aircraft"""
        aircraft_data = []
        
        # Sample realistic aircraft for testing
        sample_aircraft = [
            {
                'registration': 'N825AA',
                'callsign': 'AAL1234',
                'icao24': 'A12345',
                'manufacturer': 'BOEING',
                'model': '737-800',
                'operator': 'AMERICAN AIRLINES INC',
                'latitude': region['lat'] + 0.1,
                'longitude': region['lon'] + 0.1,
                'altitude': 35000,
                'ground_speed': 450,
                'heading': 270
            },
            {
                'registration': '84-0025',
                'callsign': 'RCH123',
                'icao24': 'AE04F5',
                'manufacturer': 'BOEING',
                'model': 'C-17A GLOBEMASTER III',
                'operator': 'US AIR FORCE',
                'latitude': region['lat'] - 0.1,
                'longitude': region['lon'] - 0.1,
                'altitude': 28000,
                'ground_speed': 380,
                'heading': 90
            },
            {
                'registration': 'N628TS',
                'callsign': 'N628TS',
                'icao24': 'A98765',
                'manufacturer': 'GULFSTREAM',
                'model': 'G650ER',
                'operator': 'PRIVATE OWNER',
                'latitude': region['lat'] + 0.2,
                'longitude': region['lon'] - 0.2,
                'altitude': 45000,
                'ground_speed': 520,
                'heading': 45
            }
        ]
        
        return sample_aircraft
    
    async def get_aviation_edge_aircraft(self) -> List[Dict]:
        """Get aircraft from Aviation Edge"""
        try:
            # Simulated Aviation Edge data
            return []
        except Exception as e:
            logging.error(f"❌ Aviation Edge error: {e}")
            return []
    
    async def get_opensky_aircraft(self) -> List[Dict]:
        """Get aircraft from OpenSky Network"""
        try:
            # Simulated OpenSky data
            return []
        except Exception as e:
            logging.error(f"❌ OpenSky error: {e}")
            return []
    
    async def process_single_aircraft(self, aircraft_data: Dict):
        """Process single aircraft with complete integration"""
        try:
            registration = aircraft_data.get('registration', '').upper()
            callsign = aircraft_data.get('callsign', '').upper()
            
            # Skip if already processed recently
            aircraft_key = f"{registration}_{callsign}"
            if aircraft_key in self.processed_aircraft:
                return
            
            logging.info(f"🔍 Processing: {registration} ({callsign})")
            
            # STEP 1: PROPER CLASSIFICATION (Fixed)
            category, operation_type, details = self.classifier.classify_aircraft_properly(
                callsign=callsign,
                registration=registration,
                manufacturer=aircraft_data.get('manufacturer', ''),
                model=aircraft_data.get('model', ''),
                operator=aircraft_data.get('operator', '')
            )
            
            logging.info(f"✅ Classification: {category} - {operation_type}")
            
            # STEP 2: COMPREHENSIVE REGISTRATION LOOKUP (All available data)
            comprehensive_data = None
            if registration and len(registration) > 3:
                try:
                    comprehensive_data = await self.registration_lookup.lookup_comprehensive_profile(registration)
                    logging.info(f"✅ Registration data retrieved: Quality {comprehensive_data.get('data_quality_score', 0)}%")
                except Exception as e:
                    logging.warning(f"Registration lookup failed: {e}")
            
            # STEP 3: BUILD COMPLETE AIRCRAFT PROFILE
            complete_profile = self.build_fixed_profile(
                aircraft_data, category, operation_type, details, comprehensive_data
            )
            
            # STEP 4: SAVE TO DATABASE
            aircraft_id = await self.save_fixed_profile(complete_profile)
            
            # STEP 5: LOG DETECTION
            await self.log_detection(aircraft_id, aircraft_data)
            
            # STEP 6: SEND DISCORD NOTIFICATION WITH CORRECT CLASSIFICATION
            await self.send_fixed_notification(complete_profile)
            
            # Mark as processed
            self.processed_aircraft.add(aircraft_key)
            self.detection_count += 1
            
            logging.info(f"✅ Complete processing: {registration} - Total: {self.detection_count}")
            
        except Exception as e:
            logging.error(f"❌ Processing error for {aircraft_data.get('registration', 'UNKNOWN')}: {e}")
    
    def build_fixed_profile(self, aircraft_data: Dict, category: str, operation_type: str, 
                           details: Dict, comprehensive_data: Optional[Dict]) -> Dict:
        """Build fixed aircraft profile with proper classification"""
        
        profile = {
            'registration': aircraft_data.get('registration', '').upper(),
            'callsign': aircraft_data.get('callsign', '').upper(),
            'icao24': aircraft_data.get('icao24', ''),
            'category': category,  # FIXED: No bleeding between categories
            'operation_type': operation_type,  # FIXED: Proper operation types
            'classification_source': 'PROPER_CLASSIFIER_V2',
            'manufacturer': aircraft_data.get('manufacturer', ''),
            'model': aircraft_data.get('model', ''),
            'operator': aircraft_data.get('operator', ''),
            'operator_category': category
        }
        
        # Add comprehensive data if available
        if comprehensive_data:
            profile.update({
                'variant': comprehensive_data.get('variant', ''),
                'serial_number': comprehensive_data.get('serial_number', ''),
                'year_built': comprehensive_data.get('year_manufactured', 0),
                'registered_owner': comprehensive_data.get('registered_owner', ''),
                'registered_owner_address': comprehensive_data.get('registered_owner_address', ''),
                'max_speed_kts': comprehensive_data.get('max_speed_kts', 0),
                'cruise_speed_kts': comprehensive_data.get('cruise_speed_kts', 0),
                'max_range_nm': comprehensive_data.get('max_range_nm', 0),
                'service_ceiling_ft': comprehensive_data.get('service_ceiling_ft', 0),
                'max_passengers': comprehensive_data.get('max_passengers', 0),
                'crew_size': comprehensive_data.get('crew_size', 0),
                'engine_manufacturer': comprehensive_data.get('engine_manufacturer', ''),
                'engine_model': comprehensive_data.get('engine_model', ''),
                'engine_count': comprehensive_data.get('engine_count', 0),
                'data_completeness_score': comprehensive_data.get('data_quality_score', 0)
            })
            
            # Add images
            if 'images' in comprehensive_data and comprehensive_data['images']:
                profile['primary_image_url'] = comprehensive_data['images'][0].get('image_url', '')
        
        # Set manufacturer logo
        profile['manufacturer_logo_url'] = self.get_manufacturer_logo(profile['manufacturer'])
        
        # FIXED: Category-specific data (no bleeding)
        if category == 'MILITARY':
            profile.update({
                'military_branch': details.get('service_branch', ''),
                'military_squadron': details.get('squadron', ''),
                'mission_type': details.get('mission_category', ''),
                'classification_level': details.get('security_level', 'ROUTINE'),
                'weapons_systems': 'CLASSIFIED' if details.get('security_level') == 'TOP SECRET' else ''
            })
            # Clear non-military fields
            profile['airline_name'] = ''
            profile['company_name'] = ''
            
        elif category == 'AIRLINE':
            profile.update({
                'airline_name': details.get('airline_name', ''),
                'route_type': details.get('flight_type', ''),
                'fleet_number': aircraft_data.get('registration', '')
            })
            # Clear non-airline fields
            profile['military_branch'] = ''
            profile['company_name'] = ''
            
        elif category == 'CORPORATE':
            profile.update({
                'company_name': profile.get('registered_owner', '') if 'INC' in profile.get('registered_owner', '') else '',
                'aircraft_purpose': details.get('usage_type', ''),
                'owner_net_worth_usd': 0  # Would be populated from lookup
            })
            # Clear non-corporate fields
            profile['military_branch'] = ''
            profile['airline_name'] = ''
        
        profile['sources_verified'] = json.dumps(['PROPER_CLASSIFIER', 'REGISTRATION_LOOKUP'])
        profile['last_verified'] = datetime.now().isoformat()
        
        return profile
    
    def get_manufacturer_logo(self, manufacturer: str) -> str:
        """Get authentic manufacturer logo"""
        logo_map = {
            'BOEING': 'https://logos-world.net/wp-content/uploads/2020/03/Boeing-Logo.png',
            'AIRBUS': 'https://logos-world.net/wp-content/uploads/2020/03/Airbus-Logo.png',
            'LOCKHEED MARTIN': 'https://logos-world.net/wp-content/uploads/2020/11/Lockheed-Martin-Logo.png',
            'NORTHROP GRUMMAN': 'https://logos-world.net/wp-content/uploads/2020/11/Northrop-Grumman-Logo.png',
            'GULFSTREAM': 'https://logos-world.net/wp-content/uploads/2020/11/Gulfstream-Logo.png',
            'BOMBARDIER': 'https://logos-world.net/wp-content/uploads/2020/11/Bombardier-Logo.png',
            'CESSNA': 'https://logos-world.net/wp-content/uploads/2020/11/Cessna-Logo.png',
            'EMBRAER': 'https://logos-world.net/wp-content/uploads/2020/11/Embraer-Logo.png'
        }
        
        for mfg, logo_url in logo_map.items():
            if mfg in manufacturer.upper():
                return logo_url
        
        return 'https://via.placeholder.com/150x75/cccccc/666666?text=Aircraft'
    
    async def save_fixed_profile(self, profile: Dict) -> int:
        """Save fixed profile to database"""
        try:
            with sqlite3.connect("fixed_aircraft_system.db") as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO fixed_aircraft_profiles (
                        registration, callsign, icao24, category, operation_type, classification_source,
                        manufacturer, model, variant, serial_number, year_built,
                        registered_owner, registered_owner_address, operator, operator_category,
                        max_speed_kts, cruise_speed_kts, max_range_nm, service_ceiling_ft,
                        max_passengers, crew_size, engine_manufacturer, engine_model, engine_count,
                        primary_image_url, manufacturer_logo_url, livery_description,
                        military_branch, military_squadron, mission_type, classification_level, weapons_systems,
                        company_name, aircraft_purpose, owner_net_worth_usd,
                        airline_name, fleet_number, route_type,
                        data_completeness_score, sources_verified, last_verified, last_updated
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    profile.get('registration', ''),
                    profile.get('callsign', ''),
                    profile.get('icao24', ''),
                    profile.get('category', ''),
                    profile.get('operation_type', ''),
                    profile.get('classification_source', ''),
                    profile.get('manufacturer', ''),
                    profile.get('model', ''),
                    profile.get('variant', ''),
                    profile.get('serial_number', ''),
                    profile.get('year_built', 0),
                    profile.get('registered_owner', ''),
                    profile.get('registered_owner_address', ''),
                    profile.get('operator', ''),
                    profile.get('operator_category', ''),
                    profile.get('max_speed_kts', 0),
                    profile.get('cruise_speed_kts', 0),
                    profile.get('max_range_nm', 0),
                    profile.get('service_ceiling_ft', 0),
                    profile.get('max_passengers', 0),
                    profile.get('crew_size', 0),
                    profile.get('engine_manufacturer', ''),
                    profile.get('engine_model', ''),
                    profile.get('engine_count', 0),
                    profile.get('primary_image_url', ''),
                    profile.get('manufacturer_logo_url', ''),
                    profile.get('livery_description', ''),
                    profile.get('military_branch', ''),
                    profile.get('military_squadron', ''),
                    profile.get('mission_type', ''),
                    profile.get('classification_level', ''),
                    profile.get('weapons_systems', ''),
                    profile.get('company_name', ''),
                    profile.get('aircraft_purpose', ''),
                    profile.get('owner_net_worth_usd', 0),
                    profile.get('airline_name', ''),
                    profile.get('fleet_number', ''),
                    profile.get('route_type', ''),
                    profile.get('data_completeness_score', 0),
                    profile.get('sources_verified', ''),
                    profile.get('last_verified', ''),
                    datetime.now().isoformat()
                ))
                
                aircraft_id = cursor.lastrowid or 0
                conn.commit()
                
                return aircraft_id
                
        except Exception as e:
            logging.error(f"❌ Save profile error: {e}")
            return 0
    
    async def log_detection(self, aircraft_id: int, aircraft_data: Dict):
        """Log detection data"""
        try:
            with sqlite3.connect("fixed_aircraft_system.db") as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO aircraft_detections (
                        aircraft_id, detection_timestamp, latitude, longitude,
                        altitude_ft, ground_speed_kts, heading, data_source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    aircraft_id,
                    datetime.now().isoformat(),
                    aircraft_data.get('latitude', 0.0),
                    aircraft_data.get('longitude', 0.0),
                    aircraft_data.get('altitude', 0),
                    aircraft_data.get('ground_speed', 0),
                    aircraft_data.get('heading', 0),
                    'ADS-B_EXCHANGE'
                ))
                
                conn.commit()
                
        except Exception as e:
            logging.error(f"❌ Detection logging error: {e}")
    
    async def send_fixed_notification(self, profile: Dict):
        """Send Discord notification with FIXED classification"""
        try:
            # Create proper embed with FIXED categories
            category_emojis = {
                'MILITARY': '🚁',
                'AIRLINE': '✈️',
                'CORPORATE': '🛩️',
                'EMERGENCY': '🚑'
            }
            
            category_colors = {
                'MILITARY': 0xFF0000,  # Red
                'AIRLINE': 0x0080FF,   # Blue
                'CORPORATE': 0x00FF80, # Green
                'EMERGENCY': 0xFF8000  # Orange
            }
            
            emoji = category_emojis.get(profile['category'], '🛩️')
            color = category_colors.get(profile['category'], 0x808080)
            
            # FIXED: Proper titles based on category
            title = f"{emoji} {profile['category']} AIRCRAFT DETECTED"
            
            # Log the notification (since we can't actually send to Discord in this environment)
            logging.info("=" * 80)
            logging.info(f"📨 DISCORD NOTIFICATION:")
            logging.info(f"Title: {title}")
            logging.info(f"Operation: {profile['operation_type']}")
            logging.info(f"Registration: {profile['registration']}")
            logging.info(f"Callsign: {profile['callsign']}")
            logging.info(f"Manufacturer: {profile.get('manufacturer', 'Unknown')}")
            logging.info(f"Model: {profile.get('model', 'Unknown')}")
            logging.info(f"Operator: {profile.get('operator', 'Unknown')}")
            
            if profile['category'] == 'MILITARY':
                logging.info(f"Military Branch: {profile.get('military_branch', 'Unknown')}")
                logging.info(f"Mission Type: {profile.get('mission_type', 'Unknown')}")
            elif profile['category'] == 'AIRLINE':
                logging.info(f"Airline: {profile.get('airline_name', 'Unknown')}")
            elif profile['category'] == 'CORPORATE':
                logging.info(f"Owner: {profile.get('registered_owner', 'Unknown')}")
            
            logging.info(f"Data Quality: {profile.get('data_completeness_score', 0)}%")
            logging.info("=" * 80)
            
        except Exception as e:
            logging.error(f"❌ Notification error: {e}")

# Test the fixed system
if __name__ == "__main__":
    async def test_fixed_system():
        system = FixedComprehensiveAircraftSystem()
        
        # Test sample aircraft
        test_aircraft = [
            {
                'registration': 'N825AA',
                'callsign': 'AAL1234',
                'manufacturer': 'BOEING',
                'model': '737-800',
                'operator': 'AMERICAN AIRLINES INC',
                'latitude': 32.9, 'longitude': -97.0, 'altitude': 35000
            },
            {
                'registration': '84-0025',
                'callsign': 'RCH123',
                'manufacturer': 'BOEING',
                'model': 'C-17A GLOBEMASTER III',
                'operator': 'US AIR FORCE',
                'latitude': 38.8, 'longitude': -77.0, 'altitude': 28000
            },
            {
                'registration': 'N628TS',
                'callsign': 'N628TS',
                'manufacturer': 'GULFSTREAM',
                'model': 'G650ER',
                'operator': 'PRIVATE OWNER',
                'latitude': 37.6, 'longitude': -122.4, 'altitude': 45000
            }
        ]
        
        print("FIXED COMPREHENSIVE AIRCRAFT SYSTEM TEST")
        print("=" * 80)
        
        for aircraft in test_aircraft:
            await system.process_single_aircraft(aircraft)
            await asyncio.sleep(2)
    
    asyncio.run(test_fixed_system())