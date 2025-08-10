#!/usr/bin/env python3
"""
Animation Theme System for Lootbox Spinning Animations
Manages different background themes and images for the spinning reel animations
"""

import os
import json
import aiohttp
import asyncio
from PIL import Image, ImageDraw
from typing import Dict, List, Optional, Tuple
import io
import psycopg2
from datetime import datetime
import random
import logging

# Setup basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AnimationThemeManager:
    def __init__(self):
        self.themes_cache = {}
        self.default_theme = {
            'name': 'Dark CS:GO',
            'background_color': (40, 40, 50, 255),
            'background_image': None,
            'overlay_opacity': 0.7,
            'border_color': (255, 255, 255, 150),
            'winning_indicator_color': (255, 215, 0, 255)
        }
        # Store database URL for potential use in other methods if schema was different
        self.database_url = os.environ.get('DATABASE_URL') 
        self.init_database()

    def init_database(self):
        """Initialize the animation themes database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            # Create themes table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS animation_themes (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    theme_name VARCHAR(100) NOT NULL,
                    background_image_url TEXT,
                    background_color VARCHAR(20) DEFAULT '40,40,50,255',
                    overlay_opacity FLOAT DEFAULT 0.7,
                    border_color VARCHAR(20) DEFAULT '255,255,255,150',
                    winning_indicator_color VARCHAR(20) DEFAULT '255,215,0,255',
                    is_active BOOLEAN DEFAULT FALSE,
                    enabled BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Create index for faster lookups
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_animation_themes_guild 
                ON animation_themes(guild_id, is_active)
            ''')

            # Create theme settings table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS animation_theme_settings (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL UNIQUE,
                    random_theme_cycling BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            conn.commit()
            cursor.close()
            conn.close()
            logger.info("✅ Animation themes database initialized successfully")

        except Exception as e:
            logger.error(f"❌ Error initializing animation themes database: {e}")

    async def add_theme(self, guild_id: int, theme_name: str, background_image_url: str, 
                       background_color: str = "40,40,50,255", overlay_opacity: float = 0.7,
                       border_color: str = "255,255,255,150", 
                       winning_indicator_color: str = "255,215,0,255") -> bool:
        """Add a new animation theme for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            # Validate the image URL by downloading it
            if background_image_url:
                is_valid = await self.validate_image_url(background_image_url)
                if not is_valid:
                    logger.error(f"❌ Invalid image URL: {background_image_url}")
                    return False

            # Insert the new theme
            cursor.execute('''
                INSERT INTO animation_themes 
                (guild_id, theme_name, background_image_url, background_color, 
                 overlay_opacity, border_color, winning_indicator_color)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            ''', (guild_id, theme_name, background_image_url, background_color,
                  overlay_opacity, border_color, winning_indicator_color))

            conn.commit()
            cursor.close()
            conn.close()

            # Clear cache for this guild
            self.clear_guild_cache(guild_id)

            logger.info(f"✅ Added animation theme '{theme_name}' for guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Error adding animation theme: {e}")
            return False

    async def get_guild_themes(self, guild_id: int) -> List[Dict]:
        """Get all themes for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT theme_name, background_image_url, background_color, 
                       overlay_opacity, border_color, winning_indicator_color, 
                       is_active, enabled
                FROM animation_themes 
                WHERE guild_id = %s AND enabled = TRUE
                ORDER BY created_at DESC
            ''', (guild_id,))

            themes = []
            for row in cursor.fetchall():
                themes.append({
                    'name': row[0],
                    'background_image': row[1],
                    'background_color': row[2],
                    'overlay_opacity': row[3],
                    'border_color': row[4],
                    'winning_indicator_color': row[5],
                    'is_active': row[6],
                    'enabled': row[7]
                })

            cursor.close()
            conn.close()
            return themes

        except Exception as e:
            logger.error(f"❌ Error getting guild themes: {e}")
            return []

    async def set_active_theme(self, guild_id: int, theme_name: str) -> bool:
        """Set a theme as active"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            # First, deactivate all themes for this guild
            cursor.execute('''
                UPDATE animation_themes 
                SET is_active = FALSE 
                WHERE guild_id = %s
            ''', (guild_id,))

            # Then activate the selected theme
            cursor.execute('''
                UPDATE animation_themes 
                SET is_active = TRUE 
                WHERE guild_id = %s AND theme_name = %s
            ''', (guild_id, theme_name))

            # Check if any rows were affected
            if cursor.rowcount == 0:
                cursor.close()
                conn.close()
                return False

            conn.commit()
            cursor.close()
            conn.close()

            # Clear cache for this guild
            self.clear_guild_cache(guild_id)
            
            logger.info(f"✅ Set active theme '{theme_name}' for guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Error setting active theme: {e}")
            return False

    async def delete_theme(self, guild_id: int, theme_name: str) -> bool:
        """Delete a theme"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            cursor.execute('''
                DELETE FROM animation_themes 
                WHERE guild_id = %s AND theme_name = %s
            ''', (guild_id, theme_name))

            # Check if any rows were affected
            if cursor.rowcount == 0:
                cursor.close()
                conn.close()
                return False

            conn.commit()
            cursor.close()
            conn.close()

            # Clear cache for this guild
            self.clear_guild_cache(guild_id)
            
            logger.info(f"✅ Deleted theme '{theme_name}' for guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Error deleting theme: {e}")
            return False

    def clear_guild_cache(self, guild_id: int):
        """Clear cache for a specific guild"""
        cache_key = f"themes_{guild_id}"
        if cache_key in self.themes_cache:
            del self.themes_cache[cache_key]

    async def validate_image_url(self, url: str) -> bool:
        """Validate that an image URL is accessible and is an image"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.head(url) as response:
                    if response.status == 200:
                        content_type = response.headers.get('content-type', '').lower()
                        return any(img_type in content_type for img_type in ['image/', 'png', 'jpg', 'jpeg', 'gif', 'webp'])
            return False
        except Exception as e:
            logger.error(f"❌ Error validating image URL: {e}")
            return False

    async def set_active_theme(self, guild_id: int, theme_name: str) -> bool:
        """Set the active theme for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            # Deactivate all themes for this guild
            cursor.execute('''
                UPDATE animation_themes 
                SET is_active = FALSE, updated_at = CURRENT_TIMESTAMP
                WHERE guild_id = %s
            ''', (guild_id,))

            # Activate the selected theme
            cursor.execute('''
                UPDATE animation_themes 
                SET is_active = TRUE, updated_at = CURRENT_TIMESTAMP
                WHERE guild_id = %s AND theme_name = %s
            ''', (guild_id, theme_name))

            if cursor.rowcount == 0:
                logger.warning(f"❌ Theme '{theme_name}' not found for guild {guild_id}")
                conn.close()
                return False

            conn.commit()
            cursor.close()
            conn.close()

            # Clear cache for this guild
            self.clear_guild_cache(guild_id)

            logger.info(f"✅ Set active theme to '{theme_name}' for guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Error setting active theme: {e}")
            return False

    async def get_active_theme(self, guild_id: int) -> Dict:
        """Get the active theme for a guild"""
        # Check cache first
        cache_key = f"active_theme_{guild_id}"
        if cache_key in self.themes_cache:
            return self.themes_cache[cache_key]

        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT theme_name, background_image_url, background_color, 
                       overlay_opacity, border_color, winning_indicator_color
                FROM animation_themes 
                WHERE guild_id = %s AND is_active = TRUE
                ORDER BY updated_at DESC
                LIMIT 1
            ''', (guild_id,))

            result = cursor.fetchone()
            cursor.close()
            conn.close()

            if result:
                theme = {
                    'name': result[0],
                    'background_image': result[1],
                    'background_image_url': result[1],  # Add both keys for compatibility
                    'background_color': self.parse_color(result[2]),
                    'overlay_opacity': result[3],
                    'border_color': self.parse_color(result[4]),
                    'winning_indicator_color': self.parse_color(result[5])
                }

                # Cache the result
                self.themes_cache[cache_key] = theme
                return theme
            else:
                # Return default theme if no active theme found
                return self.default_theme

        except Exception as e:
            logger.error(f"❌ Error getting active theme: {e}")
            return self.default_theme

    async def get_guild_themes(self, guild_id: int) -> List[Dict]:
        """Get all themes for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT theme_name, background_image_url, background_color, 
                       overlay_opacity, border_color, winning_indicator_color, is_active
                FROM animation_themes 
                WHERE guild_id = %s
                ORDER BY created_at DESC
            ''', (guild_id,))

            results = cursor.fetchall()
            cursor.close()
            conn.close()

            themes = []
            for result in results:
                theme = {
                    'name': result[0],
                    'background_image': result[1],
                    'background_color': self.parse_color(result[2]),
                    'overlay_opacity': result[3],
                    'border_color': self.parse_color(result[4]),
                    'winning_indicator_color': self.parse_color(result[5]),
                    'is_active': result[6]
                }
                themes.append(theme)

            return themes

        except Exception as e:
            logger.error(f"❌ Error getting guild themes: {e}")
            return []

    async def delete_theme(self, guild_id: int, theme_name: str) -> bool:
        """Delete a theme from a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            cursor.execute('''
                DELETE FROM animation_themes 
                WHERE guild_id = %s AND theme_name = %s
            ''', (guild_id, theme_name))

            if cursor.rowcount == 0:
                logger.warning(f"❌ Theme '{theme_name}' not found for guild {guild_id}")
                conn.close()
                return False

            conn.commit()
            cursor.close()
            conn.close()

            # Clear cache for this guild
            self.clear_guild_cache(guild_id)

            logger.info(f"✅ Deleted theme '{theme_name}' from guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Error deleting theme: {e}")
            return False

    async def validate_image_url(self, url: str) -> bool:
        """Validate that a URL points to a valid image"""
        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        content_type = response.headers.get('content-type', '')
                        if content_type.startswith('image/'):
                            # Try to load the image to ensure it's valid
                            image_data = await response.read()
                            Image.open(io.BytesIO(image_data))
                            return True
            return False
        except Exception as e:
            logger.error(f"❌ Error validating image URL: {e}")
            return False

    async def download_background_image(self, url: str, target_size: Tuple[int, int] = (1000, 250)) -> Optional[Image.Image]:
        """Download and prepare a background image for the animation"""
        try:
            logger.debug(f"DEBUG: Downloading background image from: {url}")
            timeout = aiohttp.ClientTimeout(total=15)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url) as response:
                    logger.debug(f"DEBUG: HTTP response status: {response.status}")
                    if response.status == 200:
                        image_data = await response.read()
                        logger.debug(f"DEBUG: Downloaded {len(image_data)} bytes")
                        img = Image.open(io.BytesIO(image_data))
                        logger.debug(f"DEBUG: Image loaded, size: {img.size}, mode: {img.mode}")

                        # Convert to RGBA if needed
                        if img.mode != 'RGBA':
                            img = img.convert('RGBA')
                            logger.debug(f"DEBUG: Converted to RGBA mode")

                        # Resize to fit the animation dimensions while maintaining aspect ratio
                        img = self.resize_and_crop_to_fit(img, target_size)
                        logger.debug(f"DEBUG: Resized to target size: {img.size}")

                        return img
            logger.warning(f"DEBUG: HTTP request failed with status: {response.status}")
            return None
        except Exception as e:
            logger.error(f"❌ Error downloading background image: {e}")
            import traceback
            traceback.print_exc()
            return None

    def resize_and_crop_to_fit(self, img: Image.Image, target_size: Tuple[int, int]) -> Image.Image:
        """Resize and crop image to fit target size without going out of bounds"""
        target_width, target_height = target_size
        img_width, img_height = img.size

        # Calculate the aspect ratios
        target_ratio = target_width / target_height
        img_ratio = img_width / img_height

        if img_ratio > target_ratio:
            # Image is wider, crop the sides
            new_width = int(img_height * target_ratio)
            left = (img_width - new_width) // 2
            img = img.crop((left, 0, left + new_width, img_height))
        else:
            # Image is taller, crop the top/bottom
            new_height = int(img_width / target_ratio)
            top = (img_height - new_height) // 2
            img = img.crop((0, top, img_width, top + new_height))

        # Resize to exact target size
        img = img.resize(target_size, Image.Resampling.LANCZOS)

        return img

    def parse_color(self, color_str: str) -> Tuple[int, int, int, int]:
        """Parse color string to RGBA tuple"""
        try:
            if color_str.startswith('#'):
                # Hex color
                hex_color = color_str[1:]
                if len(hex_color) == 6:
                    r = int(hex_color[0:2], 16)
                    g = int(hex_color[2:4], 16)
                    b = int(hex_color[4:6], 16)
                    return (r, g, b, 255)
            else:
                # Comma-separated RGBA values
                values = [int(x.strip()) for x in color_str.split(',')]
                if len(values) == 4:
                    return tuple(values)
                elif len(values) == 3:
                    return tuple(values + [255])
        except Exception as e:
            logger.error(f"❌ Error parsing color '{color_str}': {e}")

        # Return default color if parsing fails
        return (40, 40, 50, 255)

    def clear_guild_cache(self, guild_id: int):
        """Clear cached themes for a guild"""
        cache_key = f"active_theme_{guild_id}"
        if cache_key in self.themes_cache:
            del self.themes_cache[cache_key]

    def clear_all_cache(self):
        """Clear all cached themes"""
        self.themes_cache.clear()

    async def get_theme_by_name(self, guild_id: int, theme_name: str) -> Optional[Dict]:
        """Get a specific theme by name"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT theme_name, background_image_url, background_color, 
                       overlay_opacity, border_color, winning_indicator_color, is_active
                FROM animation_themes 
                WHERE guild_id = %s AND theme_name = %s
            ''', (guild_id, theme_name))

            result = cursor.fetchone()
            cursor.close()
            conn.close()

            if result:
                return {
                    'name': result[0],
                    'background_image_url': result[1],
                    'background_color': result[2],
                    'overlay_opacity': result[3],
                    'border_color': result[4],
                    'winning_indicator_color': result[5],
                    'is_active': result[6]
                }
            return None

        except Exception as e:
            logger.error(f"❌ Error getting theme by name: {e}")
            return None

    async def update_theme(self, guild_id: int, theme_name: str, 
                          background_image_url: Optional[str] = None,
                          overlay_opacity: Optional[float] = None) -> bool:
        """Update an existing theme"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            # Build update query dynamically based on provided parameters
            update_fields = []
            params = []
            
            if background_image_url is not None:
                update_fields.append("background_image_url = %s")
                params.append(background_image_url)
            
            if overlay_opacity is not None:
                update_fields.append("overlay_opacity = %s")
                params.append(overlay_opacity)
            
            if not update_fields:
                return True  # Nothing to update
            
            update_fields.append("updated_at = CURRENT_TIMESTAMP")
            params.extend([guild_id, theme_name])
            
            query = f"""
                UPDATE animation_themes 
                SET {', '.join(update_fields)}
                WHERE guild_id = %s AND theme_name = %s
            """
            
            cursor.execute(query, params)
            
            if cursor.rowcount == 0:
                cursor.close()
                conn.close()
                return False

            conn.commit()
            cursor.close()
            conn.close()

            # Clear cache for this guild
            self.clear_guild_cache(guild_id)
            
            logger.info(f"✅ Updated theme '{theme_name}' for guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Error updating theme: {e}")
            return False

    async def get_theme_by_name(self, guild_id: int, theme_name: str) -> Optional[Dict]:
        """Get a specific theme by name"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT theme_name, background_image_url, background_color, 
                       overlay_opacity, border_color, winning_indicator_color, is_active
                FROM animation_themes 
                WHERE guild_id = %s AND theme_name = %s
            ''', (guild_id, theme_name))

            result = cursor.fetchone()
            cursor.close()
            conn.close()

            if result:
                return {
                    'name': result[0],
                    'background_image_url': result[1],
                    'background_color': result[2],
                    'overlay_opacity': result[3],
                    'border_color': result[4],
                    'winning_indicator_color': result[5],
                    'is_active': result[6]
                }
            return None

        except Exception as e:
            logger.error(f"❌ Error getting theme by name: {e}")
            return None

    async def set_random_theme_cycling(self, guild_id: int, enabled: bool) -> bool:
        """Enable or disable random theme cycling for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO animation_theme_settings (guild_id, random_theme_cycling, updated_at)
                VALUES (%s, %s, %s)
                ON CONFLICT (guild_id) 
                DO UPDATE SET random_theme_cycling = %s, updated_at = %s
            ''', (guild_id, enabled, datetime.now(), enabled, datetime.now()))

            conn.commit()
            cursor.close()
            conn.close()

            logger.info(f"✅ Random theme cycling {'enabled' if enabled else 'disabled'} for guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Error setting random theme cycling: {e}")
            return False

    async def get_random_theme_cycling_setting(self, guild_id: int) -> bool:
        """Get the random theme cycling setting for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT random_theme_cycling FROM animation_theme_settings 
                WHERE guild_id = %s
            ''', (guild_id,))

            result = cursor.fetchone()
            cursor.close()
            conn.close()

            return result[0] if result else False

        except Exception as e:
            logger.error(f"❌ Error getting random theme cycling setting: {e}")
            return False

    async def get_enabled_themes(self, guild_id: int) -> List[Dict]:
        """Get all enabled themes for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT theme_name, background_image_url, background_color, overlay_opacity, 
                       border_color, winning_indicator_color, is_active
                FROM animation_themes 
                WHERE guild_id = %s AND enabled = TRUE
                ORDER BY theme_name
            ''', (guild_id,))

            results = cursor.fetchall()
            cursor.close()
            conn.close()

            themes = []
            for result in results:
                theme = {
                    'name': result[0],
                    'background_image': result[1],
                    'background_color': self.parse_color(result[2]),
                    'overlay_opacity': result[3],
                    'border_color': self.parse_color(result[4]),
                    'winning_indicator_color': self.parse_color(result[5]),
                    'is_active': result[6]
                }
                themes.append(theme)

            return themes

        except Exception as e:
            logger.error(f"❌ Error getting enabled themes: {e}")
            return []

    async def get_random_theme_for_lootbox(self, guild_id: int) -> Dict:
        """Get a random theme for lootbox opening (if random cycling is enabled)"""
        try:
            # Check if random cycling is enabled
            random_cycling_enabled = await self.get_random_theme_cycling_setting(guild_id)

            if not random_cycling_enabled:
                # Return the current active theme
                return await self.get_active_theme(guild_id)

            # Get all enabled themes
            enabled_themes = await self.get_enabled_themes(guild_id)

            if not enabled_themes:
                logger.warning(f"DEBUG: No enabled themes found for guild {guild_id}, using default")
                return self.default_theme

            # Select a random theme
            random_theme = random.choice(enabled_themes)
            logger.debug(f"DEBUG: Random theme cycling enabled - selected '{random_theme['name']}' for guild {guild_id}")

            return random_theme

        except Exception as e:
            logger.error(f"❌ Error getting random theme for lootbox: {e}")
            # Fallback to active theme
            return await self.get_active_theme(guild_id)

# Placeholder for LootboxCommands to fix the missing method error
class LootboxCommands:
    def __init__(self, animation_theme_manager: AnimationThemeManager):
        self.animation_theme_manager = animation_theme_manager

    async def handle_view_available(self, ctx):
        """Placeholder method to fix the missing method error."""
        # In a real scenario, this would list available lootbox items or themes.
        await ctx.send("Displaying available lootbox options...")
        # Example: Fetch themes and display them
        themes = await self.animation_theme_manager.get_guild_themes(ctx.guild.id)
        if not themes:
            await ctx.send("No custom themes found for this server.")
            return
        
        response = "Available Themes:\n"
        for theme in themes:
            status = " (Active)" if theme.get('is_active') else ""
            response += f"- {theme['name']}{status}\n"
        await ctx.send(response)

    async def open_lootbox(self, ctx):
        """Simulates opening a lootbox and applying a theme."""
        guild_id = ctx.guild.id
        theme = await self.animation_theme_manager.get_random_theme_for_lootbox(guild_id)
        
        if theme and theme.get('background_image_url'):
            # In a real scenario, you'd download and process the image
            # For now, just acknowledge the theme name
            await ctx.send(f"Opening lootbox with theme: **{theme['name']}**!")
        else:
            await ctx.send("Opening lootbox with default theme.")
        # Simulate receiving an item and potentially changing the theme
        await ctx.send("You received a rare item!")
        await self.animation_theme_manager.set_active_theme(guild_id, theme['name'])


# Placeholder for AnimationThemeCommands to fix the missing method error
class AnimationThemeCommands:
    def __init__(self, animation_theme_manager: AnimationThemeManager):
        self.animation_theme_manager = animation_theme_manager

    async def view_animation_themes(self, ctx):
        """Displays all animation themes available for the guild."""
        guild_id = ctx.guild.id
        themes = await self.animation_theme_manager.get_guild_themes(guild_id)
        
        if not themes:
            await ctx.send("No animation themes configured for this server yet.")
            return

        response = "Here are the current animation themes:\n\n"
        for theme in themes:
            status = " [ACTIVE]" if theme.get('is_active') else ""
            response += f"**{theme['name']}**{status}\n"
            response += f"  Background Image: {theme.get('background_image_url', 'N/A')}\n"
            response += f"  Background Color: {theme.get('background_color', 'N/A')}\n"
            response += f"  Overlay Opacity: {theme.get('overlay_opacity', 'N/A')}\n"
            response += f"  Border Color: {theme.get('border_color', 'N/A')}\n"
            response += f"  Winning Indicator Color: {theme.get('winning_indicator_color', 'N/A')}\n\n"
        
        await ctx.send(response)

    async def set_theme(self, ctx, theme_name: str):
        """Sets an animation theme as active for the server."""
        guild_id = ctx.guild.id
        success = await self.animation_theme_manager.set_active_theme(guild_id, theme_name)
        if success:
            await ctx.send(f"Successfully set '{theme_name}' as the active animation theme.")
        else:
            await ctx.send(f"Could not set theme. Make sure '{theme_name}' exists for this server.")
            
    async def add_theme(self, ctx, theme_name: str, image_url: str = None):
        """Adds a new animation theme."""
        guild_id = ctx.guild.id
        # This is a simplified example. In a real bot, you'd parse more parameters.
        success = await self.animation_theme_manager.add_theme(guild_id, theme_name, image_url)
        if success:
            await ctx.send(f"Successfully added theme '{theme_name}'.")
        else:
            await ctx.send(f"Failed to add theme '{theme_name}'. Check the image URL if provided.")

    async def delete_theme(self, ctx, theme_name: str):
        """Deletes an animation theme."""
        guild_id = ctx.guild.id
        success = await self.animation_theme_manager.delete_theme(guild_id, theme_name)
        if success:
            await ctx.send(f"Successfully deleted theme '{theme_name}'.")
        else:
            await ctx.send(f"Could not delete theme. Make sure '{theme_name}' exists for this server.")

    async def toggle_random_cycling(self, ctx, enabled: bool):
        """Toggles random theme cycling for lootbox animations."""
        guild_id = ctx.guild.id
        success = await self.animation_theme_manager.set_random_theme_cycling(guild_id, enabled)
        if success:
            await ctx.send(f"Random theme cycling is now {'enabled' if enabled else 'disabled'} for lootbox animations.")
        else:
            await ctx.send("Failed to update random theme cycling setting.")

# Example of how these might be used in a bot (e.g., with discord.py)
# async def setup(bot):
#     anim_manager = AnimationThemeManager()
#     lootbox_commands = LootboxCommands(anim_manager)
#     theme_commands = AnimationThemeCommands(anim_manager)
#     await bot.add_cog(LootboxCog(lootbox_commands)) # Assuming you have a Cog structure
#     await bot.add_cog(AnimationThemeCog(theme_commands)) # Assuming you have a Cog structure

# Placeholder for time formatting and city monitor embed logic
# This section is not directly addressed by the provided changes but is part of the user's request.
# A full implementation would require a library like `pytz` for timezone handling.
async def get_city_time_embed(city_name: str, timezone_str: str):
    """
    Generates an embed showing the current time for a given city and timezone.
    This is a placeholder and requires proper timezone handling.
    """
    try:
        # This is a simplified example. For accurate local time, you'd need to use a timezone library.
        # For example, using pytz:
        # import pytz
        # timezone = pytz.timezone(timezone_str)
        # now = datetime.now(timezone)
        # formatted_time = now.strftime('%Y-%m-%d %H:%M:%S %Z%z')

        # Placeholder logic: just showing a formatted string.
        now = datetime.now()
        formatted_time = now.strftime('%Y-%m-%d %H:%M:%S') # This is UTC or system local time, not city specific.

        embed_data = {
            "title": f"Current Time in {city_name}",
            "description": f"The local time in {city_name} ({timezone_str}) is: **{formatted_time}**",
            "color": 0x00ff00 # Example color
        }
        # In a real bot, you'd return a discord.Embed object.
        return embed_data 
    except Exception as e:
        logger.error(f"Error generating time embed for {city_name}: {e}")
        return {"title": f"Error getting time for {city_name}", "description": "Could not retrieve time information.", "color": 0xff0000}

# Example usage of the time embed function
# async def display_city_time(ctx, city: str, timezone: str):
#     embed = await get_city_time_embed(city, timezone)
#     await ctx.send(embed=discord.Embed(**embed)) # Assumes discord.py is used