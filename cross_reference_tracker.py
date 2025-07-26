#!/usr/bin/env python3
"""
Cross-Reference Aircraft Tracker
Integrates FlightRadar24 and FlightAware APIs to validate and enhance aircraft detection
"""

import asyncio
import aiohttp
import logging
import time
import json
from typing import Dict, List, Optional, Tuple
from FlightRadar24 import FlightRadar24API
import requests
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CrossReferenceTracker:
    def __init__(self):
        self.fr24_api = FlightRadar24API()
        self.session = None
        
        # API configurations
        self.flightaware_config = {
            'base_url': 'https://aeroapi.flightaware.com/aeroapi',
            'api_key': None  # Will need user to provide
        }
        
        # Cross-reference data cache
        self.aircraft_cache = {}
        self.last_update = 0
        
    async def create_session(self):
        """Create aiohttp session for API calls"""
        if not self.session or self.session.closed:
            self.session = aiohttp.ClientSession()
    
    async def close_session(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()
    
    def get_fr24_aircraft_data(self, bounds: Tuple[float, float, float, float]) -> List[Dict]:
        """
        Get aircraft data from FlightRadar24
        bounds: (north_lat, south_lat, west_lon, east_lon)
        """
        try:
            # Get flights in specified bounds (FR24 API expects string format)
            bounds_str = f"{bounds[0]},{bounds[1]},{bounds[2]},{bounds[3]}"
            flights = self.fr24_api.get_flights(bounds=bounds_str)
            
            aircraft_data = []
            for flight in flights:
                if hasattr(flight, 'callsign') and hasattr(flight, 'icao_24bit'):
                    # Convert FR24 data to standard format
                    aircraft_info = {
                        'icao24': flight.icao_24bit,
                        'callsign': flight.callsign,
                        'latitude': getattr(flight, 'latitude', None),
                        'longitude': getattr(flight, 'longitude', None),
                        'altitude': getattr(flight, 'altitude', None),
                        'velocity': getattr(flight, 'ground_speed', None),
                        'heading': getattr(flight, 'heading', None),
                        'aircraft_type': getattr(flight, 'aircraft_code', None),
                        'registration': getattr(flight, 'registration', None),
                        'origin': getattr(flight, 'origin_airport_iata', None),
                        'destination': getattr(flight, 'destination_airport_iata', None),
                        'source': 'FlightRadar24',
                        'last_seen': time.time()  # Current time for FR24 data
                    }
                    aircraft_data.append(aircraft_info)
            
            logger.info(f"FlightRadar24: Retrieved {len(aircraft_data)} aircraft")
            return aircraft_data
            
        except Exception as e:
            logger.error(f"Error fetching FlightRadar24 data: {e}")
            return []
    
    async def get_flightaware_aircraft_data(self, bounds: Tuple[float, float, float, float]) -> List[Dict]:
        """
        Get aircraft data from FlightAware AeroAPI
        bounds: (north_lat, south_lat, west_lon, east_lon)
        """
        try:
            if not self.flightaware_config['api_key']:
                logger.warning("FlightAware API key not configured")
                return []
            
            await self.create_session()
            
            # FlightAware search by geographic bounds
            url = f"{self.flightaware_config['base_url']}/flights/search"
            headers = {
                'x-apikey': self.flightaware_config['api_key'],
                'Content-Type': 'application/json'
            }
            
            # Search parameters for geographic area
            search_params = {
                'query': {
                    'bounds': {
                        'ne': {'lat': bounds[0], 'lon': bounds[3]},  # northeast
                        'sw': {'lat': bounds[1], 'lon': bounds[2]}   # southwest
                    }
                },
                'max_pages': 5
            }
            
            if self.session:
                async with self.session.post(url, headers=headers, json=search_params) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        aircraft_data = []
                        flights = data.get('flights', [])
                        
                        for flight in flights:
                            # Convert FlightAware data to standard format
                            aircraft_info = {
                                'icao24': flight.get('ident_icao'),
                                'callsign': flight.get('ident'),
                                'latitude': flight.get('last_position', {}).get('latitude'),
                                'longitude': flight.get('last_position', {}).get('longitude'),
                                'altitude': flight.get('last_position', {}).get('altitude'),
                                'velocity': flight.get('last_position', {}).get('groundspeed'),
                                'heading': flight.get('last_position', {}).get('heading'),
                                'aircraft_type': flight.get('aircraft_type'),
                                'registration': flight.get('registration'),
                                'origin': flight.get('origin', {}).get('code_iata'),
                                'destination': flight.get('destination', {}).get('code_iata'),
                                'source': 'FlightAware',
                                'last_seen': time.time()
                            }
                            aircraft_data.append(aircraft_info)
                        
                        logger.info(f"FlightAware: Retrieved {len(aircraft_data)} aircraft")
                        return aircraft_data
                        
                    else:
                        logger.error(f"FlightAware API error: {response.status}")
                        return []
            else:
                logger.error("Session not initialized")
                return []
                    
        except Exception as e:
            logger.error(f"Error fetching FlightAware data: {e}")
            return []
    
    def cross_reference_aircraft(self, primary_aircraft: List[Dict], 
                               fr24_aircraft: List[Dict], 
                               flightaware_aircraft: List[Dict]) -> List[Dict]:
        """
        Cross-reference aircraft data from multiple sources to validate and enhance information
        """
        enhanced_aircraft = []
        
        for aircraft in primary_aircraft:
            icao24 = aircraft.get('icao24', '').upper()
            callsign = aircraft.get('callsign', '').strip().upper()
            
            # Find matching aircraft in FR24 data
            fr24_match = None
            for fr24_aircraft_item in fr24_aircraft:
                if (fr24_aircraft_item.get('icao24', '').upper() == icao24 or 
                    fr24_aircraft_item.get('callsign', '').strip().upper() == callsign):
                    fr24_match = fr24_aircraft_item
                    break
            
            # Find matching aircraft in FlightAware data
            fa_match = None
            for fa_aircraft in flightaware_aircraft:
                if (fa_aircraft.get('icao24', '').upper() == icao24 or 
                    fa_aircraft.get('callsign', '').strip().upper() == callsign):
                    fa_match = fa_aircraft
                    break
            
            # Create enhanced aircraft record
            enhanced = aircraft.copy()
            enhanced['cross_reference'] = {
                'fr24_confirmed': fr24_match is not None,
                'flightaware_confirmed': fa_match is not None,
                'sources_count': 1 + (1 if fr24_match else 0) + (1 if fa_match else 0)
            }
            
            # Enhance with additional data from cross-references
            if fr24_match:
                enhanced.setdefault('aircraft_type', fr24_match.get('aircraft_type'))
                enhanced.setdefault('registration', fr24_match.get('registration'))
                enhanced.setdefault('origin', fr24_match.get('origin'))
                enhanced.setdefault('destination', fr24_match.get('destination'))
                enhanced['cross_reference']['fr24_data'] = fr24_match
            
            if fa_match:
                enhanced.setdefault('aircraft_type', fa_match.get('aircraft_type'))
                enhanced.setdefault('registration', fa_match.get('registration'))
                enhanced.setdefault('origin', fa_match.get('origin'))
                enhanced.setdefault('destination', fa_match.get('destination'))
                enhanced['cross_reference']['flightaware_data'] = fa_match
            
            # Calculate confidence score
            confidence = self.calculate_confidence_score(enhanced)
            enhanced['confidence_score'] = confidence
            
            enhanced_aircraft.append(enhanced)
        
        return enhanced_aircraft
    
    def calculate_confidence_score(self, aircraft: Dict) -> float:
        """
        Calculate confidence score based on cross-referencing results
        """
        base_score = 0.5  # Base score for single source
        
        cross_ref = aircraft.get('cross_reference', {})
        sources_count = cross_ref.get('sources_count', 1)
        
        # Increase confidence with more sources
        if sources_count >= 3:
            base_score = 0.95  # High confidence - confirmed by all sources
        elif sources_count == 2:
            base_score = 0.8   # Good confidence - confirmed by two sources
        
        # Bonus for having complete data
        if all(aircraft.get(field) for field in ['callsign', 'icao24', 'aircraft_type', 'registration']):
            base_score += 0.05
        
        # Bonus for route information
        if aircraft.get('origin') and aircraft.get('destination'):
            base_score += 0.05
        
        return min(base_score, 1.0)
    
    def filter_high_confidence_aircraft(self, aircraft_list: List[Dict], 
                                      min_confidence: float = 0.7) -> List[Dict]:
        """
        Filter aircraft by confidence score to reduce false positives
        """
        return [aircraft for aircraft in aircraft_list 
                if aircraft.get('confidence_score', 0) >= min_confidence]
    
    async def validate_military_aircraft(self, aircraft_list: List[Dict]) -> List[Dict]:
        """
        Validate military aircraft using cross-reference data
        """
        validated_aircraft = []
        
        for aircraft in aircraft_list:
            cross_ref = aircraft.get('cross_reference', {})
            
            # Military aircraft validation criteria
            is_valid_military = False
            validation_reasons = []
            
            # Check if confirmed by multiple sources
            if cross_ref.get('sources_count', 1) >= 2:
                validation_reasons.append("Multi-source confirmation")
                is_valid_military = True
            
            # Check for military callsign patterns
            callsign = aircraft.get('callsign', '').upper()
            military_patterns = ['RCH', 'SPAR', 'SAM', 'JANET', 'REACH']
            if any(pattern in callsign for pattern in military_patterns):
                validation_reasons.append(f"Military callsign pattern: {callsign}")
                is_valid_military = True
            
            # Check aircraft type for military variants
            aircraft_type = aircraft.get('aircraft_type', '').upper()
            military_types = ['C130', 'C17', 'KC135', 'F16', 'F15', 'A10', 'B52', 'UH60', 'AH64']
            if any(mil_type in aircraft_type for mil_type in military_types):
                validation_reasons.append(f"Military aircraft type: {aircraft_type}")
                is_valid_military = True
            
            if is_valid_military:
                aircraft['military_validation'] = {
                    'validated': True,
                    'reasons': validation_reasons,
                    'confidence': aircraft.get('confidence_score', 0)
                }
                validated_aircraft.append(aircraft)
        
        return validated_aircraft

async def main():
    """Test the cross-reference system"""
    tracker = CrossReferenceTracker()
    
    try:
        # Test with North American bounds (covering military bases)
        bounds = (50.0, 25.0, -130.0, -65.0)  # (north, south, west, east)
        
        logger.info("Testing cross-reference aircraft tracking...")
        
        # Get data from FlightRadar24
        fr24_data = tracker.get_fr24_aircraft_data(bounds)
        logger.info(f"FlightRadar24 returned {len(fr24_data)} aircraft")
        
        # Get data from FlightAware (would need API key)
        fa_data = await tracker.get_flightaware_aircraft_data(bounds)
        logger.info(f"FlightAware returned {len(fa_data)} aircraft")
        
        # Simulate primary data (from existing ADS-B Exchange)
        primary_data = [
            {
                'icao24': 'AE01AE',
                'callsign': 'SPAR430',
                'latitude': 38.8,
                'longitude': -77.0,
                'source': 'ADS-B Exchange'
            }
        ]
        
        # Cross-reference the data
        enhanced_aircraft = tracker.cross_reference_aircraft(primary_data, fr24_data, fa_data)
        
        # Filter high-confidence aircraft
        high_confidence_aircraft = tracker.filter_high_confidence_aircraft(enhanced_aircraft)
        
        logger.info(f"Cross-reference complete: {len(enhanced_aircraft)} total, {len(high_confidence_aircraft)} high-confidence")
        
        # Display results
        for aircraft in high_confidence_aircraft:
            logger.info(f"Aircraft: {aircraft.get('callsign')} ({aircraft.get('icao24')}) - "
                       f"Confidence: {aircraft.get('confidence_score', 0):.2f} - "
                       f"Sources: {aircraft.get('cross_reference', {}).get('sources_count', 1)}")
        
    finally:
        await tracker.close_session()

if __name__ == "__main__":
    asyncio.run(main())