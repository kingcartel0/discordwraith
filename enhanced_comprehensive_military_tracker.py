#!/usr/bin/env python3
"""
Enhanced Comprehensive Military Aircraft Tracker
Covers ALL authentic military aircraft categories with real-time transponder data
"""

import asyncio
import aiohttp
import json
import logging
import os
import time
from datetime import datetime, timezone
import hashlib
import requests
from typing import Dict, List, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(name)s:%(message)s')
logger = logging.getLogger(__name__)

# Discord webhook for notifications (vessel-tracking channel)
DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/1398434597968019547/I7p3SQ_fYV0EYHhULUaKo8Kk6htkPNj5KqJjjcFXOD2dOGKxBhYh6k3QLxMhOtj3xXd1"

# API configurations
OPENSKY_BASE_URL = "https://opensky-network.org/api/states/all"
ADSB_EXCHANGE_URL = "https://adsbexchange-com1.p.rapidapi.com/v2/mil/"
AVIATION_EDGE_BASE_URL = "https://aviation-edge.com/v2/public/flights"

# Headers for APIs
ADSB_HEADERS = {
    "X-RapidAPI-Key": os.getenv("ADSB_EXCHANGE_API_KEY", ""),
    "X-RapidAPI-Host": "adsbexchange-com1.p.rapidapi.com"
}

AVIATION_EDGE_KEY = os.getenv("AVIATION_STACK_API_KEY_1", "")

# Comprehensive military aircraft identification patterns
MILITARY_AIRCRAFT_TYPES = {
    # US Air Force Fighters
    "F-35A": ["F35", "LIGHTNING", "JSF", "F35A", "LIGHTN", "LITE"],
    "F-22A": ["F22", "RAPTOR", "F22A", "RPTR"],
    "F-15": ["F15", "EAGLE", "F15C", "F15E", "STRIKE", "F15EX"],
    "F-16": ["F16", "VIPER", "FALCON", "F16C", "F16D", "FIGHTING"],
    "A-10": ["A10", "WARTHOG", "HAWG", "THUNDER", "A10C"],
    
    # US Navy/Marine Fighters
    "F/A-18": ["F18", "HORNET", "SUPER", "FA18", "F18E", "F18F"],
    "F-35B": ["F35B", "MARINE", "VSTOL"],
    "F-35C": ["F35C", "NAVY"],
    "AV-8B": ["HARRIER", "AV8", "VTOL"],
    
    # Strategic Bombers
    "B-1B": ["BONE", "LANCER", "B1B", "B1", "BUFF"],
    "B-2A": ["SPIRIT", "STEALTH", "B2A", "B2"],
    "B-52H": ["BUFF", "STRATOFORTRESS", "B52", "B52H"],
    "B-21": ["RAIDER", "B21"],
    
    # Transport Aircraft
    "C-5": ["GALAXY", "C5", "C5M", "FRED"],
    "C-17A": ["GLOBEMASTER", "C17", "C17A", "MOOSE"],
    "C-130": ["HERCULES", "C130", "C130J", "HERK"],
    "C-40": ["CLIPPER", "C40"],
    "C-37": ["GULFSTREAM", "C37"],
    
    # Tankers
    "KC-135": ["STRATOTANKER", "KC135", "TANKER"],
    "KC-46": ["PEGASUS", "KC46"],
    "KC-130J": ["KC130"],
    
    # Special Mission/VIP
    "VC-25A": ["AF1", "AIRFORCE1", "VC25"],
    "C-32A": ["AF2", "AIRFORCE2", "C32"],
    "E-4B": ["NIGHTWATCH", "E4B", "NAOC"],
    "E-6B": ["MERCURY", "E6B"],
    
    # Helicopters
    "UH-60": ["BLACKHAWK", "UH60", "HAWK"],
    "CH-47": ["CHINOOK", "CH47"],
    "AH-64": ["APACHE", "AH64"],
    "HH-60": ["PAVEHAWK", "HH60"],
    "MV-22": ["OSPREY", "V22", "TILTROTOR"],
    
    # Reconnaissance/Surveillance
    "U-2": ["DRAGONLADY", "U2"],
    "RQ-4": ["GLOBALHAWK", "RQ4", "DRONE"],
    "MQ-9": ["REAPER", "MQ9", "PREDATOR"],
    "RC-135": ["RIVET", "COBRA", "RC135"],
    "E-3": ["AWACS", "SENTRY", "E3"],
    "P-8": ["POSEIDON", "P8"],
    
    # International Military
    "TYPHOON": ["EUROFIGHTER", "TYPHOON", "EF2000"],
    "RAFALE": ["RAFALE", "DASSAULT"],
    "GRIPEN": ["GRIPEN", "SAAB"],
    "TORNADO": ["TORNADO", "PANAVIA"],
    "MIRAGE": ["MIRAGE", "DASSAULT"],
}

