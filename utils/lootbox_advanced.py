import discord
import asyncio
import random
import json
import sqlite3
import io
import base64
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import aiohttp
import os
import math
import numpy as np

class AdvancedLootboxEffects:
    """Advanced visual effects and mechanics for lootbox system"""
    
    def __init__(self, lootbox_system):
        self.lootbox_system = lootbox_system
        self.particle_cache = {}
        self.lighting_cache = {}
        
    async def create_holographic_effect(self, base_image: Image.Image, intensity: float = 0.3) -> Image.Image:
        """Create holographic rainbow effect on the image"""
        # Create rainbow overlay
        width, height = base_image.size
        hologram = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(hologram)
        
        # Create rainbow gradient
        for y in range(height):
            hue = (y / height) * 360
            rgb = self.hsv_to_rgb(hue, 0.8, 0.8)
            alpha = int(intensity * 255 * (0.5 + 0.5 * math.sin(y * 0.1)))
            color = (*rgb, alpha)
            draw.line([(0, y), (width, y)], fill=color)
        
        # Apply holographic effect
        if base_image.mode == 'RGBA':
            return Image.alpha_composite(base_image, hologram)
        else:
            base_rgba = base_image.convert('RGBA')
            return Image.alpha_composite(base_rgba, hologram)
    
    def hsv_to_rgb(self, h: float, s: float, v: float) -> tuple:
        """Convert HSV to RGB"""
        h = h % 360
        c = v * s
        x = c * (1 - abs((h / 60) % 2 - 1))
        m = v - c
        
        if 0 <= h < 60:
            r, g, b = c, x, 0
        elif 60 <= h < 120:
            r, g, b = x, c, 0
        elif 120 <= h < 180:
            r, g, b = 0, c, x
        elif 180 <= h < 240:
            r, g, b = 0, x, c
        elif 240 <= h < 300:
            r, g, b = x, 0, c
        else:
            r, g, b = c, 0, x
        
        return (int((r + m) * 255), int((g + m) * 255), int((b + m) * 255))
    
    async def create_particle_system(self, image: Image.Image, particle_type: str = "sparkle") -> Image.Image:
        """Add particle effects to the image"""
        width, height = image.size
        particles = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(particles)
        
        # Generate random particles
        num_particles = random.randint(20, 40)
        for _ in range(num_particles):
            x = random.randint(0, width)
            y = random.randint(0, height)
            size = random.randint(1, 4)
            
            if particle_type == "sparkle":
                # Star-like sparkle
                color = (255, 255, 255, random.randint(100, 255))
                draw.ellipse([(x-size, y-size), (x+size, y+size)], fill=color)
                # Cross effect
                draw.line([(x-size*2, y), (x+size*2, y)], fill=color, width=1)
                draw.line([(x, y-size*2), (x, y+size*2)], fill=color, width=1)
            elif particle_type == "glow":
                # Glowing orbs
                color = (255, 215, 0, random.randint(80, 180))
                draw.ellipse([(x-size, y-size), (x+size, y+size)], fill=color)
        
        return Image.alpha_composite(image, particles)
    
    async def create_lightning_effect(self, image: Image.Image, rarity: str) -> Image.Image:
        """Create lightning/electric effects for high rarity items"""
        if rarity not in ['legendary', 'mythic']:
            return image
        
        width, height = image.size
        lightning = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(lightning)
        
        # Lightning color based on rarity
        if rarity == 'legendary':
            lightning_color = (255, 153, 0, 150)  # Orange
        else:  # mythic
            lightning_color = (255, 0, 102, 150)  # Pink
        
        # Create lightning bolts
        for _ in range(3):
            # Random lightning path
            start_x = random.randint(0, width)
            start_y = 0
            
            points = [(start_x, start_y)]
            current_x, current_y = start_x, start_y
            
            while current_y < height:
                # Random jagged movement
                next_x = current_x + random.randint(-20, 20)
                next_y = current_y + random.randint(10, 30)
                
                # Keep within bounds
                next_x = max(0, min(width, next_x))
                next_y = min(height, next_y)
                
                points.append((next_x, next_y))
                current_x, current_y = next_x, next_y
            
            # Draw lightning bolt
            for i in range(len(points) - 1):
                draw.line([points[i], points[i+1]], fill=lightning_color, width=2)
        
        return Image.alpha_composite(image, lightning)
    
    async def create_energy_pulse(self, image: Image.Image, pulse_intensity: float = 0.5) -> Image.Image:
        """Create pulsing energy effect"""
        # Create energy overlay
        width, height = image.size
        energy = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(energy)
        
        # Radial energy pulse
        center_x, center_y = width // 2, height // 2
        max_radius = min(width, height) // 2
        
        for radius in range(0, max_radius, 5):
            alpha = int(pulse_intensity * 255 * (1 - radius / max_radius))
            color = (0, 255, 255, alpha)  # Cyan energy
            draw.ellipse([
                (center_x - radius, center_y - radius),
                (center_x + radius, center_y + radius)
            ], outline=color, width=2)
        
        return Image.alpha_composite(image, energy)
    
    async def create_3d_depth_effect(self, image: Image.Image) -> Image.Image:
        """Create pseudo-3D depth effect"""
        # Create shadow layer
        shadow = image.copy()
        shadow = ImageEnhance.Brightness(shadow).enhance(0.3)
        
        # Offset shadow
        shadow_offset = Image.new('RGBA', (image.width + 5, image.height + 5), (0, 0, 0, 0))
        shadow_offset.paste(shadow, (5, 5))
        
        # Combine with original
        result = Image.new('RGBA', shadow_offset.size, (0, 0, 0, 0))
        result = Image.alpha_composite(result, shadow_offset)
        result.paste(image, (0, 0), image)
        
        return result
    
    async def create_matrix_rain_effect(self, image: Image.Image) -> Image.Image:
        """Create Matrix-style digital rain effect"""
        width, height = image.size
        matrix = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(matrix)
        
        # Digital characters
        chars = "01アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン"
        
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 8)
        except:
            font = ImageFont.load_default()
        
        # Create falling characters
        for x in range(0, width, 12):
            rain_height = random.randint(height // 4, height)
            for y in range(0, rain_height, 10):
                char = random.choice(chars)
                alpha = max(0, 255 - int((y / rain_height) * 255))
                color = (0, 255, 0, alpha)  # Green matrix style
                draw.text((x, y), char, font=font, fill=color)
        
        return Image.alpha_composite(image, matrix)
    
    def calculate_dynamic_odds(self, user_id: int, guild_id: int, base_rarity_chances: dict) -> dict:
        """Calculate dynamic odds based on user's history and luck"""
        # Get user's recent history
        streak = self.lootbox_system.streak_tracking.get(user_id, {'wins': 0, 'losses': 0})
        
        # Apply streak bonuses/penalties
        modified_chances = base_rarity_chances.copy()
        
        # Bad luck protection - increase rare chances after losses
        if streak['losses'] >= 5:
            bonus_multiplier = 1 + (streak['losses'] - 4) * 0.1
            modified_chances['rare'] *= bonus_multiplier
            modified_chances['epic'] *= bonus_multiplier
            modified_chances['legendary'] *= bonus_multiplier
            modified_chances['mythic'] *= bonus_multiplier
        
        # Hot streak bonus - slight increase for winners
        if streak['wins'] >= 3:
            bonus_multiplier = 1 + (streak['wins'] - 2) * 0.05
            modified_chances['uncommon'] *= bonus_multiplier
            modified_chances['rare'] *= bonus_multiplier
        
        return modified_chances
    
    def update_user_streak(self, user_id: int, won_rare: bool):
        """Update user's win/loss streak"""
        if user_id not in self.lootbox_system.streak_tracking:
            self.lootbox_system.streak_tracking[user_id] = {'wins': 0, 'losses': 0}
        
        if won_rare:
            self.lootbox_system.streak_tracking[user_id]['wins'] += 1
            self.lootbox_system.streak_tracking[user_id]['losses'] = 0
        else:
            self.lootbox_system.streak_tracking[user_id]['losses'] += 1
            self.lootbox_system.streak_tracking[user_id]['wins'] = 0
    
    async def create_sound_visualization(self, image: Image.Image, sound_type: str = "open") -> Image.Image:
        """Create visual representation of sound effects"""
        width, height = image.size
        sound_viz = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(sound_viz)
        
        if sound_type == "open":
            # Sound waves
            center_x, center_y = width // 2, height // 2
            for radius in range(10, 100, 15):
                alpha = max(0, 100 - radius)
                color = (255, 255, 255, alpha)
                draw.ellipse([
                    (center_x - radius, center_y - radius),
                    (center_x + radius, center_y + radius)
                ], outline=color, width=2)
        
        elif sound_type == "rare":
            # Explosion effect
            center_x, center_y = width // 2, height // 2
            for angle in range(0, 360, 30):
                end_x = center_x + int(50 * math.cos(math.radians(angle)))
                end_y = center_y + int(50 * math.sin(math.radians(angle)))
                color = (255, 215, 0, 150)  # Gold
                draw.line([(center_x, center_y), (end_x, end_y)], fill=color, width=3)
        
        return Image.alpha_composite(image, sound_viz)
    
    async def create_time_distortion_effect(self, image: Image.Image, distortion_level: float = 0.3) -> Image.Image:
        """Create time distortion/warp effect"""
        # This would typically require more complex image manipulation
        # For now, create a swirl-like effect
        width, height = image.size
        distortion = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(distortion)
        
        # Create swirl lines
        center_x, center_y = width // 2, height // 2
        for radius in range(5, min(width, height) // 2, 10):
            for angle in range(0, 360, 10):
                # Calculate spiral
                spiral_angle = angle + radius * distortion_level
                x = center_x + int(radius * math.cos(math.radians(spiral_angle)))
                y = center_y + int(radius * math.sin(math.radians(spiral_angle)))
                
                alpha = max(0, 150 - radius)
                color = (138, 43, 226, alpha)  # Purple
                draw.ellipse([(x-1, y-1), (x+1, y+1)], fill=color)
        
        return Image.alpha_composite(image, distortion)