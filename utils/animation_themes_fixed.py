"""
Fixed version of animation themes with proper background image key handling
"""
import os
import psycopg2
import aiohttp
import io
import random
from PIL import Image
from typing import Dict, List, Optional, Tuple

class AnimationThemeManager:
    def __init__(self):
        self.themes_cache = {}
        self.default_theme = {
            'name': 'Default',
            'background_image': None,
            'background_image_url': None,
            'background_color': (25, 30, 40, 255),
            'overlay_opacity': 0.7,
            'border_color': (255, 255, 255, 255),
            'winning_indicator_color': (255, 215, 0, 255)
        }
        self.init_database()
    
    def init_database(self):
        """Initialize the animation themes database"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            # Create animation themes table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS animation_themes (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    theme_name VARCHAR(100) NOT NULL,
                    background_image_url TEXT,
                    background_color VARCHAR(20) DEFAULT '25,30,40,255',
                    overlay_opacity DECIMAL(3,2) DEFAULT 0.7,
                    border_color VARCHAR(20) DEFAULT '255,255,255,255',
                    winning_indicator_color VARCHAR(20) DEFAULT '255,215,0,255',
                    is_active BOOLEAN DEFAULT FALSE,
                    enabled BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id, theme_name)
                )
            ''')
            
            # Create settings table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS animation_theme_settings (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL UNIQUE,
                    random_theme_cycling BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            conn.close()
            print("✅ Animation themes database initialized successfully")
            
        except Exception as e:
            print(f"❌ Error initializing animation themes database: {e}")
    
    async def get_active_theme(self, guild_id: int) -> Dict:
        """Get the active theme for a guild"""
        # Check cache first
        cache_key = f"active_theme_{guild_id}"
        if cache_key in self.themes_cache:
            return self.themes_cache[cache_key]
        
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT theme_name, background_image_url, background_color, 
                       overlay_opacity, border_color, winning_indicator_color
                FROM animation_themes 
                WHERE guild_id = %s AND is_active = TRUE
                ORDER BY updated_at DESC
                LIMIT 1
            ''', (guild_id,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                theme = {
                    'name': result[0],
                    'background_image': result[1],
                    'background_image_url': result[1],
                    'background_color': self.parse_color(result[2]),
                    'overlay_opacity': result[3],
                    'border_color': self.parse_color(result[4]),
                    'winning_indicator_color': self.parse_color(result[5])
                }
                
                # Cache the result
                self.themes_cache[cache_key] = theme
                return theme
            else:
                # Return default theme if no active theme found
                return self.default_theme
                
        except Exception as e:
            print(f"❌ Error getting active theme: {e}")
            return self.default_theme
    
    async def get_enabled_themes(self, guild_id: int) -> List[Dict]:
        """Get all enabled themes for a guild"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT theme_name, background_image_url, background_color, overlay_opacity, 
                       border_color, winning_indicator_color, is_active
                FROM animation_themes 
                WHERE guild_id = %s AND enabled = TRUE
                ORDER BY theme_name
            ''', (guild_id,))
            
            results = cursor.fetchall()
            conn.close()
            
            themes = []
            for result in results:
                theme = {
                    'name': result[0],
                    'background_image': result[1],
                    'background_image_url': result[1],
                    'background_color': self.parse_color(result[2]),
                    'overlay_opacity': result[3],
                    'border_color': self.parse_color(result[4]),
                    'winning_indicator_color': self.parse_color(result[5]),
                    'is_active': result[6]
                }
                themes.append(theme)
            
            return themes
            
        except Exception as e:
            print(f"❌ Error getting enabled themes: {e}")
            return []
    
    async def get_random_theme_for_lootbox(self, guild_id: int) -> Dict:
        """Get a random theme for lootbox opening (if random cycling is enabled)"""
        print(f"DEBUG: get_random_theme_for_lootbox called for guild {guild_id}")
        try:
            # Check if random cycling is enabled
            print(f"DEBUG: Checking random cycling setting for guild {guild_id}")
            random_cycling_enabled = await self.get_random_theme_cycling_setting(guild_id)
            print(f"DEBUG: Random cycling enabled: {random_cycling_enabled}")
            
            if not random_cycling_enabled:
                # Return the current active theme
                print(f"DEBUG: Random cycling disabled, returning active theme")
                return await self.get_active_theme(guild_id)
            
            # Get all enabled themes
            print(f"DEBUG: Getting enabled themes for guild {guild_id}")
            enabled_themes = await self.get_enabled_themes(guild_id)
            print(f"DEBUG: Found {len(enabled_themes)} enabled themes")
            
            if not enabled_themes:
                print(f"DEBUG: No enabled themes found for guild {guild_id}, using default")
                return self.default_theme
            
            # Select a random theme
            random_theme = random.choice(enabled_themes)
            print(f"DEBUG: Random theme cycling enabled - selected '{random_theme['name']}' for guild {guild_id}")
            
            return random_theme
            
        except Exception as e:
            print(f"❌ Error getting random theme for lootbox: {e}")
            import traceback
            traceback.print_exc()
            # Fallback to active theme
            return await self.get_active_theme(guild_id)
    
    async def get_random_theme_cycling_setting(self, guild_id: int) -> bool:
        """Get the random theme cycling setting for a guild"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT random_theme_cycling FROM animation_theme_settings 
                WHERE guild_id = %s
            ''', (guild_id,))
            
            result = cursor.fetchone()
            conn.close()
            
            return result[0] if result else False
            
        except Exception as e:
            print(f"❌ Error getting random theme cycling setting: {e}")
            return False
    
    def parse_color(self, color_str: str) -> Tuple[int, int, int, int]:
        """Parse color string to RGBA tuple"""
        try:
            parts = color_str.split(',')
            return tuple(int(part.strip()) for part in parts)
        except (ValueError, AttributeError):
            return (25, 30, 40, 255)  # Default color
    
    async def download_background_image(self, url: str, target_size: Tuple[int, int] = (1000, 250)) -> Optional[Image.Image]:
        """Download and prepare a background image for the animation"""
        try:
            print(f"DEBUG: Downloading background image from: {url}")
            timeout = aiohttp.ClientTimeout(total=15)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url) as response:
                    print(f"DEBUG: HTTP response status: {response.status}")
                    if response.status == 200:
                        image_data = await response.read()
                        print(f"DEBUG: Downloaded {len(image_data)} bytes")
                        img = Image.open(io.BytesIO(image_data))
                        print(f"DEBUG: Image loaded, size: {img.size}, mode: {img.mode}")
                        
                        # Convert to RGBA if needed
                        if img.mode != 'RGBA':
                            img = img.convert('RGBA')
                            print(f"DEBUG: Converted to RGBA mode")
                        
                        # Resize to fit the animation dimensions while maintaining aspect ratio
                        img = self.resize_and_crop_to_fit(img, target_size)
                        print(f"DEBUG: Resized to target size: {img.size}")
                        
                        return img
            print(f"DEBUG: HTTP request failed with status: {response.status}")
            return None
        except Exception as e:
            print(f"❌ Error downloading background image: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def resize_and_crop_to_fit(self, img: Image.Image, target_size: Tuple[int, int]) -> Image.Image:
        """Resize and crop image to fit target size without going out of bounds"""
        target_width, target_height = target_size
        img_width, img_height = img.size
        
        # Calculate the aspect ratios
        target_ratio = target_width / target_height
        img_ratio = img_width / img_height
        
        if img_ratio > target_ratio:
            # Image is wider, crop the sides
            new_width = int(img_height * target_ratio)
            left = (img_width - new_width) // 2
            img = img.crop((left, 0, left + new_width, img_height))
        else:
            # Image is taller, crop the top/bottom
            new_height = int(img_width / target_ratio)
            top = (img_height - new_height) // 2
            img = img.crop((0, top, img_width, top + new_height))
        
        # Resize to exact target size
        img = img.resize(target_size, Image.Resampling.LANCZOS)
        
        return img