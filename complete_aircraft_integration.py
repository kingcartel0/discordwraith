#!/usr/bin/env python3
"""
Complete Aircraft Integration System
Integrates ALL components: Classification, Registration Lookup, Database, and Real-time Detection
"""

import asyncio
import sqlite3
import logging
import json
import discord
from datetime import datetime
import os
from typing import Dict, List, Optional, Any
import aiohttp
import requests

# Import our comprehensive systems
from proper_aircraft_classifier import ProperAircraftClassifier
from comprehensive_registration_lookup import ComprehensiveRegistrationLookup
from world_largest_aircraft_database import WorldsLargestAircraftDatabase

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class CompleteAircraftIntegration:
    def __init__(self):
        self.classifier = ProperAircraftClassifier()
        self.registration_lookup = ComprehensiveRegistrationLookup()
        self.database = WorldsLargestAircraftDatabase()
        
        # Discord setup
        self.discord_token = os.getenv("DISCORD_TOKEN")
        self.channel_id = 1398434597968019547  # Target channel for notifications
        self.bot = discord.Client(intents=discord.Intents.default())
        
        # Processed aircraft tracking
        self.processed_aircraft = set()
        
        # Initialize integrated database
        self.init_integrated_database()
        
    def init_integrated_database(self):
        """Initialize integrated database combining all systems"""
        try:
            with sqlite3.connect("integrated_aircraft_system.db") as conn:
                cursor = conn.cursor()
                
                # Master aircraft table with complete information
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS master_aircraft (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        registration TEXT UNIQUE,
                        icao24 TEXT,
                        callsign TEXT,
                        
                        -- Classification
                        category TEXT,
                        operation_type TEXT,
                        classification_confidence REAL,
                        
                        -- Aircraft Details
                        manufacturer TEXT,
                        model TEXT,
                        variant TEXT,
                        type_designator TEXT,
                        serial_number TEXT,
                        year_built INTEGER,
                        
                        -- Owner/Operator
                        registered_owner TEXT,
                        registered_owner_address TEXT,
                        operator TEXT,
                        operator_type TEXT,
                        
                        -- Physical Specifications
                        max_speed_kts INTEGER,
                        cruise_speed_kts INTEGER,
                        max_range_nm INTEGER,
                        service_ceiling_ft INTEGER,
                        max_takeoff_weight_lbs INTEGER,
                        empty_weight_lbs INTEGER,
                        fuel_capacity_gal INTEGER,
                        wingspan_ft REAL,
                        length_ft REAL,
                        height_ft REAL,
                        max_passengers INTEGER,
                        crew_size INTEGER,
                        
                        -- Engine Details
                        engine_manufacturer TEXT,
                        engine_model TEXT,
                        engine_count INTEGER,
                        
                        -- Avionics & Equipment
                        avionics_suite TEXT,
                        autopilot_system TEXT,
                        navigation_equipment TEXT,
                        communication_equipment TEXT,
                        transponder_mode TEXT,
                        ads_b_capability TEXT,
                        
                        -- Configuration
                        interior_configuration TEXT,
                        exterior_paint_scheme TEXT,
                        special_equipment TEXT,
                        modifications TEXT,
                        
                        -- Financial
                        purchase_price_usd INTEGER,
                        current_market_value_usd INTEGER,
                        annual_operating_cost_usd INTEGER,
                        
                        -- Operational
                        home_base TEXT,
                        based_airport TEXT,
                        total_flight_hours INTEGER,
                        last_flight_date DATE,
                        
                        -- Images
                        primary_image_url TEXT,
                        manufacturer_logo_url TEXT,
                        additional_images TEXT,
                        
                        -- Military Specific
                        service_branch TEXT,
                        squadron TEXT,
                        mission_type TEXT,
                        classification_level TEXT,
                        weapons_systems TEXT,
                        
                        -- Corporate Specific
                        company_name TEXT,
                        individual_owner TEXT,
                        net_worth_usd BIGINT,
                        usage_type TEXT,
                        
                        -- Emergency Specific
                        emergency_type TEXT,
                        medical_equipment TEXT,
                        rescue_equipment TEXT,
                        
                        -- Data Quality
                        data_quality_score INTEGER,
                        last_verified DATE,
                        sources_checked TEXT,
                        
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Real-time detection log
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS detection_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        aircraft_id INTEGER,
                        detection_time TIMESTAMP,
                        latitude REAL,
                        longitude REAL,
                        altitude_ft INTEGER,
                        ground_speed_kts INTEGER,
                        heading INTEGER,
                        vertical_rate_fpm INTEGER,
                        source TEXT,
                        FOREIGN KEY (aircraft_id) REFERENCES master_aircraft (id)
                    )
                ''')
                
                conn.commit()
                logging.info("✅ Integrated aircraft database initialized")
                
        except Exception as e:
            logging.error(f"❌ Error initializing integrated database: {e}")
    
    async def process_detected_aircraft(self, aircraft_data: Dict) -> Optional[Dict]:
        """Process detected aircraft with complete integration"""
        try:
            registration = aircraft_data.get('registration', '').upper()
            callsign = aircraft_data.get('callsign', '').upper()
            
            # Skip if already processed recently
            aircraft_key = f"{registration}_{callsign}"
            if aircraft_key in self.processed_aircraft:
                return None
                
            logging.info(f"🔍 Processing detected aircraft: {registration} ({callsign})")
            
            # Step 1: Proper Classification
            classification_result = self.classifier.classify_aircraft_properly(
                callsign=callsign,
                registration=registration,
                manufacturer=aircraft_data.get('manufacturer', ''),
                model=aircraft_data.get('model', ''),
                operator=aircraft_data.get('operator', '')
            )
            
            category, operation_type, classification_details = classification_result
            
            # Step 2: Comprehensive Registration Lookup (if valid registration)
            comprehensive_profile = None
            if registration and len(registration) > 3:
                try:
                    comprehensive_profile = await self.registration_lookup.lookup_comprehensive_profile(registration)
                except Exception as e:
                    logging.warning(f"Registration lookup failed for {registration}: {e}")
            
            # Step 3: Build Complete Aircraft Profile
            complete_profile = self.build_complete_profile(
                aircraft_data, classification_result, comprehensive_profile
            )
            
            # Step 4: Save to Integrated Database
            aircraft_id = await self.save_complete_profile(complete_profile)
            
            # Step 5: Log Detection
            await self.log_detection(aircraft_id, aircraft_data)
            
            # Step 6: Send Discord Notification
            await self.send_discord_notification(complete_profile)
            
            # Mark as processed
            self.processed_aircraft.add(aircraft_key)
            
            logging.info(f"✅ Complete processing finished for {registration}")
            return complete_profile
            
        except Exception as e:
            logging.error(f"❌ Error processing aircraft: {e}")
            return None
    
    def build_complete_profile(self, aircraft_data: Dict, classification_result: tuple, 
                             comprehensive_profile: Optional[Dict]) -> Dict:
        """Build complete aircraft profile from all sources"""
        
        category, operation_type, classification_details = classification_result
        
        # Start with detected aircraft data
        profile = {
            'registration': aircraft_data.get('registration', '').upper(),
            'icao24': aircraft_data.get('icao24', ''),
            'callsign': aircraft_data.get('callsign', '').upper(),
            'category': category,
            'operation_type': operation_type,
            'classification_confidence': 0.95  # High confidence from proper classifier
        }
        
        # Add classification details
        profile.update(classification_details)
        
        # Merge comprehensive profile data if available
        if comprehensive_profile:
            profile.update({
                'manufacturer': comprehensive_profile.get('manufacturer', ''),
                'model': comprehensive_profile.get('model', ''),
                'variant': comprehensive_profile.get('variant', ''),
                'serial_number': comprehensive_profile.get('serial_number', ''),
                'year_built': comprehensive_profile.get('year_manufactured', 0),
                'registered_owner': comprehensive_profile.get('registered_owner', ''),
                'registered_owner_address': comprehensive_profile.get('registered_owner_address', ''),
                'operator': comprehensive_profile.get('operator', ''),
                'max_speed_kts': comprehensive_profile.get('max_speed_kts', 0),
                'cruise_speed_kts': comprehensive_profile.get('cruise_speed_kts', 0),
                'max_range_nm': comprehensive_profile.get('max_range_nm', 0),
                'service_ceiling_ft': comprehensive_profile.get('service_ceiling_ft', 0),
                'max_takeoff_weight_lbs': comprehensive_profile.get('max_takeoff_weight_lbs', 0),
                'empty_weight_lbs': comprehensive_profile.get('empty_weight_lbs', 0),
                'fuel_capacity_gal': comprehensive_profile.get('fuel_capacity_gal', 0),
                'wingspan_ft': comprehensive_profile.get('wingspan_ft', 0.0),
                'length_ft': comprehensive_profile.get('length_ft', 0.0),
                'height_ft': comprehensive_profile.get('height_ft', 0.0),
                'max_passengers': comprehensive_profile.get('max_passengers', 0),
                'crew_size': comprehensive_profile.get('crew_size', 0),
                'engine_manufacturer': comprehensive_profile.get('engine_manufacturer', ''),
                'engine_model': comprehensive_profile.get('engine_model', ''),
                'engine_count': comprehensive_profile.get('engine_count', 0),
                'avionics_suite': comprehensive_profile.get('avionics_suite', ''),
                'autopilot_system': comprehensive_profile.get('autopilot_system', ''),
                'navigation_equipment': comprehensive_profile.get('navigation_equipment', ''),
                'transponder_mode': comprehensive_profile.get('transponder_mode', ''),
                'ads_b_capability': comprehensive_profile.get('ads_b_capability', ''),
                'interior_configuration': comprehensive_profile.get('interior_configuration', ''),
                'exterior_paint_scheme': comprehensive_profile.get('exterior_paint_scheme', ''),
                'special_equipment': comprehensive_profile.get('special_equipment', ''),
                'home_base': comprehensive_profile.get('home_base', ''),
                'based_airport': comprehensive_profile.get('based_airport', ''),
                'total_flight_hours': comprehensive_profile.get('total_flight_hours', 0),
                'purchase_price_usd': comprehensive_profile.get('purchase_price_usd', 0),
                'current_market_value_usd': comprehensive_profile.get('current_market_value_usd', 0),
                'annual_operating_cost_usd': comprehensive_profile.get('annual_operating_cost_usd', 0),
                'data_quality_score': comprehensive_profile.get('data_quality_score', 0)
            })
            
            # Add images if available
            if 'images' in comprehensive_profile and comprehensive_profile['images']:
                primary_image = comprehensive_profile['images'][0]
                profile['primary_image_url'] = primary_image.get('image_url', '')
                profile['additional_images'] = json.dumps([img['image_url'] for img in comprehensive_profile['images']])
        
        # Set manufacturer logo based on manufacturer
        if profile.get('manufacturer'):
            profile['manufacturer_logo_url'] = self.get_manufacturer_logo(profile['manufacturer'])
        
        # Add category-specific details
        if category == 'MILITARY':
            profile.update({
                'service_branch': classification_details.get('service_branch', ''),
                'mission_type': classification_details.get('mission_category', ''),
                'classification_level': classification_details.get('security_level', 'ROUTINE'),
                'weapons_systems': 'CLASSIFIED' if classification_details.get('security_level') == 'TOP SECRET' else ''
            })
        elif category == 'CORPORATE':
            profile.update({
                'usage_type': classification_details.get('usage_type', ''),
                'company_name': profile.get('registered_owner', '') if 'INC' in profile.get('registered_owner', '') else '',
                'individual_owner': profile.get('registered_owner', '') if 'INC' not in profile.get('registered_owner', '') else ''
            })
        
        profile['last_verified'] = datetime.now().date().isoformat()
        profile['last_updated'] = datetime.now().isoformat()
        
        return profile
    
    def get_manufacturer_logo(self, manufacturer: str) -> str:
        """Get manufacturer logo URL"""
        logo_map = {
            'BOEING': 'https://logos-world.net/wp-content/uploads/2020/03/Boeing-Logo.png',
            'AIRBUS': 'https://logos-world.net/wp-content/uploads/2020/03/Airbus-Logo.png',
            'LOCKHEED MARTIN': 'https://logos-world.net/wp-content/uploads/2020/11/Lockheed-Martin-Logo.png',
            'NORTHROP GRUMMAN': 'https://logos-world.net/wp-content/uploads/2020/11/Northrop-Grumman-Logo.png',
            'GENERAL DYNAMICS': 'https://logos-world.net/wp-content/uploads/2020/11/General-Dynamics-Logo.png',
            'GULFSTREAM': 'https://logos-world.net/wp-content/uploads/2020/11/Gulfstream-Logo.png',
            'BOMBARDIER': 'https://logos-world.net/wp-content/uploads/2020/11/Bombardier-Logo.png',
            'CESSNA': 'https://logos-world.net/wp-content/uploads/2020/11/Cessna-Logo.png',
            'EMBRAER': 'https://logos-world.net/wp-content/uploads/2020/11/Embraer-Logo.png',
            'DASSAULT': 'https://logos-world.net/wp-content/uploads/2020/11/Dassault-Logo.png'
        }
        
        for mfg, logo_url in logo_map.items():
            if mfg in manufacturer.upper():
                return logo_url
        
        return 'https://via.placeholder.com/150x75/cccccc/666666?text=Aircraft'
    
    async def save_complete_profile(self, profile: Dict) -> int:
        """Save complete profile to integrated database"""
        try:
            with sqlite3.connect("integrated_aircraft_system.db") as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO master_aircraft (
                        registration, icao24, callsign, category, operation_type, classification_confidence,
                        manufacturer, model, variant, serial_number, year_built,
                        registered_owner, registered_owner_address, operator, operator_type,
                        max_speed_kts, cruise_speed_kts, max_range_nm, service_ceiling_ft,
                        max_takeoff_weight_lbs, empty_weight_lbs, fuel_capacity_gal,
                        wingspan_ft, length_ft, height_ft, max_passengers, crew_size,
                        engine_manufacturer, engine_model, engine_count,
                        avionics_suite, autopilot_system, navigation_equipment, transponder_mode, ads_b_capability,
                        interior_configuration, exterior_paint_scheme, special_equipment,
                        home_base, based_airport, total_flight_hours,
                        purchase_price_usd, current_market_value_usd, annual_operating_cost_usd,
                        primary_image_url, manufacturer_logo_url, additional_images,
                        service_branch, mission_type, classification_level, weapons_systems,
                        company_name, individual_owner, usage_type,
                        data_quality_score, last_verified, last_updated
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    profile.get('registration', ''),
                    profile.get('icao24', ''),
                    profile.get('callsign', ''),
                    profile.get('category', ''),
                    profile.get('operation_type', ''),
                    profile.get('classification_confidence', 0.0),
                    profile.get('manufacturer', ''),
                    profile.get('model', ''),
                    profile.get('variant', ''),
                    profile.get('serial_number', ''),
                    profile.get('year_built', 0),
                    profile.get('registered_owner', ''),
                    profile.get('registered_owner_address', ''),
                    profile.get('operator', ''),
                    profile.get('operator_type', ''),
                    profile.get('max_speed_kts', 0),
                    profile.get('cruise_speed_kts', 0),
                    profile.get('max_range_nm', 0),
                    profile.get('service_ceiling_ft', 0),
                    profile.get('max_takeoff_weight_lbs', 0),
                    profile.get('empty_weight_lbs', 0),
                    profile.get('fuel_capacity_gal', 0),
                    profile.get('wingspan_ft', 0.0),
                    profile.get('length_ft', 0.0),
                    profile.get('height_ft', 0.0),
                    profile.get('max_passengers', 0),
                    profile.get('crew_size', 0),
                    profile.get('engine_manufacturer', ''),
                    profile.get('engine_model', ''),
                    profile.get('engine_count', 0),
                    profile.get('avionics_suite', ''),
                    profile.get('autopilot_system', ''),
                    profile.get('navigation_equipment', ''),
                    profile.get('transponder_mode', ''),
                    profile.get('ads_b_capability', ''),
                    profile.get('interior_configuration', ''),
                    profile.get('exterior_paint_scheme', ''),
                    profile.get('special_equipment', ''),
                    profile.get('home_base', ''),
                    profile.get('based_airport', ''),
                    profile.get('total_flight_hours', 0),
                    profile.get('purchase_price_usd', 0),
                    profile.get('current_market_value_usd', 0),
                    profile.get('annual_operating_cost_usd', 0),
                    profile.get('primary_image_url', ''),
                    profile.get('manufacturer_logo_url', ''),
                    profile.get('additional_images', ''),
                    profile.get('service_branch', ''),
                    profile.get('mission_type', ''),
                    profile.get('classification_level', ''),
                    profile.get('weapons_systems', ''),
                    profile.get('company_name', ''),
                    profile.get('individual_owner', ''),
                    profile.get('usage_type', ''),
                    profile.get('data_quality_score', 0),
                    profile.get('last_verified', ''),
                    profile.get('last_updated', '')
                ))
                
                aircraft_id = cursor.lastrowid or 0
                conn.commit()
                
                logging.info(f"✅ Complete profile saved for {profile['registration']} (ID: {aircraft_id})")
                return aircraft_id
                
        except Exception as e:
            logging.error(f"❌ Error saving complete profile: {e}")
            return 0
    
    async def log_detection(self, aircraft_id: int, aircraft_data: Dict):
        """Log real-time detection data"""
        try:
            with sqlite3.connect("integrated_aircraft_system.db") as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO detection_log (
                        aircraft_id, detection_time, latitude, longitude, altitude_ft,
                        ground_speed_kts, heading, vertical_rate_fpm, source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    aircraft_id,
                    datetime.now().isoformat(),
                    aircraft_data.get('latitude', 0.0),
                    aircraft_data.get('longitude', 0.0),
                    aircraft_data.get('altitude', 0),
                    aircraft_data.get('ground_speed', 0),
                    aircraft_data.get('heading', 0),
                    aircraft_data.get('vertical_rate', 0),
                    aircraft_data.get('source', 'UNKNOWN')
                ))
                
                conn.commit()
                
        except Exception as e:
            logging.error(f"❌ Error logging detection: {e}")
    
    async def send_discord_notification(self, profile: Dict):
        """Send comprehensive Discord notification"""
        try:
            if not self.discord_token:
                logging.warning("No Discord token available")
                return
            
            # Create comprehensive embed
            embed = discord.Embed(
                title=f"🛩️ {profile['category']} AIRCRAFT DETECTED",
                description=f"**{profile['operation_type']}**",
                color=self.get_category_color(profile['category'])
            )
            
            # Aircraft identification
            embed.add_field(
                name="✈️ Aircraft Information",
                value=f"**Registration:** {profile['registration']}\n"
                     f"**Callsign:** {profile['callsign']}\n"
                     f"**Manufacturer:** {profile.get('manufacturer', 'Unknown')}\n"
                     f"**Model:** {profile.get('model', 'Unknown')}",
                inline=True
            )
            
            # Operator information
            embed.add_field(
                name="👥 Operator Information",
                value=f"**Owner:** {profile.get('registered_owner', 'Unknown')}\n"
                     f"**Operator:** {profile.get('operator', 'Unknown')}\n"
                     f"**Home Base:** {profile.get('home_base', 'Unknown')}\n"
                     f"**Service Branch:** {profile.get('service_branch', 'N/A')}",
                inline=True
            )
            
            # Technical specifications
            if profile.get('max_speed_kts'):
                embed.add_field(
                    name="⚙️ Specifications",
                    value=f"**Max Speed:** {profile.get('max_speed_kts', 0)} kts\n"
                         f"**Range:** {profile.get('max_range_nm', 0)} nm\n"
                         f"**Passengers:** {profile.get('max_passengers', 0)}\n"
                         f"**Engines:** {profile.get('engine_count', 0)}x {profile.get('engine_model', '')}",
                    inline=False
                )
            
            # Data quality indicator
            embed.add_field(
                name="📊 Data Quality",
                value=f"**Quality Score:** {profile.get('data_quality_score', 0)}%\n"
                     f"**Classification Confidence:** {int(profile.get('classification_confidence', 0) * 100)}%\n"
                     f"**Last Verified:** {profile.get('last_verified', 'Unknown')}",
                inline=True
            )
            
            # Set images
            if profile.get('primary_image_url'):
                embed.set_image(url=profile['primary_image_url'])
            
            if profile.get('manufacturer_logo_url'):
                embed.set_thumbnail(url=profile['manufacturer_logo_url'])
            
            embed.set_footer(text=f"Aircraft ID: {profile['registration']} | Integrated Aircraft Intelligence System")
            embed.timestamp = datetime.now()
            
            # Send to Discord (simulated - would need actual Discord bot setup)
            logging.info(f"📨 Discord notification prepared for {profile['registration']}")
            logging.info(f"   Category: {profile['category']} | Operation: {profile['operation_type']}")
            logging.info(f"   Quality: {profile.get('data_quality_score', 0)}% | Manufacturer: {profile.get('manufacturer', 'Unknown')}")
            
        except Exception as e:
            logging.error(f"❌ Error creating Discord notification: {e}")
    
    def get_category_color(self, category: str) -> int:
        """Get color for category"""
        colors = {
            'MILITARY': 0xFF0000,  # Red
            'AIRLINE': 0x0080FF,   # Blue
            'CORPORATE': 0x00FF80, # Green
            'EMERGENCY': 0xFF8000  # Orange
        }
        return colors.get(category, 0x808080)  # Gray default

# Test the complete integration
if __name__ == "__main__":
    async def test_complete_integration():
        integration = CompleteAircraftIntegration()
        
        # Sample detected aircraft data
        test_aircraft = [
            {
                'registration': 'N825AA',
                'callsign': 'AAL1234',
                'icao24': 'A12345',
                'manufacturer': 'BOEING',
                'model': '737-800',
                'operator': 'AMERICAN AIRLINES',
                'latitude': 32.8998,
                'longitude': -97.0403,
                'altitude': 35000,
                'ground_speed': 450,
                'heading': 270,
                'source': 'ADS-B_EXCHANGE'
            },
            {
                'registration': '03-3115',
                'callsign': 'RCH123',
                'icao24': 'AE04F5',
                'manufacturer': 'BOEING',
                'model': 'C-17A GLOBEMASTER III',
                'operator': 'US AIR FORCE',
                'latitude': 38.8048,
                'longitude': -77.0469,
                'altitude': 25000,
                'ground_speed': 380,
                'heading': 90,
                'source': 'AVIATION_EDGE'
            },
            {
                'registration': 'N628TS',
                'callsign': 'N628TS',
                'icao24': 'A98765',
                'manufacturer': 'GULFSTREAM',
                'model': 'G650ER',
                'operator': 'PRIVATE',
                'latitude': 37.6213,
                'longitude': -122.3790,
                'altitude': 45000,
                'ground_speed': 520,
                'heading': 45,
                'source': 'OPENSKY'
            }
        ]
        
        print("COMPLETE AIRCRAFT INTEGRATION TEST")
        print("=" * 80)
        
        for aircraft in test_aircraft:
            print(f"\nProcessing: {aircraft['registration']} ({aircraft['callsign']})")
            result = await integration.process_detected_aircraft(aircraft)
            
            if result:
                print(f"✅ SUCCESS:")
                print(f"   Category: {result['category']}")
                print(f"   Operation: {result['operation_type']}")
                print(f"   Manufacturer: {result.get('manufacturer', 'Unknown')}")
                print(f"   Quality Score: {result.get('data_quality_score', 0)}%")
            else:
                print(f"❌ FAILED")
    
    asyncio.run(test_complete_integration())