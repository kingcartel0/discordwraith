#!/usr/bin/env python3
"""
Enhanced RSI Ship System with Image Galleries and Navigation
Provides comprehensive ship browsing with manufacturer dropdowns and image galleries
"""

import discord
import aiohttp
import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
from .database_connection import db_manager

logger = logging.getLogger(__name__)

class ShipImageGallery(discord.ui.View):
    """Image gallery with navigation buttons for ship images"""
    
    def __init__(self, ship_data: Dict[str, Any], images: List[str], user_id: int):
        super().__init__(timeout=300)
        self.ship_data = ship_data
        self.images = images
        self.user_id = user_id
        self.current_index = 0
        
        # Update button states
        self.update_buttons()
    
    def update_buttons(self):
        """Update button states based on current index"""
        self.prev_button.disabled = self.current_index == 0
        self.next_button.disabled = self.current_index >= len(self.images) - 1
        
        # Update counter button label
        if hasattr(self, 'counter_button'):
            self.counter_button.label = f"{self.current_index + 1}/{len(self.images)}"
    
    @discord.ui.button(label="◀ Previous", style=discord.ButtonStyle.primary, disabled=True)
    async def prev_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the command user can navigate this gallery.", ephemeral=True)
            return
        
        if self.current_index > 0:
            self.current_index -= 1
            self.update_buttons()
            await self.update_gallery(interaction)
    
    @discord.ui.button(label="1/1", style=discord.ButtonStyle.secondary, disabled=True)
    async def counter_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # This button is just for display
        await interaction.response.defer()
    
    @discord.ui.button(label="Next ▶", style=discord.ButtonStyle.primary)
    async def next_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the command user can navigate this gallery.", ephemeral=True)
            return
        
        if self.current_index < len(self.images) - 1:
            self.current_index += 1
            self.update_buttons()
            await self.update_gallery(interaction)
    
    @discord.ui.button(label="🔄 Refresh", style=discord.ButtonStyle.secondary)
    async def refresh_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the command user can refresh this gallery.", ephemeral=True)
            return
        
        await self.update_gallery(interaction)
    
    @discord.ui.button(label="❌ Close", style=discord.ButtonStyle.danger)
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the command user can close this gallery.", ephemeral=True)
            return
        
        await interaction.response.edit_message(content="🖼️ Gallery closed.", embed=None, view=None)
        self.stop()
    
    async def update_gallery(self, interaction: discord.Interaction):
        """Update the gallery with the current image"""
        embed = self.create_ship_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    def create_ship_embed(self) -> discord.Embed:
        """Create ship embed with current image"""
        ship_name = self.ship_data.get('name', 'Unknown Ship')
        manufacturer = self.ship_data.get('manufacturer', 'Unknown')
        
        embed = discord.Embed(
            title=f"🚀 {ship_name}",
            description=f"**Manufacturer:** {manufacturer}",
            color=0x00ff00
        )
        
        # Add ship details if available
        if 'price' in self.ship_data and self.ship_data['price']:
            embed.add_field(name="💰 Price", value=self.ship_data['price'], inline=True)
        
        if 'variant' in self.ship_data and self.ship_data['variant']:
            embed.add_field(name="🎯 Variant", value=self.ship_data['variant'], inline=True)
        
        # Add description if available
        if 'description' in self.ship_data and self.ship_data['description']:
            embed.add_field(
                name="📝 Description", 
                value=self.ship_data['description'][:500] + ("..." if len(self.ship_data['description']) > 500 else ""),
                inline=False
            )
        
        # Set current image
        if self.images and self.current_index < len(self.images):
            embed.set_image(url=self.images[self.current_index])
            embed.set_footer(text=f"Image {self.current_index + 1} of {len(self.images)} • RSI Pledge Store")
        else:
            embed.set_footer(text="No images available")
        
        return embed

