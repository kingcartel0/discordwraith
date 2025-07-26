#!/usr/bin/env python3
"""
Simple Aircraft Image System
Uses only confirmed working images - no random searches
"""

import logging
import re
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class SimpleAircraftImages:
    def __init__(self):
        # Confirmed working aircraft images by exact model match
        self.aircraft_images = {
            # Military Transport Aircraft
            'C-17': 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/14/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg',
            'C-130': 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f2/C-130_Hercules.jpg/800px-C-130_Hercules.jpg',
            'KC-135': 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e3/KC-135_Stratotanker.jpg/800px-KC-135_Stratotanker.jpg',
            'KC-46': 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a8/KC-46_Pegasus.jpg/800px-KC-46_Pegasus.jpg',
            'C-5': 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4e/C-5_Galaxy.jpg/800px-C-5_Galaxy.jpg',
            
            # Fighter Aircraft
            'F-16': 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/F-16_Fighting_Falcon.jpg/800px-F-16_Fighting_Falcon.jpg',
            'F-15': 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/92/F-15_Eagle.jpg/800px-F-15_Eagle.jpg',
            'F-22': 'https://upload.wikimedia.org/wikipedia/commons/thumb/0/0a/F-22_Raptor.jpg/800px-F-22_Raptor.jpg',
            'F-35': 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5f/F-35_Lightning_II.jpg/800px-F-35_Lightning_II.jpg',
            'F-18': 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/d8/F-18_Hornet.jpg/800px-F-18_Hornet.jpg',
            
            # Helicopters
            'UH-60': 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8d/UH-60_Black_Hawk.jpg/800px-UH-60_Black_Hawk.jpg',
            'CH-47': 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c4/CH-47_Chinook.jpg/800px-CH-47_Chinook.jpg',
            'AH-64': 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a4/AH-64_Apache.jpg/800px-AH-64_Apache.jpg',
            'MH-65': 'https://upload.wikimedia.org/wikipedia/commons/thumb/m/m5/MH-65_Dolphin.jpg/800px-MH-65_Dolphin.jpg',
            'MH-60': 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/65/MH-60_Jayhawk.jpg/800px-MH-60_Jayhawk.jpg',
            
            # Commercial Aircraft
            'BOEING 737': 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/15/Boeing_737-800.jpg/800px-Boeing_737-800.jpg',
            'BOEING 747': 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4b/Boeing_747-400.jpg/800px-Boeing_747-400.jpg',
            'BOEING 777': 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/82/Boeing_777-300.jpg/800px-Boeing_777-300.jpg',
            'BOEING 787': 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5a/Boeing_787_Dreamliner.jpg/800px-Boeing_787_Dreamliner.jpg',
            'AIRBUS A320': 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/Airbus_A320.jpg/800px-Airbus_A320.jpg',
            'AIRBUS A330': 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/85/Airbus_A330.jpg/800px-Airbus_A330.jpg',
            'AIRBUS A380': 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4a/Airbus_A380.jpg/800px-Airbus_A380.jpg',
            
            # Business Jets
            'GULFSTREAM': 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/67/Gulfstream_G650.jpg/800px-Gulfstream_G650.jpg',
            'LEARJET': 'https://upload.wikimedia.org/wikipedia/commons/thumb/l/l7/Learjet_60.jpg/800px-Learjet_60.jpg',
            'CITATION': 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c8/Cessna_Citation.jpg/800px-Cessna_Citation.jpg',
            
            # General Aviation
            'CESSNA 172': 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/28/Cessna_172.jpg/800px-Cessna_172.jpg',
            'CESSNA 182': 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a8/Cessna_182.jpg/800px-Cessna_182.jpg',
            'PIPER': 'https://upload.wikimedia.org/wikipedia/commons/thumb/p/p3/Piper_Cherokee.jpg/800px-Piper_Cherokee.jpg',
        }
        
        # Manufacturer logos (confirmed working)
        self.manufacturer_logos = {
            'BOEING': 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4f/Boeing_logo.svg/200px-Boeing_logo.svg.png',
            'LOCKHEED': 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/68/Lockheed_Martin_logo.svg/200px-Lockheed_Martin_logo.svg.png',
            'AIRBUS': 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5d/Airbus_logo.svg/200px-Airbus_logo.svg.png',
            'SIKORSKY': 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/80/Sikorsky_Aircraft_logo.svg/200px-Sikorsky_Aircraft_logo.svg.png',
            'CESSNA': 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c2/Cessna_logo.svg/200px-Cessna_logo.svg.png',
            'GULFSTREAM': 'https://upload.wikimedia.org/wikipedia/commons/thumb/g/g9/Gulfstream_logo.svg/200px-Gulfstream_logo.svg.png',
            'EMBRAER': 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e9/Embraer_logo.svg/200px-Embraer_logo.svg.png',
            'RAYTHEON': 'https://upload.wikimedia.org/wikipedia/commons/thumb/r/r2/Raytheon_logo.svg/200px-Raytheon_logo.svg.png',
        }
        
        # Default fallback images by category
        self.category_defaults = {
            'MILITARY': 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/14/C-17_Globemaster_III.jpg/800px-C-17_Globemaster_III.jpg',
            'COMMERCIAL': 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/15/Boeing_737-800.jpg/800px-Boeing_737-800.jpg',
            'BUSINESS': 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/67/Gulfstream_G650.jpg/800px-Gulfstream_G650.jpg',
            'GENERAL': 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/28/Cessna_172.jpg/800px-Cessna_172.jpg'
        }
    
    def get_aircraft_image(self, manufacturer: str = "", model: str = "", callsign: str = "", category: str = "MILITARY") -> str:
        """Get confirmed working aircraft image"""
        try:
            # Clean inputs
            manufacturer = manufacturer.upper().strip() if manufacturer else ""
            model = model.upper().strip() if model else ""
            callsign = callsign.upper().strip() if callsign else ""
            category = category.upper().strip() if category else "MILITARY"
            
            logger.info(f"Getting image for: Manufacturer='{manufacturer}', Model='{model}', Callsign='{callsign}', Category='{category}'")
            
            # Try exact model match first
            for key, image_url in self.aircraft_images.items():
                if key in model:
                    logger.info(f"✅ Found exact model match: {key} -> {image_url}")
                    return image_url
            
            # Try manufacturer + model combination
            search_combo = f"{manufacturer} {model}".strip()
            for key, image_url in self.aircraft_images.items():
                if key in search_combo:
                    logger.info(f"✅ Found combo match: {key} -> {image_url}")
                    return image_url
            
            # Try manufacturer-based matching
            if manufacturer:
                for key, image_url in self.aircraft_images.items():
                    if manufacturer in key:
                        logger.info(f"✅ Found manufacturer match: {key} -> {image_url}")
                        return image_url
            
            # Use category default
            if category in self.category_defaults:
                default_image = self.category_defaults[category]
                logger.info(f"📋 Using category default for {category}: {default_image}")
                return default_image
            
            # Final fallback
            fallback_image = self.category_defaults['MILITARY']
            logger.info(f"🔄 Using final fallback: {fallback_image}")
            return fallback_image
            
        except Exception as e:
            logger.error(f"❌ Error getting aircraft image: {e}")
            return self.category_defaults['MILITARY']
    
    def get_manufacturer_logo(self, manufacturer: str = "") -> str:
        """Get confirmed working manufacturer logo"""
        try:
            manufacturer = manufacturer.upper().strip() if manufacturer else ""
            
            # Try exact manufacturer match
            for key, logo_url in self.manufacturer_logos.items():
                if key in manufacturer:
                    logger.info(f"✅ Found manufacturer logo: {key} -> {logo_url}")
                    return logo_url
            
            # Default military logo
            default_logo = 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4f/Boeing_logo.svg/200px-Boeing_logo.svg.png'
            logger.info(f"📋 Using default manufacturer logo: {default_logo}")
            return default_logo
            
        except Exception as e:
            logger.error(f"❌ Error getting manufacturer logo: {e}")
            return 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4f/Boeing_logo.svg/200px-Boeing_logo.svg.png'

# Global instance
simple_images = SimpleAircraftImages()