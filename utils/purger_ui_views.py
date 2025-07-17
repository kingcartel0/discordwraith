"""
Enhanced UI for AutoPurger with interactive embeds and buttons
"""

import discord
from discord.ext import commands
import asyncio
from typing import Optional
import re
from datetime import datetime, timedelta

class PurgerMainView(discord.ui.View):
    """Main purger control panel with enhanced UI"""
    
    def __init__(self, purger_system, guild_id):
        super().__init__(timeout=300)
        self.purger_system = purger_system
        self.guild_id = guild_id
    
    @discord.ui.button(label="🗑️ Bulk Delete", style=discord.ButtonStyle.primary, emoji="🗑️")
    async def bulk_delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = BulkDeleteModal(self.purger_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="👤 Delete by User", style=discord.ButtonStyle.secondary, emoji="👤")
    async def delete_by_user(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = DeleteByUserModal(self.purger_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="⏰ Delete by Time", style=discord.ButtonStyle.secondary, emoji="⏰")
    async def delete_by_time(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = DeleteByTimeModal(self.purger_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🔍 Regex Delete", style=discord.ButtonStyle.secondary, emoji="🔍")
    async def regex_delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = RegexDeleteModal(self.purger_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="⚙️ Auto-Purge Setup", style=discord.ButtonStyle.success, emoji="⚙️")
    async def auto_purge_setup(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = AutoPurgeSetupModal(self.purger_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="📊 View Configs", style=discord.ButtonStyle.secondary, emoji="📊")
    async def view_configs(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        configs = await self.purger_system.get_guild_configs(self.guild_id)
        
        embed = discord.Embed(
            title="📊 Auto-Purge Configurations",
            description=f"Found {len(configs)} active auto-purge configurations",
            color=discord.Color.blue()
        )
        
        if configs:
            for config in configs:
                channel = interaction.guild.get_channel(config['channel_id'])
                channel_name = channel.name if channel else "Unknown Channel"
                
                embed.add_field(
                    name=f"#{channel_name}",
                    value=f"**Threshold:** {config['threshold']} messages\n"
                          f"**Interval:** {config['interval']} minutes\n"
                          f"**Status:** {'🟢 Active' if config['is_active'] else '🔴 Inactive'}\n"
                          f"**Last Run:** {config.get('last_run', 'Never')}",
                    inline=False
                )
        else:
            embed.add_field(
                name="No Auto-Purge Configurations",
                value="No auto-purge configurations are currently active.\nClick **⚙️ Auto-Purge Setup** to get started!",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🛑 Remove Auto-Purge", style=discord.ButtonStyle.danger, emoji="🛑")
    async def remove_auto_purge(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = RemoveAutoPurgeModal(self.purger_system, self.guild_id)
        await interaction.response.send_modal(modal)

class BulkDeleteModal(discord.ui.Modal):
    """Modal for bulk message deletion"""
    
    def __init__(self, purger_system, guild_id):
        super().__init__(title="Bulk Delete Messages")
        self.purger_system = purger_system
        self.guild_id = guild_id
    
    channel = discord.ui.TextInput(
        label="Channel",
        placeholder="Channel name or ID (optional, defaults to current channel)",
        required=False,
        max_length=100
    )
    
    amount = discord.ui.TextInput(
        label="Amount",
        placeholder="Number of messages to delete (1-100)",
        required=True,
        max_length=3
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # Parse amount
        try:
            amount = int(self.amount.value)
            if amount < 1 or amount > 100:
                raise ValueError("Amount must be between 1 and 100")
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be a number between 1 and 100.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Parse channel
        channel = interaction.channel
        if self.channel.value.strip():
            channel_input = self.channel.value.strip()
            if channel_input.startswith('#'):
                channel_name = channel_input[1:]
                channel = discord.utils.get(interaction.guild.channels, name=channel_name)
            elif channel_input.startswith('<#') and channel_input.endswith('>'):
                channel_id = int(channel_input[2:-1])
                channel = interaction.guild.get_channel(channel_id)
            else:
                try:
                    channel_id = int(channel_input)
                    channel = interaction.guild.get_channel(channel_id)
                except ValueError:
                    pass
        
        if not channel:
            embed = discord.Embed(
                title="❌ Invalid Channel",
                description="Please provide a valid channel or leave blank for current channel.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Check permissions
        if not channel.permissions_for(interaction.user).manage_messages:
            embed = discord.Embed(
                title="❌ Insufficient Permissions",
                description="You need **Manage Messages** permission to bulk delete.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Perform bulk deletion
        try:
            deleted_count = await self.purger_system.bulk_delete(channel, amount)
            
            embed = discord.Embed(
                title="✅ Bulk Delete Complete",
                description=f"Successfully deleted {deleted_count} messages from {channel.mention}",
                color=discord.Color.green()
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Delete Failed",
                description=f"Failed to delete messages: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class DeleteByUserModal(discord.ui.Modal):
    """Modal for deleting messages by user"""
    
    def __init__(self, purger_system, guild_id):
        super().__init__(title="Delete Messages by User")
        self.purger_system = purger_system
        self.guild_id = guild_id
    
    target_user = discord.ui.TextInput(
        label="Target User",
        placeholder="User mention, ID, or username",
        required=True,
        max_length=100
    )
    
    amount = discord.ui.TextInput(
        label="Amount",
        placeholder="Number of their messages to delete (1-100)",
        required=True,
        max_length=3
    )
    
    channel = discord.ui.TextInput(
        label="Channel",
        placeholder="Channel name or ID (optional, defaults to current channel)",
        required=False,
        max_length=100
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # Parse amount
        try:
            amount = int(self.amount.value)
            if amount < 1 or amount > 100:
                raise ValueError("Amount must be between 1 and 100")
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be a number between 1 and 100.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Parse user
        user_input = self.target_user.value.strip()
        target_user = None
        
        if user_input.startswith('<@') and user_input.endswith('>'):
            user_id = int(user_input[2:-1].replace('!', ''))
            target_user = interaction.guild.get_member(user_id)
        else:
            try:
                user_id = int(user_input)
                target_user = interaction.guild.get_member(user_id)
            except ValueError:
                # Try username search
                target_user = discord.utils.get(interaction.guild.members, name=user_input)
        
        if not target_user:
            embed = discord.Embed(
                title="❌ User Not Found",
                description="Could not find the specified user in this server.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Parse channel
        channel = interaction.channel
        if self.channel.value.strip():
            channel_input = self.channel.value.strip()
            if channel_input.startswith('#'):
                channel_name = channel_input[1:]
                channel = discord.utils.get(interaction.guild.channels, name=channel_name)
            elif channel_input.startswith('<#') and channel_input.endswith('>'):
                channel_id = int(channel_input[2:-1])
                channel = interaction.guild.get_channel(channel_id)
            else:
                try:
                    channel_id = int(channel_input)
                    channel = interaction.guild.get_channel(channel_id)
                except ValueError:
                    pass
        
        # Check permissions
        if not channel.permissions_for(interaction.user).manage_messages:
            embed = discord.Embed(
                title="❌ Insufficient Permissions",
                description="You need **Manage Messages** permission to delete messages.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Perform user deletion
        try:
            deleted_count = await self.purger_system.delete_by_user(channel, target_user, amount)
            
            embed = discord.Embed(
                title="✅ User Delete Complete",
                description=f"Successfully deleted {deleted_count} messages by {target_user.mention} from {channel.mention}",
                color=discord.Color.green()
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Delete Failed",
                description=f"Failed to delete messages: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class DeleteByTimeModal(discord.ui.Modal):
    """Modal for deleting messages by time range"""
    
    def __init__(self, purger_system, guild_id):
        super().__init__(title="Delete Messages by Time")
        self.purger_system = purger_system
        self.guild_id = guild_id
    
    hours = discord.ui.TextInput(
        label="Hours",
        placeholder="Delete messages from last X hours (1-24)",
        required=True,
        max_length=2
    )
    
    channel = discord.ui.TextInput(
        label="Channel",
        placeholder="Channel name or ID (optional, defaults to current channel)",
        required=False,
        max_length=100
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # Parse hours
        try:
            hours = int(self.hours.value)
            if hours < 1 or hours > 24:
                raise ValueError("Hours must be between 1 and 24")
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Hours",
                description="Hours must be a number between 1 and 24.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Parse channel
        channel = interaction.channel
        if self.channel.value.strip():
            channel_input = self.channel.value.strip()
            if channel_input.startswith('#'):
                channel_name = channel_input[1:]
                channel = discord.utils.get(interaction.guild.channels, name=channel_name)
            elif channel_input.startswith('<#') and channel_input.endswith('>'):
                channel_id = int(channel_input[2:-1])
                channel = interaction.guild.get_channel(channel_id)
            else:
                try:
                    channel_id = int(channel_input)
                    channel = interaction.guild.get_channel(channel_id)
                except ValueError:
                    pass
        
        # Check permissions
        if not channel.permissions_for(interaction.user).manage_messages:
            embed = discord.Embed(
                title="❌ Insufficient Permissions",
                description="You need **Manage Messages** permission to delete messages.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Perform time-based deletion
        try:
            deleted_count = await self.purger_system.delete_by_time(channel, hours)
            
            embed = discord.Embed(
                title="✅ Time Delete Complete",
                description=f"Successfully deleted {deleted_count} messages from the last {hours} hours in {channel.mention}",
                color=discord.Color.green()
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Delete Failed",
                description=f"Failed to delete messages: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class RegexDeleteModal(discord.ui.Modal):
    """Modal for deleting messages using regex patterns"""
    
    def __init__(self, purger_system, guild_id):
        super().__init__(title="Delete Messages by Regex")
        self.purger_system = purger_system
        self.guild_id = guild_id
    
    pattern = discord.ui.TextInput(
        label="Regex Pattern",
        placeholder="Enter regex pattern (e.g., 'spam|advertisement')",
        required=True,
        max_length=200
    )
    
    amount = discord.ui.TextInput(
        label="Max Messages",
        placeholder="Maximum messages to check (1-100)",
        required=True,
        max_length=3
    )
    
    channel = discord.ui.TextInput(
        label="Channel",
        placeholder="Channel name or ID (optional, defaults to current channel)",
        required=False,
        max_length=100
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # Parse amount
        try:
            amount = int(self.amount.value)
            if amount < 1 or amount > 100:
                raise ValueError("Amount must be between 1 and 100")
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be a number between 1 and 100.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Validate regex pattern
        try:
            re.compile(self.pattern.value)
        except re.error:
            embed = discord.Embed(
                title="❌ Invalid Regex",
                description="The provided regex pattern is invalid.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Parse channel
        channel = interaction.channel
        if self.channel.value.strip():
            channel_input = self.channel.value.strip()
            if channel_input.startswith('#'):
                channel_name = channel_input[1:]
                channel = discord.utils.get(interaction.guild.channels, name=channel_name)
            elif channel_input.startswith('<#') and channel_input.endswith('>'):
                channel_id = int(channel_input[2:-1])
                channel = interaction.guild.get_channel(channel_id)
            else:
                try:
                    channel_id = int(channel_input)
                    channel = interaction.guild.get_channel(channel_id)
                except ValueError:
                    pass
        
        # Check permissions
        if not channel.permissions_for(interaction.user).manage_messages:
            embed = discord.Embed(
                title="❌ Insufficient Permissions",
                description="You need **Manage Messages** permission to delete messages.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Perform regex deletion
        try:
            deleted_count = await self.purger_system.delete_by_regex(channel, self.pattern.value, amount)
            
            embed = discord.Embed(
                title="✅ Regex Delete Complete",
                description=f"Successfully deleted {deleted_count} messages matching pattern `{self.pattern.value}` from {channel.mention}",
                color=discord.Color.green()
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Delete Failed",
                description=f"Failed to delete messages: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class AutoPurgeSetupModal(discord.ui.Modal):
    """Modal for setting up auto-purge"""
    
    def __init__(self, purger_system, guild_id):
        super().__init__(title="Setup Auto-Purge")
        self.purger_system = purger_system
        self.guild_id = guild_id
    
    channel = discord.ui.TextInput(
        label="Channel",
        placeholder="Channel name or ID (optional, defaults to current channel)",
        required=False,
        max_length=100
    )
    
    threshold = discord.ui.TextInput(
        label="Message Threshold",
        placeholder="Delete when channel exceeds this many messages (50-1000)",
        required=True,
        max_length=4
    )
    
    interval = discord.ui.TextInput(
        label="Check Interval (minutes)",
        placeholder="How often to check (5-1440 minutes)",
        required=True,
        max_length=4
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Parse threshold
        try:
            threshold = int(self.threshold.value)
            if threshold < 50 or threshold > 1000:
                raise ValueError("Threshold must be between 50 and 1000")
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Threshold",
                description="Threshold must be a number between 50 and 1000.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Parse interval
        try:
            interval = int(self.interval.value)
            if interval < 5 or interval > 1440:
                raise ValueError("Interval must be between 5 and 1440 minutes")
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Interval",
                description="Interval must be a number between 5 and 1440 minutes.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Parse channel
        channel = interaction.channel
        if self.channel.value.strip():
            channel_input = self.channel.value.strip()
            if channel_input.startswith('#'):
                channel_name = channel_input[1:]
                channel = discord.utils.get(interaction.guild.channels, name=channel_name)
            elif channel_input.startswith('<#') and channel_input.endswith('>'):
                channel_id = int(channel_input[2:-1])
                channel = interaction.guild.get_channel(channel_id)
            else:
                try:
                    channel_id = int(channel_input)
                    channel = interaction.guild.get_channel(channel_id)
                except ValueError:
                    pass
        
        # Check permissions
        if not channel.permissions_for(interaction.user).manage_messages:
            embed = discord.Embed(
                title="❌ Insufficient Permissions",
                description="You need **Manage Messages** permission to setup auto-purge.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Setup auto-purge
        try:
            success = await self.purger_system.setup_auto_purge(channel, threshold, interval)
            
            if success:
                embed = discord.Embed(
                    title="✅ Auto-Purge Setup Complete",
                    description=f"Auto-purge configured for {channel.mention}\n"
                               f"**Threshold:** {threshold} messages\n"
                               f"**Check Interval:** {interval} minutes",
                    color=discord.Color.green()
                )
            else:
                embed = discord.Embed(
                    title="❌ Setup Failed",
                    description="Failed to setup auto-purge. Please try again.",
                    color=discord.Color.red()
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Setup Failed",
                description=f"Failed to setup auto-purge: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class RemoveAutoPurgeModal(discord.ui.Modal):
    """Modal for removing auto-purge configurations"""
    
    def __init__(self, purger_system, guild_id):
        super().__init__(title="Remove Auto-Purge")
        self.purger_system = purger_system
        self.guild_id = guild_id
    
    channel = discord.ui.TextInput(
        label="Channel",
        placeholder="Channel name or ID where auto-purge should be removed",
        required=True,
        max_length=100
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Parse channel
        channel_id = None
        channel_input = self.channel.value.strip()
        
        if channel_input.startswith('#'):
            channel_name = channel_input[1:]
            channel = discord.utils.get(interaction.guild.channels, name=channel_name)
            if channel:
                channel_id = channel.id
        elif channel_input.startswith('<#') and channel_input.endswith('>'):
            channel_id = int(channel_input[2:-1])
        else:
            try:
                channel_id = int(channel_input)
            except ValueError:
                pass
        
        if not channel_id:
            embed = discord.Embed(
                title="❌ Invalid Channel",
                description="Please provide a valid channel name or ID.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Remove auto-purge
        success = await self.purger_system.remove_auto_purge(channel_id)
        
        if success:
            channel = interaction.guild.get_channel(channel_id)
            embed = discord.Embed(
                title="✅ Auto-Purge Removed",
                description=f"Auto-purge removed from {channel.mention if channel else 'the channel'}",
                color=discord.Color.green()
            )
        else:
            embed = discord.Embed(
                title="❌ No Auto-Purge Found",
                description="No auto-purge configuration found for the specified channel.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)

def create_purger_embed():
    """Creates the main purger control embed"""
    embed = discord.Embed(
        title="🗑️ AutoPurger Control Panel",
        description="**Advanced Message Deletion System**\n\n"
                   "Choose an option below to manage message deletion, set up automatic purging, "
                   "or configure advanced filtering options for your server channels.",
        color=discord.Color.red()
    )
    
    embed.add_field(
        name="🗑️ Bulk Delete",
        value="Delete multiple messages at once (1-100)",
        inline=True
    )
    
    embed.add_field(
        name="👤 Delete by User",
        value="Delete messages from specific users",
        inline=True
    )
    
    embed.add_field(
        name="⏰ Delete by Time",
        value="Delete messages from last X hours",
        inline=True
    )
    
    embed.add_field(
        name="🔍 Regex Delete",
        value="Delete messages matching regex patterns",
        inline=True
    )
    
    embed.add_field(
        name="⚙️ Auto-Purge",
        value="Setup automatic message deletion",
        inline=True
    )
    
    embed.add_field(
        name="📊 Management",
        value="View and remove auto-purge configurations",
        inline=True
    )
    
    embed.set_footer(text="Click the buttons below to get started!")
    
    return embed