class ManufacturerSelect(discord.ui.Select):
    """Manufacturer selection dropdown"""
    
    def __init__(self, ship_system: 'EnhancedRSIShipSystem'):
        self.ship_system = ship_system
        
        # Define major Star Citizen manufacturers
        manufacturers = [
            ("All Manufacturers", "all", "🌟"),
            ("Aegis Dynamics", "aegis", "⚔️"),
            ("Anvil Aerospace", "anvil", "🔨"),
            ("ARGO Astronautics", "argo", "🚚"),
            ("Crusader Industries", "crusader", "✨"),
            ("Drake Interplanetary", "drake", "🏴‍☠️"),
            ("MISC", "misc", "🏭"),
            ("Origin Jumpworks", "origin", "💎"),
            ("RSI", "rsi", "🦅"),
            ("Vanduul", "vanduul", "👾"),
            ("Xi'an", "xian", "🛸")
        ]
        
        options = []
        for name, value, emoji in manufacturers[:25]:  # Discord limit
            options.append(discord.SelectOption(
                label=name,
                value=value,
                emoji=emoji,
                description=f"View {name} ships"
            ))
        
        super().__init__(
            placeholder="Choose a manufacturer to browse ships...",
            options=options,
            min_values=1,
            max_values=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        manufacturer = self.values[0]
        await self.ship_system.show_manufacturer_ships(interaction, manufacturer)

class ManufacturerView(discord.ui.View):
    """View with manufacturer selection dropdown"""
    
    def __init__(self, ship_system: 'EnhancedRSIShipSystem'):
        super().__init__(timeout=300)
        self.ship_system = ship_system
        self.add_item(ManufacturerSelect(ship_system))

class EnhancedRSIShipSystem:
    """Enhanced RSI Ship System with comprehensive features"""
    
    def __init__(self):
        self.base_urls = {
            "api": "https://api.starcitizen-api.com",
            "wiki": "https://starcitizen.tools/api.php",
            "scunpacked": "https://scunpacked.com/api",
            "verseguide": "https://verseguide.com/api"
        }
        self.ship_cache = {}
        self.manufacturer_cache = {}
        
        # Comprehensive ship database with known working ships
        self.known_ships = {
            "aegis": {
                "avenger": ["Avenger Stalker", "Avenger Titan", "Avenger Warlock"],
                "sabre": ["Sabre", "Sabre Comet", "Sabre Raven"],
                "vanguard": ["Vanguard Harbinger", "Vanguard Sentinel", "Vanguard Warden"],
                "eclipse": ["Eclipse"],
                "hammerhead": ["Hammerhead"],
                "reclaimer": ["Reclaimer"],
                "redeemer": ["Redeemer"]
            },
            "anvil": {
                "hornet": ["F7C Hornet", "F7C-S Hornet Ghost", "F7C-R Hornet Tracker", "F7A Hornet", "Super Hornet"],
                "gladiator": ["Gladiator"],
                "hawk": ["Hawk"],
                "hurricane": ["Hurricane"],
                "valkyrie": ["Valkyrie"],
                "carrack": ["Carrack"]
            },
            "crusader": {
                "ares": ["Ares Inferno", "Ares Ion"],
                "hercules": ["A2 Hercules", "C2 Hercules", "M2 Hercules"],
                "mercury": ["Mercury Star Runner"]
            },
            "drake": {
                "cutlass": ["Cutlass Black", "Cutlass Blue", "Cutlass Red"],
                "dragonfly": ["Dragonfly Black", "Dragonfly Yellow"],
                "caterpillar": ["Caterpillar"],
                "buccaneer": ["Buccaneer"],
                "herald": ["Herald"],
                "corsair": ["Corsair"]
            },
            "misc": {
                "freelancer": ["Freelancer", "Freelancer DUR", "Freelancer MAX", "Freelancer MIS"],
                "prospector": ["Prospector"],
                "starfarer": ["Starfarer", "Starfarer Gemini"],
                "hull": ["Hull A", "Hull B", "Hull C", "Hull D", "Hull E"],
                "razor": ["Razor", "Razor EX", "Razor LX"]
            },
            "origin": {
                "100": ["100i"],
                "125a": ["125a"],
                "135c": ["135c"],
                "300": ["300i"],
                "315p": ["315p"],
                "325a": ["325a"],
                "350r": ["350r"],
                "400i": ["400i"],
                "600i": ["600i Explorer", "600i Touring"],
                "890": ["890 Jump"]
            },
            "rsi": {
                "aurora": ["Aurora CL", "Aurora ES", "Aurora LN", "Aurora MR"],
                "constellation": ["Constellation Andromeda", "Constellation Aquila", "Constellation Phoenix", "Constellation Taurus"],
                "mantis": ["Mantis"]
            }
        }
        
        # Known ship images (placeholder URLs - in production these would be scraped)
        self.ship_images = {
            "cutlass_black": [
                "https://starcitizen.tools/images/thumb/9/9b/Cutlass_Black_-_JP0901.jpg/800px-Cutlass_Black_-_JP0901.jpg",
                "https://starcitizen.tools/images/thumb/a/a3/Cutlass_Black_cockpit_-_Cockpit_view.jpg/800px-Cutlass_Black_cockpit_-_Cockpit_view.jpg",
                "https://starcitizen.tools/images/thumb/c/c9/Cutlass_Black_-_Landed.jpg/800px-Cutlass_Black_-_Landed.jpg"
            ],
            "dragonfly_black": [
                "https://starcitizen.tools/images/thumb/8/88/Dragonfly_Black_-_Daymar.jpg/800px-Dragonfly_Black_-_Daymar.jpg",
                "https://starcitizen.tools/images/thumb/f/f7/Dragonfly_Black_-_In_flight.jpg/800px-Dragonfly_Black_-_In_flight.jpg"
            ],
            "avenger_titan": [
                "https://starcitizen.tools/images/thumb/e/e4/Avenger_Titan_-_Above_ArcCorp.jpg/800px-Avenger_Titan_-_Above_ArcCorp.jpg",
                "https://starcitizen.tools/images/thumb/b/b7/Avenger_Titan_-_In_hangar.jpg/800px-Avenger_Titan_-_In_hangar.jpg"
            ]
        }
        
        self.init_database()
    
    def init_database(self):
        """Initialize enhanced ship database"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available - using limited ship database")
                return
                
            # Create comprehensive ships table
            create_ships_table = '''
                CREATE TABLE IF NOT EXISTS enhanced_rsi_ships (
                    id SERIAL PRIMARY KEY,
                    ship_name VARCHAR(255) UNIQUE NOT NULL,
                    manufacturer VARCHAR(255),
                    ship_family VARCHAR(255),
                    variant VARCHAR(255),
                    size VARCHAR(50),
                    role VARCHAR(255),
                    price_pledge DECIMAL(10,2),
                    price_aUEC BIGINT,
                    length DECIMAL(8,2),
                    beam DECIMAL(8,2),
                    height DECIMAL(8,2),
                    crew_min INTEGER,
                    crew_max INTEGER,
                    max_speed INTEGER,
                    cargo_capacity INTEGER,
                    description TEXT,
                    store_url TEXT,
                    wiki_url TEXT,
                    images JSONB DEFAULT '[]'::jsonb,
                    specifications JSONB DEFAULT '{}'::jsonb,
                    status VARCHAR(50) DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_ships_table)
            
            # Create search indexes
            indexes = [
                'CREATE INDEX IF NOT EXISTS idx_enhanced_ships_name ON enhanced_rsi_ships USING gin(to_tsvector(\'english\', ship_name))',
                'CREATE INDEX IF NOT EXISTS idx_enhanced_ships_manufacturer ON enhanced_rsi_ships (manufacturer)',
                'CREATE INDEX IF NOT EXISTS idx_enhanced_ships_family ON enhanced_rsi_ships (ship_family)',
                'CREATE INDEX IF NOT EXISTS idx_enhanced_ships_images ON enhanced_rsi_ships USING gin(images)'
            ]
            
            for index in indexes:
                db_manager.execute_query(index)
            
            logger.info("✅ Enhanced RSI Ships database initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing enhanced ship database: {e}")
    
    async def search_comprehensive_database(self, query: str, manufacturer: str = None) -> List[Dict[str, Any]]:
        """Search ships in the comprehensive rsi_comprehensive_ships database"""
        try:
            if not db_manager.use_postgresql:
                return []
            
            # Build the query based on parameters
            if manufacturer and manufacturer.lower() != "all":
                if query.strip():
                    # Search by both name and manufacturer
                    search_query = '''
                        SELECT s.*, m.logo_url, s.primary_image_url as image_url
                        FROM rsi_comprehensive_ships s
                        LEFT JOIN manufacturers m ON LOWER(s.manufacturer) = LOWER(m.name)
                        WHERE (s.name ILIKE %s OR s.description ILIKE %s) 
                        AND LOWER(s.manufacturer) = LOWER(%s)
                        ORDER BY 
                            CASE 
                                WHEN LOWER(s.name) LIKE LOWER(%s) THEN 1
                                WHEN LOWER(s.name) LIKE LOWER(%s) THEN 2
                                ELSE 3
                            END,
                            s.name
                        LIMIT 20
                    '''
                    search_term = f"%{query}%"
                    exact_start = f"{query}%"
                    
                    results = db_manager.execute_query(
                        search_query, 
                        (search_term, search_term, manufacturer, exact_start, search_term, ),
                        fetch_all=True
                    )
                else:
                    # Show all ships for manufacturer
                    search_query = '''
                        SELECT s.*, m.logo_url, s.primary_image_url as image_url
                        FROM rsi_comprehensive_ships s
                        LEFT JOIN manufacturers m ON LOWER(s.manufacturer) = LOWER(m.name)
                        WHERE LOWER(s.manufacturer) = LOWER(%s)
                        ORDER BY s.name
                        LIMIT 20
                    '''
                    
                    results = db_manager.execute_query(
                        search_query, 
                        (manufacturer,),
                        fetch_all=True
                    )
            else:
                # Search all ships
                search_query = '''
                    SELECT s.*, m.logo_url, s.primary_image_url as image_url
                    FROM rsi_comprehensive_ships s
                    LEFT JOIN manufacturers m ON LOWER(s.manufacturer) = LOWER(m.name)
                    WHERE s.name ILIKE %s OR s.manufacturer ILIKE %s OR s.description ILIKE %s
                    ORDER BY 
                        CASE 
                            WHEN LOWER(s.name) LIKE LOWER(%s) THEN 1
                            WHEN LOWER(s.manufacturer) LIKE LOWER(%s) THEN 2
                            ELSE 3
                        END,
                        s.name
                    LIMIT 20
                '''
                
                search_term = f"%{query}%"
                exact_start = f"{query}%"
                
                results = db_manager.execute_query(
                    search_query, 
                    (search_term, search_term, search_term, exact_start, exact_start),
                    fetch_all=True
                )
            
            # Convert to the expected format
            formatted_results = []
            for row in results or []:
                ship_data = {
                    'name': row.get('name', ''),
                    'manufacturer': row.get('manufacturer', ''),
                    'family': row.get('type', ''),
                    'variant': row.get('name', ''),
                    'description': row.get('description', ''),
                    'price': f"${row.get('price', 0):,}" if row.get('price') else "Price TBA",
                    'images': [row.get('image_url')] if row.get('image_url') else [],
                    'logo_url': row.get('logo_url', ''),
                    'pledge_url': row.get('store_url', ''),
                    'role': row.get('focus', ''),
                    'size': row.get('size', ''),
                    'crew_min': row.get('crew_min', 0),
                    'crew_max': row.get('crew_max', 0),
                    'cargo': row.get('cargo', 0),
                    'length': row.get('length', 0),
                    'beam': row.get('beam', 0),
                    'height': row.get('height', 0)
                }
                formatted_results.append(ship_data)
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"❌ Error searching comprehensive database: {e}")
            return []
    
    async def search_ships(self, query: str, manufacturer: str = None) -> List[Dict[str, Any]]:
        """Enhanced ship search with manufacturer filtering"""
        try:
            # First check cache
            cache_key = f"{query}_{manufacturer or 'all'}"
            if cache_key in self.ship_cache:
                return self.ship_cache[cache_key]
            
            # Search in comprehensive database first
            results = await self.search_comprehensive_database(query, manufacturer)
            
            # If no results, fall back to known ships
            if not results:
                results = self.search_known_ships(query, manufacturer)
            
            # Cache results
            self.ship_cache[cache_key] = results
            return results
            
        except Exception as e:
            logger.error(f"❌ Error searching ships: {e}")
            return []
    
    def search_known_ships(self, query: str, manufacturer: str = None) -> List[Dict[str, Any]]:
        """Search in known ships database"""
        results = []
        query_lower = query.lower()
        
        for mfr, families in self.known_ships.items():
            if manufacturer and manufacturer != "all" and mfr != manufacturer:
                continue
                
            for family, variants in families.items():
                for variant in variants:
                    if (query_lower in variant.lower() or 
                        query_lower in family.lower() or 
                        query_lower in mfr.lower()):
                        
                        # Get ship images
                        ship_key = f"{variant.lower().replace(' ', '_')}"
                        images = self.ship_images.get(ship_key, [
                            f"https://starcitizen.tools/images/thumb/placeholder/{variant.replace(' ', '_')}.jpg/800px-{variant.replace(' ', '_')}.jpg"
                        ])
                        
                        ship_data = {
                            'name': variant,
                            'manufacturer': mfr.title(),
                            'family': family,
                            'variant': variant,
                            'images': images,
                            'description': f"The {variant} is a versatile {family}-class ship manufactured by {mfr.title()}.",
                            'price': "Price varies",
                            'url': f"https://robertsspaceindustries.com/en/pledge/ships/{mfr}-{family}/{variant.replace(' ', '-')}"
                        }
                        results.append(ship_data)
        
        # Sort by relevance
        results.sort(key=lambda x: (
            0 if query_lower == x['name'].lower() else
            1 if x['name'].lower().startswith(query_lower) else
            2 if query_lower in x['name'].lower() else
            3
        ))
        
        return results[:10]  # Limit results
    
    async def show_manufacturer_ships(self, interaction: discord.Interaction, manufacturer: str):
        """Show ships for a specific manufacturer"""
        try:
            ships = await self.search_ships("", manufacturer)
            
            if not ships:
                embed = discord.Embed(
                    title=f"❌ No Ships Found",
                    description=f"No ships found for manufacturer: {manufacturer}",
                    color=0xff0000
                )
                await interaction.response.edit_message(embed=embed, view=None)
                return
            
            # Create manufacturer overview embed
            mfr_name = manufacturer.title() if manufacturer != "all" else "All Manufacturers"
            embed = discord.Embed(
                title=f"🏭 {mfr_name}",
                description=f"Found {len(ships)} ships",
                color=0x00ff00
            )
            
            # Add ship list
            ship_list = []
            for ship in ships[:10]:
                ship_list.append(f"• **{ship['name']}** ({ship['family']})")
            
            embed.add_field(
                name="🚀 Available Ships",
                value="\n".join(ship_list) if ship_list else "No ships available",
                inline=False
            )
            
            embed.add_field(
                name="💡 Next Steps",
                value="Use `/ship <ship_name>` to view detailed information and image gallery for any ship.",
                inline=False
            )
            
            embed.set_footer(text=f"Showing results for {mfr_name}")
            
            await interaction.response.edit_message(embed=embed, view=ManufacturerView(self))
            
        except Exception as e:
            logger.error(f"❌ Error showing manufacturer ships: {e}")
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to load manufacturer ships",
                color=0xff0000
            )
            await interaction.response.edit_message(embed=embed, view=None)
    
    async def show_ship_gallery(self, interaction: discord.Interaction, ship_name: str):
        """Show ship with image gallery"""
        try:
            ships = await self.search_ships(ship_name)
            
            if not ships:
                embed = discord.Embed(
                    title="❌ Ship Not Found",
                    description=f"No ship found matching: {ship_name}",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            ship = ships[0]  # Take the best match
            images = ship.get('images', [])
            
            if not images:
                # Fallback to a placeholder image
                images = ["https://starcitizen.tools/images/7/7d/Star-citizen-ship-grid.jpg"]
            
            # Create image gallery view
            gallery_view = ShipImageGallery(ship, images, interaction.user.id)
            embed = gallery_view.create_ship_embed()
            
            await interaction.followup.send(embed=embed, view=gallery_view)
            
        except Exception as e:
            logger.error(f"❌ Error showing ship gallery: {e}")
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to load ship gallery",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    async def show_ship_browser(self, interaction: discord.Interaction):
        """Show manufacturer selection browser"""
        try:
            embed = discord.Embed(
                title="🚀 Star Citizen Ship Browser",
                description="Browse ships by manufacturer or search for specific vessels",
                color=0x00ff00
            )
            
            embed.add_field(
                name="🏭 Browse by Manufacturer",
                value="Select a manufacturer from the dropdown below to view their ships",
                inline=False
            )
            
            embed.add_field(
                name="🔍 Search Ships",
                value="Use `/ship <ship_name>` to search for specific ships with full image galleries",
                inline=False
            )
            
            embed.add_field(
                name="💡 Features",
                value="• Complete ship image galleries with navigation\n• Manufacturer filtering\n• Ship specifications and pricing\n• Direct links to RSI pledge store",
                inline=False
            )
            
            embed.set_footer(text="Star Citizen Ship Database • CARTEL Bot")
            embed.set_thumbnail(url="https://starcitizen.tools/images/7/7d/Star-citizen-ship-grid.jpg")
            
            view = ManufacturerView(self)
            await interaction.response.send_message(embed=embed, view=view)
            
        except Exception as e:
            logger.error(f"❌ Error showing ship browser: {e}")
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to load ship browser",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

# Global instance
enhanced_ship_system = EnhancedRSIShipSystem()