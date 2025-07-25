#!/usr/bin/env python3
"""
Custom Ranking System with Image-Based Rank Up Messages
Creates beautiful rank cards and handles rank progression with custom images
"""

import discord
from discord.ext import commands
import asyncio
import logging
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime, timedelta
import json
import os
from PIL import Image, ImageDraw, ImageFont
import io
import requests
from utils.database_connection import get_db_connection

logger = logging.getLogger(__name__)

class CustomRankingSystem:
    def __init__(self, bot):
        self.bot = bot
        self.rank_thresholds = {
            1: {"name": "Newcomer", "points": 0, "color": "#95a5a6", "emoji": "🆕"},
            2: {"name": "Member", "points": 100, "color": "#3498db", "emoji": "👤"},
            3: {"name": "Active", "points": 500, "color": "#2ecc71", "emoji": "⚡"},
            4: {"name": "Contributor", "points": 1000, "color": "#f39c12", "emoji": "🌟"},
            5: {"name": "Veteran", "points": 2500, "color": "#e74c3c", "emoji": "🔥"},
            6: {"name": "Elite", "points": 5000, "color": "#9b59b6", "emoji": "💎"},
            7: {"name": "Legend", "points": 10000, "color": "#1abc9c", "emoji": "👑"},
            8: {"name": "Master", "points": 25000, "color": "#e67e22", "emoji": "🏆"},
            9: {"name": "Grandmaster", "points": 50000, "color": "#8e44ad", "emoji": "🎯"},
            10: {"name": "Champion", "points": 100000, "color": "#d4af37", "emoji": "⭐"}
        }
        self.db = None
        # Initialize tables asynchronously when needed
    
    async def initialize_ranking_tables(self):
        """Initialize ranking system database tables"""
        try:
            conn = await get_db_connection()
            
            # Create user rankings table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS user_rankings (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    user_id BIGINT NOT NULL,
                    total_points INTEGER DEFAULT 0,
                    current_rank INTEGER DEFAULT 1,
                    total_messages INTEGER DEFAULT 0,
                    total_voice_minutes INTEGER DEFAULT 0,
                    last_rank_up TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id, user_id)
                )
            """)
            
            # Create rank up history table
            await db_manager.execute("""
                CREATE TABLE IF NOT EXISTS rank_up_history (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    user_id BIGINT NOT NULL,
                    old_rank INTEGER NOT NULL,
                    new_rank INTEGER NOT NULL,
                    points_at_rankup INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create custom rank images table
            await db_manager.execute("""
                CREATE TABLE IF NOT EXISTS custom_rank_images (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    rank_level INTEGER NOT NULL,
                    image_url TEXT,
                    background_color TEXT DEFAULT '#2f3136',
                    text_color TEXT DEFAULT '#ffffff',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id, rank_level)
                )
            """)
            
            logger.info("✅ Custom ranking system tables initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing ranking tables: {e}")
    
    def get_rank_by_points(self, points: int) -> Dict[str, Any]:
        """Get rank information based on points"""
        for rank_level in reversed(range(1, 11)):
            if points >= self.rank_thresholds[rank_level]["points"]:
                return {
                    "level": rank_level,
                    **self.rank_thresholds[rank_level]
                }
        return {
            "level": 1,
            **self.rank_thresholds[1]
        }
    
    def get_next_rank_info(self, current_points: int) -> Optional[Dict[str, Any]]:
        """Get information about the next rank"""
        current_rank = self.get_rank_by_points(current_points)
        next_level = current_rank["level"] + 1
        
        if next_level <= 10:
            next_rank = self.rank_thresholds[next_level]
            points_needed = next_rank["points"] - current_points
            return {
                "level": next_level,
                "points_needed": points_needed,
                **next_rank
            }
        return None
    
    async def create_rank_card(self, user: discord.User, guild_id: int, user_data: Dict[str, Any]) -> discord.File:
        """Create a beautiful rank card image"""
        try:
            # Card dimensions
            width, height = 800, 300
            
            # Create image with rounded corners
            img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            
            # Get rank info
            rank_info = self.get_rank_by_points(user_data.get('total_points', 0))
            next_rank = self.get_next_rank_info(user_data.get('total_points', 0))
            
            # Background gradient
            bg_color = rank_info.get('color', '#2f3136')
            bg_rgb = tuple(int(bg_color[i:i+2], 16) for i in (1, 3, 5))
            
            # Draw rounded rectangle background
            corner_radius = 20
            draw.rounded_rectangle([(0, 0), (width, height)], radius=corner_radius, fill=bg_rgb + (200,))
            
            # Draw border
            draw.rounded_rectangle([(5, 5), (width-5, height-5)], radius=corner_radius, outline=bg_rgb + (255,), width=3)
            
            # Try to load fonts (fallback to default if not available)
            try:
                title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
                subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
                small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
            except:
                title_font = ImageFont.load_default()
                subtitle_font = ImageFont.load_default()
                small_font = ImageFont.load_default()
            
            # User avatar placeholder (circle)
            avatar_size = 120
            avatar_x, avatar_y = 30, 90
            
            # Draw avatar circle background
            draw.ellipse([(avatar_x, avatar_y), (avatar_x + avatar_size, avatar_y + avatar_size)], 
                        fill=(255, 255, 255, 100), outline=(255, 255, 255, 200), width=3)
            
            # User info area
            info_x = avatar_x + avatar_size + 30
            
            # Username
            username = user.display_name[:20] + "..." if len(user.display_name) > 20 else user.display_name
            draw.text((info_x, 40), username, fill=(255, 255, 255), font=title_font)
            
            # Rank
            rank_text = f"{rank_info['emoji']} {rank_info['name']} (Level {rank_info['level']})"
            draw.text((info_x, 85), rank_text, fill=(255, 255, 255), font=subtitle_font)
            
            # Points
            points_text = f"🎯 {user_data.get('total_points', 0):,} Points"
            draw.text((info_x, 115), points_text, fill=(255, 255, 255), font=small_font)
            
            # Stats
            messages = user_data.get('total_messages', 0)
            voice_mins = user_data.get('total_voice_minutes', 0)
            stats_text = f"💬 {messages:,} Messages  •  🎤 {voice_mins:,} Minutes"
            draw.text((info_x, 140), stats_text, fill=(200, 200, 200), font=small_font)
            
            # Progress bar for next rank
            if next_rank:
                progress_y = height - 60
                bar_width = width - 60
                bar_height = 15
                bar_x = 30
                
                # Background bar
                draw.rounded_rectangle([(bar_x, progress_y), (bar_x + bar_width, progress_y + bar_height)], 
                                     radius=7, fill=(60, 60, 60))
                
                # Progress calculation
                current_points = user_data.get('total_points', 0)
                current_rank_points = rank_info['points']
                next_rank_points = next_rank['points']
                
                if next_rank_points > current_rank_points:
                    progress = (current_points - current_rank_points) / (next_rank_points - current_rank_points)
                    progress = max(0, min(1, progress))
                    
                    progress_width = int(bar_width * progress)
                    if progress_width > 0:
                        draw.rounded_rectangle([(bar_x, progress_y), (bar_x + progress_width, progress_y + bar_height)], 
                                             radius=7, fill=bg_rgb)
                
                # Progress text
                progress_text = f"Next: {next_rank['emoji']} {next_rank['name']} ({next_rank['points_needed']:,} points needed)"
                draw.text((bar_x, progress_y - 25), progress_text, fill=(200, 200, 200), font=small_font)
            
            # Save to bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            
            return discord.File(img_bytes, filename=f"rank_card_{user.id}.png")
            
        except Exception as e:
            logger.error(f"❌ Error creating rank card: {e}")
            return None
    
    async def create_rank_up_image(self, user: discord.User, old_rank: Dict, new_rank: Dict) -> discord.File:
        """Create a rank up celebration image"""
        try:
            width, height = 900, 400
            img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            
            # Gradient background
            new_color = new_rank.get('color', '#2f3136')
            new_rgb = tuple(int(new_color[i:i+2], 16) for i in (1, 3, 5))
            
            # Draw celebration background
            draw.rounded_rectangle([(0, 0), (width, height)], radius=25, fill=new_rgb + (230,))
            
            # Sparkle effect corners
            sparkles = "✨🎉⭐🌟💫"
            for i, sparkle in enumerate(sparkles):
                x = 50 + i * 150
                y = 30
                draw.text((x, y), sparkle, fill=(255, 255, 255), font=ImageFont.load_default())
                draw.text((x, height - 60), sparkle, fill=(255, 255, 255), font=ImageFont.load_default())
            
            try:
                big_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
                medium_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
                small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
            except:
                big_font = ImageFont.load_default()
                medium_font = ImageFont.load_default()
                small_font = ImageFont.load_default()
            
            # Main title
            title = "🎉 RANK UP! 🎉"
            title_bbox = draw.textbbox((0, 0), title, font=big_font)
            title_x = (width - (title_bbox[2] - title_bbox[0])) // 2
            draw.text((title_x, 80), title, fill=(255, 255, 255), font=big_font)
            
            # User name
            username = user.display_name
            user_bbox = draw.textbbox((0, 0), username, font=medium_font)
            user_x = (width - (user_bbox[2] - user_bbox[0])) // 2
            draw.text((user_x, 140), username, fill=(255, 255, 255), font=medium_font)
            
            # Rank progression
            progression = f"{old_rank['emoji']} {old_rank['name']} → {new_rank['emoji']} {new_rank['name']}"
            prog_bbox = draw.textbbox((0, 0), progression, font=small_font)
            prog_x = (width - (prog_bbox[2] - prog_bbox[0])) // 2
            draw.text((prog_x, 190), progression, fill=(255, 255, 255), font=small_font)
            
            # Congratulations message
            congrats = f"You've reached Level {new_rank['level']}!"
            congrats_bbox = draw.textbbox((0, 0), congrats, font=small_font)
            congrats_x = (width - (congrats_bbox[2] - congrats_bbox[0])) // 2
            draw.text((congrats_x, 230), congrats, fill=(200, 200, 200), font=small_font)
            
            # Save to bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            
            return discord.File(img_bytes, filename=f"rankup_{user.id}.png")
            
        except Exception as e:
            logger.error(f"❌ Error creating rank up image: {e}")
            return None
    
    async def add_points(self, guild_id: int, user_id: int, points: int, source: str = "activity") -> Dict[str, Any]:
        """Add points to a user and check for rank up"""
        try:
            db_manager = DatabaseConnectionManager()
            
            # Ensure tables are initialized
            await self.initialize_ranking_tables()
            
            # Get current user data
            result = await db_manager.fetchrow("""
                SELECT * FROM user_rankings 
                WHERE guild_id = $1 AND user_id = $2
            """, guild_id, user_id)
            
            if result:
                old_points = result['total_points']
                new_points = old_points + points
                old_rank_info = self.get_rank_by_points(old_points)
                new_rank_info = self.get_rank_by_points(new_points)
                
                # Update points
                if source == "message":
                    await db_manager.execute("""
                        UPDATE user_rankings 
                        SET total_points = $3, total_messages = total_messages + 1, updated_at = CURRENT_TIMESTAMP
                        WHERE guild_id = $1 AND user_id = $2
                    """, guild_id, user_id, new_points)
                elif source == "voice":
                    await db_manager.execute("""
                        UPDATE user_rankings 
                        SET total_points = $3, total_voice_minutes = total_voice_minutes + 1, updated_at = CURRENT_TIMESTAMP
                        WHERE guild_id = $1 AND user_id = $2
                    """, guild_id, user_id, new_points)
                else:
                    await db_manager.execute("""
                        UPDATE user_rankings 
                        SET total_points = $3, updated_at = CURRENT_TIMESTAMP
                        WHERE guild_id = $1 AND user_id = $2
                    """, guild_id, user_id, new_points)
                
                # Check for rank up
                ranked_up = new_rank_info['level'] > old_rank_info['level']
                if ranked_up:
                    # Update rank and record rank up
                    await db_manager.execute("""
                        UPDATE user_rankings 
                        SET current_rank = $3, last_rank_up = CURRENT_TIMESTAMP
                        WHERE guild_id = $1 AND user_id = $2
                    """, guild_id, user_id, new_rank_info['level'])
                    
                    # Record rank up history
                    await db_manager.execute("""
                        INSERT INTO rank_up_history (guild_id, user_id, old_rank, new_rank, points_at_rankup)
                        VALUES ($1, $2, $3, $4, $5)
                    """, guild_id, user_id, old_rank_info['level'], new_rank_info['level'], new_points)
                
                return {
                    "ranked_up": ranked_up,
                    "old_rank": old_rank_info,
                    "new_rank": new_rank_info,
                    "old_points": old_points,
                    "new_points": new_points
                }
            else:
                # Create new user
                rank_info = self.get_rank_by_points(points)
                await db_manager.execute("""
                    INSERT INTO user_rankings (guild_id, user_id, total_points, current_rank, total_messages, total_voice_minutes)
                    VALUES ($1, $2, $3, $4, $5, $6)
                """, guild_id, user_id, points, rank_info['level'], 
                    1 if source == "message" else 0, 
                    1 if source == "voice" else 0)
                
                return {
                    "ranked_up": False,
                    "old_rank": self.rank_thresholds[1],
                    "new_rank": rank_info,
                    "old_points": 0,
                    "new_points": points
                }
                
        except Exception as e:
            logger.error(f"❌ Error adding points: {e}")
            return None
    
    async def get_user_rank_data(self, guild_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Get complete ranking data for a user"""
        try:
            db_manager = DatabaseConnectionManager()
            
            # Ensure tables are initialized
            await self.initialize_ranking_tables()
            
            result = await db_manager.fetchrow("""
                SELECT * FROM user_rankings 
                WHERE guild_id = $1 AND user_id = $2
            """, guild_id, user_id)
            
            if result:
                user_data = dict(result)
                rank_info = self.get_rank_by_points(user_data['total_points'])
                next_rank = self.get_next_rank_info(user_data['total_points'])
                
                # Get user's rank position
                rank_position = await db_manager.fetchval("""
                    SELECT COUNT(*) + 1 FROM user_rankings 
                    WHERE guild_id = $1 AND total_points > $2
                """, guild_id, user_data['total_points'])
                
                return {
                    **user_data,
                    "rank_info": rank_info,
                    "next_rank": next_rank,
                    "rank_position": rank_position
                }
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting user rank data: {e}")
            return None
    
    async def get_leaderboard(self, guild_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """Get real leaderboard data with rankings"""
        try:
            db_manager = DatabaseConnectionManager()
            
            # Ensure tables are initialized
            await self.initialize_ranking_tables()
            
            results = await db_manager.fetch("""
                SELECT user_id, total_points, current_rank, total_messages, total_voice_minutes,
                       ROW_NUMBER() OVER (ORDER BY total_points DESC) as position
                FROM user_rankings 
                WHERE guild_id = $1 
                ORDER BY total_points DESC 
                LIMIT $2
            """, guild_id, limit)
            
            leaderboard = []
            for row in results:
                user_data = dict(row)
                rank_info = self.get_rank_by_points(user_data['total_points'])
                user_data['rank_info'] = rank_info
                leaderboard.append(user_data)
            
            return leaderboard
            
        except Exception as e:
            logger.error(f"❌ Error getting leaderboard: {e}")
            return []

# Global instance
ranking_system = None

def get_ranking_system(bot):
    """Get or create ranking system instance"""
    global ranking_system
    if ranking_system is None:
        ranking_system = CustomRankingSystem(bot)
    return ranking_system