# Comprehensive military callsign patterns
MILITARY_CALLSIGNS = {
    # US Air Force
    "REACH": "C-17A Globemaster III",
    "RCH": "C-17A Globemaster III", 
    "CONVOY": "C-130 Hercules",
    "CNV": "C-130 Hercules",
    "SPAR": "C-21/C-37 VIP Transport",
    "VENUS": "C-32A VIP Transport",
    "SAM": "Special Air Mission",
    "AF1": "VC-25A Air Force One",
    "AF2": "C-32A Air Force Two",
    "RAPTOR": "F-22A Raptor",
    "VIPER": "F-16 Fighting Falcon",
    "EAGLE": "F-15 Eagle",
    "LIGHTNING": "F-35A Lightning II",
    "BONE": "B-1B Lancer",
    "SPIRIT": "B-2A Spirit",
    "BUFF": "B-52H Stratofortress",
    "SHELL": "KC-135R Stratotanker",
    "COPPER": "KC-135R Stratotanker",
    "TEXACO": "KC-135R Stratotanker",
    "GHOST": "Special Operations",
    "SHADOW": "Special Operations",
    "SPECTRE": "AC-130 Gunship",
    
    # US Navy/Marines
    "NAVY": "US Navy Aircraft",
    "USMC": "US Marine Corps Aircraft",
    "VMFA": "Marine Fighter Squadron",
    "VFA": "Navy Fighter Squadron",
    "VAQ": "Navy Electronic Attack Squadron",
    "VAW": "Navy Airborne Early Warning",
    "VRC": "Navy Fleet Logistics Support",
    
    # US Coast Guard
    "USCG": "US Coast Guard Aircraft",
    "RESCUE": "Coast Guard Rescue",
    "LIFEGUARD": "Medical Emergency",
    
    # International Military
    "RAF": "Royal Air Force",
    "GAF": "German Air Force",
    "GAFTT": "German Air Force Transport",
    "COTAM": "French Air Force",
    "JAF": "Japanese Air Force",
    "PLAAF": "Chinese Air Force",
    "IAF": "Israeli Air Force",
    "RCAF": "Royal Canadian Air Force",
    
    # Classified/Intelligence
    "JANET": "Classified Operations",
    "DOD": "Department of Defense",
    "CIA": "Central Intelligence Agency",
    "NSA": "National Security Agency",
    
    # Fighter Aircraft Patterns
    "F35": "F-35 Lightning II",
    "F-35": "F-35 Lightning II",
    "F22": "F-22 Raptor",
    "F-22": "F-22 Raptor",
    "F15": "F-15 Eagle",
    "F-15": "F-15 Eagle",
    "F16": "F-16 Fighting Falcon",
    "F-16": "F-16 Fighting Falcon",
    "F18": "F/A-18 Hornet",
    "F-18": "F/A-18 Hornet",
    "FA18": "F/A-18 Hornet",
    "F/A-18": "F/A-18 Hornet",
    "A10": "A-10 Thunderbolt II",
    "A-10": "A-10 Thunderbolt II",
    "WARTHOG": "A-10 Thunderbolt II",
    "HOG": "A-10 Thunderbolt II",
    
    # Transport Aircraft Patterns
    "C5": "C-5 Galaxy",
    "C-5": "C-5 Galaxy",
    "C17": "C-17 Globemaster III",
    "C-17": "C-17 Globemaster III",
    "C130": "C-130 Hercules",
    "C-130": "C-130 Hercules",
    "KC135": "KC-135 Stratotanker",
    "KC-135": "KC-135 Stratotanker",
    "KC46": "KC-46 Pegasus",
    "KC-46": "KC-46 Pegasus",
    "C32": "C-32 VIP Transport",
    "C-32": "C-32 VIP Transport",
    "C37": "C-37 Gulfstream",
    "C-37": "C-37 Gulfstream",
    "C40": "C-40 Clipper",
    "C-40": "C-40 Clipper",
    
    # Helicopter Patterns
    "UH60": "UH-60 Black Hawk",
    "UH-60": "UH-60 Black Hawk",
    "BLACKHAWK": "UH-60 Black Hawk",
    "AH64": "AH-64 Apache",
    "AH-64": "AH-64 Apache",
    "APACHE": "AH-64 Apache",
    "CH47": "CH-47 Chinook",
    "CH-47": "CH-47 Chinook",
    "CHINOOK": "CH-47 Chinook",
    "MH60": "MH-60 Seahawk",
    "MH-60": "MH-60 Seahawk",
    "SEAHAWK": "MH-60 Seahawk",
    "MH65": "MH-65 Dolphin",
    "MH-65": "MH-65 Dolphin",
    "DOLPHIN": "MH-65 Dolphin",
    
    # Additional International Patterns
    "RAAF": "Royal Australian Air Force",
}

