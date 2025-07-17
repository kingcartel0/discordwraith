# Modified code to add support for custom lootbox frame overlay with spinning animation in designated area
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
from .currency_config import CurrencyConfig
from .comprehensive_ai_artwork import ComprehensiveAIArtwork
try:
    from .pilmoji_integration import PilmojiIntegration
    PILMOJI_AVAILABLE = True
except ImportError:
    PILMOJI_AVAILABLE = False
    PilmojiIntegration = None

class LootboxSystem:
    def __init__(self, bot):
        self.bot = bot
        self.ai_artwork = ComprehensiveAIArtwork()

        # Initialize Pilmoji for emoji support (fallback available)
        if PILMOJI_AVAILABLE:
            self.pilmoji = PilmojiIntegration()
        else:
            self.pilmoji = None
        self.db_path = "lootbox_system.db"
        self.currency_config = CurrencyConfig()

        # Initialize 60-second aggressive cache cleaning system
        self.cache_clean_task = None
        self.ai_artwork_cache = {}
        self.animation_cache = {}
        self.last_cache_clean = datetime.now()
        self.cache_clean_interval = 60  # 60 seconds as requested

        # Rarity configuration with colors and chances (Generous odds for exciting gameplay)
        self.rarities = {
            'common': {'color': 0x808080, 'chance': 40.0, 'name': 'Common', 'glow': '#808080'},
            'uncommon': {'color': 0x00ff00, 'chance': 30.0, 'name': 'Uncommon', 'glow': '#00ff00'},
            'rare': {'color': 0x0099ff, 'chance': 18.0, 'name': 'Rare', 'glow': '#0099ff'},
            'epic': {'color': 0x9933ff, 'chance': 7.0, 'name': 'Epic', 'glow': '#9933ff'},
            'legendary': {'color': 0xff9900, 'chance': 4.0, 'name': 'Legendary', 'glow': '#ff9900'},
            'mythic': {'color': 0xff0066, 'chance': 1.0, 'name': 'Mythic', 'glow': '#ff0066'}
        }

        # High-quality animation settings for crisp visuals and smooth animation
        self.spin_duration = 7.0  # 7 seconds for perfect timing
        self.spin_frames = 80  # Higher frame count for ultra-smooth animation
        self.reel_width = 1000  # Increased width for better quality
        self.reel_height = 250   # Increased height for better quality
        self.item_width = 140    # Larger item width for better artwork display
        self.item_spacing = 15   # More spacing for cleaner look
        self.item_height = self.reel_height - 50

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

        # Initialize advanced effects system (optional)
        self.advanced_effects = None
        self.quantum_effects = None
        self.neural_ai = None

        try:
            # Import advanced effects system
            from .lootbox_advanced import AdvancedLootboxEffects
            self.advanced_effects = AdvancedLootboxEffects(self)
        except ImportError:
            pass

        self.init_database()

        # Start aggressive cache cleaning task
        self.start_cache_cleaning()

    def get_currency_display_name(self, currency_code: str = None) -> str:
        """Get display name for currency code"""
        # Always return THE currency name regardless of code
        return self.currency_config.get_currency_name()

    def get_primary_currency_code(self) -> str:
        """Get THE currency database code"""
        return 'currency'

    def get_secondary_currency_code(self) -> str:
        """Get THE currency database code"""
        return 'currency'

    def start_cache_cleaning(self):
        """Start the aggressive 60-second cache cleaning task"""
        if self.cache_clean_task is None:
            self.cache_clean_task = asyncio.create_task(self.cache_clean_loop())

    async def cache_clean_loop(self):
        """Aggressive cache cleaning loop that runs every 60 seconds"""
        while True:
            try:
                await asyncio.sleep(self.cache_clean_interval)
                await self.force_cache_clean()
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Cache cleaning error: {e}")
                await asyncio.sleep(5)  # Brief pause before retrying

    async def force_cache_clean(self):
        """Force immediate cache cleaning for performance"""
        try:
            # Clear AI artwork cache
            self.ai_artwork_cache.clear()

            # Clear animation cache
            self.animation_cache.clear()

            # Clear comprehensive AI artwork cache
            if hasattr(self.ai_artwork, 'artwork_cache'):
                self.ai_artwork.artwork_cache.clear()

            # Clear Pilmoji cache
            if hasattr(self.pilmoji, 'emoji_cache'):
                self.pilmoji.emoji_cache.clear()

            # Update last clean time
            self.last_cache_clean = datetime.now()

            print(f"DEBUG: Aggressive cache cleaning completed at {self.last_cache_clean}")

        except Exception as e:
            print(f"Error during cache cleaning: {e}")

    def ease_out_quart(self, t: float) -> float:
        """Enhanced easing function for smoother animation"""
        return 1 - (1 - t) ** 4

    def init_database(self):
        """Initialize the lootbox system database"""
        import psycopg2

        # Use PostgreSQL with proper error handling
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("DATABASE_URL not set, lootbox system will use fallback")
            return

        try:
            conn = psycopg2.connect(database_url)
        except Exception as e:
            print(f"Database connection error: {e}")
            return
        cursor = conn.cursor()

        # Lootbox configurations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lootbox_configs (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                cost_currency TEXT DEFAULT 'currency',
                cost_amount REAL DEFAULT 0.001,
                max_daily_opens INTEGER DEFAULT 10,
                enabled BOOLEAN DEFAULT TRUE,
                custom_image_url TEXT,
                animation_style TEXT DEFAULT 'horizontal_spin',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by BIGINT NOT NULL,
                UNIQUE(guild_id, name)
            )
        ''')

        # Lootbox prizes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lootbox_prizes (
                id SERIAL PRIMARY KEY,
                lootbox_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                rarity TEXT NOT NULL,
                prize_type TEXT NOT NULL,  -- 'currency', 'role', 'item', 'nothing'
                prize_value TEXT,  -- JSON data for the prize
                custom_image_url TEXT,
                artwork_path TEXT,
                weight REAL DEFAULT 1.0,
                enabled BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id)
            )
        ''')

        # User lootbox history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lootbox_history (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                guild_id BIGINT NOT NULL,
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
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                guild_id BIGINT NOT NULL,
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
                           cost_currency: str = None, cost_amount: float = 0.001,
                           max_daily_opens: int = 10, custom_image_url: str = None) -> int:
        """Create a new lootbox configuration"""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT INTO lootbox_configs 
                (guild_id, name, description, cost_currency, cost_amount, max_daily_opens, 
                 custom_image_url, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
            ''', (guild_id, name, description, cost_currency, cost_amount, max_daily_opens, 
                  custom_image_url, creator_id))

            lootbox_id = cursor.fetchone()[0]
            conn.commit()
            return lootbox_id

        except psycopg2.IntegrityError:
            raise ValueError(f"Lootbox '{name}' already exists in this server")
        finally:
            conn.close()

    async def add_prize(self, lootbox_id: int, name: str, description: str, rarity: str,
                       prize_type: str, prize_value: dict, custom_image_url: str = None,
                       weight: float = 1.0) -> int:
        """Add a prize to a lootbox"""
        if rarity not in self.rarities:
            raise ValueError(f"Invalid rarity: {rarity}")

        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO lootbox_prizes 
            (lootbox_id, name, description, rarity, prize_type, prize_value, 
             custom_image_url, weight)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
        ''', (lootbox_id, name, description, rarity, prize_type, 
              json.dumps(prize_value), custom_image_url, weight))

        prize_id = cursor.fetchone()[0]
        conn.commit()
        conn.close()

        return prize_id

    async def get_lootbox_config(self, guild_id: int, name: str) -> Optional[dict]:
        """Get lootbox configuration with case-insensitive search"""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        # Strip whitespace and ensure case-insensitive matching
        name = name.strip()
        cursor.execute('''
            SELECT * FROM lootbox_configs 
            WHERE guild_id = %s AND LOWER(TRIM(name)) = LOWER(%s) AND enabled = TRUE
        ''', (guild_id, name))

        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                'id': row[0],
                'guild_id': row[1],
                'name': row[2],
                'description': row[3],
                'cost_currency': row[4],
                'cost_amount': row[5],
                'max_daily_opens': row[6],
                'enabled': row[7],
                'custom_image_url': row[8],
                'animation_style': row[9],
                'created_at': row[10].isoformat() if row[10] else None,
                'created_by': row[11]
            }
        return None

    async def get_guild_lootboxes(self, guild_id: int) -> List[dict]:
        """Get all lootboxes for a guild"""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM lootbox_configs 
            WHERE guild_id = %s AND enabled = TRUE
            ORDER BY name
        ''', (guild_id,))

        rows = cursor.fetchall()
        conn.close()

        lootboxes = []
        for row in rows:
            lootboxes.append({
                'id': row[0],
                'guild_id': row[1],
                'name': row[2],
                'description': row[3],
                'cost_currency': row[4],
                'cost_amount': row[5],
                'max_daily_opens': row[6],
                'enabled': row[7],
                'custom_image_url': row[8],
                'animation_style': row[9],
                'created_at': row[10].isoformat() if row[10] else None,
                'created_by': row[11]
            })

        return lootboxes

    async def get_lootbox_prizes(self, lootbox_id: int) -> List[dict]:
        """Get all prizes for a lootbox"""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM lootbox_prizes 
            WHERE lootbox_id = %s AND enabled = TRUE
            ORDER BY rarity, weight DESC
        ''', (lootbox_id,))

        results = cursor.fetchall()
        conn.close()

        prizes = []
        for result in results:
            # Convert datetime to ISO string for JSON serialization
            created_at = result[11].isoformat() if result[11] else None

            # Handle prize_value - could be JSON string or plain text
            prize_value = result[6] if result[6] else {}
            if isinstance(prize_value, str):
                try:
                    # Try to parse as JSON first
                    prize_value = json.loads(prize_value)
                except json.JSONDecodeError:
                    # If it fails, treat as plain text value
                    prize_value = {'raw_value': prize_value}

            prizes.append({
                'id': result[0],
                'lootbox_id': result[1],
                'name': result[2],
                'description': result[3],
                'rarity': result[4],
                'prize_type': result[5],
                'prize_value': prize_value,
                'custom_image_url': result[7],
                'artwork_path': result[8],
                'weight': result[9],
                'enabled': result[10],
                'created_at': created_at
            })

        return prizes

    async def check_daily_limit(self, user_id: int, guild_id: int, lootbox_id: int) -> Tuple[int, int]:
        """Check user's daily opens for a lootbox. Returns (opens_today, max_opens)"""
        import psycopg2
        from datetime import datetime, date

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        # Get max opens from lootbox config
        cursor.execute('SELECT max_daily_opens FROM lootbox_configs WHERE id = %s', (lootbox_id,))
        result = cursor.fetchone()
        if not result:
            conn.close()
            return 0, 0
        max_opens = result[0]

        # Check today's opens
        cursor.execute('''
            SELECT opens_today FROM lootbox_daily_limits 
            WHERE user_id = %s AND guild_id = %s AND lootbox_id = %s 
            AND last_reset_date = CURRENT_DATE
        ''', (user_id, guild_id, lootbox_id))

        result = cursor.fetchone()
        if result:
            opens_today = result[0]
        else:
            opens_today = 0
            # Insert new record
            cursor.execute('''
                INSERT INTO lootbox_daily_limits 
                (user_id, guild_id, lootbox_id, opens_today, last_reset_date)
                VALUES (%s, %s, %s, %s, CURRENT_DATE)
                ON CONFLICT (user_id, guild_id, lootbox_id) 
                DO UPDATE SET opens_today = 0, last_reset_date = CURRENT_DATE
            ''', (user_id, guild_id, lootbox_id, opens_today))

        conn.commit()
        conn.close()

        return opens_today, max_opens

    async def reset_daily_limit(self, user_id: int, guild_id: int, lootbox_id: int = None) -> bool:
        """Reset user's daily lootbox limit(s). If lootbox_id is None, resets all lootboxes."""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        try:
            if lootbox_id is None:
                # Reset all lootboxes for the user in this guild
                cursor.execute('''
                    UPDATE lootbox_daily_limits 
                    SET opens_today = 0, last_reset_date = CURRENT_DATE
                    WHERE user_id = %s AND guild_id = %s
                ''', (user_id, guild_id))
            else:
                # Reset specific lootbox
                cursor.execute('''
                    UPDATE lootbox_daily_limits 
                    SET opens_today = 0, last_reset_date = CURRENT_DATE
                    WHERE user_id = %s AND guild_id = %s AND lootbox_id = %s
                ''', (user_id, guild_id, lootbox_id))

            conn.commit()
            return True

        except Exception as e:
            print(f"Error resetting daily limit: {e}")
            return False
        finally:
            conn.close()

    async def select_prize(self, lootbox_id: int, user_id: int = None, guild_id: int = None) -> Optional[dict]:
        """Select a prize using properly normalized rarity distribution"""
        prizes = await self.get_lootbox_prizes(lootbox_id)

        if not prizes:
            return None

        # First, determine the rarity based on configured chances
        # Apply advanced dynamic odds if user provided and advanced effects available
        if user_id and self.advanced_effects:
            base_rarity_chances = {rarity: self.rarities[rarity]['chance'] for rarity in self.rarities}
            modified_chances = self.advanced_effects.calculate_dynamic_odds(user_id, guild_id, base_rarity_chances)
            rarity_weights = modified_chances
        else:
            rarity_weights = {rarity: self.rarities[rarity]['chance'] for rarity in self.rarities}

        # Select rarity first using proper distribution
        total_rarity_weight = sum(rarity_weights.values())
        rand_val = random.uniform(0, total_rarity_weight)
        current_weight = 0
        selected_rarity = None

        for rarity, weight in rarity_weights.items():
            current_weight += weight
            if rand_val <= current_weight:
                selected_rarity = rarity
                break

        # If no rarity selected, default to common
        if not selected_rarity:
            selected_rarity = 'common'

        # Now find all prizes of the selected rarity
        rarity_prizes = [prize for prize in prizes if prize['rarity'] == selected_rarity]

        # If no prizes of selected rarity, try common
        if not rarity_prizes:
            rarity_prizes = [prize for prize in prizes if prize['rarity'] == 'common']

        # If still no prizes, use any available prize
        if not rarity_prizes:
            rarity_prizes = prizes

        # Select randomly from prizes of the chosen rarity (weighted by individual prize weight)
        if len(rarity_prizes) == 1:
            selected_prize = rarity_prizes[0]
        else:
            # Weight by individual prize weight within the rarity
            weighted_prizes = [(prize, prize['weight']) for prize in rarity_prizes]
            total_weight = sum(weight for _, weight in weighted_prizes)

            if total_weight == 0:
                selected_prize = random.choice(rarity_prizes)
            else:
                rand_val = random.uniform(0, total_weight)
                current_weight = 0
                selected_prize = None

                for prize, weight in weighted_prizes:
                    current_weight += weight
                    if rand_val <= current_weight:
                        selected_prize = prize
                        break

                # Fallback to last prize if needed
                if not selected_prize:
                    selected_prize = weighted_prizes[-1][0]

        # Update streak tracking if user provided
        if user_id and selected_prize:
            is_rare = selected_prize['rarity'] in ['rare', 'epic', 'legendary', 'mythic']
            self.advanced_effects.update_user_streak(user_id, is_rare)

        # Make selected prize JSON serializable to prevent datetime errors
        if selected_prize:
            selected_prize = self._make_json_serializable(selected_prize)

        return selected_prize

    async def generate_spinning_animation(self, guild_id: int, lootbox_config: Dict, 
                                        final_prize: Dict, prizes: List[Dict], 
                                        custom_frame_url: str = None) -> Tuple[List[bytes], bytes]:
        """Generate high-quality frames for the spinning lootbox animation with AI artwork"""
        # Store guild ID for banner access
        self.current_guild_id = guild_id
        self.current_lootbox_id = lootbox_config.get('id', 0)

        print(f"DEBUG: Starting animation generation for lootbox: {lootbox_config.get('name', 'Unknown')}")

        # Load custom frame if provided
        custom_frame_image = None
        if custom_frame_url:
            try:
                import requests
                response = requests.get(custom_frame_url)
                if response.status_code == 200:
                    custom_frame_image = Image.open(io.BytesIO(response.content))
                    custom_frame_image = custom_frame_image.convert('RGBA')
                    # custom_frame_image = custom_frame_image.resize((frame_width, frame_height), Image.Resampling.LANCZOS) #Resize is done later to calculate dimensions
                    print(f"DEBUG: Loaded custom frame from {custom_frame_url}")
                else:
                    print(f"DEBUG: Failed to load custom frame, status code: {response.status_code}")
            except Exception as e:
                print(f"DEBUG: Error loading custom frame: {e}")
                custom_frame_image = None

        # Ensure AI artwork exists for all prizes including final prize
        all_prizes = list(prizes)
        if final_prize not in all_prizes:
            all_prizes.append(final_prize)
        await self.ai_artwork.ensure_artwork_exists(guild_id, lootbox_config.get('id', 0), all_prizes)
        print(f"DEBUG: Ensured AI artwork exists for {len(all_prizes)} prizes")

        # Animation parameters - optimized for horizontal reel like reference image
        frame_count = 60  # Smooth animation frames
        
        # Horizontal reel dimensions for Discord embed display
        reel_width = 1000   # Wide enough for 6-7 cards visible
        reel_height = 250   # Proper height for card display
        frame_width = reel_width
        frame_height = reel_height
        
        # Set dimensions for the reel system
        self.reel_width = reel_width
        self.reel_height = reel_height
        self.item_width = 140  # Card width
        self.item_spacing = 10  # Space between cards
        
        # Check if custom frame is provided
        if custom_frame_image:
            # Use custom frame dimensions and overlay area
            frame_width = custom_frame_image.width
            frame_height = custom_frame_image.height
            # Define the black area coordinates for animation (adjust based on your frame)
            animation_area = {
                'x': 100,  # X position of black area
                'y': 150,  # Y position of black area  
                'width': 600,  # Width of black area
                'height': 300  # Height of black area
            }

            reel_width = animation_area['width']
            reel_height = animation_area['height']

            custom_frame_image = custom_frame_image.resize((frame_width, frame_height), Image.Resampling.LANCZOS)
        else:
            # Default reel for horizontal spinning
            animation_area = {
                'x': 0,
                'y': 0, 
                'width': reel_width,
                'height': reel_height
            }

        frames = []

        # Build horizontal reel with proper item distribution
        reel_items = []
        for _ in range(120):  # Enough items for smooth scrolling
            if random.random() < 0.08:  # 8% chance to show the final prize
                reel_items.append(final_prize)
            else:
                reel_items.append(random.choice(prizes))

        # Ensure final prize is at the winning position
        winning_position = 60  # Middle of the reel
        if winning_position < len(reel_items):
            reel_items[winning_position] = final_prize

        # Use the frame count set earlier for horizontal reel animation

        # Create the horizontal reel frames
        for frame_idx in range(frame_count):
            progress = frame_idx / frame_count
            
            # Create base frame
            if custom_frame_image:
                # Start with custom frame as base
                frame = custom_frame_image.copy()
                # Create animation area within the frame
                animation_frame = Image.new('RGBA', (animation_area['width'], animation_area['height']), (0, 0, 0, 255))
            else:
                # Default frame - horizontal reel background
                frame = Image.new('RGBA', (reel_width, reel_height), (25, 30, 35, 255))
                animation_frame = frame
            
            # Calculate horizontal scrolling offset based on progress
            if progress < 0.15:  # Fast acceleration
                offset = int(progress * 8 * self.item_width)
            elif progress < 0.45:  # High speed spinning  
                offset = int((progress - 0.15) * 20 * self.item_width) + int(0.15 * 8 * self.item_width)
            elif progress < 0.75:  # Gradual deceleration
                prev_offset = int(0.3 * 20 * self.item_width) + int(0.15 * 8 * self.item_width)
                offset = prev_offset + int((progress - 0.45) * 4 * self.item_width)
            elif progress < 0.92:  # Fine deceleration
                prev_offset = int(0.3 * 20 * self.item_width) + int(0.15 * 8 * self.item_width) + int(0.3 * 4 * self.item_width)
                offset = prev_offset + int((progress - 0.75) * 2 * self.item_width)
            else:  # Precision landing - align winning prize with center
                prev_offset = int(0.3 * 20 * self.item_width) + int(0.15 * 8 * self.item_width) + int(0.3 * 4 * self.item_width) + int(0.17 * 2 * self.item_width)
                final_offset = (winning_position * (self.item_width + self.item_spacing)) - (reel_width // 2)
                offset = prev_offset + int((progress - 0.92) / 0.08 * (final_offset - prev_offset))

            # Draw selection indicator in center
            animation_draw = ImageDraw.Draw(animation_frame)
            center_x = (animation_area['width'] if custom_frame_image else reel_width) // 2
            
            # Draw selection line
            if progress > 0.85:  # Golden selection indicator when stopping
                animation_draw.line([(center_x, 0), (center_x, animation_area['height'] if custom_frame_image else reel_height)], 
                                  fill=(255, 215, 0, 255), width=3)
            else:
                animation_draw.line([(center_x, 0), (center_x, animation_area['height'] if custom_frame_image else reel_height)], 
                                  fill=(255, 255, 255, 120), width=2)

            # Draw items horizontally across the reel
            for i, item in enumerate(reel_items):
                x_pos = i * (self.item_width + self.item_spacing) - offset
                
                # Only draw items that are visible in the animation area
                work_width = animation_area['width'] if custom_frame_image else reel_width
                if -self.item_width < x_pos < work_width:
                    await self.draw_item(animation_draw, item, x_pos, progress)

            # If using custom frame, composite the animation area onto the frame
            if custom_frame_image:
                frame.paste(animation_frame, (animation_area['x'], animation_area['y']), animation_frame)
            
            # Convert frame to bytes
            buffer = io.BytesIO()
            frame.save(buffer, format='PNG')
            buffer.seek(0)
            frames.append(buffer.getvalue())

        # Generate final screenshot when animation ends with winning card highlighted
        print(f"DEBUG: Creating final screenshot for prize: {final_prize['name']}")
        final_offset = winning_position * (self.item_width + self.item_spacing)
        final_screenshot = await self.create_final_screenshot(reel_items, final_offset, final_prize, self.current_guild_id, lootbox_config.get('id', 0))
        print(f"DEBUG: Final screenshot created, size: {len(final_screenshot)} bytes")

        # Create animated GIF from frames
        print(f"DEBUG: Creating animated GIF from {len(frames)} frames...")
        animated_gif = await self.create_animated_gif(frames)
        print(f"DEBUG: Animated GIF created, size: {len(animated_gif)} bytes")

        return frames, animated_gif

    async def create_animated_gif(self, frames: List[bytes]) -> bytes:
        """Create an animated GIF from frame data"""
        import io
        from PIL import Image

        try:
            # Convert frames to PIL Images
            pil_frames = []
            for frame_data in frames:
                frame_img = Image.open(io.BytesIO(frame_data))
                pil_frames.append(frame_img)

            # Create animated GIF
            gif_buffer = io.BytesIO()

            # Save with optimized settings for quality and performance
            pil_frames[0].save(
                gif_buffer,
                format='GIF',
                save_all=True,
                append_images=pil_frames[1:],
                duration=120,  # 120ms per frame for better quality
                loop=0,
                optimize=True,
                colors=64  # Reduced colors to improve quality
            )

            gif_buffer.seek(0)
            return gif_buffer.getvalue()

        except Exception as e:
            print(f"Error creating animated GIF: {e}")
            # Return the final screenshot if GIF creation fails
            return frames[-1] if frames else b''

    def crop_artwork_for_card(self, artwork: Image.Image, card_width: int, card_height: int) -> Image.Image:
        """Crop AI artwork to fit naturally in card frame without stretching"""
        try:
            # Get original dimensions
            orig_width, orig_height = artwork.size

            # Validate dimensions
            if orig_width <= 0 or orig_height <= 0:
                raise ValueError("Invalid artwork dimensions")

            # Calculate aspect ratios
            artwork_aspect = orig_width / orig_height
            card_aspect = card_width / card_height

            # Determine how to crop to maintain natural proportions
            if artwork_aspect > card_aspect:
                # Artwork is wider than card - crop sides
                new_height = orig_height
                new_width = int(orig_height * card_aspect)

                # Center crop horizontally
                left = max(0, (orig_width - new_width) // 2)
                top = 0
                right = min(orig_width, left + new_width)
                bottom = orig_height

            else:
                # Artwork is taller than card - crop top/bottom
                new_width = orig_width,
                new_height = int(orig_width / card_aspect)

                # Center crop vertically
                left = 0
                top = max(0, (orig_height - new_height) // 2)
                right = orig_width
                bottom = min(orig_height, top + new_height)

            # Validate crop bounds
            if left >= right or top >= bottom:
                raise ValueError("Invalid crop bounds")

            # Crop the artwork
            cropped = artwork.crop((left, top, right, bottom))

            # Resize to exact card dimensions
            return cropped.resize((card_width, card_height), Image.Resampling.LANCZOS)

        except Exception as e:
            print(f"Error cropping artwork: {e}")
            # Fallback to simple resize
            try:
                return artwork.resize((card_width, card_height), Image.Resampling.LANCZOS)
            except Exception as resize_error:
                print(f"Error resizing artwork: {resize_error}")
                # Create a colored placeholder if all else fails
                placeholder = Image.new('RGBA', (card_width, card_height), (100, 100, 100, 255))
                return placeholder

    async def create_reel_frame(self, items: List[dict], offset: float, progress: float, guild_id: int = 0, lootbox_id: int = 0) -> bytes:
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

        # Draw ultra-premium selection indicator with dynamic effects
        center_x = self.reel_width // 2
        if progress > 0.90:  # Ultra-premium indicator when animation is ending
            # Draw winning selection box with glow effect
            selection_width = self.item_width + 16
            selection_height = self.reel_height - 30
            selection_x = center_x - selection_width // 2
            selection_y = 15

            # Draw outer glow effect
            for i in range(3):
                glow_alpha = 100 - (i * 30)
                draw.rectangle([(selection_x - i*2, selection_y - i*2), 
                              (selection_x + selection_width + i*2, selection_y + selection_height + i*2)], 
                              outline=(255, 215, 0, glow_alpha), width=2)

            # Draw main selection box outline with premium gold
            draw.rectangle([(selection_x, selection_y), (selection_x + selection_width, selection_y + selection_height)], 
                          outline=(255, 215, 0, 255), width=5)  # Thicker gold outline

            # Draw animated center line with pulse effect
            pulse_intensity = int(180 + 75 * abs(progress - 0.97) * 30)  # Pulse effect
            draw.line([(center_x, 0), (center_x, self.reel_height)], 
                     fill=(255, 215, 0, pulse_intensity), width=3)
        elif progress > 0.5:
            # Subtle indicator during deceleration
            draw.line([(center_x, 0), (center_x, self.reel_height)], 
                     fill=(255, 255, 255, 120), width=2)
        else:
            # Very subtle indicator during fast spinning
            draw.line([(center_x, 0), (center_x, self.reel_height)], 
                     fill=(255, 255, 255, 60), width=1)

        # Draw items
        for i, item in enumerate(items):
            item_x = i * (self.item_width + self.item_spacing) - offset

            # Skip items that are off-screen
            if item_x < -self.item_width or item_x > self.reel_width:
                continue

            await self.draw_item(draw, item, item_x, progress)

        # Minimal motion blur for crisp visuals
        if progress > 0.15 and progress < 0.4:  # Only during peak speed
            # Very light blur only during fastest motion
            blur_strength = 0.5  # Much lighter blur
            img = img.filter(ImageFilter.GaussianBlur(radius=blur_strength))

        # Add premium particle effects for epic+ rarities
        if progress > 0.9:  # Only when nearly stopped
            await self.add_premium_particles(img, progress)

        # Convert to bytes
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        return buffer.getvalue()

    async def add_premium_particles(self, img, progress):
        """Add premium particle effects for enhanced visual appeal"""
        import random
        from PIL import ImageDraw

        draw = ImageDraw.Draw(img)

        # Add floating particles for premium feel
        particle_count = 8
        for i in range(particle_count):
            x = random.randint(0,img.width)
            y = random.randint(0, img.height)
            size = random.randint(2, 6)

            # Golden particles
            alpha = int(150 * (1 - progress))
            draw.ellipse([(x, y), (x + size, y + size)], 
                        fill=(255, 215, 0, alpha))

    async def create_final_screenshot(self, reel_items: List[dict], final_offset: float, final_prize: dict, guild_id: int = 0, lootbox_id: int = 0) -> bytes:
        """Create a perfect screenshot with professional gaming stage background"""
        print(f"DEBUG: Creating perfect final screenshot for prize: {final_prize.get('name', 'Unknown')}")

        # Generate the prize card with AI artwork using the prize card generator
        from utils.prize_card_generator import PrizeCardGenerator
        card_generator = PrizeCardGenerator()

        # Create the prize card with AI artwork and proper styling
        try:
            # Use the correct method name and get the actual card with AI artwork
            # Create the AI enhanced card for the winner
            card_img = await card_generator.create_ai_enhanced_card(final_prize, use_ai_art=True, winner_display=True)

            if card_img and hasattr(card_img, 'size'):
                # Resize card to fit our layout
                card_width, card_height = 280, 420
                if card_img.size != (card_width, card_height):
                    card_img = card_img.resize((card_width, card_height), Image.Resampling.LANCZOS)
                if card_img.mode != 'RGBA':
                    card_img = card_img.convert('RGBA')
                print(f"DEBUG: Successfully generated AI-enhanced prize card with size {card_img.size}")
            else:
                print(f"DEBUG: Card generation returned None or invalid object, creating fallback")
                rarity = self.rarities.get(final_prize['rarity'], self.rarities['common'])
                card_img = await self.create_fallback_prize_card(final_prize, 280, 420, rarity)
        except Exception as e:
            print(f"DEBUG: Error generating AI-enhanced card: {e}")
            rarity = self.rarities.get(final_prize['rarity'], self.rarities['common'])
            card_img = await self.create_fallback_prize_card(final_prize, 280, 420, rarity)

        # Create professional gaming stage background with card
        from utils.stage_generator import StageGenerator
        stage_gen = StageGenerator()

        try:
            final_img = await stage_gen.create_winner_stage_background(card_img, final_prize.get('name', 'Unknown'))
            if final_img:
                print("DEBUG: Successfully created winner display with professional gaming stage")
                # Convert to bytes
                buffer = io.BytesIO()
                final_img.save(buffer, format='PNG')
                buffer.seek(0)
                return buffer.getvalue()
        except Exception as e:
            print(f"DEBUG: Error creating stage background: {e}")

        # Fallback to original method if stage generation fails
        print("DEBUG: Using fallback background method")
        screenshot_width = 700
        screenshot_height = 650

        # Create base background with dark theme
        img = Image.new('RGBA', (screenshot_width, screenshot_height), (25, 30, 40, 255))

        # Add server banner as heavily blurred background element
        banner_applied = False
        try:
            if guild_id and guild_id != 0:
                # Get the bot instance from the lootbox system
                bot_instance = getattr(self, 'bot', None)
                if bot_instance and hasattr(bot_instance, 'get_guild'):
                    guild = bot_instance.get_guild(guild_id)
                    if guild:
                        # Try banner first, then fallback to icon
                        banner_url = None
                        if hasattr(guild, 'banner') and guild.banner:
                            banner_url = str(guild.banner.with_size(1024).url)  # Get higher resolution
                            print(f"DEBUG: Using guild banner: {banner_url}")
                        elif hasattr(guild, 'icon') and guild.icon:
                            banner_url = str(guild.icon.with_size(1024).url)  # Get higher resolution
                            print(f"DEBUG: Using guild icon as fallback: {banner_url}")

                        if banner_url:
                            import aiohttp
                            timeout = aiohttp.ClientTimeout(total=10)
                            async with aiohttp.ClientSession(timeout=timeout) as session:
                                async with session.get(banner_url) as resp:
                                    if resp.status == 200:
                                        banner_data = await resp.read()
                                        guild_banner = Image.open(io.BytesIO(banner_data))

                                        # Convert to RGBA if needed
                                        if guild_banner.mode != 'RGBA':
                                            guild_banner = guild_banner.convert('RGBA')

                                        # Resize to cover full background with proper aspect ratio
                                        guild_banner = guild_banner.resize((screenshot_width, screenshot_height), Image.Resampling.LANCZOS)

                                        # Apply moderate Gaussian blur for background effect (reduced for better visibility)
                                        from PIL import ImageFilter
                                        guild_banner = guild_banner.filter(ImageFilter.GaussianBlur(radius=10))

                                        # Create alpha version for blending
                                        banner_overlay = Image.new('RGBA', (screenshot_width, screenshot_height), (0, 0, 0, 0))
                                        banner_overlay.paste(guild_banner, (0, 0))

                                        # Apply transparency for MAXIMUM visibility - make banner VERY visible
                                        banner_alpha = []
                                        for pixel in banner_overlay.getdata():
                                            # Increase alpha to 90% for MAXIMUM visibility
                                            banner_alpha.append((pixel[0], pixel[1], pixel[2], int(pixel[3] * 0.9)))
                                        banner_overlay.putdata(banner_alpha)

                                        # Composite with base background
                                        img = Image.alpha_composite(img, banner_overlay)
                                        banner_applied = True
                                        print(f"DEBUG: Successfully applied server banner background with heavy blur")

                                        # Add dark gradient overlay for better text contrast
                                        gradient_overlay = Image.new('RGBA', (screenshot_width, screenshot_height), (0, 0, 0, 0))
                                        gradient_draw = ImageDraw.Draw(gradient_overlay)

                                        for y in range(screenshot_height):
                                            alpha = int(60 * (y / screenshot_height))  # Darker gradient at bottom
                                            gradient_draw.line([(0, y), (screenshot_width, y)], fill=(0, 0, 0, alpha))

                                        img = Image.alpha_composite(img, gradient_overlay)
                                    else:
                                        print(f"DEBUG: Failed to download banner: HTTP {resp.status}")
                        else:
                            print(f"DEBUG: No banner or icon available for guild")
                    else:
                        print(f"DEBUG: Guild not found: {guild_id}")
                else:
                    print(f"DEBUG: Bot not available for guild lookup")
        except Exception as e:
            print(f"DEBUG: Error adding guild banner: {e}")

        if not banner_applied:
            print(f"DEBUG: No server banner applied, using default gradient background")

        # Calculate perfect card positioning - precisely centered
        card_width = 280
        card_height = 420
        card_x = (screenshot_width - card_width) // 2
        card_y = 80  # Fixed position with space for text below

        # Get rarity info
        rarity = self.rarities.get(final_prize['rarity'], self.rarities['common'])

        # Generate the prize card with AI artwork using the prize card generator
        from utils.prize_card_generator import PrizeCardGenerator
        card_generator = PrizeCardGenerator()

        # Create the prize card with AI artwork and proper styling
        try:
            # Use the correct method name and get the actual card with AI artwork
            card_img = await card_generator.create_ai_enhanced_card(final_prize, use_ai_art=True, winner_display=True)

            if card_img and hasattr(card_img, 'size'):
                # Resize card to fit our layout
                if card_img.size != (card_width, card_height):
                    card_img = card_img.resize((card_width, card_height), Image.Resampling.LANCZOS)
                if card_img.mode != 'RGBA':
                    card_img = card_img.convert('RGBA')
                print(f"DEBUG: Successfully generated AI-enhanced prize card with size {card_img.size}")
            else:
                print(f"DEBUG: Card generation returned None or invalid object, creating fallback with prize info")
                # Create a fallback card with the prize information displayed
                card_img = await self.create_fallback_prize_card(final_prize, card_width, card_height, rarity)
        except Exception as e:
            print(f"DEBUG: Error generating AI-enhanced card: {e}")
            # Create a fallback card with the prize information displayed
            card_img = await self.create_fallback_prize_card(final_prize, card_width, card_height, rarity)

        # Place the prize card with perfect positioning (no outer border frame - only card border)
        img.paste(card_img, (card_x, card_y), card_img)

        # Add perfect vertical gleam/shine effect spanning entire card height
        card_gleam = Image.new('RGBA', (card_width, card_height), (0, 0, 0, 0))
        gleam_draw = ImageDraw.Draw(card_gleam)

        # Create vertical gleam effect centered on card with multi-layered opacity gradients
        gleam_center_x = card_width // 2
        gleam_width = 60  # Width of the vertical shine band

        # Create three opacity layers for smooth gradient effect
        opacity_layers = [
            (220, 12),  # Inner bright layer
            (120, 24),  # Middle medium layer  
            (60, 36)    # Outer subtle layer
        ]

        for base_opacity, layer_width in opacity_layers:
            # Create vertical shine spanning entire card height
            for x_offset in range(-layer_width, layer_width + 1):
                x_pos = gleam_center_x + x_offset

                # Only draw within card bounds
                if 0 <= x_pos < card_width:
                    # Calculate opacity based on distance from center
                    distance_from_center = abs(x_offset)
                    if distance_from_center <= layer_width:
                        # Smooth falloff from center
                        opacity_factor = (1 - (distance_from_center / layer_width)) ** 2
                        final_opacity = int(base_opacity * opacity_factor)

                        if final_opacity > 0:
                            # Draw vertical line spanning entire card height
                            gleam_draw.line(
                                [(x_pos, 0), (x_pos, card_height)], 
                                fill=(255, 255, 255, final_opacity),
                                width=1
                            )

        # Create a temporary image to composite the gleam effect onto the main image
        gleam_overlay = Image.new('RGBA', (screenshot_width, screenshot_height), (0, 0, 0, 0))
        gleam_overlay.paste(card_gleam, (card_x, card_y), card_gleam)

        # Apply the gleam overlay with proper blending
        img = Image.alpha_composite(img, gleam_overlay)

        # Add perfect text alignment and positioning
        draw = ImageDraw.Draw(img)

        # Load premium fonts for perfect text rendering
        try:
            # Try to load a nice font - MUCH BIGGER FONTS FOR WINNER DISPLAY
            title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVu-Bold.ttf", 72)  # Increased from 48 to 72
            subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVu.ttf", 42)  # Increased from 24 to 42
        except:
            # Fallback to default
            title_font = ImageFont.load_default()
            subtitle_font = ImageFont.load_default()

        # Winner text positioning
        winner_text = "🏆 WINNER! 🏆"
        winner_bbox = draw.textbbox((0, 0), winner_text, font=title_font)
        winner_width = winner_bbox[2] - winner_bbox[0]
        winner_x = (screenshot_width - winner_width) // 2
        winner_y = 10  # Moved up slightly to accommodate larger text

        # Draw winner text with golden glow
        for offset in [(3, 3), (2, 2), (1, 1), (0, 0)]:  # Added more glow layers for bigger text
            color = (255, 215, 0) if offset == (0, 0) else (139, 117, 0)
            draw.text((winner_x + offset[0], winner_y + offset[1]), winner_text, 
                     fill=color, font=title_font)

        # Congratulations text
        congrats_text = "CONGRATULATIONS!"
        congrats_bbox = draw.textbbox((0, 0), congrats_text, font=subtitle_font)
        congrats_width = congrats_bbox[2] - congrats_bbox[0]
        congrats_x = (screenshot_width - congrats_width) // 2
        congrats_y = card_y + card_height + 20  # Adjusted spacing for larger text

        # Draw congratulations text
        for offset in [(2, 2), (1, 1), (0, 0)]:  # Added more glow for bigger text
            color = (255, 255, 255) if offset == (0, 0) else (100, 100, 100)
            draw.text((congrats_x + offset[0], congrats_y + offset[1]), congrats_text, 
                     fill=color, font=subtitle_font)

        print(f"DEBUG: Finished creating perfect winner card screenshot")

        # Convert to bytes
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        screenshot_bytes = buffer.getvalue()
        print(f"DEBUG: Final screenshot converted to bytes, size: {len(screenshot_bytes)} bytes")
        return screenshot_bytes

    async def create_fallback_prize_card(self, final_prize: dict, card_width: int, card_height: int, rarity: dict) -> Image.Image:
        """Create a fallback prize card with all the prize information when AI generation fails"""
        print(f"DEBUG: Creating fallback prize card for {final_prize.get('name', 'Unknown')}")

        # Create card with rarity background
        card_img = Image.new('RGBA', (card_width, card_height), (*self.hex_to_rgb(rarity['color']), 200))
        draw = ImageDraw.Draw(card_img)

        # Add border
        border_color = (*self.hex_to_rgb(rarity['glow']), 255)
        draw.rectangle([(0, 0), (card_width-1, card_height-1)], outline=border_color, width=3)

        # Load fonts
        try:
            title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
            subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
            body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        except:
            title_font = ImageFont.load_default()
            subtitle_font = ImageFont.load_default()
            body_font = ImageFont.load_default()

        # Draw rarity indicator at top
        rarity_text = final_prize['rarity'].upper()
        rarity_bbox = draw.textbbox((0, 0), rarity_text, font=subtitle_font)
        rarity_width = rarity_bbox[2] - rarity_bbox[0]
        rarity_x = (card_width - rarity_width) // 2
        rarity_y = 20

        # Rarity background
        draw.rectangle([
            (rarity_x - 10, rarity_y - 5),
            (rarity_x + rarity_width + 10, rarity_y + 25)
        ], fill=(0, 0, 0, 150))

        draw.text((rarity_x, rarity_y), rarity_text, fill='white', font=subtitle_font)

        # Draw prize name
        prize_name = final_prize.get('name', 'Unknown Prize')
        name_lines = self._wrap_text_simple(prize_name, card_width - 40, title_font)
        name_y = 80

        for line in name_lines:
            line_bbox = draw.textbbox((0, 0), line, font=title_font)
            line_width = line_bbox[2] - line_bbox[0]
            line_x = (card_width - line_width) // 2
            draw.text((line_x, name_y), line, fill='white', font=title_font)
            name_y += 30

        # Draw prize description
        description = final_prize.get('description', '')
        if description:
            desc_lines = self._wrap_text_simple(description, card_width - 40, body_font)
            desc_y = name_y + 20

            for line in desc_lines[:3]:  # Limit to 3 lines
                line_bbox = draw.textbbox((0, 0), line, font=body_font)
                line_width = line_bbox[2] - line_bbox[0]
                line_x = (card_width - line_width) // 2
                draw.text((line_x, desc_y), line, fill=(220, 220, 220, 255), font=body_font)
                desc_y += 20

        # Draw prize value at bottom
        prize_value_text = self._format_prize_value(final_prize)
        if prize_value_text:
            value_bbox = draw.textbbox((0, 0), prize_value_text, font=subtitle_font)
            value_width = value_bbox[2] - value_bbox[0]
            value_x = (card_width - value_width) // 2
            value_y = card_height - 60

            # Value background
            draw.rectangle([
                (value_x - 15, value_y - 5),
                (value_x + value_width + 15, value_y + 25)
            ], fill=(*self.hex_to_rgb(rarity['glow']), 200))

            draw.text((value_x, value_y), prize_value_text, fill='white', font=subtitle_font)

        print(f"DEBUG: Created fallback card with prize info: {prize_name}")
        return card_img

    def _wrap_text_simple(self, text: str, max_width: int, font) -> list:
        """Simple text wrapping for fallback cards"""
        words = text.split()
        lines = []
        current_line = ""

        for word in words:
            test_line = current_line + " " + word if current_line else word
            bbox = font.getbbox(test_line)
            if bbox[2] - bbox[0] <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word

        if current_line:
            lines.append(current_line)

        return lines

    def _get_prize_icon(self, prize_type: str) -> str:
        """Get text-based icon for prize type"""
        icons = {
            'currency': '$',
            'role': '@',
            'item': '*',
            'weapon': '!',
            'skin': '~',
            'character': '&',
            'vehicle': '#',
            'booster': '+',
            'nothing': 'X'
        }
        return icons.get(prize_type, '*')

    def _format_prize_value(self, prize_data: dict) -> str:
        """Format prize value for display with proper currency names"""
        if prize_data.get('prize_type') == 'currency':
            prize_value = prize_data.get('prize_value', {})
            if isinstance(prize_value, dict):
                currency = prize_value.get('currency', '')
                amount = prize_value.get('amount', 0)

                # Get actual currency name from configuration
                from utils.currency_config import CurrencyConfig
                currency_config = CurrencyConfig()
                currency_name = currency_config.get_currency_name(prize_data.get('guild_id', 0))

                if currency == 'primary_currency':
                    return f"{amount:,.0f} {currency_name}"
                elif currency == 'cartel_coins':
                    return f"{amount:,.0f} {currency_name}"
                else:
                    return f"{amount:,.0f} {currency_name}"
            else:
                return str(prize_value)
        elif prize_data.get('prize_type') == 'role':
            return "Role Assignment"
        elif prize_data.get('prize_type') == 'item':
            return "Special Item"
        else:
            return prize_data.get('description', '')[:20] + "..." if len(prize_data.get('description', '')) > 20 else prize_data.get('description', '')

    async def draw_premium_default_icon(self, draw, item: dict, x: int, y: int, width: int, height: int, rarity: dict):
        """Draw a premium default icon for items without custom images"""
        # Create a premium icon based on prize type
        center_x = x + width // 2
        center_y = y + height // 2

        # Draw icon based on prize type
        if item['prize_type'] == 'currency':
            # Draw coin icon
            coin_size = min(width, height) // 2
            draw.ellipse([(center_x - coin_size, center_y - coin_size), 
                         (center_x + coin_size, center_y + coin_size)], 
                        fill=(*self.hex_to_rgb(rarity['glow']), 200))
            draw.ellipse([(center_x - coin_size, center_y - coin_size), 
                         (center_x + coin_size, center_y + coin_size)], 
                        outline=(255, 255, 255, 255), width=3)

            # Draw dollar sign
            try:
                icon_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
            except:
                icon_font = ImageFont.load_default()

            dollar_text = "$"
            dollar_bbox = draw.textbbox((0, 0), dollar_text, font=icon_font)
            dollar_width = dollar_bbox[2] - dollar_bbox[0]
            dollar_height = dollar_bbox[3] - dollar_bbox[1]
            dollar_x = center_x - dollar_width // 2
            dollar_y = center_y - dollar_height // 2

            draw.text((dollar_x, dollar_y), dollar_text, fill=(255, 255, 255, 255), font=icon_font)

        elif item['prize_type'] == 'role':
            # Draw crown icon
            crown_points = [
                (center_x - 30, center_y + 10),
                (center_x - 20, center_y - 20),
                (center_x - 10, center_y - 10),
                (center_x, center_y - 25),
                (center_x + 10, center_y - 10),
                (center_x + 20, center_y - 20),
                (center_x + 30, center_y + 10),
                (center_x + 25, center_y + 15),
                (center_x - 25, center_y + 15)
            ]
            draw.polygon(crown_points, fill=(*self.hex_to_rgb(rarity['glow']), 200))
            draw.polygon(crown_points, outline=(255, 255, 255, 255), width=2)

        else:
            # Draw gift box icon
            box_size = min(width, height) // 2
            draw.rectangle([(center_x - box_size, center_y - box_size), 
                          (center_x + box_size, center_y + box_size)], 
                         fill=(*self.hex_to_rgb(rarity['glow']), 200))
            draw.rectangle([(center_x - box_size, center_y - box_size), 
                          (center_x + box_size, center_y + box_size)], 
                         outline=(255, 255, 255, 255), width=3)

            # Draw bow
            draw.line([(center_x - box_size, center_y), (center_x + box_size, center_y)], 
                     fill=(255, 255, 255, 255), width=3)
            draw.line([(center_x, center_y - box_size), (center_x, center_y + box_size)], 
                     fill=(255, 255, 255, 255), width=3)

    async def draw_item(self, draw, item: dict, x: float, progress: float):
        """Draw a single item on the reel with enhanced visuals and AI artwork"""
        # Get rarity info
        rarity = self.rarities.get(item['rarity'], self.rarities['common'])

        # Calculate card dimensions and position
        card_x = int(x + 5)  # Small margin from left edge
        card_y = 25  # Position within reel height
        card_width = self.item_width - 10  # Account for margins
        card_height = self.reel_height - 50  # Account for top/bottom margins

        # Draw card background with rarity colors and rounded corners
        card_rect = (card_x, card_y, card_x + card_width, card_y + card_height)

        # Rarity background with rounded corners
        self.draw_rounded_rectangle(draw, card_rect, radius=8, fill=(*self.hex_to_rgb(rarity['color']), 200))

        # Load and display AI artwork for ALL cards
        guild_id = getattr(self, 'current_guild_id', 0)
        lootbox_id = getattr(self, 'current_lootbox_id', 0)

        # First create a clean card background to prevent color flashing
        draw._image.paste(Image.new('RGBA', (card_width, card_height), (25, 30, 40, 255)), (card_x, card_y))

        # Try to load AI artwork - simplified approach
        ai_artwork_displayed = False
        try:
            # Load AI artwork without complex processing
            ai_artwork = None
            if hasattr(self, 'ai_artwork') and self.ai_artwork:
                ai_artwork = self.ai_artwork.load_artwork_for_card(
                    item, card_width, card_height, guild_id, lootbox_id
                )

            if ai_artwork and hasattr(ai_artwork, 'size'):
                # Simple resize and paste without complex overlays
                ai_artwork = ai_artwork.resize((card_width, card_height), Image.Resampling.LANCZOS)
                if ai_artwork.mode != 'RGBA':
                    ai_artwork = ai_artwork.convert('RGBA')

                # Paste AI artwork as background
                draw._image.paste(ai_artwork, (card_x, card_y), ai_artwork)
                ai_artwork_displayed = True

        except Exception as e:
            print(f"DEBUG: AI artwork loading error: {e}")

        # If AI artwork failed, create simple gradient background
        if not ai_artwork_displayed:
            # Simple rarity-based gradient without complex patterns
            rarity_color = self.hex_to_rgb(rarity.get('glow', '#FFD700'))

            # Create simple vertical gradient
            for y in range(card_height):
                alpha = int(100 + (50 * y / card_height))  # Gradually increase opacity
                color = (*rarity_color, alpha)
                draw.line([(card_x, card_y + y), (card_x + card_width, card_y + y)], fill=color)

        # Load fonts for rarity text only
        try:
            rarity_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
        except:
            rarity_font = ImageFont.load_default()

        # Load additional fonts for name and description
        try:
            name_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
            desc_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 10)
        except:
            name_font = ImageFont.load_default()
            desc_font = ImageFont.load_default()

        # Draw rarity text at TOP of card - NO OVAL BACKGROUND
        rarity_text = item['rarity'].upper()
        rarity_bbox = draw.textbbox((0, 0), rarity_text, font=rarity_font)
        rarity_width = rarity_bbox[2] - rarity_bbox[0]

        # Position rarity text at TOP CENTER of card
        rarity_x = card_x + (card_width - rarity_width) // 2
        rarity_y = card_y + 8

        # Draw rarity oval background
        rarity_oval_padding = 8
        rarity_oval_rect = (
            rarity_x - rarity_oval_padding, 
            rarity_y - 4,
            rarity_x + rarity_width + rarity_oval_padding, 
            rarity_y + 18
        )
        self.draw_rounded_rectangle(draw, rarity_oval_rect, radius=12, fill=(*self.hex_to_rgb(rarity['glow']), 180))
        
        # Draw rarity text with shadow for better visibility
        draw.text((rarity_x + 1, rarity_y + 1), rarity_text, fill='black', font=rarity_font)  # Shadow
        draw.text((rarity_x, rarity_y), rarity_text, fill='white', font=rarity_font)

        # Draw prize name at BOTTOM of card - NO OVAL BACKGROUND
        prize_name = item.get('name', 'Unknown')
        # Truncate name if too long
        if len(prize_name) > 15:
            prize_name = prize_name[:12] + "..."

        name_bbox = draw.textbbox((0, 0), prize_name, font=name_font)
        name_width = name_bbox[2] - name_bbox[0]

        # Ensure text fits within card boundaries
        max_text_width = card_width - 10  # 5px padding on each side

        # Position name text at BOTTOM CENTER of card - ensure it fits
        name_x = card_x + (card_width - min(name_width, max_text_width)) // 2
        name_y = card_y + card_height - 40  # Higher up to leave space for description

        # Draw prize name oval background
        name_oval_padding = 6
        name_oval_rect = (
            name_x - name_oval_padding,
            name_y - 3,
            name_x + name_width + name_oval_padding,
            name_y + 15
        )
        self.draw_rounded_rectangle(draw, name_oval_rect, radius=10, fill=(0, 0, 0, 120))

        # Draw prize name with shadow
        draw.text((name_x + 1, name_y + 1), prize_name, fill='black', font=name_font)  # Shadow
        draw.text((name_x, name_y), prize_name, fill='white', font=name_font)

        # Draw prize description below name - NO OVAL BACKGROUND
        description = item.get('description', '')
        if description and name_y + 30 < card_y + card_height:  # Only if space available
            # Truncate description to fit card width
            desc_font_size = 12
            while len(description) > 15:
                description = description[:len(description)-4] + "..."
                desc_bbox = draw.textbbox((0, 0), description, font=desc_font)
                if desc_bbox[2] - desc_bbox[0] <= max_text_width:
                    break

            desc_bbox = draw.textbbox((0, 0), description, font=desc_font)
            desc_width = desc_bbox[2] - desc_bbox[0]

            # Position description text at BOTTOM CENTER, below name - ensure it fits
            desc_x = card_x + (card_width - min(desc_width, max_text_width)) // 2
            desc_y = min(name_y + 18, card_y + card_height - 15)  # Ensure it stays within card

        # Draw description with shadow - NO BACKGROUND OVAL
            draw.text((desc_x + 1, desc_y + 1), description, fill='black', font=desc_font)  # Shadow
            draw.text((desc_x, desc_y), description, fill=(180, 180, 180, 255), font=desc_font)

        # Draw enhanced radial border AFTER artwork and text - this ensures it's always visible
        # Multiple border layers for better visual appeal
        rarity_glow = self.hex_to_rgb(rarity['glow'])
        
        # Outer glow border
        self.draw_rounded_rectangle(draw, card_rect, radius=8, outline=(*rarity_glow, 180), width=4)
        
        # Inner sharp border
        inner_rect = (card_x + 2, card_y + 2, card_x + card_width - 2, card_y + card_height - 2)
        self.draw_rounded_rectangle(draw, inner_rect, radius=6, outline=(*rarity_glow, 255), width=2)
        
        # Innermost accent border  
        accent_rect = (card_x + 4, card_y + 4, card_x + card_width - 4, card_y + card_height - 4)
        self.draw_rounded_rectangle(draw, accent_rect, radius=4, outline=(255, 255, 255, 120), width=1)

        # Add yellow indicator at top of card when animation stops on winning card
        if progress > 0.95:  # Only when animation is nearly complete
            # Check if this card is centered in the reel (winning position)
            reel_center = self.reel_width // 2
            card_center = x + (self.item_width // 2)

            # If card is centered (within a reasonable range), draw yellow indicator
            if abs(card_center - reel_center) < 20:  # Within 20 pixels of center
                # Draw yellow indicator spanning entire card width at the top
                indicator_height = 8
                indicator_y = card_y - 2  # Slightly above the card

                draw.rectangle([
                    (card_x, indicator_y),
                    (card_x + card_width, indicator_y + indicator_height)
                ], fill=(255, 255, 0, 255))  # Bright yellow

        # Remove excessive cache clearing that's causing performance issues
        # await self.force_cache_clean()

    async def create_rarity_gradient_background(self, draw, card_x: int, card_y: int, card_width: int, card_height: int, rarity: dict):
        """Create a beautiful gradient background based on rarity when AI artwork isn't available"""
        try:
            # Create gradient background image
            gradient_img = Image.new('RGBA', (card_width, card_height), (0, 0, 0, 0))
            gradient_draw = ImageDraw.Draw(gradient_img)

            # Get rarity colors
            rarity_color = self.hex_to_rgb(rarity['glow'])
            dark_color = (max(0, rarity_color[0] - 100), max(0, rarity_color[1] - 100), max(0, rarity_color[2] - 100))

            # Create vertical gradient
            for y in range(card_height):
                # Calculate gradient position (0.0 to 1.0)
                gradient_pos = y / card_height

                # Interpolate between dark and bright rarity color
                r = int(dark_color[0] + (rarity_color[0] - dark_color[0]) * gradient_pos)
                g = int(dark_color[1] + (rarity_color[1] - dark_color[1]) * gradient_pos)  
                b = int(dark_color[2] + (rarity_color[2] - dark_color[2]) * gradient_pos)

                alpha = 200  # Semi-transparent
                color = (r, g, b, alpha)

                gradient_draw.line([(0, y), (card_width, y)], fill=color)

            # Add some geometric patterns for visual interest
            pattern_alpha = 30
            for i in range(0, card_width, 20):
                gradient_draw.line([(i, 0), (i, card_height)], fill=(*rarity_color, pattern_alpha), width=1)

            for i in range(0, card_height, 20):
                gradient_draw.line([(0, i), (card_width, i)], fill=(*rarity_color, pattern_alpha), width=1)

            # Paste gradient onto card
            draw._image.paste(gradient_img, (card_x, card_y), gradient_img)
            print(f"DEBUG: Created beautiful gradient background for rarity: {rarity['name']}")

        except Exception as e:
            print(f"DEBUG: Error creating gradient background: {e}")
            # Fallback to simple solid color
            draw.rectangle(
                (card_x, card_y, card_x + card_width, card_y + card_height),
                fill=(*self.hex_to_rgb(rarity['color']), 150)
            )

    async def draw_default_item_icon(self, draw, item: dict, x: float, y: float, rarity: dict):
        """Draw default icons based on prize type"""
        # Create a premium icon based on prize type
        center_x = int(x)
        center_y = int(y)
        icon_size = 30

        # Draw icon background circle
        draw.ellipse([center_x - icon_size//2, center_y - icon_size//2, center_x + icon_size//2, center_y + icon_size//2], 
                    fill=(*self.hex_to_rgb(rarity['glow']), 150))

        # Get prize icon character
        prize_icon = self._get_prize_icon(item.get('prize_type', 'item'))

        # Load font for icon
        try:
            icon_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
        except:
            icon_font = ImageFont.load_default()

        # Calculate icon text position for perfect centering
        try:
            icon_bbox = draw.textbbox((0, 0), prize_icon, font=icon_font)
            icon_text_width = icon_bbox[2] - icon_bbox[0]
            icon_text_height = icon_bbox[3] - icon_bbox[1]
        except:
            icon_text_width = 8
            icon_text_height = 12

        # Center the icon text
        text_x = int(center_x - icon_text_width // 2)
        text_y = int(center_y - icon_text_height // 2)

        # Draw icon text
        draw.text((text_x, text_y), prize_icon, fill='white', font=icon_font)

    def hex_to_rgb(self, hex_color: str) -> tuple:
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
            # Variable frame durations for seamless animation feel
            durations = []
            for i in range(len(pil_frames)):
                progress = i / len(pil_frames)
                if progress < 0.12:
                    durations.append(80)   # Fast start
                elif progress < 0.45:
                    durations.append(60)   # Very fast spinning
                elif progress < 0.75:
                    durations.append(85)   # Gradual slowdown
                elif progress < 0.92:
                    durations.append(120)  # Fine deceleration
                else:
                    durations.append(250)  # Slow precision landing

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

    async def create_winner_animation_gif(self, frames: List[bytes], final_screenshot: bytes) -> bytes:
        """Create animated GIF that includes spinning animation plus final screenshot with server banner"""
        try:
            print(f"DEBUG: Starting GIF creation with {len(frames)} animation frames")

            # Add timeout to prevent hanging
            import asyncio
            return await asyncio.wait_for(self._create_gif_internal(frames, final_screenshot), timeout=30.0)

        except asyncio.TimeoutError:
            print(f"ERROR: GIF creation timed out after 30 seconds")
            # Return just the final screenshot as fallback
            return final_screenshot
        except Exception as e:
            print(f"ERROR: Error creating winner animation GIF: {e}")
            import traceback
            traceback.print_exc()
            # Fallback to regular final screenshot
            return final_screenshot

    async def _create_gif_internal(self, frames: List[bytes], final_screenshot: bytes) -> bytes:
        """Internal method for GIF creation with timeout protection"""
        try:

            # Load animation frames
            animation_frames = []
            for i, frame_data in enumerate(frames):
                frame_image = Image.open(io.BytesIO(frame_data))
                # Convert to RGB for GIF compatibility
                if frame_image.mode == 'RGBA':
                    bg = Image.new('RGB', frame_image.size, (20, 20, 20))
                    bg.paste(frame_image, mask=frame_image.split()[-1])
                    frame_image = bg
                animation_frames.append(frame_image)
            print(f"DEBUG: Loaded {len(animation_frames)} animation frames")

            # Load final screenshot
            final_image = Image.open(io.BytesIO(final_screenshot))
            print(f"DEBUG: Final screenshot size: {final_image.size}, mode: {final_image.mode}")
            if final_image.mode == 'RGBA':
                bg = Image.new('RGB', final_image.size, (20, 20, 20))
                bg.paste(final_image, mask=final_image.split()[-1])
                final_image = bg
            print(f"DEBUG: Final screenshot converted to RGB")

            # Create complete animation sequence
            all_frames = animation_frames.copy()

            # Add final screenshot frames (hold for 3 seconds for better visibility but faster processing)
            for _ in range(30):  # 30 frames * 100ms = 3 seconds
                all_frames.append(final_image)
            print(f"DEBUG: Total frames in GIF: {len(all_frames)} ({len(animation_frames)} animation + 30 final screenshot)")

            # Create animated GIF with different timings
            output = io.BytesIO()
            durations = []

            # Animation frames: variable timing for smooth animation
            for i in range(len(animation_frames)):
                progress = i / len(animation_frames)
                if progress < 0.12:
                    durations.append(80)   # Fast start
                elif progress < 0.45:
                    durations.append(60)   # Very fast spinning
                elif progress < 0.75:
                    durations.append(85)   # Gradual slowdown
                elif progress < 0.92:
                    durations.append(120)  # Fine deceleration
                else:
                    durations.append(250)  # Slow precision landing

            # Final screenshot frames: 100ms each (total 3 seconds)
            for i in range(30):
                durations.append(100)

            print(f"DEBUG: Frame durations: {len(durations)} durations for {len(all_frames)} frames")

            # Save as animated GIF with better optimization
            print(f"DEBUG: Starting GIF save operation...")
            all_frames[0].save(output,
                             format='GIF',
                             save_all=True,
                             append_images=all_frames[1:],
                             duration=durations,
                             loop=0,
                             optimize=True,
                             quality=85)  # Slightly reduced quality for faster processing
            print(f"DEBUG: GIF save operation completed")

            output.seek(0)
            gif_bytes = output.getvalue()
            print(f"DEBUG: GIF successfully created, final size: {len(gif_bytes)} bytes")
            return gif_bytes

        except Exception as e:
            print(f"ERROR: Error creating winner animation GIF: {e}")
            import traceback
            traceback.print_exc()
            # Fallback to regular final screenshot
            return final_screenshot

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

        # Unified currency system - use 'currency' for all transactions
        cost_currency = 'currency'  # Force unified currency
        user_balance = wallet.get('currency', 0)

        # Check balance
        if user_balance < cost:
            currency_name = self.currency_config.get_currency_name()
            raise ValueError(f"Insufficient balance! Need {cost:.8f} {currency_name}, have {user_balance:.8f}")

        # Deduct cost from unified currency
        fake_currency.subtract_balance(user_id, guild_id, 'currency', cost)

        # Select prize
        prizes = await self.get_lootbox_prizes(lootbox_id)
        if not prizes:
            raise ValueError("No prizes available in this lootbox")

        selected_prize = await self.select_prize(lootbox_id)
        if not selected_prize:
            raise ValueError("Failed to select prize")

        print(f"DEBUG: Selected prize: {selected_prize}")

        # Generate animation
        print(f"DEBUG: Starting animation generation for {len(prizes)} prizes")
        has_ai_art = os.path.exists(f"generated_artwork/prize_{selected_prize['id']}.png") if 'id' in selected_prize else False
        print(f"DEBUG: Selected prize has AI art: {has_ai_art}")

        # Set current guild ID for server banner access
        self.current_guild_id = guild_id

        animation_frames, horizontal_reel_gif = await self.generate_spinning_animation(guild_id, lootbox_config, selected_prize, prizes, lootbox_config.get('custom_image_url'))
        print(f"DEBUG: Animation generated - frames: {len(animation_frames)}, horizontal reel gif size: {len(horizontal_reel_gif) if horizontal_reel_gif else 0}")
        
        # Return just the horizontal reel animation (not combined with final screenshot)
        animation_gif = horizontal_reel_gif

        # Record opening - ensure all values are JSON serializable
        result_data = {
            'prize_name': selected_prize['name'],
            'prize_id': selected_prize['id'],
            'rarity': selected_prize['rarity'],
            'lootbox_name': lootbox_config['name'],
            'animation_style': lootbox_config.get('animation_style', 'spinning'),
            'currency': lootbox_config['cost_currency'],
            'opened_at': datetime.now().isoformat()  # Convert datetime toJSON string
        }

        # Make result_data JSON serializable
        result_data = self._make_json_serializable(result_data)

        await self.record_opening(user_id, guild_id, lootbox_id, selected_prize['id'], cost, result_data)

        # Award prize
        await self.award_prize(user_id, guild_id, selected_prize)

        # Update daily limit
        await self.increment_daily_opens(user_id, guild_id, lootbox_id)

        result = {
            'lootbox_name': lootbox_config['name'],
            'prize': self._make_json_serializable(selected_prize),
            'animation_gif': animation_gif,  # Keep this as bytes - horizontal reel only
            'cost_paid': cost,
            'currency': lootbox_config['cost_currency'],
            'remaining_opens': max_opens - opens_today - 1
        }

        # Make entire result JSON serializable to prevent any datetime errors, but preserve animation_gif
        result = self._make_json_serializable(result)

        print(f"DEBUG: Final result: {result}")
        return result

    async def get_lootbox_config_by_id(self, lootbox_id: int) -> dict:
        """Get lootbox configuration by ID"""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM lootbox_configs WHERE id = %s', (lootbox_id,))
        result = cursor.fetchone()

        if result:
            columns = [desc[0] for desc in cursor.description]
            lootbox_config = dict(zip(columns, result))

            # Convert datetime objects to ISO strings for JSON serialization
            for key, value in lootbox_config.items():
                if isinstance(value, datetime):
                    lootbox_config[key] = value.isoformat()

            conn.close()
            return lootbox_config

        conn.close()
        return None

    async def get_lootbox(self, lootbox_id: int) -> dict:
        """Get lootbox by ID (alias for get_lootbox_config_by_id)"""
        return await self.get_lootbox_config_by_id(lootbox_id)



    async def award_prize(self, user_id: int, guild_id: int, prize: dict):
        """Award the selected prize to the user with comprehensive delivery system"""
        try:
            # Fix prize_value structure for display compatibility
            if 'prize_value' in prize and isinstance(prize['prize_value'], dict):
                if 'raw_value' in prize['prize_value'] and 'amount' not in prize['prize_value']:
                    # Extract numeric amount from raw_value (e.g., "7.50 CARTEL Dollars" -> 7.50)
                    raw_value = prize['prize_value']['raw_value']
                    try:
                        # Extract numeric portion from raw_value
                        import re
                        amount_match = re.search(r'(\d+\.?\d*)', str(raw_value))
                        if amount_match:
                            prize['prize_value']['amount'] = float(amount_match.group(1))
                            prize['prize_value']['currency'] = raw_value.replace(amount_match.group(1), '').strip()
                        else:
                            prize['prize_value']['amount'] = 0.0
                            prize['prize_value']['currency'] = str(raw_value)
                    except:
                        prize['prize_value']['amount'] = 0.0
                        prize['prize_value']['currency'] = str(raw_value)

            # Initialize prize delivery system
            from utils.prize_delivery_system import PrizeDeliverySystem
            prize_delivery = PrizeDeliverySystem(self.bot)

            # Use the comprehensive prize delivery system
            success = await prize_delivery.deliver_prize(
                user_id=user_id,
                guild_id=guild_id,
                prize_data=prize,
                lootbox_id=prize.get('lootbox_id'),
                prize_id=prize.get('id')
            )

            # Fallback to original system if delivery fails
            if not success:
                await self.fallback_prize_award(user_id, guild_id, prize)

        except Exception as e:
            print(f"❌ Error in comprehensive prize delivery: {e}")
            # Fallback to original system
            await self.fallback_prize_award(user_id, guild_id, prize)

    async def fallback_prize_award(self, user_id: int, guild_id: int, prize: dict):
        """Fallback prize awarding system"""
        if prize['prize_type'] == 'currency':
            from utils.fake_currency_system import FakeCurrencySystem
            fake_currency = FakeCurrencySystem()

            prize_data = prize['prize_value']
            currency_type = prize_data.get('currency', self.get_primary_currency_code())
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
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE lootbox_daily_limits 
            SET opens_today = opens_today + 1
            WHERE user_id = %s AND guild_id = %s AND lootbox_id = %s
        ''', (user_id, guild_id, lootbox_id))

        conn.commit()
        conn.close()

    def hex_to_rgb(self, hex_color) -> tuple:
        """Convert hex color to RGB tuple"""
        if isinstance(hex_color, int):
            # Handle integer color values (Discord color format)
            return ((hex_color >> 16) & 0xFF, (hex_color >> 8) & 0xFF, hex_color & 0xFF)
        elif isinstance(hex_color, str):
            # Handle hex string format
            hex_color = hex_color.lstrip('#')
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        else:
            # Fallback to white if unknown format
            return (255, 255, 255)

    async def create_result_embed(self, user: discord.Member, lootbox_config: dict, 
                                 prize: dict, cost_paid: float) -> discord.Embed:
        """Create the result embed showing what the user won"""
        rarity_info = self.rarities[prize['rarity']]

        # Initialize currency config with guild_id
        from utils.currency_config import CurrencyConfig
        currency_config = CurrencyConfig()
        currency_name = currency_config.get_currency_name(user.guild.id)
        currency_symbol = '$'  # Text symbol only, no emojis

        embed = discord.Embed(
            title=f"Opened: {lootbox_config['name']}",
            description=f"**{user.mention}** opened a lootbox and received:",
            color=rarity_info['color']
        )

        # Prize information
        embed.add_field(
            name=f"{prize['name']} ({rarity_info['name']})",
            value=prize['description'] or "No description",
            inline=False
        )

        # Cost information
        embed.add_field(
            name="Cost Paid",
            value=f"{cost_paid:.8f} {currency_name}",
            inline=True
        )

        # Rarity information
        embed.add_field(
            name="Rarity",
            value=f"{rarity_info['name']} ({rarity_info['chance']:.1f}%)",
            inline=True
        )

        # Prize value
        prize_value = json.loads(prize['prize_value']) if isinstance(prize['prize_value'], str) else prize['prize_value']
        if prize['prize_type'] == 'currency':
            embed.add_field(
                name="Prize Value",
                value=f"{prize_value['amount']:.8f} {currency_name}",
                inline=True
            )
        elif prize['prize_type'] == 'role':
            embed.add_field(
                name="Role Reward",
                value=f"<@&{prize_value['role_id']}>",
                inline=True
            )
        elif prize['prize_type'] == 'item':
            embed.add_field(
                name="Item Reward",
                value=prize_value.get('description', 'Special item'),
                inline=True
            )
        elif prize['prize_type'] == 'nothing':
            embed.add_field(
                name="Better Luck Next Time",
                value="No prize this time, but keep trying!",
                inline=True
            )

        # Custom image
        if prize.get('custom_image_url'):
            embed.set_thumbnail(url=prize['custom_image_url'])
        elif lootbox_config.get('custom_image_url'):
            embed.set_thumbnail(url=lootbox_config['custom_image_url'])
        else:
            # Fallback lootbox thumbnail
            embed.set_thumbnail(url="https://i.ibb.co/gsSdmWb/C1-removebg-preview.png")

        embed.set_footer(text=f"Opened at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        return embed

    def _make_json_serializable(self, obj):
        """Convert objects to JSON-serializable format"""
        from datetime import datetime, date
        from decimal import Decimal
        import uuid
        
        if obj is None:
            return None
        elif isinstance(obj, (datetime, date)):
            return obj.isoformat()
        elif isinstance(obj, Decimal):
            return float(obj)
        elif isinstance(obj, uuid.UUID):
            return str(obj)
        elif isinstance(obj, bytes):
            return obj.decode('utf-8', errors='ignore')
        elif isinstance(obj, dict):
            # Skip animation_gif to preserve bytes data
            return {str(k): self._make_json_serializable(v) if k != 'animation_gif' else v for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [self._make_json_serializable(item) for item in obj]
        elif hasattr(obj, '__dict__'):
            return self._make_json_serializable(obj.__dict__)
        elif isinstance(obj, (str, int, float, bool)):
            return obj
        else:
            # For any other type, convert to string
            return str(obj)

    async def record_opening(self, user_id: int, guild_id: int, lootbox_id: int, 
                           prize_id: int, cost_paid: float, result_data: dict):
        """Record a lootbox opening in the database"""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        try:
            # Make result_data JSON serializable
            serializable_result_data = self._make_json_serializable(result_data)
            
            # Validate JSON serialization
            json_string = json.dumps(serializable_result_data)
            
            # Test deserialization to ensure it's valid
            json.loads(json_string)
            
            # Record the opening
            cursor.execute('''
                INSERT INTO lootbox_history 
                (user_id, guild_id, lootbox_id, prize_id, cost_paid, result_data)
                VALUES (%s, %s, %s, %s, %s, %s)
            ''', (user_id, guild_id, lootbox_id, prize_id, cost_paid, json_string))

            # Update daily limit
            cursor.execute('''
                UPDATE lootbox_daily_limits 
                SET opens_today = opens_today + 1
                WHERE user_id = %s AND guild_id = %s AND lootbox_id = %s
            ''', (user_id, guild_id, lootbox_id))

            conn.commit()
            
        except json.JSONDecodeError as e:
            print(f"JSON serialization error: {e}")
            print(f"Problematic data: {result_data}")
            # Store without result_data to avoid breaking the system
            cursor.execute('''
                INSERT INTO lootbox_history 
                (user_id, guild_id, lootbox_id, prize_id, cost_paid, result_data)
                VALUES (%s, %s, %s, %s, %s, %s)
            ''', (user_id, guild_id, lootbox_id, prize_id, cost_paid, '{}'))
            
            cursor.execute('''
                UPDATE lootbox_daily_limits 
                SET opens_today = opens_today + 1
                WHERE user_id = %s AND guild_id = %s AND lootbox_id = %s
            ''', (user_id, guild_id, lootbox_id))
            
            conn.commit()
            
        except Exception as e:
            print(f"Database error in record_opening: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    async def get_user_history(self, user_id: int, guild_id: int, limit: int = 10) -> List[dict]:
        """Get user's lootbox opening history"""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        cursor.execute('''
            SELECT h.*, l.name as lootbox_name, p.name as prize_name, p.rarity
            FROM lootbox_history h
            JOIN lootbox_configs l ON h.lootbox_id = l.id
            LEFT JOIN lootbox_prizes p ON h.prize_id = p.id
            WHERE h.user_id = %s AND h.guild_id = %s
            ORDER BY h.opened_at DESC
            LIMIT %s
        ''', (user_id, guild_id, limit))

        rows = cursor.fetchall()
        conn.close()

        history = []
        for row in rows:
            # Safe JSON parsing for result_data
            try:
                result_data = json.loads(row[7]) if row[7] else {}
            except json.JSONDecodeError as e:
                print(f"JSON parsing error in history for row {row[0]}: {e}")
                result_data = {}
            
            history.append({
                'id': row[0],
                'user_id': row[1],
                'guild_id': row[2],
                'lootbox_id': row[3],
                'prize_id': row[4],
                'opened_at': row[5].isoformat() if row[5] else None,
                'cost_paid': row[6],
                'result_data': result_data,
                'lootbox_name': row[8],
                'prize_name': row[9],
                'prize_rarity': row[10]
            })

        return history