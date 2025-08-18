#!/usr/bin/env python3
"""
Comprehensive Star Citizen Tools Pledge Vehicles Scraper
Scrapes ALL vehicles from the complete pledge vehicles table including pagination
"""

import requests
import asyncio
import json
import logging
import re
import time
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

class ComprehensivePledgeVehiclesScraper:
    """Complete scraper for all Star Citizen pledge vehicles"""
    
    def __init__(self):
        self.base_url = "https://starcitizen.tools"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        logger.info("🚀 Comprehensive Pledge Vehicles Scraper initialized")
    
    def scrape_all_pledge_vehicles(self) -> List[Dict[str, Any]]:
        """Scrape all vehicles from the complete pledge vehicles table"""
        try:
            url = "https://starcitizen.tools/List_of_pledge_vehicles"
            logger.info(f"📄 Scraping all pledge vehicles from: {url}")
            
            response = self.session.get(url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            vehicles = []
            
            # Find the main DataTable
            table = soup.find('table', {'id': 'pledgevehiclestable'})
            if not table:
                # Fallback to any wikitable
                table = soup.find('table', class_='wikitable')
            
            if not table:
                logger.error("❌ Could not find pledge vehicles table")
                return []
            
            # Get all rows except header
            rows = table.find('tbody').find_all('tr') if table.find('tbody') else table.find_all('tr')[1:]
            
            logger.info(f"📊 Found {len(rows)} vehicle rows in table")
            
            for row_index, row in enumerate(rows):
                try:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 6:  # Minimum required columns
                        vehicle_data = self.parse_pledge_vehicle_row(cells, row_index + 1)
                        if vehicle_data:
                            vehicles.append(vehicle_data)
                except Exception as e:
                    logger.warning(f"⚠️ Error parsing row {row_index + 1}: {e}")
                    continue
            
            logger.info(f"✅ Successfully parsed {len(vehicles)} vehicles from pledge table")
            return vehicles
            
        except Exception as e:
            logger.error(f"❌ Error scraping pledge vehicles: {e}")
            return []
    
    def parse_pledge_vehicle_row(self, cells, row_num: int) -> Optional[Dict[str, Any]]:
        """Parse a single vehicle row from the pledge table"""
        try:
            # Table structure based on the HTML:
            # 0: Image, 1: Name, 2: Manufacturer, 3: Role, 4: Size, 5: Production State
            # 6: Pledge Availability, 7: Pledge $, 8: Orig pledge $, 9: Warbond $, etc.
            
            if len(cells) < 6:
                logger.warning(f"⚠️ Row {row_num}: Not enough cells ({len(cells)})")
                return None
            
            # Extract vehicle name (column 1)
            name_cell = cells[1]
            name_link = name_cell.find('a')
            if not name_link:
                logger.warning(f"⚠️ Row {row_num}: No name link found")
                return None
            
            vehicle_name = name_link.get_text().strip()
            vehicle_url = name_link.get('href', '')
            
            if not vehicle_name:
                logger.warning(f"⚠️ Row {row_num}: Empty vehicle name")
                return None
            
            # Make URL absolute
            if vehicle_url.startswith('/'):
                vehicle_url = self.base_url + vehicle_url
            
            # Extract manufacturer (column 2)
            manufacturer = cells[2].get_text().strip() if len(cells) > 2 else "Unknown"
            
            # Extract role/focus (column 3)
            role = cells[3].get_text().strip() if len(cells) > 3 else ""
            
            # Extract size (column 4)
            size = cells[4].get_text().strip() if len(cells) > 4 else ""
            
            # Extract production state (column 5)
            production_state = cells[5].get_text().strip() if len(cells) > 5 else ""
            
            # Extract pledge availability (column 6)
            availability = cells[6].get_text().strip() if len(cells) > 6 else ""
            
            # Extract current price (column 7)
            current_price = self.extract_price(cells[7].get_text().strip()) if len(cells) > 7 else None
            
            # Extract original price (column 8)
            original_price = self.extract_price(cells[8].get_text().strip()) if len(cells) > 8 else None
            
            # Determine status flags
            flight_ready = "flight ready" in production_state.lower()
            concept = "concept" in production_state.lower()
            in_production = "production" in production_state.lower()
            
            # Determine vehicle type
            is_vehicle = any(keyword in vehicle_name.lower() for keyword in 
                           ['rover', 'bike', 'cyclone', 'ptv', 'tank', 'nova', 'atls', 'suit'])
            vehicle_type = "Vehicle" if is_vehicle else "Ship"
            
            # Extract specs if available (columns 13+ are specs)
            length = self.extract_measurement(cells[13].get_text()) if len(cells) > 13 else None
            width = self.extract_measurement(cells[14].get_text()) if len(cells) > 14 else None
            height = self.extract_measurement(cells[15].get_text()) if len(cells) > 15 else None
            crew_min = self.extract_number(cells[17].get_text()) if len(cells) > 17 else None
            crew_max = self.extract_number(cells[18].get_text()) if len(cells) > 18 else None
            cargo = self.extract_number(cells[19].get_text()) if len(cells) > 19 else None
            
            vehicle_data = {
                'ship_id': f"pledge_{vehicle_name.lower().replace(' ', '_').replace('-', '_')}",
                'name': vehicle_name,
                'manufacturer': manufacturer,
                'focus': role,
                'role': role,
                'size': size,
                'type': vehicle_type,
                'description': f"Pledge vehicle from Star Citizen Tools - {role}",
                'price_usd': current_price or original_price,
                'original_price_usd': original_price,
                'availability': availability,
                'production_state': production_state,
                'concept': concept,
                'flight_ready': flight_ready,
                'in_production': in_production,
                'wiki_url': vehicle_url,
                'length': length,
                'beam': width,
                'height': height,
                'crew_min': crew_min,
                'crew_max': crew_max,
                'cargo_capacity': cargo,
                'primary_image_url': '',  # Will be populated from wiki page if needed
            }
            
            logger.info(f"📋 Row {row_num}: {vehicle_name} ({manufacturer}) - {role} - ${current_price or original_price or 'N/A'}")
            return vehicle_data
            
        except Exception as e:
            logger.warning(f"⚠️ Row {row_num}: Error parsing vehicle row: {e}")
            return None
    
    def extract_price(self, price_text: str) -> Optional[float]:
        """Extract USD price from price text"""
        try:
            if not price_text or price_text.strip() == '':
                return None
            # Look for patterns like $XXX, USD XXX, etc.
            price_match = re.search(r'\$?\s*(\d+(?:,\d{3})*(?:\.\d{2})?)', price_text.replace(',', ''))
            if price_match:
                return float(price_match.group(1).replace(',', ''))
        except:
            pass
        return None
    
    def extract_measurement(self, text: str) -> Optional[float]:
        """Extract measurement in meters"""
        try:
            if not text:
                return None
            # Look for number followed by 'm' 
            match = re.search(r'(\d+(?:\.\d+)?)\s*m', text.replace(',', ''))
            if match:
                return float(match.group(1))
        except:
            pass
        return None
    
    def extract_number(self, text: str) -> Optional[int]:
        """Extract first number from text"""
        try:
            if not text:
                return None
            match = re.search(r'(\d+)', text.replace(',', ''))
            if match:
                return int(match.group(1))
        except:
            pass
        return None
    
    async def save_vehicles_to_database(self, vehicles: List[Dict[str, Any]]) -> bool:
        """Save all vehicles to the comprehensive ships database"""
        try:
            database_url = os.getenv('DATABASE_URL')
            if not database_url:
                logger.error("❌ DATABASE_URL not found")
                return False
            
            conn = await asyncpg.connect(database_url)
            
            added_count = 0
            updated_count = 0
            skipped_count = 0
            
            for vehicle in vehicles:
                try:
                    # Check if vehicle already exists (more comprehensive check)
                    existing_query = """
                        SELECT id FROM rsi_comprehensive_ships 
                        WHERE ship_id = $1 OR LOWER(name) = LOWER($2)
                        OR (LOWER(name) LIKE LOWER($3) AND manufacturer = $4)
                    """
                    existing = await conn.fetchrow(existing_query, 
                        vehicle['ship_id'], 
                        vehicle['name'],
                        f"%{vehicle['name'].split()[0]}%",  # Check partial name match
                        vehicle['manufacturer']
                    )
                    
                    if existing:
                        # Update existing vehicle with new data
                        update_query = """
                            UPDATE rsi_comprehensive_ships 
                            SET manufacturer = $1, focus = $2, role = $3, size = $4, 
                                type = $5, description = $6, price_usd = COALESCE($7, price_usd), 
                                availability = $8, concept = $9, flight_ready = $10,
                                length = COALESCE($11, length), beam = COALESCE($12, beam), 
                                height = COALESCE($13, height), crew_min = COALESCE($14, crew_min), 
                                crew_max = COALESCE($15, crew_max), cargo_capacity = COALESCE($16, cargo_capacity),
                                last_updated = CURRENT_TIMESTAMP
                            WHERE id = $17
                        """
                        await conn.execute(update_query, 
                            vehicle['manufacturer'], vehicle['focus'], vehicle['role'],
                            vehicle['size'], vehicle['type'], vehicle['description'],
                            vehicle['price_usd'], vehicle['availability'], 
                            vehicle['concept'], vehicle['flight_ready'],
                            vehicle.get('length'), vehicle.get('beam'), vehicle.get('height'),
                            vehicle.get('crew_min'), vehicle.get('crew_max'), 
                            vehicle.get('cargo_capacity'), existing['id']
                        )
                        updated_count += 1
                        logger.info(f"🔄 Updated: {vehicle['name']} ({vehicle['manufacturer']})")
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
                        logger.info(f"✅ Added: {vehicle['name']} ({vehicle['manufacturer']}) - ${vehicle.get('price_usd', 'N/A')}")
                        
                except Exception as e:
                    logger.error(f"❌ Error saving vehicle {vehicle.get('name', 'Unknown')}: {e}")
                    skipped_count += 1
                    continue
            
            await conn.close()
            logger.info(f"🎉 Database update completed: {added_count} added, {updated_count} updated, {skipped_count} skipped")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error saving vehicles to database: {e}")
            return False
    
    async def run_comprehensive_scrape(self):
        """Run the complete comprehensive scraping process"""
        logger.info("🚀 Starting comprehensive Star Citizen pledge vehicles scrape...")
        
        # Get all vehicles from the table
        vehicles = self.scrape_all_pledge_vehicles()
        
        if not vehicles:
            logger.error("❌ No vehicles found from pledge table")
            return
        
        logger.info(f"📊 Found {len(vehicles)} total vehicles to process")
        
        # Save to database
        logger.info("💾 Saving all vehicles to database...")
        success = await self.save_vehicles_to_database(vehicles)
        
        if success:
            logger.info(f"🎉 Successfully scraped and saved {len(vehicles)} vehicles!")
            
            # Show final statistics
            conn = await asyncpg.connect(os.getenv('DATABASE_URL'))
            total_count = await conn.fetchval("SELECT COUNT(*) FROM rsi_comprehensive_ships")
            manufacturer_counts = await conn.fetch("""
                SELECT manufacturer, COUNT(*) as count 
                FROM rsi_comprehensive_ships 
                GROUP BY manufacturer 
                ORDER BY count DESC 
                LIMIT 5
            """)
            await conn.close()
            
            logger.info(f"📊 Total vehicles in database: {total_count}")
            logger.info("🏭 Top manufacturers:")
            for row in manufacturer_counts:
                logger.info(f"   {row['manufacturer']}: {row['count']} vehicles")
        else:
            logger.error("❌ Failed to save vehicles to database")

async def main():
    """Main execution function"""
    scraper = ComprehensivePledgeVehiclesScraper()
    await scraper.run_comprehensive_scrape()

if __name__ == "__main__":
    asyncio.run(main())