
#!/usr/bin/env python3
"""
World Banner Animator - Creates animated GIF with fading yellow dots
"""

import os
import requests
from PIL import Image, ImageDraw
import io
import numpy as np
from typing import Optional, List, Tuple
import asyncio
import aiohttp

class WorldBannerAnimator:
    """Creates animated world banner with fading yellow dots"""
    
    def __init__(self):
        # Multiple fallback URLs for the world map
        self.base_image_urls = [
            "https://i.ibb.co/LzLg3fYX/0worlddawgf.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/8/83/Equirectangular_projection_SW.jpg",
            "https://raw.githubusercontent.com/holtzy/D3-graph-gallery/master/DATA/world.png",
            "https://i.postimg.cc/BvqVYkzf/world-map-fallback.png"
        ]
        # Adjusted positions for the image dimensions (approximate positions on world map)
        self.dot_positions = [
            (120, 60),   # New York
            (180, 80),   # London  
            (220, 70),   # Moscow
            (260, 90),   # Dubai
            (280, 110),  # Mumbai
            (320, 80),   # Tokyo
            (350, 120),  # Singapore
            (380, 140),  # Sydney
            (80, 120),   # São Paulo
            (100, 100),  # Mexico City
            (140, 80),   # Toronto
            (200, 110),  # Istanbul
            (240, 120),  # Bangkok
            (70, 90),    # Los Angeles
            (170, 90),   # Paris
            (190, 80),   # Berlin
            (300, 100),  # Hong Kong
            (330, 90),   # Seoul
            (160, 160),  # Cape Town
            (220, 130),  # Lagos
            (90, 140),   # Buenos Aires
        ]
    
    def create_fallback_world_image(self) -> Image.Image:
        """Create a simple fallback world map image"""
        # Create a dark blue background (ocean color)
        width, height = 800, 400
        image = Image.new('RGBA', (width, height), (25, 42, 75, 255))  # Dark blue
        draw = ImageDraw.Draw(image)
        
        # Draw simple continent shapes
        # North America
        draw.ellipse([50, 80, 200, 180], fill=(34, 139, 34, 255))  # Forest green
        
        # South America  
        draw.ellipse([80, 200, 150, 320], fill=(34, 139, 34, 255))
        
        # Europe/Africa
        draw.ellipse([350, 60, 450, 280], fill=(34, 139, 34, 255))
        
        # Asia
        draw.ellipse([500, 40, 700, 200], fill=(34, 139, 34, 255))
        
        # Australia
        draw.ellipse([650, 280, 750, 340], fill=(34, 139, 34, 255))
        
        print(f"🎨 Created fallback world image: {width}x{height}")
        return image
        
    def download_base_image(self) -> Optional[Image.Image]:
        """Download the base world image using requests with fallback URLs"""
        for i, url in enumerate(self.base_image_urls):
            try:
                print(f"🌍 Attempting download {i+1}/{len(self.base_image_urls)}: {url}")
                response = requests.get(url, timeout=15, headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                })
                print(f"📡 Response status: {response.status_code}")
                
                if response.status_code == 200:
                    image_data = response.content
                    print(f"📥 Downloaded {len(image_data)} bytes")
                    image = Image.open(io.BytesIO(image_data))
                    if image.mode != 'RGBA':
                        image = image.convert('RGBA')
                    print(f"🖼️ Image size: {image.size}")
                    return image
                else:
                    print(f"❌ Failed to download: HTTP {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Error downloading from {url}: {e}")
                continue
        
        # If all URLs fail, create a simple fallback image
        print("🎨 Creating fallback world map image...")
        return self.create_fallback_world_image()
    
    def create_dot_frame(self, base_image: Image.Image, frame_number: int, total_frames: int) -> Image.Image:
        """Create a single frame with animated dots"""
        # Create a copy of the base image
        frame = base_image.copy()
        draw = ImageDraw.Draw(frame)
        
        # Calculate fade cycle (each dot fades in and out)
        for i, (x, y) in enumerate(self.dot_positions):
            # Offset each dot's animation cycle
            dot_offset = (i * total_frames // len(self.dot_positions)) % total_frames
            adjusted_frame = (frame_number + dot_offset) % total_frames
            
            # Calculate fade intensity (0.0 to 1.0)
            progress = adjusted_frame / total_frames
            fade_intensity = (np.sin(progress * 2 * np.pi) + 1) / 2  # Smooth sine wave fade
            
            # Color interpolation between yellow and dark grey
            yellow = (255, 215, 0)  # Bright yellow
            dark_grey = (64, 64, 64)  # Dark grey
            
            r = int(dark_grey[0] + (yellow[0] - dark_grey[0]) * fade_intensity)
            g = int(dark_grey[1] + (yellow[1] - dark_grey[1]) * fade_intensity)
            b = int(dark_grey[2] + (yellow[2] - dark_grey[2]) * fade_intensity)
            
            dot_color = (r, g, b, 255)
            
            # Draw dot with glow effect
            dot_size = int(3 + fade_intensity * 2)  # Vary size with fade
            
            # Draw outer glow
            glow_color = (r, g, b, int(128 * fade_intensity))
            draw.ellipse([x-dot_size-2, y-dot_size-2, x+dot_size+2, y+dot_size+2], 
                        fill=glow_color, outline=None)
            
            # Draw main dot
            draw.ellipse([x-dot_size, y-dot_size, x+dot_size, y+dot_size], 
                        fill=dot_color, outline=None)
    
        return frame
    
    def create_animated_banner(self, duration: float = 8.0, fps: int = 15) -> Optional[bytes]:
        """Create animated GIF banner"""
        try:
            print("🎬 Creating animated world banner...")
            
            # Download base image
            base_image = self.download_base_image()
            if not base_image:
                return None
            
            # Calculate frames
            total_frames = int(duration * fps)
            frame_duration = int(1000 / fps)  # Duration per frame in milliseconds
            
            frames = []
            
            print(f"🎬 Generating {total_frames} frames...")
            for frame_num in range(total_frames):
                frame = self.create_dot_frame(base_image, frame_num, total_frames)
                frames.append(frame)
                
                # Progress indicator
                if frame_num % 10 == 0:
                    progress = (frame_num / total_frames) * 100
                    print(f"🎬 Progress: {progress:.0f}%")
            
            # Save as animated GIF
            print("🎬 Encoding animated GIF...")
            gif_buffer = io.BytesIO()
            
            frames[0].save(
                gif_buffer,
                format='GIF',
                save_all=True,
                append_images=frames[1:],
                duration=frame_duration,
                loop=0,  # Infinite loop
                optimize=True,
                quality=85
            )
            
            gif_content = gif_buffer.getvalue()
            print(f"🎬 Created animated banner: {len(gif_content)/1024:.1f} KB")
            
            return gif_content
            
        except Exception as e:
            print(f"❌ Error creating animated banner: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def upload_animated_banner(self, gif_content: bytes) -> Optional[str]:
        """Upload animated banner to image host"""
        try:
            from utils.image_host import ImageHostManager
            
            image_host = ImageHostManager()
            filename = f"animated_world_banner_{int(asyncio.get_event_loop().time())}.gif"
            
            # Use sync upload method since we're not in async context
            import requests
            
            # Upload to imgbb
            api_key = os.getenv('IMGBB_API_KEY')
            if not api_key:
                print("❌ No IMGBB_API_KEY found")
                return None
                
            url = "https://api.imgbb.com/1/upload"
            
            import base64
            encoded_gif = base64.b64encode(gif_content).decode('utf-8')
            
            payload = {
                'key': api_key,
                'image': encoded_gif,
                'name': filename
            }
            
            response = requests.post(url, data=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    upload_url = result['data']['url']
                    print(f"🎬 Uploaded animated banner: {upload_url}")
                    return upload_url
                    
            print(f"❌ Upload failed: {response.status_code}")
            return None
                
        except Exception as e:
            print(f"❌ Error uploading animated banner: {e}")
            return None

# Global instance
world_banner_animator = WorldBannerAnimator()

def get_animated_world_banner() -> Optional[str]:
    """Get animated world banner URL (sync version)"""
    try:
        gif_content = world_banner_animator.create_animated_banner()
        if gif_content:
            return world_banner_animator.upload_animated_banner(gif_content)
        return None
    except Exception as e:
        print(f"❌ Error getting animated world banner: {e}")
        return None
