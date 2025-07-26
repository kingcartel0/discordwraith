#!/usr/bin/env python3
"""
Fleet Formation Detection System
Identifies military aircraft flying in formation or coordinated operations
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import math

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FleetFormationDetector:
    """Detect military aircraft formations and coordinated operations"""
    
    def __init__(self):
        # Formation detection parameters
        self.formation_distance_threshold = 50  # km - max distance between aircraft in formation
        self.formation_altitude_threshold = 1000  # feet - max altitude difference
        self.formation_speed_threshold = 50  # knots - max speed difference
        self.formation_heading_threshold = 30  # degrees - max heading difference
        
        # Time window for formation detection
        self.formation_time_window = 300  # 5 minutes
        
        # Fleet tracking
        self.detected_formations = {}
        self.formation_history = []
        
        # Special formation patterns
        self.formation_patterns = {
            'presidential_escort': {
                'callsigns': ['AF1', 'AF2', 'SAM'],
                'min_aircraft': 2,
                'max_distance': 100,  # km
                'description': 'Presidential Escort Formation'
            },
            'refueling_operation': {
                'callsigns': ['KC-', 'RCH', 'REACH'],
                'min_aircraft': 2,
                'max_distance': 75,
                'description': 'Air-to-Air Refueling Operation'
            },
            'tactical_formation': {
                'callsigns': ['KNIFE', 'SPAR', 'CONVOY'],
                'min_aircraft': 3,
                'max_distance': 25,
                'description': 'Tactical Military Formation'
            },
            'training_formation': {
                'callsigns': ['T-', 'TRAINER', 'STUDENT'],
                'min_aircraft': 2,
                'max_distance': 15,
                'description': 'Training Formation Flight'
            },
            'bomber_formation': {
                'callsigns': ['BONE', 'SPIRIT', 'BUFF'],
                'min_aircraft': 2,
                'max_distance': 50,
                'description': 'Strategic Bomber Formation'
            },
            'fighter_formation': {
                'callsigns': ['VIPER', 'EAGLE', 'RAPTOR'],
                'min_aircraft': 2,
                'max_distance': 20,
                'description': 'Fighter Aircraft Formation'
            }
        }
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two coordinates using Haversine formula"""
        try:
            # Convert latitude and longitude from degrees to radians
            lat1_rad = math.radians(lat1)
            lon1_rad = math.radians(lon1)
            lat2_rad = math.radians(lat2)
            lon2_rad = math.radians(lon2)
            
            # Haversine formula
            dlat = lat2_rad - lat1_rad
            dlon = lon2_rad - lon1_rad
            a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
            c = 2 * math.asin(math.sqrt(a))
            
            # Radius of earth in kilometers
            r = 6371
            
            return c * r
        except:
            return float('inf')
    
    def calculate_heading_difference(self, heading1: float, heading2: float) -> float:
        """Calculate the smallest angle difference between two headings"""
        try:
            diff = abs(heading1 - heading2)
            return min(diff, 360 - diff)
        except:
            return float('inf')
    
    def is_aircraft_in_formation(self, aircraft1: Dict, aircraft2: Dict) -> bool:
        """Check if two aircraft are flying in formation"""
        try:
            # Extract position data
            lat1 = aircraft1.get('latitude')
            lon1 = aircraft1.get('longitude')
            alt1 = aircraft1.get('altitude', 0)
            speed1 = aircraft1.get('velocity', 0)
            heading1 = aircraft1.get('heading', 0)
            
            lat2 = aircraft2.get('latitude')
            lon2 = aircraft2.get('longitude')
            alt2 = aircraft2.get('altitude', 0)
            speed2 = aircraft2.get('velocity', 0)
            heading2 = aircraft2.get('heading', 0)
            
            # Check if all required data is available
            if None in [lat1, lon1, lat2, lon2]:
                return False
            
            # Calculate differences
            distance = self.calculate_distance(lat1, lon1, lat2, lon2)
            altitude_diff = abs(alt1 - alt2) if alt1 and alt2 else float('inf')
            speed_diff = abs(speed1 - speed2) if speed1 and speed2 else float('inf')
            heading_diff = self.calculate_heading_difference(heading1, heading2) if heading1 and heading2 else float('inf')
            
            # Check formation criteria
            in_formation = (
                distance <= self.formation_distance_threshold and
                altitude_diff <= self.formation_altitude_threshold and
                speed_diff <= self.formation_speed_threshold and
                heading_diff <= self.formation_heading_threshold
            )
            
            if in_formation:
                logger.debug(f"Formation detected: Distance={distance:.1f}km, "
                           f"Alt_diff={altitude_diff}ft, Speed_diff={speed_diff}kt, "
                           f"Heading_diff={heading_diff}°")
            
            return in_formation
            
        except Exception as e:
            logger.error(f"Error checking formation: {e}")
            return False
    
    def identify_formation_type(self, aircraft_list: List[Dict]) -> Dict:
        """Identify the type of formation based on aircraft callsigns and characteristics"""
        try:
            callsigns = [aircraft.get('callsign', '').upper() for aircraft in aircraft_list]
            aircraft_count = len(aircraft_list)
            
            # Check against known formation patterns
            for pattern_name, pattern_config in self.formation_patterns.items():
                pattern_callsigns = pattern_config['callsigns']
                
                # Check if any aircraft match the pattern callsigns
                matches = 0
                for callsign in callsigns:
                    for pattern_callsign in pattern_callsigns:
                        if pattern_callsign in callsign:
                            matches += 1
                            break
                
                # If enough matches and meets minimum aircraft requirement
                if matches >= pattern_config['min_aircraft'] and aircraft_count >= pattern_config['min_aircraft']:
                    return {
                        'formation_type': pattern_name,
                        'description': pattern_config['description'],
                        'match_confidence': matches / aircraft_count,
                        'aircraft_count': aircraft_count
                    }
            
            # Default formation classification
            if aircraft_count >= 4:
                return {
                    'formation_type': 'large_formation',
                    'description': 'Large Military Formation',
                    'match_confidence': 0.7,
                    'aircraft_count': aircraft_count
                }
            elif aircraft_count == 3:
                return {
                    'formation_type': 'flight_formation',
                    'description': 'Military Flight Formation',
                    'match_confidence': 0.6,
                    'aircraft_count': aircraft_count
                }
            else:
                return {
                    'formation_type': 'pair_formation',
                    'description': 'Military Pair Formation',
                    'match_confidence': 0.5,
                    'aircraft_count': aircraft_count
                }
                
        except Exception as e:
            logger.error(f"Error identifying formation type: {e}")
            return {
                'formation_type': 'unknown_formation',
                'description': 'Unidentified Military Formation',
                'match_confidence': 0.3,
                'aircraft_count': len(aircraft_list)
            }
    
    def detect_formations(self, aircraft_list: List[Dict]) -> List[Dict]:
        """Detect all formations in the provided aircraft list"""
        formations = []
        processed_aircraft = set()
        
        try:
            for i, aircraft1 in enumerate(aircraft_list):
                if i in processed_aircraft:
                    continue
                
                # Find all aircraft in formation with this one
                formation_group = [aircraft1]
                formation_indices = {i}
                
                for j, aircraft2 in enumerate(aircraft_list):
                    if j <= i or j in processed_aircraft:
                        continue
                    
                    # Check if aircraft2 is in formation with any aircraft in current group
                    in_formation_with_group = False
                    for group_aircraft in formation_group:
                        if self.is_aircraft_in_formation(group_aircraft, aircraft2):
                            in_formation_with_group = True
                            break
                    
                    if in_formation_with_group:
                        formation_group.append(aircraft2)
                        formation_indices.add(j)
                
                # If we found a formation (2+ aircraft)
                if len(formation_group) >= 2:
                    formation_info = self.identify_formation_type(formation_group)
                    
                    # Calculate formation center
                    center_lat = sum(a.get('latitude', 0) for a in formation_group) / len(formation_group)
                    center_lon = sum(a.get('longitude', 0) for a in formation_group) / len(formation_group)
                    avg_altitude = sum(a.get('altitude', 0) for a in formation_group) / len(formation_group)
                    avg_speed = sum(a.get('velocity', 0) for a in formation_group) / len(formation_group)
                    
                    formation = {
                        'formation_id': f"FORM_{int(time.time())}_{i}",
                        'aircraft': formation_group,
                        'formation_info': formation_info,
                        'center_position': {
                            'latitude': center_lat,
                            'longitude': center_lon,
                            'altitude': avg_altitude,
                            'speed': avg_speed
                        },
                        'detection_time': datetime.utcnow(),
                        'aircraft_count': len(formation_group)
                    }
                    
                    formations.append(formation)
                    processed_aircraft.update(formation_indices)
                    
                    logger.info(f"🛩️ FORMATION DETECTED: {formation_info['description']} "
                               f"with {len(formation_group)} aircraft")
            
            return formations
            
        except Exception as e:
            logger.error(f"Error detecting formations: {e}")
            return []
    
    def generate_formation_report(self, formation: Dict) -> Dict:
        """Generate detailed formation report for Discord notification"""
        try:
            formation_info = formation['formation_info']
            aircraft_list = formation['aircraft']
            center_pos = formation['center_position']
            
            # Create callsign list
            callsigns = [aircraft.get('callsign', 'UNKNOWN') for aircraft in aircraft_list]
            
            # Calculate formation span (max distance between any two aircraft)
            max_distance = 0
            for i, aircraft1 in enumerate(aircraft_list):
                for j, aircraft2 in enumerate(aircraft_list[i+1:], i+1):
                    lat1, lon1 = aircraft1.get('latitude'), aircraft1.get('longitude')
                    lat2, lon2 = aircraft2.get('latitude'), aircraft2.get('longitude')
                    if all([lat1, lon1, lat2, lon2]):
                        distance = self.calculate_distance(lat1, lon1, lat2, lon2)
                        max_distance = max(max_distance, distance)
            
            # Determine mission assessment
            mission_type = "Unknown Mission"
            if 'presidential' in formation_info['formation_type']:
                mission_type = "Presidential Transport Mission"
            elif 'refueling' in formation_info['formation_type']:
                mission_type = "Air-to-Air Refueling Mission"
            elif 'tactical' in formation_info['formation_type']:
                mission_type = "Tactical Military Operation"
            elif 'bomber' in formation_info['formation_type']:
                mission_type = "Strategic Bomber Mission"
            elif 'fighter' in formation_info['formation_type']:
                mission_type = "Fighter Aircraft Mission"
            elif 'training' in formation_info['formation_type']:
                mission_type = "Training Exercise"
            
            report = {
                'title': f"⚡ MILITARY FORMATION DETECTED",
                'formation_type': formation_info['description'],
                'mission_assessment': mission_type,
                'aircraft_count': len(aircraft_list),
                'callsigns': callsigns,
                'formation_span': f"{max_distance:.1f} km",
                'center_position': center_pos,
                'confidence': formation_info['match_confidence'],
                'detection_time': formation['detection_time'],
                'priority_level': self.assess_formation_priority(formation)
            }
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating formation report: {e}")
            return {}
    
    def assess_formation_priority(self, formation: Dict) -> str:
        """Assess the priority level of a detected formation"""
        try:
            formation_type = formation['formation_info']['formation_type']
            aircraft_count = formation['aircraft_count']
            callsigns = [aircraft.get('callsign', '') for aircraft in formation['aircraft']]
            
            # High priority formations
            high_priority_indicators = ['AF1', 'AF2', 'SAM', 'PRESIDENTIAL', 'KNIFE', 'JANET']
            if any(indicator in ' '.join(callsigns).upper() for indicator in high_priority_indicators):
                return "HIGH"
            
            # Medium priority formations
            if 'bomber' in formation_type or 'tactical' in formation_type or aircraft_count >= 4:
                return "MEDIUM"
            
            # Low priority formations
            if 'training' in formation_type:
                return "LOW"
            
            return "MEDIUM"
            
        except:
            return "MEDIUM"

    def should_notify_formation(self, formation: Dict) -> bool:
        """Determine if we should send a notification for this formation"""
        try:
            formation_id = formation.get('formation_id')
            
            # Check if we've already notified about this formation recently
            current_time = time.time()
            
            if formation_id in self.detected_formations:
                last_notification = self.detected_formations[formation_id]
                if current_time - last_notification < 1800:  # 30 minutes cooldown
                    return False
            
            # Update notification tracking
            self.detected_formations[formation_id] = current_time
            
            # Always notify for formations with 2+ aircraft
            return formation['aircraft_count'] >= 2
            
        except:
            return True

