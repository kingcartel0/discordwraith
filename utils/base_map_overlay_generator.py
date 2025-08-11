#!/usr/bin/env python3

import io
import math
import os
import asyncio
import json
import requests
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

class BaseMapOverlayGenerator:
    """Generate world maps using high-quality base image with precise city overlays"""
    
    def __init__(self):
        # Base map configuration
        self.base_map_path = "assets/new_world_map.png"
        self.fallback_map_path = "attached_assets/Black World Map Wallpaper HD In Travel N_1754783424205.jpg"
        
        # Initialize AI clients
        self.ai_clients = {}
        self._initialize_ai_clients()
        
        # Precise real-world city coordinates (verified from geographic databases)
        self.cities = {
            'New York': (40.7128, -74.0060),
            'London': (51.5074, -0.1278),
            'Tokyo': (35.6762, 139.6503),
            'Paris': (48.8566, 2.3522),  # Verified: Central Paris coordinates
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
            'Istanbul': (41.0082, 28.9784),  # Verified: Bosphorus strait position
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
        
        # Military colors for overlays - enhanced brightness
        self.colors = {
            'day_primary': (255, 240, 0),       # Brighter gold sun
            'day_glow': (255, 250, 120),        # Brighter sun glow
            'day_ring': (255, 220, 80),         # Brighter outer ring
            'night_primary': (120, 200, 255),   # Brighter blue moon
            'night_glow': (180, 220, 255),      # Brighter moon glow  
            'night_ring': (100, 170, 240),      # Brighter outer ring
            'text': (255, 255, 255),            # White text
        }
        
        logger.info(f"✨ Base Map Overlay Generator initialized with {len(self.ai_clients)} AI clients")
    
    def _initialize_ai_clients(self):
        """Initialize all AI clients for tactical descriptions"""
        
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
    
    def load_base_map(self) -> Optional[Image.Image]:
        """Load the high-quality base world map image"""
        
        # Try primary map first
        try:
            if os.path.exists(self.base_map_path):
                img = Image.open(self.base_map_path)
                logger.info(f"✅ Loaded primary base map: {img.size}")
                return img
        except Exception as e:
            logger.debug(f"Primary map failed: {e}")
        
        # Try fallback map
        try:
            if os.path.exists(self.fallback_map_path):
                img = Image.open(self.fallback_map_path)
                logger.info(f"✅ Loaded fallback base map: {img.size}")
                return img
        except Exception as e:
            logger.debug(f"Fallback map failed: {e}")
        
        logger.error("❌ No base map available")
        return None
    
    def lat_lon_to_pixel(self, lat: float, lon: float, img_width: int, img_height: int) -> Tuple[int, int]:
        """Convert geographic coordinates to pixel coordinates with precision for new map (1024x573)"""
        
        # For the new map (1024x573), calibrated for accurate positioning
        # This appears to be an equirectangular projection with border padding
        
        # Map boundaries adjustment for the new 1024x573 map
        # Account for decorative borders and actual world map area
        
        # Longitude: -180 to 180 maps to approximately 15 to 1009 (accounting for border)
        map_left_margin = 15  # pixels
        map_right_margin = 15  # pixels
        usable_width = img_width - map_left_margin - map_right_margin
        x = int(round(map_left_margin + (lon + 180) * usable_width / 360))
        
        # Latitude: 90 to -90 maps to approximately 25 to 548 (accounting for border)
        map_top_margin = 25  # pixels  
        map_bottom_margin = 25  # pixels
        usable_height = img_height - map_top_margin - map_bottom_margin
        y = int(round(map_top_margin + (90 - lat) * usable_height / 180))
        
        # Ensure coordinates are within image bounds
        x = max(0, min(img_width - 1, x))
        y = max(0, min(img_height - 1, y))
        
        # Debug log for major cities to verify positioning
        city_name = ""
        if abs(lat - 48.8566) < 0.001 and abs(lon - 2.3522) < 0.001:
            city_name = "Paris"
        elif abs(lat - 40.7128) < 0.001 and abs(lon + 74.0060) < 0.001:
            city_name = "New York"
        elif abs(lat - 51.5074) < 0.001 and abs(lon + 0.1278) < 0.001:
            city_name = "London"
        elif abs(lat - 35.6762) < 0.001 and abs(lon - 139.6503) < 0.001:
            city_name = "Tokyo"
        
        if city_name:
            logger.info(f"📍 {city_name} positioned: ({lat}, {lon}) -> pixel ({x}, {y}) scale {img_width/1024:.1f}")
        
        return x, y
    
    def create_sharp_day_icon(self, draw: ImageDraw.Draw, x: int, y: int, scale: float = 1.0):
        """Create sharp, modern daytime icon with enhanced visibility"""
        
        primary_color = self.colors['day_primary']
        glow_color = self.colors['day_glow']
        ring_color = self.colors['day_ring']
        
        base_size = int(14 * scale)  # Slightly larger for better visibility
        
        # Enhanced outer glow rings for better visibility
        for radius, alpha in [(int(40 * scale), 0.12), (int(32 * scale), 0.25), (int(24 * scale), 0.45)]:
            ring_alpha_color = tuple(int(c * alpha) for c in glow_color)
            draw.ellipse([x - radius, y - radius, x + radius, y + radius], outline=ring_alpha_color, width=3)
        
        # Sharp sun rays (12 rays for precision) - enhanced visibility
        for i in range(12):
            angle = i * 30  # 12 rays = 360/12 = 30 degrees apart
            inner_dist = int(16 * scale)  # Slightly longer
            outer_dist = int(28 * scale)  # Extended reach
            
            inner_x = x + int(inner_dist * math.cos(math.radians(angle)))
            inner_y = y + int(inner_dist * math.sin(math.radians(angle)))
            outer_x = x + int(outer_dist * math.cos(math.radians(angle)))
            outer_y = y + int(outer_dist * math.sin(math.radians(angle)))
            
            # Thicker rays for better visibility
            draw.line([inner_x, inner_y, outer_x, outer_y], fill=primary_color, width=int(5 * scale))
        
        # Central sun with enhanced gradient effect
        for r in range(base_size, 0, -1):
            alpha = 0.4 + (0.6 * (base_size - r) / base_size)  # Brighter gradient
            sun_color = tuple(int(c * alpha) for c in primary_color)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=sun_color)
        
        # Bright center with enhanced visibility
        center_size = int(base_size * 0.7)  # Larger center
        draw.ellipse([x - center_size, y - center_size, x + center_size, y + center_size], fill=primary_color)
        
        # Add ultra-bright core for maximum visibility
        ultra_center = int(base_size * 0.4)
        ultra_bright = tuple(min(255, int(c * 1.1)) for c in primary_color)
        draw.ellipse([x - ultra_center, y - ultra_center, x + ultra_center, y + ultra_center], fill=ultra_bright)
    
    def create_sharp_night_icon(self, draw: ImageDraw.Draw, x: int, y: int, scale: float = 1.0):
        """Create sharp, modern nighttime icon with enhanced visibility"""
        
        primary_color = self.colors['night_primary']
        glow_color = self.colors['night_glow']
        ring_color = self.colors['night_ring']
        
        base_size = int(12 * scale)  # Larger for better visibility
        
        # Enhanced outer glow rings for better visibility
        for radius, alpha in [(int(35 * scale), 0.15), (int(26 * scale), 0.3), (int(18 * scale), 0.5)]:
            ring_alpha_color = tuple(int(c * alpha) for c in glow_color)
            draw.ellipse([x - radius, y - radius, x + radius, y + radius], outline=ring_alpha_color, width=3)
        
        # Crescent moon with enhanced precision and brightness
        moon_radius = base_size
        
        # Full moon circle with brighter color
        enhanced_moon_color = tuple(min(255, int(c * 1.1)) for c in primary_color)
        draw.ellipse([x - moon_radius, y - moon_radius, x + moon_radius, y + moon_radius], fill=enhanced_moon_color)
        
        # Create crescent by drawing shadow circle
        shadow_offset = int(moon_radius * 0.35)  # Adjusted for better crescent shape
        shadow_size = int(moon_radius * 0.75)
        draw.ellipse([
            x - shadow_size + shadow_offset, y - shadow_size,
            x + shadow_size + shadow_offset, y + shadow_size
        ], fill=(0, 0, 0))  # Black shadow to create crescent
        
        # Enhanced tactical stars around moon - brighter and more visible
        star_positions = [
            (x - int(22 * scale), y - int(16 * scale)),
            (x + int(20 * scale), y - int(14 * scale)),
            (x - int(18 * scale), y + int(20 * scale)),
            (x + int(24 * scale), y + int(16 * scale)),
            (x - int(28 * scale), y + int(10 * scale)),
            (x + int(17 * scale), y + int(24 * scale))
        ]
        
        for star_x, star_y in star_positions:
            # Enhanced 4-point military stars with better visibility
            star_size = int(4 * scale)  # Larger stars
            enhanced_star_color = tuple(min(255, int(c * 1.15)) for c in primary_color)
            
            # Thicker star lines for better visibility
            draw.line([star_x - star_size, star_y, star_x + star_size, star_y], fill=enhanced_star_color, width=int(4 * scale))
            draw.line([star_x, star_y - star_size, star_x, star_y + star_size], fill=enhanced_star_color, width=int(4 * scale))
            
            # Add small glow around stars for extra visibility
            mini_glow = int(2 * scale)
            star_glow_color = tuple(int(c * 0.3) for c in enhanced_star_color)
            draw.ellipse([star_x - mini_glow, star_y - mini_glow, star_x + mini_glow, star_y + mini_glow], fill=star_glow_color)
    
    async def generate_tactical_description(self, city: str, weather_data: Optional[Dict] = None) -> Dict:
        """Generate tactical descriptions using AI APIs"""
        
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
        
        # Try OpenAI for fastest response
        if 'openai' in self.ai_clients:
            try:
                response = self.ai_clients['openai'].chat.completions.create(
                    model="gpt-4o",
                    messages=[{
                        "role": "system", 
                        "content": "Create tactical military descriptions in exactly 2-3 words. Be strategic and atmospheric."
                    }, {
                        "role": "user", 
                        "content": f"Tactical description for {city}. Weather: {weather_desc}, {temp}°C."
                    }],
                    max_tokens=8,
                    temperature=0.3
                )
                
                ai_desc = response.choices[0].message.content.strip().replace('"', '').replace('.', '')
                if len(ai_desc.split()) <= 3 and len(ai_desc) > 3:
                    result['description'] = ai_desc
                    result['ai_sources'].append('OpenAI')
                    result['enhancement_level'] = 'tactical'
                    logger.info(f"🎯 Tactical: {city} - {ai_desc}")
                    
            except Exception as e:
                logger.debug(f"OpenAI tactical failed: {e}")
        
        return result
    
    async def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Generate world map using high-quality base image with precise city overlay"""
        
        try:
            # Load base map image
            base_img = self.load_base_map()
            if not base_img:
                logger.error("❌ No base map available")
                return b''
            
            # Convert to RGB if needed
            if base_img.mode != 'RGB':
                base_img = base_img.convert('RGB')
            
            # Get image dimensions
            img_width, img_height = base_img.size
            
            # Create drawing overlay
            overlay = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)
            
            # Add city indicator with precise coordinates
            if current_city in self.cities:
                lat, lon = self.cities[current_city]
                x, y = self.lat_lon_to_pixel(lat, lon, img_width, img_height)
                
                # Calculate scale based on image size (larger images get larger icons)
                scale = min(img_width / 1200, img_height / 600)  # Scale relative to typical size
                scale = max(0.8, min(2.0, scale))  # Clamp between 0.8x and 2.0x
                
                if is_daytime:
                    self.create_sharp_day_icon(draw, x, y, scale)
                else:
                    self.create_sharp_night_icon(draw, x, y, scale)
                
                # Special debugging for Paris positioning
                if current_city == "Paris":
                    logger.info(f"🗼 PARIS DEBUG: Coordinates ({lat}, {lon}) -> Pixel ({x}, {y}) on {img_width}x{img_height} map")
                    # Paris should be in western Europe, roughly 25-30% from left edge, 25-30% from top
                    expected_x_percent = (x / img_width) * 100
                    expected_y_percent = (y / img_height) * 100
                    logger.info(f"🗼 PARIS POSITION: {expected_x_percent:.1f}% from left, {expected_y_percent:.1f}% from top")
                
                logger.info(f"📍 City positioned: {current_city} at ({lat}, {lon}) -> pixel ({x}, {y}) scale {scale:.1f}")
            
            # Composite overlay onto base image
            final_img = Image.alpha_composite(base_img.convert('RGBA'), overlay)
            final_img = final_img.convert('RGB')
            
            # Enhance for military precision
            contrast_enhancer = ImageEnhance.Contrast(final_img)
            final_img = contrast_enhancer.enhance(1.2)
            
            sharpness_enhancer = ImageEnhance.Sharpness(final_img)
            final_img = sharpness_enhancer.enhance(1.3)
            
            # Apply slight smoothing for anti-aliasing
            final_img = final_img.filter(ImageFilter.SMOOTH_MORE)
            
            # Generate tactical description
            enhancement = await self.generate_tactical_description(current_city, weather_data)
            
            # Convert to high-quality PNG
            img_buffer = io.BytesIO()
            final_img.save(img_buffer, format='PNG', optimize=True, quality=100)
            img_buffer.seek(0)
            
            map_data = img_buffer.getvalue()
            
            ai_info = f" (Enhanced: {', '.join(enhancement['ai_sources'])})" if enhancement['ai_sources'] else ""
            logger.info(f"🗺️ Base map overlay generated: {len(map_data)} bytes ({'day' if is_daytime else 'night'}){ai_info}")
            logger.info(f"🎯 Tactical description: {current_city} - {enhancement['description']}")
            
            return map_data
            
        except Exception as e:
            logger.error(f"❌ Base map overlay generation failed: {e}")
            return b''

# Backward-compatible interfaces
class MilitaryWorldMapGenerator:
    """Upgraded to use base map overlay generator"""
    
    def __init__(self):
        self.base_overlay_generator = BaseMapOverlayGenerator()
        logger.info("✨ Military World Map upgraded to Base Map Overlay System")
    
    async def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Create world map using base image overlay"""
        return await self.base_overlay_generator.create_world_map(current_city, is_daytime, weather_data)

class WorldMapGenerator:
    """Synchronous wrapper for base map overlay generator"""
    
    def __init__(self):
        self.base_overlay_generator = BaseMapOverlayGenerator()
        logger.info("✨ World Map Generator upgraded to Base Map Overlay System")
    
    def create_world_map(self, current_city: str, is_daytime: bool, weather_data: Optional[Dict] = None) -> bytes:
        """Create world map - synchronous interface"""
        try:
            return asyncio.run(
                self.base_overlay_generator.create_world_map(current_city, is_daytime, weather_data)
            )
        except Exception as e:
            logger.error(f"❌ Sync wrapper failed: {e}")
            return b''