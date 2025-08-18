#!/usr/bin/env python3
"""
RSI Ship Database System
Provides ship search and information functionality for Star Citizen ships
"""

import discord
import aiohttp
import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
from .database_connection import db_manager

logger = logging.getLogger(__name__)

class RSIShipDatabase:
    """RSI Ship Database System for Star Citizen ship information"""
    
    def __init__(self):
        self.base_url = "https://api.starcitizen-api.com"
        self.wiki_api_url = "https://starcitizen.tools/api.php"
        self.ship_cache = {}
        self.init_database()
    
    def init_database(self):
        """Initialize ship database tables"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available, ship database will use limited functionality")
                return
                
            # Create ships table
            create_ships_table = '''
                CREATE TABLE IF NOT EXISTS rsi_ships (
                    id SERIAL PRIMARY KEY,
                    ship_name VARCHAR(255) UNIQUE NOT NULL,
                    manufacturer VARCHAR(255),
                    size VARCHAR(50),
                    focus VARCHAR(255),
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
                    image_url TEXT,
                    wiki_url TEXT,
                    store_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_ships_table)
            
            # Create ship search index
            create_index = '''
                CREATE INDEX IF NOT EXISTS idx_ships_name 
                ON rsi_ships USING gin(to_tsvector('english', ship_name))
            '''
            db_manager.execute_query(create_index)
            
            logger.info("✅ RSI Ships database tables initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing ship database: {e}")
    
    async def search_ships(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search for ships by name or manufacturer"""
        try:
            # First try database search
            if db_manager.use_postgresql:
                db_results = self.search_ships_db(query, limit)
                if db_results:
                    return db_results
            
            # Fall back to API search
            return await self.search_ships_api(query, limit)
            
        except Exception as e:
            logger.error(f"❌ Error searching ships: {e}")
            return []
    
    def search_ships_db(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search ships in database"""
        try:
            search_query = '''
                SELECT name, manufacturer, size, focus, role, 
                       price_usd, cargo_capacity, length, beam, height,
                       crew_min, crew_max, max_speed, 
                       description, primary_image_url, store_url, type
                FROM rsi_comprehensive_ships 
                WHERE name ILIKE %s 
                   OR manufacturer ILIKE %s
                   OR to_tsvector('english', name) @@ plainto_tsquery('english', %s)
                ORDER BY 
                    CASE 
                        WHEN name ILIKE %s THEN 1
                        WHEN name ILIKE %s THEN 2
                        ELSE 3
                    END,
                    name
                LIMIT %s
            '''
            
            search_pattern = f"%{query}%"
            exact_pattern = query
            start_pattern = f"{query}%"
            
            results = db_manager.fetchall(search_query, (
                search_pattern, search_pattern, query,
                exact_pattern, start_pattern, limit
            ))
            
            ships = []
            for row in results:
                ships.append({
                    'name': row[0],
                    'manufacturer': row[1],
                    'size': row[2],
                    'focus': row[3],
                    'role': row[4],
                    'price_pledge': float(row[5]) if row[5] else None,
                    'price_usd': float(row[5]) if row[5] else None,
                    'cargo_capacity': row[6],
                    'length': float(row[7]) if row[7] else None,
                    'beam': float(row[8]) if row[8] else None,
                    'height': float(row[9]) if row[9] else None,
                    'crew_min': row[10],
                    'crew_max': row[11],
                    'max_speed': row[12],
                    'description': row[13],
                    'image_url': row[14],
                    'primary_image_url': row[14],
                    'store_url': row[15],
                    'type': row[16]
                })
            
            return ships
            
        except Exception as e:
            logger.error(f"❌ Error searching ships in database: {e}")
            return []
    
    async def search_ships_api(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search ships using external APIs"""
        ships = []
        
        try:
            # Try Star Citizen Tools Wiki API
            wiki_ships = await self.search_wiki_ships(query, limit)
            ships.extend(wiki_ships)
            
            # Try starcitizen-api.com if we have API key
            api_ships = await self.search_api_ships(query, limit)
            ships.extend(api_ships)
            
            # Remove duplicates and sort by relevance
            unique_ships = {}
            for ship in ships:
                name = ship.get('name', '').lower()
                if name not in unique_ships:
                    unique_ships[name] = ship
            
            return list(unique_ships.values())[:limit]
            
        except Exception as e:
            logger.error(f"❌ Error searching ships via API: {e}")
            return []
    
    async def search_wiki_ships(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search ships using Star Citizen Tools Wiki"""
        ships = []
        
        try:
            async with aiohttp.ClientSession() as session:
                # Search for ship pages
                search_params = {
                    'action': 'opensearch',
                    'search': f"{query} ship",
                    'limit': limit,
                    'namespace': 0,
                    'format': 'json'
                }
                
                async with session.get(self.wiki_api_url, params=search_params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if len(data) >= 4:
                            titles = data[1]
                            descriptions = data[2]
                            urls = data[3]
                            
                            for i, title in enumerate(titles):
                                if 'ship' in title.lower() or any(word in title.lower() for word in ['fighter', 'transport', 'cargo', 'mining', 'explorer']):
                                    ship_info = {
                                        'name': title,
                                        'manufacturer': 'Unknown',
                                        'description': descriptions[i] if i < len(descriptions) else '',
                                        'wiki_url': urls[i] if i < len(urls) else '',
                                        'source': 'wiki'
                                    }
                                    ships.append(ship_info)
            
        except Exception as e:
            logger.error(f"❌ Error searching wiki ships: {e}")
        
        return ships
    
    async def search_api_ships(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search ships using starcitizen-api.com"""
        import os
        
        api_key = os.getenv('STARCITIZEN_API_KEY')
        if not api_key:
            return []
        
        ships = []
        
        try:
            async with aiohttp.ClientSession() as session:
                # Try ships endpoint
                api_url = f"https://api.starcitizen-api.com/{api_key}/v1/live/ships"
                
                async with session.get(api_url, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get('success') and data.get('data'):
                            all_ships = data['data']
                            
                            # Filter ships matching query
                            for ship in all_ships:
                                ship_name = ship.get('name', '')
                                manufacturer = ship.get('manufacturer', '')
                                
                                if (query.lower() in ship_name.lower() or 
                                    query.lower() in manufacturer.lower()):
                                    
                                    ship_info = {
                                        'name': ship_name,
                                        'manufacturer': manufacturer,
                                        'size': ship.get('size'),
                                        'focus': ship.get('focus'),
                                        'role': ship.get('type'),
                                        'price_pledge': ship.get('price'),
                                        'length': ship.get('length'),
                                        'beam': ship.get('beam'),
                                        'height': ship.get('height'),
                                        'crew_min': ship.get('crew_min'),
                                        'crew_max': ship.get('crew_max'),
                                        'max_speed': ship.get('scm_speed'),
                                        'cargo_capacity': ship.get('cargo'),
                                        'description': ship.get('description'),
                                        'image_url': ship.get('media', {}).get('images', {}).get('top_down'),
                                        'store_url': ship.get('url'),
                                        'source': 'api'
                                    }
                                    ships.append(ship_info)
                                    
                                    if len(ships) >= limit:
                                        break
            
        except Exception as e:
            logger.error(f"❌ Error searching API ships: {e}")
        
        return ships
    
    def create_ship_embed(self, ship: Dict[str, Any]) -> discord.Embed:
        """Create a Discord embed for ship information"""
        
        name = ship.get('name', 'Unknown Ship')
        manufacturer = ship.get('manufacturer', 'Unknown')
        
        # Create embed with ship name and manufacturer
        embed = discord.Embed(
            title=f"🚀 {name}",
            description=f"**Manufacturer:** {manufacturer}",
            color=0x00D4FF  # Star Citizen blue
        )
        
        # Add ship image if available
        image_url = ship.get('image_url')
        if image_url:
            embed.set_image(url=image_url)
        
        # Add basic specifications
        specs = []
        if ship.get('size'):
            specs.append(f"**Size:** {ship['size']}")
        if ship.get('role'):
            specs.append(f"**Role:** {ship['role']}")
        if ship.get('focus'):
            specs.append(f"**Focus:** {ship['focus']}")
        
        if specs:
            embed.add_field(name="📋 Classification", value="\n".join(specs), inline=True)
        
        # Add physical dimensions
        dimensions = []
        if ship.get('length'):
            dimensions.append(f"**Length:** {ship['length']}m")
        if ship.get('beam'):
            dimensions.append(f"**Beam:** {ship['beam']}m")
        if ship.get('height'):
            dimensions.append(f"**Height:** {ship['height']}m")
        
        if dimensions:
            embed.add_field(name="📏 Dimensions", value="\n".join(dimensions), inline=True)
        
        # Add crew and performance
        performance = []
        if ship.get('crew_min') or ship.get('crew_max'):
            crew_text = f"{ship.get('crew_min', '?')}"
            if ship.get('crew_max') and ship.get('crew_max') != ship.get('crew_min'):
                crew_text += f" - {ship['crew_max']}"
            performance.append(f"**Crew:** {crew_text}")
        
        if ship.get('max_speed'):
            performance.append(f"**Max Speed:** {ship['max_speed']} m/s")
        if ship.get('cargo_capacity'):
            performance.append(f"**Cargo:** {ship['cargo_capacity']} SCU")
        
        if performance:
            embed.add_field(name="⚡ Performance", value="\n".join(performance), inline=True)
        
        # Add pricing information
        pricing = []
        if ship.get('price_pledge'):
            pricing.append(f"**Pledge:** ${ship['price_pledge']}")
        if ship.get('price_auec'):
            pricing.append(f"**aUEC:** {ship['price_auec']:,}")
        
        if pricing:
            embed.add_field(name="💰 Pricing", value="\n".join(pricing), inline=True)
        
        # Add description if available
        description = ship.get('description')
        if description and len(description) > 10:
            # Truncate long descriptions
            if len(description) > 200:
                description = description[:197] + "..."
            embed.add_field(name="📖 Description", value=description, inline=False)
        
        # Add footer with source
        source = ship.get('source', 'database')
        embed.set_footer(text=f"Data source: {source} • Star Citizen")
        
        return embed
    
    def create_ship_search_view(self, ships: List[Dict[str, Any]], query: str) -> discord.ui.View:
        """Create a view with buttons for multiple ship results"""
        
        class ShipSearchView(discord.ui.View):
            def __init__(self, ships_list: List[Dict[str, Any]]):
                super().__init__(timeout=300)
                self.ships = ships_list
                self.current_index = 0
                
                # Add navigation buttons if multiple ships
                if len(ships_list) > 1:
                    self.add_item(ShipNavigationSelect(ships_list))
                
                # Add external links
                ship = ships_list[0]
                if ship.get('wiki_url'):
                    self.add_item(discord.ui.Button(
                        label="Wiki Page",
                        style=discord.ButtonStyle.link,
                        url=ship['wiki_url'],
                        emoji="📖"
                    ))
                
                if ship.get('store_url'):
                    self.add_item(discord.ui.Button(
                        label="RSI Store",
                        style=discord.ButtonStyle.link,
                        url=ship['store_url'],
                        emoji="🛒"
                    ))
        
        class ShipNavigationSelect(discord.ui.Select):
            def __init__(self, ships_list: List[Dict[str, Any]]):
                self.ships = ships_list
                
                options = []
                for i, ship in enumerate(ships_list[:25]):  # Discord limit
                    name = ship.get('name', f'Ship {i+1}')
                    manufacturer = ship.get('manufacturer', 'Unknown')
                    label = f"{name}"
                    if manufacturer != 'Unknown':
                        label += f" ({manufacturer})"
                    
                    # Truncate if too long
                    if len(label) > 100:
                        label = label[:97] + "..."
                    
                    options.append(discord.SelectOption(
                        label=label,
                        value=str(i),
                        description=ship.get('role', 'Star Citizen Ship')[:100]
                    ))
                
                super().__init__(
                    placeholder="Select a ship to view details...",
                    options=options
                )
            
            async def callback(self, interaction: discord.Interaction):
                try:
                    index = int(self.values[0])
                    ship = self.ships[index]
                    
                    embed = RSIShipDatabase().create_ship_embed(ship)
                    
                    # Update view with new ship's links
                    view = discord.ui.View(timeout=300)
                    view.add_item(self)
                    
                    if ship.get('wiki_url'):
                        view.add_item(discord.ui.Button(
                            label="Wiki Page",
                            style=discord.ButtonStyle.link,
                            url=ship['wiki_url'],
                            emoji="📖"
                        ))
                    
                    if ship.get('store_url'):
                        view.add_item(discord.ui.Button(
                            label="RSI Store",
                            style=discord.ButtonStyle.link,
                            url=ship['store_url'],
                            emoji="🛒"
                        ))
                    
                    await interaction.response.edit_message(embed=embed, view=view)
                    
                except Exception as e:
                    logger.error(f"❌ Error in ship navigation: {e}")
                    await interaction.response.send_message(
                        "❌ Error loading ship details.", ephemeral=True
                    )
        
        return ShipSearchView(ships)

# Global instance
rsi_ship_db = RSIShipDatabase()