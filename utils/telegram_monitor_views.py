"""
Discord UI Views for Telegram Username Monitoring System
"""

import discord
from discord.ext import commands
from typing import Dict, List, Optional
import json
from datetime import datetime

class TelegramMonitorView(discord.ui.View):
    def __init__(self, telegram_monitor):
        super().__init__(timeout=300)
        self.telegram_monitor = telegram_monitor
        
    async def on_timeout(self):
        """Handle view timeout"""
        for item in self.children:
            item.disabled = True
        
    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item):
        """Handle interaction errors"""
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Telegram monitor view error: {error}")
        
        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
            
            embed = discord.Embed(
                title="❌ Error",
                description="An error occurred while processing this interaction.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as response_error:
            logger.error(f"Failed to send error response: {response_error}")
    
    @discord.ui.button(label="📊 Monitor Stats", style=discord.ButtonStyle.primary, emoji="📊")
    async def monitor_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show monitoring statistics"""
        try:
            # First check if we can respond
            if interaction.response.is_done():
                return
                
            # Defer immediately to prevent timeout
            await interaction.response.defer(ephemeral=True)
            
            # Get stats with error handling
            try:
                stats = self.telegram_monitor.get_monitoring_stats(interaction.guild_id)
            except Exception as e:
                logger.error(f"Error getting monitoring stats: {e}")
                await interaction.followup.send(
                    "❌ **Error retrieving monitoring statistics**\n"
                    "Please try again in a moment.",
                    ephemeral=True
                )
                return
            
            embed = discord.Embed(
                title="📊 Telegram Username Monitoring Stats",
                description="Current monitoring statistics for this server",
                color=discord.Color.blue(),
                timestamp=datetime.now()
            )
            
            embed.add_field(
                name="📋 Tracking Overview",
                value=f"• **Total Tracked:** {stats['tracked_count']}\n• **Available:** {stats['available_count']}\n• **Taken:** {stats['taken_count']}",
                inline=True
            )
            
            embed.add_field(
                name="🔄 Recent Activity",
                value=f"• **Changes (24h):** {stats['recent_changes']}\n• **Active Monitoring:** {'✅' if self.telegram_monitor.monitoring_active else '❌'}",
                inline=True
            )
            
            if stats['active_usernames']:
                active_list = "\n".join([f"• @{u['username']} ({u['change_count']} changes)" for u in stats['active_usernames']])
                embed.add_field(
                    name="🏆 Most Active Usernames",
                    value=active_list,
                    inline=False
                )
            
            embed.set_footer(text="Updates every 5 minutes")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in monitor_stats button: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        "❌ **Error retrieving monitoring statistics**\n"
                        "Please try again in a moment.",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        "❌ **Error retrieving monitoring statistics**\n"
                        "Please try again in a moment.",
                        ephemeral=True
                    )
            except Exception as response_error:
                logger.error(f"Failed to send error response: {response_error}")
    
    @discord.ui.button(label="📝 Tracked List", style=discord.ButtonStyle.secondary, emoji="📝")
    async def tracked_list(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show list of tracked usernames"""
        try:
            if interaction.response.is_done():
                return
                
            await interaction.response.defer(ephemeral=True)
            
            try:
                tracked_usernames = self.telegram_monitor.get_guild_tracked_usernames(interaction.guild_id)
            except Exception as e:
                logger.error(f"Error getting tracked usernames: {e}")
                await interaction.followup.send(
                    "❌ **Error retrieving tracked usernames**\nPlease try again in a moment.",
                    ephemeral=True
                )
                return
            
            if not tracked_usernames:
                embed = discord.Embed(
                    title="📝 Tracked Usernames",
                    description="No usernames are currently being tracked.\nUse `/telegram-monitor add @username` to start tracking.",
                    color=discord.Color.orange()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            embed = discord.Embed(
                title="📝 Tracked Usernames",
                description=f"Currently tracking {len(tracked_usernames)} usernames",
                color=discord.Color.green(),
                timestamp=datetime.now()
            )
            
            # Group by status
            available = [u for u in tracked_usernames if u['status'] == 'available']
            taken = [u for u in tracked_usernames if u['status'] == 'taken']
            unknown = [u for u in tracked_usernames if u['status'] == 'unknown']
            
            if available:
                available_list = "\n".join([f"• @{u['username']} (changes: {u['change_count']})" for u in available[:10]])
                embed.add_field(
                    name="🟢 Available Usernames",
                    value=available_list + (f"\n... and {len(available) - 10} more" if len(available) > 10 else ""),
                    inline=False
                )
            
            if taken:
                taken_list = "\n".join([f"• @{u['username']} (changes: {u['change_count']})" for u in taken[:10]])
                embed.add_field(
                    name="🔴 Taken Usernames",
                    value=taken_list + (f"\n... and {len(taken) - 10} more" if len(taken) > 10 else ""),
                    inline=False
                )
            
            if unknown:
                unknown_list = "\n".join([f"• @{u['username']}" for u in unknown[:5]])
                embed.add_field(
                    name="⚪ Unknown Status",
                    value=unknown_list + (f"\n... and {len(unknown) - 5} more" if len(unknown) > 5 else ""),
                    inline=False
                )
            
            embed.set_footer(text="Click 'Username History' to see change details")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in tracked_list button: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        "❌ **Error retrieving tracked usernames**\nPlease try again in a moment.",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        "❌ **Error retrieving tracked usernames**\nPlease try again in a moment.",
                        ephemeral=True
                    )
            except Exception as response_error:
                logger.error(f"Failed to send error response: {response_error}")
    
    @discord.ui.button(label="🔍 Username History", style=discord.ButtonStyle.secondary, emoji="🔍")
    async def username_history(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show username change history"""
        await interaction.response.send_modal(UsernameHistoryModal(self.telegram_monitor))
    
    @discord.ui.button(label="➕ Add Username", style=discord.ButtonStyle.success, emoji="➕")
    async def add_username(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Add a username to track"""
        await interaction.response.send_modal(AddUsernameModal(self.telegram_monitor))
    
    @discord.ui.button(label="➖ Remove Username", style=discord.ButtonStyle.danger, emoji="➖")
    async def remove_username(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Remove a username from tracking"""
        await interaction.response.send_modal(RemoveUsernameModal(self.telegram_monitor))

class AddUsernameModal(discord.ui.Modal):
    def __init__(self, telegram_monitor):
        super().__init__(title="Add Username to Track")
        self.telegram_monitor = telegram_monitor
        
        self.username_input = discord.ui.TextInput(
            label="Username to Track",
            placeholder="Enter username (with or without @)",
            style=discord.TextStyle.short,
            max_length=32,
            required=True
        )
        self.add_item(self.username_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        username = self.username_input.value.strip().lower().replace('@', '')
        
        if not username:
            await interaction.followup.send("❌ Please enter a valid username.", ephemeral=True)
            return
        
        # Check if username is valid format
        if not username.replace('_', '').isalnum() or len(username) < 5:
            await interaction.followup.send("❌ Username must be at least 5 characters and contain only letters, numbers, and underscores.", ephemeral=True)
            return
        
        # Add to tracking
        success = self.telegram_monitor.add_username_to_track(
            username, 
            interaction.guild_id, 
            interaction.user.id
        )
        
        if success:
            # Check current status
            status_result = await self.telegram_monitor.check_username_availability(username)
            
            embed = discord.Embed(
                title="✅ Username Added to Tracking",
                description=f"Now monitoring **@{username}** for availability changes",
                color=discord.Color.green(),
                timestamp=datetime.now()
            )
            
            status_color = "🟢" if status_result['status'] == 'available' else "🔴" if status_result['status'] == 'taken' else "⚪"
            embed.add_field(
                name="Current Status",
                value=f"{status_color} {status_result['status'].title()}",
                inline=True
            )
            
            embed.add_field(
                name="Confidence",
                value=f"{status_result.get('confidence', 0):.0%}",
                inline=True
            )
            
            if status_result['status'] == 'taken' and 'profile_data' in status_result:
                profile = status_result['profile_data']
                if profile.get('display_name'):
                    embed.add_field(
                        name="Profile Info",
                        value=f"**Name:** {profile['display_name']}\n**Type:** {'Channel' if profile.get('is_channel') else 'User/Group'}",
                        inline=False
                    )
            
            embed.set_footer(text="You'll be notified when this username becomes available")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.followup.send(f"❌ Username @{username} is already being tracked for this server.", ephemeral=True)

class RemoveUsernameModal(discord.ui.Modal):
    def __init__(self, telegram_monitor):
        super().__init__(title="Remove Username from Tracking")
        self.telegram_monitor = telegram_monitor
        
        self.username_input = discord.ui.TextInput(
            label="Username to Remove",
            placeholder="Enter username to stop tracking",
            style=discord.TextStyle.short,
            max_length=32,
            required=True
        )
        self.add_item(self.username_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        username = self.username_input.value.strip().lower().replace('@', '')
        
        if not username:
            await interaction.followup.send("❌ Please enter a valid username.", ephemeral=True)
            return
        
        # Remove from tracking
        success = self.telegram_monitor.remove_username_from_tracking(
            username, 
            interaction.guild_id
        )
        
        if success:
            embed = discord.Embed(
                title="✅ Username Removed from Tracking",
                description=f"No longer monitoring **@{username}**",
                color=discord.Color.red(),
                timestamp=datetime.now()
            )
            
            embed.set_footer(text="You will no longer receive notifications for this username")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.followup.send(f"❌ Username @{username} was not being tracked.", ephemeral=True)

class UsernameHistoryModal(discord.ui.Modal):
    def __init__(self, telegram_monitor):
        super().__init__(title="Username Change History")
        self.telegram_monitor = telegram_monitor
        
        self.username_input = discord.ui.TextInput(
            label="Username to Check",
            placeholder="Enter username to see change history",
            style=discord.TextStyle.short,
            max_length=32,
            required=True
        )
        self.add_item(self.username_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        username = self.username_input.value.strip().lower().replace('@', '')
        
        if not username:
            await interaction.followup.send("❌ Please enter a valid username.", ephemeral=True)
            return
        
        # Get username history
        history = self.telegram_monitor.get_username_history(username)
        
        embed = discord.Embed(
            title=f"📈 Change History for @{username}",
            description=f"Showing recent changes for **@{username}**",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        
        if not history:
            embed.add_field(
                name="No History Found",
                value="No change history found for this username.\nIt may not be tracked or have no recorded changes.",
                inline=False
            )
        else:
            # Show recent changes
            recent_changes = history[:10]
            
            for i, change in enumerate(recent_changes, 1):
                change_time = datetime.fromisoformat(change['change_timestamp'].replace('Z', '+00:00'))
                time_str = change_time.strftime('%Y-%m-%d %H:%M UTC')
                
                change_type = change['change_type']
                method = change['detected_method']
                
                # Format change description
                if change_type == 'became_available':
                    desc = "🟢 **Became Available**"
                elif change_type == 'became_taken':
                    desc = "🔴 **Became Taken**"
                else:
                    desc = f"🔄 **{change_type.replace('_', ' ').title()}**"
                
                embed.add_field(
                    name=f"#{i} - {time_str}",
                    value=f"{desc}\n*Method: {method}*",
                    inline=True
                )
                
                # Add separator every 3 changes
                if i % 3 == 0 and i < len(recent_changes):
                    embed.add_field(name="\u200b", value="\u200b", inline=False)
        
        embed.set_footer(text=f"Showing {min(len(history), 10)} most recent changes")
        
        await interaction.followup.send(embed=embed, ephemeral=True)

class TelegramMonitorConfigView(discord.ui.View):
    def __init__(self, telegram_monitor):
        super().__init__(timeout=300)
        self.telegram_monitor = telegram_monitor
    
    @discord.ui.button(label="🔧 Configure Monitoring", style=discord.ButtonStyle.primary, emoji="🔧")
    async def configure_monitoring(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Configure monitoring settings"""
        await interaction.response.send_modal(MonitoringConfigModal(self.telegram_monitor))
    
    @discord.ui.button(label="📊 Current Config", style=discord.ButtonStyle.secondary, emoji="📊")
    async def current_config(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show current monitoring configuration"""
        await interaction.response.defer()
        
        config = self.telegram_monitor.get_guild_monitoring_config(interaction.guild_id)
        
        embed = discord.Embed(
            title="🔧 Monitoring Configuration",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        
        if config:
            channel = interaction.guild.get_channel(config['monitoring_channel_id'])
            channel_name = channel.mention if channel else f"#{config['monitoring_channel_id']} (deleted)"
            
            embed.add_field(
                name="📺 Notification Channel",
                value=channel_name,
                inline=False
            )
            
            embed.add_field(
                name="🔔 Notification Types",
                value="\n".join([f"• {nt.replace('_', ' ').title()}" for nt in config['notification_types']]),
                inline=False
            )
            
            embed.add_field(
                name="⚙️ Settings",
                value=f"• **Check Interval:** {config['check_interval']} seconds\n• **Max Tracked:** {config['max_tracked_usernames']} usernames",
                inline=False
            )
            
            embed.add_field(
                name="📅 Created",
                value=f"<t:{int(datetime.fromisoformat(config['created_at']).timestamp())}:R>",
                inline=True
            )
        else:
            embed.description = "❌ Monitoring is not configured for this server.\nClick 'Configure Monitoring' to set it up."
        
        await interaction.followup.send(embed=embed, ephemeral=True)

class MonitoringConfigModal(discord.ui.Modal):
    def __init__(self, telegram_monitor):
        super().__init__(title="Configure Telegram Monitoring")
        self.telegram_monitor = telegram_monitor
        
        self.channel_input = discord.ui.TextInput(
            label="Notification Channel ID",
            placeholder="Enter channel ID for notifications",
            style=discord.TextStyle.short,
            max_length=20,
            required=True
        )
        self.add_item(self.channel_input)
        
        self.notification_types = discord.ui.TextInput(
            label="Notification Types",
            placeholder="available,taken,profile_changes (comma-separated)",
            style=discord.TextStyle.short,
            max_length=100,
            required=True,
            default="available,taken,profile_changes"
        )
        self.add_item(self.notification_types)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            channel_id = int(self.channel_input.value.strip())
            
            # Validate channel
            channel = interaction.guild.get_channel(channel_id)
            if not channel:
                await interaction.followup.send("❌ Invalid channel ID. Please enter a valid channel ID.", ephemeral=True)
                return
            
            # Parse notification types
            notification_types = [nt.strip() for nt in self.notification_types.value.split(',')]
            valid_types = ['available', 'taken', 'profile_changes', 'username_swaps']
            notification_types = [nt for nt in notification_types if nt in valid_types]
            
            if not notification_types:
                await interaction.followup.send("❌ No valid notification types specified.", ephemeral=True)
                return
            
            # Configure monitoring
            success = self.telegram_monitor.configure_guild_monitoring(
                interaction.guild_id,
                channel_id,
                notification_types,
                interaction.user.id
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Monitoring Configured",
                    description="Telegram username monitoring has been configured successfully",
                    color=discord.Color.green(),
                    timestamp=datetime.now()
                )
                
                embed.add_field(
                    name="📺 Notification Channel",
                    value=channel.mention,
                    inline=False
                )
                
                embed.add_field(
                    name="🔔 Notification Types",
                    value="\n".join([f"• {nt.replace('_', ' ').title()}" for nt in notification_types]),
                    inline=False
                )
                
                embed.set_footer(text="Monitoring system is now active")
                
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.followup.send("❌ Failed to configure monitoring. Please try again.", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Invalid channel ID. Please enter a valid number.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Error configuring monitoring: {str(e)}", ephemeral=True)

class PersistentTelegramMonitorView(discord.ui.View):
    """Persistent view that survives bot restarts"""
    
    def __init__(self, telegram_monitor):
        super().__init__(timeout=None)
        self.telegram_monitor = telegram_monitor
    
    @discord.ui.button(label="📊 Quick Stats", style=discord.ButtonStyle.secondary, emoji="📊", custom_id="telegram_monitor_stats")
    async def quick_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show quick monitoring statistics"""
        await interaction.response.defer(ephemeral=True)
        
        stats = self.telegram_monitor.get_monitoring_stats(interaction.guild_id)
        
        embed = discord.Embed(
            title="📊 Quick Stats",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        
        embed.add_field(
            name="Tracking",
            value=f"**{stats['tracked_count']}** total\n**{stats['available_count']}** available",
            inline=True
        )
        
        embed.add_field(
            name="Activity",
            value=f"**{stats['recent_changes']}** changes (24h)\n**{'Active' if self.telegram_monitor.monitoring_active else 'Inactive'}**",
            inline=True
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🔍 Check Username", style=discord.ButtonStyle.primary, emoji="🔍", custom_id="telegram_monitor_check")
    async def check_username(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Check a specific username availability"""
        await interaction.response.send_modal(QuickUsernameCheckModal(self.telegram_monitor))

class QuickUsernameCheckModal(discord.ui.Modal):
    def __init__(self, telegram_monitor):
        super().__init__(title="Check Username Availability")
        self.telegram_monitor = telegram_monitor
        
        self.username_input = discord.ui.TextInput(
            label="Username to Check",
            placeholder="Enter username to check availability",
            style=discord.TextStyle.short,
            max_length=32,
            required=True
        )
        self.add_item(self.username_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        username = self.username_input.value.strip().lower().replace('@', '')
        
        if not username:
            await interaction.followup.send("❌ Please enter a valid username.", ephemeral=True)
            return
        
        # Check username availability
        result = await self.telegram_monitor.check_username_availability(username)
        
        embed = discord.Embed(
            title=f"🔍 Username Check: @{username}",
            timestamp=datetime.now()
        )
        
        if result['status'] == 'available':
            embed.color = discord.Color.green()
            embed.add_field(
                name="Status",
                value="🟢 **Available**",
                inline=True
            )
        elif result['status'] == 'taken':
            embed.color = discord.Color.red()
            embed.add_field(
                name="Status",
                value="🔴 **Taken**",
                inline=True
            )
        else:
            embed.color = discord.Color.orange()
            embed.add_field(
                name="Status",
                value="⚪ **Unknown**",
                inline=True
            )
        
        embed.add_field(
            name="Confidence",
            value=f"{result.get('confidence', 0):.0%}",
            inline=True
        )
        
        embed.add_field(
            name="Method",
            value=result.get('method', 'unknown'),
            inline=True
        )
        
        if result['status'] == 'taken' and 'profile_data' in result:
            profile = result['profile_data']
            if profile.get('display_name'):
                embed.add_field(
                    name="Profile Info",
                    value=f"**Name:** {profile['display_name']}\n**Type:** {'Channel' if profile.get('is_channel') else 'User/Group'}",
                    inline=False
                )
        
        embed.set_footer(text=f"Checked at {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}")
        
        await interaction.followup.send(embed=embed, ephemeral=True)