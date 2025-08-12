import discord
import asyncio
import random
import json
import sqlite3
import psycopg2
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

        # Initialize animation theme manager
        from .animation_themes import AnimationThemeManager
        self.theme_manager = AnimationThemeManager()

        # Initialize 60-second aggressive cache cleaning system
        self.cache_clean_task = None
        self.ai_artwork_cache = {}
        self.animation_cache = {}
        self.last_cache_clean = datetime.now()
        self.cache_clean_interval = 60  # 60 seconds as requested

        # Rarity configuration with colors and chances (Balanced odds for exciting gameplay)
        self.rarities = {
            'common': {'color': 0x808080, 'chance': 50.0, 'name': 'Common', 'glow': '#808080'},
            'uncommon': {'color': 0x00ff00, 'chance': 30.0, 'name': 'Uncommon', 'glow': '#00ff00'},
            'rare': {'color': 0x0099ff, 'chance': 15.0, 'name': 'Rare', 'glow': '#0099ff'},
            'epic': {'color': 0x9933ff, 'chance': 3.5, 'name': 'Epic', 'glow': '#9933ff'},
            'legendary': {'color': 0xff9900, 'chance': 1.0, 'name': 'Legendary', 'glow': '#ff9900'},
            'mythic': {'color': 0xff0066, 'chance': 0.5, 'name': 'Mythic', 'glow': '#ff0066'}
        }

        # High-quality animation settings for crisp visuals and smooth animation
        self.spin_duration = 7.0  # 7 seconds for perfect timing
        self.spin_frames = 80  # Higher frame count for ultra-smooth animation
        self.reel_width = 1000  # Increased width for better quality
        self.reel_height = 250   # Increased height for better quality
        self.item_width = 140    # Larger item width for better artwork display
        self.item_spacing = 15   # More spacing for cleaner look
        self.item_height = self.reel_height - 50

        # Enhanced background and border settings
        self.background_padding = 80  # Extra padding to show more background
        self.total_width = self.reel_width + (self.background_padding * 2)
        self.total_height = self.reel_height + (self.background_padding * 2)
        self.border_width = 4  # Improved border thickness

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

        # Cache cleaning will be started later when event loop is available
        self.cache_clean_started = False

        # Try to start cache cleaning if event loop is available
        try:
            self.start_cache_cleaning()
        except RuntimeError:
            # No event loop available yet, will start later
            pass

    def _safe_json_loads(self, json_str):
        """Safely parse JSON string with error handling"""
        try:
            if not json_str:
                return {}

            # Ensure we're working with a string
            if not isinstance(json_str, str):
                json_str = str(json_str)

            # Handle cases where the string might have extra characters
            json_str = json_str.strip()

            # If it starts with a quote, try to find where the JSON ends
            if json_str.startswith('"') and json_str.count('"') >= 2:
                # Find the end of the first quoted string
                end_quote = json_str.find('"', 1)
                if end_quote > 0:
                    json_str = json_str[1:end_quote]

            return json.loads(json_str)
        except (json.JSONDecodeError, ValueError) as e:
            print(f"JSON parsing error: {e}")
            print(f"Raw string: {repr(json_str)}")
            # Return empty dict as fallback
            return {}

    def get_db_connection(self):
        """Get PostgreSQL database connection with proper error handling"""
        try:
            database_url = os.environ.get('DATABASE_URL')
            if not database_url:
                raise Exception("DATABASE_URL not configured")
            return psycopg2.connect(database_url)
        except Exception as e:
            print(f"Database connection error: {e}")
            return None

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
        try:
            if self.cache_clean_task is None and not self.cache_clean_started:
                # Create the task but don't await it here
                loop = asyncio.get_event_loop()
                self.cache_clean_task = loop.create_task(self.cache_clean_loop())
                self.cache_clean_started = True
        except RuntimeError:
            # No event loop available, skip cache cleaning for now
            pass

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

    def create_vignette_overlay(self, width: int, height: int) -> Image.Image:
        """Create a subtle vignette overlay for the background theme"""
        # Create a transparent image for the vignette
        vignette = Image.new('RGBA', (width, height), (0, 0, 0, 0))

        # Calculate the center and maximum radius
        center_x, center_y = width // 2, height // 2
        max_radius = min(width, height) // 2

        # Create a radial gradient for the vignette effect
        for y in range(height):
            for x in range(width):
                # Calculate distance from center
                distance = ((x - center_x) ** 2 + (y - center_y) ** 2) ** 0.5

                # Calculate vignette strength (stronger at edges)
                if distance <= max_radius * 0.6:
                    # No vignette in the center area
                    alpha = 0
                else:
                    # Gradually increase vignette towards edges
                    vignette_strength = min(1.0, (distance - max_radius * 0.6) / (max_radius * 0.4))
                    alpha = int(25 * vignette_strength)  # Very subtle vignette

                # Set the pixel with calculated alpha
                if alpha > 0:
                    vignette.putpixel((x, y), (0, 0, 0, alpha))

        return vignette

    def ease_out_quart(self, t: float) -> float:
        """Enhanced easing function for smoother animation"""
        return 1 - (1 - t) ** 4

    def init_database(self):
        """Initialize the lootbox system database"""
        import psycopg2
        import logging
        logger = logging.getLogger(__name__)

        # Use PostgreSQL with proper error handling
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            logger.warning("DATABASE_URL not set, lootbox system will use fallback")
            return
        self.database_url = database_url # Store for later use

        try:
            conn = psycopg2.connect(database_url)
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            return
        cursor = conn.cursor()

        # Lootbox configurations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lootbox_configs (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                cost_currency TEXT DEFAULT 'free',
                cost_amount DECIMAL(15,8) DEFAULT 0.0,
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
                rarity TEXT NOT NULL CHECK (rarity IN ('common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic')),
                prize_type TEXT NOT NULL,  -- 'currency', 'role', 'item', 'nothing'
                prize_value TEXT,  -- JSON data for the prize
                custom_image_url TEXT,
                artwork_path TEXT,
                weight REAL DEFAULT 1.0,
                enabled BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id) ON DELETE CASCADE
            )
        ''')

        # Add missing columns if they don't exist
        cursor.execute('''
            ALTER TABLE lootbox_prizes 
            ADD COLUMN IF NOT EXISTS card_border_color TEXT DEFAULT '#FFFFFF'
        ''')
        cursor.execute('''
            ALTER TABLE lootbox_prizes 
            ADD COLUMN IF NOT EXISTS card_background_color TEXT DEFAULT '#1a1a1a'
        ''')
        cursor.execute('''
            ALTER TABLE lootbox_prizes 
            ADD COLUMN IF NOT EXISTS prize_image_url TEXT
        ''')
        cursor.execute('''
            ALTER TABLE lootbox_prizes 
            ADD COLUMN IF NOT EXISTS animation_effect TEXT DEFAULT 'glow'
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
                cost_paid DECIMAL(15,8),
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

        # Add rarity column if it doesn't exist (migration)
        try:
            cursor.execute('''
                ALTER TABLE lootboxes 
                ADD COLUMN IF NOT EXISTS rarity VARCHAR(20) DEFAULT 'common'
            ''')
            logger.info("✅ Added rarity column to lootboxes table")
        except Exception as e:
            logger.info(f"ℹ️ Rarity column already exists or migration failed: {e}")

        conn.commit()
        cursor.close()
        conn.close()
        logger.info("✅ Lootbox system database initialized successfully")

    async def create_lootbox(self, guild_id: int, name: str, description: str, creator_id: int, 
                           cost_currency: str = "free", cost_amount: float = 0.0,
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

    async def create_lootbox_simple(self, guild_id: int, name: str, cost_amount: float = 0.0, 
                                  cost_currency: str = "free", daily_limit: int = 10) -> bool:
        """Create a simple lootbox for admin commands - ALL LOOTBOXES ARE FREE"""
        try:
            # Force all lootboxes to be FREE as requested
            cost_amount = 0.0
            cost_currency = "free"

            lootbox_id = await self.create_lootbox(
                guild_id=guild_id,
                name=name,
                description=f"Free lootbox: {name}",
                creator_id=0,  # System created
                cost_currency=cost_currency,
                cost_amount=cost_amount,
                max_daily_opens=daily_limit
            )

            logger.info(f"✅ Created FREE lootbox '{name}' for guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Error creating simple lootbox: {e}")
            return False

    async def delete_lootbox_simple(self, guild_id: int, name: str) -> bool:
        """Delete a lootbox by name"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            cursor.execute('''
                DELETE FROM lootbox_configs 
                WHERE guild_id = %s AND LOWER(TRIM(name)) = LOWER(%s)
            ''', (guild_id, name.strip()))

            if cursor.rowcount == 0:
                cursor.close()
                conn.close()
                return False  # Lootbox doesn't exist

            conn.commit()
            cursor.close()
            conn.close()

            logger.info(f"✅ Deleted lootbox '{name}' for guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Error deleting lootbox: {e}")
            return False

    async def grant_daily_free_opens(self, user_id: int, guild_id: int, amount: int = 10) -> bool:
        """Grant daily free lootbox opens to a user"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            # Create table if it doesn't exist
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_daily_opens (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    free_opens_remaining INTEGER DEFAULT 0,
                    date_granted DATE DEFAULT CURRENT_DATE,
                    UNIQUE(user_id, guild_id, date_granted)
                )
            ''')

            # Check if user already has free opens for today
            from datetime import date
            today = date.today()

            cursor.execute('''
                INSERT INTO user_daily_opens (user_id, guild_id, free_opens_remaining, date_granted)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (user_id, guild_id, date_granted)
                DO UPDATE SET free_opens_remaining = %s
            ''', (user_id, guild_id, amount, today, amount))

            conn.commit()
            cursor.close()
            conn.close()

            logger.info(f"✅ Granted {amount} free opens to user {user_id} in guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Error granting daily free opens: {e}")
            return False

    async def get_lootbox_config(self, guild_id: int, name: str) -> Optional[dict]:
        """Get lootbox configuration with case-insensitive search"""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        # Strip whitespace and ensure case-insensitive matching
        name = name.strip()
        
        # Use the REAL lootboxes table, not lootbox_configs
        cursor.execute('''
            SELECT id, guild_id, name, description, cost_amount, cost_currency, 
                   max_daily_opens, enabled, rarity, created_at
            FROM lootboxes 
            WHERE guild_id = %s AND LOWER(TRIM(name)) = LOWER(%s) AND enabled = TRUE
        ''', (guild_id, name))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'id': result[0],
                'guild_id': result[1], 
                'name': result[2],
                'description': result[3],
                'cost_amount': result[4] or 0.0,
                'cost_currency': result[5] or 'free',
                'max_daily_opens': result[6] or 10,
                'enabled': result[7],
                'rarity': result[8] or 'common',
                'created_at': result[9]
            }
        return None

    async def get_guild_lootboxes(self, guild_id: int) -> List[dict]:
        """Get all lootboxes for a guild with proper error handling"""
        import psycopg2

        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            # Use the REAL lootboxes table without the non-existent lootbox_prizes join
            cursor.execute('''
                SELECT id, guild_id, name, description, cost_amount, cost_currency, 
                       created_at, rarity, max_daily_opens, enabled
                FROM lootboxes 
                WHERE guild_id = %s AND enabled = TRUE
                ORDER BY name
            ''', (guild_id,))

            rows = cursor.fetchall()

            conn.close()

            if not rows:
                return []  # Return empty list instead of None

            lootboxes = []
            for row in rows:
                if not row:
                    continue

                # Direct mapping from the query result - order matters!
                # SELECT id, guild_id, name, description, cost_amount, cost_currency, 
                #        created_at, rarity, max_daily_opens, enabled
                try:
                    safe_lootbox = {
                        'id': row[0],
                        'guild_id': row[1],
                        'name': row[2] or 'Unknown Lootbox',
                        'description': row[3] or 'No description available',
                        'cost_amount': row[4] or 0.0,
                        'cost_currency': row[5] or 'free',
                        'created_at': row[6].isoformat() if row[6] and hasattr(row[6], 'isoformat') else str(row[6]) if row[6] else None,
                        'rarity': row[7] or 'common',
                        'max_daily_opens': row[8] or 10,
                        'enabled': row[9] if row[9] is not None else True,
                        'custom_image_url': None,  # Not in current schema
                        'animation_style': 'horizontal_spin',  # Default value
                        'created_by': 0,  # Not in current schema
                        'prize_count': 0  # We'll calculate this separately if needed
                    }

                    lootboxes.append(safe_lootbox)

                except Exception as row_error:
                    print(f"Error processing lootbox row: {row_error}")
                    continue

            return lootboxes

        except Exception as e:
            print(f"Error getting guild lootboxes: {e}")
            return []  # Return empty list instead of None on error

    async def get_lootbox_prizes(self, lootbox_id: int) -> List[dict]:
        """Get all prizes for a lootbox from the REAL lootbox_items table"""
        import psycopg2

        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            # Query the REAL lootbox_items table - but we need to find the connection
            # First get the lootbox info to find guild_id
            cursor.execute('SELECT guild_id FROM lootboxes WHERE id = %s', (lootbox_id,))
            lootbox_result = cursor.fetchone()
            if not lootbox_result:
                conn.close()
                return []
            
            guild_id = lootbox_result[0]

            # Get all items for this guild - since lootbox_items doesn't have lootbox_id FK
            cursor.execute('''
                SELECT id, guild_id, item_name, item_type, rarity, value, description, 
                       image_url, drop_rate, is_active, created_at
                FROM lootbox_items 
                WHERE guild_id = %s AND is_active = TRUE
                ORDER BY rarity, drop_rate DESC
            ''', (guild_id,))

            results = cursor.fetchall()
            conn.close()

            if not results:
                return []

            prizes = []
            for result in results:
                if not result:
                    continue

                # Map lootbox_items to expected prize format
                safe_prize = {
                    'id': result[0],
                    'lootbox_id': lootbox_id,  # Assign to current lootbox
                    'name': result[2] or 'Unknown Prize',
                    'description': result[6] or 'No description',
                    'rarity': result[4] or 'common',
                    'prize_type': result[3] or 'currency',  # item_type as prize_type
                    'prize_value': {
                        'amount': result[5] if result[5] else 1,  # value as amount
                        'currency': 'currency' if result[3] == 'currency' else result[3]
                    },
                    'custom_image_url': result[7],
                    'artwork_path': None,
                    'weight': float(result[8]) if result[8] else 1.0,  # drop_rate as weight
                    'enabled': result[9] if result[9] is not None else True,
                    'created_at': result[10].isoformat() if result[10] and hasattr(result[10], 'isoformat') else str(result[10]) if result[10] else None
                }

                prizes.append(safe_prize)

            print(f"DEBUG: Found {len(prizes)} prizes for lootbox {lootbox_id} in guild {guild_id}")
            return prizes

        except Exception as e:
            print(f"Error in get_lootbox_prizes: {e}")
            import traceback
            traceback.print_exc()
            return []

    async def check_daily_limit(self, user_id: int, guild_id: int, lootbox_id: int) -> Tuple[int, int]:
        """Check user's daily opens for a lootbox. Returns (opens_today, max_opens)"""
        from datetime import datetime, date
        import psycopg2

        conn = None
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            if not conn:
                print(f"DEBUG: No database connection for check_daily_limit")
                return 0, 10  # Default values
            
            # Set autocommit to avoid transaction issues
            conn.autocommit = True
            cursor = conn.cursor()

            # Get max opens from lootbox config
            cursor.execute('SELECT max_daily_opens FROM lootboxes WHERE id = %s', (lootbox_id,))
            result = cursor.fetchone()
            if not result or result[0] is None:
                print(f"DEBUG: No lootbox config found for ID {lootbox_id}")
                return 0, 10  # Default values
            max_opens = result[0] if result[0] is not None else 10

            # Check today's opens
            cursor.execute('''
                SELECT opens_today FROM lootbox_daily_limits 
                WHERE user_id = %s AND guild_id = %s AND lootbox_id = %s 
                AND last_reset_date = CURRENT_DATE
            ''', (user_id, guild_id, lootbox_id))

            result = cursor.fetchone()
            if result and result[0] is not None:
                opens_today = result[0]
            else:
                opens_today = 0
                # Insert new record with proper upsert logic
                try:
                    # First try to update existing record
                    cursor.execute('''
                        UPDATE lootbox_daily_limits 
                        SET opens_today = 0, last_reset_date = CURRENT_DATE
                        WHERE user_id = %s AND guild_id = %s AND lootbox_id = %s
                    ''', (user_id, guild_id, lootbox_id))
                    
                    # If no rows were updated, insert a new record
                    if cursor.rowcount == 0:
                        cursor.execute('''
                            INSERT INTO lootbox_daily_limits 
                            (user_id, guild_id, lootbox_id, opens_today, last_reset_date)
                            VALUES (%s, %s, %s, %s, CURRENT_DATE)
                        ''', (user_id, guild_id, lootbox_id, opens_today))
                        print(f"DEBUG: Created new daily limit record for user {user_id}, lootbox {lootbox_id}")
                    else:
                        print(f"DEBUG: Reset existing daily limit record for user {user_id}, lootbox {lootbox_id}")
                        
                except psycopg2.Error as db_error:
                    print(f"DEBUG: Database error in check_daily_limit: {db_error}")
                    # If there's still an error, just proceed with default values
                    pass

            return opens_today if opens_today is not None else 0, max_opens if max_opens is not None else 10

        except Exception as e:
            print(f"Error in check_daily_limit: {e}")
            return 0, 10  # Safe default values
        finally:
            if conn:
                conn.close()

    async def reset_daily_limit(self, user_id: int, guild_id: int, lootbox_id: int = None) -> bool:
        """Reset user's daily lootbox limit(s). If lootbox_id is None, resets all lootboxes."""
        import psycopg2
        
        conn = None
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            if not conn:
                return False
            
            # Set autocommit to avoid transaction issues
            conn.autocommit = True
            cursor = conn.cursor()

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

            return True

        except Exception as e:
            print(f"Error resetting daily limit: {e}")
            return False
        finally:
            if conn:
                conn.close()

    async def select_prize(self, lootbox_id: int, user_id: int = None, guild_id: int = None) -> Optional[dict]:
        """Select a prize using properly normalized rarity distribution"""
        try:
            prizes = await self.get_lootbox_prizes(lootbox_id)

            if not prizes or len(prizes) == 0:
                print(f"Warning: No prizes found for lootbox_id {lootbox_id}")
                return None

            # First, determine the rarity based on configured chances
            # Apply advanced dynamic odds if user provided and advanced effects available
            try:
                if user_id and hasattr(self, 'advanced_effects') and self.advanced_effects:
                    base_rarity_chances = {rarity: self.rarities[rarity]['chance'] for rarity in self.rarities}
                    modified_chances = self.advanced_effects.calculate_dynamic_odds(user_id, guild_id, base_rarity_chances)
                    rarity_weights = modified_chances
                else:
                    rarity_weights = {rarity: self.rarities[rarity]['chance'] for rarity in self.rarities}
            except Exception as e:
                print(f"Error calculating dynamic odds: {e}")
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
            if user_id and selected_prize and hasattr(self, 'advanced_effects') and self.advanced_effects:
                is_rare = selected_prize['rarity'] in ['rare', 'epic', 'legendary', 'mythic']
                self.advanced_effects.update_user_streak(user_id, is_rare)

            # Make selected prize JSON serializable to prevent datetime errors
            if selected_prize:
                selected_prize = self._make_json_serializable(selected_prize)

            return selected_prize

        except Exception as e:
            print(f"Error selecting prize: {e}")
            return None

    async def generate_spinning_animation(self, guild_id: int, lootbox_config: dict, 
                                        final_prize: dict, prizes: List[dict]) -> Tuple[List[bytes], bytes]:
        """Generate high-quality frames for the spinning lootbox animation with AI artwork"""
        print(f"DEBUG: generate_spinning_animation called with guild_id={guild_id}")

        # Store guild ID for banner access
        self.current_guild_id = guild_id

        # Get the active animation theme for this guild - this ensures themes work properly
        try:
            self._selected_theme = await self.theme_manager.get_random_theme_for_lootbox(guild_id)
            print(f"DEBUG: Selected animation theme: {self._selected_theme['name']}")
        except Exception as theme_error:
            print(f"DEBUG: Error selecting theme: {theme_error}")
            self._selected_theme = {
                'name': 'Default',
                'background_image': None,
                'background_image_url': None,
                'background_color': (25, 30, 40, 255)
            }

        # Ensure AI artwork exists for all prizes including final prize
        all_prizes = list(prizes)
        if final_prize not in all_prizes:
            all_prizes.append(final_prize)
        await self.ai_artwork.ensure_artwork_exists(guild_id, lootbox_config.get('id', 0), all_prizes)
        print(f"DEBUG: Ensured AI artwork exists for {len(all_prizes)} prizes")

        frames = []

        # Optimized item pool for better performance and quality
        reel_items = []
        for _ in range(60):  # Reduced items for better performance
            if random.random() < 0.08:  # 8% chance to show the final prize
                reel_items.append(final_prize)
            else:
                reel_items.append(random.choice(prizes))

        # Ensure final prize is at the winning position
        winning_position = 30  # Middle of the reel
        if winning_position < len(reel_items):
            reel_items[winning_position] = final_prize

        # Reduced frame count for faster animation generation
        frame_count = 35  # Reduced frames for faster generation while maintaining quality

        # Calculate the final position where the winning prize should be perfectly centered
        # The winning card center should align with the center line of the reel
        item_total_width = self.item_width + self.item_spacing
        center_line_position = self.reel_width // 2  # Center of the reel
        card_center_offset = self.item_width // 2  # Distance from card left edge to card center

        # Calculate offset so the winning card's center aligns with the center line
        # We want: winning_card_x + card_center_offset = center_line_position
        # Where: winning_card_x = reel_x + winning_position * item_total_width - offset
        # So: reel_x + winning_position * item_total_width - offset + card_center_offset = center_line_position
        # Therefore: offset = reel_x + winning_position * item_total_width + card_center_offset - center_line_position

        # But reel_x is added later in the frame creation, so we need to account for that
        # The actual formula is: offset = winning_position * item_total_width - (center_line_position - card_center_offset)
        final_offset = winning_position * item_total_width - (center_line_position - card_center_offset)

        # Make sure the offset is positive and reasonable
        reel_total_width = len(reel_items) * item_total_width
        # Ensure positive offset
        while final_offset < 0:
            final_offset += reel_total_width
        final_offset = final_offset % reel_total_width

        print(f"DEBUG: Final offset calculation: winning_position={winning_position}, item_total_width={item_total_width}, final_offset={final_offset}")
        print(f"DEBUG: Positioning values: center_line_position={center_line_position}, card_center_offset={card_center_offset}, reel_total_width={reel_total_width}")

        # Track total distance traveled for smooth motion
        total_distance = 0

        # Create animation phases: 25 frames spinning + 10 frames paused on winner with yellow highlight
        spin_frames = 25
        pause_frames = 10

        for frame in range(frame_count):
            # Calculate spin speed with improved easing
            if frame < spin_frames:
                # Spinning phase
                progress = frame / spin_frames
                is_spinning = True
            else:
                # Paused on winner phase
                progress = 1.0
                is_spinning = False

            if is_spinning:
                # Ultra-smooth five-phase animation for seamless experience
                if progress < 0.12:
                    # Initial acceleration phase - smoother start
                    speed_multiplier = 1.8 + (progress / 0.12) * 2.2  # Accelerate to 4.0x
                    eased_progress = progress / 0.12
                elif progress < 0.45:
                    # Fast spinning phase with consistent speed
                    speed_multiplier = 4.0  # Faster consistent speed
                    eased_progress = 0.12 + (progress - 0.12) * 0.33
                elif progress < 0.75:
                    # Gradual deceleration phase
                    decel_progress = (progress - 0.45) / 0.3
                    # Ultra-smooth deceleration curve
                    speed_multiplier = 4.0 * (1 - decel_progress * 0.65)  # Slow down to 1.4x
                    eased_progress = 0.45 + decel_progress * 0.3
                elif progress < 0.92:
                    # Fine deceleration phase
                    fine_decel_progress = (progress - 0.75) / 0.17
                    # Smooth transition to final phase
                    speed_multiplier = 1.4 * (1 - fine_decel_progress * 0.8)  # Slow to 0.28x
                    eased_progress = 0.75 + fine_decel_progress * 0.17
                else:
                    # Final precision landing phase - ultra-smooth
                    land_progress = (progress - 0.92) / 0.08
                    # Ultra-smooth exponential ease-out
                    ease_curve = 1 - (1 - land_progress) ** 6
                    speed_multiplier = 0.28 * (1 - ease_curve)  # Nearly stop
                    eased_progress = 0.92 + land_progress * 0.08
            else:
                # Paused on winner - no movement
                speed_multiplier = 0.0
                eased_progress = 1.0

            # Calculate movement distance for this frame
            if is_spinning:
                if progress < 0.94:
                    # Normal spinning motion with ultra-smooth velocity
                    distance_increment = 35 * speed_multiplier
                    total_distance += distance_increment
                    offset = total_distance % (len(reel_items) * item_total_width)
                else:
                    # Final phase - ultra-precise positioning to winning position
                    land_progress = (progress - 0.94) / 0.06
                    # Ultra-smooth septic ease-out for perfect landing
                    ease_curve = 1 - (1 - land_progress) ** 7

                    # Calculate current spinning position
                    current_offset = total_distance % (len(reel_items) * item_total_width)

                    # Find the closest path to the winning position with pixel-perfect accuracy
                    target_offset = final_offset

                    # Calculate the shortest path (considering wrapping)
                    diff = target_offset - current_offset
                    reel_total_width = len(reel_items) * item_total_width

                    # Normalize the difference to find the shortest path
                    if diff > reel_total_width / 2:
                        diff -= reel_total_width
                    elif diff < -reel_total_width / 2:
                        diff += reel_total_width

                    # Ultra-smooth interpolation to final position
                    offset = current_offset + (diff * ease_curve)
            else:
                # Paused on winner - force winning card to center position
                # Calculate the offset needed to center the winning card
                reel_items_count = len(reel_items)
                winning_card_position = None

                # Find the actual winning card position in the reel
                for i, item in enumerate(reel_items):
                    if item.get('id') == final_prize.get('id'):
                        winning_card_position = i
                        break

                if winning_card_position is not None:
                    # Use the precalculated final_offset instead of recalculating
                    offset = final_offset
                    print(f"DEBUG: Pause phase - using final offset {offset} to center winning card at position {winning_card_position}")
                else:
                    # Fallback to calculated final_offset
                    offset = final_offset
                    print(f"DEBUG: Pause phase - using fallback offset {offset}")

            frame_image = await self.create_reel_frame(reel_items, offset, progress, self.current_guild_id, lootbox_config.get('id', 0), final_prize, frame)
            frames.append(frame_image)

        # Generate final screenshot when animation ends with winning card highlighted
        print(f"DEBUG: Creating final screenshot for prize: {final_prize['name']}")
        final_screenshot = await self.create_final_screenshot(reel_items, final_offset, final_prize, self.current_guild_id, lootbox_config.get('id', 0))
        print(f"DEBUG: Final screenshot created, size: {len(final_screenshot)} bytes")

        # Create animated GIF from frames
        print(f"DEBUG: Creating animated GIF from {len(frames)} frames...")
        animated_gif = await self.create_animated_gif(frames)
        print(f"DEBUG: Animated GIF created, size: {len(animated_gif)} bytes")

        return frames, animated_gif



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
                new_width = orig_width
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

    async def create_reel_frame(self, items: List[dict], offset: float, progress: float, guild_id: int = 0, lootbox_id: int = 0, winning_prize: dict = None, frame_number: int = 0) -> bytes:
        """Create a single frame of the spinning reel with enhanced background display"""
        # DEBUG: Check winning_prize parameter
        print(f"DEBUG: create_reel_frame called with winning_prize: {winning_prize is not None}, progress: {progress}")
        if winning_prize:
            print(f"DEBUG: winning_prize details: {winning_prize.get('name', 'Unknown')} (ID: {winning_prize.get('id', 'None')})")

        # Get the active animation theme for this guild
        try:
            active_theme = await self.theme_manager.get_active_theme(guild_id)
            self._animation_theme = active_theme
            print(f"DEBUG: Using active theme: {self._animation_theme['name']}")
        except Exception as theme_error:
            print(f"DEBUG: Error getting active theme: {theme_error}")
            # Fallback if no theme is set
            self._animation_theme = {
                'name': 'Default',
                'background_image': None,
                'background_image_url': None,
                'background_color': (25, 30, 40, 255)
            }
            print(f"DEBUG: Using fallback theme: {self._animation_theme['name']}")

        # Use cached background to avoid repeated downloads during the same animation
        cache_key = f"bg_{guild_id}_{self._animation_theme.get('name', 'default')}"
        if not hasattr(self, '_cached_backgrounds'):
            self._cached_backgrounds = {}

        if cache_key not in self._cached_backgrounds:
            # Create and cache the background image
            self._cached_backgrounds[cache_key] = Image.new('RGBA', (self.total_width, self.total_height), (0, 0, 0, 0))

            # Apply background theme with fallback handling
            try:
                # Check for background image using multiple possible keys
                background_url = self._animation_theme.get('background_image_url') or self._animation_theme.get('background_image')

                if background_url and background_url.strip():
                    print(f"DEBUG: Downloading and caching background image: {background_url}")
                    # Download and apply background image to full canvas
                    background_img = await self.theme_manager.download_background_image(
                        background_url, 
                        (self.total_width, self.total_height)
                    )
                    if background_img:
                        print(f"DEBUG: Background image downloaded successfully, size: {background_img.size}")

                        # Enhance saturation
                        from PIL import ImageEnhance
                        enhancer = ImageEnhance.Color(background_img)
                        background_img = enhancer.enhance(1.4)  # Increase saturation by 40%

                        # Add subtle gaussian blur
                        from PIL import ImageFilter
                        background_img = background_img.filter(ImageFilter.GaussianBlur(radius=0.8))

                        self._cached_backgrounds[cache_key].paste(background_img, (0, 0))

                        # Apply lighter overlay for better readability while showing more background
                        overlay_color = self._animation_theme.get('background_color', (25, 30, 40, 255))
                        if isinstance(overlay_color, str):
                            overlay_color = self.theme_manager.parse_color(overlay_color)
                        overlay = Image.new('RGBA', (self.total_width, self.total_height), 
                                          overlay_color[:3] + (int(255 * 0.3),))  # Reduced opacity
                        self._cached_backgrounds[cache_key] = Image.alpha_composite(self._cached_backgrounds[cache_key], overlay)

                        # Add subtle vignette effect around the edges
                        vignette = self.create_vignette_overlay(self.total_width, self.total_height)
                        self._cached_backgrounds[cache_key] = Image.alpha_composite(self._cached_backgrounds[cache_key], vignette)

                        print(f"DEBUG: Background image cached with enhanced saturation, subtle blur, and vignette")
                    else:
                        print(f"DEBUG: Background image download failed, using solid color fallback")
                        # Fallback to solid color
                        bg_color = self._animation_theme.get('background_color', (25, 30, 40, 255))
                        if isinstance(bg_color, str):
                            bg_color = self.theme_manager.parse_color(bg_color)
                        self._cached_backgrounds[cache_key].paste(Image.new('RGBA', (self.total_width, self.total_height), bg_color), (0, 0))
                else:
                    print(f"DEBUG: No background image configured, using solid color")
                    # Use solid color background
                    bg_color = self._animation_theme.get('background_color', (25, 30, 40, 255))
                    if isinstance(bg_color, str):
                        bg_color = self.theme_manager.parse_color(bg_color)
                    self._cached_backgrounds[cache_key].paste(Image.new('RGBA', (self.total_width, self.total_height), bg_color), (0, 0))

            except Exception as bg_error:
                print(f"DEBUG: Background theme application failed, using default: {bg_error}")
                # Complete fallback to default background
                self._cached_backgrounds[cache_key].paste(Image.new('RGBA', (self.total_width, self.total_height), (25, 30, 40, 255)), (0, 0))

        # Create frame using cached background
        img = self._cached_backgrounds[cache_key].copy()  # Copy the cached background instead of recreating it

        # Create the spinning reel area positioned inside the border
        reel_x = self.background_padding + 15  # Move reel inside the border
        reel_y = self.background_padding + 15  # Move reel inside the border

        draw = ImageDraw.Draw(img)

        # Draw items in the reel area FIRST (so they appear behind the indicators)
        for i, item in enumerate(items):
            item_x = reel_x + i * (self.item_width + self.item_spacing) - offset

            # Skip items that are off-screen (adjusted for reel area)
            if item_x < reel_x - self.item_width or item_x > reel_x + self.reel_width:
                continue

            await self.draw_item(draw, item, item_x, progress)

        # CRITICAL: Re-create the draw object to ensure indicators are drawn ON TOP
        # This is necessary because draw_item uses paste operations that overwrite previous drawing
        draw = ImageDraw.Draw(img)

        # Get active theme for indicators (ensure it's available)
        try:
            active_theme = await self.theme_manager.get_active_theme(guild_id)
            winning_color = active_theme['winning_indicator_color']
            border_color = active_theme['border_color']
        except Exception as theme_error:
            print(f"DEBUG: Failed to get active theme for indicators: {theme_error}")
            # Fallback theme for indicators
            active_theme = {
                'winning_indicator_color': (255, 215, 0),
                'border_color': (128, 128, 128)
            }
            winning_color = (255, 215, 0)  # Gold fallback
            border_color = (128, 128, 128)  # Gray fallback

        # Draw clean center line indicator like CS:GO ON TOP of cards (adjusted for reel position)
        center_x = reel_x + (self.reel_width // 2)

        if progress > 0.90:  # Gold line when animation is ending
            draw.line([(center_x, reel_y), (center_x, reel_y + self.reel_height)], 
                     fill=winning_color, width=4)
        else:
            # Subtle line during spinning
            draw.line([(center_x, reel_y), (center_x, reel_y + self.reel_height)], 
                     fill=border_color, width=3)

        # Enhanced winning card indicator - show indicator for the actual winning prize ON TOP
        if progress > 0.20 and winning_prize:  # Show indicator VERY early when slowing down
            print(f"DEBUG: ANIMATION FRAME - Looking for winning prize with ID: {winning_prize.get('id')} at progress {progress}")
            # Find the winning prize in the items list
            winning_prize_id = winning_prize.get('id')
            winning_card_index = -1
            
            # Find the winning card position
            for i, item in enumerate(items):
                if item.get('id') == winning_prize_id:
                    winning_card_index = i
                    break
            
            if winning_card_index >= 0:
                # Calculate winning card position
                winning_card_x = reel_x + winning_card_index * (self.item_width + self.item_spacing) - offset
                card_center = winning_card_x + (self.item_width // 2)
                distance_from_center = abs(card_center - center_x)
                print(f"DEBUG: Winning card at x={winning_card_x}, center={card_center}, distance_from_center={distance_from_center}")

                # ALWAYS show indicator during pause phase (progress = 1.0) regardless of distance
                # Also show if card is reasonably close to center during deceleration
                should_show_indicator = (progress >= 1.0) or (progress > 0.75) or (progress > 0.60 and distance_from_center < 1000) or (progress > 0.40 and distance_from_center < 500)
                print(f"DEBUG: Should show indicator: {should_show_indicator} (progress={progress}, distance={distance_from_center})")
                
                if should_show_indicator:
                    # Highlight winning card with golden glow
                    card_y = self.background_padding + 25
                    card_width = self.item_width - 10
                    card_height = self.reel_height - 50
                    
                    # Draw glowing border around winning card
                    glow_color = (255, 215, 0, 200)  # Golden glow
                    for glow_width in range(3, 0, -1):
                        glow_margin = glow_width + 1
                        draw.rounded_rectangle([
                            (winning_card_x + glow_margin, card_y + glow_margin),
                            (winning_card_x + card_width - glow_margin, card_y + card_height - glow_margin)
                        ], radius=12 - glow_margin, outline=glow_color, width=2)

                    # Draw prominent "WINNER!" banner - show when animation is nearly complete or stopped
                    # Updated logic: show during final phase when card is centered or when animation is paused
                    # Made more aggressive to ensure WINNER text always appears in final frames
                    if (progress >= 0.80 and distance_from_center < 200) or (progress >= 0.90) or (progress >= 1.0):  # Final phase OR completely stopped
                        print(f"DEBUG: ANIMATION FRAME - Drawing WINNER! banner at progress {progress} (center card)")
                        
                        # Calculate banner position - ABOVE the winning card
                        banner_height = 35
                        banner_y = max(5, card_y - banner_height - 10)  # Position banner above the card
                        banner_width = card_width
                        
                        # Always center the banner properly over the winning card
                        banner_x = winning_card_x  # Use the same x position as the winning card

                        # Draw banner background with proper bounds checking
                        try:
                            banner_fill = active_theme['winning_indicator_color']
                        except:
                            banner_fill = (255, 215, 0)  # Gold/yellow fallback

                        # Only adjust if banner would extend beyond total frame width, but keep it centered over card
                        if banner_x + banner_width > self.total_width:
                            # If banner extends beyond right edge, adjust left but keep centered over card
                            banner_x = max(winning_card_x, self.total_width - banner_width - 5)
                        
                        # Ensure banner y position is visible
                        banner_y = max(5, banner_y)

                        # Draw the banner background
                        draw.rounded_rectangle([
                            (banner_x, banner_y),
                            (banner_x + banner_width, banner_y + banner_height)
                        ], radius=8, fill=banner_fill)

                        # Draw banner text
                        try:
                            banner_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVu-Bold.ttf", 18)  # Bigger font
                        except:
                            banner_font = ImageFont.load_default()

                        banner_text = "WINNER!"
                        text_bbox = draw.textbbox((0, 0), banner_text, font=banner_font)
                        text_width = text_bbox[2] - text_bbox[0]
                        text_x = banner_x + (banner_width - text_width) // 2
                        text_y = banner_y + 6

                        # Draw text with shadow for visibility
                        draw.text((text_x + 2, text_y + 2), banner_text, fill=(0, 0, 0, 255), font=banner_font)
                        draw.text((text_x, text_y), banner_text, fill=(255, 255, 255, 255), font=banner_font)
                else:
                    print(f"DEBUG: Winning card too far from center: distance={distance_from_center}")
            else:
                print(f"DEBUG: Winning prize not found in items list")
        else:
            if not winning_prize:
                print(f"DEBUG: No winning prize provided")
            else:
                print(f"DEBUG: Progress {progress} not yet at threshold (0.20)")

        # Convert to bytes
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        return buffer.getvalue()

            for i, item in enumerate(items):
                if item.get('id') == winning_prize_id:
                    winning_card_index = i
                    print(f"DEBUG: Found winning prize at index {i} in items list")
                    break

            if winning_card_index >= 0:
                # Calculate winning card position
                winning_card_x = reel_x + winning_card_index * (self.item_width + self.item_spacing) - offset

                # Check if winning card is visible and close to center
                card_center = winning_card_x + (self.item_width // 2)
                distance_from_center = abs(card_center - center_x)
                print(f"DEBUG: Winning card at x={winning_card_x}, center={card_center}, distance_from_center={distance_from_center}")

                # ALWAYS show indicator during pause phase (progress = 1.0) regardless of distance
                # Also show if card is reasonably close to center during deceleration
                # SIMPLIFIED: Show indicator much more aggressively
                should_show_indicator = (progress >= 1.0) or (progress > 0.75) or (progress > 0.60 and distance_from_center < 1000) or (progress > 0.40 and distance_from_center < 500)
                print(f"DEBUG: Should show indicator: {should_show_indicator} (progress={progress}, distance={distance_from_center})")

                if should_show_indicator:
                    print(f"DEBUG: ANIMATION FRAME - Drawing yellow border for winning card! Progress: {progress}, Distance: {distance_from_center}")
                    # Calculate card dimensions for full border highlighting
                    card_width = self.item_width - 10
                    card_height = self.reel_height - 50
                    card_x = winning_card_x + 5
                    card_y = self.background_padding + 25

                    # Draw thick yellow border around the entire winning card
                    try:
                        border_color = active_theme['winning_indicator_color']  # Yellow/gold color
                        glow_color = active_theme['winning_indicator_color'][:3] + (255,)  # Full opacity
                    except:
                        # Fallback colors if active_theme is not available
                        border_color = (255, 215, 0)  # Gold/yellow
                        glow_color = (255, 215, 0, 255)  # Gold/yellow with opacity

                    border_width = 4 if progress > 0.90 else 3  # Thinner borders as requested

                    # Draw multiple border layers for bright yellow border with proper margins to prevent bleeding
                    border_margin = border_width // 2 + 2  # Proper margin calculation to stay within rounded corners
                    
                    for i in range(border_width):
                        draw.rounded_rectangle([
                            (card_x + border_margin, card_y + border_margin),
                            (card_x + card_width - border_margin, card_y + card_height - border_margin)
                        ], radius=12 - border_margin, outline=border_color, width=1)  # Proper border positioning

                    # Add outer glow around the card with proper margins
                    glow_margin = border_margin + 1
                    draw.rounded_rectangle([
                        (card_x + glow_margin, card_y + glow_margin),
                        (card_x + card_width - glow_margin, card_y + card_height - glow_margin)
                    ], radius=12 - glow_margin, outline=glow_color, width=2)  # Proper glow positioning

                    # Draw prominent "WINNER!" banner - show when animation is nearly complete or stopped
                    # Updated logic: show during final phase when card is centered or when animation is paused
                    # Made more aggressive to ensure WINNER text always appears in final frames
                    if (progress >= 0.80 and distance_from_center < 200) or (progress >= 0.90) or (progress >= 1.0):  # Final phase OR completely stopped
                        print(f"DEBUG: ANIMATION FRAME - Drawing WINNER! banner at progress {progress} (center card)")
                        banner_height = 30  # Taller banner
                        banner_y = card_y - banner_height - 8
                        banner_width = card_width
                        
                        # Always center the banner properly over the winning card
                        banner_x = card_x  # Use the same x position as the winning card

                        # Draw banner background with proper bounds checking
                        try:
                            banner_fill = active_theme['winning_indicator_color']
                        except:
                            banner_fill = (255, 215, 0)  # Gold/yellow fallback

                        # Only adjust if banner would extend beyond total frame width, but keep it centered over the card
                        if banner_x + banner_width > self.total_width:
                            # If banner extends beyond right edge, adjust left but keep centered over card
                            banner_x = max(card_x, self.total_width - banner_width - 5)
                        
                        # Ensure banner y position is visible
                        banner_y = max(5, banner_y)

                        # Draw the banner background
                        draw.rounded_rectangle([
                            (banner_x, banner_y),
                            (banner_x + banner_width, banner_y + banner_height)
                        ], radius=8, fill=banner_fill)

                        # Draw banner text
                        try:
                            banner_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVu-Bold.ttf", 18)  # Bigger font
                        except:
                            banner_font = ImageFont.load_default()

                        banner_text = "WINNER!"
                        text_bbox = draw.textbbox((0, 0), banner_text, font=banner_font)
                        text_width = text_bbox[2] - text_bbox[0]
                        text_x = banner_x + (banner_width - text_width) // 2
                        text_y = banner_y + 6

                        # Draw text with shadow for visibility
                        draw.text((text_x + 2, text_y + 2), banner_text, fill=(0, 0, 0, 255), font=banner_font)
                        draw.text((text_x, text_y), banner_text, fill=(255, 255, 255, 255), font=banner_font)
                else:
                    print(f"DEBUG: Winning card too far from center: distance={distance_from_center}")
            else:
                print(f"DEBUG: Winning prize not found in items list")
        else:
            if not winning_prize:
                print(f"DEBUG: No winning prize provided")
            else:
                print(f"DEBUG: Progress {progress} not yet at threshold (0.75)")

        # Keep animation clean and crisp like CS:GO - no blur or particles

        # No border around the spinning animation - clean look requested by user
        # Remove any internal borders from the animation area to prevent visual clutter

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
                card_img = await self.create_fallback_prize_card(final_prize, card_width, card_height, rarity, guild_id)
        except Exception as e:
            print(f"DEBUG: Error generating AI-enhanced card: {e}")
            # Create a fallback card with the prize information displayed
            card_img = await self.create_fallback_prize_card(final_prize, card_width, card_height, rarity, guild_id)

        # Place the prize card with perfect positioning (no outer border frame - only card border)
        img.paste(card_img, (card_x, card_y), card_img)

        # Add perfect vertical shine effect matching the button image exactly
        card_gleam = Image.new('RGBA', (card_width, card_height), (0, 0, 0, 0))
        gleam_draw = ImageDraw.Draw(card_gleam)

        # Create the exact same shine effect as the button image
        gleam_center_x = card_width // 2
        gleam_width = 40  # Width of the vertical shine band (similar to button)

        # Create gradient shine effect with light blue/white colors like the button
        for x_offset in range(-gleam_width, gleam_width + 1):
            x_pos = gleam_center_x + x_offset

            # Only draw within card bounds
            if 0 <= x_pos < card_width:
                # Calculate opacity based on distance from center
                distance_from_center = abs(x_offset)
                if distance_from_center <= gleam_width:
                    # Smooth falloff from center (same as button)
                    opacity_factor = (1 - (distance_from_center / gleam_width)) ** 1.5

                    # Use light blue to white gradient like the button
                    if distance_from_center <= gleam_width * 0.3:
                        # Center is bright white like the button
                        color = (255, 255, 255, int(180 * opacity_factor))
                    elif distance_from_center <= gleam_width * 0.6:
                        # Middle is light blue like the button
                        color = (173, 216, 230, int(120 * opacity_factor))
                    else:
                        # Outer is subtle blue like the button
                        color = (135, 206, 235, int(60 * opacity_factor))

                    # Draw vertical line spanning entire card height
                    gleam_draw.line(
                        [(x_pos, 0), (x_pos, card_height)], 
                        fill=color,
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
            # Try to load a nice font - ONLY WINNER TEXT IS LARGE, PRIZE TEXT STAYS NORMAL
            title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVu-Bold.ttf", 140)  # Large for "WINNER!"
            subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVu.ttf", 84)  # Large for "CONGRATULATIONS!"
        except:
            # Fallback to default
            title_font = ImageFont.load_default()
            subtitle_font = ImageFont.load_default()

        # Text removed per user request - keeping winner display clean

        print(f"DEBUG: Finished creating perfect winner card screenshot")

        # Convert to bytes
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        screenshot_bytes = buffer.getvalue()
        print(f"DEBUG: Final screenshot converted to bytes, size: {len(screenshot_bytes)} bytes")
        return screenshot_bytes

    async def create_fallback_prize_card(self, final_prize: dict, card_width: int, card_height: int, rarity: dict, guild_id: int = 0) -> Image.Image:
        """Create a fallback prize card with all the prize information when AI generation fails"""
        print(f"DEBUG: Creating fallback prize card for {final_prize.get('name', 'Unknown')}")

        # Try to load AI artwork first
        ai_artwork = None
        try:
            artwork_path = final_prize.get('artwork_path')
            if artwork_path and os.path.exists(artwork_path):
                ai_artwork = Image.open(artwork_path)
                ai_artwork = ai_artwork.convert('RGBA')
                ai_artwork = ai_artwork.resize((card_width, card_height), Image.Resampling.LANCZOS)
                print(f"DEBUG: Successfully loaded AI artwork from {artwork_path}")
        except Exception as e:
            print(f"DEBUG: Could not load AI artwork: {e}")

        # Create card with darker rarity background like the animation
        rarity_color = self.hex_to_rgb(rarity['color'])
        darker_color = (max(0, rarity_color[0] - 80), max(0, rarity_color[1] - 80), max(0, rarity_color[2] - 80))

        if ai_artwork:
            # Use AI artwork as background
            card_img = ai_artwork.copy()
            # Add dark overlay for text readability
            overlay = Image.new('RGBA', (card_width, card_height), (*darker_color, 120))
            card_img = Image.alpha_composite(card_img, overlay)
        else:
            # Use solid color background
            card_img = Image.new('RGBA', (card_width, card_height), (*darker_color, 255))

        draw = ImageDraw.Draw(card_img)

        # Add bright radial border like the animation - with proper margin to prevent bleeding
        bright_color = (min(255, rarity_color[0] + 50), min(255, rarity_color[1] + 50), min(255, rarity_color[2] + 50))
        border_width = 3
        border_margin = border_width // 2 + 2  # Add margin to prevent bleeding outside rounded corners
        draw.rounded_rectangle([
            (border_margin, border_margin), 
            (card_width - border_margin - 1, card_height - border_margin - 1)
        ], radius=15 - border_margin, outline=(*bright_color, 255), width=border_width)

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
        draw.rounded_rectangle([
            (rarity_x - 10, rarity_y - 5),
            (rarity_x + rarity_width + 10, rarity_y + 25)
        ], radius=10, fill=(0, 0, 0, 150))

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

        # Draw prize value at bottom with guild_id
        final_prize_with_guild = final_prize.copy()
        final_prize_with_guild['guild_id'] = getattr(self, 'current_guild_id', guild_id) if hasattr(self, 'current_guild_id') else guild_id
        prize_value_text = self._format_prize_value(final_prize_with_guild)
        if prize_value_text:
            value_bbox = draw.textbbox((0, 0), prize_value_text, font=subtitle_font)
            value_width = value_bbox[2] - value_bbox[0]
            value_x = (card_width - value_width) // 2
            value_y = card_height - 60

            # Value background
            draw.rounded_rectangle([
                (value_x - 15, value_y - 5),
                (value_x + value_width + 15, value_y + 25)
            ], radius=10, fill=(*self.hex_to_rgb(rarity['glow']), 200))

            draw.text((value_x, value_y), prize_value_text, fill='white', font=subtitle_font)

        # Apply final rounded corner clipping to prevent any border bleeding
        # This ensures all drawn elements (including borders) are properly clipped to rounded corners
        mask = Image.new('L', (card_width, card_height), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle([0, 0, card_width-1, card_height-1], radius=15, fill=255)
        
        # Apply mask to clip to rounded corners
        card_img.putalpha(mask)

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

    def create_rounded_rectangle_mask(self, img, radius):
        """Create a rounded rectangle mask to prevent background bleeding"""
        from PIL import Image, ImageDraw
        
        # Create a mask with the same size as the image
        mask = Image.new('RGBA', img.size, (0, 0, 0, 0))
        mask_draw = ImageDraw.Draw(mask)
        
        # Draw a rounded rectangle on the mask
        mask_draw.rounded_rectangle([
            (0, 0), 
            (img.size[0], img.size[1])
        ], radius=radius, fill=(255, 255, 255, 255))
        
        # Apply the mask to the original image
        result = Image.new('RGBA', img.size, (0, 0, 0, 0))
        result.paste(img, (0, 0))
        
        # Use the mask to clip the image to rounded corners
        result.putalpha(mask.split()[3])  # Use the alpha channel of the mask
        
        return result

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

                # Convert amount to float if it's a string
                try:
                    if isinstance(amount, str):
                        amount = float(amount)
                    elif not isinstance(amount, (int, float)):
                        amount = 0.0
                except (ValueError, TypeError):
                    amount = 0.0

                # Get actual currency name from configuration
                from utils.currency_config import CurrencyConfig
                currency_config = CurrencyConfig()
                currency_name = currency_config.get_currency_name(prize_data.get('guild_id', 0))

                # Smart formatting for better readability
                try:
                    # Ensure amount is a number
                    amount_float = float(amount)

                    if amount_float >= 1000:
                        # Large amounts: show thousands with commas, 2 decimal places
                        return f"{amount_float:,.2f} {currency_name}"
                    elif amount_float >= 1:
                        # Medium amounts: show 2 decimal places
                        return f"{amount_float:.2f} {currency_name}"
                    elif amount_float >= 0.01:
                        # Small amounts: show 4 decimal places
                        return f"{amount_float:.4f} {currency_name}"
                    elif amount_float > 0:
                        # Very small amounts: show 8 decimal places only if needed
                        return f"{amount_float:.8f} {currency_name}"
                    else:
                        # Zero or negative amounts
                        return f"0.00 {currency_name}"
                except (ValueError, TypeError):
                    # Fallback if formatting still fails
                    return f"{str(amount)} {currency_name}"
            else:
                return str(prize_value)
        elif prize_data.get('prize_type') == 'role':
            return "Role Assignment"
        elif prize_data.get('prize_type') == 'item':
            return "Special Item"
        else:
            description = prize_data.get('description', '')
            if len(description) > 20:
                return description[:20] + "..."
            else:
                return description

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
        """Draw a single item card exactly like CS:GO case opening - clean horizontal reel style"""
        # Get rarity info
        rarity = self.rarities.get(item['rarity'], self.rarities['common'])

        # Calculate card dimensions and position - properly centered in the reel area
        card_x = int(x + 5)  # Small margin from left edge
        card_y = self.background_padding + 25  # Position within reel height plus background padding for proper centering
        card_width = self.item_width - 10  # Account for margins
        card_height = self.reel_height - 50  # Account for top/bottom margins

        # Try to load existing AI artwork files for full card coverage (fast preloading)
        ai_artwork = None
        try:
            # Check if prize has an artwork_path
            artwork_path = item.get('artwork_path')
            if artwork_path and os.path.exists(artwork_path):
                # Load the existing AI artwork file
                ai_artwork_img = Image.open(artwork_path)

                # Resize to fit the card dimensions
                ai_artwork_img = ai_artwork_img.resize((card_width, card_height), Image.Resampling.LANCZOS)

                # Create a new image for the card with full AI artwork background
                card_img = Image.new('RGBA', (card_width, card_height), (0, 0, 0, 0))
                card_img.paste(ai_artwork_img, (0, 0))

                # Add the card to the main image - AI artwork fills entire card
                draw._image.paste(card_img, (card_x, card_y), card_img)

                # Add subtle gradient overlay only at top and bottom for text readability
                text_overlay = Image.new('RGBA', (card_width, card_height), (0, 0, 0, 0))
                text_draw = ImageDraw.Draw(text_overlay)

                # Top gradient for rarity text
                for i in range(40):
                    alpha = int(120 * (40 - i) / 40)  # Fade from 120 to 0
                    text_draw.rectangle([(0, i), (card_width, i + 1)], fill=(0, 0, 0, alpha))

                # Bottom gradient for prize name
                for i in range(30):
                    y = card_height - 30 + i
                    alpha = int(100 * i / 30)  # Fade from 0 to 100
                    text_draw.rectangle([(0, y), (card_width, y + 1)], fill=(0, 0, 0, alpha))

                # Apply text overlay
                draw._image.paste(text_overlay, (card_x, card_y), text_overlay)

                ai_artwork = ai_artwork_img
                print(f"DEBUG: Preloaded AI artwork for {item.get('name', 'Unknown')} from {artwork_path}")
            else:
                # Fallback to rarity-based gradient background if no artwork file exists
                gradient_img = Image.new('RGBA', (card_width, card_height), (0, 0, 0, 0))
                gradient_draw = ImageDraw.Draw(gradient_img)

                # Get rarity color for gradient
                rarity_color = self.hex_to_rgb(rarity['color'])

                # Create vertical gradient background
                for i in range(card_height):
                    # Calculate gradient position (0 to 1)
                    gradient_pos = i / card_height

                    # Create beautiful gradient from rarity color to darker version
                    start_color = (
                        min(255, rarity_color[0] + 40),
                        min(255, rarity_color[1] + 40), 
                        min(255, rarity_color[2] + 40)
                    )
                    end_color = (
                        max(0, rarity_color[0] - 60),
                        max(0, rarity_color[1] - 60),
                        max(0, rarity_color[2] - 60)
                    )

                    # Interpolate between colors
                    r = int(start_color[0] + (end_color[0] - start_color[0]) * gradient_pos)
                    g = int(start_color[1] + (end_color[1] - start_color[1]) * gradient_pos)
                    b = int(start_color[2] + (end_color[2] - start_color[2]) * gradient_pos)

                    alpha = 200  # Semi-transparent
                    color = (r, g, b, alpha)

                    gradient_draw.rectangle([(0, i), (card_width, i + 1)], fill=color)

                # Add some geometric patterns for visual interest
                pattern_alpha = 30
                for i in range(0, card_width, 20):
                    gradient_draw.line([(i, 0), (i, card_height)], fill=(*rarity_color, pattern_alpha), width=1)

                for i in range(0, card_height, 20):
                    gradient_draw.line([(0, i), (card_width, i)], fill=(*rarity_color, pattern_alpha), width=1)

                # CRITICAL: Apply rounded corner mask to prevent background bleeding
                gradient_img = self.create_rounded_rectangle_mask(gradient_img, 15)
                
                # Add the gradient background to the main image - fills entire card
                draw._image.paste(gradient_img, (card_x, card_y), gradient_img)

                # Add subtle gradient overlay only at top and bottom for text readability
                text_overlay = Image.new('RGBA', (card_width, card_height), (0, 0, 0, 0))
                text_draw = ImageDraw.Draw(text_overlay)

                # Top gradient for rarity text
                for i in range(40):
                    alpha = int(120 * (40 - i) / 40)  # Fade from 120 to 0
                    text_draw.rectangle([(0, i), (card_width, i + 1)], fill=(0, 0, 0, alpha))

                # Bottom gradient for prize name
                for i in range(30):
                    y = card_height - 30 + i
                    alpha = int(100 * i / 30)  # Fade from 0 to 100
                    text_draw.rectangle([(0, y), (card_width, y + 1)], fill=(0, 0, 0, alpha))

                # Apply text overlay
                draw._image.paste(text_overlay, (card_x, card_y), text_overlay)

                ai_artwork = gradient_img
                print(f"DEBUG: Gradient background applied to card for {item.get('name', 'Unknown')} (no artwork file)")
        except Exception as e:
            ai_artwork = None
            print(f"DEBUG: Could not load AI artwork or create gradient background: {e}")

        if not ai_artwork:
            # Draw darker rarity color background - clean and simple like CS:GO
            rarity_color = self.hex_to_rgb(rarity['color'])
            darker_color = (max(0, rarity_color[0] - 80), max(0, rarity_color[1] - 80), max(0, rarity_color[2] - 80))
            draw.rounded_rectangle([(card_x, card_y), (card_x + card_width, card_y + card_height)], 
                                  radius=12, fill=(*darker_color, 255))

        # Draw bright radial border around card - proper rarity color system
        rarity_color = self.hex_to_rgb(rarity['color'])

        # Create clean border using multiple outlines to prevent bleeding
        border_width = 4

        # Draw multiple outline layers for thick, clean border with proper margins to prevent bleeding
        border_margin = border_width // 2 + 2  # Proper margin calculation to stay within rounded corners
        
        for i in range(border_width):
            # Use brighter rarity color for visibility
            bright_color = (min(255, rarity_color[0] + 60), min(255, rarity_color[1] + 60), min(255, rarity_color[2] + 60))

            draw.rounded_rectangle([
                (card_x + border_margin, card_y + border_margin), 
                (card_x + card_width - border_margin, card_y + card_height - border_margin)
            ], radius=12 - border_margin, outline=(*bright_color, 255), width=1)

        # Add inner glow effect for premium look with proper margins
        glow_color = rarity_color[:3] + (80,)
        glow_margin = border_margin + 1
        draw.rounded_rectangle([
            (card_x + glow_margin, card_y + glow_margin), 
            (card_x + card_width - glow_margin, card_y + card_height - glow_margin)
        ], radius=12 - glow_margin, outline=glow_color, width=2)

        # Load fonts
        try:
            rarity_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
            name_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
            desc_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
        except:
            rarity_font = ImageFont.load_default()
            name_font = ImageFont.load_default()
            desc_font = ImageFont.load_default()

        # Draw rarity text at TOP center - white text like CS:GO
        rarity_text = rarity['name'].upper()
        try:
            rarity_bbox = draw.textbbox((0, 0), rarity_text, font=rarity_font)
            rarity_text_width = rarity_bbox[2] - rarity_bbox[0]
        except:
            rarity_text_width = len(rarity_text) * 8

        rarity_x = card_x + (card_width - rarity_text_width) // 2
        rarity_y = card_y + 10

        # Draw rarity text with black outline for visibility
        draw.text((rarity_x + 1, rarity_y + 1), rarity_text, fill=(0, 0, 0, 255), font=rarity_font)
        draw.text((rarity_x, rarity_y), rarity_text, fill=(255, 255, 255, 255), font=rarity_font)

        # Draw prize name in center - white text like CS:GO
        prize_name = item.get('name', 'Unknown Prize')
        # Truncate long names to fit card
        if len(prize_name) > 10:
            prize_name = prize_name[:10] + "..."

        try:
            name_bbox = draw.textbbox((0, 0), prize_name, font=name_font)
            name_text_width = name_bbox[2] - name_bbox[0]
        except:
            name_text_width = len(prize_name) * 7

        name_x = card_x + (card_width - name_text_width) // 2
        name_y = card_y + (card_height // 2) - 10

        # Draw name with black outline for visibility
        draw.text((name_x + 1, name_y + 1), prize_name, fill=(0, 0, 0, 255), font=name_font)
        draw.text((name_x, name_y), prize_name, fill=(255, 255, 255, 255), font=name_font)

        # Draw prize description at BOTTOM center - smaller white text like CS:GO
        description = item.get('description', 'A mysterious prize')
        # Truncate long descriptions
        if len(description) > 12:
            description = description[:12] + "..."

        try:
            desc_bbox = draw.textbbox((0, 0), description, font=desc_font)
            desc_text_width = desc_bbox[2] - desc_bbox[0]
        except:
            desc_text_width = len(description) * 6

        desc_x = card_x + (card_width - desc_text_width) // 2
        desc_y = card_y + card_height - 25

        # Draw description with black outline for visibility
        draw.text((desc_x + 1, desc_y + 1), description, fill=(0, 0, 0, 255), font=desc_font)
        draw.text((desc_x, desc_y), description, fill=(240, 240, 240, 255), font=desc_font)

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
            draw.rounded_rectangle(
                (card_x, card_y, card_x + card_width, card_y + card_height),
                radius=12, 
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

        # Create animated GIF with variable frame duration
        output = io.BytesIO()
        if pil_frames:
            # Variable frame durations for seamless animation feel with proper pause on winning card
            durations = []
            for i in range(len(pil_frames)):
                progress = i / len(pil_frames)
                if progress < 0.12:
                    durations.append(80)   # Fast start
                elif progress < 0.45:
                    durations.append(60)   # Very fast spinning
                elif progress < 0.75:
                    durations.append(85)   # Gradual slowdown
                elif progress < 0.80:
                    durations.append(120)  # Fine deceleration
                else:
                    # Last 10 frames should pause on winning card for 3 seconds total
                    durations.append(300)  # 3 second pause spread across final frames

            pil_frames[0].save(
                output,
                format='GIF',
                save_all=True,
                append_images=pil_frames[1:],
                duration=durations,  # Variable frame timing
                loop=0,
                optimize=True,
                quality=75,  # Reduced quality to prevent Discord heartbeat blocking
                disposal=2  # Optimize for smaller file size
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
            for i, frame_bytes in enumerate(frames):
                frame_image = Image.open(io.BytesIO(frame_bytes))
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
        if not lootbox_config or not isinstance(lootbox_config, dict):
            raise ValueError("Lootbox not found or invalid configuration")

        # Check daily limit
        opens_today, max_opens = await self.check_daily_limit(user_id, guild_id, lootbox_id)
        if opens_today >= max_opens:
            raise ValueError(f"Daily limit reached ({opens_today}/{max_opens})")

        # ALL LOOTBOXES ARE FREE - NO COST DEDUCTION
        cost = 0.0  # Force all lootboxes to be FREE
        cost_currency = 'free'  # Mark as free

        # Skip balance checks since all lootboxes are FREE

        # Select prize
        prizes = await self.get_lootbox_prizes(lootbox_id)
        if not prizes or len(prizes) == 0:
            raise ValueError("No prizes available in this lootbox")

        selected_prize = await self.select_prize(lootbox_id)
        if not selected_prize or not isinstance(selected_prize, dict):
            raise ValueError("Failed to select prize")

        print(f"DEBUG: Selected prize: {selected_prize}")

        # SELECT RANDOM THEME FOR THIS LOOTBOX OPENING - FORCE RANDOM CYCLING
        print(f"🎨 THEME SELECTION: Starting theme selection for guild {guild_id}")
        print(f"🎨 THEME SELECTION: Has theme manager: {hasattr(self, 'theme_manager')}")
        try:
            if hasattr(self, 'theme_manager'):
                random_theme = await self.theme_manager.get_random_theme_for_lootbox(guild_id)
                print(f"🎨 THEME SELECTION: RANDOM THEME SELECTED: '{random_theme['name']}' for guild {guild_id}")
                print(f"🎨 THEME SELECTION: Background URL: {random_theme.get('background_image_url', 'None')}")
                # Store the theme for animation use
                self._selected_theme = random_theme
            else:
                print(f"🎨 THEME SELECTION: No theme manager, creating default theme")
                self._selected_theme = {
                    'name': 'Default',
                    'background_image': None,
                    'background_image_url': None,
                    'background_color': (25, 30, 40, 255)
                }
        except Exception as e:
            print(f"🎨 THEME SELECTION: Theme selection failed: {e}")
            import traceback
            traceback.print_exc()
            self._selected_theme = {
                'name': 'Default',
                'background_image': None,
                'background_image_url': None,
                'background_color': (25, 30, 40, 255)
            }

        # Award prize FIRST to update balance
        await self.award_prize(user_id, guild_id, selected_prize)

        # Generate animation AFTER prize is awarded so balance is updated
        print(f"DEBUG: Starting animation generation for {len(prizes)} prizes")
        has_ai_art = os.path.exists(f"generated_artwork/prize_{selected_prize['id']}.png") if 'id' in selected_prize else False
        print(f"DEBUG: Selected prize has AI art: {has_ai_art}")

        # Set current guild ID for server banner access
        self.current_guild_id = guild_id

        # Generate the spinning animation and winner GIF
        try:
            animation_frames, winner_gif = await self.generate_spinning_animation(guild_id, lootbox_config, selected_prize, prizes)
            print(f"DEBUG: Animation generated successfully - frames: {len(animation_frames)}, gif size: {len(winner_gif) if winner_gif else 0}")
        except Exception as anim_error:
            print(f"DEBUG: Animation generation failed: {anim_error}")
            animation_frames = []
            winner_gif = None

        # Generate final screenshot
        try:
            final_screenshot = await self.create_final_screenshot(
                reel_items=prizes,
                final_offset=0.0,
                final_prize=selected_prize,
                guild_id=guild_id,
                lootbox_id=lootbox_config['id']
            )
            print(f"DEBUG: Final screenshot generated successfully: {len(final_screenshot) if final_screenshot else 0} bytes")
        except Exception as screenshot_error:
            print(f"DEBUG: Final screenshot generation failed: {screenshot_error}")
            final_screenshot = None

        # Record opening - ensure all values are JSON serializable
        result_data = {
            'prize_name': selected_prize['name'],
            'prize_id': selected_prize['id'],
            'rarity': selected_prize['rarity'],
            'lootbox_name': lootbox_config['name'],
            'animation_style': lootbox_config.get('animation_style', 'spinning'),
            'currency': lootbox_config['cost_currency'],
            'opened_at': datetime.now().isoformat()  # Convert datetime to JSON string
        }

        # Make result_data JSON serializable
        result_data = self._make_json_serializable(result_data)

        await self.record_opening(user_id, guild_id, lootbox_config['id'], selected_prize['id'], cost, result_data)

        # Update daily limit
        await self.increment_daily_opens(user_id, guild_id, lootbox_id)

        result = {
            'lootbox_name': lootbox_config['name'],
            'prize': self._make_json_serializable(selected_prize),
            'animation_gif': winner_gif,
            'cost_paid': cost,
            'currency': lootbox_config['cost_currency'],
            'remaining_opens': max_opens - opens_today - 1
        }

        # Make entire result JSON serializable to prevent any datetime errors
        result = self._make_json_serializable(result)

        print(f"DEBUG: Final result: {result}")
        return result

    async def get_lootbox_config_by_id(self, lootbox_id: int) -> dict:
        """Get lootbox configuration by ID"""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM lootboxes WHERE id = %s', (lootbox_id,))
        result = cursor.fetchone()

        if result and len(result) > 0:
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

    async def get_available_lootboxes(self, guild_id: int):
        """Get all available lootboxes for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                SELECT name, cost_amount, description, box_type, enabled
                FROM lootbox_configs
                WHERE guild_id = %s AND enabled = true
                ORDER BY name ASC
            """, (guild_id,))

            lootboxes = []
            for row in cur.fetchall():
                name, cost_amount, description, box_type, enabled = row
                lootboxes.append({
                    'name': name,
                    'cost_amount': cost_amount,
                    'description': description,
                    'box_type': box_type,
                    'enabled': enabled
                })

            conn.close()
            return lootboxes

        except Exception as e:
            print(f"Error getting available lootboxes: {e}")
            return []


    async def award_prize(self, user_id: int, guild_id: int, prize: dict):
        """Award the selected prize to the user with comprehensive delivery system"""
        try:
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

        conn = None
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            # Set autocommit to avoid transaction issues
            conn.autocommit = True
            cursor = conn.cursor()

            # First try to update existing record
            cursor.execute('''
                UPDATE lootbox_daily_limits 
                SET opens_today = opens_today + 1
                WHERE user_id = %s AND guild_id = %s AND lootbox_id = %s 
                AND last_reset_date = CURRENT_DATE
            ''', (user_id, guild_id, lootbox_id))

            # If no rows were updated, insert a new record with 1 open
            if cursor.rowcount == 0:
                print(f"DEBUG: No existing daily limit record found, creating new one for user {user_id}")
                try:
                    cursor.execute('''
                        INSERT INTO lootbox_daily_limits 
                        (user_id, guild_id, lootbox_id, opens_today, last_reset_date)
                        VALUES (%s, %s, %s, 1, CURRENT_DATE)
                    ''', (user_id, guild_id, lootbox_id))
                    print(f"DEBUG: Created new daily limit record with 1 open")
                except psycopg2.IntegrityError:
                    # Record might have been created by another process, try update again
                    cursor.execute('''
                        UPDATE lootbox_daily_limits 
                        SET opens_today = opens_today + 1
                        WHERE user_id = %s AND guild_id = %s AND lootbox_id = %s 
                        AND last_reset_date = CURRENT_DATE
                    ''', (user_id, guild_id, lootbox_id))
            else:
                print(f"DEBUG: Successfully incremented daily opens for user {user_id}")

        except Exception as e:
            print(f"ERROR: Failed to increment daily opens: {e}")
            import traceback
            traceback.print_exc()
        finally:
            if conn:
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
        prize_value = self._safe_json_loads(prize['prize_value']) if isinstance(prize['prize_value'], str) else prize['prize_value']
        if prize['prize_type'] == 'currency':
            # Handle case where prize_value might be empty or missing 'amount' key
            amount = prize_value.get('amount', 0.001) if isinstance(prize_value, dict) else 0.001
            embed.add_field(
                name="Prize Value",
                value=f"{amount:.8f} {currency_name}",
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
        # Only set thumbnail if we have a valid URL

        # Try prize custom image first
        thumbnail_url = None
        if prize.get('custom_image_url'):
            custom_url = prize['custom_image_url']
            if isinstance(custom_url, str) and custom_url.strip() and custom_url.startswith(('http://', 'https://')):
                thumbnail_url = custom_url.strip()

        # Try lootbox custom image as fallback
        if not thumbnail_url and lootbox_config.get('custom_image_url'):
            custom_url = lootbox_config['custom_image_url']
            if isinstance(custom_url, str) and custom_url.strip() and custom_url.startswith(('http://', 'https://')):
                thumbnail_url = custom_url.strip()

        # Use fallback only if it's valid
        if not thumbnail_url:
            fallback_url = "https://i.ibb.co/gsSdmWb/C1-removebg-preview.png"
            if fallback_url.startswith(('http://', 'https://')):
                thumbnail_url = fallback_url

        # Only set thumbnail if we have a valid URL
        if thumbnail_url:
            try:
                embed.set_thumbnail(url=thumbnail_url)
            except Exception as e:
                print(f"DEBUG: Failed to set thumbnail URL {thumbnail_url}: {e}")
                # Skip thumbnail if it fails

        embed.set_footer(text=f"Opened at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        return embed

    def _make_json_serializable(self, obj):
        """Convert objects to JSON-serializable format"""
        from datetime import datetime, date
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        elif isinstance(obj, dict):
            return {k: self._make_json_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [self._make_json_serializable(item) for item in obj]
        elif hasattr(obj, '__dict__'):
            return self._make_json_serializable(obj.__dict__)
        else:
            return obj

    async def record_opening(self, user_id: int, guild_id: int, lootbox_id: int, 
                           prize_id: int, cost_paid: float, result_data: dict):
        """Record a lootbox opening in the database"""
        import psycopg2

        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        # Make result_data JSON serializable
        serializable_result_data = self._make_json_serializable(result_data)

        # Record the opening
        cursor.execute('''
            INSERT INTO lootbox_history 
            (user_id, guild_id, lootbox_id, prize_id, cost_paid, result_data)
            VALUES (%s, %s, %s, %s, %s, %s)
        ''', (user_id, guild_id, lootbox_id, prize_id, cost_paid, json.dumps(serializable_result_data)))

        # Update daily limit
        cursor.execute('''
            UPDATE lootbox_daily_limits 
            SET opens_today = opens_today + 1
            WHERE user_id = %s AND guild_id = %s AND lootbox_id = %s
        ''', (user_id, guild_id, lootbox_id))

        conn.commit()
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

        results = cursor.fetchall()
        conn.close()

        history = []
        for result in results:
            columns = [desc[0] for desc in cursor.description]
            entry = dict(zip(columns, result))

            # Convert datetime objects to ISO strings for JSON serialization
            for key, value in entry.items():
                if isinstance(value, datetime):
                    entry[key] = value.isoformat()

            if entry['result_data']:
                entry['result_data'] = self._safe_json_loads(entry['result_data'])
            history.append(entry)

        return history

    async def get_guild_lootboxes(self, guild_id: int) -> List[dict]:
        """Get all lootboxes configured for a guild with safe error handling"""
        import psycopg2

        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            cursor.execute('''
                SELECT l.*, COUNT(p.id) as prize_count
                FROM lootboxes l
                LEFT JOIN lootbox_prizes p ON l.id = p.lootbox_id AND p.enabled = true
                WHERE l.guild_id = %s
                GROUP BY l.id
                ORDER BY l.name
            ''', (guild_id,))

            results = cursor.fetchall()

            # Get column information before closing connection
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            conn.close()

            if not results:
                return []  # Return empty list instead of None

            lootboxes = []
            for result in results:
                if not result:
                    continue

                # Safe dictionary creation with error handling
                try:
                    lootbox = dict(zip(columns, result)) if columns else {}

                    # Ensure required fields exist with defaults
                    safe_lootbox = {
                        'id': lootbox.get('id', 0),
                        'guild_id': lootbox.get('guild_id', guild_id),
                        'name': lootbox.get('name', 'Unknown Lootbox'),
                        'description': lootbox.get('description', 'No description available'),
                        'cost_currency': lootbox.get('cost_currency', 'currency'),
                        'cost_amount': lootbox.get('cost_amount', 0.001),
                        'max_daily_opens': lootbox.get('max_daily_opens', 10),
                        'enabled': lootbox.get('enabled', True),
                        'custom_image_url': lootbox.get('custom_image_url'),
                        'animation_style': lootbox.get('animation_style', 'horizontal_spin'),
                        'created_by': lootbox.get('created_by', 0),
                        'prize_count': lootbox.get('prize_count', 0)
                    }

                    # Convert datetime objects to ISO strings for JSON serialization
                    for key, value in lootbox.items():
                        if isinstance(value, datetime):
                            safe_lootbox[key] = value.isoformat()
                        elif key not in safe_lootbox:  # Copy any additional fields
                            safe_lootbox[key] = value

                    lootboxes.append(safe_lootbox)

                except Exception as e:
                    print(f"Error processing lootbox result: {e}")
                    continue

            return lootboxes

        except Exception as e:
            print(f"Error getting guild lootboxes: {e}")
            return []  # Return empty list instead of None on error
    async def on_error(self, interaction: discord.Interaction, error: Exception):
        """Handles errors during command execution."""
        message = await interaction.original_response()
        if message:
            try:
                await message.edit(embed=discord.Embed(
                    title="Error",
                    description=f"Failed to display result: {str(error)}",
                    color=0xFF0000
                ))
            except Exception as e:
                print(f"Failed to edit message: {e}")