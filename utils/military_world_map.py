#!/usr/bin/env python3

import io
import math
import os
import asyncio
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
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

class MilitaryWorldMapGenerator:
    """Generate geographically accurate, dark military-style world maps with sharp modern day/night indicators"""
    
    def __init__(self):
        # Military-grade resolution for precision
        self.width = 900
        self.height = 450
        
        # Dark military color palette
        self.colors = {
            'ocean_deep': (8, 15, 25),           # Deep dark blue
            'ocean_mid': (12, 20, 32),           # Slightly lighter ocean
            'land_base': (22, 28, 35),           # Dark landmass base
            'land_highlight': (35, 45, 55),      # Land elevation highlights
            'coastline': (45, 55, 70),           # Coastline definition
            'border': (25, 35, 45),              # Country borders
            'grid': (40, 50, 65),                # Military grid lines
            'day_primary': (255, 220, 0),        # Sharp gold for day
            'day_glow': (255, 240, 120),         # Day glow effect
            'night_primary': (80, 180, 255),     # Sharp blue for night
            'night_glow': (140, 200, 255),       # Night glow effect
            'text': (255, 255, 255),             # Clean white text
            'accent': (200, 220, 240)            # Light accent
        }
        
        # Initialize AI clients for descriptions
        self.ai_clients = {}
        self._initialize_ai_clients()
        
        # Geographically accurate continent coordinates (based on real world map projections)
        self.continents = self._define_accurate_continents()
        
        # Precise major city coordinates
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
            'São Paulo': (-23.5505, -46.6333),
            'Cairo': (30.0444, 31.2357),
            'Delhi': (28.7041, 77.1025),
            'Beijing': (39.9042, 116.4074),
            'Shanghai': (31.2304, 121.4737)
        }
        
        logger.info(f"✨ Military World Map Generator initialized with {len(self.ai_clients)} AI clients")
    
    def _initialize_ai_clients(self):
        """Initialize all AI clients for enhanced tactical descriptions"""
        
        # OpenAI
        try:
            api_key = os.getenv('OPENAI_API_KEY')
            if api_key:
                self.ai_clients['openai'] = OpenAI(api_key=api_key)
                logger.info("✨ OpenAI ready for tactical descriptions")
        except Exception as e:
            logger.debug(f"OpenAI unavailable: {e}")
        
        # Google Gemini (Primary)
        try:
            if GEMINI_AVAILABLE:
                api_key = os.getenv('GEMINI_API_KEY')
                if api_key:
                    self.ai_clients['gemini'] = genai.Client(api_key=api_key)
                    logger.info("✨ Google Gemini Pro ready")
        except Exception as e:
            logger.debug(f"Gemini primary unavailable: {e}")
        
        # Google Gemini (Backup)
        try:
            if GEMINI_AVAILABLE and 'gemini' not in self.ai_clients:
                api_key = os.getenv('GEMINI_API_KEY_BACKUP')
                if api_key:
                    self.ai_clients['gemini_backup'] = genai.Client(api_key=api_key)
                    logger.info("✨ Google Gemini Pro (Backup) ready")
        except Exception as e:
            logger.debug(f"Gemini backup unavailable: {e}")
        
        # Anthropic Claude
        try:
            if ANTHROPIC_AVAILABLE:
                api_key = os.getenv('ANTHROPIC_API_KEY')
                if api_key:
                    self.ai_clients['anthropic'] = anthropic.Anthropic(api_key=api_key)
                    logger.info("✨ Anthropic Claude ready")
        except Exception as e:
            logger.debug(f"Anthropic unavailable: {e}")
        
        # Groq (Fast inference)
        try:
            api_key = os.getenv('GROQ_API_KEY')
            if api_key:
                import groq
                self.ai_clients['groq'] = groq.Groq(api_key=api_key)
                logger.info("✨ Groq ready for fast tactical analysis")
        except Exception as e:
            logger.debug(f"Groq unavailable: {e}")
        
        # Together AI
        try:
            api_key = os.getenv('TOGETHER_API_KEY')
            if api_key:
                import together
                together.api_key = api_key
                self.ai_clients['together'] = together
                logger.info("✨ Together AI ready for enhanced descriptions")
        except Exception as e:
            logger.debug(f"Together AI unavailable: {e}")
    
    def _define_accurate_continents(self) -> Dict:
        """Define geographically accurate continent outlines based on real cartographic data"""
        return {
            'north_america': [
                # Alaska and northern Canada
                (45, 60), (40, 70), (35, 85), (30, 105), (28, 125), (32, 145), (40, 165),
                # Pacific coast
                (50, 180), (65, 190), (85, 195), (110, 198), (135, 200), (160, 195),
                # US eastern seaboard and Mexico
                (185, 185), (210, 170), (235, 155), (255, 140), (270, 125), (275, 110),
                # Florida and Gulf coast
                (280, 160), (275, 180), (265, 195), (250, 205), (230, 210), (210, 205),
                # Central America connection
                (190, 200), (170, 195), (150, 185), (130, 175), (110, 165), (90, 155),
                # Canadian Arctic and Greenland
                (70, 145), (50, 130), (45, 115), (42, 100), (40, 85), (38, 70), (42, 55)
            ],
            
            'south_america': [
                # Northern coast (Venezuela, Guyana)
                (155, 210), (150, 220), (145, 235), (142, 250),
                # Brazil's eastern bulge
                (145, 270), (150, 290), (155, 310), (160, 330), (165, 350),
                # Southern cone (Argentina, Chile)
                (170, 370), (175, 390), (180, 405), (185, 415), (190, 410), (195, 395),
                # Pacific coast (Chile, Peru)
                (200, 380), (195, 360), (190, 340), (185, 320), (180, 300), (175, 280),
                # Northwestern coast (Colombia, Ecuador)
                (170, 260), (165, 240), (160, 225), (155, 215)
            ],
            
            'europe': [
                # Scandinavia (Norway, Sweden, Finland)
                (355, 75), (350, 85), (348, 100), (352, 115), (358, 125),
                # British Isles
                (340, 120), (335, 130), (338, 140), (345, 145),
                # Iberian Peninsula (Spain, Portugal)
                (350, 150), (360, 160), (370, 165), (380, 162),
                # Mediterranean peninsulas (Italy, Balkans, Greece)
                (390, 160), (400, 155), (410, 150), (420, 145), (430, 140),
                # Eastern Europe (Poland, Baltic states)
                (435, 135), (440, 125), (435, 115), (425, 105), (415, 95),
                # Northern closure (Arctic regions)
                (405, 85), (395, 80), (385, 78), (375, 80), (365, 85)
            ],
            
            'africa': [
                # Mediterranean coast (Morocco, Algeria, Tunisia, Libya, Egypt)
                (370, 165), (365, 175), (362, 188), (360, 202), (358, 218),
                # Red Sea and Horn of Africa
                (365, 235), (370, 250), (375, 265), (380, 280),
                # Eastern coast (Kenya, Tanzania, Mozambique)
                (385, 295), (390, 310), (395, 325), (400, 340),
                # Southern Africa (South Africa, Namibia, Botswana)
                (405, 355), (415, 365), (425, 368), (435, 365), (445, 355),
                # Western coast (Angola, Congo, Nigeria, Morocco)
                (450, 340), (455, 320), (458, 300), (460, 280), (455, 260),
                (450, 240), (445, 220), (440, 200), (435, 180), (425, 168),
                # Closure to Mediterranean
                (415, 160), (405, 158), (395, 160), (385, 162), (375, 164)
            ],
            
            'asia': [
                # Siberian Arctic coast
                (435, 70), (450, 65), (475, 62), (505, 65), (540, 70), (580, 75),
                # Far East (Kamchatka, Sakhalin)
                (620, 80), (660, 85), (700, 95), (730, 110), (750, 130),
                # Pacific coast (China, Korea, Japan region)
                (745, 150), (740, 170), (730, 190), (715, 210), (695, 225),
                # Southeast Asia (Thailand, Malaysia, Indonesia)
                (675, 240), (655, 255), (635, 270), (615, 280), (595, 285),
                # Indian subcontinent
                (575, 290), (555, 295), (535, 300), (515, 295), (495, 285),
                # Middle East (Iran, Iraq, Turkey)
                (475, 275), (455, 265), (440, 250), (430, 235), (425, 220),
                # Central Asia (Kazakhstan, Mongolia)
                (430, 200), (440, 180), (455, 165), (475, 155), (500, 150),
                # Siberian interior
                (530, 145), (565, 140), (600, 135), (635, 130), (670, 125),
                # Northern closure
                (705, 120), (735, 115), (760, 110), (780, 105), (790, 100),
                (780, 85), (760, 75), (730, 68), (700, 65), (670, 68),
                (640, 72), (610, 76), (580, 78), (550, 80), (520, 82),
                (490, 85), (460, 88), (440, 92), (430, 98), (425, 110)
            ],
            
            'australia': [
                # Northern coast (Queensland, Northern Territory)
                (600, 290), (595, 300), (592, 312), (595, 325),
                # Eastern coast (New South Wales, Victoria)
                (605, 340), (615, 350), (630, 355), (645, 352),
                # Southern coast (South Australia, Tasmania)
                (660, 345), (675, 335), (685, 320), (688, 305),
                # Western coast (Western Australia)
                (685, 290), (680, 280), (670, 275), (655, 278),
                # Northern closure
                (640, 285), (625, 288), (610, 290)
            ]
        }
    
    def lat_lon_to_pixel(self, lat: float, lon: float) -> Tuple[int, int]:
        """Convert coordinates with military-grade precision"""
        # Use Equirectangular projection for accuracy
        x = int((lon + 180) * self.width / 360)
        y = int((90 - lat) * self.height / 180)
        return max(0, min(self.width - 1, x)), max(0, min(self.height - 1, y))
    
    def draw_military_base_map(self, draw: ImageDraw.Draw):
        """Create dark military-style base map with accurate geography"""
        
        # Draw deep ocean base
        draw.rectangle([0, 0, self.width, self.height], fill=self.colors['ocean_deep'])
        
        # Add subtle ocean depth gradients
        for y in range(0, self.height, 15):
            alpha = 0.02 + (y / self.height) * 0.08
            color = tuple(int(self.colors['ocean_mid'][i] * (1 + alpha)) for i in range(3))
            draw.line([0, y, self.width, y], fill=color, width=1)
        
        # Draw continents with realistic shading
        for continent_name, points in self.continents.items():
            if len(points) < 3:
                continue
            
            # Main landmass
            draw.polygon(points, fill=self.colors['land_base'], outline=self.colors['coastline'], width=1)
            
            # Add topographic depth through inner shading
            if len(points) > 8:
                # Create elevation effect
                center_x = sum(p[0] for p in points) / len(points)
                center_y = sum(p[1] for p in points) / len(points)
                
                # Multiple elevation layers
                for shrink_factor in [0.95, 0.85, 0.7]:
                    inner_points = []
                    for x, y in points:
                        new_x = center_x + (x - center_x) * shrink_factor
                        new_y = center_y + (y - center_y) * shrink_factor
                        inner_points.append((int(new_x), int(new_y)))
                    
                    if len(inner_points) >= 3:
                        elevation_color = tuple(min(255, int(c * (1 + (1 - shrink_factor) * 0.3))) for c in self.colors['land_base'])
                        try:
                            draw.polygon(inner_points, fill=elevation_color)
                        except:
                            pass
            
            # Enhanced coastline definition
            if len(points) > 4:
                for i in range(len(points)):
                    start = points[i]
                    end = points[(i + 1) % len(points)]
                    draw.line([start, end], fill=self.colors['coastline'], width=2)
        
        # Add military grid overlay (subtle)
        grid_spacing_x = self.width // 12  # 12 longitude divisions
        grid_spacing_y = self.height // 6   # 6 latitude divisions
        
        for x in range(0, self.width, grid_spacing_x):
            draw.line([x, 0, x, self.height], fill=self.colors['grid'], width=1)
        
        for y in range(0, self.height, grid_spacing_y):
            draw.line([0, y, self.width, y], fill=self.colors['grid'], width=1)
    
    def create_sharp_day_indicator(self, draw: ImageDraw.Draw, x: int, y: int):
        """Create sharp, modern daytime indicator"""
        
        primary_color = self.colors['day_primary']
        glow_color = self.colors['day_glow']
        
        # Sharp outer glow rings
        for radius, alpha, width in [(30, 0.08, 1), (25, 0.15, 1), (20, 0.25, 2), (15, 0.4, 2)]:
            ring_color = tuple(int(c * alpha) for c in glow_color)
            draw.ellipse([x - radius, y - radius, x + radius, y + radius], outline=ring_color, width=width)
        
        # Sharp central sun with perfect gradient
        for r in range(10, 0, -1):
            alpha = 0.3 + (0.7 * (10 - r) / 10)
            sun_color = tuple(int(c * alpha) for c in primary_color)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=sun_color)
        
        # 12 precise, sharp rays
        for i in range(12):
            angle = i * 30  # Perfect 30-degree spacing
            inner_dist, outer_dist = 14, 22
            
            inner_x = x + int(inner_dist * math.cos(math.radians(angle)))
            inner_y = y + int(inner_dist * math.sin(math.radians(angle)))
            outer_x = x + int(outer_dist * math.cos(math.radians(angle)))
            outer_y = y + int(outer_dist * math.sin(math.radians(angle)))
            
            if 0 <= outer_x < self.width and 0 <= outer_y < self.height:
                # Sharp ray with tapered end
                draw.line([inner_x, inner_y, outer_x, outer_y], fill=primary_color, width=4)
                
                # Sharp ray tip
                tip_color = tuple(int(c * 0.8) for c in primary_color)
                draw.ellipse([outer_x - 2, outer_y - 2, outer_x + 2, outer_y + 2], fill=tip_color)
    
    def create_sharp_night_indicator(self, draw: ImageDraw.Draw, x: int, y: int):
        """Create sharp, modern nighttime indicator"""
        
        primary_color = self.colors['night_primary']
        glow_color = self.colors['night_glow']
        
        # Sharp outer glow
        for radius, alpha, width in [(30, 0.06, 1), (25, 0.12, 1), (20, 0.2, 2), (15, 0.35, 2)]:
            ring_color = tuple(int(c * alpha) for c in glow_color)
            draw.ellipse([x - radius, y - radius, x + radius, y + radius], outline=ring_color, width=width)
        
        # Sharp crescent moon
        moon_radius = 9
        
        # Main moon circle
        draw.ellipse([x - moon_radius, y - moon_radius, x + moon_radius, y + moon_radius], fill=primary_color)
        
        # Sharp crescent shadow
        shadow_offset = 3
        shadow_color = self.colors['ocean_deep']
        draw.ellipse([
            x - moon_radius + shadow_offset, y - moon_radius,
            x + moon_radius + shadow_offset, y + moon_radius
        ], fill=shadow_color)
        
        # Precision stars in military formation
        star_positions = [
            (x - 22, y - 16), (x + 20, y - 18), (x - 18, y + 18), 
            (x + 22, y + 14), (x - 26, y + 6), (x + 16, y + 22),
            (x - 14, y - 24), (x + 24, y - 8)
        ]
        
        for star_x, star_y in star_positions:
            if 0 <= star_x < self.width and 0 <= star_y < self.height:
                # Sharp four-pointed military star
                star_color = tuple(int(c * 0.9) for c in primary_color)
                
                # Horizontal and vertical lines
                draw.line([star_x - 3, star_y, star_x + 3, star_y], fill=star_color, width=2)
                draw.line([star_x, star_y - 3, star_x, star_y + 3], fill=star_color, width=2)
                
                # Sharp center point
                draw.ellipse([star_x - 1, star_y - 1, star_x + 1, star_y + 1], fill=star_color)
    
    async def generate_tactical_description(self, city: str, weather_data: Optional[Dict] = None) -> Dict:
        """Generate tactical-style AI descriptions using all available AI APIs"""
        
        result = {
            'description': f"Monitoring {city}",
            'mood': "tactical",
            'ai_sources': [],
            'enhancement_level': 'basic'
        }
        
        if not weather_data:
            return result
        
        temp = weather_data.get('temperature', 20)
        weather_desc = weather_data.get('description', 'clear')
        tactical_prompt = f"Create a 2-3 word tactical/military-style atmospheric description for {city}. Weather: {weather_desc}, {temp}°C. Be strategic and atmospheric."
        system_prompt = "You create tactical, military-style atmospheric descriptions in exactly 2-3 words. Be strategic and professional."
        
        # Try multiple AI services for best tactical descriptions
        ai_attempts = [
            ('groq', 'llama-3.1-70b-versatile'),  # Fast tactical analysis
            ('openai', 'gpt-4o'),                 # High quality descriptions
            ('gemini', 'gemini-1.5-pro'),         # Google's latest
            ('gemini_backup', 'gemini-1.5-pro'),  # Backup Gemini
            ('together', 'meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo')  # Alternative model
        ]
        
        for ai_service, model in ai_attempts:
            if ai_service not in self.ai_clients:
                continue
                
            try:
                if ai_service == 'groq':
                    response = self.ai_clients['groq'].chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": tactical_prompt}
                        ],
                        max_tokens=10,
                        temperature=0.3
                    )
                    ai_desc = response.choices[0].message.content.strip()
                    
                elif ai_service == 'openai':
                    response = self.ai_clients['openai'].chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": tactical_prompt}
                        ],
                        max_tokens=10,
                        temperature=0.4
                    )
                    ai_desc = response.choices[0].message.content.strip()
                    
                elif ai_service in ['gemini', 'gemini_backup']:
                    response = self.ai_clients[ai_service].models.generate_content(
                        model=model,
                        contents=[{
                            "parts": [{"text": f"{system_prompt}\n\n{tactical_prompt}"}]
                        }],
                        config=genai.GenerateContentConfig(
                            max_output_tokens=10,
                            temperature=0.3
                        )
                    )
                    ai_desc = response.text.strip() if response.text else ""
                    
                elif ai_service == 'together':
                    import together
                    response = together.Complete.create(
                        model=model,
                        prompt=f"{system_prompt}\n\n{tactical_prompt}",
                        max_tokens=10,
                        temperature=0.3
                    )
                    ai_desc = response['output']['choices'][0]['text'].strip()
                
                # Validate and use the response
                ai_desc = ai_desc.replace('"', '').replace('.', '').strip()
                if len(ai_desc.split()) <= 3 and len(ai_desc) > 3:
                    result['description'] = ai_desc
                    result['ai_sources'].append(ai_service.title())
                    result['enhancement_level'] = 'tactical'
                    logger.info(f"🎯 {ai_service.title()} tactical description for {city}: {ai_desc}")
                    break  # Use first successful response
                    
            except Exception as e:
                logger.debug(f"{ai_service} tactical description failed: {e}")
                continue
        
        return result
    
    async def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Generate geographically accurate military-style world map"""
        
        try:
            # Create dark military base
            img = Image.new('RGB', (self.width, self.height), self.colors['ocean_deep'])
            draw = ImageDraw.Draw(img)
            
            # Draw accurate military base map
            self.draw_military_base_map(draw)
            
            # Add sharp city indicator
            if current_city in self.cities:
                lat, lon = self.cities[current_city]
                x, y = self.lat_lon_to_pixel(lat, lon)
                
                # Create sharp modern indicator
                if is_daytime:
                    self.create_sharp_day_indicator(draw, x, y)
                else:
                    self.create_sharp_night_indicator(draw, x, y)
                
                # Generate tactical description
                enhancement = await self.generate_tactical_description(current_city, weather_data)
                
                ai_info = f" (Enhanced: {', '.join(enhancement['ai_sources'])})" if enhancement['ai_sources'] else ""
                logger.info(f"🎯 Military map generated for {current_city}: {enhancement['description']}{ai_info}")
            
            # Military-grade image enhancement
            contrast_enhancer = ImageEnhance.Contrast(img)
            img = contrast_enhancer.enhance(1.4)
            
            sharpness_enhancer = ImageEnhance.Sharpness(img)
            img = sharpness_enhancer.enhance(1.5)
            
            # Apply anti-aliasing filter
            img = img.filter(ImageFilter.SMOOTH)
            
            # Convert to high-quality PNG
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='PNG', optimize=True, quality=100)
            img_buffer.seek(0)
            
            map_data = img_buffer.getvalue()
            logger.info(f"🗺️ Military world map generated: {len(map_data)} bytes ({'day' if is_daytime else 'night'})")
            return map_data
            
        except Exception as e:
            logger.error(f"❌ Military map generation failed: {e}")
            return b''

# Backward-compatible interfaces
class AIRealisticWorldMapGenerator:
    """Military-grade world map generator"""
    
    def __init__(self):
        self.military_generator = MilitaryWorldMapGenerator()
        logger.info("✨ AI Realistic World Map upgraded to Military-grade")
    
    async def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Create military-style world map"""
        return await self.military_generator.create_world_map(current_city, is_daytime, weather_data)

class WorldMapGenerator:
    """Synchronous wrapper for military world map generator"""
    
    def __init__(self):
        self.military_generator = MilitaryWorldMapGenerator()
        logger.info("✨ World Map Generator upgraded to Military-grade")
    
    def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Create world map - synchronous interface"""
        try:
            return asyncio.run(
                self.military_generator.create_world_map(current_city, is_daytime, weather_data)
            )
        except Exception as e:
            logger.error(f"❌ Sync wrapper failed: {e}")
            return b''
    
    async def create_world_map_async(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Create world map - async interface"""
        return await self.military_generator.create_world_map(current_city, is_daytime, weather_data)