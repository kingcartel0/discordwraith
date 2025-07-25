#!/usr/bin/env python3
"""
Fix leaderboard tracking system by adding proper event handlers
"""

import discord
import asyncio
import psycopg2
import os
import logging
from datetime import datetime, timezone
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LeaderboardEventFixer:
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        self.guild_id = 872042429472178208
        self.lifecycle_channel_id = 1328948377810894858
    
    def get_db_connection(self):
        return psycopg2.connect(self.database_url)
    
    async def track_message_activity(self, user_id, guild_id):
        """Track message activity and award points"""
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            # Update or insert user ranking with message activity
            cur.execute("""
                INSERT INTO user_rankings (guild_id, user_id, total_points, total_messages, current_rank, updated_at)
                VALUES (%s, %s, 1, 1, 1, NOW())
                ON CONFLICT (guild_id, user_id) 
                DO UPDATE SET 
                    total_points = user_rankings.total_points + 1,
                    total_messages = user_rankings.total_messages + 1,
                    updated_at = NOW()
            """, (guild_id, user_id))
            
            # Check for rank up
            cur.execute("""
                SELECT total_points, current_rank FROM user_rankings 
                WHERE guild_id = %s AND user_id = %s
            """, (guild_id, user_id))
            
            result = cur.fetchone()
            if result:
                points, current_rank = result
                new_rank = self.calculate_rank_from_points(points)
                
                if new_rank > current_rank:
                    # Update rank
                    cur.execute("""
                        UPDATE user_rankings 
                        SET current_rank = %s, last_rank_up = NOW()
                        WHERE guild_id = %s AND user_id = %s
                    """, (new_rank, guild_id, user_id))
                    
                    # Record rank up
                    cur.execute("""
                        INSERT INTO rank_up_history (guild_id, user_id, old_rank, new_rank, points_at_rankup)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (guild_id, user_id, current_rank, new_rank, points))
                    
                    conn.commit()
                    return {"ranked_up": True, "old_rank": current_rank, "new_rank": new_rank, "points": points}
            
            conn.commit()
            conn.close()
            return {"ranked_up": False}
            
        except Exception as e:
            logger.error(f"Error tracking message: {e}")
            return {"ranked_up": False}
    
    async def track_voice_activity(self, user_id, guild_id, minutes):
        """Track voice activity and award points"""
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            points = minutes * 2  # 2 points per minute
            
            # Update or insert user ranking with voice activity
            cur.execute("""
                INSERT INTO user_rankings (guild_id, user_id, total_points, total_voice_minutes, current_rank, updated_at)
                VALUES (%s, %s, %s, %s, 1, NOW())
                ON CONFLICT (guild_id, user_id) 
                DO UPDATE SET 
                    total_points = user_rankings.total_points + %s,
                    total_voice_minutes = user_rankings.total_voice_minutes + %s,
                    updated_at = NOW()
            """, (guild_id, user_id, points, minutes, points, minutes))
            
            # Check for rank up
            cur.execute("""
                SELECT total_points, current_rank FROM user_rankings 
                WHERE guild_id = %s AND user_id = %s
            """, (guild_id, user_id))
            
            result = cur.fetchone()
            if result:
                total_points, current_rank = result
                new_rank = self.calculate_rank_from_points(total_points)
                
                if new_rank > current_rank:
                    # Update rank
                    cur.execute("""
                        UPDATE user_rankings 
                        SET current_rank = %s, last_rank_up = NOW()
                        WHERE guild_id = %s AND user_id = %s
                    """, (new_rank, guild_id, user_id))
                    
                    # Record rank up
                    cur.execute("""
                        INSERT INTO rank_up_history (guild_id, user_id, old_rank, new_rank, points_at_rankup)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (guild_id, user_id, current_rank, new_rank, total_points))
                    
                    conn.commit()
                    return {"ranked_up": True, "old_rank": current_rank, "new_rank": new_rank, "points": total_points}
            
            conn.commit()
            conn.close()
            return {"ranked_up": False}
            
        except Exception as e:
            logger.error(f"Error tracking voice: {e}")
            return {"ranked_up": False}
    
    def calculate_rank_from_points(self, points):
        """Calculate rank based on points"""
        rank_thresholds = [
            (0, 1),      # Newcomer
            (100, 2),    # Member
            (500, 3),    # Active
            (1000, 4),   # Contributor
            (2500, 5),   # Veteran
            (5000, 6),   # Elite
            (10000, 7),  # Legend
            (25000, 8),  # Master
            (50000, 9),  # Grandmaster
            (100000, 10) # Champion
        ]
        
        rank = 1
        for threshold, rank_num in rank_thresholds:
            if points >= threshold:
                rank = rank_num
            else:
                break
        return rank
    
    async def send_rank_up_notification(self, user, old_rank, new_rank, points, channel):
        """Send rank up notification"""
        try:
            rank_names = {
                1: "🆕 Newcomer", 2: "👤 Member", 3: "⚡ Active", 4: "🌟 Contributor", 
                5: "🔥 Veteran", 6: "💎 Elite", 7: "👑 Legend", 8: "🏆 Master", 
                9: "🎯 Grandmaster", 10: "⭐ Champion"
            }
            
            embed = discord.Embed(
                title="🎉 RANK UP CELEBRATION!",
                description=f"**{user.display_name}** has achieved a new rank!",
                color=0xFFD700,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="📈 Rank Progression",
                value=f"{rank_names.get(old_rank, f'Rank {old_rank}')} → **{rank_names.get(new_rank, f'Rank {new_rank}')}**",
                inline=False
            )
            
            embed.add_field(
                name="🎯 Total Points",
                value=f"**{points:,}** points earned",
                inline=True
            )
            
            embed.add_field(
                name="🏆 Achievement",
                value="Keep up the great work!",
                inline=True
            )
            
            embed.set_thumbnail(url=user.display_avatar.url)
            embed.set_footer(text="🎮 CARTEL Ranking System")
            
            await channel.send(f"{user.mention}", embed=embed)
            logger.info(f"Sent rank up notification for {user.display_name}: {old_rank} → {new_rank}")
            
        except Exception as e:
            logger.error(f"Error sending rank up notification: {e}")

