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
                'icon': '🎯',
                'color': '#F99E1A',
                'background': 'linear-gradient(135deg, #F99E1A, #FF6B35)'
            },
            'csgo': {
                'icon': '🔫',
                'color': '#FF6B35',
                'background': 'linear-gradient(135deg, #FF6B35, #F7931E)'
            },
            'apex': {
                'icon': '🏆',
                'color': '#FF6B35',
                'background': 'linear-gradient(135deg, #FF6B35, #FF8C42)'
            },
            'valorant': {
                'icon': '⚡',
                'color': '#FF4655',
                'background': 'linear-gradient(135deg, #FF4655, #BD3944)'
            },
            'fortnite': {
                'icon': '🏗️',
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
    
    def hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        """Convert hex color to RGB tuple"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    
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
        draw.rounded_rectangle([0, 0, image.size[0], image.size[1]], 
                             radius=radius, fill=255)
        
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
            glow_draw.rounded_rectangle(
                [i, i, glow_size[0] - i, glow_size[1] - i],
                radius=self.corner_radius + i,
                outline=(*glow_rgb, alpha),
                width=2
            )
        
        # Composite glow with original image
        result = Image.new('RGBA', glow_size, (0, 0, 0, 0))
        result.paste(glow, (0, 0))
        result.paste(image, (intensity, intensity), image)
        
        return result
    
    def create_prize_card(self, prize_data: Dict, game: str = None) -> Image.Image:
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
        
        # Add rarity border with consistent thickness
        border_width = 6 if rarity in ['legendary', 'mythic'] else 3
        border_color = self.hex_to_rgb(colors['glow'])
        
        draw.rounded_rectangle(
            [border_width//2, border_width//2, 
             self.card_width - border_width//2, self.card_height - border_width//2],
            radius=self.corner_radius,
            outline=border_color,
            width=border_width
        )
        
        # Add game icon/theme if available
        if game and game in self.game_themes:
            game_theme = self.game_themes[game]
            # Add game icon at top right
            draw.text((self.card_width - 50, 20), game_theme['icon'], 
                     fill='white', font=self.fonts['title'])
        
        # Add rarity indicator
        rarity_y = 30
        rarity_text = f"★ {rarity.upper()} ★"
        rarity_bbox = draw.textbbox((0, 0), rarity_text, font=self.fonts['subtitle'])
        rarity_width = rarity_bbox[2] - rarity_bbox[0]
        rarity_x = (self.card_width - rarity_width) // 2
        
        # Rarity background
        draw.rounded_rectangle([rarity_x - 10, rarity_y - 5, 
                               rarity_x + rarity_width + 10, rarity_y + 25],
                             radius=10, fill=self.hex_to_rgb(colors['accent']))
        
        # Rarity text
        draw.text((rarity_x, rarity_y), rarity_text, 
                 fill=self.hex_to_rgb(colors['primary']), font=self.fonts['subtitle'])
        
        # Add prize name with perfect centering
        name_y = 80
        name_lines = self._wrap_text(prize_name, self.card_width - 40, self.fonts['title'])
        
        # Center the entire text block
        total_text_height = len(name_lines) * 30
        start_y = name_y + (60 - total_text_height) // 2  # Center in available space
        
        for i, line in enumerate(name_lines):
            line_bbox = draw.textbbox((0, 0), line, font=self.fonts['title'])
            line_width = line_bbox[2] - line_bbox[0]
            line_x = (self.card_width - line_width) // 2
            
            # Text shadow for depth
            draw.text((line_x + 2, start_y + i * 30 + 2), line, 
                     fill=(0, 0, 0, 128), font=self.fonts['title'])
            # Main text
            draw.text((line_x, start_y + i * 30), line, 
                     fill='white', font=self.fonts['title'])
        
        # Add prize icon based on type with background
        icon_y = start_y + len(name_lines) * 30 + 20
        prize_icon = self._get_prize_icon(prize_type, prize_data)
        if prize_icon:
            icon_bbox = draw.textbbox((0, 0), prize_icon, font=self.fonts['title'])
            icon_width = icon_bbox[2] - icon_bbox[0]
            icon_x = (self.card_width - icon_width) // 2
            
            # Add icon background circle for better visibility
            icon_bg_radius = 25
            icon_bg_x = self.card_width // 2
            icon_bg_y = icon_y + 15
            
            # Draw circle background
            draw.ellipse([icon_bg_x - icon_bg_radius, icon_bg_y - icon_bg_radius,
                         icon_bg_x + icon_bg_radius, icon_bg_y + icon_bg_radius],
                        fill=(0, 0, 0, 120))
            
            # Draw icon
            draw.text((icon_x, icon_y), prize_icon, fill='white', font=self.fonts['title'])
        
        # Add description
        desc_y = icon_y + 60
        if description:
            desc_lines = self._wrap_text(description, self.card_width - 40, self.fonts['body'])
            for i, line in enumerate(desc_lines[:4]):  # Max 4 lines
                line_bbox = draw.textbbox((0, 0), line, font=self.fonts['body'])
                line_width = line_bbox[2] - line_bbox[0]
                line_x = (self.card_width - line_width) // 2
                draw.text((line_x, desc_y + i * 20), line, 
                         fill=self.hex_to_rgb(colors['accent']), font=self.fonts['body'])
        
        # Add prize value/details
        value_y = self.card_height - 80
        value_text = self._format_prize_value(prize_data)
        if value_text:
            value_bbox = draw.textbbox((0, 0), value_text, font=self.fonts['subtitle'])
            value_width = value_bbox[2] - value_bbox[0]
            value_x = (self.card_width - value_width) // 2
            
            # Value background
            draw.rounded_rectangle([value_x - 10, value_y - 5, 
                                   value_x + value_width + 10, value_y + 25],
                                 radius=8, fill=(0, 0, 0, 100))
            
            # Value text
            draw.text((value_x, value_y), value_text, 
                     fill='white', font=self.fonts['subtitle'])
        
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
            value = prize_data.get('prize_value', {})
            amount = value.get('amount', 0)
            currency = value.get('currency', 'CARTEL')
            return f"{amount} {currency.upper()}"
        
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
    
    def save_card_as_bytes(self, card: Image.Image) -> io.BytesIO:
        """Save card as bytes for Discord upload"""
        img_bytes = io.BytesIO()
        card.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        return img_bytes
    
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
            draw.rounded_rectangle([title_x - 20, current_y, 
                                   title_x + title_width + 20, current_y + title_height],
                                 radius=10, fill=self.hex_to_rgb(colors['primary']))
            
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
                mini_draw.rounded_rectangle([0, 0, mini_card_width, mini_card_height],
                                          radius=10, fill=self.hex_to_rgb(colors['primary']))
                
                # Border
                mini_draw.rounded_rectangle([0, 0, mini_card_width, mini_card_height],
                                          radius=10, outline=self.hex_to_rgb(colors['glow']), width=2)
                
                # Prize name
                name = prize.get('name', 'Unknown')[:15] + ('...' if len(prize.get('name', '')) > 15 else '')
                name_bbox = mini_draw.textbbox((0, 0), name, font=self.fonts['body'])
                name_width = name_bbox[2] - name_bbox[0]
                name_x = (mini_card_width - name_width) // 2
                mini_draw.text((name_x, 20), name, fill='white', font=self.fonts['body'])
                
                # Prize icon with larger, more visible display
                icon = self._get_prize_icon(prize.get('prize_type', 'item'), prize)
                icon_bbox = mini_draw.textbbox((0, 0), icon, font=self.fonts['title'])
                icon_width = icon_bbox[2] - icon_bbox[0]
                icon_x = (mini_card_width - icon_width) // 2
                
                # Add icon background for better visibility
                mini_draw.rounded_rectangle([icon_x - 8, 45, icon_x + icon_width + 8, 75],
                                          radius=5, fill=(0, 0, 0, 100))
                mini_draw.text((icon_x, 50), icon, fill='white', font=self.fonts['title'])
                
                # Prize value
                value_text = self._format_prize_value(prize)
                if len(value_text) > 12:
                    value_text = value_text[:12] + '...'
                value_bbox = mini_draw.textbbox((0, 0), value_text, font=self.fonts['small'])
                value_width = value_bbox[2] - value_bbox[0]
                value_x = (mini_card_width - value_width) // 2
                mini_draw.text((value_x, 90), value_text, fill=self.hex_to_rgb(colors['accent']), font=self.fonts['small'])
                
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
        img_bytes.seek(0)
        return img_bytes