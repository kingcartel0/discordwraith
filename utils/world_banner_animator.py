
#!/usr/bin/env python3
"""
World Banner Animator - Creates animated GIF with fading yellow dots
"""

import os
import requests
from PIL import Image, ImageDraw, ImageEnhance
import io
import numpy as np
from typing import Optional, List, Tuple
import asyncio
import aiohttp

class WorldBannerAnimator:
    """Creates animated world banner with fading yellow dots"""
    
    def __init__(self):
        self.base_image_url = "https://i.ibb.co/LzLg3fYX/0worlddawgf.jpg"
        self.dot_positions = [
            # Major cities as yellow dots (approximate positions on world map)
            (150, 80),   # New York
            (200, 120),  # London
            (280, 90),   # Moscow
            (320, 110),  # Dubai
            (350, 130),  # Mumbai
            (380, 100),  # Tokyo
            (420, 140),  # Singapore
            (460, 160),  # Sydney
            (100, 140),  # São Paulo
            (120, 120),  # Mexico City
            (180, 100),  # Toronto
            (250, 130),  # Istanbul
            (300, 140),  # Bangkok
            (90, 110),   # Los Angeles
            (220, 140),  # Paris
            (240, 100),  # Berlin
            (340, 120),  # Hong Kong
            (390, 110),  # Seoul
            (160, 180),  # Cape Town
            (280, 150),  # Lagos
            (110, 160),  # Buenos Aires
        ]
        
    async def download_base_image(self) -> Optional[Image.Image]:
        """Download the base world image"""
        try:
            print(f"🌍 Downloading base image from: {self.base_image_url}")
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(self.base_image_url) as response:
                    print(f"📡 Response status: {response.status}")
                    if response.status == 200:
                        image_data = await response.read()
                        print(f"📥 Downloaded {len(image_data)} bytes")
                        image = Image.open(io.BytesIO(image_data))
                        print(f"🖼️ Image size: {image.size}")
                        return image
                    else:
                        print(f"❌ Failed to download: HTTP {response.status}")
                        return None
        except Exception as e:
            print(f"❌ Error downloading base image: {e}")
            return None)
                        img = Image.open(io.BytesIO(image_data))
                        if img.mode != 'RGBA':
                            img = img.convert('RGBA')
                        return img
        except Exception as e:
            print(f"❌ Error downloading base image: {e}")
            return None
    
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
    
    async def create_animated_banner(self, duration: float = 8.0, fps: int = 15) -> Optional[bytes]:
        """Create animated GIF banner"""
        try:
            print("🎬 Creating animated world banner...")
            
            # Download base image
            base_image = await self.download_base_image()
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
            return None
    
    async def upload_animated_banner(self, gif_content: bytes) -> Optional[str]:
        """Upload animated banner to image host"""
        try:
            from utils.image_host import ImageHostManager
            
            image_host = ImageHostManager()
            filename = f"animated_world_banner_{int(asyncio.get_event_loop().time())}.gif"
            
            url = await image_host.upload_image(gif_content, filename)
            if url:
                print(f"🎬 Uploaded animated banner: {url}")
                return url
            else:
                print("❌ Failed to upload animated banner")
                return None
                
        except Exception as e:
            print(f"❌ Error uploading animated banner: {e}")
            return None

# Global instance
world_banner_animator = WorldBannerAnimator()

async def get_animated_world_banner() -> Optional[str]:
    """Get animated world banner URL"""
    try:
        gif_content = await world_banner_animator.create_animated_banner()
        if gif_content:
            return await world_banner_animator.upload_animated_banner(gif_content)
        return None
    except Exception as e:
        print(f"❌ Error getting animated world banner: {e}")
        return None
