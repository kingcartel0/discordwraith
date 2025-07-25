#!/usr/bin/env python3
"""
Enhanced Update Sender with Persistent Views
Makes all update notification buttons persist across bot restarts
"""

import discord
import logging
from datetime import datetime, timezone
from typing import Dict, Any

logger = logging.getLogger(__name__)

class PersistentEnhancedUpdateSender:
    """Enhanced update sender that creates persistent buttons"""
    
    def __init__(self, bot):
        self.bot = bot
    
    async def send_star_citizen_update_with_persistent_buttons(self, channel_id: int, update_data: Dict[str, Any]):
        """Send Star Citizen update with persistent buttons"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                logger.error(f"Channel {channel_id} not found")
                return False
            
            # Create embed
            embed = discord.Embed(
                title="🚀 Star Citizen Update Available",
                description=update_data.get('description', 'New Star Citizen update released!'),
                color=0x00d4ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add fields
            if 'version' in update_data:
                embed.add_field(name="🔖 Version", value=update_data['version'], inline=True)
            
            if 'release_date' in update_data:
                embed.add_field(name="📅 Release Date", value=update_data['release_date'], inline=True)
            
            if 'key_features' in update_data:
                embed.add_field(name="🛠️ Key Features", value=update_data['key_features'], inline=False)
            
            embed.set_footer(text="⭐ Star Citizen Update Tracker • Buttons persist across restarts")
            
            # Create persistent view
            from utils.persistent_views import UpdateNotificationView, get_persistent_view_manager
            view_data = {'update_type': 'star_citizen', 'update_info': update_data}
            view = UpdateNotificationView(view_data)
            
            # Send message
            message = await channel.send(embed=embed, view=view)
            
            # Store in persistent views database
            persistent_manager = get_persistent_view_manager(self.bot)
            await persistent_manager.store_persistent_view(
                message.id, channel_id, channel.guild.id, 
                "update_notification", view_data
            )
            
            logger.info(f"✅ Sent persistent Star Citizen update to channel {channel_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error sending persistent SC update: {e}")
            return False
    
    async def send_lunar_client_update_with_persistent_buttons(self, channel_id: int, update_data: Dict[str, Any]):
        """Send Lunar Client update with persistent buttons"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                logger.error(f"Channel {channel_id} not found")
                return False
            
            # Create embed
            embed = discord.Embed(
                title="🌙 Lunar Client Update Available",
                description=update_data.get('description', 'New Lunar Client update released!'),
                color=0x7c4dff,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add fields
            if 'version' in update_data:
                embed.add_field(name="🔖 Version", value=update_data['version'], inline=True)
            
            if 'release_date' in update_data:
                embed.add_field(name="📅 Release Date", value=update_data['release_date'], inline=True)
            
            if 'changelog' in update_data:
                embed.add_field(name="📋 Changelog", value=update_data['changelog'], inline=False)
            
            embed.set_footer(text="🌙 Lunar Client Update Tracker • Buttons persist across restarts")
            
            # Create persistent view
            from utils.persistent_views import UpdateNotificationView, get_persistent_view_manager
            view_data = {'update_type': 'lunar_client', 'update_info': update_data}
            view = UpdateNotificationView(view_data)
            
            # Send message
            message = await channel.send(embed=embed, view=view)
            
            # Store in persistent views database
            persistent_manager = get_persistent_view_manager(self.bot)
            await persistent_manager.store_persistent_view(
                message.id, channel_id, channel.guild.id, 
                "update_notification", view_data
            )
            
            logger.info(f"✅ Sent persistent Lunar Client update to channel {channel_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error sending persistent Lunar update: {e}")
            return False