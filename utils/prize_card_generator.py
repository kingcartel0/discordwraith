"""
Prize Card Generator System
Creates visual trading card-style representations of lootbox prizes
"""

import discord
from PIL import Image, ImageDraw, ImageFont
import io
import json
import random
from typing import Dict, List, Optional, Tuple
import requests
import os
import asyncio
from .ai_art_generator import ai_art_generator

class PrizeCardGenerator:
    """Generate visual trading card representations of prizes"""

    def __init__(self):
        self.card_width = 400
        self.card_height = 600
        self.corner_radius = 20

        # Rarity color schemes
        self.rarity_colors = {
            'common': {
                'primary': '#9CA3AF',
                'secondary': '#6B7280',
                'accent': '#F3F4F6',
                'glow': '#D1D5DB'
            },
            'uncommon': {
                'primary': '#10B981',
                'secondary': '#059669',
                'accent': '#D1FAE5',
                'glow': '#6EE7B7'
            },
            'rare': {
                'primary': '#3B82F6',
                'secondary': '#2563EB',
                'accent': '#DBEAFE',
                'glow': '#93C5FD'
            },
            'epic': {
                'primary': '#8B5CF6',
                'secondary': '#7C3AED',
                'accent': '#EDE9FE',
                'glow': '#C4B5FD'
            },
            'legendary': {
                'primary': '#F59E0B',
                'secondary': '#D97706',
                'accent': '#FEF3C7',
                'glow': '#FCD34D'
            },
            'mythic': {
                'primary': '#EF4444',
                'secondary': '#DC2626',
                'accent': '#FEE2E2',
                'glow': '#FCA5A5'
            }
        }

        # Game icons and themes
        self.game_themes = {
            'overwatch': {
                'icon': 'O',
                'color': '#F99E1A',
                'background': 'linear-gradient(135deg, #F99E1A, #FF6B35)'
            },
            'csgo': {
                'icon': 'C',
                'color': '#FF6B35',
                'background': 'linear-gradient(135deg, #FF6B35, #F7931E)'
            },
            'apex': {
                'icon': 'A',
                'color': '#FF6B35',
                'background': 'linear-gradient(135deg, #FF6B35, #FF8C42)'
            },
            'valorant': {
                'icon': 'V',
                'color': '#FF4655',
                'background': 'linear-gradient(135deg, #FF4655, #BD3944)'
            },
            'fortnite': {
                'icon': 'F',
                'color': '#00D4FF',
                'background': 'linear-gradient(135deg, #00D4FF, #0099CC)'
            }
        }

        # Initialize fonts
        self.fonts = self._load_fonts()

    def _load_fonts(self) -> Dict[str, ImageFont.FreeTypeFont]:
        """Load fonts for card text"""
        fonts = {}

        # Try to load system fonts
        font_paths = [
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            '/System/Library/Fonts/Arial.ttf',
            'C:/Windows/Fonts/arial.ttf'
        ]

        for path in font_paths:
            if os.path.exists(path):
                try:
                    fonts['title'] = ImageFont.truetype(path, 24)
                    fonts['subtitle'] = ImageFont.truetype(path, 16)
                    fonts['body'] = ImageFont.truetype(path, 14)
                    fonts['small'] = ImageFont.truetype(path, 12)
                    break
                except:
                    continue

        # Fallback to default font
        if not fonts:
            fonts['title'] = ImageFont.load_default()
            fonts['subtitle'] = ImageFont.load_default()
            fonts['body'] = ImageFont.load_default()
            fonts['small'] = ImageFont.load_default()

        return fonts

    def _get_font(self, font_type: str = 'body') -> ImageFont.FreeTypeFont:
        """Get font by type with fallback"""
        return self.fonts.get(font_type, self.fonts.get('body', ImageFont.load_default()))

    def hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        """Convert hex color to RGB tuple"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def draw_rounded_rectangle(self, draw, bbox, radius=10, fill=None, outline=None, width=1):
        """Draw a rounded rectangle using PIL standard methods"""
        x1, y1, x2, y2 = bbox
        
        # Ensure coordinates are valid
        if x2 <= x1 or y2 <= y1:
            print(f"DEBUG: Invalid rectangle coordinates: ({x1}, {y1}, {x2}, {y2})")
            return
            
        # Clamp radius to prevent issues
        max_radius = min((x2 - x1) // 2, (y2 - y1) // 2)
        radius = min(radius, max_radius)
        
        if radius <= 0:
            # Fallback to regular rectangle
            if fill:
                draw.rectangle([x1, y1, x2, y2], fill=fill)
            if outline:
                draw.rectangle([x1, y1, x2, y2], outline=outline, width=width)
            return
        
        # Main rectangle body
        if fill:
            draw.rectangle([x1, y1+radius, x2, y2-radius], fill=fill)
            draw.rectangle([x1+radius, y1, x2-radius, y2], fill=fill)
        
        # Corner circles
        if fill:
            draw.ellipse([x1, y1, x1+2*radius, y1+2*radius], fill=fill)
            draw.ellipse([x2-2*radius, y1, x2, y1+2*radius], fill=fill)
            draw.ellipse([x1, y2-2*radius, x1+2*radius, y2], fill=fill)
            draw.ellipse([x2-2*radius, y2-2*radius, x2, y2], fill=fill)
        
        # Outline with radial borders
        if outline:
            # Main rectangle edges
            draw.line([x1+radius, y1, x2-radius, y1], fill=outline, width=width)
            draw.line([x1+radius, y2, x2-radius, y2], fill=outline, width=width)
            draw.line([x1, y1+radius, x1, y2-radius], fill=outline, width=width)
            draw.line([x2, y1+radius, x2, y2-radius], fill=outline, width=width)
            
            # Enhanced corner arcs for radial borders
            draw.arc([x1, y1, x1+2*radius, y1+2*radius], 180, 270, fill=outline, width=width)
            draw.arc([x2-2*radius, y1, x2, y1+2*radius], 270, 360, fill=outline, width=width)
            draw.arc([x1, y2-2*radius, x1+2*radius, y2], 90, 180, fill=outline, width=width)
            draw.arc([x2-2*radius, y2-2*radius, x2, y2], 0, 90, fill=outline, width=width)
            
            # Add radial border effect
            for i in range(1, 4):
                inner_radius = max(1, radius - i*2)
                if inner_radius > 0:
                    opacity = max(50, 255 - i*60)
                    if isinstance(outline, tuple) and len(outline) >= 3:
                        radial_color = (*outline[:3], opacity)
                        draw.arc([x1+i, y1+i, x1+2*inner_radius+i, y1+2*inner_radius+i], 180, 270, fill=radial_color, width=1)
                        draw.arc([x2-2*inner_radius-i, y1+i, x2-i, y1+2*inner_radius+i], 270, 360, fill=radial_color, width=1)
                        draw.arc([x1+i, y2-2*inner_radius-i, x1+2*inner_radius+i, y2-i], 90, 180, fill=radial_color, width=1)
                        draw.arc([x2-2*inner_radius-i, y2-2*inner_radius-i, x2-i, y2-i], 0, 90, fill=radial_color, width=1)

    def create_gradient_background(self, width: int, height: int, 
                                 color1: str, color2: str) -> Image.Image:
        """Create a gradient background"""
        img = Image.new('RGB', (width, height))
        draw = ImageDraw.Draw(img)

        rgb1 = self.hex_to_rgb(color1)
        rgb2 = self.hex_to_rgb(color2)

        for y in range(height):
            ratio = y / height
            r = int(rgb1[0] * (1 - ratio) + rgb2[0] * ratio)
            g = int(rgb1[1] * (1 - ratio) + rgb2[1] * ratio)
            b = int(rgb1[2] * (1 - ratio) + rgb2[2] * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        return img

    def create_rounded_rectangle(self, image: Image.Image, 
                               color: Tuple[int, int, int], 
                               radius: int = 20) -> Image.Image:
        """Create a rounded rectangle mask"""
        mask = Image.new('L', image.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.rectangle([0, 0, image.size[0], image.size[1]], 
                      fill=255)

        result = Image.new('RGBA', image.size, (0, 0, 0, 0))
        result.paste(image, (0, 0))
        result.putalpha(mask)

        return result

    def add_glow_effect(self, image: Image.Image, 
                       glow_color: str, intensity: int = 10) -> Image.Image:
        """Add glow effect around the card"""
        glow_rgb = self.hex_to_rgb(glow_color)

        # Create glow layer
        glow_size = (image.size[0] + intensity * 2, image.size[1] + intensity * 2)
        glow = Image.new('RGBA', glow_size, (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow)

        # Draw multiple glow rings
        for i in range(intensity):
            alpha = int(255 * (intensity - i) / intensity * 0.3)
            glow_draw.rectangle(
                [i, i, glow_size[0] - i, glow_size[1] - i],
                outline=(*glow_rgb, alpha),
                width=2
            )

        # Composite glow with original image
        result = Image.new('RGBA', glow_size, (0, 0, 0, 0))
        result.paste(glow, (0, 0))
        result.paste(image, (intensity, intensity), image)

        return result

    def create_discord_gradient_overlay(self, colors: dict) -> Image.Image:
        """Create Discord-themed gradient frame overlay for better text readability"""
        overlay = Image.new('RGBA', (self.card_width, self.card_height), (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)

        # Create strong Discord-themed gradient frame
        primary_rgb = self.hex_to_rgb(colors['primary'])
        secondary_rgb = self.hex_to_rgb(colors['secondary'])

        for y in range(self.card_height):
            # Top gradient frame (strong for header visibility)
            if y < self.card_height * 0.35:
                alpha = int(180 * (1 - y / (self.card_height * 0.35)))
                overlay_draw.line([(0, y), (self.card_width, y)], 
                                fill=(*primary_rgb, alpha))
            # Bottom gradient frame (strong for footer visibility)
            elif y > self.card_height * 0.65:
                alpha = int(160 * ((y - self.card_height * 0.65) / (self.card_height * 0.35)))
                overlay_draw.line([(0, y), (self.card_width, y)], 
                                fill=(*secondary_rgb, alpha))

        # Add side frame gradients for better visual framing
        for x in range(self.card_width):
            # Left frame
            if x < self.card_width * 0.08:
                alpha = int(120 * (1 - x / (self.card_width * 0.08)))
                overlay_draw.line([(x, 0), (x, self.card_height)], 
                                fill=(*primary_rgb, alpha))
            # Right frame
            elif x > self.card_width * 0.92:
                alpha = int(120 * ((x - self.card_width * 0.92) / (self.card_width * 0.08)))
                overlay_draw.line([(x, 0), (x, self.card_height)], 
                                fill=(*secondary_rgb, alpha))

        return overlay

    def create_prize_card(self, prize_data: Dict, game: str = None, winner_display: bool = False) -> Image.Image:
        """Create a visual card for a prize"""

        # Get prize details
        prize_name = prize_data.get('name', 'Unknown Prize')
        prize_type = prize_data.get('prize_type', 'item')
        rarity = prize_data.get('rarity', 'common')
        description = prize_data.get('description', '')

        # Get rarity colors
        colors = self.rarity_colors[rarity]

        # Create base card
        card = Image.new('RGBA', (self.card_width, self.card_height), (0, 0, 0, 0))

        # Try to load stored AI artwork first
        ai_artwork = None
        if 'id' in prize_data:
            # Try multiple paths for AI artwork
            ai_artwork_paths = [
                f"generated_artwork/872042429472178208/3/prize_{prize_data['id']}.png",
                f"generated_artwork/prize_{prize_data['id']}.png",
                prize_data.get('artwork_path', '')
            ]

            for ai_artwork_path in ai_artwork_paths:
                if ai_artwork_path and os.path.exists(ai_artwork_path):
                    try:
                        # Load AI artwork
                        ai_artwork = Image.open(ai_artwork_path)

                        # Convert to RGBA if needed
                        if ai_artwork.mode != 'RGBA':
                            ai_artwork = ai_artwork.convert('RGBA')

                        # FULL CARD FRAME COVERAGE WITHOUT STRETCHING
                        # Calculate proper crop and resize to fill entire card frame
                        orig_width, orig_height = ai_artwork.size
                        card_aspect = self.card_width / self.card_height
                        art_aspect = orig_width / orig_height

                        if art_aspect > card_aspect:
                            # AI artwork is wider - crop sides and resize to fill card height
                            new_height = orig_height
                            new_width = int(orig_height * card_aspect)
                            crop_x = (orig_width - new_width) // 2
                            ai_artwork = ai_artwork.crop((crop_x, 0, crop_x + new_width, orig_height))
                        else:
                            # AI artwork is taller - crop top/bottom and resize to fill card width  
                            new_width = orig_width
                            new_height = int(orig_width / card_aspect)
                            crop_y = (orig_height - new_height) // 2
                            ai_artwork = ai_artwork.crop((0, crop_y, orig_width, crop_y + new_height))

                        # Now resize to exact card dimensions - this fills the ENTIRE card frame
                        ai_artwork = ai_artwork.resize((self.card_width, self.card_height), Image.Resampling.LANCZOS)

                        # Create rounded rectangle mask for AI artwork
                        mask = Image.new('L', (self.card_width, self.card_height), 0)
                        mask_draw = ImageDraw.Draw(mask)
                        mask_draw.rectangle([0, 0, self.card_width, self.card_height], 
                                            fill=255)

                        # Apply mask to AI artwork
                        ai_artwork.putalpha(mask)

                        # Create subtle gradient overlay for better text readability (reduced opacity)
                        overlay = Image.new('RGBA', (self.card_width, self.card_height), (0, 0, 0, 0))
                        overlay_draw = ImageDraw.Draw(overlay)

                        # Create lighter rarity-based gradient overlay that doesn't dominate the artwork
                        primary_rgb = self.hex_to_rgb(colors['primary'])
                        secondary_rgb = self.hex_to_rgb(colors['secondary'])

                        for y in range(self.card_height):
                            # Top gradient (lighter for better artwork visibility)
                            if y < self.card_height * 0.25:
                                alpha = int(80 * (1 - y / (self.card_height * 0.25)))
                                overlay_draw.line([(0, y), (self.card_width, y)], 
                                                fill=(*primary_rgb, alpha))
                            # Bottom gradient (lighter for better artwork visibility)
                            elif y > self.card_height * 0.75:
                                alpha = int(70 * ((y - self.card_height * 0.75) / (self.card_height * 0.25)))
                                overlay_draw.line([(0, y), (self.card_width, y)], 
                                                fill=(*secondary_rgb, alpha))

                        # Composite AI artwork with overlay - artwork fills entire card background
                        card.paste(ai_artwork, (0, 0), ai_artwork)
                        card.paste(overlay, (0, 0), overlay)
                        break

                    except Exception as e:
                        print(f"Error loading AI artwork from {ai_artwork_path}: {e}")
                        continue

        # If no AI artwork, use traditional gradient background
        if not ai_artwork:
            # Create gradient background
            bg_gradient = self.create_gradient_background(
                self.card_width, self.card_height,
                colors['primary'], colors['secondary']
            )

            # Create rounded rectangle
            card_bg = self.create_rounded_rectangle(bg_gradient, 
                                                  self.hex_to_rgb(colors['primary']),
                                                  self.corner_radius)

            # Paste background
            card.paste(card_bg, (0, 0), card_bg)

        # Draw on card
        draw = ImageDraw.Draw(card)

        # Add rarity border with significantly thicker thickness as requested
        border_width = 8 if rarity in ['legendary', 'mythic'] else 6  # Much thicker borders
        border_color = self.hex_to_rgb(colors['glow'])

        draw.rectangle(
            [border_width//2, border_width//2, 
             self.card_width - border_width//2, self.card_height - border_width//2],
            
            outline=border_color,
            width=border_width
        )

        # Add game icon/theme if available
        if game and game in self.game_themes:
            game_theme = self.game_themes[game]
            # Add game icon at top right
            draw.text((self.card_width - 50, 20), game_theme['icon'], 
                     fill='white', font=self.fonts['title'])

        # Add rarity indicator with PERFECT centering
        rarity_text = f"{rarity.upper()}"
        # Use slightly larger font for better visibility
        rarity_font = self.fonts['title'] if hasattr(self, 'fonts') and 'title' in self.fonts else self.fonts['subtitle']
        rarity_bbox = draw.textbbox((0, 0), rarity_text, font=rarity_font)
        rarity_width = rarity_bbox[2] - rarity_bbox[0]
        rarity_height = rarity_bbox[3] - rarity_bbox[1]

        # Calculate perfect background dimensions - reduced height for smaller oval
        padding_horizontal = 16
        padding_vertical = 10  # Reduced vertical padding for smaller height
        bg_width = rarity_width + padding_horizontal * 2
        bg_height = rarity_height + padding_vertical * 2  # Smaller oval height

        # Perfect horizontal centering for background
        bg_x1 = (self.card_width - bg_width) // 2
        bg_y1 = 25
        bg_x2 = bg_x1 + bg_width
        bg_y2 = bg_y1 + bg_height

        # Draw rarity background with consistent styling and smaller radius for reduced height
        draw.rectangle([bg_x1, bg_y1, bg_x2, bg_y2],
                              fill=self.hex_to_rgb(colors['accent']))

        # Perfect mathematical centering for rarity text - calculate true center
        bg_center_x = bg_x1 + bg_width // 2
        bg_center_y = bg_y1 + bg_height // 2

        # Calculate text position from center point with precise vertical centering
        rarity_x = bg_center_x - rarity_width // 2
        # Perfect vertical centering - no additional offset needed
        rarity_text_y = bg_center_y - rarity_height // 2

        # Draw rarity text with perfect vertical and horizontal centering
        draw.text((rarity_x, rarity_text_y), rarity_text, 
                 fill=self.hex_to_rgb(colors['primary']), font=rarity_font)

        # Add prize name with perfect centering
        name_area_y = 80
        name_area_height = 100  # Fixed area height for name section
        
        # Use bigger font for winner display
        name_font = self.fonts['title']
        if winner_display:
            try:
                # Load bigger font for winner display prize names
                name_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)  # Bigger than normal 24
            except:
                name_font = self.fonts['title']  # Fallback to normal
        
        name_lines = self._wrap_text(prize_name, self.card_width - 40, name_font)

        # Calculate exact text positioning for perfect vertical alignment
        line_height = 36 if winner_display else 28  # Bigger line height for winner display
        total_text_height = len(name_lines) * line_height

        # Perfect vertical centering within the name area
        name_area_center_y = name_area_y + name_area_height // 2
        start_y = name_area_center_y - total_text_height // 2

        for i, line in enumerate(name_lines):
            # Use precise text measurement
            bbox = draw.textbbox((0, 0), line, font=name_font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            # Perfect horizontal centering
            line_x = (self.card_width - text_width) // 2
            line_y = start_y + i * line_height

            # Text shadow for depth
            draw.text((line_x + 1, line_y + 1), line, 
                     fill=(0, 0, 0, 180), font=name_font)
            # Main text
            draw.text((line_x, line_y), line, 
                     fill='white', font=name_font)

        # Add prize icon based on type with background
        icon_area_y = 220  # Fixed position for consistent alignment
        icon_area_height = 60  # Fixed area height for icon section
        prize_icon = self._get_prize_icon(prize_type, prize_data)
        if prize_icon:
            # Perfect icon centering
            icon_bbox = draw.textbbox((0, 0), prize_icon, font=self.fonts['title'])
            icon_width = icon_bbox[2] - icon_bbox[0]
            icon_height = icon_bbox[3] - icon_bbox[1]

            # Calculate exact center positions
            icon_bg_radius = 30
            icon_bg_x = self.card_width // 2  # Perfect horizontal center
            icon_bg_y = icon_area_y + icon_area_height // 2  # Perfect vertical center

            # Draw circle background with consistent styling
            draw.ellipse([icon_bg_x - icon_bg_radius, icon_bg_y - icon_bg_radius,
                         icon_bg_x + icon_bg_radius, icon_bg_y + icon_bg_radius],
                        fill=(0, 0, 0, 150))

            # Perfect icon positioning within circle - true center calculation
            icon_x = icon_bg_x - icon_width // 2
            icon_y_pos = icon_bg_y - icon_height // 2

            # Draw icon
            draw.text((icon_x, icon_y_pos), prize_icon, fill='white', font=self.fonts['title'])

        # Add description with perfect centering
        desc_area_y = 300  # Fixed position for consistent alignment
        desc_area_height = 80  # Fixed area height for description section
        if description:
            desc_lines = self._wrap_text(description, self.card_width - 60, self.fonts['body'])
            line_height = 18  # Fixed line height for descriptions

            # Perfect vertical centering within description area
            total_desc_height = len(desc_lines[:3]) * line_height  # Max 3 lines
            desc_area_center_y = desc_area_y + desc_area_height // 2
            desc_start_y = desc_area_center_y - total_desc_height // 2

            for i, line in enumerate(desc_lines[:3]):  # Max 3 lines for better spacing
                bbox = draw.textbbox((0, 0), line, font=self.fonts['body'])
                text_width = bbox[2] - bbox[0]
                line_x = (self.card_width - text_width) // 2
                line_y = desc_start_y + i * line_height

                draw.text((line_x, line_y), line, 
                         fill=self.hex_to_rgb(colors['accent']), font=self.fonts['body'])

        # Add prize value/details with smaller, cleaner sizing
        value_text = self._format_prize_value(prize_data)
        if value_text:
            # Perfect value text centering with smaller font
            value_bbox = draw.textbbox((0, 0), value_text, font=self.fonts['body'])  # Use body font instead of subtitle
            value_width = value_bbox[2] - value_bbox[0]
            value_height = value_bbox[3] - value_bbox[1]

            # Reduced padding for cleaner look
            padding = 8
            bg_width = value_width + padding * 2
            bg_height = value_height + padding * 2

            # Position background at bottom of card
            bg_x1 = (self.card_width - bg_width) // 2
            bg_y1 = self.card_height - 50 - bg_height // 2  # Moved up slightly
            bg_x2 = bg_x1 + bg_width
            bg_y2 = bg_y1 + bg_height

            # Value background with smaller radius for cleaner look
            draw.rectangle([bg_x1, bg_y1, bg_x2, bg_y2],
                                  fill=(0, 0, 0, 150))

            # Perfect mathematical centering for value text INSIDE the background oval
            font_ascent, font_descent = self.fonts['body'].getmetrics()

            # Calculate exact center position within the background rectangle
            bg_center_x = bg_x1 + bg_width // 2
            bg_center_y = bg_y1 + bg_height // 2

            # Position text so its visual center aligns with background center
            value_x = bg_center_x - value_width // 2
            # Adjust for font baseline to achieve true visual centering
            value_y = bg_center_y - (font_ascent // 2)

            # Value text perfectly centered INSIDE the oval background
            draw.text((value_x, value_y), value_text, 
                     fill='white', font=self.fonts['body'])

        # Add glow effect for high rarities
        if rarity in ['epic', 'legendary', 'mythic']:
            card = self.add_glow_effect(card, colors['glow'], 
                                      intensity=15 if rarity == 'mythic' else 10)

        return card

    def _get_prize_icon(self, prize_type: str, prize_data: Dict) -> str:
        """Get text-based icon for prize type"""
        icons = {
            'currency': '$',
            'role': '@',
            'item': '*',
            'weapon': '!',
            'skin': '~',
            'character': '&',
            'vehicle': '#',
            'emote': ':)',
            'spray': '>>',
            'banner': '[]',
            'nothing': 'X'
        }

        # Check for specific game items
        name = prize_data.get('name', '').lower()
        if 'skin' in name:
            return '~'
        elif 'weapon' in name:
            return '!'
        elif 'character' in name:
            return '&'
        elif 'emote' in name:
            return ':)'
        elif 'coin' in name or 'dollar' in name or 'btc' in name or 'eth' in name:
            return '$'
        elif 'role' in name:
            return '@'

        return icons.get(prize_type, '*')

    async def create_ai_enhanced_card(self, prize_data: Dict, game: str = None, use_ai_art: bool = True, winner_display: bool = False) -> Image.Image:
        """Create a prize card with AI-generated artwork"""

        # Get prize details
        prize_name = prize_data.get('name', 'Unknown Prize')
        prize_type = prize_data.get('prize_type', 'item')
        rarity = prize_data.get('rarity', 'common')
        description = prize_data.get('description', '')

        # Get rarity colors
        colors = self.rarity_colors[rarity]

        # Create base card
        card = Image.new('RGBA', (self.card_width, self.card_height), (0, 0, 0, 0))

        # Generate AI artwork background if enabled and available
        ai_artwork = None
        if use_ai_art and ai_art_generator.is_available():
            try:
                ai_artwork = await ai_art_generator.generate_prize_artwork(
                    prize_name, description, rarity, game
                )
                if ai_artwork:
                    # Convert to RGBA if needed
                    if ai_artwork.mode != 'RGBA':
                        ai_artwork = ai_artwork.convert('RGBA')

                    # FULL CARD FRAME COVERAGE WITHOUT STRETCHING
                    # Calculate proper crop and resize to fill entire card frame
                    orig_width, orig_height = ai_artwork.size
                    card_aspect = self.card_width / self.card_height
                    art_aspect = orig_width / orig_height

                    if art_aspect > card_aspect:
                        # AI artwork is wider - crop sides and resize to fill card height
                        new_height = orig_height
                        new_width = int(orig_height * card_aspect)
                        crop_x = (orig_width - new_width) // 2
                        ai_artwork = ai_artwork.crop((crop_x, 0, crop_x + new_width, orig_height))
                    else:
                        # AI artwork is taller - crop top/bottom and resize to fill card width  
                        new_width = orig_width
                        new_height = int(orig_width / card_aspect)
                        crop_y = (orig_height - new_height) // 2
                        ai_artwork = ai_artwork.crop((0, crop_y, orig_width, crop_y + new_height))

                    # Now resize to exact card dimensions - this fills the ENTIRE card frame
                    ai_artwork = ai_artwork.resize((self.card_width, self.card_height), Image.Resampling.LANCZOS)

                    # Create rounded rectangle mask for AI artwork
                    mask = Image.new('L', (self.card_width, self.card_height), 0)
                    mask_draw = ImageDraw.Draw(mask)
                    mask_draw.rectangle([0, 0, self.card_width, self.card_height], 
                                               fill=255)

                    # Apply mask to AI artwork
                    ai_artwork.putalpha(mask)

                    # Create subtle gradient overlay for better text readability (reduced opacity)
                    overlay = Image.new('RGBA', (self.card_width, self.card_height), (0, 0, 0, 0))
                    overlay_draw = ImageDraw.Draw(overlay)

                    # Create lighter rarity-based gradient overlay that doesn't dominate the artwork
                    primary_rgb = self.hex_to_rgb(colors['primary'])
                    secondary_rgb = self.hex_to_rgb(colors['secondary'])

                    for y in range(self.card_height):
                        # Top gradient (lighter for better artwork visibility)
                        if y < self.card_height * 0.25:
                            alpha = int(80 * (1 - y / (self.card_height * 0.25)))
                            overlay_draw.line([(0, y), (self.card_width, y)], 
                                            fill=(*primary_rgb, alpha))
                        # Bottom gradient (lighter for better artwork visibility)
                        elif y > self.card_height * 0.75:
                            alpha = int(70 * ((y - self.card_height * 0.75) / (self.card_height * 0.25)))
                            overlay_draw.line([(0, y), (self.card_width, y)], 
                                            fill=(*secondary_rgb, alpha))

                    # Composite AI artwork with overlay - artwork fills entire card background
                    card.paste(ai_artwork, (0, 0), ai_artwork)
                    card.paste(overlay, (0, 0), overlay)

            except Exception as e:
                print(f"AI artwork generation failed: {e}")
                ai_artwork = None

        # If no AI artwork, use traditional gradient background
        if not ai_artwork:
            # Create gradient background
            bg_gradient = self.create_gradient_background(
                self.card_width, self.card_height,
                colors['primary'], colors['secondary']
            )

            # Create rounded rectangle
            card_bg = self.create_rounded_rectangle(bg_gradient, 
                                                  self.hex_to_rgb(colors['primary']),
                                                  self.corner_radius)

            # Paste background
            card.paste(card_bg, (0, 0), card_bg)

        # Draw on card
        draw = ImageDraw.Draw(card)

        # Add rarity border with significantly thicker thickness as requested
        border_width = 8 if rarity in ['legendary', 'mythic'] else 6  # Much thicker borders
        border_color = self.hex_to_rgb(colors['glow'])

        draw.rectangle(
            [border_width//2, border_width//2, 
             self.card_width - border_width//2, self.card_height - border_width//2],
            
            outline=border_color,
            width=border_width
        )

        # Add game icon/theme if available
        if game and game in self.game_themes:
            game_theme = self.game_themes[game]
            # Add game icon at top right
            draw.text((self.card_width - 50, 20), game_theme['icon'], 
                     fill='white', font=self.fonts['title'])

        # Add rarity indicator with perfect centering - kept text position, only background moved
        rarity_y = 25  # Keep text at original position
        rarity_text = f"{rarity.upper()}"
        # Use slightly larger font for better visibility
        rarity_font = self.fonts['title'] if hasattr(self, 'fonts') and 'title' in self.fonts else self.fonts['subtitle']
        rarity_bbox = draw.textbbox((0, 0), rarity_text, font=rarity_font)
        rarity_width = rarity_bbox[2] - rarity_bbox[0]
        rarity_height = rarity_bbox[3] - rarity_bbox[1]

        # Consistent rarity background sizing - reduced height for smaller oval
        padding_horizontal = 16
        padding_vertical = 10  # Reduced vertical padding for smaller height
        bg_width = rarity_width + padding_horizontal * 2
        bg_height = rarity_height + padding_vertical * 2  # Smaller oval height

        # Perfect horizontal centering for background - moved background down only
        bg_x1 = (self.card_width - bg_width) // 2
        bg_y1 = rarity_y + 20  # Move background down by 20px while keeping text at original position
        bg_x2 = bg_x1 + bg_width
        bg_y2 = bg_y1 + bg_height

        # Rarity background with consistent styling
        draw.rectangle([bg_x1, bg_y1, bg_x2, bg_y2],
                              fill=self.hex_to_rgb(colors['accent']))

        # Perfect mathematical centering for rarity text
        bg_center_x = bg_x1 + bg_width // 2
        bg_center_y = bg_y1 + bg_height // 2

        # Calculate text position from center point with precise vertical centering
        rarity_x = bg_center_x - rarity_width // 2
        rarity_text_y = bg_center_y - rarity_height // 2  # Perfect vertical centering

        # Rarity text with perfect centering
        draw.text((rarity_x, rarity_text_y), rarity_text, 
                 fill=self.hex_to_rgb(colors['primary']), font=rarity_font)

        # Add prize name with perfect centering
        name_y = 80
        
        # Use bigger font for winner display
        name_font = self.fonts['title']
        if winner_display:
            try:
                # Load bigger font for winner display prize names
                name_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)  # Bigger than normal 24
            except:
                name_font = self.fonts['title']  # Fallback to normal
        
        name_lines = self._wrap_text(prize_name, self.card_width - 40, name_font)

        # Calculate exact text positioning for perfect alignment
        line_height = 36 if winner_display else 28  # Bigger line height for winner display
        total_text_height = len(name_lines) * line_height
        available_height = 80  # Reduced height to make room for artwork
        start_y = name_y + (available_height - total_text_height) // 2

        for i, line in enumerate(name_lines):
            # Use more precise text measurement
            bbox = draw.textbbox((0, 0), line, font=name_font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            # Perfect horizontal centering
            line_x = (self.card_width - text_width) // 2
            line_y = start_y + i * line_height

            # Text shadow for depth
            draw.text((line_x + 1, line_y + 1), line, 
                     fill=(0, 0, 0, 180), font=name_font)
            # Main text
            draw.text((line_x, line_y), line, 
                     fill='white', font=name_font)

        # If no AI artwork, add traditional icon
        if not ai_artwork:
            # Add prize icon based on type with background
            icon_y = 220  # Fixed position for consistent alignment
            prize_icon = self._get_prize_icon(prize_type, prize_data)
            if prize_icon:
                # Perfect icon centering
                icon_bbox = draw.textbbox((0, 0), prize_icon, font=self.fonts['title'])
                icon_width = icon_bbox[2] - icon_bbox[0]
                icon_height = icon_bbox[3] - icon_bbox[1]

                # Calculate exact center positions
                icon_bg_radius = 30
                icon_bg_x = self.card_width // 2
                icon_bg_y = icon_y + icon_bg_radius

                # Draw circle background with consistent styling
                draw.ellipse([icon_bg_x - icon_bg_radius, icon_bg_y - icon_bg_radius,
                             icon_bg_x + icon_bg_radius, icon_bg_y + icon_bg_radius],
                            fill=(0, 0, 0, 150))

                # Perfect icon positioning within circle
                icon_x = icon_bg_x - icon_width // 2
                icon_y_pos = icon_bg_y - icon_height // 2

                # Draw icon
                draw.text((icon_x, icon_y_pos), prize_icon, fill='white', font=self.fonts['title'])

        # Add description with fixed positioning (moved down if artwork is present)
        desc_y = 400 if ai_artwork else 300  # Adjusted position based on artwork
        if description:
            desc_lines = self._wrap_text(description, self.card_width - 60, self.fonts['body'])
            line_height = 18  # Fixed line height for descriptions

            # Center the description block
            total_desc_height = len(desc_lines[:3]) * line_height  # Max 3 lines
            available_desc_height = 80
            desc_start_y = desc_y + (available_desc_height - total_desc_height) // 2

            for i, line in enumerate(desc_lines[:3]):  # Max 3 lines for better spacing
                bbox = draw.textbbox((0, 0), line, font=self.fonts['body'])
                text_width = bbox[2] - bbox[0]
                line_x = (self.card_width - text_width) // 2
                line_y = desc_start_y + i * line_height

                draw.text((line_x, line_y), line, 
                         fill=self.hex_to_rgb(colors['accent']), font=self.fonts['body'])

        # Add prize value/details with smaller, cleaner sizing
        value_text = self._format_prize_value(prize_data)
        if value_text:
            # Perfect value text centering with smaller font
            value_bbox = draw.textbbox((0, 0), value_text, font=self.fonts['body'])  # Use body font instead of subtitle
            value_width = value_bbox[2] - value_bbox[0]
            value_height = value_bbox[3] - value_bbox[1]

            # Reduced padding for cleaner look
            padding = 8
            bg_width = value_width + padding * 2
            bg_height = value_height + padding * 2

            # Position background at bottom of card
            bg_x1 = (self.card_width - bg_width) // 2
            bg_y1 = self.card_height - 50 - bg_height // 2  # Moved up slightly
            bg_x2 = bg_x1 + bg_width
            bg_y2 = bg_y1 + bg_height

            # Value background with smaller radius for cleaner look
            draw.rectangle([bg_x1, bg_y1, bg_x2, bg_y2],
                                  fill=(0, 0, 0, 150))

            # Perfect mathematical centering for value text INSIDE the background oval
            font_ascent, font_descent = self.fonts['body'].getmetrics()

            # Calculate exact center position within the background rectangle
            bg_center_x = bg_x1 + bg_width // 2
            bg_center_y = bg_y1 + bg_height // 2

            # Position text so its visual center aligns with background center
            value_x = bg_center_x - value_width // 2
            # Adjust for font baseline to achieve true visual centering
            value_y = bg_center_y - (font_ascent // 2)

            # Value text perfectly centered INSIDE the oval background
            draw.text((value_x, value_y), value_text, 
                     fill='white', font=self.fonts['body'])

        # AI artwork indicator removed as per requirements

        # Add glow effect for high rarities
        if rarity in ['epic', 'legendary', 'mythic']:
            card = self.add_glow_effect(card, colors['glow'], 
                                      intensity=15 if rarity == 'mythic' else 10)

        return card

    def _get_prize_icon(self, prize_type: str, prize_data: Dict) -> str:
        """Get text-based icon for prize type"""
        icons = {
            'currency': '$',
            'role': '@',
            'item': '*',
            'weapon': '!',
            'skin': '~',
            'character': '&',
            'vehicle': '#',
            'emote': ':)',
            'spray': '>>',
            'banner': '[]',
            'nothing': 'X'
        }

        # Check for specific game items
        name = prize_data.get('name', '').lower()
        if 'skin' in name:
            return '~'
        elif 'weapon' in name:
            return '!'
        elif 'character' in name:
            return '&'
        elif 'emote' in name:
            return ':)'
        elif 'coin' in name or 'dollar' in name or 'btc' in name or 'eth' in name:
            return '$'
        elif 'role' in name:
            return '@'

        return icons.get(prize_type, '*')

    def _format_prize_value(self, prize_data: Dict) -> str:
        """Format prize value for display"""
        prize_type = prize_data.get('prize_type', 'item')

        if prize_type == 'currency':
            from .currency_config import CurrencyConfig
            currency_config = CurrencyConfig()
            value = prize_data.get('prize_value', {})
            amount = value.get('amount', 0)
            return f"$ {amount:.8f} {currency_config.get_currency_name()}"

        elif prize_type == 'role':
            return "Discord Role"

        elif prize_type == 'item':
            return "Collectible Item"

        return prize_data.get('name', 'Prize')

    def _wrap_text(self, text: str, max_width: int, font: ImageFont.FreeTypeFont) -> List[str]:
        """Wrap text to fit within max width"""
        words = text.split()
        lines = []
        current_line = []

        for word in words:
            test_line = ' '.join(current_line + [word])
            bbox = font.getbbox(test_line)
            if bbox[2] - bbox[0] <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                    current_line = [word]
                else:
                    # Word is too long, add it anyway
                    lines.append(word)

        if current_line:
            lines.append(' '.join(current_line))

        return lines

    def create_card_collection(self, prizes: List[Dict], game: str = None) -> Image.Image:
        """Create a collection view of multiple prize cards"""
        if not prizes:
            return None

        # Calculate grid layout with perfect alignment
        cards_per_row = 3
        rows = (len(prizes) + cards_per_row - 1) // cards_per_row

        # Card dimensions with precise spacing
        card_spacing = 25  # Increased spacing for better visual separation
        margin = 30  # Margin around the entire collection

        # Calculate precise dimensions
        collection_width = (self.card_width * cards_per_row) + (card_spacing * (cards_per_row - 1)) + (margin * 2)
        collection_height = (self.card_height * rows) + (card_spacing * (rows - 1)) + (margin * 2)

        # Create collection image with dark background for better contrast
        collection = Image.new('RGBA', (collection_width, collection_height), (25, 25, 25, 255))

        # Add subtle border
        draw = ImageDraw.Draw(collection)
        draw.rectangle([0, 0, collection_width-1, collection_height-1], 
                      outline=(60, 60, 60, 255), width=2)

        # Add each card with perfect alignment
        for i, prize in enumerate(prizes):
            card = self.create_prize_card(prize, game)

            # Calculate precise position
            col = i % cards_per_row
            row = i // cards_per_row

            # Perfect alignment calculation
            x = margin + (col * (self.card_width + card_spacing))
            y = margin + (row * (self.card_height + card_spacing))

            # Ensure cards are perfectly aligned
            collection.paste(card, (x, y), card)

        return collection

    def create_winner_card(self, prize: Dict, rarity: Dict, guild_id: int, user_mention: str) -> bytes:
        """Create a winner card screenshot showing the prize that was won"""
        try:
            # Create winner card with larger size for better visibility
            winner_width = 500
            winner_height = 650

            # Create base image with server banner background
            winner_image = Image.new('RGBA', (winner_width, winner_height), (30, 30, 30, 255))

            # Skip server banner loading to prevent circular imports - using gradient background
            print(f"DEBUG: Using gradient background (server banner disabled to prevent circular imports)")
            rarity_name = rarity['name'].lower() if isinstance(rarity, dict) else rarity.lower()
            winner_image = self.create_gradient_background(winner_width, winner_height, rarity_name)

            draw = ImageDraw.Draw(winner_image)

            # Get rarity colors
            rarity_name = rarity['name'].lower()
            colors = self.rarity_colors.get(rarity_name, self.rarity_colors['common'])

            # Draw main winner text at top
            winner_text = "WINNER!"
            winner_font = self._get_font('title')
            winner_bbox = draw.textbbox((0, 0), winner_text, font=winner_font)
            winner_width_text = winner_bbox[2] - winner_bbox[0]
            winner_x = (winner_width - winner_width_text) // 2
            winner_y = 40

            # Add glow effect for winner text
            glow_color = self.hex_to_rgb(colors['glow'])
            for offset in [(2, 2), (-2, 2), (2, -2), (-2, -2)]:
                draw.text((winner_x + offset[0], winner_y + offset[1]), winner_text, 
                         fill=glow_color, font=winner_font)

            # Draw main winner text
            draw.text((winner_x, winner_y), winner_text, fill='white', font=winner_font)

            # Draw prize card in center
            card_y = 120
            card_x = (winner_width - self.card_width) // 2

            # Create the actual prize card (smaller version)
            prize_card = self.create_prize_card(prize, rarity=rarity_name)
            prize_card = prize_card.resize((280, 420), Image.LANCZOS)  # Smaller card for winner display

            # Add card with border
            border_width = 4
            border_color = self.hex_to_rgb(colors['primary'])

            # Draw border around card
            border_rect = [card_x - border_width, card_y - border_width, 
                          card_x + 280 + border_width, card_y + 420 + border_width]
            draw.rectangle(border_rect, fill=border_color)

            # Paste the prize card
            winner_image.paste(prize_card, (card_x, card_y), prize_card)

            # Add congratulations text below card
            congrats_text = f"Congratulations {user_mention}!"
            congrats_font = self._get_font('body')
            congrats_bbox = draw.textbbox((0, 0), congrats_text, font=congrats_font)
            congrats_width_text = congrats_bbox[2] - congrats_bbox[0]
            congrats_x = (winner_width - congrats_width_text) // 2
            congrats_y = card_y + 420 + 30

            # Draw congratulations text with glow
            for offset in [(1, 1), (-1, 1), (1, -1), (-1, -1)]:
                draw.text((congrats_x + offset[0], congrats_y + offset[1]), congrats_text, 
                         fill=glow_color, font=congrats_font)
            draw.text((congrats_x, congrats_y), congrats_text, fill='white', font=congrats_font)

            # Add prize details below
            prize_details = f"You won: {prize['name']} ({rarity['name']} Rarity)"
            details_font = self._get_font('small')
            details_bbox = draw.textbbox((0, 0), prize_details, font=details_font)
            details_width_text = details_bbox[2] - details_bbox[0]
            details_x = (winner_width - details_width_text) // 2
            details_y = congrats_y + 40

            draw.text((details_x, details_y), prize_details, 
                     fill=self.hex_to_rgb(colors['accent']), font=details_font)

            # Convert to bytes
            buffer = io.BytesIO()
            winner_image.save(buffer, format='PNG', optimize=True)
            buffer.seek(0)

            return buffer.getvalue()

        except Exception as e:
            print(f"DEBUG: Error creating winner card: {e}")
            return None

    def create_gradient_background(self, width: int, height: int, rarity: str) -> Image.Image:
        """Create a gradient background based on rarity"""
        colors = self.rarity_colors.get(rarity, self.rarity_colors['common'])

        # Create gradient from primary to secondary color
        primary = self.hex_to_rgb(colors['primary'])
        secondary = self.hex_to_rgb(colors['secondary'])

        img = Image.new('RGBA', (width, height), primary)
        draw = ImageDraw.Draw(img)

        # Create vertical gradient
        for y in range(height):
            ratio = y / height
            r = int(primary[0] * (1 - ratio) + secondary[0] * ratio)
            g = int(primary[1] * (1 - ratio) + secondary[1] * ratio)
            b = int(primary[2] * (1 - ratio) + secondary[2] * ratio)

            draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

        return img

    def save_card_as_bytes(self, card: Image.Image) -> io.BytesIO:
        """Save card as bytes for Discord upload"""
        img_bytes = io.BytesIO()
        card.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        return img_bytes

    async def create_card_with_stored_artwork(self, prize_id: int, prize_name: str, description: str, 
                                            rarity: str, prize_value: str, ai_batch_generator=None) -> io.BytesIO:
        """Create a prize card using stored AI artwork if available"""

        # Try to get stored artwork
        stored_artwork = None
        if ai_batch_generator:
            stored_artwork = await ai_batch_generator.get_prize_artwork(prize_id)

        if stored_artwork:
            # Use stored AI artwork
            return self.create_ai_enhanced_card(prize_name, description, rarity, prize_value, stored_artwork)
        else:
            # Fall back to regular card
            card = self.create_card(prize_name, description, rarity, prize_value)
            return self.save_card_as_bytes(card)

    def create_rarity_showcase(self, prizes: List[Dict], game: str = None) -> Image.Image:
        """Create a showcase of prizes grouped by rarity"""
        if not prizes:
            return None

        # Group prizes by rarity
        rarity_groups = {}
        for prize in prizes:
            rarity = prize.get('rarity', 'common')
            if rarity not in rarity_groups:
                rarity_groups[rarity] = []
            rarity_groups[rarity].append(prize)

        # Define rarity order
        rarity_order = ['mythic', 'legendary', 'epic', 'rare', 'uncommon', 'common']

        # Calculate layout
        total_height = 0
        section_height = 150
        title_height = 40

        # Calculate required height
        for rarity in rarity_order:
            if rarity in rarity_groups:
                total_height += title_height + section_height + 20  # spacing

        showcase_width = 1200
        showcase = Image.new('RGBA', (showcase_width, total_height), (30, 30, 30, 255))
        draw = ImageDraw.Draw(showcase)

        current_y = 0

        # Create sections for each rarity
        for rarity in rarity_order:
            if rarity not in rarity_groups:
                continue

            rarity_prizes = rarity_groups[rarity]
            colors = self.rarity_colors[rarity]

            # Draw rarity title
            title_text = f"{rarity.upper()} ({len(rarity_prizes)} items)"
            title_bbox = draw.textbbox((0, 0), title_text, font=self.fonts['title'])
            title_width = title_bbox[2] - title_bbox[0]
            title_x = (showcase_width - title_width) // 2

            # Title background
            draw.rectangle([title_x - 20, current_y, 
                                   title_x + title_width + 20, current_y + title_height],
                                  fill=self.hex_to_rgb(colors['primary']))

            # Title text
            draw.text((title_x, current_y + 8), title_text, 
                     fill='white', font=self.fonts['title'])

            current_y += title_height + 10

            # Create mini cards for this rarity
            mini_card_width = 180
            mini_card_height = 120
            cards_per_row = 6
            card_spacing = 10

            for i, prize in enumerate(rarity_prizes[:cards_per_row]):  # Show max 6 per rarity
                col = i % cards_per_row
                x = col * (mini_card_width + card_spacing) + (showcase_width - (cards_per_row * (mini_card_width + card_spacing) - card_spacing)) // 2
                y = current_y

                # Create mini card
                mini_card = Image.new('RGBA', (mini_card_width, mini_card_height), (0, 0, 0, 0))
                mini_draw = ImageDraw.Draw(mini_card)

                # Card background
                mini_draw.rectangle([0, 0, mini_card_width, mini_card_height],
                                           fill=self.hex_to_rgb(colors['primary']))

                # Border
                mini_draw.rectangle([0, 0, mini_card_width, mini_card_height],
                                           outline=self.hex_to_rgb(colors['glow']), width=2)

                # Prize name with perfect centering
                name = prize.get('name', 'Unknown')[:15] + ('...' if len(prize.get('name', '')) > 15 else '')
                name_bbox = mini_draw.textbbox((0, 0), name, font=self.fonts['body'])
                name_width = name_bbox[2] - name_bbox[0]
                name_height = name_bbox[3] - name_bbox[1]
                name_x = (mini_card_width - name_width) // 2
                mini_draw.text((name_x, 15), name, fill='white', font=self.fonts['body'])

                # Prize icon with perfect centering
                icon = self._get_prize_icon(prize.get('prize_type', 'item'), prize)
                icon_bbox = mini_draw.textbbox((0, 0), icon, font=self.fonts['title'])
                icon_width = icon_bbox[2] - icon_bbox[0]
                icon_height = icon_bbox[3] - icon_bbox[1]

                # Perfect icon centering
                icon_center_x = mini_card_width // 2
                icon_center_y = 55
                icon_x = icon_center_x - icon_width // 2
                icon_y = icon_center_y - icon_height // 2

                # Add icon background for better visibility with perfect centering
                bg_radius = 15
                mini_draw.ellipse([icon_center_x - bg_radius, icon_center_y - bg_radius,
                                  icon_center_x + bg_radius, icon_center_y + bg_radius],
                                 fill=(0, 0, 0, 120))
                mini_draw.text((icon_x, icon_y), icon, fill='white', font=self.fonts['title'])

                # Prize value with perfect centering
                value_text = self._format_prize_value(prize)
                if len(value_text) > 12:
                    value_text = value_text[:12] + '...'
                value_bbox = mini_draw.textbbox((0, 0), value_text, font=self.fonts['small'])
                value_width = value_bbox[2] - value_bbox[0]
                value_x = (mini_card_width - value_width) // 2
                mini_draw.text((value_x, 85), value_text, fill=self.hex_to_rgb(colors['accent']), font=self.fonts['small'])

                # Paste mini card to showcase
                showcase.paste(mini_card, (x, y), mini_card)

            current_y += section_height + 20

        return showcase

    def create_collection_gallery(self, prizes: List[Dict], game: str = None) -> Image.Image:
        """Create a gallery view of prize cards"""
        if not prizes:
            return None

        # Use existing collection method but with better layout
        return self.create_card_collection(prizes, game)

    def create_random_selection(self, prizes: List[Dict], count: int = 6, game: str = None) -> Image.Image:
        """Create a random selection of prize cards"""
        if not prizes:
            return None

        # Randomly select prizes (limit to 6 for optimal display)
        selected_prizes = random.sample(prizes, min(count, len(prizes)))

        # Create cards for selected prizes using the perfect alignment system
        return self.create_card_collection(selected_prizes, game)