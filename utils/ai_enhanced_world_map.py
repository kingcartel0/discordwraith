#!/usr/bin/env python3

import io
import math
import json
import os
from PIL import Image, ImageDraw, ImageFont
from typing import Dict, Tuple, List, Optional
import logging
import openai
from openai import OpenAI

logger = logging.getLogger(__name__)

class AIEnhancedWorldMapGenerator:
    """AI-Enhanced world map generator with intelligent features and dynamic recommendations"""
    
    def __init__(self):
        # World map dimensions
        self.width = 800
        self.height = 400
        
        # Enhanced color palette
        self.day_color = (255, 215, 0)  # Golden yellow for daytime
        self.night_color = (70, 130, 180)  # Steel blue for nighttime
        self.continent_color = (45, 65, 85)  # Refined blue-gray
        self.background_color = (12, 20, 30)  # Deep navy
        self.accent_color = (100, 150, 200)  # Light blue accents
        
        # Initialize OpenAI client
        self.openai_client = None
        try:
            api_key = os.getenv('OPENAI_API_KEY')
            if api_key:
                self.openai_client = OpenAI(api_key=api_key)
                logger.info("✅ OpenAI client initialized for AI enhancements")
        except Exception as e:
            logger.warning(f"⚠️ OpenAI initialization failed: {e}")
        
        # Enhanced city database with more details
        self.city_coords = {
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
        
        # Continent data for enhanced drawing
        self.continents = {
            'North America': {
                'bounds': [(-170, 70), (-50, 15)],
                'shape': 'complex',
                'cities': ['New York', 'Los Angeles', 'Toronto', 'Mexico City']
            },
            'South America': {
                'bounds': [(-85, 15), (-35, -55)],
                'shape': 'elongated',
                'cities': ['Buenos Aires']
            },
            'Europe': {
                'bounds': [(-15, 75), (45, 35)],
                'shape': 'complex',
                'cities': ['London', 'Paris', 'Berlin', 'Moscow']
            },
            'Africa': {
                'bounds': [(-20, 35), (55, -35)],
                'shape': 'oval',
                'cities': ['Lagos', 'Cape Town']
            },
            'Asia': {
                'bounds': [(45, 80), (180, 5)],
                'shape': 'massive',
                'cities': ['Tokyo', 'Singapore', 'Hong Kong', 'Mumbai', 'Istanbul', 'Bangkok', 'Seoul']
            },
            'Australia': {
                'bounds': [(110, 10), (180, -50)],
                'shape': 'oval',
                'cities': ['Sydney']
            }
        }
    
    def lat_lon_to_pixel(self, lat: float, lon: float) -> Tuple[int, int]:
        """Convert latitude/longitude to pixel coordinates"""
        x = int((lon + 180) * self.width / 360)
        y = int((90 - lat) * self.height / 180)
        x = max(0, min(self.width - 1, x))
        y = max(0, min(self.height - 1, y))
        return x, y
    
    async def generate_ai_weather_description(self, city: str, weather_data: Dict) -> str:
        """Generate AI-powered creative weather descriptions"""
        if not self.openai_client:
            return f"{weather_data.get('description', 'clear')}"
        
        try:
            prompt = f"""Create a brief, atmospheric weather description for {city}. 
Current conditions: {weather_data.get('description', 'clear')}, {weather_data.get('temperature', 20)}°C
Make it evocative and city-specific in 8-12 words maximum."""
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=50,
                temperature=0.7
            )
            
            ai_description = response.choices[0].message.content.strip()
            logger.info(f"🤖 AI weather description for {city}: {ai_description}")
            return ai_description
            
        except Exception as e:
            logger.warning(f"⚠️ AI weather description failed: {e}")
            return f"{weather_data.get('description', 'clear')}"
    
    async def suggest_next_city(self, current_city: str, weather_conditions: Dict) -> str:
        """AI-powered dynamic city recommendations based on conditions"""
        if not self.openai_client:
            return "Rotating to next scheduled location"
        
        try:
            city_list = list(self.city_coords.keys())
            prompt = f"""Given that we're currently monitoring {current_city} with weather: {weather_conditions.get('description', 'clear')}, 
suggest the most interesting next city to monitor from this list: {city_list}. 
Consider time zones, weather patterns, and global interest. Respond with just the city name."""
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=20,
                temperature=0.8
            )
            
            suggested_city = response.choices[0].message.content.strip()
            if suggested_city in city_list:
                logger.info(f"🤖 AI suggested next city: {suggested_city}")
                return suggested_city
            
        except Exception as e:
            logger.warning(f"⚠️ AI city suggestion failed: {e}")
        
        return "Rotating to next scheduled location"
    
    def draw_enhanced_continents(self, draw: ImageDraw.Draw):
        """Draw enhanced continent shapes with improved visual appeal"""
        
        # North America - more realistic shape
        na_points = [(80, 90), (60, 120), (70, 160), (120, 180), (180, 170), (220, 140), (200, 100), (150, 80)]
        draw.polygon(na_points, fill=self.continent_color, outline=self.accent_color)
        
        # South America - elongated and tapered
        sa_points = [(140, 220), (120, 240), (130, 300), (160, 360), (180, 350), (170, 280), (160, 240)]
        draw.polygon(sa_points, fill=self.continent_color, outline=self.accent_color)
        
        # Europe - complex coastline
        eu_points = [(350, 120), (340, 140), (360, 160), (400, 150), (420, 130), (410, 110), (380, 105)]
        draw.polygon(eu_points, fill=self.continent_color, outline=self.accent_color)
        
        # Africa - distinctive shape
        af_points = [(360, 160), (350, 180), (355, 220), (370, 280), (400, 300), (430, 290), (440, 250), (435, 200), (420, 170)]
        draw.polygon(af_points, fill=self.continent_color, outline=self.accent_color)
        
        # Asia - massive continent
        as_points = [(420, 90), (450, 80), (550, 85), (650, 100), (680, 130), (670, 180), (620, 220), (500, 210), (450, 180), (430, 140)]
        draw.polygon(as_points, fill=self.continent_color, outline=self.accent_color)
        
        # Australia - island continent
        au_points = [(590, 280), (580, 300), (590, 320), (630, 315), (640, 295), (620, 280)]
        draw.polygon(au_points, fill=self.continent_color, outline=self.accent_color)
    
    def add_enhanced_visual_effects(self, draw: ImageDraw.Draw, x: int, y: int, highlight_color: Tuple[int, int, int], is_daytime: bool):
        """Add sophisticated visual effects around the highlighted city"""
        
        # Pulsing center dot with gradient effect
        for radius in range(1, 9):
            alpha = 1.0 - (radius / 9.0)
            effect_color = tuple(int(c * alpha) for c in highlight_color)
            draw.ellipse([x - radius, y - radius, x + radius, y + radius], fill=effect_color)
        
        # Animated ripple rings
        for ring in range(3):
            ring_radius = 15 + ring * 8
            ring_alpha = 0.8 - ring * 0.25
            ring_color = tuple(int(c * ring_alpha) for c in highlight_color)
            draw.ellipse([
                x - ring_radius, y - ring_radius,
                x + ring_radius, y + ring_radius
            ], outline=ring_color, width=2)
        
        # Dynamic radiating beams (more sophisticated)
        num_beams = 12 if is_daytime else 8
        for i in range(num_beams):
            angle = (360 / num_beams) * i
            
            # Inner beam
            inner_length = 20
            inner_x = x + int(inner_length * math.cos(math.radians(angle)))
            inner_y = y + int(inner_length * math.sin(math.radians(angle)))
            
            # Outer beam
            outer_length = 35
            outer_x = x + int(outer_length * math.cos(math.radians(angle)))
            outer_y = y + int(outer_length * math.sin(math.radians(angle)))
            
            if 0 <= outer_x < self.width and 0 <= outer_y < self.height:
                beam_color = tuple(int(c * 0.6) for c in highlight_color)
                draw.line([inner_x, inner_y, outer_x, outer_y], fill=beam_color, width=3)
                
                # Add beam endpoint glow
                draw.ellipse([outer_x - 3, outer_y - 3, outer_x + 3, outer_y + 3], 
                           fill=tuple(int(c * 0.4) for c in highlight_color))
        
        # Time-based effects
        if is_daytime:
            # Sun rays effect for daytime
            for i in range(16):
                ray_angle = i * 22.5
                ray_length = 45
                ray_x = x + int(ray_length * math.cos(math.radians(ray_angle)))
                ray_y = y + int(ray_length * math.sin(math.radians(ray_angle)))
                
                if 0 <= ray_x < self.width and 0 <= ray_y < self.height:
                    ray_color = (255, 255, 150)  # Bright golden
                    draw.line([x, y, ray_x, ray_y], fill=ray_color, width=1)
        else:
            # Star field effect for nighttime
            import random
            random.seed(hash(f"{x}{y}"))  # Consistent positioning
            for _ in range(8):
                star_x = x + random.randint(-60, 60)
                star_y = y + random.randint(-60, 60)
                if 0 <= star_x < self.width and 0 <= star_y < self.height:
                    star_color = (150, 200, 255)  # Cool blue
                    draw.ellipse([star_x - 1, star_y - 1, star_x + 1, star_y + 1], fill=star_color)
    
    async def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Create an AI-enhanced world map with intelligent features"""
        try:
            # Create base image with enhanced background
            img = Image.new('RGB', (self.width, self.height), self.background_color)
            draw = ImageDraw.Draw(img)
            
            # Add subtle background texture
            for i in range(0, self.width, 20):
                for j in range(0, self.height, 20):
                    if (i + j) % 40 == 0:
                        texture_color = tuple(min(255, c + 3) for c in self.background_color)
                        draw.point((i, j), fill=texture_color)
            
            # Draw enhanced continents
            self.draw_enhanced_continents(draw)
            
            # Highlight current city with enhanced effects
            if current_city in self.city_coords:
                lat, lon = self.city_coords[current_city]
                x, y = self.lat_lon_to_pixel(lat, lon)
                
                # Choose enhanced colors based on day/night
                highlight_color = self.day_color if is_daytime else self.night_color
                
                # Add sophisticated visual effects
                self.add_enhanced_visual_effects(draw, x, y, highlight_color, is_daytime)
                
                # Add city label with better typography
                try:
                    # Try to load a better font, fallback to default
                    font = ImageFont.load_default()
                    text_color = (255, 255, 255) if not is_daytime else (50, 50, 50)
                    
                    # City name with shadow effect
                    shadow_offset = 1
                    draw.text((x + 15 + shadow_offset, y - 10 + shadow_offset), current_city, 
                             font=font, fill=(0, 0, 0))  # Shadow
                    draw.text((x + 15, y - 10), current_city, 
                             font=font, fill=text_color)  # Main text
                except Exception:
                    pass  # Skip text if font issues
            
            # Convert to bytes
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='PNG', optimize=True, quality=95)
            img_buffer.seek(0)
            
            logger.info(f"✅ Generated AI-enhanced world map for {current_city} ({'day' if is_daytime else 'night'})")
            return img_buffer.getvalue()
            
        except Exception as e:
            logger.error(f"❌ Error generating AI-enhanced world map: {e}")
            return b''