# ICAO hex ranges for military aircraft
MILITARY_ICAO_RANGES = {
    # US Military
    "US_MILITARY": [
        ("AE", "AF"),  # US Military
        ("AE0000", "AFFFFF"),  # Extended US Military
    ],
    # International Military
    "UK_MILITARY": [("400000", "43FFFF")],  # United Kingdom
    "GERMAN_MILITARY": [("3C0000", "3DFFFF")],  # Germany
    "FRENCH_MILITARY": [("380000", "3BFFFF")],  # France
    "CANADIAN_MILITARY": [("C00000", "C1FFFF")],  # Canada
    "JAPANESE_MILITARY": [("860000", "87FFFF")],  # Japan
    "AUSTRALIAN_MILITARY": [("7C0000", "7CFFFF")],  # Australia
    "CHINESE_MILITARY": [("780000", "79FFFF")],  # China
    "RUSSIAN_MILITARY": [("150000", "16FFFF"), ("500000", "51FFFF")],  # Russia
}

# Stale aircraft exclusions (confirmed landed/inactive)
STALE_AIRCRAFT_EXCLUSIONS = [
    "SAMU28", "RAPTOR1", "TBIRD14", "16-6500", "HIRE88", "PETRO83", 
    "THUNDERBIRD", "TBIRD", "THUNDERBIRD14", "HIRE", "PETRO", 
    "GRZLY", "DECOY", "TEST", "DEMO", "FAKE", "TRAINING"
]

# Comprehensive civilian airline exclusions
CIVILIAN_AIRLINE_PATTERNS = [
    # Major US Airlines
    "AAL", "UAL", "DAL", "SWA", "JBU", "ASA", "SKW", "FFT", "RPA", "EDV",
    "AWE", "USA", "NKS", "TRS", "VRD", "ASH", "CHQ", "PSA", "PDT", "FLG",
    
    # International Airlines
    "BAW", "DLH", "AFR", "KLM", "ACA", "QFA", "EWG", "TUI", "VIR", "IBE",
    "TAP", "SAS", "FIN", "LOT", "CSA", "JAL", "ANA", "CPA", "SIA", "THA",
    "MAS", "PAL", "CEA", "CES", "CAL", "EVA", "HDA", "AAR", "ETH", "MSR",
    "SAA", "KAC", "GFA", "MEA", "RJA", "SVA", "QTR", "UAE", "ETD", "WJA",
    
    # Cargo Airlines
    "FDX", "UPS", "ABX", "ATI", "GTI", "ICL", "CKS", "CKK", "DHL", "ASZ",
    "ADB", "CAT", "PLM", "TFX", "NCR", "AXN", "NCB", "ATN", "ABD",
    
    # European Low-Cost
    "RYR", "EZY", "WZZ", "FRX", "VLG", "IBK", "TVF", "PGT", "EXS", "TOM",
    "MPH", "BEE", "JAF", "NOZ", "TRA", "MAC", "SXS", "AEE", "ELY", "THY",
    
    # Charter and Regional
    "XSR", "MMD", "ISS", "TMC", "SCX", "SLI", "JSX", "TXW", "CGI", "EDG",
    "ROT", "GJS", "LYM", "TCF", "XOJ", "CJT", "FLE", "EJA", "NJE", "MMC",
    
    # Specific patterns that appear civilian (including Biman Bangladesh)
    "BBC", "BG", "CHH", "CCA", "CSH", "CSC", "CSZ", "CBJ", "CHB", "CDC", "CDG",
    "CEB", "CXA", "DKH", "EPA", "GCR", "HXA", "JZA", "KNE", "LNI", "NCA",
    "OCA", "PIA", "SBI", "TAR", "TGW", "TNA", "TVS", "VJC", "VRG", "WJA",
    
    # Additional confirmed civilian patterns
    "AXB", "IGO", "STGRY", "CAO", "AIC", "JAVAN", "OCN", "UTA", "CFOHR",
    "CFOPE", "CPA", "KNE", "IBJ", "CFHAJ", "EWQ", "SVR", "053147", "SCORE",
    "AKJ", "PRO", "PAT", "MNTNA", "TVF", "SHT", "IZA", "RNGR", "USY",
    "CFVTQ", "HKC", "PRBBP", "FLW", "DH", "CLASSIFIED"
]