# Test function for formation detection
async def test_formation_detection():
    """Test the formation detection system with sample data"""
    detector = FleetFormationDetector()
    
    # Sample aircraft data for testing
    test_aircraft = [
        {
            'callsign': 'RCH501',
            'latitude': 38.8108,
            'longitude': -76.8669,
            'altitude': 25000,
            'velocity': 450,
            'heading': 90,
            'icao24': 'AE1234'
        },
        {
            'callsign': 'RCH502',
            'latitude': 38.8200,
            'longitude': -76.8500,
            'altitude': 25100,
            'velocity': 455,
            'heading': 92,
            'icao24': 'AE1235'
        },
        {
            'callsign': 'AF1',
            'latitude': 38.8000,
            'longitude': -76.8800,
            'altitude': 24900,
            'velocity': 448,
            'heading': 88,
            'icao24': 'AE0001'
        }
    ]
    
    formations = detector.detect_formations(test_aircraft)
    
    for formation in formations:
        report = detector.generate_formation_report(formation)
        print(f"\n🛩️ Formation Report:")
        print(f"Type: {report.get('formation_type')}")
        print(f"Aircraft: {report.get('callsigns')}")
        print(f"Mission: {report.get('mission_assessment')}")
        print(f"Priority: {report.get('priority_level')}")

if __name__ == "__main__":
    asyncio.run(test_formation_detection())