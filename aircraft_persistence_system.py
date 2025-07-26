#!/usr/bin/env python3
"""
Aircraft Persistence System
Saves and retrieves aircraft information for future reference
"""

import sqlite3
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Optional, List
import os

logger = logging.getLogger(__name__)

class AircraftPersistenceSystem:
    def __init__(self, db_path: str = "aircraft_database.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the aircraft database tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Aircraft information table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS aircraft_info (
                        icao24 TEXT PRIMARY KEY,
                        callsign TEXT,
                        manufacturer TEXT,
                        model TEXT,
                        registration TEXT,
                        operator TEXT,
                        aircraft_type TEXT,
                        operation_type TEXT,
                        security_level TEXT,
                        mission_category TEXT,
                        vip_status TEXT,
                        image_url TEXT,
                        manufacturer_logo TEXT,
                        last_seen TIMESTAMP,
                        first_seen TIMESTAMP,
                        detection_count INTEGER DEFAULT 1,
                        data_source TEXT,
                        additional_info TEXT
                    )
                ''')
                
                # Aircraft locations history
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS aircraft_locations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        icao24 TEXT,
                        latitude REAL,
                        longitude REAL,
                        altitude REAL,
                        velocity REAL,
                        heading REAL,
                        timestamp TIMESTAMP,
                        location_name TEXT,
                        country TEXT,
                        region TEXT,
                        FOREIGN KEY (icao24) REFERENCES aircraft_info (icao24)
                    )
                ''')
                
                # Aircraft images cache
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS aircraft_images (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        icao24 TEXT,
                        callsign TEXT,
                        manufacturer TEXT,
                        model TEXT,
                        image_url TEXT,
                        image_type TEXT,
                        validation_status TEXT,
                        last_validated TIMESTAMP,
                        FOREIGN KEY (icao24) REFERENCES aircraft_info (icao24)
                    )
                ''')
                
                conn.commit()
                logger.info("✅ Aircraft persistence database initialized")
                
        except Exception as e:
            logger.error(f"❌ Error initializing aircraft database: {e}")
    
    def save_aircraft_info(self, icao24: str, aircraft_data: Dict):
        """Save comprehensive aircraft information"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Check if aircraft already exists
                cursor.execute('SELECT detection_count, first_seen FROM aircraft_info WHERE icao24 = ?', (icao24,))
                existing = cursor.fetchone()
                
                current_time = datetime.now(timezone.utc).isoformat()
                
                if existing:
                    # Update existing record
                    detection_count = existing[0] + 1
                    first_seen = existing[1]
                    
                    cursor.execute('''
                        UPDATE aircraft_info SET
                            callsign = ?, manufacturer = ?, model = ?, registration = ?,
                            operator = ?, aircraft_type = ?, operation_type = ?,
                            security_level = ?, mission_category = ?, vip_status = ?,
                            image_url = ?, manufacturer_logo = ?, last_seen = ?,
                            detection_count = ?, data_source = ?, additional_info = ?
                        WHERE icao24 = ?
                    ''', (
                        aircraft_data.get('callsign', ''),
                        aircraft_data.get('manufacturer', ''),
                        aircraft_data.get('model', ''),
                        aircraft_data.get('registration', ''),
                        aircraft_data.get('operator', ''),
                        aircraft_data.get('aircraft_type', ''),
                        aircraft_data.get('operation_type', ''),
                        aircraft_data.get('security_level', ''),
                        aircraft_data.get('mission_category', ''),
                        aircraft_data.get('vip_status', ''),
                        aircraft_data.get('image_url', ''),
                        aircraft_data.get('manufacturer_logo', ''),
                        current_time,
                        detection_count,
                        aircraft_data.get('data_source', ''),
                        json.dumps(aircraft_data.get('additional_info', {})),
                        icao24
                    ))
                    
                    logger.info(f"📝 Updated aircraft {icao24} (detection #{detection_count})")
                    
                else:
                    # Insert new record
                    cursor.execute('''
                        INSERT INTO aircraft_info (
                            icao24, callsign, manufacturer, model, registration,
                            operator, aircraft_type, operation_type, security_level,
                            mission_category, vip_status, image_url, manufacturer_logo,
                            last_seen, first_seen, detection_count, data_source, additional_info
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        icao24,
                        aircraft_data.get('callsign', ''),
                        aircraft_data.get('manufacturer', ''),
                        aircraft_data.get('model', ''),
                        aircraft_data.get('registration', ''),
                        aircraft_data.get('operator', ''),
                        aircraft_data.get('aircraft_type', ''),
                        aircraft_data.get('operation_type', ''),
                        aircraft_data.get('security_level', ''),
                        aircraft_data.get('mission_category', ''),
                        aircraft_data.get('vip_status', ''),
                        aircraft_data.get('image_url', ''),
                        aircraft_data.get('manufacturer_logo', ''),
                        current_time,
                        current_time,
                        1,
                        aircraft_data.get('data_source', ''),
                        json.dumps(aircraft_data.get('additional_info', {}))
                    ))
                    
                    logger.info(f"✅ Saved new aircraft {icao24}")
                
                # Save location data if available
                if 'latitude' in aircraft_data and 'longitude' in aircraft_data:
                    cursor.execute('''
                        INSERT INTO aircraft_locations (
                            icao24, latitude, longitude, altitude, velocity,
                            heading, timestamp, location_name, country, region
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        icao24,
                        aircraft_data.get('latitude'),
                        aircraft_data.get('longitude'),
                        aircraft_data.get('altitude'),
                        aircraft_data.get('velocity'),
                        aircraft_data.get('heading'),
                        current_time,
                        aircraft_data.get('location_name', ''),
                        aircraft_data.get('country', ''),
                        aircraft_data.get('region', '')
                    ))
                
                conn.commit()
                
        except Exception as e:
            logger.error(f"❌ Error saving aircraft {icao24}: {e}")
    
    def get_aircraft_info(self, icao24: str) -> Optional[Dict]:
        """Retrieve saved aircraft information"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM aircraft_info WHERE icao24 = ?
                ''', (icao24,))
                
                row = cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    aircraft_data = dict(zip(columns, row))
                    
                    # Parse additional_info JSON
                    if aircraft_data.get('additional_info'):
                        try:
                            aircraft_data['additional_info'] = json.loads(aircraft_data['additional_info'])
                        except:
                            aircraft_data['additional_info'] = {}
                    
                    logger.info(f"📖 Retrieved saved aircraft {icao24} (seen {aircraft_data['detection_count']} times)")
                    return aircraft_data
                
            return None
            
        except Exception as e:
            logger.error(f"❌ Error retrieving aircraft {icao24}: {e}")
            return None
    
    def save_validated_image(self, icao24: str, callsign: str, manufacturer: str, model: str, image_url: str, image_type: str = "aircraft"):
        """Save validated image URL for future use"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                current_time = datetime.now(timezone.utc).isoformat()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO aircraft_images (
                        icao24, callsign, manufacturer, model, image_url,
                        image_type, validation_status, last_validated
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    icao24, callsign, manufacturer, model, image_url,
                    image_type, "validated", current_time
                ))
                
                conn.commit()
                logger.info(f"💾 Saved validated image for {icao24}: {image_url}")
                
        except Exception as e:
            logger.error(f"❌ Error saving image for {icao24}: {e}")
    
    def get_validated_image(self, icao24: str, callsign: str = "", manufacturer: str = "", model: str = "") -> Optional[str]:
        """Retrieve previously validated image URL"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Try exact match first
                cursor.execute('''
                    SELECT image_url FROM aircraft_images 
                    WHERE icao24 = ? AND validation_status = 'validated'
                    ORDER BY last_validated DESC LIMIT 1
                ''', (icao24,))
                
                row = cursor.fetchone()
                if row:
                    logger.info(f"🖼️ Found cached image for {icao24}")
                    return row[0]
                
                # Try callsign match
                if callsign:
                    cursor.execute('''
                        SELECT image_url FROM aircraft_images 
                        WHERE callsign = ? AND validation_status = 'validated'
                        ORDER BY last_validated DESC LIMIT 1
                    ''', (callsign,))
                    
                    row = cursor.fetchone()
                    if row:
                        logger.info(f"🖼️ Found cached image for callsign {callsign}")
                        return row[0]
                
                # Try manufacturer/model match
                if manufacturer and model:
                    cursor.execute('''
                        SELECT image_url FROM aircraft_images 
                        WHERE manufacturer = ? AND model = ? AND validation_status = 'validated'
                        ORDER BY last_validated DESC LIMIT 1
                    ''', (manufacturer, model))
                    
                    row = cursor.fetchone()
                    if row:
                        logger.info(f"🖼️ Found cached image for {manufacturer} {model}")
                        return row[0]
                
            return None
            
        except Exception as e:
            logger.error(f"❌ Error retrieving cached image for {icao24}: {e}")
            return None
    
    def get_aircraft_statistics(self) -> Dict:
        """Get database statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Total aircraft count
                cursor.execute('SELECT COUNT(*) FROM aircraft_info')
                total_aircraft = cursor.fetchone()[0]
                
                # Aircraft by operator
                cursor.execute('''
                    SELECT operator, COUNT(*) FROM aircraft_info 
                    WHERE operator != '' 
                    GROUP BY operator 
                    ORDER BY COUNT(*) DESC LIMIT 10
                ''')
                top_operators = cursor.fetchall()
                
                # Aircraft by manufacturer
                cursor.execute('''
                    SELECT manufacturer, COUNT(*) FROM aircraft_info 
                    WHERE manufacturer != '' 
                    GROUP BY manufacturer 
                    ORDER BY COUNT(*) DESC LIMIT 10
                ''')
                top_manufacturers = cursor.fetchall()
                
                # Recent detections
                cursor.execute('''
                    SELECT COUNT(*) FROM aircraft_info 
                    WHERE last_seen > datetime('now', '-24 hours')
                ''')
                recent_detections = cursor.fetchone()[0]
                
                return {
                    'total_aircraft': total_aircraft,
                    'recent_24h': recent_detections,
                    'top_operators': top_operators,
                    'top_manufacturers': top_manufacturers
                }
                
        except Exception as e:
            logger.error(f"❌ Error getting statistics: {e}")
            return {}

# Global instance
aircraft_persistence = AircraftPersistenceSystem()