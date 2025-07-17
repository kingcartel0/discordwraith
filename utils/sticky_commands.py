"""
StickyBot Commands - Bundled sticky message functionality
"""

import discord
from discord.ext import commands
from utils.sticky_messages import StickyMessage
import asyncio

class StickyView(discord.ui.View):
    def __init__(self, sticky_system, channel_id, guild_id):
        super().__init__(timeout=300)
        self.sticky_system = sticky_system
        self.channel_id = channel_id
        self.guild_id = guild_id
    
    @discord.ui.button(label="📌 Create Sticky", style=discord.ButtonStyle.primary)
    async def create_sticky(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = StickyCreateModal(self.sticky_system, self.channel_id, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="⏹️ Stop Sticky", style=discord.ButtonStyle.danger)
    async def stop_sticky(self, interaction: discord.Interaction, button: discord.ui.Button):
        success = await self.sticky_system.stop_sticky_message(self.channel_id)
        
        if success:
            embed = discord.Embed(
                title="✅ Sticky Message Stopped",
                description="The sticky message has been stopped in this channel.",
                color=discord.Color.green()
            )
        else:
            embed = discord.Embed(
                title="❌ No Sticky Message",
                description="No active sticky message found in this channel.",
                color=discord.Color.red()
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🔄 Restart Sticky", style=discord.ButtonStyle.secondary)
    async def restart_sticky(self, interaction: discord.Interaction, button: discord.ui.Button):
        success = await self.sticky_system.restart_sticky_message(self.channel_id)
        
        if success:
            embed = discord.Embed(
                title="✅ Sticky Message Restarted",
                description="The sticky message has been restarted in this channel.",
                color=discord.Color.green()
            )
        else:
            embed = discord.Embed(
                title="❌ No Sticky Message Found",
                description="No previous sticky message found to restart.",
                color=discord.Color.red()
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="ℹ️ Sticky Info", style=discord.ButtonStyle.secondary)
    async def sticky_info(self, interaction: discord.Interaction, button: discord.ui.Button):
        info = await self.sticky_system.get_channel_sticky_info(self.channel_id)
        
        if info:
            embed = discord.Embed(
                title="📌 Sticky Message Info",
                color=discord.Color.blue()
            )
            embed.add_field(
                name="Content Preview",
                value=info['content'][:200] + "..." if len(info['content']) > 200 else info['content'],
                inline=False
            )
            embed.add_field(name="Status", value="🟢 Active" if info['is_active'] else "🔴 Inactive", inline=True)
            embed.add_field(name="Post Interval", value=f"{info['interval']} seconds", inline=True)
            embed.add_field(name="Message Threshold", value=f"{info['threshold']} messages", inline=True)
            embed.add_field(name="Created", value=f"<t:{int(info['created_at'].timestamp())}:R>", inline=True)
        else:
            embed = discord.Embed(
                title="❌ No Sticky Message",
                description="No sticky message configured for this channel.",
                color=discord.Color.red()
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="📋 Guild Stickies", style=discord.ButtonStyle.secondary)
    async def guild_stickies(self, interaction: discord.Interaction, button: discord.ui.Button):
        stickies = await self.sticky_system.get_guild_stickies(self.guild_id)
        
        if stickies:
            embed = discord.Embed(
                title="📌 Server Sticky Messages",
                color=discord.Color.blue()
            )
            
            for sticky in stickies[:10]:  # Show max 10
                channel = interaction.guild.get_channel(sticky['channel_id'])
                status = "🟢 Active" if sticky['is_active'] else "🔴 Inactive"
                embed.add_field(
                    name=f"#{channel.name if channel else 'Unknown'}",
                    value=f"{status}\n{sticky['content'][:50]}...",
                    inline=False
                )
        else:
            embed = discord.Embed(
                title="📌 Server Sticky Messages",
                description="No sticky messages configured in this server.",
                color=discord.Color.blue()
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

class StickyCreateModal(discord.ui.Modal):
    def __init__(self, sticky_system, channel_id, guild_id):
        super().__init__(title="Create Sticky Message")
        self.sticky_system = sticky_system
        self.channel_id = channel_id
        self.guild_id = guild_id
    
    message_content = discord.ui.TextInput(
        label="Sticky Message Content",
        placeholder="Enter the message to stick...",
        style=discord.TextStyle.paragraph,
        max_length=2000,
        required=True
    )
    
    post_interval = discord.ui.TextInput(
        label="Post Interval (seconds)",
        placeholder="15",
        default="15",
        max_length=3,
        required=False
    )
    
    message_threshold = discord.ui.TextInput(
        label="Message Threshold",
        placeholder="5",
        default="5",
        max_length=2,
        required=False
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            interval = int(self.post_interval.value) if self.post_interval.value else 15
            threshold = int(self.message_threshold.value) if self.message_threshold.value else 5
            
            # Validate inputs
            if interval < 10:
                interval = 10  # Minimum 10 seconds
            if threshold < 1:
                threshold = 1
            
            success = await self.sticky_system.create_sticky_message(
                channel_id=self.channel_id,
                guild_id=self.guild_id,
                content=self.message_content.value,
                user_id=interaction.user.id
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Sticky Message Created",
                    description="Your sticky message has been created and will appear shortly.",
                    color=discord.Color.green()
                )
                embed.add_field(name="Content", value=self.message_content.value[:200] + "..." if len(self.message_content.value) > 200 else self.message_content.value, inline=False)
                embed.add_field(name="Post Interval", value=f"{interval} seconds", inline=True)
                embed.add_field(name="Message Threshold", value=f"{threshold} messages", inline=True)
            else:
                embed = discord.Embed(
                    title="❌ Failed to Create Sticky",
                    description="There was an error creating the sticky message. Please try again.",
                    color=discord.Color.red()
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Input",
                description="Please enter valid numbers for interval and threshold.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"An error occurred: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup_sticky_commands(bot):
    """Setup sticky message commands"""
    
    # Initialize sticky system
    sticky_system = StickyMessage(bot)
    await sticky_system.load_active_stickies()
    
    # Note: Message event listener will be integrated into main bot.py on_message handler
    
    @bot.tree.command(name="sticky", description="Manage sticky messages in channels")
    @discord.app_commands.describe(
        action="Quick action to perform",
        message="Message content for quick stick"
    )
    @discord.app_commands.choices(action=[
        discord.app_commands.Choice(name="Quick Stick", value="quick"),
        discord.app_commands.Choice(name="Stop", value="stop"),
        discord.app_commands.Choice(name="Restart", value="restart"),
        discord.app_commands.Choice(name="Status", value="status"),
        discord.app_commands.Choice(name="Manage", value="manage")
    ])
    async def sticky_command(interaction: discord.Interaction, action: str = "manage", message: str = None):
        """Main sticky command with all functionality"""
        
        # Check permissions
        if not interaction.user.guild_permissions.manage_messages:
            embed = discord.Embed(
                title="❌ Insufficient Permissions",
                description="You need the **Manage Messages** permission to use sticky commands.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        channel_id = interaction.channel.id
        guild_id = interaction.guild.id
        
        if action == "quick" and message:
            # Quick stick a message
            success = await sticky_system.create_sticky_message(
                channel_id=channel_id,
                guild_id=guild_id,
                content=message,
                user_id=interaction.user.id
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Quick Sticky Created",
                    description=f"Message stickied: {message[:100]}...",
                    color=discord.Color.green()
                )
            else:
                embed = discord.Embed(
                    title="❌ Failed to Create Sticky",
                    description="There was an error creating the sticky message.",
                    color=discord.Color.red()
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        elif action == "stop":
            # Stop sticky message
            success = await sticky_system.stop_sticky_message(channel_id)
            
            if success:
                embed = discord.Embed(
                    title="✅ Sticky Message Stopped",
                    description="The sticky message has been stopped.",
                    color=discord.Color.green()
                )
            else:
                embed = discord.Embed(
                    title="❌ No Sticky Message",
                    description="No active sticky message found.",
                    color=discord.Color.red()
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        elif action == "restart":
            # Restart sticky message
            success = await sticky_system.restart_sticky_message(channel_id)
            
            if success:
                embed = discord.Embed(
                    title="✅ Sticky Message Restarted",
                    description="The sticky message has been restarted.",
                    color=discord.Color.green()
                )
            else:
                embed = discord.Embed(
                    title="❌ No Sticky Message Found",
                    description="No previous sticky message found to restart.",
                    color=discord.Color.red()
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        elif action == "status":
            # Show sticky status
            info = await sticky_system.get_channel_sticky_info(channel_id)
            
            if info:
                embed = discord.Embed(
                    title="📌 Sticky Message Status",
                    color=discord.Color.blue()
                )
                embed.add_field(
                    name="Content Preview",
                    value=info['content'][:200] + "..." if len(info['content']) > 200 else info['content'],
                    inline=False
                )
                embed.add_field(name="Status", value="🟢 Active" if info['is_active'] else "🔴 Inactive", inline=True)
                embed.add_field(name="Post Interval", value=f"{info['interval']} seconds", inline=True)
                embed.add_field(name="Message Threshold", value=f"{info['threshold']} messages", inline=True)
            else:
                embed = discord.Embed(
                    title="❌ No Sticky Message",
                    description="No sticky message configured for this channel.",
                    color=discord.Color.red()
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        else:
            # Show management interface
            embed = discord.Embed(
                title="📌 Sticky Message Management",
                description="Use the buttons below to manage sticky messages in this channel.",
                color=discord.Color.blue()
            )
            
            # Show current status
            info = await sticky_system.get_channel_sticky_info(channel_id)
            if info:
                embed.add_field(
                    name="Current Status",
                    value=f"{'🟢 Active' if info['is_active'] else '🔴 Inactive'}\n{info['content'][:100]}...",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Current Status",
                    value="No sticky message configured",
                    inline=False
                )
            
            embed.add_field(
                name="How it Works",
                value="• Messages repost every 15 seconds OR after 5 new messages\n• Previous sticky messages are automatically deleted\n• Only works in text channels",
                inline=False
            )
            
            view = StickyView(sticky_system, channel_id, guild_id)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    return sticky_system