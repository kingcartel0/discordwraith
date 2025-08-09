#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
from datetime import datetime, timezone
import aiohttp
import psycopg2
from utils.crystal_clear_world_map import CrystalClearWorldMapGenerator
from dotenv import load_dotenv
import base64

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WorldMapService:
    """Service to generate and manage world maps for city monitoring"""
    
    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.getenv('DATABASE_URL')
        self.guild_id = 872042429472178208
        self.channel_id = 1373451738379583529  # City monitor channel
        self.world_map_generator = CrystalClearWorldMapGenerator()
        self.cache = {}  # Cache generated maps
        
        # Cities list - matches city monitor
        self.cities = [
            {'name': 'São Paulo', 'timezone': 'America/Sao_Paulo'},
            {'name': 'New York', 'timezone': 'America/New_York'},
            {'name': 'London', 'timezone': 'Europe/London'},
            {'name': 'Tokyo', 'timezone': 'Asia/Tokyo'},
            {'name': 'Paris', 'timezone': 'Europe/Paris'},
            {'name': 'Sydney', 'timezone': 'Australia/Sydney'},
            {'name': 'Berlin', 'timezone': 'Europe/Berlin'},
            {'name': 'Dubai', 'timezone': 'Asia/Dubai'},
            {'name': 'Singapore', 'timezone': 'Asia/Singapore'},
            {'name': 'Hong Kong', 'timezone': 'Asia/Hong_Kong'},
            {'name': 'Los Angeles', 'timezone': 'America/Los_Angeles'},
            {'name': 'Moscow', 'timezone': 'Europe/Moscow'},
            {'name': 'Toronto', 'timezone': 'America/Toronto'},
            {'name': 'Mexico City', 'timezone': 'America/Mexico_City'},
            {'name': 'Mumbai', 'timezone': 'Asia/Kolkata'},
            {'name': 'Istanbul', 'timezone': 'Europe/Istanbul'},
            {'name': 'Bangkok', 'timezone': 'Asia/Bangkok'},
            {'name': 'Cape Town', 'timezone': 'Africa/Johannesburg'},
            {'name': 'Seoul', 'timezone': 'Asia/Seoul'},
            {'name': 'Lagos', 'timezone': 'Africa/Lagos'},
            {'name': 'Buenos Aires', 'timezone': 'America/Argentina/Buenos_Aires'}
        ]
    
    def get_current_city_info(self):
        """Get current city and time info from database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT current_city_index FROM city_monitor_status
                WHERE guild_id = %s AND channel_id = %s
            """, (self.guild_id, self.channel_id))
            
            result = cur.fetchone()
            conn.close()
            
            if result:
                city_index = result[0]
                city = self.cities[city_index]
                
                # Get current time for this city
                from zoneinfo import ZoneInfo
                try:
                    tz = ZoneInfo(city['timezone'])
                    local_time = datetime.now(tz)
                    hour = local_time.hour
                    is_daytime = 6 <= hour < 18
                    
                    return city['name'], is_daytime
                except Exception as e:
                    logger.error(f"Error getting time for {city['name']}: {e}")
                    return city['name'], True  # Default to daytime
            else:
                # Default fallback
                return 'Paris', False
                
        except Exception as e:
            logger.error(f"Error getting current city info: {e}")
            return 'Paris', False
    
    def generate_current_world_map(self):
        """Generate world map for current city"""
        try:
            city_name, is_daytime = self.get_current_city_info()
            
            # Check cache first
            cache_key = f"{city_name}_{is_daytime}"
            if cache_key in self.cache:
                logger.info(f"📸 Using cached world map for {city_name} ({'day' if is_daytime else 'night'})")
                return self.cache[cache_key]
            
            # Generate new map with AI enhancement
            logger.info(f"🗺️ Generating crystal-clear AI-enhanced world map for {city_name} ({'day' if is_daytime else 'night'})")
            import asyncio
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            map_data = loop.run_until_complete(
                self.world_map_generator.create_world_map(city_name, is_daytime, None)
            )
            
            if map_data:
                # Cache the result (limit cache size)
                if len(self.cache) > 50:  # Clear cache if too large
                    self.cache.clear()
                self.cache[cache_key] = map_data
                
                logger.info(f"✅ Generated world map for {city_name}, size: {len(map_data)} bytes")
                return map_data
            else:
                logger.error(f"❌ Failed to generate world map for {city_name}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error generating world map: {e}")
            return None
    
    def save_world_map_file(self):
        """Save current world map to file for web serving"""
        try:
            map_data = self.generate_current_world_map()
            if map_data:
                # Save to public directory for web serving
                os.makedirs('public/maps', exist_ok=True)
                map_path = 'public/maps/current_world_map.png'
                
                with open(map_path, 'wb') as f:
                    f.write(map_data)
                
                logger.info(f"✅ Saved world map to {map_path}")
                return map_path
            else:
                logger.error("❌ No map data to save")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error saving world map: {e}")
            return None

    def get_world_map_data_url(self):
        """Get world map as base64 data URL for embedding"""
        try:
            map_data = self.generate_current_world_map()
            if map_data:
                # Convert to base64 data URL
                b64_data = base64.b64encode(map_data).decode('utf-8')
                data_url = f"data:image/png;base64,{b64_data}"
                return data_url
            else:
                return None
                
        except Exception as e:
            logger.error(f"❌ Error creating data URL: {e}")
            return None

# Standalone function for web server integration
def get_current_world_map():
    """Function to be called from web server to get current world map"""
    try:
        service = WorldMapService(None)  # No bot needed for map generation
        return service.generate_current_world_map()
    except Exception as e:
        logger.error(f"❌ Error in get_current_world_map: {e}")
        return None

if __name__ == "__main__":
    # Generate world map and output as binary data
    import sys
    
    try:
        service = WorldMapService(None)
        map_data = service.generate_current_world_map()
        if map_data:
            # Output binary data to stdout for web server
            sys.stdout.buffer.write(map_data)
            sys.stdout.buffer.flush()
        else:
            sys.stderr.write("Failed to generate world map\n")
            sys.exit(1)
    except Exception as e:
        sys.stderr.write(f"Error: {e}\n")
        sys.exit(1)