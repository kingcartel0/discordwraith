#!/usr/bin/env python3
"""
Advanced Leaderboard System - Track messages, voice activity, daily competitions with podium animations
"""

import discord
from discord.ext import commands, tasks
import psycopg2
from psycopg2 import extras
import asyncio
import os
from datetime import datetime, timedelta, time
import pytz
from typing import Dict, List, Optional, Tuple
import logging
from PIL import Image, ImageDraw, ImageFont
import io
import aiohttp
import json

logger = logging.getLogger(__name__)

class LeaderboardSystem:
    def __init__(self, bot):
        self.bot = bot
        self.db = None
        self.tracking_active = True
        self.daily_reset_time = time(0, 0)  # Midnight UTC
        self.point_values = {
            'gold': 50,
            'silver': 30,
            'bronze': 10,
            'message': 1,
            'voice_minute': 2
        }
        
    def get_db_connection(self):
        """Get database connection"""
        try:
            return psycopg2.connect(os.getenv("DATABASE_URL"))
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            return None
    
    async def get_top_users_alltime(self, guild_id: int, limit: int = 10):
        """Get top users by all-time points"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return []
                
            cursor = conn.cursor(cursor_factory=extras.DictCursor)
            cursor.execute("""
                SELECT user_id, 
                       SUM(points) as total_points,
                       COUNT(CASE WHEN daily_rank = 1 THEN 1 END) as gold_medals,
                       COUNT(CASE WHEN daily_rank = 2 THEN 1 END) as silver_medals,
                       COUNT(CASE WHEN daily_rank = 3 THEN 1 END) as bronze_medals
                FROM leaderboard_stats 
                WHERE guild_id = %s 
                GROUP BY user_id 
                ORDER BY total_points DESC 
                LIMIT %s
            """, (guild_id, limit))
            
            result = cursor.fetchall()
            cursor.close()
            conn.close()
            return result
            
        except Exception as e:
            logger.error(f"Error getting all-time top users: {e}")
            return []
    
    async def get_daily_top_users(self, guild_id: int, date, limit: int = 10):
        """Get top users for a specific date"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return []
                
            cursor = conn.cursor(cursor_factory=extras.DictCursor)
            cursor.execute("""
                SELECT user_id, points, message_count, voice_minutes
                FROM leaderboard_stats 
                WHERE guild_id = %s AND date = %s
                ORDER BY points DESC 
                LIMIT %s
            """, (guild_id, date, limit))
            
            result = cursor.fetchall()
            cursor.close()
            conn.close()
            return result
            
        except Exception as e:
            logger.error(f"Error getting daily top users: {e}")
            return []
    
    async def get_user_stats(self, guild_id: int, user_id: int):
        """Get stats for specific user"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return None
                
            cursor = conn.cursor(cursor_factory=extras.DictCursor)
            cursor.execute("""
                SELECT SUM(points) as total_points,
                       SUM(message_count) as total_messages,
                       SUM(voice_minutes) as total_voice_minutes,
                       COUNT(CASE WHEN daily_rank = 1 THEN 1 END) as gold_medals,
                       COUNT(CASE WHEN daily_rank = 2 THEN 1 END) as silver_medals,
                       COUNT(CASE WHEN daily_rank = 3 THEN 1 END) as bronze_medals
                FROM leaderboard_stats 
                WHERE guild_id = %s AND user_id = %s
            """, (guild_id, user_id))
            
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            return result
            
        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            return None

    async def track_message(self, guild_id: int, user_id: int):
        """Track a user's message activity"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return
                
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO leaderboard_stats (guild_id, user_id, date, message_count, points)
                VALUES (%s, %s, CURRENT_DATE, 1, %s)
                ON CONFLICT (user_id, guild_id, date)
                DO UPDATE SET 
                    message_count = leaderboard_stats.message_count + 1,
                    points = leaderboard_stats.points + %s
            """, (guild_id, user_id, self.point_values['message'], self.point_values['message']))
            
            conn.commit()
            cursor.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error tracking message for user {user_id}: {e}")
    
    async def track_voice_time(self, guild_id: int, user_id: int, minutes: int):
        """Track a user's voice activity"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return
                
            cursor = conn.cursor()
            points = minutes * self.point_values['voice_minute']
            cursor.execute("""
                INSERT INTO leaderboard_stats (guild_id, user_id, date, voice_time_minutes, points)
                VALUES (%s, %s, CURRENT_DATE, %s, %s)
                ON CONFLICT (user_id, guild_id, date)
                DO UPDATE SET 
                    voice_time_minutes = leaderboard_stats.voice_time_minutes + %s,
                    points = leaderboard_stats.points + %s
            """, (guild_id, user_id, minutes, points, minutes, points))
            
            conn.commit()
            cursor.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error tracking voice time for user {user_id}: {e}")
    
    async def get_daily_leaderboard(self, guild_id: int, date=None):
        """Get daily leaderboard data"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return {'top_talkers': [], 'top_voice': []}
                
            cursor = conn.cursor(cursor_factory=extras.RealDictCursor)
            
            if date is None:
                date = datetime.now().date()
            
            # Top message senders
            cursor.execute("""
                SELECT user_id, message_count, points
                FROM leaderboard_stats
                WHERE guild_id = %s AND date = %s AND message_count > 0
                ORDER BY message_count DESC
                LIMIT 10
            """, (guild_id, date))
            top_talkers = cursor.fetchall()
            
            # Top voice users
            cursor.execute("""
                SELECT user_id, voice_time_minutes, points
                FROM leaderboard_stats
                WHERE guild_id = %s AND date = %s AND voice_time_minutes > 0
                ORDER BY voice_time_minutes DESC
                LIMIT 10
            """, (guild_id, date))
            top_voice = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            return {
                'top_talkers': top_talkers,
                'top_voice': top_voice,
                'date': date
            }
            
        except Exception as e:
            logger.error(f"Error getting daily leaderboard: {e}")
            return {'top_talkers': [], 'top_voice': []}
    
    async def get_user_stats(self, guild_id: int, user_id: int):
        """Get user statistics"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return {}
                
            cursor = conn.cursor(cursor_factory=extras.RealDictCursor)
            
            # Today's stats
            cursor.execute("""
                SELECT message_count, voice_time_minutes, points
                FROM leaderboard_stats
                WHERE guild_id = %s AND user_id = %s AND date = CURRENT_DATE
            """, (guild_id, user_id))
            today_stats = cursor.fetchone() or {'message_count': 0, 'voice_time_minutes': 0, 'points': 0}
            
            # Medal counts
            cursor.execute("""
                SELECT medal_type, COUNT(*) as count
                FROM leaderboard_medals
                WHERE guild_id = %s AND user_id = %s
                GROUP BY medal_type
            """, (guild_id, user_id))
            medals = cursor.fetchall()
            
            # Total points
            cursor.execute("""
                SELECT SUM(points) as total_points
                FROM leaderboard_stats
                WHERE guild_id = %s AND user_id = %s
            """, (guild_id, user_id))
            total_points = cursor.fetchone()['total_points'] or 0
            
            cursor.close()
            conn.close()
            
            medal_counts = {'gold': 0, 'silver': 0, 'bronze': 0}
            for medal in medals:
                medal_counts[medal['medal_type']] = medal['count']
            
            return {
                'today_messages': today_stats['message_count'],
                'today_voice_minutes': today_stats['voice_time_minutes'],
                'today_points': today_stats['points'],
                'total_points': total_points,
                'gold_medals': medal_counts['gold'],
                'silver_medals': medal_counts['silver'],
                'bronze_medals': medal_counts['bronze']
            }
            
        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            return {}
            
            return {
                'date': date,
                'top_talkers': top_talkers,
                'top_voice': top_voice
            }
        except Exception as e:
            logger.error(f"Error getting daily top users: {e}")
            return {'date': date, 'top_talkers': [], 'top_voice': []}
    
    async def save_daily_leaderboard(self, guild_id: int, leaderboard_data: Dict):
        """Save daily leaderboard results"""
        try:
            talkers = leaderboard_data['top_talkers']
            voice_users = leaderboard_data['top_voice']
            
            # Prepare data with safe indexing
            await self.db.execute("""
                INSERT INTO daily_leaderboards (
                    guild_id, date,
                    top_talker_user_id, top_talker_count,
                    second_talker_user_id, second_talker_count,
                    third_talker_user_id, third_talker_count,
                    top_voice_user_id, top_voice_minutes,
                    second_voice_user_id, second_voice_minutes,
                    third_voice_user_id, third_voice_minutes
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                ON CONFLICT (guild_id, date) DO UPDATE SET
                    top_talker_user_id = $3, top_talker_count = $4,
                    second_talker_user_id = $5, second_talker_count = $6,
                    third_talker_user_id = $7, third_talker_count = $8,
                    top_voice_user_id = $9, top_voice_minutes = $10,
                    second_voice_user_id = $11, second_voice_minutes = $12,
                    third_voice_user_id = $13, third_voice_minutes = $14
            """, 
                guild_id, leaderboard_data['date'],
                talkers[0]['user_id'] if len(talkers) > 0 else None,
                talkers[0]['message_count'] if len(talkers) > 0 else None,
                talkers[1]['user_id'] if len(talkers) > 1 else None,
                talkers[1]['message_count'] if len(talkers) > 1 else None,
                talkers[2]['user_id'] if len(talkers) > 2 else None,
                talkers[2]['message_count'] if len(talkers) > 2 else None,
                voice_users[0]['user_id'] if len(voice_users) > 0 else None,
                voice_users[0]['voice_time_minutes'] if len(voice_users) > 0 else None,
                voice_users[1]['user_id'] if len(voice_users) > 1 else None,
                voice_users[1]['voice_time_minutes'] if len(voice_users) > 1 else None,
                voice_users[2]['user_id'] if len(voice_users) > 2 else None,
                voice_users[2]['voice_time_minutes'] if len(voice_users) > 2 else None
            )
            
            logger.info(f"Daily leaderboard saved for guild {guild_id}")
            
        except Exception as e:
            logger.error(f"Error saving daily leaderboard: {e}")
    
    async def award_daily_medals(self, guild_id: int, leaderboard_data: Dict):
        """Award medals and roles to daily winners"""
        try:
            # Award medals for top talkers
            talkers = leaderboard_data['top_talkers']
            for i, talker in enumerate(talkers[:3]):
                medal_type = ['gold', 'silver', 'bronze'][i]
                await self.award_medal(guild_id, talker['user_id'], medal_type, 'messages')
            
            # Award medals for top voice users
            voice_users = leaderboard_data['top_voice']
            for i, voice_user in enumerate(voice_users[:3]):
                medal_type = ['gold', 'silver', 'bronze'][i]
                await self.award_medal(guild_id, voice_user['user_id'], medal_type, 'voice')
                
        except Exception as e:
            logger.error(f"Error awarding daily medals: {e}")
    
    async def award_medal(self, guild_id: int, user_id: int, medal_type: str, category: str):
        """Award a medal to a user and update their points"""
        try:
            # Update medal count
            medal_column = f"{medal_type}_medals"
            await self.db.execute(f"""
                INSERT INTO user_points (guild_id, user_id, total_points, {medal_column})
                VALUES ($1, $2, $3, 1)
                ON CONFLICT (guild_id, user_id)
                DO UPDATE SET 
                    total_points = user_points.total_points + $3,
                    {medal_column} = user_points.{medal_column} + 1,
                    last_updated = CURRENT_TIMESTAMP
            """, guild_id, user_id, self.point_values[medal_type])
            
            # Award role if configured
            await self.assign_leaderboard_role(guild_id, user_id, medal_type, category)
            
            logger.info(f"Awarded {medal_type} medal to user {user_id} for {category}")
            
        except Exception as e:
            logger.error(f"Error awarding {medal_type} medal: {e}")
    
    async def assign_leaderboard_role(self, guild_id: int, user_id: int, medal_type: str, category: str):
        """Assign leaderboard role to user"""
        try:
            # Get configured role
            role_data = await self.db.fetchrow("""
                SELECT role_id FROM leaderboard_roles
                WHERE guild_id = $1 AND role_type = $2 AND category = $3
            """, guild_id, medal_type, category)
            
            if role_data:
                guild = self.bot.get_guild(guild_id)
                if guild:
                    member = guild.get_member(user_id)
                    role = guild.get_role(role_data['role_id'])
                    
                    if member and role:
                        # Remove other leaderboard roles of same category first
                        for other_type in ['gold', 'silver', 'bronze']:
                            if other_type != medal_type:
                                other_role_data = await self.db.fetchrow("""
                                    SELECT role_id FROM leaderboard_roles
                                    WHERE guild_id = $1 AND role_type = $2 AND category = $3
                                """, guild_id, other_type, category)
                                
                                if other_role_data:
                                    other_role = guild.get_role(other_role_data['role_id'])
                                    if other_role and other_role in member.roles:
                                        await member.remove_roles(other_role)
                        
                        # Add new role
                        await member.add_roles(role)
                        logger.info(f"Assigned {medal_type} {category} role to user {user_id}")
                        
        except Exception as e:
            logger.error(f"Error assigning role: {e}")
    
    async def create_podium_image(self, guild_id: int, leaderboard_data: Dict) -> discord.File:
        """Create animated podium leaderboard image"""
        try:
            # Create base image (800x600)
            img = Image.new('RGB', (800, 600), color=(23, 28, 36))
            draw = ImageDraw.Draw(img)
            
            # Try to load fonts
            try:
                title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
                name_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
                stat_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
            except:
                title_font = ImageFont.load_default()
                name_font = ImageFont.load_default()
                stat_font = ImageFont.load_default()
            
            # Title
            date_str = leaderboard_data['date'].strftime("%B %d, %Y")
            draw.text((400, 30), f"Daily Leaderboard - {date_str}", 
                     fill=(255, 255, 255), font=title_font, anchor="mt")
            
            # Draw podiums for messages
            await self.draw_podium_section(draw, leaderboard_data['top_talkers'], 
                                         "TOP TALKERS", (50, 100), name_font, stat_font, "messages")
            
            # Draw podiums for voice
            await self.draw_podium_section(draw, leaderboard_data['top_voice'], 
                                         "TOP VOICE USERS", (450, 100), name_font, stat_font, "minutes")
            
            # Convert to bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            
            return discord.File(img_bytes, filename='daily_leaderboard.png')
            
        except Exception as e:
            logger.error(f"Error creating podium image: {e}")
            return None
    
    async def draw_podium_section(self, draw, users: List, title: str, pos: Tuple, name_font, stat_font, stat_type: str):
        """Draw a podium section on the image"""
        try:
            # Section title
            draw.text((pos[0] + 150, pos[1]), title, fill=(255, 255, 255), font=name_font, anchor="mt")
            
            # Podium colors
            colors = [(255, 215, 0), (192, 192, 192), (205, 127, 50)]  # Gold, Silver, Bronze
            podium_heights = [120, 100, 80]
            podium_widths = [80, 70, 60]
            positions = [(pos[0] + 110, pos[1] + 180), (pos[0] + 50, pos[1] + 200), (pos[0] + 170, pos[1] + 220)]
            
            for i, user_data in enumerate(users[:3]):
                if i < len(colors):
                    # Draw podium
                    x, y = positions[i]
                    width = podium_widths[i]
                    height = podium_heights[i]
                    
                    draw.rectangle([x, y, x + width, y + height], fill=colors[i])
                    
                    # Position number
                    draw.text((x + width//2, y - 20), str(i + 1), 
                             fill=(255, 255, 255), font=name_font, anchor="mt")
                    
                    # User name (shortened)
                    guild = self.bot.get_guild(list(self.bot.guilds)[0].id)  # Get first guild as fallback
                    user_name = f"User {user_data['user_id']}"
                    try:
                        if guild:
                            member = guild.get_member(user_data['user_id'])
                            if member:
                                user_name = member.display_name[:12]
                    except:
                        pass
                    
                    draw.text((x + width//2, y - 40), user_name, 
                             fill=(255, 255, 255), font=stat_font, anchor="mt")
                    
                    # Stats
                    if stat_type == "messages":
                        stat_text = f"{user_data['message_count']} msgs"
                    else:
                        stat_text = f"{user_data['voice_time_minutes']} min"
                    
                    draw.text((x + width//2, y + height + 10), stat_text, 
                             fill=(255, 255, 255), font=stat_font, anchor="mt")
                    
        except Exception as e:
            logger.error(f"Error drawing podium section: {e}")
    
    @tasks.loop(time=time(0, 1))  # Run at 00:01 UTC daily
    async def daily_leaderboard_task(self):
        """Daily task to process leaderboards and award medals"""
        try:
            logger.info("Starting daily leaderboard processing...")
            
            yesterday = (datetime.now() - timedelta(days=1)).date()
            
            # Process each guild
            for guild in self.bot.guilds:
                try:
                    # Get yesterday's leaderboard
                    leaderboard_data = await self.get_daily_top_users(guild.id, yesterday)
                    
                    if leaderboard_data['top_talkers'] or leaderboard_data['top_voice']:
                        # Save leaderboard
                        await self.save_daily_leaderboard(guild.id, leaderboard_data)
                        
                        # Award medals and roles
                        await self.award_daily_medals(guild.id, leaderboard_data)
                        
                        # Create and send leaderboard image
                        podium_image = await self.create_podium_image(guild.id, leaderboard_data)
                        
                        if podium_image:
                            # Find leaderboard channel or general channel
                            leaderboard_channel = None
                            for channel in guild.text_channels:
                                if 'leaderboard' in channel.name.lower() or 'rankings' in channel.name.lower():
                                    leaderboard_channel = channel
                                    break
                            
                            if not leaderboard_channel:
                                leaderboard_channel = guild.system_channel or guild.text_channels[0]
                            
                            if leaderboard_channel:
                                embed = discord.Embed(
                                    title="🏆 Daily Leaderboard Results",
                                    description=f"Congratulations to yesterday's top performers!\n**{yesterday.strftime('%B %d, %Y')}**",
                                    color=0xFFD700
                                )
                                
                                # Add winners to embed
                                if leaderboard_data['top_talkers']:
                                    top_talker = leaderboard_data['top_talkers'][0]
                                    user = guild.get_member(top_talker['user_id'])
                                    embed.add_field(
                                        name="💬 Top Talker",
                                        value=f"🥇 {user.mention if user else 'Unknown User'}\n{top_talker['message_count']} messages",
                                        inline=True
                                    )
                                
                                if leaderboard_data['top_voice']:
                                    top_voice = leaderboard_data['top_voice'][0]
                                    user = guild.get_member(top_voice['user_id'])
                                    embed.add_field(
                                        name="🎤 Top Voice User",
                                        value=f"🥇 {user.mention if user else 'Unknown User'}\n{top_voice['voice_time_minutes']} minutes",
                                        inline=True
                                    )
                                
                                embed.add_field(
                                    name="🎁 Rewards",
                                    value="Gold: 50 points\nSilver: 30 points\nBronze: 10 points",
                                    inline=False
                                )
                                
                                await leaderboard_channel.send(embed=embed, file=podium_image)
                                logger.info(f"Sent daily leaderboard for guild {guild.name}")
                        
                except Exception as e:
                    logger.error(f"Error processing daily leaderboard for guild {guild.id}: {e}")
            
            logger.info("Daily leaderboard processing completed")
            
        except Exception as e:
            logger.error(f"Error in daily leaderboard task: {e}")
    
    @tasks.loop(minutes=5)
    async def activity_tracker(self):
        """Background task to track voice activity"""
        try:
            if not self.tracking_active:
                return
            
            for guild in self.bot.guilds:
                for voice_channel in guild.voice_channels:
                    for member in voice_channel.members:
                        if not member.bot:
                            # Track 5 minutes of voice time
                            await self.track_voice_time(guild.id, member.id, 5)
                            
        except Exception as e:
            logger.error(f"Error in activity tracker: {e}")
    
    @daily_leaderboard_task.before_loop
    @activity_tracker.before_loop
    async def before_tasks(self):
        """Wait for bot to be ready before starting tasks"""
        await self.bot.wait_until_ready()
    
    async def get_user_stats(self, guild_id: int, user_id: int) -> Dict:
        """Get comprehensive user statistics"""
        try:
            user_data = await self.db.fetchrow("""
                SELECT total_points, gold_medals, silver_medals, bronze_medals
                FROM user_points
                WHERE guild_id = $1 AND user_id = $2
            """, guild_id, user_id)
            
            today_data = await self.db.fetchrow("""
                SELECT message_count, voice_time_minutes
                FROM user_activity
                WHERE guild_id = $1 AND user_id = $2 AND date = CURRENT_DATE
            """, guild_id, user_id)
            
            return {
                'total_points': user_data['total_points'] if user_data else 0,
                'gold_medals': user_data['gold_medals'] if user_data else 0,
                'silver_medals': user_data['silver_medals'] if user_data else 0,
                'bronze_medals': user_data['bronze_medals'] if user_data else 0,
                'today_messages': today_data['message_count'] if today_data else 0,
                'today_voice_minutes': today_data['voice_time_minutes'] if today_data else 0
            }
            
        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            return {}
    
    async def get_top_users_alltime(self, guild_id: int, limit: int = 10) -> List:
        """Get all-time top users by points"""
        try:
            return await self.db.fetch("""
                SELECT user_id, total_points, gold_medals, silver_medals, bronze_medals
                FROM user_points
                WHERE guild_id = $1
                ORDER BY total_points DESC
                LIMIT $2
            """, guild_id, limit)
        except Exception as e:
            logger.error(f"Error getting top users: {e}")
            return []

# Event handlers for the leaderboard system
class LeaderboardEvents(commands.Cog):
    def __init__(self, bot, leaderboard_system):
        self.bot = bot
        self.leaderboard = leaderboard_system
        self.voice_sessions = {}  # Track voice session start times
    
    @commands.Cog.listener()
    async def on_message(self, message):
        """Track message activity"""
        if message.author.bot or not message.guild:
            return
        
        await self.leaderboard.track_message(message.guild.id, message.author.id)
    
    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        """Track voice activity"""
        if member.bot:
            return
        
        current_time = datetime.now()
        
        # User joined voice
        if before.channel is None and after.channel is not None:
            self.voice_sessions[member.id] = current_time
        
        # User left voice
        elif before.channel is not None and after.channel is None:
            if member.id in self.voice_sessions:
                session_start = self.voice_sessions.pop(member.id)
                session_duration = (current_time - session_start).total_seconds() / 60  # Minutes
                
                if session_duration > 1:  # Only track sessions longer than 1 minute
                    await self.leaderboard.track_voice_time(
                        member.guild.id, 
                        member.id, 
                        int(session_duration)
                    )