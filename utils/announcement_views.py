"""
Discord Views and Modals for Advanced Announcement System
Beautiful UI components for creating and managing announcements
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
from typing import Dict, List, Optional
import logging
from utils.announcement_system import AnnouncementSystem
from datetime import datetime
import json

logger = logging.getLogger(__name__)

class AnnouncementModal(discord.ui.Modal):
    """Modal for creating announcements"""
    
    def __init__(self, announcement_system: AnnouncementSystem, announcement_type: str = "general", guild_id: int = None):
        super().__init__(title="✨ Create Beautiful Announcement", timeout=300)
        self.announcement_system = announcement_system
        self.announcement_type = announcement_type
        
        # Get guild configuration for defaults
        guild_config = {}
        if guild_id:
            guild_config = self.announcement_system.get_guild_config(guild_id)
        
        # Title input (for image only)
        self.title_input = discord.ui.TextInput(
            label="📢 Image Title",
            placeholder="Title that will appear on the announcement image...",
            max_length=100,
            required=True
        )
        self.add_item(self.title_input)
        
        # Content input (for image only)
        self.content_input = discord.ui.TextInput(
            label="📝 Image Content",
            placeholder="Content that will appear on the announcement image...",
            style=discord.TextStyle.paragraph,
            max_length=1500,
            required=True
        )
        self.add_item(self.content_input)
        
        # Custom image URL (optional) - show configured default if available
        custom_bg_url = guild_config.get('custom_background_url')
        if custom_bg_url and len(custom_bg_url) > 90:
            custom_bg_placeholder = "Current: (custom URL configured)"
        elif custom_bg_url:
            custom_bg_placeholder = f"Current: {custom_bg_url}"
        else:
            custom_bg_placeholder = "https://example.com/your-background.jpg"
        
        self.image_url_input = discord.ui.TextInput(
            label="🖼️ Custom Background URL (Optional)",
            placeholder=custom_bg_placeholder,
            max_length=500,
            required=False
        )
        self.add_item(self.image_url_input)
        
        # Additional options including font URL - show configured defaults
        default_style = guild_config.get('background_style', 'space')
        default_color = guild_config.get('announcement_color', '#7289DA')
        default_ping = 'yes' if guild_config.get('ping_everyone', False) else 'no'
        default_font = guild_config.get('custom_font_url', '')
        
        # Keep placeholder under 100 characters
        options_placeholder = f"ping:{default_ping}, color:{default_color}, style:{default_style}"
        if default_font and len(options_placeholder) < 80:
            options_placeholder += ", font:URL"
        
        self.options_input = discord.ui.TextInput(
            label="⚙️ Options (ping, color, style, font)",
            placeholder=options_placeholder,
            max_length=300,
            required=False
        )
        self.add_item(self.options_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle announcement creation"""
        try:
            await interaction.response.defer()
            
            # Parse options
            options = self.parse_options(self.options_input.value)
            
            # Get guild configuration
            guild_config = self.announcement_system.get_guild_config(interaction.guild_id)
            
            # Determine announcement channel
            channel_id = guild_config.get('announcement_channel_id')
            if not channel_id:
                await interaction.followup.send(
                    "❌ No announcement channel configured! Use `/announcement-config` to set up a channel first.",
                    ephemeral=True
                )
                return
            
            channel = interaction.guild.get_channel(channel_id)
            if not channel:
                await interaction.followup.send(
                    "❌ Announcement channel not found! Please reconfigure the channel.",
                    ephemeral=True
                )
                return
            
            # Create simple announcement embed (image only)
            embed = await self.create_announcement_embed(
                title=None,  # No title in embed
                content=None,  # No content in embed
                author=interaction.user,
                options=options,
                guild_config=guild_config
            )
            
            # Create announcement image
            background_url = self.image_url_input.value or guild_config.get('custom_background_url')
            background_style = options.get('style', guild_config.get('background_style', 'space'))
            
            announcement_image = await self.announcement_system.create_announcement_image(
                title=self.title_input.value,
                content=self.content_input.value,
                background_style=background_style,
                custom_bg_url=background_url,
                color=options.get('color', guild_config.get('announcement_color', '#7289DA')),
                font_url=options.get('font', guild_config.get('custom_font_url'))
            )
            
            # Send announcement without buttons
            files = []
            if announcement_image:
                files.append(discord.File(announcement_image, filename="announcement.png"))
                embed.set_image(url="attachment://announcement.png")
            
            # Send with or without ping
            content = None
            should_ping = options.get('ping', guild_config.get('ping_everyone', False))
            if should_ping:
                content = "@everyone"
            
            message = await channel.send(
                content=content,
                embed=embed,
                files=files
            )
            
            # Auto reactions removed - clean announcement display
            
            # Save to history
            self.announcement_system.save_announcement(
                guild_id=interaction.guild_id,
                channel_id=channel.id,
                message_id=message.id,
                announcement_type=self.announcement_type,
                title=self.title_input.value,
                content=self.content_input.value,
                author_id=interaction.user.id,
                author_name=interaction.user.display_name,
                ping_everyone=should_ping,
                background_style=background_style,
                image_url=background_url
            )
            
            await interaction.followup.send(
                f"✅ **Announcement sent successfully!**\n"
                f"📍 Channel: {channel.mention}\n"
                f"📊 Message ID: `{message.id}`\n"
                f"🎨 Style: `{background_style}`\n"
                f"{'📢 @everyone pinged' if should_ping else '🔇 No ping sent'}",
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error creating announcement: {e}")
            await interaction.followup.send(
                f"❌ Error creating announcement: {str(e)}\n"
                f"Please check your permissions and try again.",
                ephemeral=True
            )
    
    def parse_options(self, options_str: str) -> Dict:
        """Parse options string into dictionary"""
        options = {}
        if not options_str:
            return options
        
        try:
            parts = [part.strip() for part in options_str.split(',')]
            for part in parts:
                if ':' in part:
                    key, value = part.split(':', 1)
                    key = key.strip().lower()
                    value = value.strip()
                    
                    if key == 'ping':
                        options['ping'] = value.lower() in ['yes', 'true', '1']
                    elif key == 'color':
                        options['color'] = value
                    elif key == 'style':
                        options['style'] = value
                    elif key == 'font':
                        options['font'] = value
                        
        except Exception as e:
            logger.error(f"Error parsing options: {e}")
        
        return options
    
    async def create_announcement_embed(self, title: str, content: str, author: discord.Member, 
                                      options: Dict, guild_config: Dict) -> discord.Embed:
        """Create beautiful announcement embed"""
        try:
            # Parse color
            color_str = options.get('color', guild_config.get('announcement_color', '#7289DA'))
            try:
                if color_str.startswith('#'):
                    color = discord.Color(int(color_str[1:], 16))
                else:
                    color = discord.Color.blue()
            except:
                color = discord.Color.blue()
            
            # Create minimal embed (image only)
            embed = discord.Embed(
                color=color,
                timestamp=datetime.now()
            )
            
            # Only add title and description if provided
            if title:
                embed.title = f"📢 {title}"
            if content:
                embed.description = content
            
            # Add author info
            try:
                # Try new discord.py version first
                avatar_url = author.display_avatar.url
            except AttributeError:
                # Fallback for older discord.py versions
                avatar_url = author.avatar_url if author.avatar else author.default_avatar_url
            
            embed.set_author(
                name=f"{author.display_name} • {author.guild.name}",
                icon_url=avatar_url
            )
            
            # Add recruitment status if enabled
            recruitment_status = self.announcement_system.get_recruitment_status(author.guild.id)
            if recruitment_status.get('is_recruiting', False):
                embed.add_field(
                    name="🎯 Recruitment Status",
                    value=f"**{recruitment_status.get('recruitment_title', 'We are recruiting!')}**\n"
                          f"{recruitment_status.get('recruitment_description', 'Join our community!')}",
                    inline=False
                )
            
            # Add footer
            try:
                # Try new discord.py version first
                guild_icon_url = author.guild.icon.url if author.guild.icon else None
            except AttributeError:
                # Fallback for older discord.py versions
                guild_icon_url = author.guild.icon_url if author.guild.icon else None
            
            embed.set_footer(
                text=f"📅 {datetime.now().strftime('%B %d, %Y')} • 🎨 {options.get('style', 'space')} theme",
                icon_url=guild_icon_url
            )
            
            return embed
            
        except Exception as e:
            logger.error(f"Error creating embed: {e}")
            embed = discord.Embed(
                color=discord.Color.blue(),
                timestamp=datetime.now()
            )
            if content:
                embed.description = content
            return embed

class AnnouncementView(discord.ui.View):
    """Interactive buttons for announcements"""
    
    def __init__(self, announcement_system: AnnouncementSystem, guild_id: int, announcement_type: str):
        super().__init__(timeout=None)
        self.announcement_system = announcement_system
        self.guild_id = guild_id
        self.announcement_type = announcement_type
    
    @discord.ui.button(label="👍 Like", style=discord.ButtonStyle.green)
    async def like_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle like button"""
        try:
            await interaction.response.send_message(
                "👍 Thanks for your support!",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error handling like button: {e}")
    
    @discord.ui.button(label="💬 Discuss", style=discord.ButtonStyle.blurple)
    async def discuss_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle discuss button"""
        try:
            await interaction.response.send_message(
                "💬 Use this channel or create a thread to discuss this announcement!",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error handling discuss button: {e}")
    
    @discord.ui.button(label="🔄 Share", style=discord.ButtonStyle.grey)
    async def share_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle share button"""
        try:
            message_link = f"https://discord.com/channels/{interaction.guild_id}/{interaction.channel_id}/{interaction.message.id}"
            await interaction.response.send_message(
                f"🔄 **Share this announcement:**\n{message_link}",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error handling share button: {e}")
    
    @discord.ui.button(label="📊 Info", style=discord.ButtonStyle.secondary)
    async def info_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle info button"""
        try:
            recruitment_status = self.announcement_system.get_recruitment_status(self.guild_id)
            
            embed = discord.Embed(
                title="📊 Server Information",
                color=discord.Color.blue(),
                timestamp=datetime.now()
            )
            
            # Server stats
            embed.add_field(
                name="🏢 Server Stats",
                value=f"**Members:** {interaction.guild.member_count}\n"
                      f"**Created:** {interaction.guild.created_at.strftime('%B %d, %Y')}\n"
                      f"**Boost Level:** {interaction.guild.premium_tier}",
                inline=True
            )
            
            # Recruitment info
            if recruitment_status.get('is_recruiting', False):
                embed.add_field(
                    name="🎯 Recruitment",
                    value=f"**Status:** 🟢 Active\n"
                          f"**Title:** {recruitment_status.get('recruitment_title', 'Join Us!')}\n"
                          f"**Requirements:** {recruitment_status.get('recruitment_requirements', 'None specified')}",
                    inline=True
                )
            else:
                embed.add_field(
                    name="🎯 Recruitment",
                    value="**Status:** 🔴 Closed\n**Info:** Not currently recruiting",
                    inline=True
                )
            
            embed.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else None)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error handling info button: {e}")
            await interaction.response.send_message(
                "❌ Error retrieving server information.",
                ephemeral=True
            )

class AnnouncementConfigModal(discord.ui.Modal):
    """Modal for configuring announcement settings"""
    
    def __init__(self, announcement_system: AnnouncementSystem, guild_id: int = None):
        super().__init__(title="⚙️ Announcement Configuration", timeout=300)
        self.announcement_system = announcement_system
        
        # Get current configuration for placeholders
        current_config = {}
        if guild_id:
            current_config = self.announcement_system.get_guild_config(guild_id)
        
        # Channel selection (will be handled separately)
        self.channel_input = discord.ui.TextInput(
            label="📢 Announcement Channel ID",
            placeholder=f"Current: {current_config.get('announcement_channel_id', 'Use current channel')}",
            max_length=20,
            required=False
        )
        self.add_item(self.channel_input)
        
        # Background style
        current_style = current_config.get('background_style', 'space')
        self.style_input = discord.ui.TextInput(
            label="🎨 Background Style",
            placeholder=f"Current: {current_style} (options: space, galaxy, nebula, stars, cosmic)",
            max_length=20,
            required=False
        )
        self.add_item(self.style_input)
        
        # Color
        current_color = current_config.get('announcement_color', '#7289DA')
        self.color_input = discord.ui.TextInput(
            label="🎨 Embed Color (hex)",
            placeholder=f"Current: {current_color}",
            max_length=7,
            required=False
        )
        self.add_item(self.color_input)
        
        # Custom background URL
        current_bg_url = current_config.get('custom_background_url', '')
        bg_placeholder = f"Current: {current_bg_url[:50]}..." if current_bg_url else "https://example.com/background.jpg"
        self.bg_url_input = discord.ui.TextInput(
            label="🖼️ Custom Background URL",
            placeholder=bg_placeholder,
            max_length=500,
            required=False
        )
        self.add_item(self.bg_url_input)
        
        # Custom font URL  
        current_font_url = current_config.get('custom_font_url', '')
        font_placeholder = f"Current: {current_font_url[:50]}..." if current_font_url else "https://fonts.googleapis.com/css2?family=Roboto"
        self.font_url_input = discord.ui.TextInput(
            label="🔤 Custom Font URL",
            placeholder=font_placeholder,
            max_length=500,
            required=False
        )
        self.add_item(self.font_url_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle configuration update"""
        try:
            logger.info(f"Configuration modal submitted by {interaction.user.name} in guild {interaction.guild.name}")
            
            # Check if interaction is already responded to
            if interaction.response.is_done():
                logger.warning("Interaction already responded to, skipping defer")
                return
            
            await interaction.response.defer()
            
            # Parse channel ID
            channel_id = None
            if self.channel_input.value.strip():
                try:
                    channel_id = int(self.channel_input.value.strip())
                    logger.info(f"Using provided channel ID: {channel_id}")
                except ValueError:
                    logger.error(f"Invalid channel ID provided: {self.channel_input.value}")
                    await interaction.followup.send(
                        "❌ Invalid channel ID! Please provide a valid channel ID.",
                        ephemeral=True
                    )
                    return
            else:
                channel_id = interaction.channel_id
                logger.info(f"Using current channel ID: {channel_id}")
            
            # Validate channel
            channel = interaction.guild.get_channel(channel_id)
            if not channel:
                logger.error(f"Channel {channel_id} not found in guild {interaction.guild.name}")
                await interaction.followup.send(
                    "❌ Channel not found! Please check the channel ID.",
                    ephemeral=True
                )
                return
            
            # Update configuration
            config_updates = {
                'announcement_channel_id': channel_id
            }
            
            # Add color if provided
            if self.color_input.value.strip():
                color_value = self.color_input.value.strip()
                if not color_value.startswith('#'):
                    color_value = '#' + color_value
                # Validate hex color format
                if len(color_value) == 7 and all(c in '0123456789ABCDEFabcdef' for c in color_value[1:]):
                    config_updates['announcement_color'] = color_value
                    logger.info(f"Setting announcement color to: {color_value}")
                else:
                    logger.warning(f"Invalid color format: {color_value}")
            
            # Add background style if provided
            if self.style_input.value.strip():
                style_value = self.style_input.value.strip().lower()
                if style_value in ['space', 'galaxy', 'nebula', 'stars', 'cosmic']:
                    config_updates['background_style'] = style_value
                    logger.info(f"Setting background style to: {style_value}")
            
            # Add custom background URL if provided
            if self.bg_url_input.value.strip():
                bg_url = self.bg_url_input.value.strip()
                if bg_url.startswith('http'):
                    config_updates['custom_background_url'] = bg_url
                    logger.info(f"Setting custom background URL: {bg_url}")
            
            # Add custom font URL if provided
            if self.font_url_input.value.strip():
                font_url = self.font_url_input.value.strip()
                if font_url.startswith('http'):
                    config_updates['custom_font_url'] = font_url
                    logger.info(f"Setting custom font URL: {font_url}")

            
            logger.info(f"Updating guild config with: {config_updates}")
            success = self.announcement_system.update_guild_config(
                interaction.guild_id,
                **config_updates
            )
            
            if success:
                logger.info("Configuration update successful")
                await interaction.followup.send(
                    f"✅ **Announcement configuration updated!**\n"
                    f"📍 Channel: {channel.mention}\n"
                    f"🎨 Style: `{config_updates.get('background_style', 'unchanged')}`\n"
                    f"🎨 Color: `{config_updates.get('announcement_color', 'unchanged')}`\n"
                    f"🖼️ Custom Background: {'Set' if config_updates.get('custom_background_url') else 'Not set'}\n"
                    f"🔤 Custom Font: {'Set' if config_updates.get('custom_font_url') else 'Not set'}",
                    ephemeral=True
                )
            else:
                logger.error("Configuration update failed")
                await interaction.followup.send(
                    "❌ Failed to update configuration. Please try again.",
                    ephemeral=True
                )
                
        except discord.InteractionResponded:
            logger.warning("Interaction already responded to, cannot send followup")
        except discord.HTTPException as e:
            logger.error(f"Discord HTTP error in config modal: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        f"❌ Discord error: {str(e)}",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        f"❌ Discord error: {str(e)}",
                        ephemeral=True
                    )
            except Exception:
                logger.error("Failed to send error message")
        except Exception as e:
            logger.error(f"Error updating announcement config: {e}")
            import traceback
            traceback.print_exc()
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        f"❌ Error updating configuration: {str(e)}",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        f"❌ Error updating configuration: {str(e)}",
                        ephemeral=True
                    )
            except Exception:
                logger.error("Failed to send error message")

class RecruitmentStatusModal(discord.ui.Modal):
    """Modal for managing recruitment status"""
    
    def __init__(self, announcement_system: AnnouncementSystem):
        super().__init__(title="🎯 Recruitment Status Management", timeout=300)
        self.announcement_system = announcement_system
        
        # Status toggle
        self.status_input = discord.ui.TextInput(
            label="🎯 Recruitment Status (open/closed)",
            placeholder="open or closed",
            max_length=10,
            required=True
        )
        self.add_item(self.status_input)
        
        # Title
        self.title_input = discord.ui.TextInput(
            label="📢 Recruitment Title",
            placeholder="Join Our Community!",
            max_length=100,
            required=False
        )
        self.add_item(self.title_input)
        
        # Description
        self.description_input = discord.ui.TextInput(
            label="📝 Recruitment Description",
            placeholder="We are looking for active members...",
            style=discord.TextStyle.paragraph,
            max_length=500,
            required=False
        )
        self.add_item(self.description_input)
        
        # Requirements
        self.requirements_input = discord.ui.TextInput(
            label="📋 Requirements (Optional)",
            placeholder="Must be active, 18+, have mic, etc.",
            style=discord.TextStyle.paragraph,
            max_length=300,
            required=False
        )
        self.add_item(self.requirements_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle recruitment status update"""
        try:
            await interaction.response.defer()
            
            # Parse status
            is_recruiting = self.status_input.value.lower() in ['open', 'true', 'yes', '1']
            
            # Update recruitment status
            updates = {
                'is_recruiting': is_recruiting,
                'updated_by': interaction.user.id
            }
            
            if self.title_input.value:
                updates['recruitment_title'] = self.title_input.value
            
            if self.description_input.value:
                updates['recruitment_description'] = self.description_input.value
            
            if self.requirements_input.value:
                updates['recruitment_requirements'] = self.requirements_input.value
            
            success = self.announcement_system.update_recruitment_status(
                interaction.guild_id,
                **updates
            )
            
            if success:
                status_emoji = "🟢" if is_recruiting else "🔴"
                status_text = "Open" if is_recruiting else "Closed"
                
                await interaction.followup.send(
                    f"✅ **Recruitment status updated!**\n"
                    f"🎯 Status: {status_emoji} {status_text}\n"
                    f"📢 Title: {updates.get('recruitment_title', 'Not changed')}\n"
                    f"📝 Description: {updates.get('recruitment_description', 'Not changed')}\n"
                    f"📋 Requirements: {updates.get('recruitment_requirements', 'Not set')}",
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    "❌ Failed to update recruitment status. Please try again.",
                    ephemeral=True
                )
                
        except Exception as e:
            logger.error(f"Error updating recruitment status: {e}")
            await interaction.followup.send(
                f"❌ Error updating recruitment status: {str(e)}",
                ephemeral=True
            )

class AnnouncementManagementView(discord.ui.View):
    """Main management view for announcements"""
    
    def __init__(self, announcement_system: AnnouncementSystem):
        super().__init__(timeout=300)
        self.announcement_system = announcement_system
    
    @discord.ui.button(label="📢 Create Announcement", style=discord.ButtonStyle.primary, emoji="📢")
    async def create_announcement(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Create new announcement"""
        modal = AnnouncementModal(self.announcement_system, "general", interaction.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🎯 Create Recruitment Post", style=discord.ButtonStyle.green, emoji="🎯")
    async def create_recruitment(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Create recruitment announcement"""
        modal = AnnouncementModal(self.announcement_system, "recruitment", interaction.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="⚙️ Configure Settings", style=discord.ButtonStyle.secondary, emoji="⚙️")
    async def configure_settings(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Configure announcement settings"""
        modal = AnnouncementConfigModal(self.announcement_system, interaction.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🎯 Recruitment Status", style=discord.ButtonStyle.blurple, emoji="🎯")
    async def recruitment_status(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Manage recruitment status"""
        modal = RecruitmentStatusModal(self.announcement_system)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="📊 View History", style=discord.ButtonStyle.grey, emoji="📊")
    async def view_history(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View announcement history"""
        try:
            await interaction.response.defer()
            
            history = self.announcement_system.get_announcement_history(interaction.guild_id, 5)
            
            if not history:
                await interaction.followup.send(
                    "📊 No announcement history found.",
                    ephemeral=True
                )
                return
            
            embed = discord.Embed(
                title="📊 Recent Announcements",
                description="Here are your recent announcements:",
                color=discord.Color.blue(),
                timestamp=datetime.now()
            )
            
            for i, announcement in enumerate(history, 1):
                embed.add_field(
                    name=f"{i}. {announcement['title'][:50]}{'...' if len(announcement['title']) > 50 else ''}",
                    value=f"**By:** {announcement['author_name']}\n"
                          f"**Date:** {announcement['timestamp'][:10]}\n"
                          f"**Type:** {announcement['announcement_type']}\n"
                          f"**Ping:** {'Yes' if announcement['ping_everyone'] else 'No'}",
                    inline=False
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error viewing history: {e}")
            await interaction.followup.send(
                f"❌ Error retrieving history: {str(e)}",
                ephemeral=True
            )