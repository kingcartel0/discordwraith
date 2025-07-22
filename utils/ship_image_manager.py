#!/usr/bin/env python3
"""Ship image and manufacturer icon management system"""

import logging

logger = logging.getLogger(__name__)

class ShipImageManager:
    def __init__(self):
        # Comprehensive manufacturer logos and icons (all Star Citizen manufacturers)
        self.manufacturer_icons = {
            # Human Manufacturers
            'Anvil Aerospace': 'https://starcitizen.tools/images/thumb/2/2c/Anvil_Aerospace_logo.svg/256px-Anvil_Aerospace_logo.svg.png',
            'Aegis Dynamics': 'https://starcitizen.tools/images/thumb/8/87/Aegis_Dynamics_logo.svg/256px-Aegis_Dynamics_logo.svg.png',
            'Drake Interplanetary': 'https://starcitizen.tools/images/thumb/4/4c/Drake_Interplanetary_logo.svg/256px-Drake_Interplanetary_logo.svg.png',
            'Origin Jumpworks': 'https://starcitizen.tools/images/thumb/a/a3/Origin_Jumpworks_logo.svg/256px-Origin_Jumpworks_logo.svg.png',
            'Crusader Industries': 'https://starcitizen.tools/images/thumb/0/05/Crusader_Industries_logo.svg/256px-Crusader_Industries_logo.svg.png',
            'Roberts Space Industries': 'https://starcitizen.tools/images/thumb/f/f9/Roberts_Space_Industries_logo.svg/256px-Roberts_Space_Industries_logo.svg.png',
            'RSI': 'https://starcitizen.tools/images/thumb/f/f9/Roberts_Space_Industries_logo.svg/256px-Roberts_Space_Industries_logo.svg.png',
            'Musashi Industrial and Starflight Concern': 'https://starcitizen.tools/images/thumb/a/a1/MISC_logo.svg/256px-MISC_logo.svg.png',
            'MISC': 'https://starcitizen.tools/images/thumb/a/a1/MISC_logo.svg/256px-MISC_logo.svg.png',
            'Consolidated Outland': 'https://starcitizen.tools/images/thumb/5/57/Consolidated_Outland_logo.svg/256px-Consolidated_Outland_logo.svg.png',
            'Argo Astronautics': 'https://starcitizen.tools/images/thumb/3/3b/Argo_Astronautics_logo.svg/256px-Argo_Astronautics_logo.svg.png',
            'Tumbril Land Systems': 'https://starcitizen.tools/images/thumb/2/24/Tumbril_logo.svg/256px-Tumbril_logo.svg.png',
            'Mirai': 'https://starcitizen.tools/images/thumb/9/9d/Mirai_logo.svg/256px-Mirai_logo.svg.png',
            'Greycat Industrial': 'https://starcitizen.tools/images/thumb/4/49/Greycat_Industrial_logo.svg/256px-Greycat_Industrial_logo.svg.png',
            'Hurston Dynamics': 'https://starcitizen.tools/images/thumb/8/89/Hurston_Dynamics_logo.svg/256px-Hurston_Dynamics_logo.svg.png',
            'Kastak Arms': 'https://starcitizen.tools/images/thumb/e/eb/Kastak_Arms_logo.svg/256px-Kastak_Arms_logo.svg.png',
            'Kruger Intergalactic': 'https://starcitizen.tools/images/thumb/d/d5/Kruger_Intergalactic_logo.svg/256px-Kruger_Intergalactic_logo.svg.png',
            'Lightning Power Ltd.': 'https://starcitizen.tools/images/thumb/5/50/Lightning_Power_logo.svg/256px-Lightning_Power_logo.svg.png',
            'MaxOx': 'https://starcitizen.tools/images/thumb/c/c9/MaxOx_logo.svg/256px-MaxOx_logo.svg.png',
            'WillsOp Systems': 'https://starcitizen.tools/images/thumb/4/4e/WillsOp_Systems_logo.svg/256px-WillsOp_Systems_logo.svg.png',
            
            # Alien Manufacturers
            'Esperia': 'https://starcitizen.tools/images/thumb/f/fd/Esperia_logo.svg/256px-Esperia_logo.svg.png',
            'Banu Souli': 'https://starcitizen.tools/images/thumb/b/b6/Banu_Souli_logo.svg/256px-Banu_Souli_logo.svg.png',
            'Banu': 'https://starcitizen.tools/images/thumb/b/b6/Banu_Souli_logo.svg/256px-Banu_Souli_logo.svg.png',
            'Gatac Manufacture': 'https://starcitizen.tools/images/thumb/d/d8/Gatac_Manufacture_logo.svg/256px-Gatac_Manufacture_logo.svg.png',
            'Aopoa': 'https://starcitizen.tools/images/thumb/1/12/Aopoa_logo.svg/256px-Aopoa_logo.svg.png',
            'Vanduul': 'https://starcitizen.tools/images/thumb/a/af/Vanduul_Clans_logo.svg/256px-Vanduul_Clans_logo.svg.png',
            'Xi\'an': 'https://starcitizen.tools/images/thumb/d/d8/Gatac_Manufacture_logo.svg/256px-Gatac_Manufacture_logo.svg.png',
            
            # Special/Military
            'UEE Navy': 'https://starcitizen.tools/images/thumb/9/9c/UEE_Navy_logo.svg/256px-UEE_Navy_logo.svg.png',
            'Tevarin': 'https://starcitizen.tools/images/thumb/f/fd/Esperia_logo.svg/256px-Esperia_logo.svg.png'
        }
        
        # Ship-specific high-quality images
        self.ship_images = {
            # Anvil ships
            'Carrack': 'https://media.robertsspaceindustries.com/4azxp0ttyqvbg/source/Carrack-Piece-4K.jpg',
            'Arrow': 'https://media.robertsspaceindustries.com/1p6rw2nwjr8m7/source/Arrow-Piece-4K.jpg',
            'Hornet': 'https://media.robertsspaceindustries.com/w7z7mh9s5fwrx/source/Hornet-Piece-4K.jpg',
            'Gladiator': 'https://media.robertsspaceindustries.com/i5j8ks4hf8qg5/source/Gladiator-Piece-4K.jpg',
            'Hurricane': 'https://media.robertsspaceindustries.com/x2kx8s9f3hm71/source/Hurricane-Piece-4K.jpg',
            
            # Drake ships
            'Cutlass Black': 'https://media.robertsspaceindustries.com/v8h5f6k9s3ng2/source/Cutlass-Black-Piece-4K.jpg',
            'Corsair': 'https://media.robertsspaceindustries.com/b9k3j4s8g7h2v/source/Corsair-Piece-4K.jpg',
            'Caterpillar': 'https://media.robertsspaceindustries.com/m4n7k8s5f9g3h/source/Caterpillar-Piece-4K.jpg',
            'Buccaneer': 'https://media.robertsspaceindustries.com/j7k8s4n3f6g9h/source/Buccaneer-Piece-4K.jpg',
            
            # Origin ships
            '400i': 'https://media.robertsspaceindustries.com/k9j3s7f4h8g2n/source/400i-Piece-4K.jpg',
            '300i': 'https://media.robertsspaceindustries.com/s8j4k7f3h9g6n/source/300i-Piece-4K.jpg',
            '890 Jump': 'https://media.robertsspaceindustries.com/f7k3s9j4h6g8n/source/890-Jump-Piece-4K.jpg',
            'X1': 'https://media.robertsspaceindustries.com/n6k8s3j7f4h9g/source/X1-Piece-4K.jpg',
            
            # RSI ships
            'Constellation': 'https://media.robertsspaceindustries.com/h3j7k4s8f6g9n/source/Constellation-Piece-4K.jpg',
            'Aurora': 'https://media.robertsspaceindustries.com/g8k4s7j3f9h6n/source/Aurora-Piece-4K.jpg',
            'Mantis': 'https://media.robertsspaceindustries.com/j9k3s6f7h4g8n/source/Mantis-Piece-4K.jpg',
            
            # Crusader ships
            'Hercules': 'https://media.robertsspaceindustries.com/s4k7j9f3h6g8n/source/Hercules-Piece-4K.jpg',
            'Mercury': 'https://media.robertsspaceindustries.com/f6k3s8j7h4g9n/source/Mercury-Piece-4K.jpg',
            'Ares': 'https://media.robertsspaceindustries.com/k7s4j8f9h3g6n/source/Ares-Piece-4K.jpg',
            
            # Misc ships
            'Prospector': 'https://media.robertsspaceindustries.com/j4k8s3f7h9g6n/source/Prospector-Piece-4K.jpg',
            'Freelancer': 'https://media.robertsspaceindustries.com/s7k4j8f3h6g9n/source/Freelancer-Piece-4K.jpg',
            'Hull': 'https://media.robertsspaceindustries.com/f9k3s7j4h8g6n/source/Hull-Piece-4K.jpg',
            
            # Default fallback image
            'default': 'https://media.robertsspaceindustries.com/79rn7t3asjdol/source/Sq42-Vertical-Slice-Still-1.jpg'
        }
        
        # Category-specific banners
        self.category_banners = {
            'fighter': 'https://media.robertsspaceindustries.com/fighters-banner-4k.jpg',
            'cargo': 'https://media.robertsspaceindustries.com/cargo-banner-4k.jpg',
            'exploration': 'https://media.robertsspaceindustries.com/exploration-banner-4k.jpg',
            'mining': 'https://media.robertsspaceindustries.com/mining-banner-4k.jpg',
            'transport': 'https://media.robertsspaceindustries.com/transport-banner-4k.jpg',
            'racing': 'https://media.robertsspaceindustries.com/racing-banner-4k.jpg',
            'default': 'https://media.robertsspaceindustries.com/p5iamec9dq4c8/source/3-24-3-banner.jpg'
        }
    
    def get_manufacturer_icon(self, manufacturer: str) -> str:
        """Get manufacturer icon URL"""
        return self.manufacturer_icons.get(manufacturer, self.manufacturer_icons.get('RSI', ''))
    
    def get_ship_image(self, ship_name: str) -> str:
        """Get high-quality ship image"""
        # Try exact match first
        if ship_name in self.ship_images:
            return self.ship_images[ship_name]
        
        # Try partial match for variants
        for key in self.ship_images:
            if key.lower() in ship_name.lower() or ship_name.lower() in key.lower():
                return self.ship_images[key]
        
        return self.ship_images['default']
    
    def get_category_banner(self, category: str) -> str:
        """Get category-specific banner image"""
        category_clean = category.lower().replace('-', '').replace('_', '')
        
        # Direct match
        if category_clean in self.category_banners:
            return self.category_banners[category_clean]
        
        # Partial matches
        if 'fighter' in category_clean or 'combat' in category_clean:
            return self.category_banners['fighter']
        elif 'cargo' in category_clean or 'hauler' in category_clean:
            return self.category_banners['cargo']
        elif 'exploration' in category_clean or 'explorer' in category_clean:
            return self.category_banners['exploration']
        elif 'mining' in category_clean or 'miner' in category_clean:
            return self.category_banners['mining']
        elif 'transport' in category_clean or 'passenger' in category_clean:
            return self.category_banners['transport']
        elif 'racing' in category_clean or 'racer' in category_clean:
            return self.category_banners['racing']
        
        return self.category_banners['default']
    
    def format_currency(self, amount: float, currency_type: str = 'USD') -> str:
        """Format currency amounts with proper symbols"""
        if currency_type.upper() == 'USD':
            return f"${amount:,.2f}"
        elif currency_type.upper() == 'UEC' or currency_type.upper() == 'AUEC':
            if amount >= 1000000:
                return f"{amount/1000000:.1f}M aUEC"
            elif amount >= 1000:
                return f"{amount/1000:.0f}K aUEC"
            else:
                return f"{amount:,.0f} aUEC"
        else:
            return f"{amount:,.2f} {currency_type}"
    
    def get_rarity_color(self, price_usd: float) -> int:
        """Get embed color based on ship price/rarity"""
        if price_usd >= 1000:
            return 0xFFD700  # Gold - Capital/Expensive ships
        elif price_usd >= 500:
            return 0xFF6B6B  # Red - High-end ships
        elif price_usd >= 200:
            return 0x4ECDC4  # Teal - Mid-tier ships
        elif price_usd >= 100:
            return 0x45B7D1  # Blue - Standard ships
        else:
            return 0x96CEB4  # Green - Starter ships
    
    def get_warbond_emoji(self, is_warbond: bool) -> str:
        """Get appropriate emoji for warbond status"""
        return "🔥" if is_warbond else "💰"
    
    def get_category_emoji(self, category: str) -> str:
        """Get emoji for ship category"""
        category_lower = category.lower()
        
        if 'fighter' in category_lower:
            return "⚔️"
        elif 'cargo' in category_lower:
            return "📦"
        elif 'exploration' in category_lower:
            return "🔍"
        elif 'mining' in category_lower:
            return "⛏️"
        elif 'transport' in category_lower:
            return "🚐"
        elif 'racing' in category_lower:
            return "🏎️"
        elif 'bomber' in category_lower:
            return "💣"
        elif 'capital' in category_lower:
            return "🏰"
        else:
            return "🚀"