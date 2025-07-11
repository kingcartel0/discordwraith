#!/usr/bin/env python3
"""
Discord UI Views for Minecraft Realm Management System
"""

import discord
from discord.ext import commands
from discord import app_commands
import logging
from typing import Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

class MinecraftUsernameModal(discord.ui.Modal):
    def __init__(self, realm_system, action_type: str = "invite"):
        self.realm_system = realm_system
        self.action_type = action_type
        
        title = "Join Minecraft Realm" if action_type == "invite" else "Leave Minecraft Realm"
        super().__init__(title=title, timeout=300)

        if action_type == "invite":
            self.minecraft_username = discord.ui.TextInput(
                label="Minecraft Username",
                placeholder="Enter your Minecraft username (3-16 characters)",
                min_length=3,
                max_length=16,
                required=True
            )
            self.add_item(self.minecraft_username)
            
            self.invitation_code = discord.ui.TextInput(
                label="Invitation Code (Optional)",
                placeholder="Enter invitation code for instant approval",
                min_length=0,
                max_length=20,
                required=False
            )
            self.add_item(self.invitation_code)
        
        if action_type == "remove":
            self.removal_reason = discord.ui.TextInput(
                label="Reason for Leaving (Optional)",
                placeholder="Why are you leaving the realm?",
                style=discord.TextStyle.paragraph,
                max_length=200,
                required=False
            )
            self.add_item(self.removal_reason)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        guild_id = interaction.guild_id
        user_id = interaction.user.id
        
        try:
            if self.action_type == "invite":
                username = self.minecraft_username.value.strip()
                invitation_code = self.invitation_code.value.strip() if hasattr(self, 'invitation_code') and self.invitation_code.value else None
                success, message = self.realm_system.request_realm_invite(
                    guild_id, user_id, username, invitation_code
                )
                
                if success:
                    embed = discord.Embed(
                        title="🎮 Realm Invitation Requested",
                        description=message,
                        color=0x00ff00
                    )
                    embed.add_field(
                        name="What's Next?",
                        value="• Your request has been sent to the realm administrators\n"
                              "• You'll be notified when your invitation is processed\n"
                              "• Check your status with `/minecraft-realm status`",
                        inline=False
                    )
                    embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
                    embed.set_footer(text="Minecraft Realm System")
                else:
                    embed = discord.Embed(
                        title="❌ Invitation Request Failed",
                        description=message,
                        color=0xff0000
                    )
                    
            elif self.action_type == "remove":
                reason = self.removal_reason.value.strip() if hasattr(self, 'removal_reason') else "User requested removal"
                if not reason:
                    reason = "User requested removal"
                    
                success, message = self.realm_system.request_realm_removal(
                    guild_id, user_id, reason
                )
                
                if success:
                    embed = discord.Embed(
                        title="🏃 Realm Removal Requested",
                        description=message,
                        color=0xff9900
                    )
                    embed.add_field(
                        name="What's Next?",
                        value="• Your removal request has been sent to administrators\n"
                              "• You'll be removed from the realm once processed\n"
                              "• You can request to rejoin later if desired",
                        inline=False
                    )
                    embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
                    embed.set_footer(text="Minecraft Realm System")
                else:
                    embed = discord.Embed(
                        title="❌ Removal Request Failed",
                        description=message,
                        color=0xff0000
                    )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in minecraft username modal: {e}")
            embed = discord.Embed(
                title="❌ Error",
                description="An error occurred while processing your request. Please try again.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class RealmInviteView(discord.ui.View):
    def __init__(self, realm_system):
        super().__init__(timeout=None)
        self.realm_system = realm_system

    @discord.ui.button(
        label="Join Realm",
        style=discord.ButtonStyle.success,
        emoji="🎮",
        custom_id="minecraft_join_realm"
    )
    async def join_realm(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = MinecraftUsernameModal(self.realm_system, "invite")
        await interaction.response.send_modal(modal)

    @discord.ui.button(
        label="Leave Realm", 
        style=discord.ButtonStyle.danger,
        emoji="🏃",
        custom_id="minecraft_leave_realm"
    )
    async def leave_realm(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Check if user is actually in the realm
        user_status = self.realm_system.get_user_realm_status(interaction.guild_id, interaction.user.id)
        
        if user_status not in ['approved', 'active']:
            embed = discord.Embed(
                title="❌ Not a Realm Member",
                description="You are not currently a member of this realm.",
                color=0xff0000
            )
            embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        modal = MinecraftUsernameModal(self.realm_system, "remove")
        await interaction.response.send_modal(modal)

    @discord.ui.button(
        label="Check Status",
        style=discord.ButtonStyle.secondary,
        emoji="📋",
        custom_id="minecraft_check_status"
    )
    async def check_status(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        user_status = self.realm_system.get_user_realm_status(interaction.guild_id, interaction.user.id)
        
        embed = discord.Embed(
            title="📋 Your Realm Status",
            color=0x3498db
        )
        embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
        
        if not user_status:
            embed.description = "You are not currently associated with this realm."
            embed.add_field(
                name="Available Actions",
                value="• Click **Join Realm** to request an invitation\n"
                      "• Ensure you have a valid Minecraft username",
                inline=False
            )
        elif user_status == 'pending':
            embed.description = "⏳ Your invitation request is pending approval."
            embed.color = 0xff9900
        elif user_status in ['approved', 'active']:
            embed.description = "✅ You are a member of this realm!"
            embed.color = 0x00ff00
            embed.add_field(
                name="Available Actions",
                value="• Click **Leave Realm** if you want to be removed\n"
                      "• Contact administrators if you need the realm code",
                inline=False
            )
        elif user_status == 'removed':
            embed.description = "❌ You were previously removed from this realm."
            embed.color = 0xff0000
            embed.add_field(
                name="Available Actions",
                value="• Click **Join Realm** to request a new invitation\n"
                      "• Contact administrators if you have questions",
                inline=False
            )
        
        embed.set_footer(text="Minecraft Realm System")
        await interaction.followup.send(embed=embed, ephemeral=True)

class RealmApprovalView(discord.ui.View):
    def __init__(self, realm_system, invitation_id, guild_id):
        super().__init__(timeout=300)
        self.realm_system = realm_system
        self.invitation_id = invitation_id
        self.guild_id = guild_id

    @discord.ui.button(
        label="Approve",
        style=discord.ButtonStyle.success,
        emoji="✅"
    )
    async def approve_invitation(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        success, message = self.realm_system.approve_invitation(
            self.guild_id, self.invitation_id, interaction.user.id
        )
        
        if success:
            # Get invitation details for API integration
            invitation_details = self.realm_system.get_invitation_details(self.invitation_id)
            minecraft_username = invitation_details.get('minecraft_username', 'unknown')
            discord_user_id = invitation_details.get('discord_user_id')
            
            # Check for API integration and attempt auto-invite
            config = self.realm_system.get_realm_config(self.guild_id)
            api_success = False
            api_message = ""
            
            logger.info(f"Approval process - Guild: {self.guild_id}, User: {minecraft_username}")
            logger.info(f"Config available: {bool(config)}")
            
            if config:
                logger.info(f"API Token configured: {bool(config.get('api_token'))}")
                logger.info(f"Auto-invite enabled: {bool(config.get('auto_invite'))}")
                
                if config.get('auto_invite') and config.get('invitation_method') == 'api_integration':
                    try:
                        # Import and use the fixed auto-invite system
                        from utils.minecraft_realm_system_fixed import MinecraftRealmSystemFixed
                        fixed_realm_system = MinecraftRealmSystemFixed()
                        
                        api_success, api_message = await fixed_realm_system.auto_invite_player(
                            self.guild_id, minecraft_username, discord_user_id
                        )
                        logger.info(f"Auto-invite result: success={api_success}, message={api_message}")
                    except Exception as e:
                        api_message = f"API error: {str(e)}"
                        api_success = False
                        logger.error(f"Auto invite error: {e}")
                else:
                    api_message = "API integration not fully configured"
                    api_success = False
            else:
                api_message = "No realm configuration found"
            
            # Build response message
            response_message = message
            if config and config.get('auto_invite') and config.get('invitation_method') == 'api_integration':
                if api_success:
                    response_message += "\n\n🤖 **Automatic Invitation:** ✅ Player automatically invited to realm via API"
                else:
                    response_message += f"\n\n🤖 **Automatic Invitation:** ❌ {api_message}\nPlease manually invite the player to the realm."
        
        color = 0x00ff00 if success else 0xff0000
        title = "✅ Approved" if success else "❌ Error"
        
        embed = discord.Embed(
            title=title,
            description=response_message if success else message,
            color=color
        )
        embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
        
        # Disable buttons after action
        for item in self.children:
            item.disabled = True
        
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=self)

    @discord.ui.button(
        label="Reject",
        style=discord.ButtonStyle.danger,
        emoji="❌"
    )
    async def reject_invitation(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        success, message = self.realm_system.reject_invitation(
            self.guild_id, self.invitation_id, interaction.user.id, "Rejected by administrator"
        )
        
        color = 0xff9900 if success else 0xff0000
        title = "❌ Rejected" if success else "❌ Error"
        
        embed = discord.Embed(
            title=title,
            description=message,
            color=color
        )
        embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
        
        # Disable buttons after action
        for item in self.children:
            item.disabled = True
        
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=self)

class RealmAdminView(discord.ui.View):
    def __init__(self, realm_system):
        super().__init__(timeout=300)
        self.realm_system = realm_system

    @discord.ui.button(
        label="Pending Requests",
        style=discord.ButtonStyle.primary,
        emoji="📋"
    )
    async def view_pending(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        pending = self.realm_system.get_pending_invitations(interaction.guild_id)
        
        embed = discord.Embed(
            title="📋 Pending Realm Requests",
            color=0x3498db
        )
        
        if not pending:
            embed.description = "No pending requests."
            embed.set_footer(text="Minecraft Realm System")
            await interaction.followup.send(embed=embed)
        else:
            embed.description = f"Found {len(pending)} pending request(s). Click on a request to approve/reject:"
            
            # Show first request with action buttons
            if pending:
                req = pending[0]
                user_mention = f"<@{req['discord_user_id']}>"
                req_type = "🎮 Join Request" if req['request_type'] == 'invite' else "🏃 Leave Request"
                timestamp = req['requested_at']
                
                embed.add_field(
                    name=f"{req_type} - {req['minecraft_username']}",
                    value=f"**User:** {user_mention}\n"
                          f"**Requested:** {timestamp}\n"
                          f"**Request ID:** {req['id']}",
                    inline=False
                )
                
                # Show other pending requests as summary
                if len(pending) > 1:
                    other_requests = []
                    for other_req in pending[1:6]:  # Show next 5
                        other_user = f"<@{other_req['discord_user_id']}>"
                        other_type = "Join" if other_req['request_type'] == 'invite' else "Leave"
                        other_requests.append(f"• {other_type}: {other_req['minecraft_username']} ({other_user})")
                    
                    if other_requests:
                        embed.add_field(
                            name=f"Other Pending Requests ({len(pending)-1} more)",
                            value="\n".join(other_requests),
                            inline=False
                        )
                
                embed.set_footer(text="Process the first request, then refresh to see more")
                
                # Create approval view for the first request
                approval_view = RealmApprovalView(self.realm_system, req['id'], interaction.guild_id)
                await interaction.followup.send(embed=embed, view=approval_view)
            else:
                embed.set_footer(text="Minecraft Realm System")
                await interaction.followup.send(embed=embed)

    @discord.ui.button(
        label="Realm Stats",
        style=discord.ButtonStyle.secondary,
        emoji="📊"
    )
    async def view_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        stats = self.realm_system.get_realm_stats(interaction.guild_id)
        config = self.realm_system.get_realm_config(interaction.guild_id)
        
        embed = discord.Embed(
            title="📊 Realm Statistics",
            color=0x3498db
        )
        
        if config:
            embed.add_field(
                name="🏰 Realm Info",
                value=f"**Name:** {config['realm_name']}\n"
                      f"**Max Players:** {config['max_players']}\n"
                      f"**Verification Required:** {'Yes' if config['verification_required'] else 'No'}",
                inline=False
            )
        
        embed.add_field(
            name="👥 Membership",
            value=f"**Active Members:** {stats.get('active_members', 0)}\n"
                  f"**Pending Requests:** {stats.get('pending_invitations', 0)}\n"
                  f"**Removed Members:** {stats.get('removed_members', 0)}",
            inline=True
        )
        
        embed.add_field(
            name="📈 Activity",
            value=f"**Recent Activity:** {stats.get('recent_activity', 0)} actions\n"
                  f"**This Week:** Last 7 days",
            inline=True
        )
        
        embed.set_footer(text="Minecraft Realm System")
        await interaction.followup.send(embed=embed)

    @discord.ui.button(
        label="Member List",
        style=discord.ButtonStyle.secondary,
        emoji="👥"
    )
    async def view_members(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        members = self.realm_system.get_realm_members(interaction.guild_id)
        
        embed = discord.Embed(
            title="👥 Realm Members",
            color=0x3498db
        )
        
        if not members:
            embed.description = "No active members found."
        else:
            embed.description = f"Total active members: {len(members)}"
            
            member_list = []
            for member in members[:15]:  # Show max 15
                user_mention = f"<@{member['discord_user_id']}>"
                minecraft_name = member['minecraft_username']
                approved_date = member['approved_at'][:10] if member['approved_at'] else "Unknown"
                
                member_list.append(f"• **{minecraft_name}** ({user_mention}) - {approved_date}")
            
            embed.add_field(
                name="Active Members",
                value="\n".join(member_list),
                inline=False
            )
            
            if len(members) > 15:
                embed.add_field(
                    name="Note",
                    value=f"Showing first 15 of {len(members)} members. Use the admin panel for full list.",
                    inline=False
                )
        
        embed.set_footer(text="Minecraft Realm System")
        await interaction.followup.send(embed=embed)

class RealmConfigModal(discord.ui.Modal):
    def __init__(self, realm_system, current_config=None):
        self.realm_system = realm_system
        self.current_config = current_config or {}
        
        super().__init__(title="Configure Minecraft Realm", timeout=300)

        self.realm_name = discord.ui.TextInput(
            label="Realm Name",
            placeholder="Enter the name of your Minecraft realm",
            default=self.current_config.get('realm_name', ''),
            max_length=50,
            required=True
        )
        
        self.realm_code = discord.ui.TextInput(
            label="Realm Invite Code (Optional)",
            placeholder="Realm invitation code for members",
            default=self.current_config.get('realm_code', ''),
            max_length=20,
            required=False
        )
        
        self.max_players = discord.ui.TextInput(
            label="Max Players",
            placeholder="Maximum number of players (default: 10)",
            default=str(self.current_config.get('max_players', 10)),
            max_length=2,
            required=False
        )
        
        self.api_token = discord.ui.TextInput(
            label="Realm API Token (Optional)",
            placeholder="Bearer token for automated invitations",
            default=self.current_config.get('api_token', '')[:1000] if self.current_config.get('api_token') else '',
            max_length=1000,
            required=False
        )

        self.add_item(self.realm_name)
        self.add_item(self.realm_code)
        self.add_item(self.max_players)
        self.add_item(self.api_token)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            max_players = int(self.max_players.value) if self.max_players.value else 10
            if max_players < 1 or max_players > 20:
                max_players = 10
                
            # Configure API settings
            api_token = self.api_token.value.strip() if self.api_token.value else None
            auto_invite = bool(api_token)  # Enable auto-invite if API token provided
            
            success = self.realm_system.configure_realm(
                guild_id=interaction.guild_id,
                realm_name=self.realm_name.value.strip(),
                realm_code=self.realm_code.value.strip() if self.realm_code.value else None,
                max_players=max_players,
                verification_required=True,  # Default to requiring verification
                api_token=api_token,
                auto_invite=auto_invite
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Realm Configured Successfully",
                    description=f"Realm **{self.realm_name.value}** has been configured.",
                    color=0x00ff00
                )
                embed.add_field(
                    name="Settings",
                    value=f"**Max Players:** {max_players}\n"
                          f"**Realm Code:** {'Set' if self.realm_code.value else 'Not provided'}\n"
                          f"**Verification Required:** Yes\n"
                          f"**API Integration:** {'Enabled' if api_token else 'Disabled'}\n"
                          f"**Auto-Invite:** {'Yes' if auto_invite else 'No'}",
                    inline=False
                )
                embed.add_field(
                    name="Next Steps",
                    value="• Use `/minecraft-realm panel` to create user interface\n"
                          "• Use `/minecraft-realm admin` to manage requests\n"
                          "• Configure admin/log channels if desired",
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="❌ Configuration Failed",
                    description="Failed to save realm configuration. Please try again.",
                    color=0xff0000
                )
            
            embed.set_footer(text="Minecraft Realm System")
            await interaction.followup.send(embed=embed)
            
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Input",
                description="Max players must be a number between 1 and 20.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed)
        except Exception as e:
            logger.error(f"Error in realm config modal: {e}")
            embed = discord.Embed(
                title="❌ Error",
                description="An error occurred while saving configuration.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed)

class PersistentRealmView(discord.ui.View):
    """Persistent view that survives bot restarts"""
    def __init__(self, realm_system):
        super().__init__(timeout=None)
        self.realm_system = realm_system

    @discord.ui.button(
        label="Join Realm",
        style=discord.ButtonStyle.success,
        emoji="🎮",
        custom_id="persistent_minecraft_join"
    )
    async def persistent_join_realm(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = MinecraftUsernameModal(self.realm_system, "invite")
        await interaction.response.send_modal(modal)

    @discord.ui.button(
        label="Leave Realm", 
        style=discord.ButtonStyle.danger,
        emoji="🏃",
        custom_id="persistent_minecraft_leave"
    )
    async def persistent_leave_realm(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_status = self.realm_system.get_user_realm_status(interaction.guild_id, interaction.user.id)
        
        if user_status not in ['approved', 'active']:
            embed = discord.Embed(
                title="❌ Not a Realm Member",
                description="You are not currently a member of this realm.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        modal = MinecraftUsernameModal(self.realm_system, "remove")
        await interaction.response.send_modal(modal)

    @discord.ui.button(
        label="Check Status",
        style=discord.ButtonStyle.secondary,
        emoji="📋",
        custom_id="persistent_minecraft_status"
    )
    async def persistent_check_status(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        user_status = self.realm_system.get_user_realm_status(interaction.guild_id, interaction.user.id)
        
        embed = discord.Embed(
            title="📋 Your Realm Status",
            color=0x3498db
        )
        
        if not user_status:
            embed.description = "You are not currently associated with this realm."
            embed.add_field(
                name="Available Actions",
                value="• Click **Join Realm** to request an invitation\n"
                      "• Ensure you have a valid Minecraft username",
                inline=False
            )
        elif user_status == 'pending':
            embed.description = "⏳ Your invitation request is pending approval."
            embed.color = 0xff9900
        elif user_status in ['approved', 'active']:
            embed.description = "✅ You are a member of this realm!"
            embed.color = 0x00ff00
            embed.add_field(
                name="Available Actions",
                value="• Click **Leave Realm** if you want to be removed\n"
                      "• Contact administrators if you need the realm code",
                inline=False
            )
        elif user_status == 'removed':
            embed.description = "❌ You were previously removed from this realm."
            embed.color = 0xff0000
            embed.add_field(
                name="Available Actions",
                value="• Click **Join Realm** to request a new invitation\n"
                      "• Contact administrators if you have questions",
                inline=False
            )
        
        embed.set_footer(text="Minecraft Realm System")
        await interaction.followup.send(embed=embed, ephemeral=True)