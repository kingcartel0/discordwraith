#!/usr/bin/env python3
"""
Enhanced Ship Embed System
Creates extremely detailed ship embeds with buttons, pricing, CCUs, paints, and comprehensive information
"""

import discord
import aiohttp
import asyncio
import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import asyncpg
import os
import re

logger = logging.getLogger(__name__)

class EnhancedShipEmbedSystem:
    """Creates comprehensive ship embeds with all available information"""
    
    def __init__(self):
        self.rsi_base_url = "https://robertsspaceindustries.com"
        self.wiki_base_url = "https://starcitizen.tools"
        logger.info("✅ Enhanced Ship Embed System initialized")
    
    async def create_detailed_ship_embed(self, ship_data: Dict[str, Any], interaction_user: discord.User = None) -> Tuple[discord.Embed, discord.ui.View]:
        """Create an extremely detailed ship embed with all information and interactive buttons"""
        
        # Main ship embed
        ship_name = ship_data.get('name', 'Unknown Ship')
        manufacturer = ship_data.get('manufacturer', 'Unknown')
        
        # Choose embed color based on manufacturer
        embed_color = self.get_manufacturer_color(manufacturer)
        
        embed = discord.Embed(
            title=f"🚀 {ship_name}",
            description=f"**{manufacturer}** • {ship_data.get('type', 'Ship')}",
            color=embed_color,
            timestamp=datetime.now()
        )
        
        # Set main ship image
        primary_image = ship_data.get('primary_image_url')
        if primary_image:
            embed.set_image(url=primary_image)
        
        # Set manufacturer logo as thumbnail
        manufacturer_logo = self.get_manufacturer_logo(manufacturer)
        if manufacturer_logo:
            embed.set_thumbnail(url=manufacturer_logo)
        
        # Basic Information Section
        basic_info = []
        if ship_data.get('role'):
            basic_info.append(f"**Role:** {ship_data['role']}")
        if ship_data.get('focus'):
            basic_info.append(f"**Focus:** {ship_data['focus']}")
        if ship_data.get('size'):
            basic_info.append(f"**Size:** {ship_data['size']}")
        
        # Production Status
        status_icons = []
        if ship_data.get('flight_ready'):
            status_icons.append("✅ Flight Ready")
        if ship_data.get('concept'):
            status_icons.append("📐 Concept")
        if ship_data.get('in_production'):
            status_icons.append("🔧 In Production")
        
        if status_icons:
            basic_info.append(f"**Status:** {' • '.join(status_icons)}")
        
        if basic_info:
            embed.add_field(
                name="📋 Basic Information",
                value="\n".join(basic_info),
                inline=False
            )
        
        # Pricing Section
        pricing_info = await self.get_pricing_information(ship_data)
        if pricing_info:
            embed.add_field(
                name="💰 Pricing Information",
                value=pricing_info,
                inline=False
            )
        
        # Technical Specifications
        tech_specs = self.format_technical_specs(ship_data)
        if tech_specs:
            embed.add_field(
                name="⚙️ Technical Specifications",
                value=tech_specs,
                inline=True
            )
        
        # Performance Specifications
        performance_specs = self.format_performance_specs(ship_data)
        if performance_specs:
            embed.add_field(
                name="🚀 Performance",
                value=performance_specs,
                inline=True
            )
        
        # Crew & Cargo Information
        crew_cargo_info = self.format_crew_cargo_info(ship_data)
        if crew_cargo_info:
            embed.add_field(
                name="👥 Crew & Cargo",
                value=crew_cargo_info,
                inline=True
            )
        
        # Availability Information
        availability_info = []
        if ship_data.get('availability'):
            availability_info.append(f"**Availability:** {ship_data['availability']}")
        
        if ship_data.get('store_url'):
            availability_info.append(f"[🛒 View in Store]({ship_data['store_url']})")
        
        if availability_info:
            embed.add_field(
                name="🛒 Availability",
                value="\n".join(availability_info),
                inline=False
            )
        
        # Description
        if ship_data.get('description'):
            description = ship_data['description']
            if len(description) > 500:
                description = description[:500] + "..."
            embed.add_field(
                name="📖 Description",
                value=description,
                inline=False
            )
        
        # Footer with additional info
        footer_text = f"Ship Database • Last Updated: {ship_data.get('last_updated', 'Unknown')}"
        if interaction_user:
            footer_text += f" • Requested by {interaction_user.display_name}"
        embed.set_footer(text=footer_text)
        
        # Create interactive view with buttons
        view = self.create_ship_interaction_view(ship_data)
        
        return embed, view
    
    def create_ship_interaction_view(self, ship_data: Dict[str, Any]) -> discord.ui.View:
        """Create interactive view with buttons for ship actions"""
        view = discord.ui.View(timeout=300)
        
        # Store URL button
        if ship_data.get('store_url'):
            store_button = discord.ui.Button(
                label="View in RSI Store",
                style=discord.ButtonStyle.primary,
                emoji="🛒",
                url=ship_data['store_url']
            )
            view.add_item(store_button)
        
        # Wiki URL button
        if ship_data.get('wiki_url'):
            wiki_button = discord.ui.Button(
                label="Star Citizen Wiki",
                style=discord.ButtonStyle.secondary,
                emoji="📖",
                url=ship_data['wiki_url']
            )
            view.add_item(wiki_button)
        
        # CCU Finder button
        ccu_button = discord.ui.Button(
            label="Find CCUs",
            style=discord.ButtonStyle.success,
            emoji="🔄",
            custom_id=f"find_ccu_{ship_data.get('name', '').replace(' ', '_')}"
        )
        view.add_item(ccu_button)
        
        # Paints & Variants button
        paints_button = discord.ui.Button(
            label="Paints & Variants",
            style=discord.ButtonStyle.secondary,
            emoji="🎨",
            custom_id=f"find_paints_{ship_data.get('name', '').replace(' ', '_')}"
        )
        view.add_item(paints_button)
        
        # Loadout & Comparison button
        loadout_button = discord.ui.Button(
            label="Loadouts & Compare",
            style=discord.ButtonStyle.secondary,
            emoji="⚔️",
            custom_id=f"ship_loadout_{ship_data.get('name', '').replace(' ', '_')}"
        )
        view.add_item(loadout_button)
        
        return view
    
    async def get_pricing_information(self, ship_data: Dict[str, Any]) -> str:
        """Get comprehensive pricing information including pledge prices, CCU prices, and aUEC"""
        pricing_lines = []
        
        # Pledge Price
        if ship_data.get('price_usd'):
            pricing_lines.append(f"**Pledge:** ${ship_data['price_usd']:.0f} USD")
        
        # Original Price (if different)
        if ship_data.get('original_price_usd') and ship_data.get('original_price_usd') != ship_data.get('price_usd'):
            pricing_lines.append(f"**Original:** ${ship_data['original_price_usd']:.0f} USD")
        
        # aUEC Price (try to get from database)
        auec_price = await self.get_auec_price(ship_data.get('name'))
        if auec_price:
            pricing_lines.append(f"**In-Game:** {auec_price:,} aUEC")
        
        # Warbond pricing
        warbond_price = await self.get_warbond_price(ship_data.get('name'))
        if warbond_price:
            pricing_lines.append(f"**Warbond:** ${warbond_price:.0f} USD")
        
        # CCU Value
        ccu_value = await self.get_ccu_value(ship_data.get('name'))
        if ccu_value:
            pricing_lines.append(f"**CCU Value:** ${ccu_value:.0f} USD")
        
        return "\n".join(pricing_lines) if pricing_lines else None
    
    def format_technical_specs(self, ship_data: Dict[str, Any]) -> Optional[str]:
        """Format technical specifications section"""
        specs = []
        
        # Dimensions
        if ship_data.get('length'):
            specs.append(f"**Length:** {ship_data['length']:.1f}m")
        if ship_data.get('beam'):
            specs.append(f"**Beam:** {ship_data['beam']:.1f}m")
        if ship_data.get('height'):
            specs.append(f"**Height:** {ship_data['height']:.1f}m")
        
        # Mass
        if ship_data.get('mass'):
            specs.append(f"**Mass:** {ship_data['mass']:,} kg")
        
        # Hull Points
        if ship_data.get('hull_points'):
            specs.append(f"**Hull HP:** {ship_data['hull_points']:,}")
        
        return "\n".join(specs) if specs else None
    
    def format_performance_specs(self, ship_data: Dict[str, Any]) -> Optional[str]:
        """Format performance specifications section"""
        specs = []
        
        # Speed
        if ship_data.get('max_speed'):
            specs.append(f"**Max Speed:** {ship_data['max_speed']} m/s")
        if ship_data.get('scm_speed'):
            specs.append(f"**SCM Speed:** {ship_data['scm_speed']} m/s")
        
        # Acceleration
        if ship_data.get('acceleration'):
            specs.append(f"**Acceleration:** {ship_data['acceleration']:.1f} m/s²")
        
        # Maneuverability
        if ship_data.get('roll_rate'):
            specs.append(f"**Roll:** {ship_data['roll_rate']}°/s")
        if ship_data.get('pitch_rate'):
            specs.append(f"**Pitch:** {ship_data['pitch_rate']}°/s")
        if ship_data.get('yaw_rate'):
            specs.append(f"**Yaw:** {ship_data['yaw_rate']}°/s")
        
        return "\n".join(specs) if specs else None
    
    def format_crew_cargo_info(self, ship_data: Dict[str, Any]) -> Optional[str]:
        """Format crew and cargo information"""
        info = []
        
        # Crew
        crew_min = ship_data.get('crew_min')
        crew_max = ship_data.get('crew_max')
        if crew_min is not None and crew_max is not None:
            if crew_min == crew_max:
                info.append(f"**Crew:** {crew_max}")
            else:
                info.append(f"**Crew:** {crew_min}-{crew_max}")
        elif crew_max is not None:
            info.append(f"**Crew:** {crew_max}")
        
        # Cargo
        if ship_data.get('cargo_capacity'):
            info.append(f"**Cargo:** {ship_data['cargo_capacity']} SCU")
        
        # Passengers
        if ship_data.get('passenger_capacity'):
            info.append(f"**Passengers:** {ship_data['passenger_capacity']}")
        
        return "\n".join(info) if info else None
    
    def get_manufacturer_color(self, manufacturer: str) -> int:
        """Get appropriate embed color for manufacturer"""
        colors = {
            'Origin Jumpworks': 0x00D4FF,  # Light blue
            'Aegis Dynamics': 0xFF6B35,   # Orange
            'MISC': 0x4CAF50,             # Green
            'Anvil Aerospace': 0x795548,  # Brown
            'Drake Interplanetary': 0xF44336,  # Red
            'Roberts Space Industries': 0x2196F3,  # Blue
            'Crusader Industries': 0x9C27B0,  # Purple
            'Argo Astronautics': 0xFF9800,  # Orange
            'Tumbril Land Systems': 0x607D8B,  # Blue Grey
            'Kruger Intergalactic': 0x009688,  # Teal
            'Consolidated Outland': 0xFFEB3B,  # Yellow
            'Greycat Industrial': 0x9E9E9E,  # Grey
        }
        return colors.get(manufacturer, 0x5865F2)  # Default Discord blue
    
    def get_manufacturer_logo(self, manufacturer: str) -> Optional[str]:
        """Get manufacturer logo URL"""
        # These would be actual logo URLs - placeholder for now
        logos = {
            'Origin Jumpworks': 'https://starcitizen.tools/images/thumb/b/bb/Origin_Jumpworks_logo.svg/120px-Origin_Jumpworks_logo.svg.png',
            'Aegis Dynamics': 'https://starcitizen.tools/images/thumb/0/0a/Aegis_Dynamics_logo.svg/120px-Aegis_Dynamics_logo.svg.png',
            'MISC': 'https://starcitizen.tools/images/thumb/b/b4/MISC_logo.svg/120px-MISC_logo.svg.png',
            'Anvil Aerospace': 'https://starcitizen.tools/images/thumb/8/84/Anvil_Aerospace_logo.svg/120px-Anvil_Aerospace_logo.svg.png',
            'Drake Interplanetary': 'https://starcitizen.tools/images/thumb/4/4c/Drake_Interplanetary_logo.svg/120px-Drake_Interplanetary_logo.svg.png',
            'Roberts Space Industries': 'https://starcitizen.tools/images/thumb/f/fa/RSI_logo.svg/120px-RSI_logo.svg.png',
            'Crusader Industries': 'https://starcitizen.tools/images/thumb/f/fb/Crusader_Industries_logo.svg/120px-Crusader_Industries_logo.svg.png',
        }
        return logos.get(manufacturer)
    
    async def get_auec_price(self, ship_name: str) -> Optional[int]:
        """Get aUEC price for a ship from various sources"""
        try:
            database_url = os.getenv('DATABASE_URL')
            if not database_url:
                return None
                
            conn = await asyncpg.connect(database_url)
            
            # Try to find aUEC price in pledge vehicles table
            auec_price = await conn.fetchval("""
                SELECT avg_purchase FROM rsi_comprehensive_ships 
                WHERE name ILIKE $1 
                AND avg_purchase IS NOT NULL
                LIMIT 1
            """, f"%{ship_name}%")
            
            await conn.close()
            return int(auec_price) if auec_price else None
            
        except Exception as e:
            logger.warning(f"Error getting aUEC price for {ship_name}: {e}")
            return None
    
    async def get_warbond_price(self, ship_name: str) -> Optional[float]:
        """Get Warbond price for a ship"""
        try:
            database_url = os.getenv('DATABASE_URL')
            if not database_url:
                return None
                
            conn = await asyncpg.connect(database_url)
            
            # Try to find warbond price in pledge vehicles table
            warbond_price = await conn.fetchval("""
                SELECT warbond_price FROM rsi_comprehensive_ships 
                WHERE name ILIKE $1 
                AND warbond_price IS NOT NULL
                LIMIT 1
            """, f"%{ship_name}%")
            
            await conn.close()
            return float(warbond_price) if warbond_price else None
            
        except Exception as e:
            logger.warning(f"Error getting Warbond price for {ship_name}: {e}")
            return None
    
    async def get_ccu_value(self, ship_name: str) -> Optional[float]:
        """Get CCU value for a ship"""
        # This would integrate with CCU database or API
        # Placeholder implementation
        return None
    
    async def find_ship_paints(self, ship_name: str) -> List[Dict[str, Any]]:
        """Find available paints and variants for a ship"""
        try:
            database_url = os.getenv('DATABASE_URL')
            if not database_url:
                return []
                
            conn = await asyncpg.connect(database_url)
            
            # Look for paint variants
            paints = await conn.fetch("""
                SELECT name, price_usd, availability, description
                FROM rsi_comprehensive_ships 
                WHERE name ILIKE $1 
                AND (name ILIKE '%paint%' OR name ILIKE '%skin%' OR name ILIKE '%livery%')
                ORDER BY price_usd ASC
            """, f"%{ship_name.split()[0]}%")
            
            await conn.close()
            return [dict(paint) for paint in paints]
            
        except Exception as e:
            logger.warning(f"Error finding paints for {ship_name}: {e}")
            return []
    
    async def find_ship_ccus(self, ship_name: str) -> List[Dict[str, Any]]:
        """Find available CCUs for a ship"""
        try:
            database_url = os.getenv('DATABASE_URL')
            if not database_url:
                return []
                
            conn = await asyncpg.connect(database_url)
            
            # Get ship price for CCU calculations
            ship_price = await conn.fetchval("""
                SELECT price_usd FROM rsi_comprehensive_ships 
                WHERE name ILIKE $1 
                AND price_usd IS NOT NULL
                LIMIT 1
            """, f"%{ship_name}%")
            
            if not ship_price:
                await conn.close()
                return []
            
            # Find ships with lower prices (potential CCU sources)
            ccu_sources = await conn.fetch("""
                SELECT name, manufacturer, price_usd, 
                       ($1 - price_usd) as ccu_cost
                FROM rsi_comprehensive_ships 
                WHERE price_usd < $1 
                AND price_usd IS NOT NULL
                ORDER BY ccu_cost ASC
                LIMIT 10
            """, ship_price)
            
            await conn.close()
            return [dict(ccu) for ccu in ccu_sources]
            
        except Exception as e:
            logger.warning(f"Error finding CCUs for {ship_name}: {e}")
            return []

# Create global instance
enhanced_ship_embed_system = EnhancedShipEmbedSystem()