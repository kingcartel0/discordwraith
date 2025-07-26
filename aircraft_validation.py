#!/usr/bin/env python3
"""
Aircraft Validation Module
Cross-references aircraft data with FlightRadar24 for enhanced accuracy
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Tuple

try:
    from FlightRadar24 import FlightRadar24API
    FR24_AVAILABLE = True
except ImportError:
    FR24_AVAILABLE = False

logger = logging.getLogger(__name__)

class AircraftValidator:
    """Cross-reference aircraft data with multiple sources for validation"""
    
    def __init__(self):
        self.fr24_api = None
        self.validation_cache = {}
        self.cache_duration = 300  # 5 minutes
        
        if FR24_AVAILABLE:
            try:
                self.fr24_api = FlightRadar24API()
                logger.info("FlightRadar24 validation enabled")
            except Exception as e:
                logger.warning(f"FlightRadar24 init failed: {e}")
    
    def validate_aircraft(self, aircraft_data: Dict) -> Dict:
        """
        Validate aircraft data and return enhanced information with confidence score
        """
        validation_result = {
            'original_data': aircraft_data,
            'validated': False,
            'confidence_score': 0.5,  # Base confidence
            'validation_sources': ['primary'],
            'cross_reference_data': {},
            'validation_timestamp': time.time()
        }
        
        callsign = aircraft_data.get('callsign', '').strip().upper()
        icao24 = aircraft_data.get('icao24', '').strip().upper()
        
        # High confidence for known military patterns
        military_patterns = ['RCH', 'SPAR', 'SAM', 'JANET', 'REACH']
        if any(pattern in callsign for pattern in military_patterns):
            validation_result['confidence_score'] = 0.9
            validation_result['validated'] = True
            validation_result['validation_reason'] = f"Known military callsign pattern: {callsign}"
        
        # Check cache first
        cache_key = f"{icao24}_{callsign}"
        if cache_key in self.validation_cache:
            cached = self.validation_cache[cache_key]
            if time.time() - cached['timestamp'] < self.cache_duration:
                return cached['result']
        
        # Cross-reference with FlightRadar24 if available
        if self.fr24_api and (callsign or icao24):
            try:
                fr24_data = self._get_fr24_validation(callsign, icao24)
                if fr24_data:
                    validation_result['validation_sources'].append('FlightRadar24')
                    validation_result['cross_reference_data']['fr24'] = fr24_data
                    validation_result['confidence_score'] += 0.2
                    validation_result['validated'] = True
            except Exception as e:
                logger.debug(f"FR24 validation failed for {callsign}: {e}")
        
        # Cache the result
        self.validation_cache[cache_key] = {
            'result': validation_result,
            'timestamp': time.time()
        }
        
        return validation_result
    
    def _get_fr24_validation(self, callsign: str, icao24: str) -> Optional[Dict]:
        """Get validation data from FlightRadar24"""
        try:
            if not self.fr24_api:
                return None
            
            # Try to find the aircraft by callsign or ICAO
            # Note: FR24 API methods may vary, this is a simplified approach
            if callsign:
                # Search for flights with this callsign
                try:
                    flights = self.fr24_api.get_flights()
                    for flight in flights:
                        if hasattr(flight, 'callsign') and flight.callsign == callsign:
                            return {
                                'callsign': flight.callsign,
                                'icao24': getattr(flight, 'icao_24bit', ''),
                                'aircraft_type': getattr(flight, 'aircraft_code', ''),
                                'registration': getattr(flight, 'registration', ''),
                                'confirmed': True
                            }
                except Exception:
                    pass
            
            return None
            
        except Exception as e:
            logger.debug(f"FR24 validation error: {e}")
            return None
    
    def validate_aircraft_batch(self, aircraft_list: List[Dict]) -> List[Dict]:
        """Validate a batch of aircraft and return enhanced data"""
        validated_aircraft = []
        
        for aircraft in aircraft_list:
            validation = self.validate_aircraft(aircraft)
            
            # Enhance original aircraft data with validation info
            enhanced_aircraft = aircraft.copy()
            enhanced_aircraft['validation'] = validation
            
            validated_aircraft.append(enhanced_aircraft)
        
        return validated_aircraft
    
    def filter_high_confidence(self, aircraft_list: List[Dict], 
                             min_confidence: float = 0.7) -> List[Dict]:
        """Filter aircraft by confidence score"""
        return [
            aircraft for aircraft in aircraft_list
            if aircraft.get('validation', {}).get('confidence_score', 0) >= min_confidence
        ]
    
    def get_validation_stats(self, aircraft_list: List[Dict]) -> Dict:
        """Get statistics about validation results"""
        total = len(aircraft_list)
        validated = sum(1 for a in aircraft_list 
                       if a.get('validation', {}).get('validated', False))
        high_confidence = sum(1 for a in aircraft_list 
                            if a.get('validation', {}).get('confidence_score', 0) >= 0.8)
        
        sources = {}
        for aircraft in aircraft_list:
            validation_sources = aircraft.get('validation', {}).get('validation_sources', [])
            for source in validation_sources:
                sources[source] = sources.get(source, 0) + 1
        
        return {
            'total_aircraft': total,
            'validated_aircraft': validated,
            'high_confidence_aircraft': high_confidence,
            'validation_rate': validated / total if total > 0 else 0,
            'high_confidence_rate': high_confidence / total if total > 0 else 0,
            'validation_sources': sources
        }

# Example usage
async def main():
    """Test the validation system"""
    validator = AircraftValidator()
    
    # Test with sample military aircraft data
    test_aircraft = [
        {
            'icao24': 'AE01AE',
            'callsign': 'SPAR430',
            'latitude': 38.8,
            'longitude': -77.0,
            'source': 'ADS-B Exchange'
        },
        {
            'icao24': 'AE026C',
            'callsign': 'RCH350',
            'latitude': 39.5,
            'longitude': -76.8,
            'source': 'ADS-B Exchange'
        }
    ]
    
    # Validate the aircraft
    validated = validator.validate_aircraft_batch(test_aircraft)
    
    # Get statistics
    stats = validator.get_validation_stats(validated)
    
    logger.info(f"Validation complete: {stats}")
    
    # Filter high confidence aircraft
    high_confidence = validator.filter_high_confidence(validated)
    logger.info(f"High confidence aircraft: {len(high_confidence)}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())