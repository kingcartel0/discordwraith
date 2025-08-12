"""
Dynamic Server Stats Widget with Community Engagement Metrics
Displays real-time server statistics and engagement data in a visually appealing widget
"""

import discord
import asyncio
import psycopg2
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont
import io
import logging

logger = logging.getLogger(__name__)

class ServerStatsWidget:
    """Dynamic server stats widget with community engagement metrics"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db_url = os.getenv('DATABASE_URL')
        self.cache = {}
        self.cache_timeout = 300  # 5 minutes cache
        
    async def get_guild_stats(self, guild_id: int) -> Dict:
        """Get comprehensive guild statistics"""
        try:
            guild = self.bot.get_guild(guild_id)
            if not guild:
                return {}
                
            # Get database connection
            conn = psycopg2.connect(self.db_url)
            cursor = conn.cursor()
            
            # Basic guild stats
            total_members = guild.member_count
            online_members = sum(1 for m in guild.members if m.status != discord.Status.offline)
            bots = sum(1 for m in guild.members if m.bot)
            humans = total_members - bots
            
            # Voice activity
            voice_active = sum(1 for vc in guild.voice_channels for m in vc.members if not m.bot)
            
            # Roles distribution
            role_distribution = {}
            for role in guild.roles:
                if role.name != "@everyone" and len(role.members) > 0:
                    role_distribution[role.name] = len(role.members)
            
            # Verification stats (from verified_users table)
            cursor.execute("""
                SELECT COUNT(*) as verified_count,
                       COUNT(CASE WHEN verified_at > NOW() - INTERVAL '7 days' THEN 1 END) as recent_verifications
                FROM verified_users 
                WHERE guild_id = %s AND is_active = true
            """, (guild_id,))
            verification_stats = cursor.fetchone()
            verified_members = verification_stats[0] if verification_stats else 0
            recent_verifications = verification_stats[1] if verification_stats else 0
            
            # Lootbox engagement (from lootbox_daily_limits table)
            cursor.execute("""
                SELECT COUNT(DISTINCT user_id) as active_users,
                       SUM(daily_count) as total_opens
                FROM lootbox_daily_limits 
                WHERE guild_id = %s AND last_reset > NOW() - INTERVAL '24 hours'
            """, (guild_id,))
            lootbox_stats = cursor.fetchone()
            lootbox_active_users = lootbox_stats[0] if lootbox_stats else 0
            total_lootbox_opens = lootbox_stats[1] if lootbox_stats else 0
            
            # Channel activity (approximated by checking message timestamps if available)
            text_channels = len(guild.text_channels)
            voice_channels = len(guild.voice_channels)
            
            cursor.close()
            conn.close()
            
            return {
                'guild_name': guild.name,
                'total_members': total_members,
                'online_members': online_members,
                'humans': humans,
                'bots': bots,
                'voice_active': voice_active,
                'verified_members': verified_members,
                'recent_verifications': recent_verifications,
                'lootbox_active_users': lootbox_active_users,
                'total_lootbox_opens': total_lootbox_opens,
                'text_channels': text_channels,
                'voice_channels': voice_channels,
                'role_distribution': role_distribution,
                'boost_tier': guild.premium_tier,
                'boost_count': guild.premium_subscription_count or 0,
                'created_at': guild.created_at,
                'icon_url': guild.icon.url if guild.icon else None,
                'banner_url': guild.banner.url if guild.banner else None
            }
            
        except Exception as e:
            logger.error(f"Error getting guild stats: {e}")
            return {}
    
    async def create_stats_embed(self, guild_id: int) -> discord.Embed:
        """Create a rich embed with server statistics"""
        stats = await self.get_guild_stats(guild_id)
        if not stats:
            return discord.Embed(title="❌ Error", description="Could not fetch server statistics", color=0xff0000)
        
        # Create main embed
        embed = discord.Embed(
            title=f"📊 {stats['guild_name']} Server Statistics",
            description=f"📅 Server created {discord.utils.format_dt(stats['created_at'], 'R')}",
            color=0x5865F2,
            timestamp=datetime.now()
        )
        
        # Set guild icon as thumbnail
        if stats['icon_url']:
            embed.set_thumbnail(url=stats['icon_url'])
        
        # Set guild banner as image
        if stats['banner_url']:
            embed.set_image(url=stats['banner_url'])
        
        # Member Statistics
        member_text = (
            f"👥 **Total Members:** {stats['total_members']:,}\n"
            f"🟢 **Online:** {stats['online_members']:,}\n"
            f"👤 **Humans:** {stats['humans']:,}\n"
            f"🤖 **Bots:** {stats['bots']:,}\n"
            f"🔊 **In Voice:** {stats['voice_active']:,}"
        )
        embed.add_field(name="📈 Member Activity", value=member_text, inline=True)
        
        # Verification & Engagement
        engagement_text = (
            f"✅ **Verified:** {stats['verified_members']:,}\n"
            f"🆕 **Recent Verifications:** {stats['recent_verifications']:,}\n"
            f"🎁 **Lootbox Users:** {stats['lootbox_active_users']:,}\n"
            f"📦 **Lootboxes Opened:** {stats['total_lootbox_opens']:,}"
        )
        embed.add_field(name="🎯 Community Engagement", value=engagement_text, inline=True)
        
        # Server Features
        features_text = (
            f"💬 **Text Channels:** {stats['text_channels']:,}\n"
            f"🔊 **Voice Channels:** {stats['voice_channels']:,}\n"
            f"⭐ **Boost Tier:** {stats['boost_tier']}\n"
            f"🚀 **Boosts:** {stats['boost_count']:,}"
        )
        embed.add_field(name="🏗️ Server Features", value=features_text, inline=True)
        
        # Top roles (if any)
        if stats['role_distribution']:
            top_roles = sorted(stats['role_distribution'].items(), key=lambda x: x[1], reverse=True)[:5]
            role_text = "\n".join([f"🎭 **{role}:** {count}" for role, count in top_roles])
            embed.add_field(name="🎭 Top Roles", value=role_text, inline=False)
        
        # Add footer with refresh info
        embed.set_footer(text="📊 Stats refresh every 5 minutes • Generated by CARTEL Bot")
        
        return embed
    
    async def create_visual_widget(self, guild_id: int) -> Optional[io.BytesIO]:
        """Create a visual widget image with server statistics"""
        try:
            stats = await self.get_guild_stats(guild_id)
            if not stats:
                return None
            
            # Create image canvas
            width, height = 800, 600
            img = Image.new('RGBA', (width, height), (47, 49, 54, 255))  # Discord dark background
            draw = ImageDraw.Draw(img)
            
            # Try to load fonts
            try:
                title_font = ImageFont.truetype("/home/runner/workspace/fonts/Orbitron.ttf", 32)
                header_font = ImageFont.truetype("/home/runner/workspace/fonts/Orbitron.ttf", 24)
                text_font = ImageFont.truetype("/home/runner/workspace/fonts/Orbitron.ttf", 18)
            except:
                # Fallback to default font
                title_font = ImageFont.load_default()
                header_font = ImageFont.load_default()
                text_font = ImageFont.load_default()
            
            # Colors
            white = (255, 255, 255, 255)
            accent = (88, 101, 242, 255)  # Discord blurple
            green = (87, 242, 135, 255)
            yellow = (254, 231, 92, 255)
            
            # Draw title
            draw.text((20, 20), f"{stats['guild_name']} Statistics", font=title_font, fill=white)
            
            # Draw sections
            y_offset = 80
            
            # Member stats section
            draw.text((20, y_offset), "Member Activity", font=header_font, fill=accent)
            y_offset += 40
            
            member_stats = [
                f"Total Members: {stats['total_members']:,}",
                f"Online: {stats['online_members']:,}",
                f"In Voice: {stats['voice_active']:,}",
                f"Verified: {stats['verified_members']:,}"
            ]
            
            for stat in member_stats:
                draw.text((40, y_offset), stat, font=text_font, fill=white)
                y_offset += 25
            
            # Engagement section
            y_offset += 20
            draw.text((20, y_offset), "Community Engagement", font=header_font, fill=green)
            y_offset += 40
            
            engagement_stats = [
                f"Recent Verifications: {stats['recent_verifications']:,}",
                f"Lootbox Active Users: {stats['lootbox_active_users']:,}",
                f"Lootboxes Opened Today: {stats['total_lootbox_opens']:,}"
            ]
            
            for stat in engagement_stats:
                draw.text((40, y_offset), stat, font=text_font, fill=white)
                y_offset += 25
            
            # Server features section  
            y_offset += 20
            draw.text((20, y_offset), "Server Features", font=header_font, fill=yellow)
            y_offset += 40
            
            feature_stats = [
                f"Text Channels: {stats['text_channels']:,}",
                f"Voice Channels: {stats['voice_channels']:,}",
                f"Boost Tier: {stats['boost_tier']}",
                f"Total Boosts: {stats['boost_count']:,}"
            ]
            
            for stat in feature_stats:
                draw.text((40, y_offset), stat, font=text_font, fill=white)
                y_offset += 25
            
            # Add timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M UTC")
            draw.text((20, height - 30), f"Generated: {timestamp}", font=text_font, fill=(150, 150, 150, 255))
            
            # Convert to bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            
            return img_bytes
            
        except Exception as e:
            logger.error(f"Error creating visual widget: {e}")
            return None
    
    async def update_stats_message(self, guild_id: int, channel_id: int, message_id: int = None) -> bool:
        """Update or create stats message in specified channel"""
        try:
            guild = self.bot.get_guild(guild_id)
            if not guild:
                return False
            
            channel = guild.get_channel(channel_id)
            if not channel:
                return False
            
            # Create embed
            embed = await self.create_stats_embed(guild_id)
            
            # Create visual widget
            widget_image = await self.create_visual_widget(guild_id)
            file = discord.File(widget_image, filename="server_stats.png") if widget_image else None
            
            if widget_image:
                embed.set_image(url="attachment://server_stats.png")
            
            if message_id:
                # Update existing message
                try:
                    message = await channel.fetch_message(message_id)
                    await message.edit(embed=embed, attachments=[file] if file else [])
                    return True
                except discord.NotFound:
                    # Message not found, create new one
                    pass
            
            # Create new message
            if file:
                await channel.send(embed=embed, file=file)
            else:
                await channel.send(embed=embed)
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating stats message: {e}")
            return False

class StatsWidgetManager:
    """Manages multiple server stats widgets"""
    
    def __init__(self, bot):
        self.bot = bot
        self.widgets = {}
        self.update_interval = 300  # 5 minutes
        self.db_url = os.getenv('DATABASE_URL')
        
    async def setup_widget(self, guild_id: int, channel_id: int) -> bool:
        """Setup a stats widget for a guild"""
        try:
            widget = ServerStatsWidget(self.bot)
            
            # Store widget config in database
            conn = psycopg2.connect(self.db_url)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS server_stats_widgets (
                    guild_id BIGINT,
                    channel_id BIGINT,
                    message_id BIGINT,
                    enabled BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW(),
                    PRIMARY KEY (guild_id, channel_id)
                )
            """)
            
            cursor.execute("""
                INSERT INTO server_stats_widgets (guild_id, channel_id, enabled)
                VALUES (%s, %s, TRUE)
                ON CONFLICT (guild_id, channel_id)
                DO UPDATE SET enabled = TRUE, updated_at = NOW()
            """, (guild_id, channel_id))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            # Create initial stats message
            success = await widget.update_stats_message(guild_id, channel_id)
            
            if success:
                self.widgets[(guild_id, channel_id)] = widget
                logger.info(f"✅ Setup stats widget for guild {guild_id}, channel {channel_id}")
                
            return success
            
        except Exception as e:
            logger.error(f"Error setting up stats widget: {e}")
            return False
    
    async def start_auto_updates(self):
        """Start automatic updates for all configured widgets"""
        while True:
            try:
                # Get all enabled widgets from database
                conn = psycopg2.connect(self.db_url)
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT guild_id, channel_id, message_id 
                    FROM server_stats_widgets 
                    WHERE enabled = TRUE
                """)
                
                widgets = cursor.fetchall()
                cursor.close()
                conn.close()
                
                # Update each widget
                for guild_id, channel_id, message_id in widgets:
                    try:
                        if (guild_id, channel_id) not in self.widgets:
                            self.widgets[(guild_id, channel_id)] = ServerStatsWidget(self.bot)
                        
                        widget = self.widgets[(guild_id, channel_id)]
                        await widget.update_stats_message(guild_id, channel_id, message_id)
                        
                        # Small delay between updates to avoid rate limits
                        await asyncio.sleep(2)
                        
                    except Exception as widget_error:
                        logger.error(f"Error updating widget for {guild_id}/{channel_id}: {widget_error}")
                
                logger.info(f"✅ Updated {len(widgets)} server stats widgets")
                
            except Exception as e:
                logger.error(f"Error in auto-update loop: {e}")
            
            # Wait for next update cycle
            await asyncio.sleep(self.update_interval)
    
    async def disable_widget(self, guild_id: int, channel_id: int) -> bool:
        """Disable a stats widget"""
        try:
            conn = psycopg2.connect(self.db_url)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE server_stats_widgets 
                SET enabled = FALSE, updated_at = NOW()
                WHERE guild_id = %s AND channel_id = %s
            """, (guild_id, channel_id))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            # Remove from active widgets
            if (guild_id, channel_id) in self.widgets:
                del self.widgets[(guild_id, channel_id)]
            
            logger.info(f"✅ Disabled stats widget for guild {guild_id}, channel {channel_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error disabling stats widget: {e}")
            return False