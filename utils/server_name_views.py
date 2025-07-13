"""
Discord Views and Modals for Server Name Management System
UI components for managing dynamic server name rotation
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
from typing import Dict, List, Optional
import logging
from utils.server_name_manager import ServerNameManager
from datetime import datetime
import json

logger = logging.getLogger(__name__)

class ServerNameListModal(discord.ui.Modal):
    """Modal for adding multiple server names"""
    
    def __init__(self, name_manager: ServerNameManager):
        super().__init__(title="🏷️ Add Server Names", timeout=300)
        self.name_manager = name_manager
        
        # Server names input
        self.names_input = discord.ui.TextInput(
            label="📝 Server Names (one per line)",
            placeholder="CARTEL • Elite Squadron\nCARTEL • Recruiting Now\nCARTEL • Star Citizen Org\nCARTEL • Gaming Community\nCARTEL • Active Members",
            style=discord.TextStyle.paragraph,
            max_length=1500,
            required=True
        )
        self.add_item(self.names_input)
        
        # Configuration options
        self.config_input = discord.ui.TextInput(
            label="⚙️ Configuration (interval:3, mode:sequential/random)",
            placeholder="interval:3, mode:sequential",
            max_length=100,
            required=False
        )
        self.add_item(self.config_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle server name list submission"""
        try:
            # Check if interaction is already responded to
            if not interaction.response.is_done():
                await interaction.response.defer()
            
            # Parse server names
            name_lines = [line.strip() for line in self.names_input.value.split('\n') if line.strip()]
            
            if not name_lines:
                await interaction.followup.send(
                    "❌ No server names provided! Please add at least one server name.",
                    ephemeral=True
                )
                return
            
            # Validate name length (Discord limit is 100 characters)
            invalid_names = [name for name in name_lines if len(name) > 100]
            if invalid_names:
                await interaction.followup.send(
                    f"❌ Server names too long (max 100 characters):\n" + 
                    "\n".join(f"• {name[:50]}..." for name in invalid_names[:3]),
                    ephemeral=True
                )
                return
            
            # Parse configuration
            config = self.parse_config(self.config_input.value)
            
            # Store original name if not already stored
            guild_config = self.name_manager.get_guild_config(interaction.guild_id)
            if not guild_config.get('backup_original_name'):
                self.name_manager.update_guild_config(
                    interaction.guild_id,
                    backup_original_name=interaction.guild.name
                )
            
            # Check if this is the first time adding names
            existing_names = self.name_manager.get_server_names(interaction.guild_id)
            is_first_setup = len(existing_names) == 0
            
            # Add names to database with detailed logging
            added_count = 0
            skipped_count = 0
            first_added_name = None
            
            logger.info(f"Adding {len(name_lines)} server names for guild {interaction.guild_id}")
            
            for name in name_lines:
                try:
                    result = self.name_manager.add_server_name(interaction.guild_id, name, interaction.user.id)
                    if result:
                        added_count += 1
                        if first_added_name is None:
                            first_added_name = name
                        logger.info(f"Added server name: {name}")
                    else:
                        skipped_count += 1
                        logger.warning(f"Skipped server name (duplicate): {name}")
                except Exception as e:
                    logger.error(f"Error adding server name '{name}': {e}")
                    skipped_count += 1
            
            # Update configuration
            if config:
                self.name_manager.update_guild_config(interaction.guild_id, **config)
            
            # Prepare response message
            response_msg = f"✅ **Server names configured successfully!**\n"
            response_msg += f"📝 Added: {added_count} names\n"
            response_msg += f"⚠️ Skipped: {skipped_count} names (duplicates)\n"
            response_msg += f"⏰ Rotation interval: {config.get('rotation_interval_hours', 3)} hours\n"
            response_msg += f"🔄 Rotation mode: {config.get('rotation_mode', 'sequential')}\n"
            
            # Add automatic name change notification
            if is_first_setup and first_added_name:
                response_msg += f"🎯 Original name backed up: `{interaction.guild.name}`\n"
                response_msg += f"✨ **Server name automatically changed to:** `{first_added_name}`\n\n"
                response_msg += f"Use `/server-names start` to begin automatic rotation!"
            else:
                response_msg += f"🎯 Original name backed up: `{interaction.guild.name}`\n\n"
                response_msg += f"Use `/server-names start` to begin automatic rotation!"
            
            await interaction.followup.send(response_msg, ephemeral=True)
            
        except discord.InteractionResponded:
            logger.error("Interaction already responded to during server name configuration")
            # Try to send a followup message
            try:
                await interaction.followup.send(
                    "⚠️ Configuration completed, but there was a response issue. Please check if names were added.",
                    ephemeral=True
                )
            except:
                pass  # If followup fails, just log the error
        except Exception as e:
            logger.error(f"Error configuring server names: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        f"❌ Error configuring server names: {str(e)}",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        f"❌ Error configuring server names: {str(e)}",
                        ephemeral=True
                    )
            except:
                logger.error(f"Failed to send error message for server name configuration: {e}")
    
    def parse_config(self, config_str: str) -> Dict:
        """Parse configuration string"""
        config = {}
        if not config_str:
            return config
        
        try:
            parts = [part.strip() for part in config_str.split(',')]
            for part in parts:
                if ':' in part:
                    key, value = part.split(':', 1)
                    key = key.strip().lower()
                    value = value.strip()
                    
                    if key == 'interval':
                        try:
                            hours = int(value)
                            if 1 <= hours <= 24:
                                config['rotation_interval_hours'] = hours
                        except ValueError:
                            pass
                    elif key == 'mode':
                        if value.lower() in ['sequential', 'random']:
                            config['rotation_mode'] = value.lower()
                            
        except Exception as e:
            logger.error(f"Error parsing config: {e}")
        
        return config

