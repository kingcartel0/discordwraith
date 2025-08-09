#!/usr/bin/env python3

import io
import math
import os
import asyncio
import base64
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

class AIRealisticWorldMapGenerator:
    """Generate stunning, realistic world maps using AI-generated satellite imagery with precise city markers"""
    
    def __init__(self):
        # Perfect dimensions for maximum clarity
        self.width = 900
        self.height = 450
        
        # Professional color palette for overlays
        self.colors = {
            'day_primary': (255, 215, 0),        # Pure gold
            'day_glow': (255, 245, 157),         # Soft golden glow
            'night_primary': (100, 200, 255),    # Bright blue
            'night_glow': (180, 220, 255),       # Cool blue glow
            'text': (255, 255, 255),             # Clean white
            'accent': (255, 255, 255)            # White accent
        }
        
        # Initialize all AI clients
        self.ai_clients = {}
        self._initialize_all_ai_clients()
        
        # Precise city coordinates for exact positioning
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
        
        # Cache for generated base maps
        self.base_map_cache = {}
        
        logger.info(f"✨ AI Realistic World Map Generator initialized with {len(self.ai_clients)} AI clients")
    
    def _initialize_all_ai_clients(self):
        """Initialize every available AI client for world map generation"""
        
        # OpenAI (for DALL-E image generation)
        try:
            api_key = os.getenv('OPENAI_API_KEY')
            if api_key:
                self.ai_clients['openai'] = OpenAI(api_key=api_key)
                logger.info("✨ OpenAI DALL-E ready for world map generation")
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
    
    def lat_lon_to_pixel(self, lat: float, lon: float) -> Tuple[int, int]:
        """Convert coordinates with pixel-perfect precision"""
        x = int((lon + 180) * self.width / 360)
        y = int((90 - lat) * self.height / 180)
        return max(0, min(self.width - 1, x)), max(0, min(self.height - 1, y))
    
    async def generate_realistic_base_map(self) -> Optional[Image.Image]:
        """Generate a realistic world map using AI image generation"""
        
        # Check cache first
        cache_key = "realistic_world_map_dark"
        if cache_key in self.base_map_cache:
            logger.info("📸 Using cached realistic world map")
            return self.base_map_cache[cache_key]
        
        if 'openai' not in self.ai_clients:
            logger.warning("❌ OpenAI DALL-E not available for realistic map generation")
            return None
        
        try:
            # Generate stunning realistic world map
            prompt = (
                "A stunning, dark, realistic satellite view of Earth showing all continents, "
                "high resolution NASA-style satellite imagery, deep blue oceans, detailed landmasses, "
                "natural colors, professional cartography, no labels or text, "
                "cinematic lighting, ultra-detailed geography, 900x450 aspect ratio"
            )
            
            response = self.ai_clients['openai'].images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1024x1024",
                quality="hd",
                n=1
            )
            
            # Download and process the generated image
            image_url = response.data[0].url
            import requests
            img_response = requests.get(image_url)
            
            if img_response.status_code == 200:
                # Load and resize to our dimensions
                img = Image.open(io.BytesIO(img_response.content))
                img = img.resize((self.width, self.height), Image.Resampling.LANCZOS)
                
                # Enhance for better contrast
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(1.2)
                
                # Cache the result
                self.base_map_cache[cache_key] = img
                logger.info("✨ Generated stunning realistic world map using DALL-E")
                return img
            else:
                logger.error(f"❌ Failed to download generated map: {img_response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Failed to generate realistic map: {e}")
            return None
    
    def create_beautiful_day_icon(self, draw: ImageDraw.Draw, x: int, y: int):
        """Create a stunning sun icon for daytime"""
        
        primary_color = self.colors['day_primary']
        glow_color = self.colors['day_glow']
        
        # Outer glow rings
        for radius, alpha in [(25, 0.1), (20, 0.2), (15, 0.4)]:
            ring_color = tuple(int(c * alpha) for c in glow_color)
            draw.ellipse([x - radius, y - radius, x + radius, y + radius], outline=ring_color, width=2)
        
        # Sun center with gradient
        for r in range(8, 0, -1):
            alpha = 0.4 + (0.6 * (8 - r) / 8)
            sun_color = tuple(int(c * alpha) for c in primary_color)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=sun_color)
        
        # 8 perfect sun rays
        for i in range(8):
            angle = i * 45
            inner_dist, outer_dist = 12, 18
            
            inner_x = x + int(inner_dist * math.cos(math.radians(angle)))
            inner_y = y + int(inner_dist * math.sin(math.radians(angle)))
            outer_x = x + int(outer_dist * math.cos(math.radians(angle)))
            outer_y = y + int(outer_dist * math.sin(math.radians(angle)))
            
            if 0 <= outer_x < self.width and 0 <= outer_y < self.height:
                draw.line([inner_x, inner_y, outer_x, outer_y], fill=primary_color, width=3)
                draw.ellipse([outer_x - 1, outer_y - 1, outer_x + 1, outer_y + 1], fill=primary_color)
    
    def create_beautiful_night_icon(self, draw: ImageDraw.Draw, x: int, y: int):
        """Create a stunning moon and stars icon for nighttime"""
        
        primary_color = self.colors['night_primary']
        glow_color = self.colors['night_glow']
        
        # Outer glow
        for radius, alpha in [(25, 0.1), (20, 0.2), (15, 0.3)]:
            ring_color = tuple(int(c * alpha) for c in glow_color)
            draw.ellipse([x - radius, y - radius, x + radius, y + radius], outline=ring_color, width=1)
        
        # Moon with crescent
        moon_radius = 7
        draw.ellipse([x - moon_radius, y - moon_radius, x + moon_radius, y + moon_radius], fill=primary_color)
        
        # Crescent shadow
        shadow_offset = 2
        shadow_color = (20, 30, 50)  # Dark blue
        draw.ellipse([
            x - moon_radius + shadow_offset, y - moon_radius,
            x + moon_radius + shadow_offset, y + moon_radius
        ], fill=shadow_color)
        
        # Beautiful stars around the moon
        star_positions = [
            (x - 18, y - 12), (x + 15, y - 15), (x - 16, y + 14), 
            (x + 17, y + 10), (x - 22, y + 3), (x + 12, y + 18)
        ]
        
        for star_x, star_y in star_positions:
            if 0 <= star_x < self.width and 0 <= star_y < self.height:
                # Four-pointed star
                star_color = tuple(int(c * 0.9) for c in primary_color)
                draw.line([star_x - 2, star_y, star_x + 2, star_y], fill=star_color, width=1)
                draw.line([star_x, star_y - 2, star_x, star_y + 2], fill=star_color, width=1)
                draw.ellipse([star_x - 1, star_y - 1, star_x + 1, star_y + 1], fill=star_color)
    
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
        
        # Try OpenAI first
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
        
        return result
    
    async def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Generate a stunning, realistic world map with AI-generated base and beautiful city markers"""
        
        try:
            # Generate or get cached realistic base map
            base_map = await self.generate_realistic_base_map()
            
            if base_map is None:
                # Fallback to dark professional base
                base_map = Image.new('RGB', (self.width, self.height), (15, 25, 40))
                logger.info("📸 Using fallback dark base map")
            
            # Create drawing context
            draw = ImageDraw.Draw(base_map)
            
            # Add beautiful city marker
            if current_city in self.cities:
                lat, lon = self.cities[current_city]
                x, y = self.lat_lon_to_pixel(lat, lon)
                
                # Create stunning day/night icon
                if is_daytime:
                    self.create_beautiful_day_icon(draw, x, y)
                else:
                    self.create_beautiful_night_icon(draw, x, y)
                
                # Generate AI-enhanced description
                enhancement = await self.generate_ai_enhanced_description(current_city, weather_data)
                
                ai_info = f" (Enhanced: {', '.join(enhancement['ai_sources'])})" if enhancement['ai_sources'] else ""
                logger.info(f"✨ Created realistic AI world map for {current_city}: {enhancement['description']}{ai_info}")
            
            # Final enhancement for crystal clarity
            enhancer = ImageEnhance.Sharpness(base_map)
            base_map = enhancer.enhance(1.1)
            
            # Convert to perfect PNG
            img_buffer = io.BytesIO()
            base_map.save(img_buffer, format='PNG', optimize=True, quality=95)
            img_buffer.seek(0)
            
            map_data = img_buffer.getvalue()
            logger.info(f"🎨 Realistic AI world map generated: {len(map_data)} bytes ({'day' if is_daytime else 'night'})")
            return map_data
            
        except Exception as e:
            logger.error(f"❌ Realistic AI map generation failed: {e}")
            return b''
    
    def get_ai_status(self) -> Dict[str, bool]:
        """Return comprehensive AI integration status"""
        return {
            'openai_dalle': 'openai' in self.ai_clients,
            'gemini': 'gemini' in self.ai_clients,
            'anthropic': 'anthropic' in self.ai_clients,
            'total_apis': len(self.ai_clients),
            'realistic_maps_ready': 'openai' in self.ai_clients
        }

# Backward-compatible wrapper
class WorldMapGenerator:
    """Upgraded world map generator using AI-generated realistic base maps"""
    
    def __init__(self):
        self.ai_generator = AIRealisticWorldMapGenerator()
        logger.info("✨ World Map Generator upgraded to AI Realistic version")
    
    def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Create world map - synchronous interface"""
        try:
            return asyncio.run(
                self.ai_generator.create_world_map(current_city, is_daytime, weather_data)
            )
        except Exception as e:
            logger.error(f"❌ Sync wrapper failed: {e}")
            return b''
    
    async def create_world_map_async(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Create world map - async interface"""
        return await self.ai_generator.create_world_map(current_city, is_daytime, weather_data)