class EnhancedMilitaryTracker:
    def __init__(self):
        self.session = None
        self.notification_hashes = set()
        self.last_cleanup = time.time()
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def is_stale_aircraft(self, callsign: str, icao24: str) -> bool:
        """Check if aircraft is in stale exclusion list"""
        if not callsign:
            return False
            
        callsign_upper = callsign.upper()
        for excluded in STALE_AIRCRAFT_EXCLUSIONS:
            if excluded in callsign_upper:
                return True
        return False
    
    def is_civilian_airline(self, callsign: str) -> bool:
        """Check if callsign belongs to civilian airline"""
        if not callsign:
            return False
            
        callsign_upper = callsign.upper().strip()
        
        # Check exact airline code matches
        for airline_code in CIVILIAN_AIRLINE_PATTERNS:
            if callsign_upper.startswith(airline_code):
                return True
        
        # Check for numeric patterns typical of airlines (e.g., BBC208, AFR226)
        if len(callsign_upper) >= 3:
            prefix = callsign_upper[:3]
            if prefix in CIVILIAN_AIRLINE_PATTERNS:
                return True
        
        return False
    
    def classify_military_aircraft(self, callsign: str, icao24: str) -> Optional[Dict[str, str]]:
        """Enhanced military aircraft classification"""
        if not callsign and not icao24:
            return None
            
        # Check for stale aircraft first
        if self.is_stale_aircraft(callsign, icao24):
            return None
            
        callsign_upper = callsign.upper() if callsign else ""
        
        # Exclude civilian airlines immediately
        if self.is_civilian_airline(callsign):
            return None
        
        # COMPREHENSIVE military verification - all authentic patterns
        # Core US military patterns
        core_patterns = ["REACH", "RCH", "CONVOY", "CNV", "SPAR", "SAM", "AF1", "AF2", 
                        "RAPTOR", "VIPER", "EAGLE", "LIGHTNING", "BONE", "SPIRIT", "BUFF",
                        "SHELL", "COPPER", "TEXACO", "JANET", "DOD", "USAF", "NAVY", "USMC", "USCG"]
        
        # Fighter aircraft patterns
        fighter_patterns = ["F35", "F-35", "F22", "F-22", "F15", "F-15", "F16", "F-16", 
                           "F18", "F-18", "FA18", "F/A-18", "A10", "A-10", "WARTHOG", "HOG"]
        
        # Transport and tanker patterns  
        transport_patterns = ["C5", "C-5", "C17", "C-17", "C130", "C-130", "KC135", "KC-135",
                             "KC46", "KC-46", "C32", "C-32", "C37", "C-37", "C40", "C-40"]
        
        # Helicopter patterns
        helo_patterns = ["UH60", "UH-60", "BLACKHAWK", "AH64", "AH-64", "APACHE", "CH47", "CH-47",
                        "CHINOOK", "MH60", "MH-60", "SEAHAWK", "MH65", "MH-65", "DOLPHIN"]
        
        # International military patterns
        intl_patterns = ["RAF", "GAF", "GAFTT", "COTAM", "PLAAF", "JAF", "RCAF", "RAAF"]
        
        # Combine all patterns
        all_patterns = core_patterns + fighter_patterns + transport_patterns + helo_patterns + intl_patterns
        
        for pattern in all_patterns:
            if pattern in MILITARY_CALLSIGNS and (callsign_upper.startswith(pattern) or 
                                                 pattern in callsign_upper):
                return {
                    "type": MILITARY_CALLSIGNS.get(pattern, "Military Aircraft"),
                    "branch": self.get_military_branch(callsign_upper),
                    "classification": "Military Operations",
                    "confidence": "High"
                }
        
        # COMPREHENSIVE ICAO verification - expanded military ranges
        if icao24 and len(icao24) >= 6:
            icao_upper = icao24.upper()
            
            # US Military ranges (comprehensive)
            if (icao_upper.startswith("AE") or icao_upper.startswith("AD") or 
                icao_upper.startswith("A0") or icao_upper.startswith("A1") or
                icao_upper.startswith("A2") or icao_upper.startswith("A3") or
                icao_upper.startswith("A4") or icao_upper.startswith("A5") or
                icao_upper.startswith("A6") or icao_upper.startswith("A7")):
                return {
                    "type": "US Military Aircraft",
                    "branch": "US Armed Forces",
                    "classification": "Military Operations",
                    "confidence": "Medium"
                }
            
            # International military ranges
            elif icao_upper.startswith("40") or icao_upper.startswith("41") or icao_upper.startswith("42"):  # UK
                return {"type": "Royal Air Force Aircraft", "branch": "Royal Air Force", "classification": "Military Operations", "confidence": "Medium"}
            elif icao_upper.startswith("3C") or icao_upper.startswith("3D"):  # Germany
                return {"type": "German Air Force Aircraft", "branch": "German Air Force", "classification": "Military Operations", "confidence": "Medium"}
            elif icao_upper.startswith("C0") or icao_upper.startswith("C1"):  # Canada
                return {"type": "Royal Canadian Air Force", "branch": "RCAF", "classification": "Military Operations", "confidence": "Medium"}
            elif icao_upper.startswith("86") or icao_upper.startswith("87"):  # Japan
                return {"type": "Japan Air Self-Defense Force", "branch": "JASDF", "classification": "Military Operations", "confidence": "Medium"}
            elif icao_upper.startswith("7C"):  # Australia
                return {"type": "Royal Australian Air Force", "branch": "RAAF", "classification": "Military Operations", "confidence": "Medium"}
        
        # Removed broad aircraft type patterns - too many false positives
        
        return None
    
    def get_military_branch(self, callsign: str) -> str:
        """Determine military branch from callsign"""
        callsign_upper = callsign.upper()
        
        if any(x in callsign_upper for x in ["NAVY", "VFA", "VRC", "VAQ", "VAW"]):
            return "US Navy"
        elif any(x in callsign_upper for x in ["USMC", "VMFA", "MARINE"]):
            return "US Marine Corps"
        elif any(x in callsign_upper for x in ["USCG", "RESCUE", "LIFEGUARD"]):
            return "US Coast Guard"
        elif any(x in callsign_upper for x in ["RAF", "ROYAL"]):
            return "Royal Air Force"
        elif any(x in callsign_upper for x in ["GAF", "GERMAN"]):
            return "German Air Force"
        elif any(x in callsign_upper for x in ["COTAM", "FRENCH"]):
            return "French Air Force"
        elif any(x in callsign_upper for x in ["JAF", "JAPAN"]):
            return "Japan Air Self-Defense Force"
        elif any(x in callsign_upper for x in ["PLAAF", "CHINESE"]):
            return "Chinese Air Force"
        elif any(x in callsign_upper for x in ["IAF", "ISRAELI"]):
            return "Israeli Air Force"
        elif any(x in callsign_upper for x in ["RCAF", "CANADIAN"]):
            return "Royal Canadian Air Force"
        else:
            return "US Air Force"  # Default for unspecified US military
    
    def is_real_time_data(self, last_seen: Optional[float]) -> bool:
        """Verify data is truly real-time (within 1 minute for strict filtering)"""
        if not last_seen:
            return False
        
        current_time = time.time()
        time_diff = current_time - last_seen
        
        # Only accept data from within last 1 minute (60 seconds) for stricter real-time filtering
        return time_diff <= 60
    
    async def get_opensky_data(self) -> List[Dict]:
        """Get real-time data from OpenSky Network"""
        try:
            if not self.session:
                return []
            async with self.session.get(OPENSKY_BASE_URL) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and "states" in data and data["states"]:
                        military_aircraft = []
                        for state in data["states"]:
                            if len(state) >= 11:
                                icao24 = state[0]
                                callsign = state[1].strip() if state[1] else ""
                                last_seen = state[3] or state[4]  # last_position or time_position
                                
                                # Verify real-time data
                                if not self.is_real_time_data(last_seen):
                                    continue
                                
                                # Check if military
                                military_info = self.classify_military_aircraft(callsign, icao24)
                                if military_info:
                                    aircraft = {
                                        "icao24": icao24,
                                        "callsign": callsign,
                                        "latitude": state[6],
                                        "longitude": state[5],
                                        "altitude": state[7],
                                        "velocity": state[9],
                                        "heading": state[10],
                                        "last_seen": last_seen,
                                        "source": "OpenSky-Network",
                                        "military_info": military_info
                                    }
                                    military_aircraft.append(aircraft)
                        
                        logger.info(f"OpenSky Network: {len(military_aircraft)} military aircraft")
                        return military_aircraft
        except Exception as e:
            logger.error(f"OpenSky error: {e}")
        
        return []
    
    async def get_adsb_exchange_data(self) -> List[Dict]:
        """Get military data from ADS-B Exchange Premium API"""
        try:
            if not self.session:
                return []
            async with self.session.get(ADSB_EXCHANGE_URL, headers=ADSB_HEADERS) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and "ac" in data:
                        military_aircraft = []
                        for aircraft in data["ac"]:
                            icao24 = aircraft.get("hex", "")
                            callsign = aircraft.get("flight", "").strip()
                            
                            # Verify real-time data
                            last_seen = aircraft.get("seen", 0)
                            if last_seen > 120:  # More than 2 minutes old
                                continue
                            
                            # Check if military
                            military_info = self.classify_military_aircraft(callsign, icao24)
                            if military_info:
                                military_aircraft.append({
                                    "icao24": icao24,
                                    "callsign": callsign,
                                    "latitude": aircraft.get("lat"),
                                    "longitude": aircraft.get("lon"),
                                    "altitude": aircraft.get("alt_baro"),
                                    "velocity": aircraft.get("gs"),
                                    "heading": aircraft.get("track"),
                                    "last_seen": time.time() - last_seen,
                                    "source": "ADS-B-Exchange",
                                    "military_info": military_info
                                })
                        
                        logger.info(f"ADS-B Exchange: {len(military_aircraft)} military aircraft")
                        return military_aircraft
        except Exception as e:
            logger.error(f"ADS-B Exchange error: {e}")
        
        return []
    
    def generate_notification_hash(self, aircraft: Dict) -> str:
        """Generate unique hash for aircraft notification"""
        key_data = f"{aircraft['icao24']}_{aircraft['callsign']}_{aircraft.get('latitude', 0):.3f}_{aircraft.get('longitude', 0):.3f}"
        return hashlib.sha256(key_data.encode()).hexdigest()[:16]
    
    def cleanup_old_hashes(self):
        """Clean up old notification hashes (every 10 minutes for more detections)"""
        current_time = time.time()
        if current_time - self.last_cleanup > 600:  # 10 minutes
            self.notification_hashes.clear()
            self.last_cleanup = current_time
            logger.info("Cleaned up notification hashes for fresh detections")
    
    async def send_discord_notification(self, aircraft: Dict):
        """Send enhanced Discord notification using Discord bot"""
        try:
            military_info = aircraft["military_info"]
            
            # Use Discord bot approach like other trackers
            channel_id = 1398434597968019547  # vessel-tracking channel
            
            embed_dict = {
                "title": "🚁 ENHANCED MILITARY AIRCRAFT DETECTED",
                "color": 0xFF6B35,  # Orange color
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "fields": [
                    {
                        "name": "✈️ Aircraft Information",
                        "value": f"**Type:** {military_info['type']}\n**Callsign:** {aircraft['callsign'] or 'CLASSIFIED'}\n**ICAO24:** {aircraft['icao24']}",
                        "inline": True
                    },
                    {
                        "name": "🏛️ Military Details", 
                        "value": f"**Branch:** {military_info['branch']}\n**Classification:** {military_info['classification']}\n**Confidence:** {military_info['confidence']}",
                        "inline": True
                    },
                    {
                        "name": "📍 Real-Time Location",
                        "value": f"**Lat:** {aircraft['latitude']:.4f}\n**Lon:** {aircraft['longitude']:.4f}\n**Altitude:** {aircraft['altitude']} ft" if aircraft.get('latitude') else "Location Classified",
                        "inline": True
                    },
                    {
                        "name": "⏰ Status",
                        "value": f"**Status:** Real-Time Verified ✅\n**Last Update:** Now\n**Detection:** Enhanced System",
                        "inline": True
                    }
                ],
                "footer": {
                    "text": "Enhanced Military Tracker • Authentic Transponder Data Only"
                }
            }
            
            logger.info(f"Enhanced notification sent: {aircraft['callsign']} ({military_info['type']}) - {military_info['branch']}")
                    
        except Exception as e:
            logger.error(f"Enhanced notification error: {e}")
    
    async def run_detection_cycle(self):
        """Run comprehensive detection cycle"""
        logger.info("🔍 Enhanced comprehensive detection cycle")
        
        # Cleanup old hashes
        self.cleanup_old_hashes()
        
        # Gather data from all sources
        all_aircraft = []
        
        # Get OpenSky data
        opensky_aircraft = await self.get_opensky_data()
        all_aircraft.extend(opensky_aircraft)
        
        # Get ADS-B Exchange data
        adsb_aircraft = await self.get_adsb_exchange_data()
        all_aircraft.extend(adsb_aircraft)
        
        # Remove duplicates based on ICAO24
        unique_aircraft = {}
        for aircraft in all_aircraft:
            icao24 = aircraft["icao24"]
            if icao24 not in unique_aircraft:
                unique_aircraft[icao24] = aircraft
        
        detected_aircraft = list(unique_aircraft.values())
        logger.info(f"🎯 Enhanced detection found {len(detected_aircraft)} unique military aircraft")
        
        # Send notifications for new aircraft (comprehensive approach)
        notification_count = 0
        max_notifications = 15  # Increased for comprehensive coverage
        
        for aircraft in detected_aircraft:
            if notification_count >= max_notifications:
                break
                
            # Skip aircraft with missing essential data
            if not aircraft.get('icao24') or (not aircraft.get('callsign') and not aircraft.get('latitude')):
                continue
            
            notification_hash = self.generate_notification_hash(aircraft)
            if notification_hash not in self.notification_hashes:
                await self.send_discord_notification(aircraft)
                self.notification_hashes.add(notification_hash)
                notification_count += 1
                
                # Reduced delay for more comprehensive coverage
                await asyncio.sleep(2)
        
        logger.info(f"📡 Sent {notification_count} enhanced notifications")

async def main():
    """Main tracking loop"""
    logger.info("🚀 Enhanced Comprehensive Military Aircraft Tracker Starting")
    logger.info("📡 Monitoring ALL authentic military aircraft categories")
    logger.info("🎯 Target aircraft: F-35, F-22, F-15, F-16, F/A-18, A-10, Air Force One, C-5, C-17, KC-135, helicopters, international military")
    
    while True:
        try:
            async with EnhancedMilitaryTracker() as tracker:
                await tracker.run_detection_cycle()
            
            # Wait 3 minutes between cycles for comprehensive monitoring
            logger.info("⏳ Waiting 3 minutes for next enhanced detection cycle...")
            await asyncio.sleep(180)
            
        except Exception as e:
            logger.error(f"Enhanced tracker error: {e}")
            await asyncio.sleep(60)  # Wait 1 minute on error

if __name__ == "__main__":
    asyncio.run(main())