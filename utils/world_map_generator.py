#!/usr/bin/env python3

import io
import math
from PIL import Image, ImageDraw, ImageFont
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class WorldMapGenerator:
    """Generate dynamic world maps with city highlighting based on day/night"""
    
    def __init__(self):
        # World map dimensions (standard 2:1 ratio)
        self.width = 800
        self.height = 400
        
        # Colors
        self.day_color = (255, 255, 0)  # Bright yellow for daytime
        self.night_color = (70, 130, 180)  # Steel blue for nighttime
        self.country_border_color = (100, 100, 100)  # Gray for country borders
        self.background_color = (20, 20, 30)  # Dark background
        self.ocean_color = (10, 25, 40)  # Dark blue ocean
        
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
        
        # Country polygons (simplified major countries)
        self.country_polygons = self._get_country_polygons()
    
    def _get_country_polygons(self) -> Dict[str, List[Tuple[float, float]]]:
        """Get simplified country polygon coordinates"""
        return {
            'USA': [
                (-125, 48), (-125, 25), (-70, 25), (-70, 48), (-125, 48)
            ],
            'Canada': [
                (-140, 60), (-140, 50), (-55, 50), (-55, 60), (-140, 60)
            ],
            'Brazil': [
                (-75, 5), (-75, -35), (-35, -35), (-35, 5), (-75, 5)
            ],
            'Russia': [
                (20, 80), (20, 50), (180, 50), (180, 80), (20, 80)
            ],
            'China': [
                (75, 55), (75, 20), (135, 20), (135, 55), (75, 55)
            ],
            'Australia': [
                (110, -10), (110, -45), (155, -45), (155, -10), (110, -10)
            ],
            'India': [
                (68, 37), (68, 8), (97, 8), (97, 37), (68, 37)
            ],
            'Europe': [
                (-10, 72), (-10, 35), (40, 35), (40, 72), (-10, 72)
            ],
            'Africa': [
                (-20, 37), (-20, -35), (52, -35), (52, 37), (-20, 37)
            ],
            'Japan': [
                (129, 46), (129, 30), (146, 30), (146, 46), (129, 46)
            ]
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
    
    def draw_country_borders(self, draw: ImageDraw.Draw):
        """Draw simplified country borders"""
        for country, coords in self.country_polygons.items():
            # Convert lat/lon coordinates to pixels
            pixel_coords = []
            for lon, lat in coords:
                x, y = self.lat_lon_to_pixel(lat, lon)
                pixel_coords.append((x, y))
            
            # Draw country outline - use lines instead of polygon to avoid coordinate issues
            if len(pixel_coords) > 2:
                try:
                    for i in range(len(pixel_coords)):
                        start = pixel_coords[i]
                        end = pixel_coords[(i + 1) % len(pixel_coords)]
                        draw.line([start, end], fill=self.country_border_color, width=1)
                except Exception as e:
                    logger.warning(f"Error drawing border for {country}: {e}")
    
    def create_world_map(self, current_city: str, is_daytime: bool) -> bytes:
        """Create a world map with highlighted current city"""
        try:
            # Create base image
            img = Image.new('RGB', (self.width, self.height), self.background_color)
            draw = ImageDraw.Draw(img)
            
            # Fill with ocean color
            draw.rectangle([0, 0, self.width, self.height], fill=self.ocean_color)
            
            # Draw country borders
            self.draw_country_borders(draw)
            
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
                
                # Draw simple outer glow (simplified to avoid alpha compositing issues)
                glow_radius = 12
                for i in range(3):
                    current_radius = glow_radius + i * 2
                    # Use a dimmed version of the highlight color for glow
                    glow_color = tuple(int(c * (0.6 - i * 0.2)) for c in highlight_color)
                    
                    draw.ellipse([
                        x - current_radius, y - current_radius,
                        x + current_radius, y + current_radius
                    ], outline=glow_color, width=1)
                
                # Add simple radiating lines instead of dots to avoid coordinate errors
                for angle in range(0, 360, 45):  # 8 lines radiating out
                    end_x = x + int(15 * math.cos(math.radians(angle)))
                    end_y = y + int(15 * math.sin(math.radians(angle)))
                    
                    # Ensure line ends are within bounds
                    if 0 <= end_x < self.width and 0 <= end_y < self.height:
                        line_color = tuple(int(c * 0.8) for c in highlight_color)  # Dimmer version
                        draw.line([x, y, end_x, end_y], fill=line_color, width=2)
            
            # Convert to bytes
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='PNG', optimize=True)
            img_buffer.seek(0)
            
            logger.info(f"✅ Generated world map for {current_city} ({'day' if is_daytime else 'night'})")
            return img_buffer.getvalue()
            
        except Exception as e:
            logger.error(f"❌ Error generating world map: {e}")
            return b''

    def create_animated_world_map(self, current_city: str, is_daytime: bool, frames: int = 12) -> bytes:
        """Create an animated GIF world map with pulsing city highlight"""
        try:
            frame_images = []
            
            for frame in range(frames):
                # Create base map
                img = Image.new('RGB', (self.width, self.height), self.background_color)
                draw = ImageDraw.Draw(img)
                
                # Fill with ocean color
                draw.rectangle([0, 0, self.width, self.height], fill=self.ocean_color)
                
                # Draw country borders
                self.draw_country_borders(draw)
                
                # Animate city highlight
                if current_city in self.city_coords:
                    lat, lon = self.city_coords[current_city]
                    x, y = self.lat_lon_to_pixel(lat, lon)
                    
                    # Choose color based on day/night
                    base_color = self.day_color if is_daytime else self.night_color
                    
                    # Calculate pulsing intensity
                    pulse_intensity = (math.sin(frame * 2 * math.pi / frames) + 1) / 2  # 0 to 1
                    
                    # Adjust color intensity based on pulse
                    highlight_color = tuple(int(c * (0.5 + 0.5 * pulse_intensity)) for c in base_color)
                    
                    # Draw main dot with pulsing size
                    base_radius = 6
                    pulse_radius = int(base_radius + 3 * pulse_intensity)
                    
                    draw.ellipse([
                        x - pulse_radius, y - pulse_radius,
                        x + pulse_radius, y + pulse_radius
                    ], fill=highlight_color)
                    
                    # Draw outer glow with pulsing effect
                    glow_radius = int(12 + 6 * pulse_intensity)
                    for i in range(3):
                        current_radius = glow_radius + i * 2
                        alpha = int((80 - i * 25) * pulse_intensity)
                        
                        # Create glow effect
                        glow_img = Image.new('RGBA', (self.width, self.height), (0, 0, 0, 0))
                        glow_draw = ImageDraw.Draw(glow_img)
                        glow_color = (*base_color, alpha)
                        glow_draw.ellipse([
                            x - current_radius, y - current_radius,
                            x + current_radius, y + current_radius
                        ], fill=glow_color)
                        
                        # Composite glow
                        img = Image.alpha_composite(img.convert('RGBA'), glow_img).convert('RGB')
                
                frame_images.append(img)
            
            # Create animated GIF
            gif_buffer = io.BytesIO()
            frame_images[0].save(
                gif_buffer,
                format='GIF',
                save_all=True,
                append_images=frame_images[1:],
                duration=150,  # 150ms per frame
                loop=0,
                optimize=True
            )
            
            gif_buffer.seek(0)
            logger.info(f"✅ Generated animated world map for {current_city} ({'day' if is_daytime else 'night'})")
            return gif_buffer.getvalue()
            
        except Exception as e:
            logger.error(f"❌ Error generating animated world map: {e}")
            # Fallback to static map
            return self.create_world_map(current_city, is_daytime)