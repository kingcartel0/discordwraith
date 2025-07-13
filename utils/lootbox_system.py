import discord
import asyncio
import random
import json
import sqlite3
import io
import base64
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import aiohttp
import os
import math

class LootboxSystem:
    def __init__(self, bot):
        self.bot = bot
        self.db_path = "lootbox_system.db"
        self.init_database()
        
        # Rarity configuration with colors and chances
        self.rarities = {
            'common': {'color': 0x808080, 'chance': 60.0, 'name': 'Common', 'glow': '#808080'},
            'uncommon': {'color': 0x00ff00, 'chance': 25.0, 'name': 'Uncommon', 'glow': '#00ff00'},
            'rare': {'color': 0x0099ff, 'chance': 10.0, 'name': 'Rare', 'glow': '#0099ff'},
            'epic': {'color': 0x9933ff, 'chance': 4.0, 'name': 'Epic', 'glow': '#9933ff'},
            'legendary': {'color': 0xff9900, 'chance': 0.9, 'name': 'Legendary', 'glow': '#ff9900'},
            'mythic': {'color': 0xff0066, 'chance': 0.1, 'name': 'Mythic', 'glow': '#ff0066'}
        }
        
        # Advanced animation settings
        self.spin_duration = 4.0  # seconds
        self.spin_frames = 20
        self.reel_width = 800
        self.reel_height = 200
        self.item_width = 120
        self.item_spacing = 20
        
        # Advanced features
        self.streak_tracking = {}  # Track win/loss streaks for dynamic odds
        self.heat_system = {}  # Track "hot" and "cold" lootboxes
        self.user_luck_modifiers = {}  # Dynamic luck system
        self.rarity_multipliers = {
            'common': 1.0,
            'uncommon': 1.2,
            'rare': 1.5,
            'epic': 2.0,
            'legendary': 3.0,
            'mythic': 5.0
        }
        
        # Advanced visual effects
        self.particle_effects = True
        self.dynamic_lighting = True
        self.holographic_effects = True
        self.sound_simulation = True
        
        # Import advanced effects system
        from .lootbox_advanced import AdvancedLootboxEffects
        self.advanced_effects = AdvancedLootboxEffects(self)
        
        # Import quantum effects system
        from .lootbox_quantum import QuantumLootboxSystem
        self.quantum_effects = QuantumLootboxSystem(self)
        
        # Import neural AI system
        from .lootbox_neural import NeuralLootboxAI
        self.neural_ai = NeuralLootboxAI(self)
        
    def init_database(self):
        """Initialize the lootbox system database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Lootbox configurations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lootbox_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                cost_currency TEXT DEFAULT 'fake_btc',
                cost_amount REAL DEFAULT 0.001,
                max_daily_opens INTEGER DEFAULT 10,
                enabled BOOLEAN DEFAULT 1,
                custom_image_url TEXT,
                animation_style TEXT DEFAULT 'horizontal_spin',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by INTEGER NOT NULL,
                UNIQUE(guild_id, name)
            )
        ''')
        
        # Lootbox prizes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lootbox_prizes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lootbox_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                rarity TEXT NOT NULL,
                prize_type TEXT NOT NULL,  -- 'currency', 'role', 'item', 'nothing'
                prize_value TEXT,  -- JSON data for the prize
                custom_image_url TEXT,
                weight REAL DEFAULT 1.0,
                enabled BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id)
            )
        ''')
        
        # User lootbox history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lootbox_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                lootbox_id INTEGER NOT NULL,
                prize_id INTEGER,
                opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                cost_paid REAL,
                result_data TEXT,  -- JSON data about what they won
                FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id),
                FOREIGN KEY (prize_id) REFERENCES lootbox_prizes (id)
            )
        ''')
        
        # Daily limits tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lootbox_daily_limits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                lootbox_id INTEGER NOT NULL,
                opens_today INTEGER DEFAULT 0,
                last_reset_date DATE DEFAULT CURRENT_DATE,
                UNIQUE(user_id, guild_id, lootbox_id),
                FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id)
            )
        ''')
        
        conn.commit()
        conn.close()
        
    async def create_lootbox(self, guild_id: int, name: str, description: str, creator_id: int, 
                           cost_currency: str = 'fake_btc', cost_amount: float = 0.001,
                           max_daily_opens: int = 10, custom_image_url: str = None) -> int:
        """Create a new lootbox configuration"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO lootbox_configs 
                (guild_id, name, description, cost_currency, cost_amount, max_daily_opens, 
                 custom_image_url, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (guild_id, name, description, cost_currency, cost_amount, max_daily_opens, 
                  custom_image_url, creator_id))
            
            lootbox_id = cursor.lastrowid
            conn.commit()
            return lootbox_id
            
        except sqlite3.IntegrityError:
            raise ValueError(f"Lootbox '{name}' already exists in this server")
        finally:
            conn.close()
            
    async def add_prize(self, lootbox_id: int, name: str, description: str, rarity: str,
                       prize_type: str, prize_value: dict, custom_image_url: str = None,
                       weight: float = 1.0) -> int:
        """Add a prize to a lootbox"""
        if rarity not in self.rarities:
            raise ValueError(f"Invalid rarity: {rarity}")
            
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO lootbox_prizes 
            (lootbox_id, name, description, rarity, prize_type, prize_value, 
             custom_image_url, weight)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (lootbox_id, name, description, rarity, prize_type, 
              json.dumps(prize_value), custom_image_url, weight))
        
        prize_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return prize_id
        
    async def get_lootbox_config(self, guild_id: int, name: str) -> Optional[dict]:
        """Get lootbox configuration with case-insensitive search"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM lootbox_configs 
            WHERE guild_id = ? AND LOWER(name) = LOWER(?) AND enabled = 1
        ''', (guild_id, name))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, result))
        return None
        
    async def get_lootbox_prizes(self, lootbox_id: int) -> List[dict]:
        """Get all prizes for a lootbox"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM lootbox_prizes 
            WHERE lootbox_id = ? AND enabled = 1
            ORDER BY rarity, weight DESC
        ''', (lootbox_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        prizes = []
        for result in results:
            columns = [desc[0] for desc in cursor.description]
            prize = dict(zip(columns, result))
            prize['prize_value'] = json.loads(prize['prize_value'])
            prizes.append(prize)
            
        return prizes
        
    async def check_daily_limit(self, user_id: int, guild_id: int, lootbox_id: int) -> Tuple[int, int]:
        """Check user's daily opens for a lootbox. Returns (opens_today, max_opens)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get max opens from lootbox config
        cursor.execute('SELECT max_daily_opens FROM lootbox_configs WHERE id = ?', (lootbox_id,))
        max_opens = cursor.fetchone()[0]
        
        # Check/update daily limit
        cursor.execute('''
            INSERT OR REPLACE INTO lootbox_daily_limits 
            (user_id, guild_id, lootbox_id, opens_today, last_reset_date)
            VALUES (?, ?, ?, 
                CASE 
                    WHEN (SELECT last_reset_date FROM lootbox_daily_limits 
                          WHERE user_id = ? AND guild_id = ? AND lootbox_id = ?) = DATE('now')
                    THEN (SELECT opens_today FROM lootbox_daily_limits 
                          WHERE user_id = ? AND guild_id = ? AND lootbox_id = ?)
                    ELSE 0
                END,
                DATE('now'))
        ''', (user_id, guild_id, lootbox_id, user_id, guild_id, lootbox_id, 
              user_id, guild_id, lootbox_id))
        
        cursor.execute('''
            SELECT opens_today FROM lootbox_daily_limits 
            WHERE user_id = ? AND guild_id = ? AND lootbox_id = ?
        ''', (user_id, guild_id, lootbox_id))
        
        opens_today = cursor.fetchone()[0]
        
        conn.commit()
        conn.close()
        
        return opens_today, max_opens
        
    async def select_prize(self, lootbox_id: int, user_id: int = None, guild_id: int = None) -> Optional[dict]:
        """Select a prize using advanced dynamic odds and streak tracking"""
        prizes = await self.get_lootbox_prizes(lootbox_id)
        
        if not prizes:
            return None
        
        # Apply advanced dynamic odds if user provided
        if user_id:
            base_rarity_chances = {prize['rarity']: self.rarities[prize['rarity']]['chance'] for prize in prizes}
            modified_chances = self.advanced_effects.calculate_dynamic_odds(user_id, guild_id, base_rarity_chances)
            
            # Apply modified rarity chances
            weighted_prizes = []
            for prize in prizes:
                modified_rarity_chance = modified_chances.get(prize['rarity'], self.rarities[prize['rarity']]['chance'])
                final_weight = modified_rarity_chance * prize['weight']
                weighted_prizes.append((prize, final_weight))
        else:
            # Standard selection without dynamic odds
            weighted_prizes = []
            for prize in prizes:
                rarity_chance = self.rarities[prize['rarity']]['chance']
                final_weight = rarity_chance * prize['weight']
                weighted_prizes.append((prize, final_weight))
            
        # Select prize using weighted random
        total_weight = sum(weight for _, weight in weighted_prizes)
        if total_weight == 0:
            return None
            
        rand_val = random.uniform(0, total_weight)
        current_weight = 0
        selected_prize = None
        
        for prize, weight in weighted_prizes:
            current_weight += weight
            if rand_val <= current_weight:
                selected_prize = prize
                break
        
        # Update streak tracking if user provided
        if user_id and selected_prize:
            is_rare = selected_prize['rarity'] in ['rare', 'epic', 'legendary', 'mythic']
            self.advanced_effects.update_user_streak(user_id, is_rare)
                
        # Fallback to last prize
        return selected_prize if selected_prize else (weighted_prizes[-1][0] if weighted_prizes else None)
        
    async def generate_spinning_animation(self, guild_id: int, lootbox_config: dict, 
                                        final_prize: dict, prizes: List[dict]) -> List[bytes]:
        """Generate high-quality frames for the spinning lootbox animation"""
        frames = []
        
        # Create a pool of items for the reel (including duplicates for smooth animation)
        reel_items = []
        for _ in range(100):  # More items for smoother animation
            if random.random() < 0.15:  # 15% chance to show the final prize
                reel_items.append(final_prize)
            else:
                reel_items.append(random.choice(prizes))
                
        # Ensure final prize is at the winning position
        winning_position = 50  # Middle of the reel
        reel_items[winning_position] = final_prize
        
        # Generate more animation frames for smoother motion
        frame_count = 45  # Increased frame count for smoother animation
        
        # Pre-calculate the final position where the winning prize should be centered
        final_offset = (winning_position * (self.item_width + self.item_spacing)) - (self.reel_width // 2)
        
        for frame in range(frame_count):
            # Calculate spin speed with sophisticated easing
            progress = frame / frame_count
            
            # Three-phase animation with smooth transitions
            if progress < 0.2:
                # Fast spinning phase
                speed = 1.5
                eased_progress = progress / 0.2
            elif progress < 0.6:
                # Medium spinning phase
                speed = 1.0 - (progress - 0.2) * 0.5  # Gradually slow down
                eased_progress = 0.2 + (progress - 0.2) * 0.6
            else:
                # Slow down and precisely land on winning position
                slow_progress = (progress - 0.6) / 0.4
                # Cubic ease-out for smooth deceleration
                speed = 0.7 * (1 - slow_progress ** 3)
                eased_progress = 0.8 + slow_progress * 0.2
            
            # Calculate offset position
            if progress < 0.75:
                # Normal spinning motion
                base_offset = frame * 25 * speed
                offset = base_offset % (len(reel_items) * (self.item_width + self.item_spacing))
            else:
                # Final phase - ease to exact winning position
                ease_progress = (progress - 0.75) / 0.25
                # Smooth ease-out curve
                ease_curve = 1 - (1 - ease_progress) ** 3
                
                # Calculate current position
                current_base = frame * 25 * speed
                current_offset = current_base % (len(reel_items) * (self.item_width + self.item_spacing))
                
                # Interpolate to final position
                offset = current_offset + (final_offset - current_offset) * ease_curve
                
            frame_image = await self.create_reel_frame(reel_items, offset, progress)
            frames.append(frame_image)
            
        return frames
        
    async def create_reel_frame(self, items: List[dict], offset: float, progress: float) -> bytes:
        """Create a single frame of the spinning reel"""
        # Create image
        img = Image.new('RGBA', (self.reel_width, self.reel_height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # Draw background with gradient
        gradient = Image.new('RGBA', (self.reel_width, self.reel_height), (20, 20, 30, 255))
        for y in range(self.reel_height):
            alpha = int(255 * (1 - y / self.reel_height) * 0.3)
            gradient.paste((40, 40, 60, alpha), (0, y, self.reel_width, y + 1))
        img.paste(gradient, (0, 0))
        
        # Draw selection indicator (center line) - more visible when stopped
        center_x = self.reel_width // 2
        if progress > 0.8:  # Make indicator more prominent when animation is ending
            # Draw winning selection box
            selection_width = self.item_width + 10
            selection_height = self.reel_height - 40
            selection_x = center_x - selection_width // 2
            selection_y = 20
            
            # Draw selection box outline
            draw.rectangle([(selection_x, selection_y), (selection_x + selection_width, selection_y + selection_height)], 
                          outline=(255, 215, 0, 200), width=4)  # Gold outline
            
            # Draw center line
            draw.line([(center_x, 0), (center_x, self.reel_height)], fill=(255, 215, 0, 180), width=2)
        else:
            # Normal center line during spinning
            draw.line([(center_x, 0), (center_x, self.reel_height)], fill=(255, 255, 255, 80), width=2)
        
        # Draw items
        for i, item in enumerate(items):
            item_x = i * (self.item_width + self.item_spacing) - offset
            
            # Skip items that are off-screen
            if item_x < -self.item_width or item_x > self.reel_width:
                continue
                
            await self.draw_item(draw, item, item_x, progress)
        
        # Add very subtle motion blur only during fast spinning (reduced blur)
        if progress < 0.2:  # Only blur during very fast phase
            blur_strength = max(0.3, (1 - progress * 5) * 0.5)  # Much less blur
            img = img.filter(ImageFilter.GaussianBlur(radius=blur_strength))
        
        # Convert to bytes
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        return buffer.getvalue()
        
    async def draw_item(self, draw, item: dict, x: float, progress: float):
        """Draw a single item on the reel with enhanced visuals"""
        # Get rarity info
        rarity = self.rarities.get(item['rarity'], self.rarities['common'])
        
        # Item background
        item_rect = (x, 20, x + self.item_width, self.reel_height - 20)
        
        # Draw item background with rarity color gradient
        draw.rounded_rectangle(item_rect, radius=10, fill=(*self.hex_to_rgb(rarity['glow']), 80))
        draw.rounded_rectangle(item_rect, radius=10, outline=(*self.hex_to_rgb(rarity['glow']), 255), width=2)
        
        # Draw item image if available
        image_area_height = 40
        image_y = 30
        
        if item.get('custom_image_url'):
            try:
                # Load and resize image
                import requests
                response = requests.get(item['custom_image_url'], timeout=5)
                if response.status_code == 200:
                    item_image = Image.open(io.BytesIO(response.content))
                    # Resize to fit in the card
                    item_image = item_image.resize((self.item_width - 20, image_area_height), Image.Resampling.LANCZOS)
                    
                    # Create a mask for the image to match rarity colors
                    if item_image.mode == 'RGBA':
                        # Apply rarity color tint
                        tint_overlay = Image.new('RGBA', item_image.size, (*self.hex_to_rgb(rarity['glow']), 60))
                        item_image = Image.alpha_composite(item_image, tint_overlay)
                    
                    # Paste image onto the card
                    img_x = int(x + 10)
                    img_y = int(image_y)
                    draw._image.paste(item_image, (img_x, img_y), item_image if item_image.mode == 'RGBA' else None)
            except Exception as e:
                print(f"Error loading custom image: {e}")
                # Fall back to default icon
                await self.draw_default_item_icon(draw, item, x, image_y, rarity)
        else:
            # Draw default item icon based on prize type
            await self.draw_default_item_icon(draw, item, x, image_y, rarity)
        
        # Draw item name (positioned below image)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
        except:
            font = ImageFont.load_default()
            
        text = item['name'][:12]  # Truncate long names
        text_bbox = draw.textbbox((0, 0), text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        
        text_x = x + (self.item_width - text_width) // 2
        text_y = image_y + image_area_height + 5  # Position below image
        
        # Draw text with outline
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx != 0 or dy != 0:
                    draw.text((text_x + dx, text_y + dy), text, fill=(0, 0, 0, 255), font=font)
        draw.text((text_x, text_y), text, fill=(255, 255, 255, 255), font=font)
        
        # Draw rarity indicator at the bottom
        rarity_text = rarity['name']
        try:
            rarity_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 10)
        except:
            rarity_font = ImageFont.load_default()
            
        rarity_bbox = draw.textbbox((0, 0), rarity_text, font=rarity_font)
        rarity_width = rarity_bbox[2] - rarity_bbox[0]
        rarity_x = x + (self.item_width - rarity_width) // 2
        rarity_y = self.reel_height - 25
        
        draw.text((rarity_x, rarity_y), rarity_text, fill=(*self.hex_to_rgb(rarity['glow']), 255), font=rarity_font)
        
    async def draw_default_item_icon(self, draw, item: dict, x: float, y: float, rarity: dict):
        """Draw default icons based on prize type"""
        icon_size = 30
        icon_x = x + (self.item_width - icon_size) // 2
        icon_y = y + 5
        
        # Draw icon background
        draw.ellipse([(icon_x, icon_y), (icon_x + icon_size, icon_y + icon_size)], 
                    fill=(*self.hex_to_rgb(rarity['glow']), 120))
        
        # Draw icon based on prize type
        if item['prize_type'] == 'currency':
            # Draw coin icon
            draw.ellipse([(icon_x + 5, icon_y + 5), (icon_x + icon_size - 5, icon_y + icon_size - 5)], 
                        fill=(255, 215, 0, 255))
            draw.text((icon_x + 8, icon_y + 8), "₿", fill=(0, 0, 0, 255))
        elif item['prize_type'] == 'role':
            # Draw crown icon
            crown_points = [
                (icon_x + 10, icon_y + 20),
                (icon_x + 15, icon_y + 10),
                (icon_x + 20, icon_y + 15),
                (icon_x + 25, icon_y + 8),
                (icon_x + 30, icon_y + 20),
                (icon_x + 28, icon_y + 25),
                (icon_x + 12, icon_y + 25)
            ]
            draw.polygon(crown_points, fill=(255, 215, 0, 255))
        elif item['prize_type'] == 'item':
            # Draw gift box icon
            draw.rectangle([(icon_x + 5, icon_y + 10), (icon_x + icon_size - 5, icon_y + icon_size - 5)], 
                          fill=(139, 69, 19, 255))
            draw.rectangle([(icon_x + 12, icon_y + 5), (icon_x + 18, icon_y + icon_size - 5)], 
                          fill=(255, 0, 0, 255))
        else:
            # Default star icon
            star_points = [
                (icon_x + 15, icon_y + 5),
                (icon_x + 18, icon_y + 12),
                (icon_x + 25, icon_y + 12),
                (icon_x + 20, icon_y + 17),
                (icon_x + 22, icon_y + 24),
                (icon_x + 15, icon_y + 20),
                (icon_x + 8, icon_y + 24),
                (icon_x + 10, icon_y + 17),
                (icon_x + 5, icon_y + 12),
                (icon_x + 12, icon_y + 12)
            ]
            draw.polygon(star_points, fill=(*self.hex_to_rgb(rarity['glow']), 255))
        
    def hex_to_rgb(self, hex_color: str) -> tuple:
        """Convert hex color to RGB tuple"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
    async def create_animated_gif(self, frames: List[bytes]) -> bytes:
        """Create high-quality animated GIF from frames"""
        if not frames:
            return None
            
        # Convert frames to PIL images with better quality
        pil_frames = []
        for frame_bytes in frames:
            frame_img = Image.open(io.BytesIO(frame_bytes))
            # Convert to RGB with better color handling
            if frame_img.mode == 'RGBA':
                # Create white background for better color rendering
                bg = Image.new('RGB', frame_img.size, (20, 20, 20))
                bg.paste(frame_img, mask=frame_img.split()[-1])
                frame_img = bg
            pil_frames.append(frame_img)
        
        # Create high-quality animated GIF with variable frame duration
        output = io.BytesIO()
        if pil_frames:
            # Variable frame durations for better animation feel
            durations = []
            for i in range(len(pil_frames)):
                progress = i / len(pil_frames)
                if progress < 0.6:
                    durations.append(100)  # Fast spinning
                elif progress < 0.8:
                    durations.append(120)  # Medium speed
                else:
                    durations.append(200)  # Slow down at end
            
            pil_frames[0].save(
                output,
                format='GIF',
                save_all=True,
                append_images=pil_frames[1:],
                duration=durations,  # Variable frame timing
                loop=0,
                optimize=True,
                quality=90
            )
        
        output.seek(0)
        return output.getvalue()
        
    async def open_lootbox(self, user_id: int, guild_id: int, lootbox_id: int) -> dict:
        """Open a lootbox and return the result with animation"""
        # Get lootbox config
        lootbox_config = await self.get_lootbox_config_by_id(lootbox_id)
        if not lootbox_config:
            raise ValueError("Lootbox not found")
            
        # Check daily limit
        opens_today, max_opens = await self.check_daily_limit(user_id, guild_id, lootbox_id)
        if opens_today >= max_opens:
            raise ValueError(f"Daily limit reached ({opens_today}/{max_opens})")
        
        # Get user's balance
        from utils.fake_currency_system import FakeCurrencySystem
        fake_currency = FakeCurrencySystem()
        
        wallet = fake_currency.get_fake_wallet(user_id, guild_id)
        cost = lootbox_config['cost_amount']
        
        # Check balance for the specific currency
        cost_currency = lootbox_config['cost_currency']
        if cost_currency == 'fake_btc':
            user_balance = wallet.get('fake_btc', 0)
        elif cost_currency == 'fake_eth':
            user_balance = wallet.get('fake_eth', 0)
        elif cost_currency == 'cartel_dollars':
            user_balance = wallet.get('fake_btc', 0) + wallet.get('fake_eth', 0)  # Combined balance
        else:
            user_balance = wallet.get('fake_btc', 0)  # Default to fake_btc
        
        # Check balance
        if user_balance < cost:
            raise ValueError(f"Insufficient balance! Need {cost:.8f} {cost_currency}, have {user_balance:.8f}")
        
        # Deduct cost from the appropriate currency
        if cost_currency in ['fake_btc', 'fake_eth']:
            fake_currency.subtract_balance(user_id, guild_id, cost_currency, cost)
        elif cost_currency == 'cartel_dollars':
            # For CARTEL Dollars, deduct from fake_btc first, then fake_eth if needed
            fake_btc_balance = wallet.get('fake_btc', 0)
            if fake_btc_balance >= cost:
                fake_currency.subtract_balance(user_id, guild_id, 'fake_btc', cost)
            else:
                # Use all fake_btc, then remaining from fake_eth
                if fake_btc_balance > 0:
                    fake_currency.subtract_balance(user_id, guild_id, 'fake_btc', fake_btc_balance)
                    remaining_cost = cost - fake_btc_balance
                    fake_currency.subtract_balance(user_id, guild_id, 'fake_eth', remaining_cost)
                else:
                    fake_currency.subtract_balance(user_id, guild_id, 'fake_eth', cost)
        else:
            fake_currency.subtract_balance(user_id, guild_id, 'fake_btc', cost)  # Default fallback
        
        # Select prize
        prizes = await self.get_lootbox_prizes(lootbox_id)
        if not prizes:
            raise ValueError("No prizes available in this lootbox")
            
        selected_prize = await self.select_prize(lootbox_id)
        if not selected_prize:
            raise ValueError("Failed to select prize")
        
        print(f"DEBUG: Selected prize: {selected_prize}")
        
        # Generate animation
        animation_frames = await self.generate_spinning_animation(guild_id, lootbox_config, selected_prize, prizes)
        animation_gif = await self.create_animated_gif(animation_frames)
        
        # Record opening
        await self.record_opening(user_id, guild_id, lootbox_id, selected_prize['id'], cost, {
            'prize': selected_prize,
            'lootbox_name': lootbox_config['name'],
            'animation_style': lootbox_config.get('animation_style', 'spinning'),
            'currency': lootbox_config['cost_currency']
        })
        
        # Award prize
        await self.award_prize(user_id, guild_id, selected_prize)
        
        # Update daily limit
        await self.increment_daily_opens(user_id, guild_id, lootbox_id)
        
        result = {
            'lootbox_name': lootbox_config['name'],
            'prize': selected_prize,
            'animation_gif': animation_gif,
            'cost_paid': cost,
            'currency': lootbox_config['cost_currency'],
            'remaining_opens': max_opens - opens_today - 1
        }
        
        print(f"DEBUG: Final result: {result}")
        return result
        
    async def get_lootbox_config_by_id(self, lootbox_id: int) -> dict:
        """Get lootbox configuration by ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM lootbox_configs WHERE id = ?', (lootbox_id,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, result))
        return None
        

        
    async def award_prize(self, user_id: int, guild_id: int, prize: dict):
        """Award the selected prize to the user"""
        if prize['prize_type'] == 'currency':
            from utils.fake_currency_system import FakeCurrencySystem
            fake_currency = FakeCurrencySystem()
            
            prize_data = prize['prize_value']
            currency_type = prize_data.get('currency', 'fake_btc')
            amount = float(prize_data.get('amount', 0))
            
            if amount > 0:
                fake_currency.add_balance(user_id, guild_id, currency_type, amount)
                
        elif prize['prize_type'] == 'role':
            # Role prizes would be handled by the bot's role management
            pass
            
        elif prize['prize_type'] == 'item':
            # Item prizes would be stored in user inventory
            pass
            
        # 'nothing' type prizes don't award anything
        
    async def increment_daily_opens(self, user_id: int, guild_id: int, lootbox_id: int):
        """Increment user's daily opens count"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE lootbox_daily_limits 
            SET opens_today = opens_today + 1
            WHERE user_id = ? AND guild_id = ? AND lootbox_id = ?
        ''', (user_id, guild_id, lootbox_id))
        
        conn.commit()
        conn.close()
        
    def hex_to_rgb(self, hex_color: str) -> tuple:
        """Convert hex color to RGB tuple"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
    async def create_result_embed(self, user: discord.Member, lootbox_config: dict, 
                                 prize: dict, cost_paid: float) -> discord.Embed:
        """Create the result embed showing what the user won"""
        rarity_info = self.rarities[prize['rarity']]
        
        embed = discord.Embed(
            title=f"🎁 Lootbox Opened: {lootbox_config['name']}",
            description=f"**{user.mention}** opened a lootbox and received:",
            color=rarity_info['color']
        )
        
        # Prize information
        embed.add_field(
            name=f"🏆 {prize['name']} ({rarity_info['name']})",
            value=prize['description'] or "No description",
            inline=False
        )
        
        # Cost information
        embed.add_field(
            name="💰 Cost Paid",
            value=f"{cost_paid:.8f} {lootbox_config['cost_currency'].upper()}",
            inline=True
        )
        
        # Rarity information
        embed.add_field(
            name="✨ Rarity",
            value=f"{rarity_info['name']} ({rarity_info['chance']:.1f}%)",
            inline=True
        )
        
        # Prize value
        prize_value = json.loads(prize['prize_value']) if isinstance(prize['prize_value'], str) else prize['prize_value']
        if prize['prize_type'] == 'currency':
            embed.add_field(
                name="💎 Prize Value",
                value=f"{prize_value['amount']:.8f} {prize_value['currency'].upper()}",
                inline=True
            )
        elif prize['prize_type'] == 'role':
            embed.add_field(
                name="🎭 Role Reward",
                value=f"<@&{prize_value['role_id']}>",
                inline=True
            )
        elif prize['prize_type'] == 'item':
            embed.add_field(
                name="🎁 Item Reward",
                value=prize_value.get('description', 'Special item'),
                inline=True
            )
        elif prize['prize_type'] == 'nothing':
            embed.add_field(
                name="😔 Better Luck Next Time",
                value="No prize this time, but keep trying!",
                inline=True
            )
            
        # Custom image
        if prize.get('custom_image_url'):
            embed.set_thumbnail(url=prize['custom_image_url'])
        elif lootbox_config.get('custom_image_url'):
            embed.set_thumbnail(url=lootbox_config['custom_image_url'])
            
        embed.set_footer(text=f"Opened at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return embed
        
    async def record_opening(self, user_id: int, guild_id: int, lootbox_id: int, 
                           prize_id: int, cost_paid: float, result_data: dict):
        """Record a lootbox opening in the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Record the opening
        cursor.execute('''
            INSERT INTO lootbox_history 
            (user_id, guild_id, lootbox_id, prize_id, cost_paid, result_data)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, guild_id, lootbox_id, prize_id, cost_paid, json.dumps(result_data)))
        
        # Update daily limit
        cursor.execute('''
            UPDATE lootbox_daily_limits 
            SET opens_today = opens_today + 1
            WHERE user_id = ? AND guild_id = ? AND lootbox_id = ?
        ''', (user_id, guild_id, lootbox_id))
        
        conn.commit()
        conn.close()
        
    async def get_user_history(self, user_id: int, guild_id: int, limit: int = 10) -> List[dict]:
        """Get user's lootbox opening history"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT h.*, l.name as lootbox_name, p.name as prize_name, p.rarity
            FROM lootbox_history h
            JOIN lootbox_configs l ON h.lootbox_id = l.id
            LEFT JOIN lootbox_prizes p ON h.prize_id = p.id
            WHERE h.user_id = ? AND h.guild_id = ?
            ORDER BY h.opened_at DESC
            LIMIT ?
        ''', (user_id, guild_id, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        history = []
        for result in results:
            columns = [desc[0] for desc in cursor.description]
            entry = dict(zip(columns, result))
            if entry['result_data']:
                entry['result_data'] = json.loads(entry['result_data'])
            history.append(entry)
            
        return history
        
    async def get_guild_lootboxes(self, guild_id: int) -> List[dict]:
        """Get all lootboxes configured for a guild"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT l.*, COUNT(p.id) as prize_count
            FROM lootbox_configs l
            LEFT JOIN lootbox_prizes p ON l.id = p.lootbox_id AND p.enabled = 1
            WHERE l.guild_id = ? AND l.enabled = 1
            GROUP BY l.id
            ORDER BY l.name
        ''', (guild_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        lootboxes = []
        for result in results:
            columns = [desc[0] for desc in cursor.description]
            lootbox = dict(zip(columns, result))
            lootboxes.append(lootbox)
            
        return lootboxes