class ServerNameManagementView(discord.ui.View):
    """Main management view for server names"""
    
    def __init__(self, name_manager: ServerNameManager):
        super().__init__(timeout=300)
        self.name_manager = name_manager
    
    @discord.ui.button(label="📝 Add Names", style=discord.ButtonStyle.primary, emoji="📝")
    async def add_names(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Add server names to rotation list"""
        modal = ServerNameListModal(self.name_manager)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🔄 Start Rotation", style=discord.ButtonStyle.green, emoji="🔄")
    async def start_rotation(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start automatic name rotation"""
        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
            
            # Check if names are configured
            names = self.name_manager.get_guild_names(interaction.guild_id)
            if not names:
                await interaction.followup.send(
                    "❌ No server names configured! Add names first using the 'Add Names' button.",
                    ephemeral=True
                )
                return
            
            # Start rotation (this will enable it and change to first name)
            success = self.name_manager.start_rotation(interaction.guild_id)
            
            if success:
                await interaction.followup.send(
                    f"✅ **Server name rotation started!**\n"
                    f"📝 Names configured: {len(names)}\n"
                    f"⏰ Rotation interval: Every 3 hours\n"
                    f"🔄 Mode: Sequential\n"
                    f"🎯 Current name: `{interaction.guild.name}`\n\n"
                    f"**Configured names:**\n" + 
                    "\n".join(f"• {name}" for name in names[:5]) +
                    (f"\n... and {len(names) - 5} more" if len(names) > 5 else ""),
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    "❌ Failed to start rotation. Please try again.",
                    ephemeral=True
                )
                
        except discord.InteractionResponded:
            logger.error("Interaction already responded to during rotation start")
        except Exception as e:
            logger.error(f"Error starting rotation: {e}")
            try:
                await interaction.followup.send(
                    f"❌ Error starting rotation: {str(e)}",
                    ephemeral=True
                )
            except:
                pass
    
    @discord.ui.button(label="⏹️ Stop Rotation", style=discord.ButtonStyle.red, emoji="⏹️")
    async def stop_rotation(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Stop automatic name rotation"""
        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
            
            # Get current config
            config = self.name_manager.get_guild_config(interaction.guild_id)
            
            # Disable rotation
            success = self.name_manager.update_guild_config(
                interaction.guild_id,
                rotation_enabled=False
            )
            
            if success:
                # Optionally restore original name
                original_name = config.get('backup_original_name')
                if original_name and original_name != interaction.guild.name:
                    restore_success, restore_msg = await self.name_manager.manual_name_change(
                        interaction.guild_id, original_name, interaction.user.id
                    )
                    
                    if restore_success:
                        await interaction.followup.send(
                            f"⏹️ **Server name rotation stopped!**\n"
                            f"🏷️ Server name restored to: `{original_name}`\n"
                            f"📊 Rotation history preserved for statistics.",
                            ephemeral=True
                        )
                    else:
                        await interaction.followup.send(
                            f"⏹️ **Server name rotation stopped!**\n"
                            f"⚠️ Could not restore original name: {restore_msg}\n"
                            f"🏷️ Current name: `{interaction.guild.name}`",
                            ephemeral=True
                        )
                else:
                    await interaction.followup.send(
                        f"⏹️ **Server name rotation stopped!**\n"
                        f"🏷️ Current name: `{interaction.guild.name}`\n"
                        f"📊 Rotation history preserved for statistics.",
                        ephemeral=True
                    )
            else:
                await interaction.followup.send(
                    "❌ Failed to stop rotation. Please try again.",
                    ephemeral=True
                )
                
        except Exception as e:
            logger.error(f"Error stopping rotation: {e}")
            await interaction.followup.send(
                f"❌ Error stopping rotation: {str(e)}",
                ephemeral=True
            )
    
    @discord.ui.button(label="🔄 Rotate Now", style=discord.ButtonStyle.blurple, emoji="🔄")
    async def rotate_now(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Manually trigger name rotation"""
        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
            
            # Get current config
            config = self.name_manager.get_guild_config(interaction.guild_id)
            names = self.name_manager.get_guild_names(interaction.guild_id)
            
            if not names:
                await interaction.followup.send(
                    "❌ No server names configured! Add names first.",
                    ephemeral=True
                )
                return
            
            # Perform rotation
            await self.name_manager.rotate_guild_name(
                interaction.guild_id, 
                config.get('current_name_index', 0), 
                config.get('rotation_mode', 'sequential'),
                'manual'
            )
            
            # Get updated guild name
            updated_guild = self.name_manager.bot.get_guild(interaction.guild_id)
            new_name = updated_guild.name if updated_guild else interaction.guild.name
            
            await interaction.followup.send(
                f"🔄 **Server name rotated manually!**\n"
                f"🏷️ New name: `{new_name}`\n"
                f"👤 Triggered by: {interaction.user.mention}\n"
                f"📝 Available names: {len(names)}",
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error rotating name manually: {e}")
            await interaction.followup.send(
                f"❌ Error rotating name: {str(e)}",
                ephemeral=True
            )
    
    @discord.ui.button(label="📊 View Status", style=discord.ButtonStyle.secondary, emoji="📊")
    async def view_status(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View rotation status and statistics with fresh database read"""
        try:
            await interaction.response.defer()
            
            # Force fresh database read by repairing consistency first
            self.name_manager.repair_database_consistency(interaction.guild_id)
            
            # Force immediate refresh of all cached data
            await self.name_manager.force_refresh_all_data()
            
            # Get configuration with direct database query to bypass any caching
            config = {}
            try:
                if self.name_manager.guild_config_db:
                    import psycopg2
                    with psycopg2.connect(self.name_manager.guild_config_db.database_url) as conn:
                        with conn.cursor() as cursor:
                            cursor.execute('''
                                SELECT rotation_enabled, rotation_interval_hours, current_name_index,
                                       last_rotation, rotation_mode, backup_original_name
                                FROM server_name_config 
                                WHERE guild_id = %s
                            ''', (interaction.guild_id,))
                            
                            row = cursor.fetchone()
                            if row:
                                config = {
                                    'rotation_enabled': row[0],
                                    'rotation_interval_hours': row[1],
                                    'current_name_index': row[2],
                                    'last_rotation': row[3],
                                    'rotation_mode': row[4],
                                    'backup_original_name': row[5]
                                }
                            else:
                                config = {
                                    'rotation_enabled': False,
                                    'rotation_interval_hours': 3,
                                    'current_name_index': 0,
                                    'last_rotation': None,
                                    'rotation_mode': 'sequential',
                                    'backup_original_name': None
                                }
                logger.info(f"Direct database query returned config: {config}")
            except Exception as e:
                logger.error(f"Error getting fresh config: {e}")
                config = self.name_manager.get_guild_config(interaction.guild_id)
            names = self.name_manager.get_guild_names(interaction.guild_id)
            stats = self.name_manager.get_name_statistics(interaction.guild_id)
            history = self.name_manager.get_rotation_history(interaction.guild_id, 3)
            

            
            # Create status embed
            embed = discord.Embed(
                title="🏷️ Server Name Rotation Status",
                description=f"Current server name: **{interaction.guild.name}**",
                color=discord.Color.green() if config.get('rotation_enabled') else discord.Color.red(),
                timestamp=datetime.now()
            )
            
            # Rotation status
            status_emoji = "🟢" if config.get('rotation_enabled') else "🔴"
            status_text = "Active" if config.get('rotation_enabled') else "Disabled"
            
            embed.add_field(
                name="📊 Rotation Status",
                value=f"**Status:** {status_emoji} {status_text}\n"
                      f"**Interval:** {config.get('rotation_interval_hours', 'Not Set')} hours\n"
                      f"**Mode:** {config.get('rotation_mode', 'sequential').title()}\n"
                      f"**Last rotation:** {stats.get('last_rotation', 'Never')[:16] if stats.get('last_rotation') else 'Never'}",
                inline=True
            )
            
            # Names configuration
            embed.add_field(
                name="📝 Names Configuration",
                value=f"**Total names:** {len(names)}\n"
                      f"**Most used:** {stats.get('most_used_name', 'N/A')}\n"
                      f"**Usage count:** {stats.get('most_used_count', 0)}\n"
                      f"**Total rotations:** {stats.get('total_rotations', 0)}",
                inline=True
            )
            
            # Available names
            if names:
                name_list = "\n".join(f"• {name}" for name in names[:5])
                if len(names) > 5:
                    name_list += f"\n... and {len(names) - 5} more"
                
                embed.add_field(
                    name="🏷️ Available Names",
                    value=name_list,
                    inline=False
                )
            
            # Recent rotations
            if history:
                history_text = ""
                for event in history:
                    status_icon = "✅" if event['success'] else "❌"
                    history_text += f"{status_icon} `{event['old_name']}` → `{event['new_name']}`\n"
                
                embed.add_field(
                    name="📈 Recent Rotations",
                    value=history_text,
                    inline=False
                )
            
            # Backup info
            if config.get('backup_original_name'):
                embed.add_field(
                    name="💾 Backup",
                    value=f"Original name: `{config.get('backup_original_name')}`",
                    inline=True
                )
            
            embed.set_footer(
                text=f"Server ID: {interaction.guild_id}",
                icon_url=interaction.guild.icon.url if interaction.guild.icon else None
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error viewing status: {e}")
            await interaction.followup.send(
                f"❌ Error retrieving status: {str(e)}",
                ephemeral=True
            )
    
    @discord.ui.button(label="🗑️ Reset All Names", style=discord.ButtonStyle.red, emoji="🗑️")
    async def reset_all_names(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Reset all server names - complete clean slate"""
        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
            
            # Get current names count for confirmation
            names = self.name_manager.get_guild_names(interaction.guild_id)
            names_count = len(names)
            
            # Confirm reset with user
            if names_count > 0:
                # Create confirmation view
                confirm_view = ResetConfirmationView(self.name_manager)
                
                embed = discord.Embed(
                    title="⚠️ Reset All Server Names",
                    description=f"**Are you sure you want to reset all server names?**\n\n"
                                f"This action will:\n"
                                f"• Delete all {names_count} configured server names\n"
                                f"• Clear all rotation history\n"
                                f"• Stop automatic rotation\n"
                                f"• Reset all configuration to defaults\n\n"
                                f"**This action cannot be undone!**",
                    color=0xff0000
                )
                
                embed.add_field(
                    name="🏷️ Names to be deleted:",
                    value="\n".join(f"• {name}" for name in names[:10]) + 
                          (f"\n... and {names_count - 10} more" if names_count > 10 else ""),
                    inline=False
                )
                
                embed.set_footer(text="Click 'Confirm Reset' to proceed or 'Cancel' to keep current names")
                
                await interaction.followup.send(embed=embed, view=confirm_view, ephemeral=True)
            else:
                await interaction.followup.send(
                    "ℹ️ No server names configured to reset. The system is already in a clean state.",
                    ephemeral=True
                )
                
        except Exception as e:
            logger.error(f"Error preparing reset: {e}")
            await interaction.followup.send(
                f"❌ Error preparing reset: {str(e)}",
                ephemeral=True
            )

class ResetConfirmationView(discord.ui.View):
    """Confirmation view for resetting all server names"""
    
    def __init__(self, name_manager: ServerNameManager):
        super().__init__(timeout=60)  # 1 minute timeout for confirmation
        self.name_manager = name_manager
    
    @discord.ui.button(label="✅ Confirm Reset", style=discord.ButtonStyle.red, emoji="✅")
    async def confirm_reset(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm and execute the reset"""
        try:
            await interaction.response.defer()
            
            # Get names count before reset
            names = self.name_manager.get_guild_names(interaction.guild_id)
            names_count = len(names)
            
            # Perform the reset
            success = self.name_manager.reset_all_server_names(interaction.guild_id)
            
            if success:
                # Disable all buttons
                for item in self.children:
                    item.disabled = True
                
                embed = discord.Embed(
                    title="✅ Reset Complete",
                    description=f"**All server names have been reset successfully!**\n\n"
                                f"• Deleted {names_count} server names\n"
                                f"• Cleared all rotation history\n"
                                f"• Stopped automatic rotation\n"
                                f"• Reset configuration to defaults\n\n"
                                f"The system is now in a clean state. You can add new names using the server-names command.",
                    color=0x00ff00
                )
                
                embed.set_footer(text="Reset completed successfully")
                
                await interaction.edit_original_response(embed=embed, view=self)
            else:
                await interaction.followup.send(
                    "❌ **Reset failed!** Please try again or contact support if the problem persists.",
                    ephemeral=True
                )
                
        except Exception as e:
            logger.error(f"Error confirming reset: {e}")
            await interaction.followup.send(
                f"❌ Error during reset: {str(e)}",
                ephemeral=True
            )
    
    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.grey, emoji="❌")
    async def cancel_reset(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Cancel the reset operation"""
        try:
            # Disable all buttons
            for item in self.children:
                item.disabled = True
            
            embed = discord.Embed(
                title="❌ Reset Cancelled",
                description="**The reset operation has been cancelled.**\n\n"
                            "Your server names and configuration remain unchanged.",
                color=0x808080
            )
            
            embed.set_footer(text="Reset cancelled by user")
            
            await interaction.response.edit_message(embed=embed, view=self)
            
        except Exception as e:
            logger.error(f"Error cancelling reset: {e}")
            await interaction.response.send_message(
                f"❌ Error cancelling reset: {str(e)}",
                ephemeral=True
            )

class SingleNameChangeModal(discord.ui.Modal):
    """Modal for single name change"""
    
    def __init__(self, name_manager: ServerNameManager):
        super().__init__(title="🏷️ Change Server Name", timeout=300)
        self.name_manager = name_manager
        
        # Single name input
        self.name_input = discord.ui.TextInput(
            label="🏷️ New Server Name",
            placeholder="Enter the new server name (max 100 characters)",
            max_length=100,
            required=True
        )
        self.add_item(self.name_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle single name change"""
        try:
            await interaction.response.defer()
            
            new_name = self.name_input.value.strip()
            
            if len(new_name) > 100:
                await interaction.followup.send(
                    "❌ Server name too long! Maximum 100 characters allowed.",
                    ephemeral=True
                )
                return
            
            # Change server name
            success, message = await self.name_manager.manual_name_change(
                interaction.guild_id, new_name, interaction.user.id
            )
            
            if success:
                await interaction.followup.send(
                    f"✅ **Server name changed successfully!**\n"
                    f"🏷️ New name: `{new_name}`\n"
                    f"👤 Changed by: {interaction.user.mention}",
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    f"❌ **Failed to change server name**\n"
                    f"📝 Reason: {message}",
                    ephemeral=True
                )
                
        except Exception as e:
            logger.error(f"Error changing server name: {e}")
            await interaction.followup.send(
                f"❌ Error changing server name: {str(e)}",
                ephemeral=True
            )