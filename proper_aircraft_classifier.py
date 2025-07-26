#!/usr/bin/env python3
"""
Proper Aircraft Classification System
Fixes all mixed-up military/corporate/airline classifications
"""

import sqlite3
import logging
import re
from typing import Dict, Tuple, Optional

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ProperAircraftClassifier:
    def __init__(self):
        self.military_patterns = {
            # US Military Callsigns
            'USAF': ['RCH', 'REACH', 'SPAR', 'GOFER', 'RULER', 'CONVOY', 'CNV'],
            'USN': ['NAVY', 'BLUE', 'RAZOR'],
            'USMC': ['MARINE', 'VMFA', 'VMGR'],
            'USCG': ['COAST', 'RESCUE'],
            'PRESIDENTIAL': ['SAM', 'AF1', 'AF2', 'VENUS', 'EXEC1F'],
            
            # International Military
            'RAF': ['ASCOT', 'BLACKJACK', 'RAFAIR'],
            'GAF': ['GAF', 'GAFTT', 'GERMAN'],
            'FRENCH': ['COTAM', 'CTM'],
            'CANADIAN': ['CFC', 'CANFORCE'],
            'AUSTRALIAN': ['AUSSIE', 'RAAF'],
            'NATO': ['NATO'],
            
            # Military Aircraft Models
            'FIGHTERS': ['F-16', 'F-15', 'F-22', 'F-35', 'F/A-18', 'RAPTOR', 'EAGLE', 'FALCON', 'HORNET'],
            'BOMBERS': ['B-1', 'B-2', 'B-52', 'LANCER', 'SPIRIT', 'STRATOFORTRESS'],
            'TRANSPORTS': ['C-17', 'C-130', 'C-5', 'GLOBEMASTER', 'HERCULES', 'GALAXY'],
            'TANKERS': ['KC-135', 'KC-46', 'KC-10', 'STRATOTANKER', 'PEGASUS', 'EXTENDER'],
            'HELICOPTERS': ['MH-60', 'UH-60', 'CH-47', 'BLACK HAWK', 'CHINOOK', 'SEAHAWK']
        }
        
        self.airline_codes = {
            'AAL': 'AMERICAN AIRLINES', 'AAR': 'AMERICAN AIRLINES',
            'UAL': 'UNITED AIRLINES', 'UAR': 'UNITED AIRLINES',
            'DAL': 'DELTA AIR LINES', 'DLH': 'LUFTHANSA',
            'BAW': 'BRITISH AIRWAYS', 'AFR': 'AIR FRANCE',
            'KLM': 'KLM', 'SWA': 'SOUTHWEST AIRLINES',
            'JBU': 'JETBLUE AIRWAYS', 'ASA': 'ALASKA AIRLINES',
            'FFT': 'FRONTIER AIRLINES', 'SWG': 'SUNWING',
            'EWG': 'EUROWINGS', 'TUI': 'TUI AIRWAYS'
        }
        
        self.corporate_patterns = [
            'NETJETS', 'FLEXJET', 'VISTAJET', 'WHEELS UP',
            'EXECUTIVE', 'PRIVATE', 'CORP', 'LLC'
        ]
    
    def classify_aircraft_properly(self, callsign: str, registration: str, manufacturer: str, 
                                   model: str, operator: str) -> Tuple[str, str, Dict]:
        """
        Properly classify aircraft with accurate category and operation type
        Returns: (category, operation_type, details)
        """
        callsign = callsign.upper() if callsign else ''
        registration = registration.upper() if registration else ''
        manufacturer = manufacturer.upper() if manufacturer else ''
        model = model.upper() if model else ''
        operator = operator.upper() if operator else ''
        
        # MILITARY CLASSIFICATION - Highest Priority
        military_result = self._classify_military(callsign, registration, manufacturer, model, operator)
        if military_result:
            return military_result
        
        # AIRLINE CLASSIFICATION
        airline_result = self._classify_airline(callsign, registration, operator)
        if airline_result:
            return airline_result
        
        # CORPORATE CLASSIFICATION (Default for non-military, non-airline)
        return self._classify_corporate(callsign, registration, manufacturer, model, operator)
    
    def _classify_military(self, callsign: str, registration: str, manufacturer: str, 
                          model: str, operator: str) -> Optional[Tuple[str, str, Dict]]:
        """Classify military aircraft with proper operation types"""
        
        # Check military callsign patterns
        for service, patterns in self.military_patterns.items():
            for pattern in patterns:
                if pattern in callsign:
                    return self._get_military_details(service, callsign, model, operator)
        
        # Check military aircraft models
        for category, models in self.military_patterns.items():
            if category in ['FIGHTERS', 'BOMBERS', 'TRANSPORTS', 'TANKERS', 'HELICOPTERS']:
                for aircraft_model in models:
                    if aircraft_model in model:
                        return ('MILITARY', self._get_military_operation_type(category, model), {
                            'service_branch': self._determine_service_branch(operator),
                            'mission_category': category,
                            'aircraft_type': model,
                            'security_level': 'CLASSIFIED' if category == 'FIGHTERS' else 'ROUTINE'
                        })
        
        # Check military operators
        military_operators = [
            'US AIR FORCE', 'US NAVY', 'US MARINE CORPS', 'US COAST GUARD', 'US ARMY',
            'ROYAL AIR FORCE', 'GERMAN AIR FORCE', 'FRENCH AIR FORCE', 'LUFTWAFFE',
            'ROYAL NAVY', 'MARINE NATIONALE', 'CANADIAN FORCES'
        ]
        
        for mil_op in military_operators:
            if mil_op in operator:
                return ('MILITARY', 'Military Operations', {
                    'service_branch': mil_op,
                    'mission_category': 'Military Transport',
                    'aircraft_type': model or 'Military Aircraft',
                    'security_level': 'ROUTINE'
                })
        
        # Check military registration patterns
        if self._is_military_registration(registration):
            return ('MILITARY', 'Military Operations', {
                'service_branch': 'UNKNOWN MILITARY',
                'mission_category': 'Military Operations',
                'aircraft_type': model or 'Military Aircraft',
                'security_level': 'ROUTINE'
            })
        
        return None
    
    def _classify_airline(self, callsign: str, registration: str, operator: str) -> Optional[Tuple[str, str, Dict]]:
        """Classify commercial airline aircraft"""
        
        # Check airline callsign codes
        for code, airline_name in self.airline_codes.items():
            if callsign.startswith(code) or code in callsign:
                return ('AIRLINE', 'Commercial Aviation', {
                    'airline_name': airline_name,
                    'flight_type': 'Scheduled Service',
                    'operation_category': 'Passenger/Cargo',
                    'regulatory_status': 'Part 121'
                })
        
        # Check operator names for airlines
        airline_operators = [
            'AIRLINES', 'AIRWAYS', 'AIR LINES', 'CARGO', 'EXPRESS'
        ]
        
        for airline_op in airline_operators:
            if airline_op in operator:
                return ('AIRLINE', 'Commercial Aviation', {
                    'airline_name': operator,
                    'flight_type': 'Scheduled Service',
                    'operation_category': 'Commercial Transport',
                    'regulatory_status': 'Part 121'
                })
        
        return None
    
    def _classify_corporate(self, callsign: str, registration: str, manufacturer: str, 
                           model: str, operator: str) -> Tuple[str, str, Dict]:
        """Classify corporate/private aircraft"""
        
        # Check for charter/fractional ownership
        for corp_pattern in self.corporate_patterns:
            if corp_pattern in callsign or corp_pattern in operator:
                return ('CORPORATE', 'Business Aviation', {
                    'operation_type': 'Charter/Fractional',
                    'aircraft_category': 'Business Jet',
                    'usage_type': 'Corporate Transport',
                    'regulatory_status': 'Part 91/135'
                })
        
        # Business jet manufacturers and models
        business_aircraft = {
            'GULFSTREAM': ['G650', 'G550', 'G450', 'G280'],
            'BOMBARDIER': ['GLOBAL', 'CHALLENGER', 'LEARJET'],
            'CESSNA': ['CITATION'],
            'DASSAULT': ['FALCON'],
            'EMBRAER': ['LEGACY', 'PHENOM', 'PRAETOR']
        }
        
        for mfg, models in business_aircraft.items():
            if mfg in manufacturer:
                for biz_model in models:
                    if biz_model in model:
                        return ('CORPORATE', 'Business Aviation', {
                            'operation_type': 'Private/Corporate',
                            'aircraft_category': 'Business Jet',
                            'usage_type': 'Executive Transport',
                            'regulatory_status': 'Part 91'
                        })
        
        # Default corporate classification
        return ('CORPORATE', 'General Aviation', {
            'operation_type': 'Private',
            'aircraft_category': 'General Aviation',
            'usage_type': 'Personal/Business',
            'regulatory_status': 'Part 91'
        })
    
    def _get_military_details(self, service: str, callsign: str, model: str, operator: str) -> Tuple[str, str, Dict]:
        """Get detailed military classification"""
        
        operation_types = {
            'USAF': 'Air Force Operations',
            'USN': 'Naval Aviation',
            'USMC': 'Marine Corps Operations',
            'USCG': 'Coast Guard Operations',
            'PRESIDENTIAL': 'Presidential Transport',
            'RAF': 'Royal Air Force Operations',
            'GAF': 'German Air Force Operations',
            'FRENCH': 'French Air Force Operations',
            'CANADIAN': 'Canadian Forces Operations',
            'AUSTRALIAN': 'Australian Defence Force',
            'NATO': 'NATO Operations'
        }
        
        return ('MILITARY', operation_types.get(service, 'Military Operations'), {
            'service_branch': service,
            'mission_category': self._get_mission_category(callsign, model),
            'aircraft_type': model or 'Military Aircraft',
            'security_level': self._get_security_level(callsign, service)
        })
    
    def _get_military_operation_type(self, category: str, model: str) -> str:
        """Get specific military operation type"""
        operation_map = {
            'FIGHTERS': 'Fighter Operations',
            'BOMBERS': 'Strategic Bombing',
            'TRANSPORTS': 'Military Transport',
            'TANKERS': 'Aerial Refueling',
            'HELICOPTERS': 'Rotorcraft Operations'
        }
        return operation_map.get(category, 'Military Operations')
    
    def _determine_service_branch(self, operator: str) -> str:
        """Determine military service branch"""
        if 'AIR FORCE' in operator:
            return 'AIR FORCE'
        elif 'NAVY' in operator:
            return 'NAVY'
        elif 'MARINE' in operator:
            return 'MARINES'
        elif 'COAST GUARD' in operator:
            return 'COAST GUARD'
        elif 'ARMY' in operator:
            return 'ARMY'
        else:
            return 'UNKNOWN MILITARY'
    
    def _is_military_registration(self, registration: str) -> bool:
        """Check if registration follows military patterns"""
        military_reg_patterns = [
            r'^\d{2}-\d{4}$',  # US Military: 86-0025
            r'^ZZ\d{3}$',      # UK Military: ZZ175
            r'^\d{2}\+\d{2}$', # German Military: 84+04
            r'^\d{3}$',        # French Military: 141
            r'^1\d{5}$'        # US Navy BuNo: 163263
        ]
        
        for pattern in military_reg_patterns:
            if re.match(pattern, registration):
                return True
        return False
    
    def _get_mission_category(self, callsign: str, model: str) -> str:
        """Determine mission category from callsign and model"""
        if any(x in callsign for x in ['REACH', 'CONVOY', 'SPAR']):
            return 'Strategic Transport'
        elif any(x in callsign for x in ['SAM', 'AF1', 'AF2']):
            return 'VIP Transport'
        elif any(x in model for x in ['F-', 'FIGHTER', 'RAPTOR', 'EAGLE']):
            return 'Fighter Operations'
        elif any(x in model for x in ['KC-', 'TANKER']):
            return 'Aerial Refueling'
        elif any(x in model for x in ['B-', 'BOMBER']):
            return 'Strategic Operations'
        else:
            return 'Military Transport'
    
    def _get_security_level(self, callsign: str, service: str) -> str:
        """Determine security classification level"""
        if service == 'PRESIDENTIAL' or 'SAM' in callsign:
            return 'TOP SECRET'
        elif any(x in callsign for x in ['CLASSIFIED', 'JANET', 'COPPER']):
            return 'SECRET'
        elif service in ['FIGHTERS', 'BOMBERS']:
            return 'CLASSIFIED'
        else:
            return 'ROUTINE'

# Test the classifier
if __name__ == "__main__":
    classifier = ProperAircraftClassifier()
    
    # Test cases
    test_cases = [
        ('RCH123', '03-3115', 'BOEING', 'C-17A GLOBEMASTER III', 'US AIR FORCE'),
        ('AAL1234', 'N825AA', 'BOEING', '737-800', 'AMERICAN AIRLINES'),
        ('N628TS', 'N628TS', 'GULFSTREAM', 'G650ER', 'PRIVATE'),
        ('SAM123', '28000', 'BOEING', 'VC-25A', 'US AIR FORCE'),
        ('GAF123', 'ZZ175', 'BOEING', 'C-17A', 'ROYAL AIR FORCE')
    ]
    
    print("PROPER AIRCRAFT CLASSIFICATION TEST:")
    print("=" * 80)
    
    for callsign, reg, mfg, model, operator in test_cases:
        category, operation, details = classifier.classify_aircraft_properly(
            callsign, reg, mfg, model, operator
        )
        print(f"Aircraft: {callsign} ({reg})")
        print(f"  Category: {category}")
        print(f"  Operation: {operation}")
        print(f"  Details: {details}")
        print("-" * 40)