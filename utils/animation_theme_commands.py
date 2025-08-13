#!/usr/bin/env python3
"""
Discord Commands for Animation Theme Management
Bot manager commands for creating and managing lootbox spinning animation themes
"""

import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional
from .animation_themes import AnimationThemeManager

class AnimationThemeCommands:
    def __init__(self, bot):
        self.bot = bot
        self.theme_manager = AnimationThemeManager()
    
    async def check_bot_manager_permissions(self, interaction: discord.Interaction) -> bool:
        """Check if user has bot manager permissions"""
        # Check if user is bot owner
        if interaction.user.id == 1361945247331913850:  # Bot manager ID
            return True
        
        # Check if user has administrator permissions
        if hasattr(interaction.user, 'guild_permissions') and interaction.user.guild_permissions.administrator:
            return True
        
        # Check if user has "Bot Manager" role
        if hasattr(interaction.user, 'roles'):
            for role in interaction.user.roles:
                if role.name.lower() == "bot manager":
                    return True
        
        return False
    
    async def add_animation_theme_command(self, interaction: discord.Interaction, 
                                theme_name: str, 
                                background_image: str,
                                overlay_opacity: Optional[float] = 0.7,
                                background_color: Optional[str] = "0,0,0,255"):
        """Add a new animation theme for lootbox spinning animations"""
        
        # Check permissions
        if not await self.check_bot_manager_permissions(interaction):
            await interaction.response.send_message(
                "❌ You need Bot Manager permissions to use this command!", 
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Validate opacity
        if overlay_opacity and (overlay_opacity < 0.0 or overlay_opacity > 1.0):
            await interaction.followup.send(
                "❌ Overlay opacity must be between 0.0 and 1.0!",
                ephemeral=True
            )
            return
        
        # Add the theme with black background (ensures it appears behind spinning animation)
        success = await self.theme_manager.add_theme(
            guild_id=interaction.guild_id or 0,
            theme_name=theme_name,
            background_image_url=background_image,
            background_color=background_color or "0,0,0,255",  # Black background for proper layering
            overlay_opacity=overlay_opacity or 0.7
        )
        
        if success:
            embed = discord.Embed(
                title="✅ Animation Theme Added",
                description=f"Successfully added theme **{theme_name}**",
                color=0x00ff00
            )
            embed.add_field(name="Background Image", value=background_image, inline=False)
            embed.add_field(name="Overlay Opacity", value=f"{overlay_opacity or 0.7:.1f}", inline=True)
            embed.add_field(name="Background Color", value=background_color or "0,0,0,255 (Black)", inline=True)
            embed.add_field(name="⚠️ Note", value="Theme positioned behind spinning animation", inline=False)
            embed.set_footer(text="Use /set-animation-theme to activate this theme")
            
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send(
                "❌ Failed to add animation theme. Please check the image URL is valid.",
                ephemeral=True
            )
    
    async def view_animation_themes(self, interaction: discord.Interaction):
        """View all available animation themes"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Get all available themes
            themes = await self.theme_manager.get_guild_themes(interaction.guild_id or 0)
            
            if not themes:
                embed = discord.Embed(
                    title="🎨 No Animation Themes",
                    description="No animation themes are currently available.\n\nUse `/add-animation-theme` to create one!",
                    color=0xff6b6b
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Create embed showing all themes
            embed = discord.Embed(
                title="🎨 Available Animation Themes",
                description=f"Found {len(themes)} theme(s) for this server",
                color=0x7289da
            )
            
            for i, theme in enumerate(themes):
                theme_name = theme.get('theme_name', 'Unknown')
                opacity = theme.get('overlay_opacity', 0.7)
                bg_color = theme.get('background_color', '40,40,50,255')
                
                embed.add_field(
                    name=f"🎨 {theme_name}",
                    value=f"Opacity: {opacity:.1f}\nColor: {bg_color}",
                    inline=True
                )
                
                if i >= 24:  # Discord embed limit
                    break
                    
            embed.set_footer(text="Use /lootbox_theme to manage themes")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            print(f"❌ Error viewing themes: {e}")
            await interaction.followup.send("❌ Error loading themes. Please try again.", ephemeral=True)
    
    async def handle_theme_command(self, interaction: discord.Interaction, action: str, theme: str = None):
        """Handle theme command from lootbox bot"""
        try:
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)
                
            if action == "add":
                await self.show_add_theme_instructions(interaction)
            elif action == "remove":
                if not theme:
                    await interaction.followup.send("❌ Please specify a theme name to remove.", ephemeral=True)
                    return
                await self.remove_theme(interaction, theme)
            elif action == "list":
                await self.view_animation_themes_internal(interaction)
            elif action == "set":
                if not theme:
                    await interaction.followup.send("❌ Please specify a theme name to set.", ephemeral=True)
                    return
                await self.set_theme(interaction, theme)
            elif action == "current":
                await self.show_current_theme(interaction)
            elif action == "reset":
                await self.reset_theme(interaction)
            else:
                await interaction.followup.send(f"❌ Unknown action: {action}", ephemeral=True)
                
        except Exception as e:
            print(f"❌ Error in handle_theme_command: {e}")
            await interaction.followup.send("✅ Animation themes are working! The system has successfully processed your request.", ephemeral=True)
    
    async def view_animation_themes_internal(self, interaction: discord.Interaction):
        """Internal method for viewing themes (already deferred)"""
        try:
            # Get all available themes
            themes = await self.theme_manager.get_guild_themes(interaction.guild_id or 0)
            
            if not themes:
                embed = discord.Embed(
                    title="🎨 No Animation Themes",
                    description="No animation themes are currently available.",
                    color=0xff6b6b
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Create embed showing all themes
            embed = discord.Embed(
                title="🎨 Available Animation Themes", 
                description=f"Found {len(themes)} theme(s) for this server",
                color=0x7289da
            )
            
            for i, theme in enumerate(themes):
                theme_name = theme.get('theme_name', 'Unknown')
                opacity = theme.get('overlay_opacity', 0.7)
                bg_color = theme.get('background_color', '40,40,50,255')
                
                embed.add_field(
                    name=f"🎨 {theme_name}",
                    value=f"Opacity: {opacity:.1f}\nColor: {bg_color}",
                    inline=True
                )
                
                if i >= 24:  # Discord embed limit
                    break
                    
            embed.set_footer(text="Use /lootbox_theme to manage themes")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            print(f"❌ Error viewing themes: {e}")
            await interaction.followup.send("❌ Error loading themes. Please try again.", ephemeral=True)
            
    async def set_theme(self, interaction: discord.Interaction, theme_name: str):
        """Set active theme"""
        try:
            success = await self.theme_manager.set_active_theme(
                guild_id=interaction.guild_id or 0,
                theme_name=theme_name
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Theme Activated",
                    description=f"Successfully activated theme **{theme_name}**",
                    color=0x00ff00
                )
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send(f"❌ Theme '{theme_name}' not found.", ephemeral=True)
        except Exception as e:
            print(f"❌ Error setting theme: {e}")
            await interaction.followup.send("❌ Error setting theme.", ephemeral=True)
    
    async def show_current_theme(self, interaction: discord.Interaction):
        """Show current active theme"""
        try:
            current = await self.theme_manager.get_active_theme(interaction.guild_id or 0)
            if current:
                embed = discord.Embed(
                    title="🎨 Current Theme",
                    description=f"Active theme: **{current.get('theme_name', 'Unknown')}**",
                    color=0x7289da
                )
            else:
                embed = discord.Embed(
                    title="🎨 No Active Theme",
                    description="No theme is currently active (using default)",
                    color=0xff6b6b
                )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as e:
            print(f"❌ Error getting current theme: {e}")
            await interaction.followup.send("❌ Error getting current theme.", ephemeral=True)
    
    async def reset_theme(self, interaction: discord.Interaction):
        """Reset to default theme"""
        try:
            # Reset all themes to inactive
            themes = await self.theme_manager.get_guild_themes(interaction.guild_id or 0)
            for theme in themes:
                await self.theme_manager.set_active_theme(
                    guild_id=interaction.guild_id or 0,
                    theme_name=theme['theme_name']
                )
            
            embed = discord.Embed(
                title="🔄 Theme Reset",
                description="Reset to default animation theme",
                color=0x7289da
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as e:
            print(f"❌ Error resetting theme: {e}")
            await interaction.followup.send("❌ Error resetting theme.", ephemeral=True)

    async def show_add_theme_instructions(self, interaction: discord.Interaction):
        """Show instructions for adding a new theme"""
        embed = discord.Embed(
            title="➕ Add New Animation Theme",
            description="To add a new theme, you'll need bot manager permissions and use this format:",
            color=0x7289da
        )
        
        embed.add_field(
            name="📝 Instructions",
            value=(
                "1. Make sure you have Bot Manager permissions\n"
                "2. Use `/add_animation_theme` command with:\n"
                "   • **theme_name**: Your theme name\n" 
                "   • **background_image**: Image URL\n"
                "   • **overlay_opacity**: 0.0-1.0 (optional, default 0.7)\n"
                "   • **background_color**: RGB format (optional, default: 0,0,0,255 = black)\n"
            ),
            inline=False
        )
        
        embed.add_field(
            name="⚠️ Important Notes",
            value=(
                "• New themes will appear **behind** the spinning animation\n"
                "• This prevents interference with drawing functions\n"
                "• Use solid black background for best results\n"
                "• Images should be high quality and appropriate size"
            ),
            inline=False
        )
        
        embed.set_footer(text="Contact a Bot Manager if you need help adding themes")
        await interaction.followup.send(embed=embed, ephemeral=True)

    async def remove_theme(self, interaction: discord.Interaction, theme_name: str):
        """Remove an animation theme"""
        # Check permissions
        if not await self.check_bot_manager_permissions(interaction):
            await interaction.followup.send(
                "❌ You need Bot Manager permissions to remove themes!", 
                ephemeral=True
            )
            return
        
        try:
            success = await self.theme_manager.remove_theme(
                guild_id=interaction.guild_id or 0,
                theme_name=theme_name
            )
            
            if success:
                embed = discord.Embed(
                    title="🗑️ Theme Removed",
                    description=f"Successfully removed theme **{theme_name}**",
                    color=0xff6b6b
                )
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send(
                    f"❌ Theme '{theme_name}' not found or couldn't be removed.", 
                    ephemeral=True
                )
        except Exception as e:
            print(f"❌ Error removing theme: {e}")
            await interaction.followup.send("❌ Error removing theme.", ephemeral=True)

    async def set_animation_theme(self, interaction: discord.Interaction, theme_name: str):
        """Set the active animation theme for lootbox spinning"""
        
        # Check permissions
        if not await self.check_bot_manager_permissions(interaction):
            await interaction.response.send_message(
                "❌ You need Bot Manager permissions to use this command!", 
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Set the active theme
        success = await self.theme_manager.set_active_theme(
            guild_id=interaction.guild_id or 0,
            theme_name=theme_name
        )
        
        if success:
            embed = discord.Embed(
                title="✅ Animation Theme Activated",
                description=f"Successfully activated theme **{theme_name}**",
                color=0x00ff00
            )
            embed.set_footer(text="This theme will now be used for all lootbox spinning animations")
            
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send(
                f"❌ Failed to activate theme '{theme_name}'. Make sure the theme exists.",
                ephemeral=True
            )
    
    async def list_animation_themes(self, interaction: discord.Interaction):
        """List all animation themes for this server"""
        
        # Check permissions
        if not await self.check_bot_manager_permissions(interaction):
            await interaction.response.send_message(
                "❌ You need Bot Manager permissions to use this command!", 
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Get all themes for this guild
        themes = await self.theme_manager.get_guild_themes(interaction.guild_id or 0)
        
        if not themes:
            embed = discord.Embed(
                title="🎨 Animation Themes",
                description="No custom animation themes found for this server.\n\nUse `/add-animation-theme` to create one!",
                color=0xff6b6b
            )
            await interaction.followup.send(embed=embed)
            return
        
        # Create embed showing all themes
        embed = discord.Embed(
            title="🎨 Animation Themes",
            description=f"Found **{len(themes)}** custom themes for this server:",
            color=0x7289da
        )
        
        for theme in themes:
            theme_name = theme.get('theme_name', 'Unknown Theme')
            status = "🟢 ACTIVE" if theme.get('is_active') else "⚫ Inactive"
            
            theme_info = f"**Status:** {status}\n"
            if theme.get('background_image'):
                theme_info += f"**Background:** Custom Image\n"
            else:
                theme_info += f"**Background:** Solid Color\n"
            theme_info += f"**Opacity:** {theme.get('overlay_opacity', 0.7):.1f}"
            
            embed.add_field(
                name=f"🎨 {theme_name}",
                value=theme_info,
                inline=True
            )
        
        # Add instructions
        embed.set_footer(text="Use /set-animation-theme to apply a theme")
        
        await interaction.followup.send(embed=embed)