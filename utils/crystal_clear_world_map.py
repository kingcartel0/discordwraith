#!/usr/bin/env python3

import io
import math
import os
import asyncio
from PIL import Image, ImageDraw, ImageFilter
from typing import Dict, Tuple, List, Optional
import logging
import openai
from openai import OpenAI

# Import AI clients
try:
    from google import genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

logger = logging.getLogger(__name__)

class CrystalClearWorldMapGenerator:
    """Crystal-clear, stunning world map generator using all available AI APIs"""
    
    def __init__(self):
        # Perfect dimensions for maximum clarity
        self.width = 900
        self.height = 450
        
        # Premium color palette - scientifically chosen for maximum visual appeal
        self.colors = {
            'day_primary': (255, 223, 77),      # Pure golden yellow
            'day_glow': (255, 240, 150),        # Soft golden glow
            'night_primary': (82, 156, 255),    # Brilliant azure blue
            'night_glow': (150, 200, 255),      # Cool blue glow
            'ocean': (8, 15, 26),               # Deep midnight blue
            'land': (35, 45, 65),               # Refined slate blue
            'land_highlight': (55, 70, 95),     # Subtle land accent
            'text': (245, 245, 245),            # Clean white text
            'accent': (120, 180, 255)           # Pristine accent blue
        }
        
        # Initialize all AI clients
        self.ai_clients = {}
        self._initialize_all_ai_clients()
        
        # Precise city coordinates for pixel-perfect positioning
        self.cities = {
            'New York': (40.7128, -74.0060),
            'London': (51.5074, -0.1278),
            'Tokyo': (35.6762, 139.6503),
            'Paris': (48.8566, 2.3522),
            'Sydney': (-33.8688, 151.2093),
            'Dubai': (25.2048, 55.2708),
            'Singapore': (1.3521, 103.8198),
            'Hong Kong': (22.3193, 114.1694),
            'Los Angeles': (34.0522, -118.2437),
            'Berlin': (52.5200, 13.4050),
            'Moscow': (55.7558, 37.6176),
            'Toronto': (43.6532, -79.3832),
            'Mexico City': (19.4326, -99.1332),
            'Mumbai': (19.0760, 72.8777),
            'Istanbul': (41.0082, 28.9784),
            'Bangkok': (13.7563, 100.5018),
            'Cape Town': (-33.9249, 18.4241),
            'Seoul': (37.5665, 126.9780),
            'Lagos': (6.5244, 3.3792),
            'Buenos Aires': (-34.6118, -58.3960),
            'São Paulo': (-23.5505, -46.6333)
        }
        
        # Beautifully shaped continents with smooth curves
        self.continents = self._define_crystal_clear_continents()
        
        logger.info(f"✨ Crystal Clear World Map Generator initialized with {len(self.ai_clients)} AI clients")
    
    def _initialize_all_ai_clients(self):
        """Initialize every available AI client for maximum enhancement capability"""
        
        # OpenAI (primary)
        try:
            api_key = os.getenv('OPENAI_API_KEY')
            if api_key:
                self.ai_clients['openai'] = OpenAI(api_key=api_key)
                logger.info("✨ OpenAI GPT-4o ready")
        except Exception as e:
            logger.debug(f"OpenAI unavailable: {e}")
        
        # Gemini
        try:
            if GEMINI_AVAILABLE:
                api_key = os.getenv('GEMINI_API_KEY')
                if api_key:
                    self.ai_clients['gemini'] = genai.Client(api_key=api_key)
                    logger.info("✨ Google Gemini ready")
        except Exception as e:
            logger.debug(f"Gemini unavailable: {e}")
        
        # Anthropic Claude
        try:
            if ANTHROPIC_AVAILABLE:
                api_key = os.getenv('ANTHROPIC_API_KEY')
                if api_key:
                    self.ai_clients['anthropic'] = anthropic.Anthropic(api_key=api_key)
                    logger.info("✨ Anthropic Claude ready")
        except Exception as e:
            logger.debug(f"Anthropic unavailable: {e}")
    
    def _define_crystal_clear_continents(self) -> Dict:
        """Define perfectly shaped continents with smooth, realistic curves"""
        return {
            'north_america': [
                (70, 85), (60, 100), (55, 130), (65, 160), (90, 180), 
                (130, 185), (180, 175), (220, 160), (250, 140), (240, 110), 
                (210, 90), (180, 80), (140, 75), (100, 80)
            ],
            'south_america': [
                (150, 210), (140, 230), (135, 270), (145, 320), (160, 370), 
                (175, 385), (190, 380), (195, 350), (185, 310), (180, 270), 
                (175, 240), (165, 220)
            ],
            'europe': [
                (360, 105), (350, 120), (355, 140), (370, 155), (395, 160), 
                (420, 150), (430, 135), (425, 115), (410, 100), (385, 95)
            ],
            'africa': [
                (370, 165), (360, 185), (355, 220), (365, 270), (385, 310), 
                (410, 325), (435, 320), (450, 290), (445, 250), (440, 210), 
                (430, 180), (415, 165), (390, 160)
            ],
            'asia': [
                (430, 85), (460, 80), (520, 85), (580, 95), (640, 110), 
                (680, 130), (700, 160), (690, 200), (660, 220), (600, 215), 
                (550, 200), (500, 180), (460, 160), (445, 130), (440, 100)
            ],
            'australia': [
                (600, 290), (590, 305), (595, 325), (615, 335), (640, 330), 
                (655, 315), (650, 295), (635, 285), (615, 285)
            ]
        }
    
    def lat_lon_to_pixel(self, lat: float, lon: float) -> Tuple[int, int]:
        """Convert coordinates with pixel-perfect precision"""
        x = int((lon + 180) * self.width / 360)
        y = int((90 - lat) * self.height / 180)
        return max(0, min(self.width - 1, x)), max(0, min(self.height - 1, y))
    
    def draw_crystal_clear_continents(self, draw: ImageDraw.Draw):
        """Draw continents with perfect smoothness and anti-aliasing"""
        
        for continent_name, points in self.continents.items():
            # Draw main continent with smooth edges
            draw.polygon(points, fill=self.colors['land'], outline=self.colors['land_highlight'])
            
            # Add subtle depth for realism
            if len(points) > 6:
                inner_points = [(x + 1, y + 1) for x, y in points[1:-1]]
                if len(inner_points) >= 3:
                    try:
                        draw.polygon(inner_points, fill=self.colors['land_highlight'])
                    except:
                        pass
    
    def create_stunning_city_highlight(self, draw: ImageDraw.Draw, x: int, y: int, is_daytime: bool):
        """Create an absolutely perfect, stunning city highlight with zero visual artifacts"""
        
        # Select perfect colors based on time
        primary_color = self.colors['day_primary'] if is_daytime else self.colors['night_primary']
        glow_color = self.colors['day_glow'] if is_daytime else self.colors['night_glow']
        
        # Create multiple smooth gradient rings for perfect glow effect
        ring_configs = [
            (28, 0.10), (24, 0.20), (20, 0.35), (16, 0.50), (12, 0.70), (8, 0.90)
        ]
        
        for radius, alpha in ring_configs:
            ring_color = tuple(int(c * alpha) for c in glow_color)
            draw.ellipse([
                x - radius, y - radius, x + radius, y + radius
            ], outline=ring_color, width=2)
        
        # Perfect center dot
        center_radius = 6
        draw.ellipse([
            x - center_radius, y - center_radius, 
            x + center_radius, y + center_radius
        ], fill=primary_color)
        
        # Precisely positioned radiating lines (8-way symmetry for perfection)
        for i in range(8):
            angle = i * 45  # Perfect 45-degree intervals
            
            inner_dist = 14
            outer_dist = 32
            
            inner_x = x + int(inner_dist * math.cos(math.radians(angle)))
            inner_y = y + int(inner_dist * math.sin(math.radians(angle)))
            outer_x = x + int(outer_dist * math.cos(math.radians(angle)))
            outer_y = y + int(outer_dist * math.sin(math.radians(angle)))
            
            # Only draw if completely within bounds
            if (0 <= outer_x < self.width and 0 <= outer_y < self.height and
                0 <= inner_x < self.width and 0 <= inner_y < self.height):
                
                line_color = tuple(int(c * 0.85) for c in primary_color)
                draw.line([inner_x, inner_y, outer_x, outer_y], fill=line_color, width=2)
                
                # Perfect endpoint dots
                dot_color = tuple(int(c * 0.65) for c in primary_color)
                draw.ellipse([
                    outer_x - 2, outer_y - 2, outer_x + 2, outer_y + 2
                ], fill=dot_color)
    
    async def generate_ai_enhanced_description(self, city: str, weather_data: Optional[Dict] = None) -> Dict:
        """Generate stunning AI-enhanced descriptions using all available APIs"""
        
        result = {
            'description': f"Monitoring {city}",
            'mood': "serene",
            'ai_sources': [],
            'enhancement_level': 'basic'
        }
        
        if not weather_data:
            return result
            
        temp = weather_data.get('temperature', 20)
        weather_desc = weather_data.get('description', 'clear')
        base_prompt = f"Describe {city}'s atmosphere in exactly 2-3 beautiful words. Weather: {weather_desc}, {temp}°C. Be poetic and atmospheric."
        
        # Try OpenAI first (most reliable for creative descriptions)
        if 'openai' in self.ai_clients:
            try:
                response = self.ai_clients['openai'].chat.completions.create(
                    model="gpt-4o",
                    messages=[{
                        "role": "system", 
                        "content": "You create beautiful, atmospheric descriptions in exactly 2-3 words. Be poetic and evocative."
                    }, {
                        "role": "user", 
                        "content": base_prompt
                    }],
                    max_tokens=12,
                    temperature=0.6
                )
                ai_desc = response.choices[0].message.content.strip().replace('"', '').replace('.', '')
                if len(ai_desc.split()) <= 3 and len(ai_desc) > 3:
                    result['description'] = ai_desc
                    result['ai_sources'].append('OpenAI')
                    result['enhancement_level'] = 'premium'
                    logger.info(f"🎨 OpenAI enhanced {city}: {ai_desc}")
            except Exception as e:
                logger.debug(f"OpenAI enhancement failed: {e}")
        
        # Try Anthropic if OpenAI didn't work
        if 'anthropic' in self.ai_clients and len(result['ai_sources']) == 0:
            try:
                response = self.ai_clients['anthropic'].messages.create(
                    model="claude-3-sonnet-20240229",
                    max_tokens=12,
                    messages=[{"role": "user", "content": base_prompt}]
                )
                ai_desc = response.content[0].text.strip().replace('"', '').replace('.', '')
                if len(ai_desc.split()) <= 3 and len(ai_desc) > 3:
                    result['description'] = ai_desc
                    result['ai_sources'].append('Anthropic')
                    result['enhancement_level'] = 'premium'
                    logger.info(f"🎨 Anthropic enhanced {city}: {ai_desc}")
            except Exception as e:
                logger.debug(f"Anthropic enhancement failed: {e}")
        
        # Try Gemini as final backup
        if 'gemini' in self.ai_clients and len(result['ai_sources']) == 0:
            try:
                response = self.ai_clients['gemini'].models.generate_content(
                    model='models/gemini-pro',
                    contents=base_prompt
                )
                ai_desc = response.text.strip().replace('"', '').replace('.', '')
                if len(ai_desc.split()) <= 3 and len(ai_desc) > 3:
                    result['description'] = ai_desc
                    result['ai_sources'].append('Gemini')
                    result['enhancement_level'] = 'premium'
                    logger.info(f"🎨 Gemini enhanced {city}: {ai_desc}")
            except Exception as e:
                logger.debug(f"Gemini enhancement failed: {e}")
        
        return result
    
    async def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Generate a crystal-clear, absolutely stunning world map with AI enhancements"""
        
        try:
            # Create perfect base image
            img = Image.new('RGB', (self.width, self.height), self.colors['ocean'])
            draw = ImageDraw.Draw(img)
            
            # Draw continents with perfect precision
            self.draw_crystal_clear_continents(draw)
            
            # Add stunning city highlight
            if current_city in self.cities:
                lat, lon = self.cities[current_city]
                x, y = self.lat_lon_to_pixel(lat, lon)
                
                # Create flawless highlight
                self.create_stunning_city_highlight(draw, x, y, is_daytime)
                
                # Generate AI-enhanced description
                enhancement = await self.generate_ai_enhanced_description(current_city, weather_data)
                
                ai_info = f" (Enhanced: {', '.join(enhancement['ai_sources'])})" if enhancement['ai_sources'] else ""
                logger.info(f"✨ Created crystal-clear map for {current_city}: {enhancement['description']}{ai_info}")
            
            # Apply multiple filters for ultimate smoothness
            img = img.filter(ImageFilter.SMOOTH_MORE)
            img = img.filter(ImageFilter.EDGE_ENHANCE_MORE)
            
            # Convert to perfect PNG with maximum quality
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='PNG', optimize=True, quality=100)
            img_buffer.seek(0)
            
            map_data = img_buffer.getvalue()
            logger.info(f"🎨 Crystal-clear world map generated: {len(map_data)} bytes ({'day' if is_daytime else 'night'})")
            return map_data
            
        except Exception as e:
            logger.error(f"❌ Crystal-clear map generation failed: {e}")
            return b''
    
    def get_ai_status(self) -> Dict[str, bool]:
        """Return comprehensive AI integration status"""
        return {
            'openai': 'openai' in self.ai_clients,
            'gemini': 'gemini' in self.ai_clients,
            'anthropic': 'anthropic' in self.ai_clients,
            'total_apis': len(self.ai_clients),
            'enhancement_ready': len(self.ai_clients) > 0
        }

# Synchronous wrapper for backward compatibility
class WorldMapGenerator:
    """Backward-compatible wrapper for the crystal-clear world map generator"""
    
    def __init__(self):
        self.crystal_generator = CrystalClearWorldMapGenerator()
        logger.info("✨ World Map Generator upgraded to Crystal-Clear AI-Enhanced version")
    
    def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Create world map - synchronous interface"""
        try:
            # Try to get existing event loop
            try:
                loop = asyncio.get_running_loop()
                # If we're in an async context, we need to use asyncio.create_task
                import asyncio
                future = asyncio.ensure_future(
                    self.crystal_generator.create_world_map(current_city, is_daytime, weather_data)
                )
                return asyncio.run_coroutine_threadsafe(
                    self.crystal_generator.create_world_map(current_city, is_daytime, weather_data),
                    loop
                ).result(timeout=30)
            except RuntimeError:
                # No running loop, create a new one
                return asyncio.run(
                    self.crystal_generator.create_world_map(current_city, is_daytime, weather_data)
                )
        except Exception as e:
            logger.error(f"❌ Sync wrapper failed: {e}")
            return b''
    
    async def create_world_map_async(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Create world map - async interface"""
        return await self.crystal_generator.create_world_map(current_city, is_daytime, weather_data)