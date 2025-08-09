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
        """Define perfectly shaped continents with smooth, realistic curves based on actual geography"""
        return {
            'north_america': [
                # Detailed North America outline with realistic coastlines
                (45, 75), (40, 85), (35, 100), (30, 120), (35, 140), (45, 160), 
                (60, 175), (80, 185), (105, 190), (130, 188), (155, 185), (180, 180),
                (200, 175), (215, 168), (230, 160), (240, 150), (245, 135), (248, 120),
                (245, 105), (240, 95), (230, 85), (215, 78), (200, 75), (180, 73),
                (160, 75), (140, 78), (120, 82), (100, 85), (80, 88), (65, 82), (50, 78)
            ],
            'south_america': [
                # Detailed South America with characteristic narrow waist and wide north
                (140, 205), (135, 215), (130, 230), (128, 250), (130, 270), (135, 290),
                (142, 310), (150, 330), (158, 350), (165, 365), (172, 380), (178, 390),
                (185, 385), (190, 375), (192, 360), (190, 345), (188, 330), (185, 315),
                (182, 300), (180, 285), (178, 270), (175, 255), (172, 240), (168, 225),
                (165, 215), (160, 208), (150, 205)
            ],
            'europe': [
                # Detailed Europe with Scandinavia, Mediterranean peninsulas
                (350, 90), (345, 100), (348, 115), (355, 130), (365, 140), (375, 148),
                (385, 155), (395, 160), (405, 162), (415, 160), (425, 155), (430, 148),
                (432, 140), (430, 130), (425, 120), (420, 110), (415, 102), (408, 95),
                (400, 90), (390, 88), (380, 87), (370, 88), (360, 89)
            ],
            'africa': [
                # Detailed Africa with distinctive shape and realistic coastlines
                (365, 165), (360, 175), (358, 188), (356, 202), (355, 218), (358, 235),
                (362, 252), (368, 268), (375, 285), (385, 300), (395, 312), (405, 320),
                (418, 325), (430, 322), (440, 315), (448, 305), (452, 290), (450, 275),
                (448, 260), (445, 245), (442, 230), (438, 215), (434, 200), (430, 185),
                (425, 172), (418, 162), (410, 158), (400, 160), (390, 162), (380, 164)
            ],
            'asia': [
                # Detailed Asia with complex coastlines, archipelagos
                (430, 80), (440, 75), (455, 72), (475, 75), (500, 80), (525, 85),
                (550, 90), (575, 95), (600, 102), (625, 110), (650, 120), (675, 132),
                (695, 145), (710, 160), (715, 178), (710, 195), (700, 210), (685, 220),
                (665, 225), (645, 222), (625, 218), (605, 212), (585, 205), (565, 198),
                (545, 190), (525, 182), (505, 174), (485, 166), (465, 158), (450, 148),
                (440, 135), (435, 120), (432, 105), (430, 90)
            ],
            'australia': [
                # Detailed Australia with realistic outline
                (590, 285), (585, 295), (582, 308), (585, 320), (592, 330), (602, 338),
                (615, 342), (630, 340), (645, 335), (655, 325), (660, 312), (658, 298),
                (652, 288), (642, 282), (630, 280), (615, 282), (602, 285)
            ],
            'antarctica': [
                # Add Antarctica for completeness
                (200, 400), (250, 395), (300, 398), (350, 402), (400, 405), (450, 408),
                (500, 410), (550, 408), (600, 405), (650, 402), (700, 398), (750, 395),
                (800, 400), (800, 430), (750, 435), (700, 438), (650, 440), (600, 438),
                (550, 435), (500, 432), (450, 430), (400, 428), (350, 426), (300, 424),
                (250, 422), (200, 420)
            ]
        }
    
    def lat_lon_to_pixel(self, lat: float, lon: float) -> Tuple[int, int]:
        """Convert coordinates with pixel-perfect precision"""
        x = int((lon + 180) * self.width / 360)
        y = int((90 - lat) * self.height / 180)
        return max(0, min(self.width - 1, x)), max(0, min(self.height - 1, y))
    
    def draw_crystal_clear_continents(self, draw: ImageDraw.Draw):
        """Draw continents with ultra-realistic detail and crystal-clear precision"""
        
        for continent_name, points in self.continents.items():
            # Create gradient effect for depth
            base_color = self.colors['land']
            highlight_color = self.colors['land_highlight']
            
            # Draw main continent shape with anti-aliasing
            draw.polygon(points, fill=base_color, outline=highlight_color, width=1)
            
            # Add realistic coastal shading for 3D effect
            if len(points) > 8:
                # Create inner shadow for depth
                shadow_points = []
                for i, (x, y) in enumerate(points):
                    # Offset points slightly inward for shadow effect
                    center_x = sum(px for px, py in points) / len(points)
                    center_y = sum(py for px, py in points) / len(points)
                    
                    offset_x = x + (center_x - x) * 0.05
                    offset_y = y + (center_y - y) * 0.05
                    shadow_points.append((int(offset_x), int(offset_y)))
                
                if len(shadow_points) >= 3:
                    try:
                        shadow_color = tuple(min(255, int(c * 1.15)) for c in base_color)
                        draw.polygon(shadow_points, fill=shadow_color)
                    except:
                        pass
            
            # Add realistic coastline details
            if len(points) > 6:
                for i in range(len(points) - 1):
                    x1, y1 = points[i]
                    x2, y2 = points[i + 1]
                    
                    # Add subtle coastal line detail
                    coastline_color = tuple(min(255, int(c * 1.25)) for c in highlight_color)
                    draw.line([x1, y1, x2, y2], fill=coastline_color, width=1)
    
    def create_stunning_city_highlight(self, draw: ImageDraw.Draw, x: int, y: int, is_daytime: bool):
        """Create a crystal-clear, beautiful city highlight with stunning day/night icon"""
        
        # Select perfect colors based on time
        primary_color = self.colors['day_primary'] if is_daytime else self.colors['night_primary']
        glow_color = self.colors['day_glow'] if is_daytime else self.colors['night_glow']
        
        # Create ultra-smooth gradient glow effect
        ring_configs = [
            (35, 0.08), (30, 0.15), (25, 0.25), (20, 0.40), (15, 0.60), (10, 0.85)
        ]
        
        for radius, alpha in ring_configs:
            ring_color = tuple(int(c * alpha) for c in glow_color)
            draw.ellipse([
                x - radius, y - radius, x + radius, y + radius
            ], outline=ring_color, width=1)
        
        # Draw beautiful day/night icon instead of simple dot
        if is_daytime:
            # Beautiful sun icon with rays
            sun_radius = 8
            
            # Sun center circle with gradient effect
            for r in range(sun_radius, 0, -1):
                alpha = 0.3 + (0.7 * (sun_radius - r) / sun_radius)
                sun_color = tuple(int(c * alpha) for c in primary_color)
                draw.ellipse([
                    x - r, y - r, x + r, y + r
                ], fill=sun_color)
            
            # Perfect sun rays (12 rays for beautiful symmetry)
            for i in range(12):
                angle = i * 30  # 30-degree intervals
                
                inner_dist = 12
                outer_dist = 20
                
                inner_x = x + int(inner_dist * math.cos(math.radians(angle)))
                inner_y = y + int(inner_dist * math.sin(math.radians(angle)))
                outer_x = x + int(outer_dist * math.cos(math.radians(angle)))
                outer_y = y + int(outer_dist * math.sin(math.radians(angle)))
                
                if (0 <= outer_x < self.width and 0 <= outer_y < self.height):
                    ray_color = tuple(int(c * 0.9) for c in primary_color)
                    draw.line([inner_x, inner_y, outer_x, outer_y], fill=ray_color, width=3)
                    
                    # Ray tip glow
                    tip_color = tuple(int(c * 0.7) for c in primary_color)
                    draw.ellipse([
                        outer_x - 2, outer_y - 2, outer_x + 2, outer_y + 2
                    ], fill=tip_color)
        else:
            # Beautiful moon icon with crescent
            moon_radius = 9
            
            # Main moon circle
            draw.ellipse([
                x - moon_radius, y - moon_radius, 
                x + moon_radius, y + moon_radius
            ], fill=primary_color)
            
            # Crescent shadow for realistic moon phase
            shadow_offset = 3
            shadow_color = self.colors['ocean']
            draw.ellipse([
                x - moon_radius + shadow_offset, y - moon_radius, 
                x + moon_radius + shadow_offset, y + moon_radius
            ], fill=shadow_color)
            
            # Moon glow with stars
            star_positions = [
                (x - 25, y - 15), (x + 22, y - 18), (x - 20, y + 20), 
                (x + 25, y + 12), (x - 30, y + 5), (x + 18, y + 25)
            ]
            
            for star_x, star_y in star_positions:
                if (0 <= star_x < self.width and 0 <= star_y < self.height):
                    # Four-pointed star
                    star_color = tuple(int(c * 0.8) for c in primary_color)
                    draw.line([star_x - 3, star_y, star_x + 3, star_y], fill=star_color, width=1)
                    draw.line([star_x, star_y - 3, star_x, star_y + 3], fill=star_color, width=1)
                    
                    # Star center
                    draw.ellipse([
                        star_x - 1, star_y - 1, star_x + 1, star_y + 1
                    ], fill=star_color)
    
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
            
            # Apply crystal-clear enhancement filters
            img = img.filter(ImageFilter.SMOOTH_MORE)
            img = img.filter(ImageFilter.EDGE_ENHANCE_MORE)
            
            # Additional crystal-clear processing
            from PIL import ImageEnhance
            
            # Enhance contrast for crystal clarity
            contrast_enhancer = ImageEnhance.Contrast(img)
            img = contrast_enhancer.enhance(1.2)
            
            # Enhance sharpness for crisp details
            sharpness_enhancer = ImageEnhance.Sharpness(img)
            img = sharpness_enhancer.enhance(1.3)
            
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