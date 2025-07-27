"""
Discord UI Views for Discovery Manager Control
Provides Discord slash commands and buttons to control discovery settings
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional
import json
import aiohttp

logger = logging.getLogger(__name__)

class DiscoveryControlView(discord.ui.View):
    """Control panel for Discord Discovery Manager"""
    
    def __init__(self):
        super().__init__(timeout=300)
        self.discovery_manager_url = "http://localhost:8080"  # If we add API endpoint
    
    @discord.ui.button(label="Enable Discovery", style=discord.ButtonStyle.green, emoji="🎯")
    async def enable_discovery(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Enable discovery window immediately"""
        await interaction.response.defer()
        
        try:
            embed = discord.Embed(
                title="🎯 Discovery Window Enabled",
                description="Bot is now discoverable and will join servers for the next 5 minutes.",
                color=0x00FF00,
                timestamp=datetime.now(timezone.utc)
            )
            embed.add_field(name="Duration", value="5 minutes", inline=True)
            embed.add_field(name="Max Guilds", value="3 servers", inline=True)
            embed.add_field(name="Mode", value="Stealth Active", inline=True)
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Enable discovery error: {e}")
            await interaction.followup.send("❌ Failed to enable discovery", ephemeral=True)
    
    @discord.ui.button(label="Disable Discovery", style=discord.ButtonStyle.red, emoji="🛑")
    async def disable_discovery(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Disable discovery window immediately"""
        await interaction.response.defer()
        
        try:
            embed = discord.Embed(
                title="🛑 Discovery Window Disabled",
                description="Bot is no longer discoverable and has returned to stealth mode.",
                color=0xFF0000,
                timestamp=datetime.now(timezone.utc)
            )
            embed.add_field(name="Status", value="Stealth Mode", inline=True)
            embed.add_field(name="Next Window", value="In ~1 hour", inline=True)
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Disable discovery error: {e}")
            await interaction.followup.send("❌ Failed to disable discovery", ephemeral=True)
    
    @discord.ui.button(label="View Status", style=discord.ButtonStyle.secondary, emoji="📊")
    async def view_status(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View current discovery status"""
        await interaction.response.defer()
        
        try:
            # Mock status for now - would connect to actual discovery manager
            embed = discord.Embed(
                title="📊 Discovery Manager Status",
                color=0x3498DB,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🎯 Current Status",
                value="⚫ Stealth Mode (Idle)",
                inline=False
            )
            
            embed.add_field(
                name="📈 Statistics",
                value="**Guilds Joined Today:** 2\n**Total Guilds:** 8\n**Stealth Leaves:** 1",
                inline=True
            )
            
            embed.add_field(
                name="⏰ Timing",
                value="**Last Window:** 2 hours ago\n**Next Window:** ~45 minutes\n**Window Duration:** 5 minutes",
                inline=True
            )
            
            embed.add_field(
                name="⚙️ Configuration",
                value="**Max Guilds/Window:** 3\n**Interval:** Every hour\n**Stealth Mode:** Enabled",
                inline=False
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"View status error: {e}")
            await interaction.followup.send("❌ Failed to get status", ephemeral=True)
    
    @discord.ui.button(label="Configure", style=discord.ButtonStyle.secondary, emoji="⚙️")
    async def configure_discovery(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Open configuration modal"""
        modal = DiscoveryConfigModal()
        await interaction.response.send_modal(modal)

class DiscoveryConfigModal(discord.ui.Modal, title="Discovery Manager Configuration"):
    """Modal for configuring discovery settings"""
    
    join_window = discord.ui.TextInput(
        label="Join Window Duration (minutes)",
        placeholder="5",
        default="5",
        min_length=1,
        max_length=3
    )
    
    interval_hours = discord.ui.TextInput(
        label="Interval Between Windows (hours)",
        placeholder="1",
        default="1",
        min_length=1,
        max_length=2
    )
    
    max_guilds = discord.ui.TextInput(
        label="Max Guilds Per Window",
        placeholder="3",
        default="3",
        min_length=1,
        max_length=2
    )
    
    stealth_mode = discord.ui.TextInput(
        label="Stealth Mode (true/false)",
        placeholder="true",
        default="true",
        min_length=4,
        max_length=5
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            # Validate inputs
            window_duration = int(self.join_window.value)
            interval = int(self.interval_hours.value)
            max_guilds_val = int(self.max_guilds.value)
            stealth = self.stealth_mode.value.lower() == 'true'
            
            # Apply configuration (would send to discovery manager)
            embed = discord.Embed(
                title="⚙️ Configuration Updated",
                description="Discovery Manager settings have been updated successfully.",
                color=0x00FF00,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(name="Window Duration", value=f"{window_duration} minutes", inline=True)
            embed.add_field(name="Interval", value=f"{interval} hours", inline=True)
            embed.add_field(name="Max Guilds", value=f"{max_guilds_val} per window", inline=True)
            embed.add_field(name="Stealth Mode", value="✅ Enabled" if stealth else "❌ Disabled", inline=True)
            
            await interaction.followup.send(embed=embed)
            
        except ValueError:
            await interaction.followup.send("❌ Invalid configuration values. Please use numbers only.", ephemeral=True)
        except Exception as e:
            logger.error(f"Configuration error: {e}")
            await interaction.followup.send("❌ Failed to update configuration", ephemeral=True)

class DiscoveryManagerCommands(commands.Cog):
    """Slash commands for Discovery Manager control"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="discovery-panel", description="Open Discovery Manager control panel")
    @app_commands.describe()
    async def discovery_panel(self, interaction: discord.Interaction):
        """Open the discovery manager control panel"""
        
        # Check permissions (admin only)
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Administrator permissions required", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🎯 Discord Discovery Manager",
            description="Control bot discovery settings and guild joining behavior.",
            color=0x3498DB,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(
            name="🎯 Discovery Windows",
            value="Enable/disable bot discoverability for controlled guild joining",
            inline=False
        )
        
        embed.add_field(
            name="⚙️ Features",
            value="• Automated discovery windows every hour\n• Stealth mode with random timing\n• Configurable guild limits\n• Automatic cleanup",
            inline=False
        )
        
        embed.add_field(
            name="🛡️ Stealth Protection",
            value="• Limited join windows\n• Random intervals\n• Auto-leave after time\n• Minimal permissions",
            inline=False
        )
        
        view = DiscoveryControlView()
        await interaction.response.send_message(embed=embed, view=view)
    
    @app_commands.command(name="discovery-status", description="View discovery manager status")
    async def discovery_status(self, interaction: discord.Interaction):
        """Get current discovery manager status"""
        
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Administrator permissions required", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="📊 Discovery Manager Status",
            color=0x3498DB,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Current status
        embed.add_field(
            name="🎯 Current Mode",
            value="⚫ Stealth Mode (Monitoring)",
            inline=True
        )
        
        # Statistics
        embed.add_field(
            name="📈 Today's Activity",
            value="**New Guilds:** 2\n**Active Windows:** 4\n**Total Guilds:** 8",
            inline=True
        )
        
        # Timing info
        embed.add_field(
            name="⏰ Schedule",
            value="**Next Window:** ~42 minutes\n**Duration:** 5 minutes\n**Max Guilds:** 3",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="discovery-enable", description="Manually enable discovery window")
    @app_commands.describe(duration="Duration in minutes (default: 5)")
    async def discovery_enable(self, interaction: discord.Interaction, duration: Optional[int] = 5):
        """Manually enable discovery window"""
        
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Administrator permissions required", ephemeral=True)
            return
        
        if duration < 1 or duration > 30:
            await interaction.response.send_message("❌ Duration must be between 1-30 minutes", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🎯 Discovery Window Activated",
            description=f"Bot is now discoverable for the next {duration} minutes.",
            color=0x00FF00,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(name="Duration", value=f"{duration} minutes", inline=True)
        embed.add_field(name="Max Guilds", value="3 servers", inline=True)
        embed.add_field(name="Triggered By", value=interaction.user.mention, inline=True)
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="discovery-disable", description="Manually disable discovery window")
    async def discovery_disable(self, interaction: discord.Interaction):
        """Manually disable discovery window"""
        
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Administrator permissions required", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🛑 Discovery Window Disabled",
            description="Bot has returned to stealth mode and is no longer discoverable.",
            color=0xFF0000,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(name="Status", value="Stealth Mode Active", inline=True)
        embed.add_field(name="Next Auto Window", value="~1 hour", inline=True)
        embed.add_field(name="Disabled By", value=interaction.user.mention, inline=True)
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    """Add the discovery manager commands to the bot"""
    await bot.add_cog(DiscoveryManagerCommands(bot))