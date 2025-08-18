#!/usr/bin/env python3
"""
Star Citizen Tools Pledge Vehicles Scraper
Scrapes all vehicles from https://starcitizen.tools/List_of_pledge_vehicles
Adds comprehensive vehicle data to the rsi_comprehensive_ships database
"""

import requests
import asyncio
import json
import logging
import re
from typing import Dict, List, Any, Optional
from bs4 import BeautifulSoup
import asyncpg
import os

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class StarCitizenToolsPledgeScraper:
    """Scraper for Star Citizen Tools pledge vehicles list"""
    
    def __init__(self):
        self.base_url = "https://starcitizen.tools"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        logger.info("🚀 Star Citizen Tools Pledge Scraper initialized")
    
    def scrape_pledge_vehicles_page(self) -> List[Dict[str, Any]]:
        """Scrape the main pledge vehicles list page"""
        try:
            url = "https://starcitizen.tools/List_of_pledge_vehicles"
            logger.info(f"📄 Scraping pledge vehicles from: {url}")
            
            response = self.session.get(url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            vehicles = []
            
            # Find the main content table
            tables = soup.find_all('table', class_='wikitable')
            
            for table in tables:
                rows = table.find_all('tr')[1:]  # Skip header row
                
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 6:
                        vehicle_data = self.parse_vehicle_row(cells)
                        if vehicle_data:
                            vehicles.append(vehicle_data)
            
            logger.info(f"✅ Scraped {len(vehicles)} vehicles from pledge list")
            return vehicles
            
        except Exception as e:
            logger.error(f"❌ Error scraping pledge vehicles page: {e}")
            return []
    
    def parse_vehicle_row(self, cells) -> Optional[Dict[str, Any]]:
        """Parse a vehicle row from the table"""
        try:
            # Skip first cell (image), get name from second cell
            if len(cells) < 2:
                return None
                
            name_cell = cells[1]  # Name is in second column
            name_link = name_cell.find('a')
            if not name_link:
                return None
            
            vehicle_name = name_link.get_text().strip()
            vehicle_url = name_link.get('href', '')
            
            # Make URL absolute
            if vehicle_url.startswith('/'):
                vehicle_url = self.base_url + vehicle_url
            
            # Extract manufacturer (3rd column)
            manufacturer = cells[2].get_text().strip() if len(cells) > 2 else "Unknown"
            
            # Extract role/focus (4th column)
            role = cells[3].get_text().strip() if len(cells) > 3 else ""
            
            # Extract size (5th column)
            size = cells[4].get_text().strip() if len(cells) > 4 else ""
            
            # Extract production state (6th column)
            status = cells[5].get_text().strip() if len(cells) > 5 else ""
            
            # Extract price (8th column)
            price_text = cells[7].get_text().strip() if len(cells) > 7 else ""
            price_usd = self.extract_price(price_text)
            flight_ready = "flight ready" in status.lower()
            concept = "concept" in status.lower()
            
            # Determine if it's a ship or vehicle
            vehicle_type = "Vehicle" if any(keyword in vehicle_name.lower() for keyword in 
                                         ['rover', 'bike', 'cyclone', 'ptv', 'tank', 'nova']) else "Ship"
            
            vehicle_data = {
                'ship_id': f"scraped_{vehicle_name.lower().replace(' ', '_').replace('-', '_')}",
                'name': vehicle_name,
                'manufacturer': manufacturer,
                'focus': role,
                'role': role,
                'size': size,
                'type': vehicle_type,
                'description': f"Scraped from Star Citizen Tools - {role}",
                'price_usd': price_usd,
                'availability': status,
                'concept': concept,
                'flight_ready': flight_ready,
                'wiki_url': vehicle_url,
                'store_url': '',  # Will be populated later if found
                'primary_image_url': '',  # Will be populated from wiki page
            }
            
            logger.info(f"📋 Parsed vehicle: {vehicle_name} ({manufacturer}) - {role}")
            return vehicle_data
            
        except Exception as e:
            logger.warning(f"⚠️ Error parsing vehicle row: {e}")
            return None
    
    def extract_price(self, price_text: str) -> Optional[float]:
        """Extract USD price from price text"""
        try:
            # Look for patterns like $XXX, USD XXX, etc.
            price_match = re.search(r'\$?(\d+(?:,\d{3})*(?:\.\d{2})?)', price_text.replace(',', ''))
            if price_match:
                return float(price_match.group(1).replace(',', ''))
        except:
            pass
        return None
    
    def get_vehicle_details(self, vehicle_url: str) -> Dict[str, Any]:
        """Get additional details from individual vehicle wiki page"""
        try:
            logger.info(f"🔍 Getting details from: {vehicle_url}")
            
            response = self.session.get(vehicle_url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            details = {}
            
            # Get main image
            main_image = soup.find('img', class_='thumbimage')
            if main_image:
                image_src = main_image.get('src', '')
                if image_src.startswith('/'):
                    image_src = self.base_url + image_src
                details['primary_image_url'] = image_src
            
            # Get description from first paragraph
            content_div = soup.find('div', class_='mw-parser-output')
            if content_div:
                first_p = content_div.find('p')
                if first_p:
                    description = first_p.get_text().strip()
                    if len(description) > 50:  # Only use if substantial
                        details['description'] = description[:500]
            
            # Look for specifications table
            spec_tables = soup.find_all('table', class_='wikitable')
            for table in spec_tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        key = cells[0].get_text().strip().lower()
                        value = cells[1].get_text().strip()
                        
                        if 'length' in key and 'm' in value:
                            details['length'] = self.extract_number(value)
                        elif 'beam' in key or 'width' in key and 'm' in value:
                            details['beam'] = self.extract_number(value)
                        elif 'height' in key and 'm' in value:
                            details['height'] = self.extract_number(value)
                        elif 'crew' in key and 'min' not in key:
                            crew_match = re.search(r'(\d+)', value)
                            if crew_match:
                                details['crew_max'] = int(crew_match.group(1))
                                details['crew_min'] = 1
                        elif 'cargo' in key:
                            details['cargo_capacity'] = self.extract_number(value)
            
            return details
            
        except Exception as e:
            logger.warning(f"⚠️ Error getting vehicle details: {e}")
            return {}
    
    def extract_number(self, text: str) -> Optional[float]:
        """Extract first number from text"""
        try:
            match = re.search(r'(\d+(?:\.\d+)?)', text.replace(',', ''))
            if match:
                return float(match.group(1))
        except:
            pass
        return None
    
    async def save_vehicles_to_database(self, vehicles: List[Dict[str, Any]]) -> bool:
        """Save scraped vehicles to the comprehensive ships database"""
        try:
            database_url = os.getenv('DATABASE_URL')
            if not database_url:
                logger.error("❌ DATABASE_URL not found")
                return False
            
            conn = await asyncpg.connect(database_url)
            
            added_count = 0
            updated_count = 0
            
            for vehicle in vehicles:
                try:
                    # Check if vehicle already exists
                    existing_query = """
                        SELECT id FROM rsi_comprehensive_ships 
                        WHERE ship_id = $1 OR name ILIKE $2
                    """
                    existing = await conn.fetchrow(existing_query, 
                        vehicle['ship_id'], 
                        f"%{vehicle['name']}%"
                    )
                    
                    if existing:
                        # Update existing vehicle
                        update_query = """
                            UPDATE rsi_comprehensive_ships 
                            SET manufacturer = $1, focus = $2, role = $3, size = $4, 
                                type = $5, description = $6, price_usd = $7, 
                                availability = $8, concept = $9, flight_ready = $10,
                                primary_image_url = $11, last_updated = CURRENT_TIMESTAMP
                            WHERE id = $12
                        """
                        await conn.execute(update_query, 
                            vehicle['manufacturer'], vehicle['focus'], vehicle['role'],
                            vehicle['size'], vehicle['type'], vehicle['description'],
                            vehicle['price_usd'], vehicle['availability'], 
                            vehicle['concept'], vehicle['flight_ready'],
                            vehicle.get('primary_image_url', ''), existing['id']
                        )
                        updated_count += 1
                        logger.info(f"🔄 Updated: {vehicle['name']}")
                    else:
                        # Insert new vehicle
                        insert_query = """
                            INSERT INTO rsi_comprehensive_ships 
                            (ship_id, name, manufacturer, focus, role, size, type, 
                             description, price_usd, availability, concept, flight_ready,
                             length, beam, height, crew_min, crew_max, cargo_capacity,
                             primary_image_url, created_at, last_updated)
                            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, 
                                    $13, $14, $15, $16, $17, $18, $19, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                        """
                        await conn.execute(insert_query, 
                            vehicle['ship_id'], vehicle['name'], vehicle['manufacturer'],
                            vehicle['focus'], vehicle['role'], vehicle['size'], vehicle['type'],
                            vehicle['description'], vehicle['price_usd'], vehicle['availability'],
                            vehicle['concept'], vehicle['flight_ready'],
                            vehicle.get('length'), vehicle.get('beam'), vehicle.get('height'),
                            vehicle.get('crew_min'), vehicle.get('crew_max'), 
                            vehicle.get('cargo_capacity'), vehicle.get('primary_image_url', '')
                        )
                        added_count += 1
                        logger.info(f"✅ Added: {vehicle['name']} ({vehicle['manufacturer']})")
                        
                except Exception as e:
                    logger.error(f"❌ Error saving vehicle {vehicle.get('name', 'Unknown')}: {e}")
                    continue
            
            await conn.close()
            logger.info(f"🎉 Database update completed: {added_count} added, {updated_count} updated")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error saving vehicles to database: {e}")
            return False
    
    async def run_full_scrape(self):
        """Run the complete scraping process"""
        logger.info("🚀 Starting comprehensive Star Citizen Tools pledge vehicles scrape...")
        
        # Step 1: Scrape main pledge vehicles page
        vehicles = self.scrape_pledge_vehicles_page()
        
        if not vehicles:
            logger.error("❌ No vehicles found from main page")
            return
        
        # Step 2: Get additional details for each vehicle
        logger.info(f"🔍 Getting detailed information for {len(vehicles)} vehicles...")
        
        enhanced_vehicles = []
        for i, vehicle in enumerate(vehicles):
            logger.info(f"📄 Processing {i+1}/{len(vehicles)}: {vehicle['name']}")
            
            # Get additional details from wiki page
            if vehicle.get('wiki_url'):
                details = self.get_vehicle_details(vehicle['wiki_url'])
                vehicle.update(details)
            
            enhanced_vehicles.append(vehicle)
            
            # Add small delay to be respectful
            await asyncio.sleep(0.5)
        
        # Step 3: Save to database
        logger.info("💾 Saving vehicles to database...")
        success = await self.save_vehicles_to_database(enhanced_vehicles)
        
        if success:
            logger.info(f"🎉 Successfully scraped and saved {len(enhanced_vehicles)} vehicles!")
            
            # Show final statistics
            conn = await asyncpg.connect(os.getenv('DATABASE_URL'))
            total_count = await conn.fetchval("SELECT COUNT(*) FROM rsi_comprehensive_ships")
            await conn.close()
            logger.info(f"📊 Total vehicles in database: {total_count}")
        else:
            logger.error("❌ Failed to save vehicles to database")

async def main():
    """Main execution function"""
    scraper = StarCitizenToolsPledgeScraper()
    await scraper.run_full_scrape()

if __name__ == "__main__":
    asyncio.run(main())