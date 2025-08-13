#!/usr/bin/env python3
"""
Seasonal Theme Transformation System
Automatically transforms bot appearance during holidays and Star Citizen events
"""

import os
import json
import aiohttp
import asyncio
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from typing import Dict, List, Optional, Tuple, Any
import io
import psycopg2
from datetime import datetime, timedelta
import random
import logging
import calendar
from .animation_themes import AnimationThemeManager

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SeasonalThemeManager:
    def __init__(self):
        self.database_url = os.environ.get('DATABASE_URL')
        self.theme_manager = AnimationThemeManager()
        self.init_database()
        
        # Seasonal theme configurations
        self.seasonal_themes = {
            # Traditional Holidays
            'christmas': {
                'name': 'Christmas Celebration',
                'start_date': (12, 20),  # December 20
                'end_date': (12, 27),    # December 27
                'background_urls': [
                    'https://i.ibb.co/CKDQZB4/christmas-space-1.jpg',
                    'https://i.ibb.co/7QMT4xc/christmas-space-2.jpg',
                    'https://i.ibb.co/9sxY5RJ/christmas-space-3.jpg'
                ],
                'background_color': '20,50,20,255',  # Dark green
                'winning_indicator_color': '255,0,0,255',  # Christmas red
                'border_color': '0,255,0,150',  # Bright green
                'particle_effects': ['snowflakes', 'christmas_lights'],
                'sound_effects': ['christmas_bell', 'holiday_cheer']
            },
            
            'new_year': {
                'name': 'New Year Celebration',
                'start_date': (12, 31),  # December 31
                'end_date': (1, 3),      # January 3
                'background_urls': [
                    'https://i.ibb.co/kcB8T1Q/new-year-space-1.jpg',
                    'https://i.ibb.co/HrGLF5X/new-year-space-2.jpg'
                ],
                'background_color': '10,10,40,255',  # Deep blue
                'winning_indicator_color': '255,215,0,255',  # Gold
                'border_color': '255,255,255,200',  # Bright white
                'particle_effects': ['fireworks', 'confetti'],
                'sound_effects': ['fireworks_pop', 'celebration']
            },
            
            'halloween': {
                'name': 'Halloween Spooky',
                'start_date': (10, 25),  # October 25
                'end_date': (11, 2),     # November 2
                'background_urls': [
                    'https://i.ibb.co/4NkYfRF/halloween-space-1.jpg',
                    'https://i.ibb.co/vP8xJ2L/halloween-space-2.jpg'
                ],
                'background_color': '40,20,40,255',  # Dark purple
                'winning_indicator_color': '255,165,0,255',  # Orange
                'border_color': '138,43,226,150',  # Purple
                'particle_effects': ['bats', 'ghost_trails'],
                'sound_effects': ['spooky_wind', 'ghost_whisper']
            },
            
            'valentines': {
                'name': 'Valentine Romance',
                'start_date': (2, 12),   # February 12
                'end_date': (2, 16),     # February 16
                'background_urls': [
                    'https://i.ibb.co/QHbkRq2/valentine-space-1.jpg',
                    'https://i.ibb.co/pZs9xKh/valentine-space-2.jpg'
                ],
                'background_color': '40,10,20,255',  # Dark red
                'winning_indicator_color': '255,20,147,255',  # Pink
                'border_color': '255,0,127,150',  # Hot pink
                'particle_effects': ['hearts', 'rose_petals'],
                'sound_effects': ['romantic_chime', 'love_whisper']
            },
            
            # Star Citizen Events
            'citizencon': {
                'name': 'CitizenCon Event',
                'start_date': (10, 15),  # October 15 (typical CitizenCon date)
                'end_date': (10, 22),    # October 22
                'background_urls': [
                    'https://i.ibb.co/GvVn7PB/citizencon-1.jpg',
                    'https://i.ibb.co/W3qK8tL/citizencon-2.jpg'
                ],
                'background_color': '0,30,60,255',  # CIG Blue
                'winning_indicator_color': '0,150,255,255',  # Bright blue
                'border_color': '255,255,255,200',  # White
                'particle_effects': ['star_citizen_logos', 'ship_trails'],
                'sound_effects': ['ship_engine', 'quantum_jump']
            },
            
            'invictus_launch_week': {
                'name': 'Invictus Launch Week',
                'start_date': (5, 20),   # May 20 (typical ILW date)
                'end_date': (5, 31),     # May 31
                'background_urls': [
                    'https://i.ibb.co/7vY8nhK/invictus-1.jpg',
                    'https://i.ibb.co/kx3FgHm/invictus-2.jpg'
                ],
                'background_color': '30,30,30,255',  # Military gray
                'winning_indicator_color': '255,215,0,255',  # Gold
                'border_color': '192,192,192,150',  # Silver
                'particle_effects': ['military_ships', 'fleet_formation'],
                'sound_effects': ['military_march', 'ship_flyby']
            },
            
            'alien_week': {
                'name': 'Alien Week',
                'start_date': (9, 15),   # September 15 (typical Alien Week)
                'end_date': (9, 22),     # September 22
                'background_urls': [
                    'https://i.ibb.co/2sFTmNQ/alien-week-1.jpg',
                    'https://i.ibb.co/7XKBTF8/alien-week-2.jpg'
                ],
                'background_color': '20,40,20,255',  # Alien green
                'winning_indicator_color': '0,255,0,255',  # Bright green
                'border_color': '50,205,50,150',  # Lime green
                'particle_effects': ['alien_ships', 'energy_beams'],
                'sound_effects': ['alien_technology', 'xenothreat']
            },
            
            'foundation_festival': {
                'name': 'Foundation Festival',
                'start_date': (7, 7),    # July 7 (typical Foundation Festival)
                'end_date': (7, 21),     # July 21
                'background_urls': [
                    'https://i.ibb.co/M2x4NsK/foundation-1.jpg',
                    'https://i.ibb.co/kBft3Lq/foundation-2.jpg'
                ],
                'background_color': '40,20,0,255',  # Brown/orange
                'winning_indicator_color': '255,140,0,255',  # Dark orange
                'border_color': '255,165,0,150',  # Orange
                'particle_effects': ['industrial_sparks', 'construction'],
                'sound_effects': ['industrial_hum', 'construction_work']
            }
        }
        
    def init_database(self):
        """Initialize seasonal theme database tables"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            # Create seasonal themes table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS seasonal_themes (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    theme_key VARCHAR(50) NOT NULL,
                    is_enabled BOOLEAN DEFAULT TRUE,
                    auto_activate BOOLEAN DEFAULT TRUE,
                    last_activated TIMESTAMP,
                    activation_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create seasonal events tracking table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS seasonal_events (
                    id SERIAL PRIMARY KEY,
                    event_name VARCHAR(100) NOT NULL,
                    event_type VARCHAR(50) NOT NULL,  -- 'holiday', 'star_citizen', 'special'
                    start_date DATE NOT NULL,
                    end_date DATE NOT NULL,
                    year INTEGER,
                    is_active BOOLEAN DEFAULT FALSE,
                    theme_data JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create theme customizations table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS seasonal_customizations (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    theme_key VARCHAR(50) NOT NULL,
                    custom_background_url TEXT,
                    custom_colors JSONB,
                    custom_effects JSONB,
                    created_by BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Create indexes
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_seasonal_themes_guild 
                ON seasonal_themes(guild_id, is_enabled)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_seasonal_events_dates 
                ON seasonal_events(start_date, end_date, is_active)
            ''')

            conn.commit()
            cursor.close()
            conn.close()
            logger.info("✅ Seasonal theme database initialized successfully")

        except Exception as e:
            logger.error(f"❌ Error initializing seasonal theme database: {e}")

    async def check_and_apply_seasonal_themes(self, guild_id: int) -> Optional[str]:
        """Check if any seasonal themes should be active and apply them"""
        try:
            current_date = datetime.now()
            active_theme = None
            
            # Check each seasonal theme
            for theme_key, theme_config in self.seasonal_themes.items():
                if await self.is_theme_active_for_date(theme_key, current_date):
                    if await self.is_theme_enabled_for_guild(guild_id, theme_key):
                        # Apply the seasonal theme
                        success = await self.apply_seasonal_theme(guild_id, theme_key, theme_config)
                        if success:
                            active_theme = theme_key
                            await self.record_theme_activation(guild_id, theme_key)
                            logger.info(f"✅ Applied seasonal theme '{theme_key}' for guild {guild_id}")
                            break
            
            # If no seasonal theme is active, revert to default
            if not active_theme:
                await self.revert_to_default_theme(guild_id)
                
            return active_theme
            
        except Exception as e:
            logger.error(f"❌ Error checking seasonal themes: {e}")
            return None

    async def is_theme_active_for_date(self, theme_key: str, current_date: datetime) -> bool:
        """Check if a theme should be active for the current date"""
        try:
            theme_config = self.seasonal_themes.get(theme_key)
            if not theme_config:
                return False
                
            start_month, start_day = theme_config['start_date']
            end_month, end_day = theme_config['end_date']
            
            current_month = current_date.month
            current_day = current_date.day
            
            # Handle cross-year dates (e.g., Dec 31 to Jan 3)
            if start_month > end_month:
                if current_month == start_month and current_day >= start_day:
                    return True
                elif current_month == end_month and current_day <= end_day:
                    return True
                elif current_month > start_month or current_month < end_month:
                    return True
            else:
                # Same year dates
                if current_month == start_month and current_month == end_month:
                    return start_day <= current_day <= end_day
                elif current_month == start_month:
                    return current_day >= start_day
                elif current_month == end_month:
                    return current_day <= end_day
                elif start_month < current_month < end_month:
                    return True
                    
            return False
            
        except Exception as e:
            logger.error(f"❌ Error checking theme date: {e}")
            return False

    async def is_theme_enabled_for_guild(self, guild_id: int, theme_key: str) -> bool:
        """Check if a guild has seasonal themes enabled"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT is_enabled, auto_activate 
                FROM seasonal_themes 
                WHERE guild_id = %s AND theme_key = %s
            ''', (guild_id, theme_key))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                is_enabled, auto_activate = result
                return is_enabled and auto_activate
            else:
                # Default to enabled for new guilds
                await self.enable_seasonal_theme(guild_id, theme_key)
                return True
                
        except Exception as e:
            logger.error(f"❌ Error checking theme enablement: {e}")
            return True  # Default to enabled

    async def apply_seasonal_theme(self, guild_id: int, theme_key: str, theme_config: Dict[str, Any]) -> bool:
        """Apply a seasonal theme to a guild"""
        try:
            # Get custom configuration if available
            custom_config = await self.get_custom_theme_config(guild_id, theme_key)
            if custom_config:
                theme_config = {**theme_config, **custom_config}
            
            # Select random background from available options
            background_url = random.choice(theme_config['background_urls'])
            
            # Apply theme using existing theme manager
            success = await self.theme_manager.add_theme(
                guild_id=guild_id,
                theme_name=theme_config['name'],
                background_image_url=background_url,
                background_color=theme_config['background_color'],
                border_color=theme_config['border_color'],
                winning_indicator_color=theme_config['winning_indicator_color']
            )
            
            if success:
                # Activate the theme
                await self.theme_manager.set_active_theme(guild_id, theme_config['name'])
                logger.info(f"✅ Successfully applied seasonal theme '{theme_key}' for guild {guild_id}")
                return True
            else:
                logger.error(f"❌ Failed to apply seasonal theme '{theme_key}' for guild {guild_id}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error applying seasonal theme: {e}")
            return False

    async def revert_to_default_theme(self, guild_id: int) -> bool:
        """Revert to default theme when no seasonal theme is active"""
        try:
            # Check if there's already a non-seasonal active theme
            active_theme = await self.theme_manager.get_active_theme(guild_id)
            if active_theme and not any(seasonal in active_theme.get('name', '').lower() 
                                      for seasonal in ['christmas', 'halloween', 'valentine', 'citizen', 'alien', 'foundation', 'invictus']):
                # Non-seasonal theme is already active, don't change
                return True
                
            # Set default theme
            success = await self.theme_manager.add_theme(
                guild_id=guild_id,
                theme_name="Default Theme",
                background_image_url="",  # No background image
                background_color="25,30,40,255",  # Dark background
                border_color="255,255,255,150",  # White border
                winning_indicator_color="255,215,0,255"  # Gold indicator
            )
            
            if success:
                await self.theme_manager.set_active_theme(guild_id, "Default Theme")
                logger.info(f"✅ Reverted to default theme for guild {guild_id}")
                return True
            else:
                logger.error(f"❌ Failed to revert to default theme for guild {guild_id}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error reverting to default theme: {e}")
            return False

    async def enable_seasonal_theme(self, guild_id: int, theme_key: str) -> bool:
        """Enable a seasonal theme for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO seasonal_themes (guild_id, theme_key, is_enabled, auto_activate)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (guild_id, theme_key) DO UPDATE SET
                is_enabled = EXCLUDED.is_enabled,
                auto_activate = EXCLUDED.auto_activate
            ''', (guild_id, theme_key, True, True))
            
            conn.commit()
            conn.close()
            logger.info(f"✅ Enabled seasonal theme '{theme_key}' for guild {guild_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error enabling seasonal theme: {e}")
            return False

    async def record_theme_activation(self, guild_id: int, theme_key: str):
        """Record theme activation for analytics"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE seasonal_themes 
                SET last_activated = CURRENT_TIMESTAMP,
                    activation_count = activation_count + 1
                WHERE guild_id = %s AND theme_key = %s
            ''', (guild_id, theme_key))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"❌ Error recording theme activation: {e}")

    async def get_custom_theme_config(self, guild_id: int, theme_key: str) -> Optional[Dict[str, Any]]:
        """Get custom theme configuration for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT custom_background_url, custom_colors, custom_effects
                FROM seasonal_customizations
                WHERE guild_id = %s AND theme_key = %s
                ORDER BY created_at DESC
                LIMIT 1
            ''', (guild_id, theme_key))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                custom_background, custom_colors, custom_effects = result
                custom_config = {}
                
                if custom_background:
                    custom_config['background_urls'] = [custom_background]
                if custom_colors:
                    custom_config.update(custom_colors)
                if custom_effects:
                    custom_config.update(custom_effects)
                    
                return custom_config
                
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting custom theme config: {e}")
            return None

    async def get_active_seasonal_themes(self, guild_id: int) -> List[str]:
        """Get list of currently active seasonal themes for a guild"""
        try:
            current_date = datetime.now()
            active_themes = []
            
            for theme_key in self.seasonal_themes.keys():
                if await self.is_theme_active_for_date(theme_key, current_date):
                    if await self.is_theme_enabled_for_guild(guild_id, theme_key):
                        active_themes.append(theme_key)
                        
            return active_themes
            
        except Exception as e:
            logger.error(f"❌ Error getting active seasonal themes: {e}")
            return []

    async def get_upcoming_seasonal_events(self, days_ahead: int = 30) -> List[Dict[str, Any]]:
        """Get upcoming seasonal events within specified days"""
        try:
            current_date = datetime.now()
            upcoming_events = []
            
            for theme_key, theme_config in self.seasonal_themes.items():
                start_month, start_day = theme_config['start_date']
                end_month, end_day = theme_config['end_date']
                
                # Calculate next occurrence
                current_year = current_date.year
                next_year = current_year + 1
                
                # Try current year first
                try:
                    start_date = datetime(current_year, start_month, start_day)
                    if start_date < current_date:
                        # Event already passed this year, check next year
                        start_date = datetime(next_year, start_month, start_day)
                except ValueError:
                    # Handle leap year issues
                    start_date = datetime(next_year, start_month, start_day)
                
                days_until = (start_date - current_date).days
                
                if 0 <= days_until <= days_ahead:
                    upcoming_events.append({
                        'theme_key': theme_key,
                        'name': theme_config['name'],
                        'start_date': start_date,
                        'days_until': days_until
                    })
            
            # Sort by days until event
            upcoming_events.sort(key=lambda x: x['days_until'])
            return upcoming_events
            
        except Exception as e:
            logger.error(f"❌ Error getting upcoming events: {e}")
            return []

    async def create_seasonal_theme_preview(self, theme_key: str) -> Optional[bytes]:
        """Create a preview image for a seasonal theme"""
        try:
            theme_config = self.seasonal_themes.get(theme_key)
            if not theme_config:
                return None
                
            # Create preview image
            width, height = 400, 300
            img = Image.new('RGBA', (width, height), (25, 30, 40, 255))
            
            # Download and apply background
            background_url = random.choice(theme_config['background_urls'])
            
            async with aiohttp.ClientSession() as session:
                async with session.get(background_url) as resp:
                    if resp.status == 200:
                        bg_data = await resp.read()
                        bg_img = Image.open(io.BytesIO(bg_data))
                        bg_img = bg_img.resize((width, height), Image.Resampling.LANCZOS)
                        
                        if bg_img.mode != 'RGBA':
                            bg_img = bg_img.convert('RGBA')
                            
                        # Apply background with overlay
                        img = Image.alpha_composite(img, bg_img)
                        
                        # Add theme name overlay
                        draw = ImageDraw.Draw(img)
                        from PIL import ImageFont
                        
                        try:
                            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVu-Bold.ttf", 24)
                        except:
                            font = ImageFont.load_default()
                            
                        text = theme_config['name']
                        text_bbox = draw.textbbox((0, 0), text, font=font)
                        text_width = text_bbox[2] - text_bbox[0]
                        text_height = text_bbox[3] - text_bbox[1]
                        
                        text_x = (width - text_width) // 2
                        text_y = height - text_height - 20
                        
                        # Add text background
                        padding = 10
                        draw.rounded_rectangle([
                            (text_x - padding, text_y - padding),
                            (text_x + text_width + padding, text_y + text_height + padding)
                        ], radius=8, fill=(0, 0, 0, 180))
                        
                        # Add text
                        draw.text((text_x, text_y), text, fill=(255, 255, 255, 255), font=font)
            
            # Convert to bytes
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            buffer.seek(0)
            return buffer.getvalue()
            
        except Exception as e:
            logger.error(f"❌ Error creating theme preview: {e}")
            return None

    async def get_theme_statistics(self, guild_id: int) -> Dict[str, Any]:
        """Get seasonal theme usage statistics for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT theme_key, activation_count, last_activated
                FROM seasonal_themes
                WHERE guild_id = %s
                ORDER BY activation_count DESC
            ''', (guild_id,))
            
            results = cursor.fetchall()
            conn.close()
            
            stats = {
                'total_activations': sum(row[1] for row in results),
                'themes': []
            }
            
            for theme_key, count, last_activated in results:
                theme_name = self.seasonal_themes.get(theme_key, {}).get('name', theme_key)
                stats['themes'].append({
                    'key': theme_key,
                    'name': theme_name,
                    'activations': count,
                    'last_activated': last_activated
                })
                
            return stats
            
        except Exception as e:
            logger.error(f"❌ Error getting theme statistics: {e}")
            return {'total_activations': 0, 'themes': []}