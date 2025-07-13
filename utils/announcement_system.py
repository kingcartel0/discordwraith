"""
Advanced Discord Announcement System with Custom Image Generation
Features: Custom backgrounds, beautiful embeds, server recruitment status, interactive buttons
"""

import sqlite3
import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import io
import aiohttp
import asyncio
from datetime import datetime, timedelta
import json
import logging
from typing import Dict, List, Optional, Tuple
import textwrap
import os
import requests
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class AnnouncementSystem:
    def __init__(self, db_path: str = "announcements.db"):
        self.db_path = db_path
        self.init_database()
        self.default_backgrounds = {
            "space": "https://images.unsplash.com/photo-1446776653964-20c1d3a81b06?w=1200&h=600&fit=crop",
            "galaxy": "https://images.unsplash.com/photo-1462331940025-496dfbfc7564?w=1200&h=600&fit=crop",
            "nebula": "https://images.unsplash.com/photo-1419242902214-272b3f66ee7a?w=1200&h=600&fit=crop",
            "stars": "https://images.unsplash.com/photo-1502134249126-9f3755a50d78?w=1200&h=600&fit=crop",
            "cosmic": "https://images.unsplash.com/photo-1506318137071-a8e063b4bec0?w=1200&h=600&fit=crop"
        }
        
    def init_database(self):
        """Initialize announcement system database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Guild announcement configurations
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS guild_announcement_config (
                    guild_id INTEGER PRIMARY KEY,
                    announcement_channel_id INTEGER,
                    custom_background_url TEXT,
                    background_style TEXT DEFAULT 'space',
                    announcement_color TEXT DEFAULT '#7289DA',
                    custom_font_url TEXT,
                    server_recruiting BOOLEAN DEFAULT TRUE,
                    recruitment_message TEXT DEFAULT 'We are actively recruiting new members!',
                    auto_reactions BOOLEAN DEFAULT TRUE,
                    ping_everyone BOOLEAN DEFAULT FALSE,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Announcement history
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS announcement_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    channel_id INTEGER,
                    message_id INTEGER,
                    announcement_type TEXT,
                    title TEXT,
                    content TEXT,
                    image_url TEXT,
                    author_id INTEGER,
                    author_name TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    reactions_count INTEGER DEFAULT 0,
                    ping_everyone BOOLEAN DEFAULT FALSE,
                    background_style TEXT,
                    FOREIGN KEY (guild_id) REFERENCES guild_announcement_config(guild_id)
                )
            ''')
            
            # Custom announcement templates
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS announcement_templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    template_name TEXT,
                    template_title TEXT,
                    template_content TEXT,
                    template_color TEXT,
                    template_background TEXT,
                    template_buttons TEXT,  -- JSON array of button configs
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (guild_id) REFERENCES guild_announcement_config(guild_id)
                )
            ''')
            
            # Server recruitment status tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS recruitment_status (
                    guild_id INTEGER PRIMARY KEY,
                    is_recruiting BOOLEAN DEFAULT TRUE,
                    recruitment_title TEXT DEFAULT 'Join Our Community!',
                    recruitment_description TEXT DEFAULT 'We are looking for active members to join our growing community.',
                    max_members INTEGER DEFAULT 0,
                    current_members INTEGER DEFAULT 0,
                    recruitment_requirements TEXT,
                    contact_info TEXT,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_by INTEGER,
                    FOREIGN KEY (guild_id) REFERENCES guild_announcement_config(guild_id)
                )
            ''')
            
            conn.commit()
            conn.close()
            logger.info("Announcement system database initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing announcement database: {e}")
    
    def get_db_connection(self):
        """Get database connection with timeout"""
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA busy_timeout=30000')
        return conn
    
    async def download_font(self, font_url: str) -> str:
        """Download custom font from URL and return local path"""
        try:
            # Create fonts directory if it doesn't exist
            fonts_dir = "fonts"
            os.makedirs(fonts_dir, exist_ok=True)
            
            # Parse the URL to get filename
            parsed_url = urlparse(font_url)
            font_name = os.path.basename(parsed_url.path)
            
            # Handle Google Fonts or other font services
            if "fonts.googleapis.com" in font_url:
                # Extract font family name from Google Fonts URL
                if "family=" in font_url:
                    family_param = font_url.split("family=")[1].split("&")[0]
                    font_name = f"{family_param}.ttf"
                else:
                    font_name = "custom_font.ttf"
            elif not font_name or not font_name.endswith(('.ttf', '.otf', '.woff', '.woff2')):
                font_name = "custom_font.ttf"
            
            font_path = os.path.join(fonts_dir, font_name)
            
            # Download the font if not already cached
            if not os.path.exists(font_path):
                async with aiohttp.ClientSession() as session:
                    async with session.get(font_url) as response:
                        if response.status == 200:
                            font_data = await response.read()
                            with open(font_path, 'wb') as f:
                                f.write(font_data)
                            logger.info(f"Downloaded custom font: {font_name}")
                        else:
                            logger.error(f"Failed to download font: HTTP {response.status}")
                            return None
            
            return font_path
            
        except Exception as e:
            logger.error(f"Error downloading font: {e}")
            return None
    
    async def create_announcement_image(self, title: str, content: str, background_style: str = "space", 
                                      custom_bg_url: str = None, color: str = "#7289DA", font_url: str = None) -> io.BytesIO:
        """Create beautiful announcement image with custom background"""
        try:
            # Download and apply background first to get actual dimensions
            bg_image = None
            original_width, original_height = 1200, 600  # Default dimensions
            
            if custom_bg_url:
                bg_url = custom_bg_url
            else:
                bg_url = self.default_backgrounds.get(background_style, self.default_backgrounds["space"])
            
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(bg_url) as response:
                        if response.status == 200:
                            bg_data = await response.read()
                            bg_image = Image.open(io.BytesIO(bg_data))
                            
                            # For custom URLs, preserve original dimensions
                            if custom_bg_url:
                                original_width, original_height = bg_image.size
                            else:
                                # For default backgrounds, resize to standard dimensions
                                bg_image = bg_image.resize((1200, 600), Image.Resampling.LANCZOS)
                                original_width, original_height = 1200, 600
                            
                            # Apply gaussian blur for better text readability
                            bg_image = bg_image.filter(ImageFilter.GaussianBlur(radius=5))
                            
            except Exception as e:
                logger.error(f"Error loading background image: {e}")
                # Create gradient background as fallback
                bg_image = Image.new('RGB', (1200, 600), (15, 15, 35))
                original_width, original_height = 1200, 600
            
            # Create image with background dimensions
            image = Image.new('RGBA', (original_width, original_height), (0, 0, 0, 0))
            if bg_image:
                image.paste(bg_image, (0, 0))
            
            # Create Discord Onyx theme-inspired overlay for professional appearance
            overlay = Image.new('RGBA', (original_width, original_height), (0, 0, 0, 0))
            overlay_draw = ImageDraw.Draw(overlay)
            
            # Add Discord Onyx-inspired dark overlay (darker and more professional)
            # Using Discord's dark theme colors: #1e1f22 (background) with higher opacity
            overlay_draw.rectangle([0, 0, original_width, original_height], fill=(30, 31, 34, 140))
            
            # Add subtle gradient effect for depth
            gradient_overlay = Image.new('RGBA', (original_width, original_height), (0, 0, 0, 0))
            gradient_draw = ImageDraw.Draw(gradient_overlay)
            
            # Create subtle top-to-bottom gradient for depth
            for i in range(original_height):
                opacity = int(20 * (1 - i / original_height))  # Fade from top to bottom
                gradient_draw.line([(0, i), (original_width, i)], fill=(0, 0, 0, opacity))
            
            # Blend overlays with background
            image = Image.alpha_composite(image.convert('RGBA'), overlay)
            image = Image.alpha_composite(image, gradient_overlay)
            
            # Create drawing context
            draw = ImageDraw.Draw(image)
            
            # Calculate scaling factor based on image dimensions
            scale_factor = min(original_width / 1200, original_height / 600)
            
            # Calculate responsive font sizes - properly sized to fit within bounds
            title_size = max(int(60 * scale_factor), 36)  # Reduced from 72px to 36px minimum
            content_size = max(int(36 * scale_factor), 24)  # Reduced from 42px to 24px minimum
            subtitle_size = max(int(24 * scale_factor), 16)  # Reduced from 32px to 16px minimum
            
            # Try to load custom fonts, fallback to default
            try:
                if font_url:
                    # Download custom font
                    try:
                        font_path = await self.download_font(font_url)
                        if font_path:
                            title_font = ImageFont.truetype(font_path, title_size)
                            content_font = ImageFont.truetype(font_path, content_size)
                            subtitle_font = ImageFont.truetype(font_path, subtitle_size)
                        else:
                            raise Exception("Custom font download failed")
                    except Exception as e:
                        logger.error(f"Error loading custom font: {e}")
                        # Fallback to bold system fonts
                        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", title_size)
                        content_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", content_size)
                        subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", subtitle_size)
                else:
                    # Use bold system fonts for modern look
                    title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", title_size)
                    content_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", content_size)
                    subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", subtitle_size)
            except:
                title_font = ImageFont.load_default()
                content_font = ImageFont.load_default()
                subtitle_font = ImageFont.load_default()
            
            # Parse color
            try:
                if color.startswith('#'):
                    color_rgb = tuple(int(color[1:][i:i+2], 16) for i in (0, 2, 4))
                else:
                    color_rgb = (114, 137, 218)  # Default Discord blue
            except:
                color_rgb = (114, 137, 218)
            
            # Calculate text wrapping and positioning based on image dimensions - adjusted for proper fitting
            title_wrap_width = max(int(30 * scale_factor), 20)  # Increased from 12 to 20 characters minimum
            content_wrap_width = max(int(65 * scale_factor), 40)  # Increased from 25 to 40 characters minimum
            
            # Draw title with configured color - with boundary checking
            title_lines = textwrap.wrap(title, width=title_wrap_width)
            y_offset = int(80 * scale_factor)  # Reduced top margin
            title_max_y = int(original_height * 0.4)  # Title can use up to 40% of image height
            
            for line in title_lines:
                # Get text dimensions
                bbox = draw.textbbox((0, 0), line, font=title_font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                
                # Check if text will fit within image bounds
                if y_offset + text_height > title_max_y:
                    break  # Stop adding more title lines to prevent overflow
                
                # Check if text width exceeds image bounds
                if text_width > original_width - 40:  # 20px margin on each side
                    # Try to wrap the line further
                    words = line.split()
                    if len(words) > 1:
                        # Split the line into smaller chunks
                        mid = len(words) // 2
                        line1 = ' '.join(words[:mid])
                        line2 = ' '.join(words[mid:])
                        
                        # Draw first part
                        bbox1 = draw.textbbox((0, 0), line1, font=title_font)
                        text_width1 = bbox1[2] - bbox1[0]
                        x1 = (original_width - text_width1) // 2
                        
                        # Draw outline
                        draw.text((x1-2, y_offset-2), line1, font=title_font, fill=(0, 0, 0))
                        draw.text((x1+2, y_offset-2), line1, font=title_font, fill=(0, 0, 0))
                        draw.text((x1-2, y_offset+2), line1, font=title_font, fill=(0, 0, 0))
                        draw.text((x1+2, y_offset+2), line1, font=title_font, fill=(0, 0, 0))
                        
                        # Draw main text
                        draw.text((x1, y_offset), line1, font=title_font, fill=(255, 255, 255))
                        y_offset += text_height + 8
                        
                        # Check if second part fits
                        if y_offset + text_height <= title_max_y:
                            bbox2 = draw.textbbox((0, 0), line2, font=title_font)
                            text_width2 = bbox2[2] - bbox2[0]
                            x2 = (original_width - text_width2) // 2
                            
                            # Draw outline
                            draw.text((x2-2, y_offset-2), line2, font=title_font, fill=(0, 0, 0))
                            draw.text((x2+2, y_offset-2), line2, font=title_font, fill=(0, 0, 0))
                            draw.text((x2-2, y_offset+2), line2, font=title_font, fill=(0, 0, 0))
                            draw.text((x2+2, y_offset+2), line2, font=title_font, fill=(0, 0, 0))
                            
                            # Draw main text
                            draw.text((x2, y_offset), line2, font=title_font, fill=(255, 255, 255))
                            y_offset += text_height + 8
                        continue
                
                # Center text
                x = (original_width - text_width) // 2
                
                # Draw clean bold text with subtle outline for readability
                # Simple black outline for contrast
                draw.text((x-2, y_offset-2), line, font=title_font, fill=(0, 0, 0))
                draw.text((x+2, y_offset-2), line, font=title_font, fill=(0, 0, 0))
                draw.text((x-2, y_offset+2), line, font=title_font, fill=(0, 0, 0))
                draw.text((x+2, y_offset+2), line, font=title_font, fill=(0, 0, 0))
                
                # Draw main text using Discord Onyx theme colors (professional white/light gray)
                draw.text((x, y_offset), line, font=title_font, fill=(255, 255, 255))
                y_offset += text_height + 8
            
            # Add Discord Onyx-inspired separator line between title and content
            separator_y = y_offset + int(20 * scale_factor)
            separator_margin = int(80 * scale_factor)  # Reduced margin for better proportion
            separator_width = 2  # Thinner, more elegant line
            
            # Draw Discord Onyx-inspired separator line
            # Using Discord's accent color: #5865f2 (blurple) for professional look
            draw.rectangle([separator_margin, separator_y, 
                          original_width - separator_margin, separator_y + separator_width], 
                         fill=(88, 101, 242))  # Discord blurple separator
            
            y_offset = separator_y + int(25 * scale_factor)  # Add space after separator
            
            # Draw content - with boundary checking
            content_lines = textwrap.wrap(content, width=content_wrap_width)
            # Note: y_offset already adjusted after separator
            content_max_y = int(original_height * 0.85)  # Content can use up to 85% of image height
            
            for line in content_lines:
                bbox = draw.textbbox((0, 0), line, font=content_font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                
                # Check if text will fit within image bounds
                if y_offset + text_height > content_max_y:
                    # Add "..." to indicate more content
                    ellipsis_bbox = draw.textbbox((0, 0), "...", font=content_font)
                    ellipsis_width = ellipsis_bbox[2] - ellipsis_bbox[0]
                    ellipsis_x = (original_width - ellipsis_width) // 2
                    
                    # Draw ellipsis outline
                    draw.text((ellipsis_x-2, y_offset-2), "...", font=content_font, fill=(0, 0, 0))
                    draw.text((ellipsis_x+2, y_offset-2), "...", font=content_font, fill=(0, 0, 0))
                    draw.text((ellipsis_x-2, y_offset+2), "...", font=content_font, fill=(0, 0, 0))
                    draw.text((ellipsis_x+2, y_offset+2), "...", font=content_font, fill=(0, 0, 0))
                    
                    # Draw main ellipsis
                    draw.text((ellipsis_x, y_offset), "...", font=content_font, fill=(181, 186, 193))
                    break  # Stop adding more content to prevent overflow
                
                # Check if text width exceeds image bounds
                if text_width > original_width - 40:  # 20px margin on each side
                    # Try to wrap the line further
                    words = line.split()
                    if len(words) > 1:
                        # Split the line into smaller chunks
                        mid = len(words) // 2
                        line1 = ' '.join(words[:mid])
                        line2 = ' '.join(words[mid:])
                        
                        # Draw first part
                        bbox1 = draw.textbbox((0, 0), line1, font=content_font)
                        text_width1 = bbox1[2] - bbox1[0]
                        x1 = (original_width - text_width1) // 2
                        
                        # Draw outline
                        draw.text((x1-2, y_offset-2), line1, font=content_font, fill=(0, 0, 0))
                        draw.text((x1+2, y_offset-2), line1, font=content_font, fill=(0, 0, 0))
                        draw.text((x1-2, y_offset+2), line1, font=content_font, fill=(0, 0, 0))
                        draw.text((x1+2, y_offset+2), line1, font=content_font, fill=(0, 0, 0))
                        
                        # Draw main text
                        draw.text((x1, y_offset), line1, font=content_font, fill=(181, 186, 193))
                        y_offset += text_height + 6
                        
                        # Check if second part fits
                        if y_offset + text_height <= content_max_y:
                            bbox2 = draw.textbbox((0, 0), line2, font=content_font)
                            text_width2 = bbox2[2] - bbox2[0]
                            x2 = (original_width - text_width2) // 2
                            
                            # Draw outline
                            draw.text((x2-2, y_offset-2), line2, font=content_font, fill=(0, 0, 0))
                            draw.text((x2+2, y_offset-2), line2, font=content_font, fill=(0, 0, 0))
                            draw.text((x2-2, y_offset+2), line2, font=content_font, fill=(0, 0, 0))
                            draw.text((x2+2, y_offset+2), line2, font=content_font, fill=(0, 0, 0))
                            
                            # Draw main text
                            draw.text((x2, y_offset), line2, font=content_font, fill=(181, 186, 193))
                            y_offset += text_height + 6
                        continue
                
                x = (original_width - text_width) // 2
                
                # Draw clean bold white text with subtle outline for readability
                # Simple black outline for contrast
                draw.text((x-2, y_offset-2), line, font=content_font, fill=(0, 0, 0))
                draw.text((x+2, y_offset-2), line, font=content_font, fill=(0, 0, 0))
                draw.text((x-2, y_offset+2), line, font=content_font, fill=(0, 0, 0))
                draw.text((x+2, y_offset+2), line, font=content_font, fill=(0, 0, 0))
                
                # Draw main content text using Discord Onyx theme secondary text color
                draw.text((x, y_offset), line, font=content_font, fill=(181, 186, 193))
                y_offset += text_height + 6
            
            # Add timestamp
            timestamp = datetime.now().strftime("%B %d, %Y")
            bbox = draw.textbbox((0, 0), timestamp, font=subtitle_font)
            text_width = bbox[2] - bbox[0]
            draw.text((original_width - text_width - int(30 * scale_factor), 
                      original_height - int(50 * scale_factor)), timestamp, font=subtitle_font, fill=(148, 155, 164))
            
            # Save image to BytesIO
            image_bytes = io.BytesIO()
            image.save(image_bytes, format='PNG')
            image_bytes.seek(0)
            
            return image_bytes
            
        except Exception as e:
            logger.error(f"Error creating announcement image: {e}")
            return None
    
    def get_guild_config(self, guild_id: int) -> Dict:
        """Get guild announcement configuration"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT announcement_channel_id, custom_background_url, background_style, 
                       announcement_color, custom_font_url, server_recruiting, recruitment_message, 
                       auto_reactions, ping_everyone
                FROM guild_announcement_config 
                WHERE guild_id = ?
            ''', (guild_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'announcement_channel_id': row[0],
                    'custom_background_url': row[1],
                    'background_style': row[2],
                    'announcement_color': row[3],
                    'custom_font_url': row[4],
                    'server_recruiting': row[5],
                    'recruitment_message': row[6],
                    'auto_reactions': row[7],
                    'ping_everyone': row[8]
                }
            else:
                return self.create_default_config(guild_id)
                
        except Exception as e:
            logger.error(f"Error getting guild config: {e}")
            return self.create_default_config(guild_id)
    
    def create_default_config(self, guild_id: int) -> Dict:
        """Create default configuration for guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO guild_announcement_config 
                (guild_id, background_style, announcement_color, server_recruiting, recruitment_message, auto_reactions, ping_everyone)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (guild_id, 'space', '#7289DA', True, 'We are actively recruiting new members!', True, False))
            
            conn.commit()
            conn.close()
            
            return {
                'announcement_channel_id': None,
                'custom_background_url': None,
                'background_style': 'space',
                'announcement_color': '#7289DA',
                'custom_font_url': None,
                'server_recruiting': True,
                'recruitment_message': 'We are actively recruiting new members!',
                'auto_reactions': True,
                'ping_everyone': False
            }
            
        except Exception as e:
            logger.error(f"Error creating default config: {e}")
            return {}
    
    def update_guild_config(self, guild_id: int, **kwargs) -> bool:
        """Update guild announcement configuration"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Build dynamic update query
            update_fields = []
            values = []
            
            for key, value in kwargs.items():
                if key in ['announcement_channel_id', 'custom_background_url', 'background_style', 
                          'announcement_color', 'custom_font_url', 'server_recruiting', 'recruitment_message', 
                          'auto_reactions', 'ping_everyone']:
                    update_fields.append(f"{key} = ?")
                    values.append(value)
            
            if update_fields:
                update_fields.append("last_updated = CURRENT_TIMESTAMP")
                values.append(guild_id)
                
                query = f"UPDATE guild_announcement_config SET {', '.join(update_fields)} WHERE guild_id = ?"
                cursor.execute(query, values)
                
                if cursor.rowcount == 0:
                    # Insert new record
                    self.create_default_config(guild_id)
                    cursor.execute(query, values)
                
                conn.commit()
            
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Error updating guild config: {e}")
            return False
    
    def get_recruitment_status(self, guild_id: int) -> Dict:
        """Get server recruitment status"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT is_recruiting, recruitment_title, recruitment_description, 
                       max_members, current_members, recruitment_requirements, contact_info
                FROM recruitment_status 
                WHERE guild_id = ?
            ''', (guild_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'is_recruiting': row[0],
                    'recruitment_title': row[1],
                    'recruitment_description': row[2],
                    'max_members': row[3],
                    'current_members': row[4],
                    'recruitment_requirements': row[5],
                    'contact_info': row[6]
                }
            else:
                return self.create_default_recruitment_status(guild_id)
                
        except Exception as e:
            logger.error(f"Error getting recruitment status: {e}")
            return {}
    
    def create_default_recruitment_status(self, guild_id: int) -> Dict:
        """Create default recruitment status"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO recruitment_status 
                (guild_id, is_recruiting, recruitment_title, recruitment_description)
                VALUES (?, ?, ?, ?)
            ''', (guild_id, True, 'Join Our Community!', 'We are looking for active members to join our growing community.'))
            
            conn.commit()
            conn.close()
            
            return {
                'is_recruiting': True,
                'recruitment_title': 'Join Our Community!',
                'recruitment_description': 'We are looking for active members to join our growing community.',
                'max_members': 0,
                'current_members': 0,
                'recruitment_requirements': None,
                'contact_info': None
            }
            
        except Exception as e:
            logger.error(f"Error creating default recruitment status: {e}")
            return {}
    
    def update_recruitment_status(self, guild_id: int, **kwargs) -> bool:
        """Update recruitment status"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            update_fields = []
            values = []
            
            for key, value in kwargs.items():
                if key in ['is_recruiting', 'recruitment_title', 'recruitment_description', 
                          'max_members', 'current_members', 'recruitment_requirements', 
                          'contact_info', 'updated_by']:
                    update_fields.append(f"{key} = ?")
                    values.append(value)
            
            if update_fields:
                update_fields.append("last_updated = CURRENT_TIMESTAMP")
                values.append(guild_id)
                
                query = f"UPDATE recruitment_status SET {', '.join(update_fields)} WHERE guild_id = ?"
                cursor.execute(query, values)
                
                if cursor.rowcount == 0:
                    self.create_default_recruitment_status(guild_id)
                    cursor.execute(query, values)
                
                conn.commit()
            
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Error updating recruitment status: {e}")
            return False
    
    def save_announcement(self, guild_id: int, channel_id: int, message_id: int, 
                         announcement_type: str, title: str, content: str, 
                         author_id: int, author_name: str, **kwargs) -> bool:
        """Save announcement to history"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO announcement_history 
                (guild_id, channel_id, message_id, announcement_type, title, content, 
                 image_url, author_id, author_name, ping_everyone, background_style)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (guild_id, channel_id, message_id, announcement_type, title, content,
                  kwargs.get('image_url'), author_id, author_name, 
                  kwargs.get('ping_everyone', False), kwargs.get('background_style', 'space')))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Error saving announcement: {e}")
            return False
    
    def get_announcement_history(self, guild_id: int, limit: int = 10) -> List[Dict]:
        """Get recent announcements"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT title, content, author_name, timestamp, announcement_type, ping_everyone
                FROM announcement_history 
                WHERE guild_id = ? 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (guild_id, limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'title': row[0],
                    'content': row[1],
                    'author_name': row[2],
                    'timestamp': row[3],
                    'announcement_type': row[4],
                    'ping_everyone': row[5]
                }
                for row in rows
            ]
            
        except Exception as e:
            logger.error(f"Error getting announcement history: {e}")
            return []