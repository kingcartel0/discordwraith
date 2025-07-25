#!/usr/bin/env python3
"""
Ranking Event Handlers - Handle Discord events to award ranking points
"""

import discord
from discord.ext import commands
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional
from utils.custom_ranking_system import get_ranking_system

logger = logging.getLogger(__name__)

class RankingEventHandlers:
    def __init__(self, bot):
        self.bot = bot
        self.ranking_system = get_ranking_system(bot)
        self.voice_tracking = {}  # Track voice session start times
        self.setup_event_handlers()
    
    def setup_event_handlers(self):
        """Setup all ranking-related event handlers"""
        
        @self.bot.event
        async def on_message(message):
            """Award points for messages"""
            if message.author.bot or not message.guild:
                return
            
            try:
                # Award 1 point for message
                result = await self.ranking_system.add_points(
                    message.guild.id, 
                    message.author.id, 
                    1, 
                    "message"
                )
                
                # Handle rank up celebration
                if result and result.get('ranked_up'):
                    await self.handle_rank_up(message.channel, message.author, result)
                    
            except Exception as e:
                logger.error(f"Error handling message points: {e}")
        
        @self.bot.event
        async def on_voice_state_update(member, before, after):
            """Track voice activity and award points"""
            if member.bot:
                return
            
            try:
                current_time = datetime.utcnow()
                user_key = f"{member.guild.id}_{member.id}"
                
                # User joined voice channel
                if before.channel is None and after.channel is not None:
                    self.voice_tracking[user_key] = current_time
                    logger.debug(f"User {member.display_name} joined voice channel")
                
                # User left voice channel
                elif before.channel is not None and after.channel is None:
                    if user_key in self.voice_tracking:
                        session_start = self.voice_tracking.pop(user_key)
                        session_duration = (current_time - session_start).total_seconds()
                        
                        # Award 2 points per minute (minimum 1 minute for any points)
                        if session_duration >= 60:  # At least 1 minute
                            minutes = int(session_duration // 60)
                            points = minutes * 2
                            
                            result = await self.ranking_system.add_points(
                                member.guild.id,
                                member.id,
                                points,
                                "voice"
                            )
                            
                            logger.debug(f"Awarded {points} points to {member.display_name} for {minutes} minutes in voice")
                            
                            # Handle rank up celebration
                            if result and result.get('ranked_up'):
                                # Find a channel to send rank up message (prefer general or first text channel)
                                channel = discord.utils.get(member.guild.text_channels, name='general')
                                if not channel:
                                    channel = member.guild.text_channels[0] if member.guild.text_channels else None
                                
                                if channel:
                                    await self.handle_rank_up(channel, member, result)
                
                # User switched voice channels (still award time for previous channel)
                elif before.channel != after.channel and before.channel is not None:
                    if user_key in self.voice_tracking:
                        session_start = self.voice_tracking[user_key]
                        session_duration = (current_time - session_start).total_seconds()
                        
                        if session_duration >= 60:
                            minutes = int(session_duration // 60)
                            points = minutes * 2
                            
                            await self.ranking_system.add_points(
                                member.guild.id,
                                member.id,
                                points,
                                "voice"
                            )
                        
                        # Reset tracking for new channel
                        self.voice_tracking[user_key] = current_time
                        
            except Exception as e:
                logger.error(f"Error handling voice state update: {e}")
    
    async def handle_rank_up(self, channel: discord.TextChannel, user: discord.User, rank_data: Dict):
        """Handle rank up celebration with custom image"""
        try:
            # Create rank up celebration image
            rank_up_image = await self.ranking_system.create_rank_up_image(
                user,
                rank_data['old_rank'],
                rank_data['new_rank']
            )
            
            # Create celebration embed
            embed = discord.Embed(
                title="🎉 RANK UP CELEBRATION! 🎉",
                description=f"**{user.display_name}** has achieved a new rank!",
                color=int(rank_data['new_rank']['color'][1:], 16)
            )
            
            embed.add_field(
                name="📈 Rank Progression",
                value=f"{rank_data['old_rank']['emoji']} {rank_data['old_rank']['name']} → {rank_data['new_rank']['emoji']} **{rank_data['new_rank']['name']}**",
                inline=False
            )
            
            embed.add_field(
                name="🎯 Achievement",
                value=f"Reached with **{rank_data['new_points']:,} total points**",
                inline=True
            )
            
            embed.add_field(
                name="🏆 Level",
                value=f"**Level {rank_data['new_rank']['level']}**",
                inline=True
            )
            
            embed.set_footer(text="🌟 Keep being awesome to unlock more ranks!")
            
            if rank_up_image:
                embed.set_image(url=f"attachment://{rank_up_image.filename}")
                await channel.send(f"🎊 {user.mention} ranked up!", embed=embed, file=rank_up_image)
            else:
                await channel.send(f"🎊 {user.mention} ranked up!", embed=embed)
                
        except Exception as e:
            logger.error(f"Error sending rank up celebration: {e}")
            # Fallback simple message
            try:
                await channel.send(f"🎉 {user.mention} just ranked up to **{rank_data['new_rank']['emoji']} {rank_data['new_rank']['name']}**! Congratulations!")
            except:
                pass
    
    async def cleanup_voice_tracking(self):
        """Cleanup old voice tracking entries (call periodically)"""
        try:
            current_time = datetime.utcnow()
            cutoff_time = current_time - timedelta(hours=24)  # Remove entries older than 24 hours
            
            to_remove = []
            for user_key, start_time in self.voice_tracking.items():
                if start_time < cutoff_time:
                    to_remove.append(user_key)
            
            for key in to_remove:
                self.voice_tracking.pop(key, None)
                
            if to_remove:
                logger.info(f"Cleaned up {len(to_remove)} old voice tracking entries")
                
        except Exception as e:
            logger.error(f"Error cleaning up voice tracking: {e}")

# Global instance
ranking_handlers = None

def setup_ranking_handlers(bot):
    """Setup ranking event handlers"""
    global ranking_handlers
    if ranking_handlers is None:
        ranking_handlers = RankingEventHandlers(bot)
    return ranking_handlers