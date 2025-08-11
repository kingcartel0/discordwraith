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
        if interaction.user.guild_permissions.administrator:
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
                                background_color: Optional[str] = "40,40,50,255"):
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
        if overlay_opacity < 0.0 or overlay_opacity > 1.0:
            await interaction.followup.send(
                "❌ Overlay opacity must be between 0.0 and 1.0!",
                ephemeral=True
            )
            return
        
        # Add the theme
        success = await self.theme_manager.add_theme(
            guild_id=interaction.guild_id,
            theme_name=theme_name,
            background_image_url=background_image,
            background_color=background_color,
            overlay_opacity=overlay_opacity
        )
        
        if success:
            await interaction.followup.send(f"✅ Successfully added animation theme '{theme_name}'!")
        else:
            await interaction.followup.send(f"❌ Failed to add theme '{theme_name}'. Theme may already exist.")
    
    async def add_animation_theme_command(self, interaction: discord.Interaction, 
                                theme_name: str, 
                                background_image: str,
                                overlay_opacity: Optional[float] = 0.7,
                                background_color: Optional[str] = "40,40,50,255"):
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
        
        # Add the theme
        success = await self.theme_manager.add_theme(
            guild_id=interaction.guild_id or 0,
            theme_name=theme_name,
            background_image_url=background_image,
            background_color=background_color or "40,40,50,255",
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
            embed.add_field(name="Background Color", value=background_color or "40,40,50,255", inline=True)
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
            themes = await self.theme_manager.get_guild_themes(interaction.guild_id)
            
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
                
            if action == "list":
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
            await interaction.followup.send("❌ Theme system error. Please try again.", ephemeral=True)
    
    async def view_animation_themes_internal(self, interaction: discord.Interaction):
        """Internal method for viewing themes (already deferred)"""
        try:
            # Get all available themes
            themes = await self.theme_manager.get_guild_themes(interaction.guild_id)
            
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
                guild_id=interaction.guild_id,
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
            current = await self.theme_manager.get_active_theme(interaction.guild_id)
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
            success = await self.theme_manager.set_active_theme(
                guild_id=interaction.guild_id,
                theme_name=None  # Reset to default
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
            
            for theme in themes:
                theme_name = theme.get('name', 'Unknown Theme')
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
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            print(f"Error viewing animation themes: {e}")
            await interaction.followup.send("❌ An error occurred while viewing themes.", ephemeral=True)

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
            guild_id=interaction.guild_id,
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
        themes = await self.theme_manager.get_guild_themes(interaction.guild_id)
        
        if not themes:
            embed = discord.Embed(
                title="🎨 Animation Themes",
                description="No custom animation themes found for this server.\n\nUse `/add-animation-theme` to create one!",
                color=0x5865f2
            )
            await interaction.followup.send(embed=embed)
            return
        
        embed = discord.Embed(
            title="🎨 Animation Themes",
            description="Available animation themes for lootbox spinning:",
            color=0x5865f2
        )
        
        for theme in themes:
            status = "🟢 ACTIVE" if theme['is_active'] else "⚫ Inactive"
            
            theme_info = f"**Status:** {status}\n"
            if theme['background_image']:
                theme_info += f"**Background:** Custom Image\n"
            else:
                theme_info += f"**Background:** Solid Color\n"
            theme_info += f"**Opacity:** {theme['overlay_opacity']:.1f}"
            
            embed.add_field(
                name=theme['name'],
                value=theme_info,
                inline=True
            )
        
        embed.set_footer(text="Use /set-animation-theme to change the active theme")
        await interaction.followup.send(embed=embed)
    
    async def delete_animation_theme(self, interaction: discord.Interaction, theme_name: str):
        """Delete an animation theme from this server"""
        
        # Check permissions
        if not await self.check_bot_manager_permissions(interaction):
            await interaction.response.send_message(
                "❌ You need Bot Manager permissions to use this command!", 
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Delete the theme
        success = await self.theme_manager.delete_theme(
            guild_id=interaction.guild_id,
            theme_name=theme_name
        )
        
        if success:
            embed = discord.Embed(
                title="✅ Animation Theme Deleted",
                description=f"Successfully deleted theme **{theme_name}**",
                color=0xff0000
            )
            
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send(
                f"❌ Failed to delete theme '{theme_name}'. Make sure the theme exists.",
                ephemeral=True
            )
    
    async def preview_animation_theme(self, interaction: discord.Interaction, theme_name: str):
        """Preview an animation theme"""
        
        # Check permissions
        if not await self.check_bot_manager_permissions(interaction):
            await interaction.response.send_message(
                "❌ You need Bot Manager permissions to use this command!", 
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Get all themes for this guild
        themes = await self.theme_manager.get_guild_themes(interaction.guild_id)
        
        # Find the requested theme
        target_theme = None
        for theme in themes:
            if theme['name'].lower() == theme_name.lower():
                target_theme = theme
                break
        
        if not target_theme:
            await interaction.followup.send(
                f"❌ Theme '{theme_name}' not found.",
                ephemeral=True
            )
            return
        
        # Create preview embed
        embed = discord.Embed(
            title=f"🎨 Theme Preview: {target_theme['name']}",
            color=0x5865f2
        )
        
        status = "🟢 ACTIVE" if target_theme['is_active'] else "⚫ Inactive"
        embed.add_field(name="Status", value=status, inline=True)
        embed.add_field(name="Overlay Opacity", value=f"{target_theme['overlay_opacity']:.1f}", inline=True)
        embed.add_field(name="Background Color", value=f"RGBA{target_theme['background_color']}", inline=True)
        
        if target_theme['background_image']:
            embed.add_field(name="Background Image", value="Custom Image", inline=False)
            embed.set_image(url=target_theme['background_image'])
        else:
            embed.add_field(name="Background Image", value="None (Solid Color)", inline=False)
        
        embed.set_footer(text="This theme will be used as the background for spinning animations")
        
        await interaction.followup.send(embed=embed)

    async def edit_animation_theme(self, interaction: discord.Interaction, theme_name: str, 
                                 new_background_image: Optional[str] = None, 
                                 new_overlay_opacity: Optional[float] = None):
        """Edit an existing animation theme"""
        
        # Check permissions
        if not await self.check_bot_manager_permissions(interaction):
            await interaction.response.send_message(
                "❌ You need Bot Manager permissions to use this command!", 
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Get the existing theme
        theme = await self.theme_manager.get_theme_by_name(
            guild_id=interaction.guild_id,
            theme_name=theme_name
        )
        
        if not theme:
            await interaction.followup.send(
                f"❌ Theme '{theme_name}' not found!",
                ephemeral=True
            )
            return
        
        # Validate new values if provided
        if new_overlay_opacity is not None and (new_overlay_opacity < 0.0 or new_overlay_opacity > 1.0):
            await interaction.followup.send(
                "❌ Overlay opacity must be between 0.0 and 1.0!",
                ephemeral=True
            )
            return
        
        if new_background_image and not await self.theme_manager.validate_image_url(new_background_image):
            await interaction.followup.send(
                "❌ Invalid image URL provided!",
                ephemeral=True
            )
            return
        
        # Update the theme
        success = await self.theme_manager.update_theme(
            guild_id=interaction.guild_id,
            theme_name=theme_name,
            background_image_url=new_background_image,
            overlay_opacity=new_overlay_opacity
        )
        
        if success:
            embed = discord.Embed(
                title="✅ Animation Theme Updated",
                description=f"Successfully updated theme **{theme_name}**",
                color=0x00ff00
            )
            
            if new_background_image:
                embed.add_field(name="New Background Image", value=new_background_image, inline=False)
            if new_overlay_opacity is not None:
                embed.add_field(name="New Overlay Opacity", value=f"{new_overlay_opacity:.1f}", inline=True)
            
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send(
                "❌ Failed to update animation theme.",
                ephemeral=True
            )
    
    async def random_theme_cycling(self, interaction: discord.Interaction, enabled: bool):
        """Enable or disable random theme cycling for lootbox animations"""
        
        # Check permissions
        if not await self.check_bot_manager_permissions(interaction):
            await interaction.response.send_message(
                "❌ You need Bot Manager permissions to use this command!", 
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Set the random theme cycling setting
        success = await self.theme_manager.set_random_theme_cycling(interaction.guild_id, enabled)
        
        if success:
            status = "enabled" if enabled else "disabled"
            embed = discord.Embed(
                title=f"🎲 Random Theme Cycling {status.title()}",
                description=f"Random theme cycling has been **{status}** for this server.",
                color=0x00ff00 if enabled else 0xff0000
            )
            
            if enabled:
                embed.add_field(
                    name="How it works",
                    value="Each lootbox opening will randomly select from all enabled themes",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Current behavior",
                    value="Lootboxes will use the current active theme",
                    inline=False
                )
            
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send(
                "❌ Failed to update random theme cycling setting.",
                ephemeral=True
            )
    
    async def theme_cycling_status(self, interaction: discord.Interaction):
        """Check the current random theme cycling status"""
        
        # Check permissions
        if not await self.check_bot_manager_permissions(interaction):
            await interaction.response.send_message(
                "❌ You need Bot Manager permissions to use this command!", 
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Get the current setting
        is_enabled = await self.theme_manager.get_random_theme_cycling_setting(interaction.guild_id)
        
        embed = discord.Embed(
            title="🎲 Random Theme Cycling Status",
            color=0x00ff00 if is_enabled else 0xff0000
        )
        
        status = "Enabled" if is_enabled else "Disabled"
        embed.add_field(name="Current Status", value=f"**{status}**", inline=True)
        
        if is_enabled:
            # Get enabled themes count
            enabled_themes = await self.theme_manager.get_enabled_themes(interaction.guild_id)
            embed.add_field(name="Enabled Themes", value=f"{len(enabled_themes)} themes", inline=True)
            
            if enabled_themes:
                theme_names = [theme['name'] for theme in enabled_themes]
                embed.add_field(
                    name="Available Themes",
                    value="\n".join(f"• {name}" for name in theme_names[:10]),
                    inline=False
                )
                if len(theme_names) > 10:
                    embed.add_field(
                        name="",
                        value=f"... and {len(theme_names) - 10} more themes",
                        inline=False
                    )
        else:
            # Get the current active theme
            active_theme = await self.theme_manager.get_active_theme(interaction.guild_id)
            embed.add_field(name="Active Theme", value=f"**{active_theme['name']}**", inline=True)
        
        embed.set_footer(text="Use /random-theme-cycling to change this setting")
        
        await interaction.followup.send(embed=embed)