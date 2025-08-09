#!/usr/bin/env python3

# Import the new crystal-clear implementation
from .crystal_clear_world_map import WorldMapGenerator

# Keep the old implementation as backup
import io
import math
from PIL import Image, ImageDraw
from typing import Dict, Tuple
import logging

logger = logging.getLogger(__name__)

class BasicWorldMapGenerator:
    """Generate clean minimalist world maps with city highlighting based on day/night"""
    
    def __init__(self):
        # World map dimensions (standard 2:1 ratio)
        self.width = 800
        self.height = 400
        
        # Colors
        self.day_color = (255, 255, 0)  # Bright yellow for daytime
        self.night_color = (70, 130, 180)  # Steel blue for nighttime
        self.continent_color = (40, 60, 80)  # Dark blue-gray for continents
        self.background_color = (15, 25, 35)  # Dark navy background
        
        # City coordinates mapping (latitude, longitude)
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
    
    def lat_lon_to_pixel(self, lat: float, lon: float) -> Tuple[int, int]:
        """Convert latitude/longitude to pixel coordinates"""
        # Convert longitude (-180 to 180) to x (0 to width)
        x = int((lon + 180) * self.width / 360)
        
        # Convert latitude (90 to -90) to y (0 to height)
        y = int((90 - lat) * self.height / 180)
        
        # Ensure coordinates are within bounds
        x = max(0, min(self.width - 1, x))
        y = max(0, min(self.height - 1, y))
        
        return x, y
    
    def draw_simple_continents(self, draw):
        """Draw simplified continent shapes instead of complex country borders"""
        # Use simple ellipses and rectangles to represent continents
        
        # North America (approximated)
        draw.ellipse([50, 80, 220, 180], fill=self.continent_color)
        
        # South America (approximated)
        draw.ellipse([120, 220, 200, 360], fill=self.continent_color)
        
        # Europe (approximated)
        draw.ellipse([350, 100, 420, 160], fill=self.continent_color)
        
        # Africa (approximated)
        draw.ellipse([360, 160, 440, 300], fill=self.continent_color)
        
        # Asia (approximated)
        draw.ellipse([420, 80, 650, 220], fill=self.continent_color)
        
        # Australia (approximated)
        draw.ellipse([580, 280, 640, 320], fill=self.continent_color)
    
    def create_world_map(self, current_city: str, is_daytime: bool) -> bytes:
        """Create a clean minimalist world map with highlighted current city"""
        try:
            # Create base image
            img = Image.new('RGB', (self.width, self.height), self.background_color)
            draw = ImageDraw.Draw(img)
            
            # Draw simplified continents
            self.draw_simple_continents(draw)
            
            # Highlight current city
            if current_city in self.city_coords:
                lat, lon = self.city_coords[current_city]
                x, y = self.lat_lon_to_pixel(lat, lon)
                
                # Choose color based on day/night
                highlight_color = self.day_color if is_daytime else self.night_color
                
                # Draw main highlight dot
                dot_radius = 8
                draw.ellipse([
                    x - dot_radius, y - dot_radius,
                    x + dot_radius, y + dot_radius
                ], fill=highlight_color)
                
                # Draw outer glow rings
                for i in range(3):
                    glow_radius = 12 + i * 4
                    glow_alpha = 0.6 - i * 0.2
                    glow_color = tuple(int(c * glow_alpha) for c in highlight_color)
                    
                    draw.ellipse([
                        x - glow_radius, y - glow_radius,
                        x + glow_radius, y + glow_radius
                    ], outline=glow_color, width=2)
                
                # Add radiating lines
                for angle in range(0, 360, 45):  # 8 lines radiating out
                    line_length = 25
                    end_x = x + int(line_length * math.cos(math.radians(angle)))
                    end_y = y + int(line_length * math.sin(math.radians(angle)))
                    
                    # Ensure line ends are within bounds
                    if 0 <= end_x < self.width and 0 <= end_y < self.height:
                        line_color = tuple(int(c * 0.7) for c in highlight_color)
                        draw.line([x, y, end_x, end_y], fill=line_color, width=2)
                
                # Add small dots at line ends for extra visual appeal
                for angle in range(0, 360, 45):
                    dot_distance = 30
                    dot_x = x + int(dot_distance * math.cos(math.radians(angle)))
                    dot_y = y + int(dot_distance * math.sin(math.radians(angle)))
                    
                    if 0 <= dot_x < self.width and 0 <= dot_y < self.height:
                        dot_color = tuple(int(c * 0.5) for c in highlight_color)
                        draw.ellipse([
                            dot_x - 2, dot_y - 2,
                            dot_x + 2, dot_y + 2
                        ], fill=dot_color)
            
            # Convert to bytes
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='PNG', optimize=True)
            img_buffer.seek(0)
            
            logger.info(f"✅ Generated world map for {current_city} ({'day' if is_daytime else 'night'})")
            return img_buffer.getvalue()
            
        except Exception as e:
            logger.error(f"❌ Error generating world map: {e}")
            return b''