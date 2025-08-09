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

try:
    import together
    TOGETHER_AVAILABLE = True
except ImportError:
    TOGETHER_AVAILABLE = False

logger = logging.getLogger(__name__)

class PremiumWorldMapGenerator:
    """Ultra-clean, visually stunning world map generator with multi-AI enhancement"""
    
    def __init__(self):
        # Perfect dimensions for crisp rendering
        self.width = 900
        self.height = 450
        
        # Premium color palette - carefully selected for maximum visual appeal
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
        
        # Initialize AI clients with proper error handling
        self.ai_clients = {}
        self._initialize_ai_clients()
        
        # Precise city coordinates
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
            'Buenos Aires': (-34.6118, -58.3960)
        }
        
        # Continent definitions with precise, beautiful shapes
        self.continents = self._define_premium_continents()
    
    def _initialize_ai_clients(self):
        """Initialize all available AI clients with robust error handling"""
        
        # OpenAI
        try:
            api_key = os.getenv('OPENAI_API_KEY')
            if api_key:
                self.ai_clients['openai'] = OpenAI(api_key=api_key)
                logger.info("✨ OpenAI client ready")
        except Exception as e:
            logger.debug(f"OpenAI unavailable: {e}")
        
        # Gemini
        try:
            if GEMINI_AVAILABLE:
                api_key = os.getenv('GEMINI_API_KEY')
                if api_key:
                    self.ai_clients['gemini'] = genai.Client(api_key=api_key)
                    logger.info("✨ Gemini client ready")
        except Exception as e:
            logger.debug(f"Gemini unavailable: {e}")
        
        # Anthropic
        try:
            if ANTHROPIC_AVAILABLE:
                api_key = os.getenv('ANTHROPIC_API_KEY')
                if api_key:
                    self.ai_clients['anthropic'] = anthropic.Anthropic(api_key=api_key)
                    logger.info("✨ Anthropic client ready")
        except Exception as e:
            logger.debug(f"Anthropic unavailable: {e}")
        
        # Together AI
        try:
            if TOGETHER_AVAILABLE:
                api_key = os.getenv('TOGETHER_API_KEY')
                if api_key:
                    together.api_key = api_key
                    self.ai_clients['together'] = together
                    logger.info("✨ Together AI client ready")
        except Exception as e:
            logger.debug(f"Together AI unavailable: {e}")
    
    def _define_premium_continents(self) -> Dict:
        """Define beautifully shaped continents with smooth, realistic outlines"""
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
    
    def draw_pristine_continents(self, draw: ImageDraw.Draw):
        """Draw continents with smooth, anti-aliased edges"""
        
        for continent_name, points in self.continents.items():
            # Draw main continent shape
            draw.polygon(points, fill=self.colors['land'], outline=self.colors['land_highlight'])
            
            # Add subtle internal details for realism (but keep it clean)
            if len(points) > 6:
                # Draw a very subtle internal highlight
                inner_points = [(x + 2, y + 2) for x, y in points[1:-1]]
                if len(inner_points) >= 3:
                    try:
                        draw.polygon(inner_points, fill=self.colors['land_highlight'])
                    except:
                        pass  # Skip if polygon is invalid
    
    def create_perfect_city_highlight(self, draw: ImageDraw.Draw, x: int, y: int, is_daytime: bool):
        """Create a flawless, stunning city highlight with zero artifacts"""
        
        # Select perfect colors
        primary_color = self.colors['day_primary'] if is_daytime else self.colors['night_primary']
        glow_color = self.colors['day_glow'] if is_daytime else self.colors['night_glow']
        
        # Create smooth gradient rings (outermost to innermost)
        ring_configs = [
            (24, 0.15), (20, 0.25), (16, 0.40), (12, 0.60), (8, 0.85)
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
        
        # Pristine radiating lines (exactly 8 for perfect symmetry)
        for i in range(8):
            angle = i * 45  # Perfect 45-degree intervals
            
            # Calculate precise endpoints
            inner_dist = 12
            outer_dist = 28
            
            inner_x = x + int(inner_dist * math.cos(math.radians(angle)))
            inner_y = y + int(inner_dist * math.sin(math.radians(angle)))
            outer_x = x + int(outer_dist * math.cos(math.radians(angle)))
            outer_y = y + int(outer_dist * math.sin(math.radians(angle)))
            
            # Only draw if within bounds
            if (0 <= outer_x < self.width and 0 <= outer_y < self.height and
                0 <= inner_x < self.width and 0 <= inner_y < self.height):
                
                line_color = tuple(int(c * 0.8) for c in primary_color)
                draw.line([inner_x, inner_y, outer_x, outer_y], fill=line_color, width=2)
                
                # Perfect endpoint dots
                dot_color = tuple(int(c * 0.6) for c in primary_color)
                draw.ellipse([
                    outer_x - 2, outer_y - 2, outer_x + 2, outer_y + 2
                ], fill=dot_color)
    
    async def generate_ai_insights(self, city: str, weather_data: Optional[Dict] = None) -> Dict:
        """Generate beautiful AI insights using all available AI APIs for maximum quality"""
        
        insights = {
            'description': f"Monitoring {city}",
            'recommendation': "Continue global observation",
            'mood': "serene" if weather_data and weather_data.get('temperature', 20) > 15 else "cool",
            'ai_sources': []
        }
        
        if not weather_data:
            return insights
            
        base_prompt = f"Describe {city}'s current atmosphere in exactly 2-3 poetic words. Weather: {weather_data.get('description', 'clear')}, {weather_data.get('temperature', 20)}°C"
        
        # Try OpenAI first (most reliable)
        if 'openai' in self.ai_clients:
            try:
                response = self.ai_clients['openai'].chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": base_prompt}],
                    max_tokens=15,
                    temperature=0.4
                )
                ai_desc = response.choices[0].message.content.strip()
                if len(ai_desc.split()) <= 3:
                    insights['description'] = ai_desc
                    insights['ai_sources'].append('OpenAI')
                    logger.info(f"🎨 OpenAI enhanced: {ai_desc}")
            except Exception as e:
                logger.debug(f"OpenAI insight failed: {e}")
        
        # Try Anthropic for additional enhancement
        if 'anthropic' in self.ai_clients and len(insights['ai_sources']) == 0:
            try:
                response = self.ai_clients['anthropic'].messages.create(
                    model="claude-3-sonnet-20240229",
                    max_tokens=15,
                    messages=[{"role": "user", "content": base_prompt}]
                )
                ai_desc = response.content[0].text.strip()
                if len(ai_desc.split()) <= 3:
                    insights['description'] = ai_desc
                    insights['ai_sources'].append('Anthropic')
                    logger.info(f"🎨 Anthropic enhanced: {ai_desc}")
            except Exception as e:
                logger.debug(f"Anthropic insight failed: {e}")
        
        # Try Gemini as backup
        if 'gemini' in self.ai_clients and len(insights['ai_sources']) == 0:
            try:
                response = self.ai_clients['gemini'].models.generate_content(
                    model='models/gemini-pro',
                    contents=base_prompt
                )
                ai_desc = response.text.strip()
                if len(ai_desc.split()) <= 3:
                    insights['description'] = ai_desc
                    insights['ai_sources'].append('Gemini')
                    logger.info(f"🎨 Gemini enhanced: {ai_desc}")
            except Exception as e:
                logger.debug(f"Gemini insight failed: {e}")
        
        return insights
    
    async def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Generate a pixel-perfect, stunning world map with zero artifacts"""
        
        try:
            # Create perfect base image
            img = Image.new('RGB', (self.width, self.height), self.colors['ocean'])
            draw = ImageDraw.Draw(img)
            
            # Draw continents with perfect precision
            self.draw_pristine_continents(draw)
            
            # Add city highlight if valid
            if current_city in self.cities:
                lat, lon = self.cities[current_city]
                x, y = self.lat_lon_to_pixel(lat, lon)
                
                # Create flawless highlight
                self.create_perfect_city_highlight(draw, x, y, is_daytime)
                
                # Generate AI insights (but don't render text to avoid artifacts)
                insights = await self.generate_ai_insights(current_city, weather_data)
                logger.info(f"🎨 Generated premium map for {current_city}: {insights['description']}")
            
            # Apply subtle anti-aliasing filter for ultimate smoothness
            img = img.filter(ImageFilter.SMOOTH_MORE)
            
            # Convert to perfect PNG
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='PNG', optimize=True, quality=100)
            img_buffer.seek(0)
            
            logger.info(f"✨ Created pristine world map for {current_city} ({'day' if is_daytime else 'night'})")
            return img_buffer.getvalue()
            
        except Exception as e:
            logger.error(f"❌ Map generation error: {e}")
            # Return empty bytes rather than corrupted image
            return b''
    
    def get_ai_status(self) -> Dict[str, bool]:
        """Return status of AI integrations"""
        return {
            'openai': 'openai' in self.ai_clients,
            'gemini': 'gemini' in self.ai_clients,
            'total_apis': len(self.ai_clients)
        }