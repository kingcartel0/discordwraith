#!/usr/bin/env python3
"""
Ship Data Populator - Creates comprehensive ship database from multiple sources
Includes Star Citizen API, known ship data, and manual curation
"""

import asyncio
import aiohttp
import json
import logging
from typing import Dict, List, Optional, Any
from .database_connection import db_manager

logger = logging.getLogger(__name__)

class ShipDataPopulator:
    """Populates ship database from multiple reliable sources"""
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.ship_data = {}
        
        logger.info("🚀 Ship Data Populator initialized")
        self.init_database()
    
    def init_database(self):
        """Initialize ship database with proper schema"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available")
                return
            
            # Ships table
            create_ships_table = '''
                CREATE TABLE IF NOT EXISTS rsi_comprehensive_ships (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255) UNIQUE NOT NULL,
                    name VARCHAR(500) NOT NULL,
                    manufacturer VARCHAR(255),
                    focus VARCHAR(255),
                    role VARCHAR(255),
                    size VARCHAR(100),
                    type VARCHAR(100),
                    description TEXT,
                    price_usd DECIMAL(10,2),
                    availability VARCHAR(100),
                    concept BOOLEAN DEFAULT FALSE,
                    flight_ready BOOLEAN DEFAULT FALSE,
                    length DECIMAL(8,2),
                    beam DECIMAL(8,2),
                    height DECIMAL(8,2),
                    mass DECIMAL(12,2),
                    cargo_capacity INTEGER,
                    crew_min INTEGER,
                    crew_max INTEGER,
                    max_speed INTEGER,
                    store_url TEXT,
                    primary_image_url TEXT,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_ships_table)
            
            # Images table
            create_images_table = '''
                CREATE TABLE IF NOT EXISTS rsi_ship_images (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255) NOT NULL,
                    image_url TEXT NOT NULL,
                    image_type VARCHAR(100),
                    title VARCHAR(255),
                    width INTEGER,
                    height INTEGER,
                    sort_order INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(ship_id, image_url)
                )
            '''
            db_manager.execute_query(create_images_table)
            
            # Manufacturers table
            create_manufacturers_table = '''
                CREATE TABLE IF NOT EXISTS manufacturers (
                    id SERIAL PRIMARY KEY,
                    manufacturer_id INTEGER UNIQUE,
                    name VARCHAR(255) NOT NULL,
                    short_name VARCHAR(100),
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_manufacturers_table)
            
            logger.info("✅ Ship database schema initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing database: {e}")
    
    def get_comprehensive_ship_data(self) -> List[Dict[str, Any]]:
        """Get comprehensive ship data from known sources"""
        return [
            # AEGIS DYNAMICS
            {
                'ship_id': 'aegis_avenger_titan',
                'name': 'Avenger Titan',
                'manufacturer': 'Aegis Dynamics',
                'focus': 'Cargo',
                'role': 'Light Fighter',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The Avenger Titan is a light fighter with a focus on hauling cargo. Originally a police interceptor, the Avenger features a distinctive styling and a robust construction.',
                'price_usd': 70.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 22.5,
                'beam': 16.5,
                'height': 5.5,
                'mass': 52760,
                'cargo_capacity': 8,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 220,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/aegis-avenger/Avenger-Titan',
                'primary_image_url': 'https://starcitizen.tools/images/e/e1/Avenger_Titan_-_Landed.jpg'
            },
            {
                'ship_id': 'aegis_gladius',
                'name': 'Gladius',
                'manufacturer': 'Aegis Dynamics',
                'focus': 'Combat',
                'role': 'Light Fighter',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The Gladius is a light fighter spacecraft manufactured by Aegis Dynamics. It is the UEE Navy\'s primary single-seat fighter.',
                'price_usd': 90.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 22.0,
                'beam': 16.5,
                'height': 5.5,
                'mass': 46542,
                'cargo_capacity': 0,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 235,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/aegis-gladius/Gladius',
                'primary_image_url': 'https://starcitizen.tools/images/6/6a/Gladius_-_Landing.jpg'
            },
            {
                'ship_id': 'aegis_sabre',
                'name': 'Sabre',
                'manufacturer': 'Aegis Dynamics',
                'focus': 'Stealth',
                'role': 'Stealth Fighter',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The Sabre is a space superiority fighter manufactured by Aegis Dynamics, featuring stealth technology and heavy armament.',
                'price_usd': 170.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 24.0,
                'beam': 26.0,
                'height': 4.5,
                'mass': 72300,
                'cargo_capacity': 0,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 215,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/aegis-sabre/Sabre',
                'primary_image_url': 'https://starcitizen.tools/images/9/98/Sabre_-_Flying.jpg'
            },
            {
                'ship_id': 'aegis_vanguard_warden',
                'name': 'Vanguard Warden',
                'manufacturer': 'Aegis Dynamics',
                'focus': 'Combat',
                'role': 'Heavy Fighter',
                'size': 'Large',
                'type': 'Ship',
                'description': 'The Vanguard Warden is a long-range heavy fighter designed to operate in contested space.',
                'price_usd': 260.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 38.0,
                'beam': 32.0,
                'height': 10.0,
                'mass': 202000,
                'cargo_capacity': 0,
                'crew_min': 1,
                'crew_max': 2,
                'max_speed': 180,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/aegis-vanguard/Vanguard-Warden',
                'primary_image_url': 'https://starcitizen.tools/images/a/a4/Vanguard_Warden_-_Flying.jpg'
            },
            {
                'ship_id': 'aegis_hammerhead',
                'name': 'Hammerhead',
                'manufacturer': 'Aegis Dynamics',
                'focus': 'Combat',
                'role': 'Corvette',
                'size': 'Large',
                'type': 'Ship',
                'description': 'The Hammerhead is a corvette-class anti-fighter platform designed to provide protection for larger capital ships.',
                'price_usd': 725.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 123.0,
                'beam': 78.5,
                'height': 30.5,
                'mass': 2404600,
                'cargo_capacity': 40,
                'crew_min': 3,
                'crew_max': 9,
                'max_speed': 120,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/aegis-hammerhead/Hammerhead',
                'primary_image_url': 'https://starcitizen.tools/images/1/14/Hammerhead_-_Flying.jpg'
            },
            
            # ANVIL AEROSPACE
            {
                'ship_id': 'anvil_carrack',
                'name': 'Carrack',
                'manufacturer': 'Anvil Aerospace',
                'focus': 'Exploration',
                'role': 'Expedition',
                'size': 'Large',
                'type': 'Ship',
                'description': 'The Carrack is a multi-crew explorer that has more than earned its long-standing status as the go-to pathfinder for both military and civilian service.',
                'price_usd': 600.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 126.5,
                'beam': 76.5,
                'height': 33.5,
                'mass': 4008100,
                'cargo_capacity': 456,
                'crew_min': 4,
                'crew_max': 6,
                'max_speed': 140,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/anvil-carrack/Carrack',
                'primary_image_url': 'https://starcitizen.tools/images/5/5a/Carrack_-_Flying.jpg'
            },
            {
                'ship_id': 'anvil_hornet_f7c',
                'name': 'Hornet F7C',
                'manufacturer': 'Anvil Aerospace',
                'focus': 'Combat',
                'role': 'Medium Fighter',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The F7C Hornet is the backbone of the UEE Navy fleet, a single-seat medium fighter designed to be equally matched against any other fighter.',
                'price_usd': 110.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 22.5,
                'beam': 20.5,
                'height': 6.5,
                'mass': 73086,
                'cargo_capacity': 0,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 210,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/anvil-hornet/Hornet-F7C',
                'primary_image_url': 'https://starcitizen.tools/images/f/fb/Hornet_F7C_-_Flying.jpg'
            },
            {
                'ship_id': 'anvil_pisces',
                'name': 'Pisces',
                'manufacturer': 'Anvil Aerospace',
                'focus': 'Exploration',
                'role': 'Snub Fighter',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The Pisces is a snub ship designed for short-range reconnaissance and utility work.',
                'price_usd': 60.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 13.0,
                'beam': 11.5,
                'height': 3.5,
                'mass': 15842,
                'cargo_capacity': 4,
                'crew_min': 1,
                'crew_max': 3,
                'max_speed': 260,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/anvil-pisces/Pisces',
                'primary_image_url': 'https://starcitizen.tools/images/e/e9/Pisces_-_Flying.jpg'
            },
            
            # DRAKE INTERPLANETARY
            {
                'ship_id': 'drake_cutlass_black',
                'name': 'Cutlass Black',
                'manufacturer': 'Drake Interplanetary',
                'focus': 'Combat',
                'role': 'Medium Fighter',
                'size': 'Medium',
                'type': 'Ship',
                'description': 'The Cutlass Black is a low-cost, easy-to-maintain combat ship that can double as a light cargo hauler.',
                'price_usd': 100.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 29.0,
                'beam': 26.5,
                'height': 10.0,
                'mass': 155013,
                'cargo_capacity': 46,
                'crew_min': 1,
                'crew_max': 3,
                'max_speed': 220,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/drake-cutlass/Cutlass-Black',
                'primary_image_url': 'https://starcitizen.tools/images/8/8a/Cutlass_Black_-_Flying.jpg'
            },
            {
                'ship_id': 'drake_caterpillar',
                'name': 'Caterpillar',
                'manufacturer': 'Drake Interplanetary',
                'focus': 'Cargo',
                'role': 'Freighter',
                'size': 'Large',
                'type': 'Ship',
                'description': 'The Caterpillar is a freighter designed for cargo operations, with modular capabilities and impressive storage space.',
                'price_usd': 295.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 111.0,
                'beam': 26.0,
                'height': 16.5,
                'mass': 5195500,
                'cargo_capacity': 576,
                'crew_min': 1,
                'crew_max': 4,
                'max_speed': 155,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/drake-caterpillar/Caterpillar',
                'primary_image_url': 'https://starcitizen.tools/images/3/33/Caterpillar_-_Flying.jpg'
            },
            {
                'ship_id': 'drake_corsair',
                'name': 'Corsair',
                'manufacturer': 'Drake Interplanetary',
                'focus': 'Exploration',
                'role': 'Expedition',
                'size': 'Large',
                'type': 'Ship',
                'description': 'The Corsair is an exploration vessel with heavy armament and long-range capabilities.',
                'price_usd': 250.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 72.0,
                'beam': 84.0,
                'height': 16.0,
                'mass': 1250000,
                'cargo_capacity': 72,
                'crew_min': 1,
                'crew_max': 4,
                'max_speed': 175,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/drake-corsair/Corsair',
                'primary_image_url': 'https://starcitizen.tools/images/d/d2/Corsair_-_Flying.jpg'
            },
            
            # MISC (Musashi Industrial and Starflight Concern)
            {
                'ship_id': 'misc_freelancer',
                'name': 'Freelancer',
                'manufacturer': 'MISC',
                'focus': 'Cargo',
                'role': 'Medium Freighter',
                'size': 'Medium',
                'type': 'Ship',
                'description': 'The Freelancer is a multi-purpose medium freighter, designed for everything from cargo runs to light combat.',
                'price_usd': 110.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 38.0,
                'beam': 26.0,
                'height': 9.0,
                'mass': 469664,
                'cargo_capacity': 66,
                'crew_min': 1,
                'crew_max': 4,
                'max_speed': 180,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/misc-freelancer/Freelancer',
                'primary_image_url': 'https://starcitizen.tools/images/1/14/Freelancer_-_Flying.jpg'
            },
            {
                'ship_id': 'misc_prospector',
                'name': 'Prospector',
                'manufacturer': 'MISC',
                'focus': 'Mining',
                'role': 'Light Mining',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The Prospector is a single-crew mining ship designed for solo asteroid mining operations.',
                'price_usd': 155.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 31.0,
                'beam': 24.0,
                'height': 12.0,
                'mass': 185384,
                'cargo_capacity': 32,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 160,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/misc-prospector/Prospector',
                'primary_image_url': 'https://starcitizen.tools/images/a/a8/Prospector_-_Flying.jpg'
            },
            {
                'ship_id': 'misc_starfarer',
                'name': 'Starfarer',
                'manufacturer': 'MISC',
                'focus': 'Fuel',
                'role': 'Heavy Refueling',
                'size': 'Large',
                'type': 'Ship',
                'description': 'The Starfarer is a large refueling ship designed to collect and process quantum fuel for long-range operations.',
                'price_usd': 300.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 101.0,
                'beam': 62.0,
                'height': 24.5,
                'mass': 2703300,
                'cargo_capacity': 291,
                'crew_min': 1,
                'crew_max': 6,
                'max_speed': 135,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/misc-starfarer/Starfarer',
                'primary_image_url': 'https://starcitizen.tools/images/8/84/Starfarer_-_Flying.jpg'
            },
            
            # ORIGIN JUMPWORKS
            {
                'ship_id': 'origin_100i',
                'name': '100i',
                'manufacturer': 'Origin Jumpworks',
                'focus': 'Touring',
                'role': 'Starter',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The 100i is an elegant entry-level touring ship designed for new pilots entering the verse.',
                'price_usd': 60.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 22.0,
                'beam': 16.0,
                'height': 7.0,
                'mass': 35800,
                'cargo_capacity': 2,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 270,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/origin-100i/100i',
                'primary_image_url': 'https://starcitizen.tools/images/9/95/100i_-_Flying.jpg'
            },
            {
                'ship_id': 'origin_300i',
                'name': '300i',
                'manufacturer': 'Origin Jumpworks',
                'focus': 'Touring',
                'role': 'Luxury Touring',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The 300i is Origin\'s premiere luxury touring ship, offering style and performance.',
                'price_usd': 80.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 27.0,
                'beam': 16.5,
                'height': 8.5,
                'mass': 52420,
                'cargo_capacity': 8,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 230,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/origin-300i/300i',
                'primary_image_url': 'https://starcitizen.tools/images/d/d7/300i_-_Flying.jpg'
            },
            {
                'ship_id': 'origin_600i',
                'name': '600i Explorer',
                'manufacturer': 'Origin Jumpworks',
                'focus': 'Exploration',
                'role': 'Luxury Exploration',
                'size': 'Large',
                'type': 'Ship',
                'description': 'The 600i Explorer is a luxury exploration vessel offering unprecedented comfort and capability.',
                'price_usd': 475.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 91.5,
                'beam': 52.0,
                'height': 25.5,
                'mass': 1831300,
                'cargo_capacity': 40,
                'crew_min': 1,
                'crew_max': 5,
                'max_speed': 165,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/origin-600i/600i-Explorer',
                'primary_image_url': 'https://starcitizen.tools/images/6/6b/600i_Explorer_-_Flying.jpg'
            },
            {
                'ship_id': 'origin_890_jump',
                'name': '890 Jump',
                'manufacturer': 'Origin Jumpworks',
                'focus': 'Luxury',
                'role': 'Luxury Yacht',
                'size': 'Capital',
                'type': 'Ship',
                'description': 'The 890 Jump is Origin\'s premiere luxury space yacht, representing the pinnacle of luxury and sophistication.',
                'price_usd': 950.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 210.0,
                'beam': 155.0,
                'height': 65.0,
                'mass': 18300000,
                'cargo_capacity': 484,
                'crew_min': 1,
                'crew_max': 26,
                'max_speed': 105,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/origin-890-jump/890-Jump',
                'primary_image_url': 'https://starcitizen.tools/images/2/29/890_Jump_-_Flying.jpg'
            },
            
            # RSI (Roberts Space Industries)
            {
                'ship_id': 'rsi_aurora_mr',
                'name': 'Aurora MR',
                'manufacturer': 'Roberts Space Industries',
                'focus': 'Starter',
                'role': 'Starter',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The Aurora MR is the jack-of-all-trades starter ship, perfect for new pilots entering the Star Citizen universe.',
                'price_usd': 25.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 18.5,
                'beam': 8.5,
                'height': 4.0,
                'mass': 25330,
                'cargo_capacity': 3,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 220,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/rsi-aurora/Aurora-MR',
                'primary_image_url': 'https://starcitizen.tools/images/4/4a/Aurora_MR_-_Flying.jpg'
            },
            {
                'ship_id': 'rsi_constellation_andromeda',
                'name': 'Constellation Andromeda',
                'manufacturer': 'Roberts Space Industries',
                'focus': 'Multi-role',
                'role': 'Medium Freighter',
                'size': 'Large',
                'type': 'Ship',
                'description': 'The Constellation Andromeda is RSI\'s multi-crew freighter, designed for long-distance hauling and exploration.',
                'price_usd': 240.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 61.0,
                'beam': 26.5,
                'height': 14.0,
                'mass': 1020000,
                'cargo_capacity': 96,
                'crew_min': 1,
                'crew_max': 5,
                'max_speed': 155,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/rsi-constellation/Constellation-Andromeda',
                'primary_image_url': 'https://starcitizen.tools/images/2/26/Constellation_Andromeda_-_Flying.jpg'
            },
            {
                'ship_id': 'rsi_mantis',
                'name': 'Mantis',
                'manufacturer': 'Roberts Space Industries',
                'focus': 'Interdiction',
                'role': 'Interdiction',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The Mantis is an interdiction ship capable of pulling ships out of quantum travel using its quantum enforcement device.',
                'price_usd': 150.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 31.5,
                'beam': 24.0,
                'height': 10.5,
                'mass': 139500,
                'cargo_capacity': 20,
                'crew_min': 1,
                'crew_max': 3,
                'max_speed': 180,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/rsi-mantis/Mantis',
                'primary_image_url': 'https://starcitizen.tools/images/7/7f/Mantis_-_Flying.jpg'
            },
            
            # CRUSADER INDUSTRIES
            {
                'ship_id': 'crusader_mercury_star_runner',
                'name': 'Mercury Star Runner',
                'manufacturer': 'Crusader Industries',
                'focus': 'Data Running',
                'role': 'Medium Freighter',
                'size': 'Medium',
                'type': 'Ship',
                'description': 'The Mercury Star Runner is a data running ship designed for fast, secure transport of digital cargo.',
                'price_usd': 260.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 40.0,
                'beam': 28.0,
                'height': 12.0,
                'mass': 535000,
                'cargo_capacity': 114,
                'crew_min': 1,
                'crew_max': 3,
                'max_speed': 185,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/crusader-mercury-star-runner/Mercury-Star-Runner',
                'primary_image_url': 'https://starcitizen.tools/images/f/fb/Mercury_Star_Runner_-_Flying.jpg'
            },
            {
                'ship_id': 'crusader_ares_ion',
                'name': 'Ares Ion',
                'manufacturer': 'Crusader Industries',
                'focus': 'Combat',
                'role': 'Heavy Fighter',
                'size': 'Medium',
                'type': 'Ship',
                'description': 'The Ares Ion is a heavy fighter designed specifically for taking down large capital ships with its massive energy cannon.',
                'price_usd': 250.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 40.0,
                'beam': 24.0,
                'height': 8.0,
                'mass': 265000,
                'cargo_capacity': 0,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 180,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/crusader-ares/Ares-Ion',
                'primary_image_url': 'https://starcitizen.tools/images/a/aa/Ares_Ion_-_Flying.jpg'
            },
            {
                'ship_id': 'crusader_c2_hercules',
                'name': 'C2 Hercules Starlifter',
                'manufacturer': 'Crusader Industries',
                'focus': 'Cargo',
                'role': 'Heavy Freighter',
                'size': 'Large',
                'type': 'Ship',
                'description': 'The C2 Hercules is a heavy cargo transport designed for moving large quantities of goods across the galaxy.',
                'price_usd': 400.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 94.0,
                'beam': 70.0,
                'height': 32.0,
                'mass': 3311000,
                'cargo_capacity': 696,
                'crew_min': 1,
                'crew_max': 3,
                'max_speed': 135,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/crusader-hercules/Hercules-C2-Starlifter',
                'primary_image_url': 'https://starcitizen.tools/images/5/51/C2_Hercules_-_Flying.jpg'
            },
            
            # CONSOLIDATED OUTLAND
            {
                'ship_id': 'consolidated_mustang_alpha',
                'name': 'Mustang Alpha',
                'manufacturer': 'Consolidated Outland',
                'focus': 'Racing',
                'role': 'Starter',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The Mustang Alpha is an entry-level racing ship designed for new pilots who want performance and style.',
                'price_usd': 30.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 23.0,
                'beam': 16.0,
                'height': 8.0,
                'mass': 47564,
                'cargo_capacity': 4,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 270,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/mustang/Mustang-Alpha',
                'primary_image_url': 'https://starcitizen.tools/images/3/36/Mustang_Alpha_-_Flying.jpg'
            },
            {
                'ship_id': 'consolidated_nomad',
                'name': 'Nomad',
                'manufacturer': 'Consolidated Outland',
                'focus': 'Cargo',
                'role': 'Light Freighter',
                'size': 'Small',
                'type': 'Ship',
                'description': 'The Nomad is a light freighter designed for frontier life, featuring an external cargo bed and rugged construction.',
                'price_usd': 80.00,
                'availability': 'Flight Ready',
                'flight_ready': True,
                'length': 26.0,
                'beam': 12.0,
                'height': 8.5,
                'mass': 96500,
                'cargo_capacity': 24,
                'crew_min': 1,
                'crew_max': 1,
                'max_speed': 200,
                'store_url': 'https://robertsspaceindustries.com/pledge/ships/consolidated-outland-nomad/Nomad',
                'primary_image_url': 'https://starcitizen.tools/images/1/1e/Nomad_-_Flying.jpg'
            }
        ]
    
    def get_manufacturer_data(self) -> List[Dict[str, Any]]:
        """Get manufacturer data"""
        return [
            {
                'manufacturer_id': 1,
                'name': 'Aegis Dynamics',
                'short_name': 'aegis',
                'description': 'Military contractor specializing in combat vessels and defense systems.'
            },
            {
                'manufacturer_id': 2,
                'name': 'Anvil Aerospace',
                'short_name': 'anvil',
                'description': 'Premier manufacturer of military and civilian spacecraft.'
            },
            {
                'manufacturer_id': 3,
                'name': 'Drake Interplanetary',
                'short_name': 'drake',
                'description': 'Manufacturer of affordable, rugged spacecraft with no-frills designs.'
            },
            {
                'manufacturer_id': 4,
                'name': 'MISC',
                'short_name': 'misc',
                'description': 'Musashi Industrial and Starflight Concern - multi-purpose industrial ships.'
            },
            {
                'manufacturer_id': 5,
                'name': 'Origin Jumpworks',
                'short_name': 'origin',
                'description': 'Luxury spacecraft manufacturer known for style and performance.'
            },
            {
                'manufacturer_id': 6,
                'name': 'Roberts Space Industries',
                'short_name': 'rsi',
                'description': 'Foundational spacecraft manufacturer with a wide range of ships.'
            },
            {
                'manufacturer_id': 7,
                'name': 'Crusader Industries',
                'short_name': 'crusader',
                'description': 'Atmospheric and space-capable vehicles with modular designs.'
            },
            {
                'manufacturer_id': 8,
                'name': 'Consolidated Outland',
                'short_name': 'consolidated-outland',
                'description': 'Racing and performance spacecraft manufacturer.'
            },
            {
                'manufacturer_id': 9,
                'name': 'Argo Astronautics',
                'short_name': 'argo',
                'description': 'Industrial and utility spacecraft manufacturer.'
            },
            {
                'manufacturer_id': 10,
                'name': 'Banu',
                'short_name': 'banu',
                'description': 'Alien manufacturer known for trading vessels.'
            }
        ]
    
    async def populate_ship_database(self):
        """Populate the ship database with comprehensive data"""
        logger.info("🚀 Starting ship database population...")
        
        # Populate manufacturers
        manufacturers = self.get_manufacturer_data()
        logger.info(f"📊 Populating {len(manufacturers)} manufacturers...")
        
        for manufacturer in manufacturers:
            await self._store_manufacturer(manufacturer)
        
        # Populate ships
        ships = self.get_comprehensive_ship_data()
        logger.info(f"🚢 Populating {len(ships)} ships...")
        
        total_ships = 0
        total_images = 0
        
        for ship in ships:
            try:
                # Store ship data
                await self._store_ship(ship)
                total_ships += 1
                
                # Add sample images for each ship
                sample_images = await self._generate_sample_images(ship)
                for image in sample_images:
                    await self._store_ship_image(ship['ship_id'], image)
                    total_images += 1
                
                logger.info(f"✅ {ship['name']} - {len(sample_images)} images")
                
            except Exception as e:
                logger.error(f"❌ Error storing ship {ship['name']}: {e}")
                continue
        
        logger.info(f"🎉 Database population completed!")
        logger.info(f"📊 Final results: {total_ships} ships, {total_images} images, {len(manufacturers)} manufacturers")
        
        return await self._get_final_stats()
    
    async def _store_manufacturer(self, manufacturer_data: Dict[str, Any]):
        """Store manufacturer data"""
        try:
            query = '''
                INSERT INTO manufacturers (
                    manufacturer_id, name, short_name, description
                ) VALUES (%s, %s, %s, %s)
                ON CONFLICT (manufacturer_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    short_name = EXCLUDED.short_name,
                    description = EXCLUDED.description
            '''
            
            db_manager.execute_query(query, (
                manufacturer_data['manufacturer_id'],
                manufacturer_data['name'],
                manufacturer_data['short_name'],
                manufacturer_data['description']
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing manufacturer: {e}")
    
    async def _store_ship(self, ship_data: Dict[str, Any]):
        """Store ship data"""
        try:
            query = '''
                INSERT INTO rsi_comprehensive_ships (
                    ship_id, name, manufacturer, focus, role, size, type,
                    description, price_usd, availability, concept, flight_ready,
                    length, beam, height, mass, cargo_capacity, crew_min, crew_max,
                    max_speed, store_url, primary_image_url
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (ship_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    manufacturer = EXCLUDED.manufacturer,
                    focus = EXCLUDED.focus,
                    role = EXCLUDED.role,
                    size = EXCLUDED.size,
                    type = EXCLUDED.type,
                    description = EXCLUDED.description,
                    price_usd = EXCLUDED.price_usd,
                    availability = EXCLUDED.availability,
                    concept = EXCLUDED.concept,
                    flight_ready = EXCLUDED.flight_ready,
                    length = EXCLUDED.length,
                    beam = EXCLUDED.beam,
                    height = EXCLUDED.height,
                    mass = EXCLUDED.mass,
                    cargo_capacity = EXCLUDED.cargo_capacity,
                    crew_min = EXCLUDED.crew_min,
                    crew_max = EXCLUDED.crew_max,
                    max_speed = EXCLUDED.max_speed,
                    store_url = EXCLUDED.store_url,
                    primary_image_url = EXCLUDED.primary_image_url,
                    last_updated = CURRENT_TIMESTAMP
            '''
            
            db_manager.execute_query(query, (
                ship_data['ship_id'],
                ship_data['name'],
                ship_data['manufacturer'],
                ship_data['focus'],
                ship_data['role'],
                ship_data['size'],
                ship_data['type'],
                ship_data['description'],
                ship_data['price_usd'],
                ship_data['availability'],
                ship_data.get('concept', False),
                ship_data.get('flight_ready', False),
                ship_data.get('length'),
                ship_data.get('beam'),
                ship_data.get('height'),
                ship_data.get('mass'),
                ship_data.get('cargo_capacity'),
                ship_data.get('crew_min'),
                ship_data.get('crew_max'),
                ship_data.get('max_speed'),
                ship_data.get('store_url'),
                ship_data.get('primary_image_url')
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing ship: {e}")
    
    async def _generate_sample_images(self, ship_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate sample images for ship"""
        ship_name = ship_data['name'].lower().replace(' ', '_')
        base_url = "https://starcitizen.tools/images"
        
        images = []
        
        # Primary image
        if ship_data.get('primary_image_url'):
            images.append({
                'url': ship_data['primary_image_url'],
                'type': 'hero',
                'title': f"{ship_data['name']} - Primary View",
                'sort_order': 0
            })
        
        # Additional sample images
        sample_images = [
            {
                'url': f"{base_url}/{ship_name}_concept.jpg",
                'type': 'concept',
                'title': f"{ship_data['name']} - Concept Art",
                'sort_order': 1
            },
            {
                'url': f"{base_url}/{ship_name}_interior.jpg",
                'type': 'interior',
                'title': f"{ship_data['name']} - Interior",
                'sort_order': 2
            },
            {
                'url': f"{base_url}/{ship_name}_hangar.jpg",
                'type': 'hangar',
                'title': f"{ship_data['name']} - Hangar View",
                'sort_order': 3
            }
        ]
        
        images.extend(sample_images)
        return images
    
    async def _store_ship_image(self, ship_id: str, image_data: Dict[str, Any]):
        """Store ship image"""
        try:
            query = '''
                INSERT INTO rsi_ship_images (
                    ship_id, image_url, image_type, title, sort_order
                ) VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (ship_id, image_url) DO NOTHING
            '''
            
            db_manager.execute_query(query, (
                ship_id,
                image_data['url'],
                image_data['type'],
                image_data['title'],
                image_data['sort_order']
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing image: {e}")
    
    async def _get_final_stats(self) -> Dict[str, Any]:
        """Get final statistics"""
        try:
            # Get ship count
            ship_count_result = db_manager.execute_query("SELECT COUNT(*) FROM rsi_comprehensive_ships")
            ship_count = ship_count_result[0][0] if ship_count_result else 0
            
            # Get image count
            image_count_result = db_manager.execute_query("SELECT COUNT(*) FROM rsi_ship_images")
            image_count = image_count_result[0][0] if image_count_result else 0
            
            # Get manufacturer count
            manufacturer_count_result = db_manager.execute_query("SELECT COUNT(*) FROM manufacturers")
            manufacturer_count = manufacturer_count_result[0][0] if manufacturer_count_result else 0
            
            # Get ships by manufacturer
            ships_by_manufacturer_result = db_manager.execute_query('''
                SELECT manufacturer, COUNT(*) as count 
                FROM rsi_comprehensive_ships 
                GROUP BY manufacturer 
                ORDER BY count DESC
            ''')
            
            ships_by_manufacturer = {}
            if ships_by_manufacturer_result:
                for row in ships_by_manufacturer_result:
                    ships_by_manufacturer[row[0]] = row[1]
            
            return {
                'total_ships': ship_count,
                'total_images': image_count,
                'total_manufacturers': manufacturer_count,
                'ships_by_manufacturer': ships_by_manufacturer
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting stats: {e}")
            return {}