async def main():
    """Start the leaderboard event tracking bot"""
    logger.info("🚀 Starting Leaderboard Event Tracker...")
    
    fixer = LeaderboardEventFixer()
    
    # Create Discord client with proper intents
    intents = discord.Intents.default()
    intents.message_content = True
    intents.voice_states = True
    
    client = discord.Client(intents=intents)
    voice_sessions = {}  # Track voice session start times
    
    @client.event
    async def on_ready():
        logger.info(f"🤖 Connected as {client.user}")
        logger.info(f"📊 Connected to {len(client.guilds)} guilds")
        
        # Send startup notification
        try:
            channel = client.get_channel(fixer.lifecycle_channel_id)
            if channel:
                embed = discord.Embed(
                    title="🏆 Leaderboard Tracking Started",
                    description="Real-time message and voice activity tracking is now active!",
                    color=0x00ff00,
                    timestamp=datetime.now(timezone.utc)
                )
                embed.add_field(
                    name="📊 Point System",
                    value="• 1 point per message\n• 2 points per voice minute\n• Automatic rank progression",
                    inline=False
                )
                embed.set_footer(text="🎮 CARTEL Leaderboard System • Live Tracking")
                await channel.send(embed=embed)
                logger.info("✅ Sent leaderboard startup notification")
        except Exception as e:
            logger.error(f"Failed to send startup notification: {e}")
    
    @client.event
    async def on_message(message):
        """Track message activity and award points"""
        if message.author.bot or not message.guild:
            return
        
        if message.guild.id != fixer.guild_id:
            return
        
        try:
            result = await fixer.track_message_activity(message.author.id, message.guild.id)
            
            if result.get('ranked_up'):
                # Send rank up notification
                await fixer.send_rank_up_notification(
                    message.author,
                    result['old_rank'], 
                    result['new_rank'],
                    result['points'],
                    message.channel
                )
                
        except Exception as e:
            logger.error(f"Error processing message: {e}")
    
    @client.event
    async def on_voice_state_update(member, before, after):
        """Track voice activity and award points"""
        if member.bot or member.guild.id != fixer.guild_id:
            return
        
        try:
            current_time = datetime.now(timezone.utc)
            user_key = f"{member.guild.id}_{member.id}"
            
            # User joined voice
            if before.channel is None and after.channel is not None:
                voice_sessions[user_key] = current_time
                logger.debug(f"{member.display_name} joined voice channel")
            
            # User left voice
            elif before.channel is not None and after.channel is None:
                if user_key in voice_sessions:
                    session_start = voice_sessions.pop(user_key)
                    session_duration = (current_time - session_start).total_seconds()
                    
                    if session_duration >= 60:  # Minimum 1 minute
                        minutes = int(session_duration // 60)
                        result = await fixer.track_voice_activity(member.id, member.guild.id, minutes)
                        
                        logger.info(f"Awarded {minutes * 2} points to {member.display_name} for {minutes} minutes in voice")
                        
                        if result.get('ranked_up'):
                            # Find a channel to send rank up message
                            channel = discord.utils.get(member.guild.text_channels, name='general')
                            if not channel:
                                channel = member.guild.text_channels[0] if member.guild.text_channels else None
                            
                            if channel:
                                await fixer.send_rank_up_notification(
                                    member,
                                    result['old_rank'],
                                    result['new_rank'], 
                                    result['points'],
                                    channel
                                )
            
            # User switched channels
            elif before.channel != after.channel and before.channel is not None:
                if user_key in voice_sessions:
                    session_start = voice_sessions[user_key]
                    session_duration = (current_time - session_start).total_seconds()
                    
                    if session_duration >= 60:
                        minutes = int(session_duration // 60)
                        await fixer.track_voice_activity(member.id, member.guild.id, minutes)
                    
                    # Reset for new channel
                    voice_sessions[user_key] = current_time
                    
        except Exception as e:
            logger.error(f"Error processing voice state update: {e}")
    
    # Start the bot
    await client.start(os.getenv('DISCORD_TOKEN'))

if __name__ == "__main__":
    asyncio.run(main())