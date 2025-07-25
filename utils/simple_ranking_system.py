#!/usr/bin/env python3
"""
Simplified Ranking System that works with existing database infrastructure
"""

import logging
from typing import Dict, List, Optional, Any
from PIL import Image, ImageDraw, ImageFont
import io
import discord

logger = logging.getLogger(__name__)

# Global instance for bot integration
_ranking_system_instance = None

def get_simple_ranking_system(bot):
    """Get or create the simple ranking system instance"""
    global _ranking_system_instance
    if _ranking_system_instance is None:
        _ranking_system_instance = SimpleRankingSystem(bot)
    return _ranking_system_instance

class SimpleRankingSystem:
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
        """Create a rank card image"""
        try:
            width, height = 800, 300
            img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            
            # Get rank info
            rank_info = self.get_rank_by_points(user_data.get('total_points', 0))
            next_rank = self.get_next_rank_info(user_data.get('total_points', 0))
            
            # Background
            bg_color = rank_info.get('color', '#2f3136')
            bg_rgb = tuple(int(bg_color[i:i+2], 16) for i in (1, 3, 5))
            draw.rounded_rectangle([(0, 0), (width, height)], radius=20, fill=bg_rgb + (200,))
            
            # Load default font
            try:
                title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
                subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
                small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
            except:
                title_font = ImageFont.load_default()
                subtitle_font = ImageFont.load_default()
                small_font = ImageFont.load_default()
            
            # User info
            username = user.display_name[:20] + "..." if len(user.display_name) > 20 else user.display_name
            draw.text((50, 40), username, fill=(255, 255, 255), font=title_font)
            
            # Rank
            rank_text = f"{rank_info['emoji']} {rank_info['name']} (Level {rank_info['level']})"
            draw.text((50, 85), rank_text, fill=(255, 255, 255), font=subtitle_font)
            
            # Points
            points_text = f"🎯 {user_data.get('total_points', 0):,} Points"
            draw.text((50, 115), points_text, fill=(255, 255, 255), font=small_font)
            
            # Stats
            messages = user_data.get('total_messages', 0)
            voice_mins = user_data.get('total_voice_minutes', 0)
            stats_text = f"💬 {messages:,} Messages  •  🎤 {voice_mins:,} Minutes"
            draw.text((50, 140), stats_text, fill=(200, 200, 200), font=small_font)
            
            # Progress bar
            if next_rank:
                progress_y = height - 60
                bar_width = width - 100
                bar_x = 50
                
                # Background bar
                draw.rounded_rectangle([(bar_x, progress_y), (bar_x + bar_width, progress_y + 15)], 
                                     radius=7, fill=(60, 60, 60))
                
                # Progress
                current_points = user_data.get('total_points', 0)
                current_rank_points = rank_info['points']
                next_rank_points = next_rank['points']
                
                if next_rank_points > current_rank_points:
                    progress = (current_points - current_rank_points) / (next_rank_points - current_rank_points)
                    progress = max(0, min(1, progress))
                    
                    progress_width = int(bar_width * progress)
                    if progress_width > 0:
                        draw.rounded_rectangle([(bar_x, progress_y), (bar_x + progress_width, progress_y + 15)], 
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
            logger.error(f"Error creating rank card: {e}")
            return None
    
    async def get_leaderboard(self, guild_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """Get leaderboard data from database"""
        try:
            import psycopg2
            import os
            
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            query = """
                SELECT user_id, total_points, current_rank, total_messages, total_voice_minutes,
                       ROW_NUMBER() OVER (ORDER BY total_points DESC) as position
                FROM user_rankings 
                WHERE guild_id = %s 
                ORDER BY total_points DESC 
                LIMIT %s
            """
            
            cur.execute(query, (guild_id, limit))
            results = cur.fetchall()
            
            leaderboard = []
            for row in results:
                user_data = {
                    'user_id': row[0],
                    'total_points': row[1],
                    'current_rank': row[2],
                    'total_messages': row[3],
                    'total_voice_minutes': row[4],
                    'position': row[5]
                }
                rank_info = self.get_rank_by_points(user_data['total_points'])
                user_data['rank_info'] = rank_info
                leaderboard.append(user_data)
            
            conn.close()
            return leaderboard
            
        except Exception as e:
            logger.error(f"Error getting leaderboard: {e}")
            return []
    
    async def get_user_rank_data(self, guild_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user ranking data"""
        try:
            import psycopg2
            import os
            
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            query = """
                SELECT id, guild_id, user_id, total_points, current_rank, total_messages, 
                       total_voice_minutes, last_rank_up, created_at, updated_at
                FROM user_rankings 
                WHERE guild_id = %s AND user_id = %s
            """
            
            cur.execute(query, (guild_id, user_id))
            result = cur.fetchone()
            
            if result:
                user_data = {
                    'id': result[0],
                    'guild_id': result[1],
                    'user_id': result[2],
                    'total_points': result[3],
                    'current_rank': result[4],
                    'total_messages': result[5],
                    'total_voice_minutes': result[6],
                    'last_rank_up': result[7],
                    'created_at': result[8],
                    'updated_at': result[9]
                }
                
                rank_info = self.get_rank_by_points(user_data['total_points'])
                next_rank = self.get_next_rank_info(user_data['total_points'])
                
                # Get rank position
                position_query = """
                    SELECT COUNT(*) + 1 FROM user_rankings 
                    WHERE guild_id = %s AND total_points > %s
                """
                cur.execute(position_query, (guild_id, user_data['total_points']))
                rank_position = cur.fetchone()[0]
                
                conn.close()
                
                return {
                    **user_data,
                    "rank_info": rank_info,
                    "next_rank": next_rank,
                    "rank_position": rank_position
                }
            
            conn.close()
            return None
            
        except Exception as e:
            logger.error(f"Error getting user rank data: {e}")
            return None

