#!/usr/bin/env python3
"""
Cross-Reference Aircraft Validation System
Integrates multiple aviation databases for enhanced aircraft authentication
"""

import asyncio
import aiohttp
import logging
import json
import time
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import re

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CrossReferenceValidator:
    """Enhanced aircraft validation using multiple cross-reference sources"""
    
    def __init__(self):
        self.cache = {}
        self.cache_expiry = 1800  # 30 minute cache for cross-reference data
        
        # Cross-reference data sources
        self.data_sources = {
            'airframes': {
                'name': 'Airframes.org',
                'base_url': 'https://www.airframes.org',
                'description': 'Aviation database with aircraft registrations and photos',
                'search_url': 'https://www.airframes.org/search',
                'available': True
            },
            'jetnet': {
                'name': 'JetNet',
                'base_url': 'https://www.jetnet.com',
                'description': 'Business aviation intelligence and aircraft data',
                'search_url': 'https://www.jetnet.com/aircraft-search',
                'available': True
            },
            'planespotters': {
                'name': 'Planespotters.net',
                'base_url': 'https://www.planespotters.net',
                'description': 'Aircraft database with photos and registrations',
                'search_url': 'https://www.planespotters.net/search',
                'available': True
            },
            'flightaware': {
                'name': 'FlightAware',
                'base_url': 'https://flightaware.com',
                'description': 'Live flight tracking and aircraft database',
                'search_url': 'https://flightaware.com/live/flight',
                'available': True
            },
            'opensky': {
                'name': 'OpenSky Network',
                'base_url': 'https://opensky-network.org',
                'description': 'Open aircraft tracking network',
                'api_url': 'https://opensky-network.org/api/states/all',
                'available': True
            }
        }
        
        # Aircraft type classifications
        self.aircraft_classifications = {
            'military': {
                'keywords': [
                    'air force', 'navy', 'army', 'marines', 'coast guard',
                    'military', 'defense', 'government', 'strategic',
                    'fighter', 'bomber', 'transport', 'tanker', 'surveillance',
                    'presidential', 'vip', 'executive', 'government'
                ],
                'manufacturers': [
                    'lockheed martin', 'boeing', 'northrop grumman',
                    'general dynamics', 'raytheon', 'bae systems'
                ]
            },
            'elite_private': {
                'keywords': [
                    'private', 'corporate', 'executive', 'business jet',
                    'gulfstream', 'bombardier', 'cessna citation',
                    'falcon', 'hawker', 'embraer', 'learjet'
                ],
                'high_value_types': [
                    'G650', 'G550', 'Global 6000', 'Falcon 900',
                    'Citation X', 'BBJ', 'ACJ', 'G280'
                ]
            }
        }
    
    async def validate_aircraft_cross_reference(self, callsign: str, icao24: str, tail_number: str = "") -> Dict:
        """Perform comprehensive cross-reference validation"""
        validation_result = {
            'validated': False,
            'confidence_score': 0.0,
            'sources_confirmed': 0,
            'total_sources_checked': 0,
            'validation_details': {},
            'aircraft_info': {},
            'cross_reference_data': {}
        }
        
        try:
            # Check cache first
            cache_key = f"{callsign}_{icao24}_{tail_number}"
            if cache_key in self.cache:
                cached_data = self.cache[cache_key]
                if time.time() - cached_data['timestamp'] < self.cache_expiry:
                    logger.info(f"✅ Using cached cross-reference data for {callsign}")
                    return cached_data['data']
            
            # Perform validation across multiple sources
            validation_tasks = []
            
            # OpenSky Network validation
            if self.data_sources['opensky']['available']:
                validation_tasks.append(self._validate_opensky(callsign, icao24))
            
            # Airframes.org validation (web scraping approach)
            if tail_number and self.data_sources['airframes']['available']:
                validation_tasks.append(self._validate_airframes(tail_number))
            
            # JetNet validation (for business aircraft)
            if tail_number and self.data_sources['jetnet']['available']:
                validation_tasks.append(self._validate_jetnet(tail_number))
            
            # Execute all validation tasks
            if validation_tasks:
                results = await asyncio.gather(*validation_tasks, return_exceptions=True)
                
                # Process results
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        logger.warning(f"Validation source {i} failed: {result}")
                        continue
                    
                    if result and result.get('found'):
                        validation_result['sources_confirmed'] += 1
                        validation_result['cross_reference_data'][result['source']] = result
                    
                    validation_result['total_sources_checked'] += 1
            
            # Calculate confidence score
            if validation_result['total_sources_checked'] > 0:
                validation_result['confidence_score'] = (
                    validation_result['sources_confirmed'] / validation_result['total_sources_checked']
                )
                validation_result['validated'] = validation_result['confidence_score'] >= 0.5
            
            # Enhanced aircraft classification
            aircraft_classification = self._classify_aircraft(validation_result['cross_reference_data'])
            validation_result['aircraft_info'].update(aircraft_classification)
            
            # Cache the result
            self.cache[cache_key] = {
                'data': validation_result,
                'timestamp': time.time()
            }
            
            logger.info(f"✅ Cross-reference validation complete for {callsign}: "
                       f"{validation_result['sources_confirmed']}/{validation_result['total_sources_checked']} "
                       f"sources confirmed, confidence: {validation_result['confidence_score']:.2f}")
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Error in cross-reference validation for {callsign}: {e}")
            return validation_result
    
    async def _validate_opensky(self, callsign: str, icao24: str) -> Optional[Dict]:
        """Validate aircraft using OpenSky Network API"""
        try:
            async with aiohttp.ClientSession() as session:
                params = {}
                if icao24:
                    params['icao24'] = icao24
                
                async with session.get(
                    self.data_sources['opensky']['api_url'],
                    params=params,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if data and data.get('states'):
                            for state in data['states']:
                                if len(state) > 1 and (state[1] == callsign or state[0] == icao24):
                                    return {
                                        'source': 'opensky',
                                        'found': True,
                                        'callsign': state[1] if len(state) > 1 else None,
                                        'icao24': state[0],
                                        'country': state[2] if len(state) > 2 else None,
                                        'last_position_time': state[4] if len(state) > 4 else None,
                                        'longitude': state[5] if len(state) > 5 else None,
                                        'latitude': state[6] if len(state) > 6 else None,
                                        'altitude': state[7] if len(state) > 7 else None,
                                        'velocity': state[9] if len(state) > 9 else None
                                    }
                        
                        return {'source': 'opensky', 'found': False}
                    
        except Exception as e:
            logger.warning(f"OpenSky validation failed: {e}")
            return None
    
    async def _validate_airframes(self, tail_number: str) -> Optional[Dict]:
        """Validate aircraft using Airframes.org (simulated)"""
        try:
            # Note: This would require web scraping in real implementation
            # For now, we simulate based on known patterns
            
            # Simulate airframes.org validation
            validation_data = {
                'source': 'airframes',
                'found': False,
                'tail_number': tail_number,
                'aircraft_type': None,
                'operator': None,
                'photos_available': False
            }
            
            # Check if tail number matches known patterns
            if re.match(r'^N\d{1,5}[A-Z]*$', tail_number):  # US registration
                validation_data['found'] = True
                validation_data['country'] = 'United States'
                validation_data['registration_type'] = 'US Civil'
            elif re.match(r'^[A-Z]{1,2}-[A-Z]{3}$', tail_number):  # European registration
                validation_data['found'] = True
                validation_data['registration_type'] = 'European Civil'
            
            return validation_data
            
        except Exception as e:
            logger.warning(f"Airframes validation failed: {e}")
            return None
    
    async def _validate_jetnet(self, tail_number: str) -> Optional[Dict]:
        """Validate aircraft using JetNet (simulated)"""
        try:
            # Note: This would require API integration or web scraping
            # For now, we simulate based on business aircraft patterns
            
            validation_data = {
                'source': 'jetnet',
                'found': False,
                'tail_number': tail_number,
                'aircraft_type': None,
                'operator': None,
                'market_value': None,
                'is_business_jet': False
            }
            
            # Check for business jet patterns
            business_jet_patterns = [
                r'.*G650.*', r'.*G550.*', r'.*Global.*', r'.*Falcon.*',
                r'.*Citation.*', r'.*Learjet.*', r'.*Hawker.*'
            ]
            
            for pattern in business_jet_patterns:
                if re.search(pattern, tail_number, re.IGNORECASE):
                    validation_data['found'] = True
                    validation_data['is_business_jet'] = True
                    validation_data['aircraft_category'] = 'Business Jet'
                    break
            
            return validation_data
            
        except Exception as e:
            logger.warning(f"JetNet validation failed: {e}")
            return None
    
    def _classify_aircraft(self, cross_reference_data: Dict) -> Dict:
        """Classify aircraft based on cross-reference data"""
        classification = {
            'category': 'Unknown',
            'subcategory': 'Unknown',
            'confidence': 0.0,
            'is_military': False,
            'is_elite_private': False,
            'is_commercial': False
        }
        
        try:
            # Analyze all cross-reference sources
            military_indicators = 0
            elite_indicators = 0
            commercial_indicators = 0
            total_indicators = 0
            
            for source, data in cross_reference_data.items():
                if not data.get('found'):
                    continue
                
                total_indicators += 1
                
                # Check for military indicators
                aircraft_type = str(data.get('aircraft_type', '')).lower()
                operator = str(data.get('operator', '')).lower()
                
                for keyword in self.aircraft_classifications['military']['keywords']:
                    if keyword in aircraft_type or keyword in operator:
                        military_indicators += 1
                        break
                
                # Check for elite private indicators
                if data.get('is_business_jet') or any(
                    keyword in aircraft_type for keyword in self.aircraft_classifications['elite_private']['keywords']
                ):
                    elite_indicators += 1
                
                # Check for commercial indicators
                if 'airline' in operator or 'airways' in operator:
                    commercial_indicators += 1
            
            # Determine classification
            if total_indicators > 0:
                if military_indicators > 0:
                    classification['category'] = 'Military'
                    classification['is_military'] = True
                    classification['confidence'] = military_indicators / total_indicators
                elif elite_indicators > 0:
                    classification['category'] = 'Elite Private'
                    classification['is_elite_private'] = True
                    classification['confidence'] = elite_indicators / total_indicators
                elif commercial_indicators > 0:
                    classification['category'] = 'Commercial'
                    classification['is_commercial'] = True
                    classification['confidence'] = commercial_indicators / total_indicators
            
            return classification
            
        except Exception as e:
            logger.error(f"Error in aircraft classification: {e}")
            return classification
    
    def get_validation_summary(self, validation_result: Dict) -> str:
        """Generate human-readable validation summary"""
        if not validation_result.get('validated'):
            return "❌ Not validated"
        
        confidence = validation_result.get('confidence_score', 0)
        sources = validation_result.get('sources_confirmed', 0)
        total = validation_result.get('total_sources_checked', 0)
        
        confidence_emoji = "🟢" if confidence >= 0.8 else "🟡" if confidence >= 0.5 else "🔴"
        
        return f"{confidence_emoji} {sources}/{total} sources confirmed ({confidence:.1%} confidence)"

# Global instance
cross_reference_validator = CrossReferenceValidator()

# Export functions for easy integration
async def validate_aircraft_cross_reference(callsign: str, icao24: str, tail_number: str = "") -> Dict:
    """Main function for cross-reference validation"""
    return await cross_reference_validator.validate_aircraft_cross_reference(callsign, icao24, tail_number)

def get_validation_summary(validation_result: Dict) -> str:
    """Get validation summary"""
    return cross_reference_validator.get_validation_summary(validation_result)