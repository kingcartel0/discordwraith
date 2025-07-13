import discord
from discord.ext import commands
from discord import app_commands
import random
import json
import asyncio
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import io
import aiohttp
import os
from typing import Dict, List, Optional, Tuple
import colorsys
import math

class PrizeGenerator:
    """Advanced prize generator with game-inspired templates and visual frames"""
    
    def __init__(self, bot):
        self.bot = bot
        self.prize_templates = {
            'overwatch': {
                'common': [
                    {'name': 'Voice Line: "Hello!"', 'type': 'voice_line', 'description': 'A friendly greeting voice line'},
                    {'name': 'Spray: Team Logo', 'type': 'spray', 'description': 'Show your team spirit with this spray'},
                    {'name': 'Player Icon: Basic Shield', 'type': 'player_icon', 'description': 'A simple shield icon'},
                    {'name': 'Voice Line: "Thanks!"', 'type': 'voice_line', 'description': 'Express gratitude with this voice line'},
                    {'name': 'Spray: Question Mark', 'type': 'spray', 'description': 'Express confusion with this spray'},
                    {'name': 'Player Icon: Star', 'type': 'player_icon', 'description': 'A bright star icon'},
                    {'name': 'Voice Line: "Good Game!"', 'type': 'voice_line', 'description': 'Show good sportsmanship'},
                    {'name': 'Spray: Thumbs Up', 'type': 'spray', 'description': 'Show approval with this spray'},
                ],
                'uncommon': [
                    {'name': 'Skin: Classic Blue', 'type': 'skin', 'description': 'A sleek blue weapon skin'},
                    {'name': 'Emote: Wave', 'type': 'emote', 'description': 'Wave to your teammates'},
                    {'name': 'Player Icon: Lightning Bolt', 'type': 'player_icon', 'description': 'Show your energy with this icon'},
                    {'name': 'Victory Pose: Confident', 'type': 'victory_pose', 'description': 'Strike a confident pose'},
                    {'name': 'Skin: Forest Green', 'type': 'skin', 'description': 'Blend in with this forest skin'},
                    {'name': 'Emote: Salute', 'type': 'emote', 'description': 'Show respect with a salute'},
                ],
                'rare': [
                    {'name': 'Skin: Cyber Punk', 'type': 'skin', 'description': 'Futuristic cyberpunk aesthetics'},
                    {'name': 'Emote: Dance Move', 'type': 'emote', 'description': 'Show off your moves'},
                    {'name': 'Victory Pose: Heroic', 'type': 'victory_pose', 'description': 'Strike a heroic pose'},
                    {'name': 'Highlight Intro: Dramatic', 'type': 'highlight_intro', 'description': 'Make a dramatic entrance'},
                    {'name': 'Skin: Neon Glow', 'type': 'skin', 'description': 'Glow in the dark with neon colors'},
                ],
                'epic': [
                    {'name': 'Legendary Skin: Dragon Fire', 'type': 'legendary_skin', 'description': 'Unleash the power of dragon fire'},
                    {'name': 'Emote: Ultimate Victory', 'type': 'emote', 'description': 'Celebrate your ultimate victory'},
                    {'name': 'Victory Pose: Champion', 'type': 'victory_pose', 'description': 'Pose like a true champion'},
                    {'name': 'Highlight Intro: Spectacular', 'type': 'highlight_intro', 'description': 'Make a spectacular entrance'},
                ],
                'legendary': [
                    {'name': 'Mythic Skin: Celestial Warrior', 'type': 'mythic_skin', 'description': 'Harness the power of the cosmos'},
                    {'name': 'Exclusive Emote: Phantom Dance', 'type': 'exclusive_emote', 'description': 'An ethereal dance of shadows'},
                    {'name': 'Ultimate Victory Pose: Godlike', 'type': 'victory_pose', 'description': 'Ascend to godlike status'},
                ],
                'mythic': [
                    {'name': 'Transcendent Skin: Void Master', 'type': 'transcendent_skin', 'description': 'Master of the void itself'},
                    {'name': 'Reality Emote: Time Warp', 'type': 'reality_emote', 'description': 'Bend time and space to your will'},
                    {'name': 'Cosmic Victory Pose: Universe Creator', 'type': 'cosmic_victory_pose', 'description': 'Create universes with your presence'},
                ]
            },
            'csgo': {
                'common': [
                    {'name': 'Sticker: Team Logo', 'type': 'sticker', 'description': 'Show your team allegiance'},
                    {'name': 'Graffiti: Smiley Face', 'type': 'graffiti', 'description': 'Spread positivity on the battlefield'},
                    {'name': 'Name Tag', 'type': 'name_tag', 'description': 'Personalize your weapon'},
                    {'name': 'Sticker: Good Luck', 'type': 'sticker', 'description': 'Bring luck to your matches'},
                    {'name': 'Graffiti: GG', 'type': 'graffiti', 'description': 'Show good sportsmanship'},
                ],
                'uncommon': [
                    {'name': 'Weapon Skin: Forest DDPAT', 'type': 'weapon_skin', 'description': 'Woodland camouflage pattern'},
                    {'name': 'Sticker: Bomb Squad', 'type': 'sticker', 'description': 'Professional bomb disposal unit'},
                    {'name': 'Music Kit: Mainframe', 'type': 'music_kit', 'description': 'Electronic beats for your matches'},
                    {'name': 'Weapon Skin: Urban Masked', 'type': 'weapon_skin', 'description': 'Urban warfare camouflage'},
                ],
                'rare': [
                    {'name': 'Weapon Skin: Asiimov', 'type': 'weapon_skin', 'description': 'Futuristic white and orange design'},
                    {'name': 'Sticker: Howling Dawn', 'type': 'sticker', 'description': 'Legendary wolf howling at dawn'},
                    {'name': 'Music Kit: Crimson Assault', 'type': 'music_kit', 'description': 'Intense combat music'},
                    {'name': 'Weapon Skin: Hyper Beast', 'type': 'weapon_skin', 'description': 'Colorful mythical creature design'},
                ],
                'epic': [
                    {'name': 'Weapon Skin: Dragon Lore', 'type': 'weapon_skin', 'description': 'Legendary dragon-themed artwork'},
                    {'name': 'Knife: Karambit Fade', 'type': 'knife', 'description': 'Curved blade with gradient colors'},
                    {'name': 'Sticker: Titan (Holo)', 'type': 'sticker', 'description': 'Holographic legendary team sticker'},
                    {'name': 'Music Kit: A New Beginning', 'type': 'music_kit', 'description': 'Epic orchestral soundtrack'},
                ],
                'legendary': [
                    {'name': 'Knife: Butterfly Doppler', 'type': 'knife', 'description': 'Butterfly knife with Doppler phase patterns'},
                    {'name': 'Weapon Skin: Medusa', 'type': 'weapon_skin', 'description': 'Mythological Medusa artwork'},
                    {'name': 'Gloves: Pandora\'s Box', 'type': 'gloves', 'description': 'Mysterious ancient artifact gloves'},
                ],
                'mythic': [
                    {'name': 'Knife: Karambit Gamma Doppler', 'type': 'knife', 'description': 'Ultra-rare radioactive Doppler pattern'},
                    {'name': 'Weapon Skin: Howl', 'type': 'weapon_skin', 'description': 'Contraband wolf design'},
                    {'name': 'Gloves: Crimson Kimono', 'type': 'gloves', 'description': 'Traditional Japanese crimson design'},
                ]
            },
            'apex': {
                'common': [
                    {'name': 'Banner Frame: Basic', 'type': 'banner_frame', 'description': 'Simple banner frame'},
                    {'name': 'Quip: "Let\'s go!"', 'type': 'quip', 'description': 'Motivational battle cry'},
                    {'name': 'Tracker: Kills', 'type': 'tracker', 'description': 'Track your elimination count'},
                    {'name': 'Banner Pose: Ready', 'type': 'banner_pose', 'description': 'Strike a ready pose'},
                ],
                'uncommon': [
                    {'name': 'Weapon Skin: Velocity', 'type': 'weapon_skin', 'description': 'Speed-inspired design'},
                    {'name': 'Finisher: Quick Strike', 'type': 'finisher', 'description': 'Swift elimination move'},
                    {'name': 'Skydive Emote: Spin', 'type': 'skydive_emote', 'description': 'Spin while diving'},
                    {'name': 'Banner Frame: Tech', 'type': 'banner_frame', 'description': 'Futuristic tech frame'},
                ],
                'rare': [
                    {'name': 'Weapon Skin: Outlands Avalanche', 'type': 'weapon_skin', 'description': 'Icy mountain design'},
                    {'name': 'Finisher: Shadowstep', 'type': 'finisher', 'description': 'Teleport behind enemies'},
                    {'name': 'Skydive Emote: Backflip', 'type': 'skydive_emote', 'description': 'Acrobatic aerial move'},
                    {'name': 'Banner Frame: Apex Predator', 'type': 'banner_frame', 'description': 'Elite predator design'},
                ],
                'epic': [
                    {'name': 'Legendary Skin: Void Walker', 'type': 'legendary_skin', 'description': 'Interdimensional traveler'},
                    {'name': 'Finisher: Dimensional Rift', 'type': 'finisher', 'description': 'Tear through dimensions'},
                    {'name': 'Skydive Emote: Phoenix Rising', 'type': 'skydive_emote', 'description': 'Rise like a phoenix'},
                    {'name': 'Banner Frame: Champion', 'type': 'banner_frame', 'description': 'Championship frame'},
                ],
                'legendary': [
                    {'name': 'Mythic Skin: Quantum Ranger', 'type': 'mythic_skin', 'description': 'Quantum-powered warrior'},
                    {'name': 'Finisher: Reality Shatter', 'type': 'finisher', 'description': 'Shatter reality itself'},
                    {'name': 'Skydive Emote: Cosmic Dive', 'type': 'skydive_emote', 'description': 'Dive through the cosmos'},
                ],
                'mythic': [
                    {'name': 'Transcendent Skin: Void Emperor', 'type': 'transcendent_skin', 'description': 'Rule over the void'},
                    {'name': 'Finisher: Universe Collapse', 'type': 'finisher', 'description': 'Collapse the universe'},
                    {'name': 'Skydive Emote: Big Bang', 'type': 'skydive_emote', 'description': 'Create new universes'},
                ]
            },
            'valorant': {
                'common': [
                    {'name': 'Gun Buddy: Basic', 'type': 'gun_buddy', 'description': 'Simple weapon charm'},
                    {'name': 'Spray: Team Logo', 'type': 'spray', 'description': 'Show your team pride'},
                    {'name': 'Player Card: Agent', 'type': 'player_card', 'description': 'Agent-themed player card'},
                    {'name': 'Gun Buddy: Tactibear', 'type': 'gun_buddy', 'description': 'Tactical teddy bear'},
                ],
                'uncommon': [
                    {'name': 'Weapon Skin: Avalanche', 'type': 'weapon_skin', 'description': 'Icy mountain design'},
                    {'name': 'Spray: Radiant', 'type': 'spray', 'description': 'Radiant energy design'},
                    {'name': 'Player Card: Phantom', 'type': 'player_card', 'description': 'Phantom weapon card'},
                    {'name': 'Gun Buddy: Raze Bot', 'type': 'gun_buddy', 'description': 'Explosive robot buddy'},
                ],
                'rare': [
                    {'name': 'Weapon Skin: Prime', 'type': 'weapon_skin', 'description': 'Premium golden design'},
                    {'name': 'Spray: Vandal', 'type': 'spray', 'description': 'Vandal weapon spray'},
                    {'name': 'Player Card: Sage', 'type': 'player_card', 'description': 'Sage agent card'},
                    {'name': 'Gun Buddy: Jett Kunai', 'type': 'gun_buddy', 'description': 'Jett\'s signature kunai'},
                ],
                'epic': [
                    {'name': 'Weapon Skin: Elderflame', 'type': 'weapon_skin', 'description': 'Ancient dragon fire'},
                    {'name': 'Spray: Vandal Headshot', 'type': 'spray', 'description': 'Precision headshot spray'},
                    {'name': 'Player Card: Radiant Rank', 'type': 'player_card', 'description': 'Highest rank achievement'},
                    {'name': 'Gun Buddy: Dragon', 'type': 'gun_buddy', 'description': 'Mythical dragon charm'},
                ],
                'legendary': [
                    {'name': 'Weapon Skin: Spectrum', 'type': 'weapon_skin', 'description': 'Rainbow spectrum energy'},
                    {'name': 'Spray: Ace', 'type': 'spray', 'description': 'Celebrate your ace'},
                    {'name': 'Player Card: Immortal', 'type': 'player_card', 'description': 'Immortal achievement'},
                ],
                'mythic': [
                    {'name': 'Weapon Skin: Singularity', 'type': 'weapon_skin', 'description': 'Black hole energy'},
                    {'name': 'Spray: Cosmic', 'type': 'spray', 'description': 'Cosmic energy spray'},
                    {'name': 'Player Card: Transcendent', 'type': 'player_card', 'description': 'Beyond mortal ranks'},
                ]
            },
            'fortnite': {
                'common': [
                    {'name': 'Emote: Default Dance', 'type': 'emote', 'description': 'Classic default dance'},
                    {'name': 'Pickaxe: Harvesting Tool', 'type': 'pickaxe', 'description': 'Basic harvesting tool'},
                    {'name': 'Wrap: Solid Colors', 'type': 'wrap', 'description': 'Simple solid color wrap'},
                    {'name': 'Emote: Wave', 'type': 'emote', 'description': 'Friendly wave gesture'},
                ],
                'uncommon': [
                    {'name': 'Skin: Uncommon Outfit', 'type': 'skin', 'description': 'Stylish uncommon outfit'},
                    {'name': 'Pickaxe: Tactical', 'type': 'pickaxe', 'description': 'Military-style pickaxe'},
                    {'name': 'Glider: Standard', 'type': 'glider', 'description': 'Reliable glider'},
                    {'name': 'Emote: Thumbs Up', 'type': 'emote', 'description': 'Show approval'},
                ],
                'rare': [
                    {'name': 'Skin: Rare Outfit', 'type': 'skin', 'description': 'Premium rare outfit'},
                    {'name': 'Pickaxe: Energy Sword', 'type': 'pickaxe', 'description': 'Futuristic energy blade'},
                    {'name': 'Glider: Stealth', 'type': 'glider', 'description': 'Stealth technology glider'},
                    {'name': 'Emote: Floss', 'type': 'emote', 'description': 'Popular floss dance'},
                ],
                'epic': [
                    {'name': 'Skin: Epic Outfit', 'type': 'skin', 'description': 'Epic legendary outfit'},
                    {'name': 'Pickaxe: Mjolnir', 'type': 'pickaxe', 'description': 'Thor\'s legendary hammer'},
                    {'name': 'Glider: Dragon', 'type': 'glider', 'description': 'Ride a mighty dragon'},
                    {'name': 'Emote: Orange Justice', 'type': 'emote', 'description': 'Justice-themed dance'},
                ],
                'legendary': [
                    {'name': 'Skin: Legendary Outfit', 'type': 'skin', 'description': 'Ultra-rare legendary skin'},
                    {'name': 'Pickaxe: Infinity Blade', 'type': 'pickaxe', 'description': 'Infinite power blade'},
                    {'name': 'Glider: UFO', 'type': 'glider', 'description': 'Alien spacecraft glider'},
                ],
                'mythic': [
                    {'name': 'Skin: Mythic Outfit', 'type': 'skin', 'description': 'Godlike mythic skin'},
                    {'name': 'Pickaxe: Reality Rift', 'type': 'pickaxe', 'description': 'Tear through dimensions'},
                    {'name': 'Glider: Cosmic Portal', 'type': 'glider', 'description': 'Travel through cosmic portals'},
                ]
            }
        }
        
        # Rarity color schemes for frames
        self.rarity_colors = {
            'common': {'primary': '#A8A8A8', 'secondary': '#D3D3D3', 'glow': '#F0F0F0'},
            'uncommon': {'primary': '#1EFF00', 'secondary': '#7FFF7F', 'glow': '#9FFF9F'},
            'rare': {'primary': '#0099CC', 'secondary': '#66B2FF', 'glow': '#99CCFF'},
            'epic': {'primary': '#9933FF', 'secondary': '#B866FF', 'glow': '#D199FF'},
            'legendary': {'primary': '#FF6600', 'secondary': '#FF9966', 'glow': '#FFB366'},
            'mythic': {'primary': '#FF0066', 'secondary': '#FF6699', 'glow': '#FF99BB'}
        }
        
    async def generate_prize_image(self, prize_name: str, prize_type: str, description: str, 
                                 rarity: str, background_image_url: str = None) -> bytes:
        """Generate a beautiful prize image with rarity frame and background"""
        try:
            # Create base image
            width, height = 400, 300
            img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
            
            # Add background
            if background_image_url:
                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(background_image_url) as response:
                            if response.status == 200:
                                bg_data = await response.read()
                                bg_img = Image.open(io.BytesIO(bg_data))
                                bg_img = bg_img.resize((width, height), Image.Resampling.LANCZOS)
                                
                                # Apply blur effect
                                bg_img = bg_img.filter(ImageFilter.GaussianBlur(radius=2))
                                
                                # Convert to RGBA if needed
                                if bg_img.mode != 'RGBA':
                                    bg_img = bg_img.convert('RGBA')
                                
                                # Create overlay
                                overlay = Image.new('RGBA', (width, height), (0, 0, 0, 100))
                                bg_img = Image.alpha_composite(bg_img, overlay)
                                
                                img = Image.alpha_composite(img.convert('RGBA'), bg_img)
                except Exception as e:
                    print(f"Error loading background image: {e}")
            
            # If no background or failed to load, use gradient
            if not background_image_url or 'bg_img' not in locals():
                img = self.create_gradient_background(width, height, rarity)
            
            # Add rarity frame
            img = self.add_rarity_frame(img, rarity)
            
            # Add text content
            img = self.add_text_content(img, prize_name, prize_type, description, rarity)
            
            # Add glow effects for higher rarities
            if rarity in ['epic', 'legendary', 'mythic']:
                img = self.add_glow_effects(img, rarity)
            
            # Convert to bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG', optimize=True)
            img_bytes.seek(0)
            return img_bytes.getvalue()
            
        except Exception as e:
            print(f"Error generating prize image: {e}")
            return None
    
    def create_gradient_background(self, width: int, height: int, rarity: str) -> Image.Image:
        """Create a gradient background based on rarity"""
        img = Image.new('RGB', (width, height))
        draw = ImageDraw.Draw(img)
        
        colors = self.rarity_colors[rarity]
        primary = tuple(int(colors['primary'][i:i+2], 16) for i in (1, 3, 5))
        secondary = tuple(int(colors['secondary'][i:i+2], 16) for i in (1, 3, 5))
        
        # Create vertical gradient
        for y in range(height):
            ratio = y / height
            r = int(primary[0] * (1 - ratio) + secondary[0] * ratio)
            g = int(primary[1] * (1 - ratio) + secondary[1] * ratio)
            b = int(primary[2] * (1 - ratio) + secondary[2] * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))
        
        return img.convert('RGBA')
    
    def add_rarity_frame(self, img: Image.Image, rarity: str) -> Image.Image:
        """Add a rarity-specific frame around the image"""
        draw = ImageDraw.Draw(img)
        width, height = img.size
        
        colors = self.rarity_colors[rarity]
        primary_color = tuple(int(colors['primary'][i:i+2], 16) for i in (1, 3, 5))
        glow_color = tuple(int(colors['glow'][i:i+2], 16) for i in (1, 3, 5))
        
        # Multiple frame layers for depth
        frame_thicknesses = [8, 6, 4, 2] if rarity in ['legendary', 'mythic'] else [6, 4, 2]
        
        for i, thickness in enumerate(frame_thicknesses):
            alpha = max(100, 255 - (i * 50))
            frame_color = (*primary_color, alpha)
            
            # Draw frame
            for t in range(thickness):
                draw.rectangle(
                    [(t, t), (width - t - 1, height - t - 1)],
                    outline=frame_color,
                    width=1
                )
        
        return img
    
    def add_text_content(self, img: Image.Image, name: str, prize_type: str, 
                        description: str, rarity: str) -> Image.Image:
        """Add text content to the prize image"""
        draw = ImageDraw.Draw(img)
        width, height = img.size
        
        # Try to load custom font, fallback to default
        try:
            title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
            type_font = ImageFont.truetype("DejaVuSans.ttf", 18)
            desc_font = ImageFont.truetype("DejaVuSans.ttf", 14)
            rarity_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 16)
        except:
            title_font = ImageFont.load_default()
            type_font = ImageFont.load_default()
            desc_font = ImageFont.load_default()
            rarity_font = ImageFont.load_default()
        
        # Colors
        text_color = (255, 255, 255)
        rarity_color = tuple(int(self.rarity_colors[rarity]['primary'][i:i+2], 16) for i in (1, 3, 5))
        
        # Add text with outline for better visibility
        self.draw_text_with_outline(draw, name, (width//2, 50), title_font, text_color, (0, 0, 0))
        self.draw_text_with_outline(draw, prize_type.replace('_', ' ').title(), (width//2, 80), type_font, text_color, (0, 0, 0))
        
        # Word wrap description
        desc_lines = self.wrap_text(description, desc_font, width - 40)
        for i, line in enumerate(desc_lines):
            self.draw_text_with_outline(draw, line, (width//2, 120 + i * 20), desc_font, text_color, (0, 0, 0))
        
        # Rarity badge
        rarity_text = rarity.upper()
        self.draw_text_with_outline(draw, rarity_text, (width//2, height - 30), rarity_font, rarity_color, (0, 0, 0))
        
        return img
    
    def draw_text_with_outline(self, draw: ImageDraw.Draw, text: str, position: tuple, 
                              font: ImageFont.ImageFont, fill_color: tuple, outline_color: tuple):
        """Draw text with outline for better visibility"""
        x, y = position
        
        # Get text size for centering
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Adjust position for centering
        x -= text_width // 2
        y -= text_height // 2
        
        # Draw outline
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx != 0 or dy != 0:
                    draw.text((x + dx, y + dy), text, font=font, fill=outline_color)
        
        # Draw main text
        draw.text((x, y), text, font=font, fill=fill_color)
    
    def wrap_text(self, text: str, font: ImageFont.ImageFont, max_width: int) -> List[str]:
        """Wrap text to fit within specified width"""
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + " " + word if current_line else word
            bbox = font.getbbox(test_line)
            if bbox[2] <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        return lines
    
    def add_glow_effects(self, img: Image.Image, rarity: str) -> Image.Image:
        """Add glow effects for higher rarities"""
        if rarity not in ['epic', 'legendary', 'mythic']:
            return img
        
        # Create glow layer
        glow_img = Image.new('RGBA', img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(glow_img)
        
        colors = self.rarity_colors[rarity]
        glow_color = tuple(int(colors['glow'][i:i+2], 16) for i in (1, 3, 5))
        
        # Add corner glows
        for corner in [(0, 0), (img.size[0], 0), (0, img.size[1]), img.size]:
            for radius in range(20, 0, -2):
                alpha = max(10, 100 - radius * 3)
                color = (*glow_color, alpha)
                draw.ellipse(
                    [corner[0] - radius, corner[1] - radius, 
                     corner[0] + radius, corner[1] + radius],
                    fill=color
                )
        
        # Apply blur to glow
        glow_img = glow_img.filter(ImageFilter.GaussianBlur(radius=3))
        
        # Composite with original image
        return Image.alpha_composite(img, glow_img)
    
    def get_random_prize(self, game: str, rarity: str) -> dict:
        """Get a random prize from the specified game and rarity"""
        if game not in self.prize_templates:
            return None
        if rarity not in self.prize_templates[game]:
            return None
        
        return random.choice(self.prize_templates[game][rarity])
    
    def get_all_games(self) -> List[str]:
        """Get list of all available games"""
        return list(self.prize_templates.keys())
    
    def get_prize_types_for_game(self, game: str) -> List[str]:
        """Get all prize types available for a specific game"""
        if game not in self.prize_templates:
            return []
        
        types = set()
        for rarity_prizes in self.prize_templates[game].values():
            for prize in rarity_prizes:
                types.add(prize['type'])
        
        return sorted(list(types))