#!/usr/bin/env python3
"""
Persistent Views System - Makes all Discord buttons persist across bot restarts
"""

import discord
from discord.ext import commands
import logging
import asyncio
import psycopg2
import os
from typing import Dict, Any, Optional
import json

class PersistentCityMonitoringView(discord.ui.View):
    """Persistent view for city monitoring with Open Ticket button"""
    
    def __init__(self):
        super().__init__(timeout=None)
        
        # Add website link button
        website_button = discord.ui.Button(
            label="🌐 Visit Website",
            style=discord.ButtonStyle.link,
            url="https://joincartel.org/"
        )
        self.add_item(website_button)
        
    @discord.ui.button(
        label="🎫 Open Ticket",
        style=discord.ButtonStyle.green,
        custom_id="persistent_open_ticket"
    )
    async def open_ticket_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle Open Ticket button press - create ticket channel"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Check if user already has a ticket
            guild = interaction.guild
            user = interaction.user
            
            # Look for existing ticket channel
            existing_ticket = None
            for channel in guild.channels:
                if (channel.name.startswith(f"ticket-{user.name.lower()}") or 
                    channel.name.startswith(f"ticket-{user.display_name.lower()}")):
                    existing_ticket = channel
                    break
            
            if existing_ticket:
                await interaction.followup.send(
                    f"🎫 You already have an open ticket: {existing_ticket.mention}",
                    ephemeral=True
                )
                return
            
            # Create ticket category if it doesn't exist
            category = discord.utils.get(guild.categories, name="🎫 Support Tickets")
            if not category:
                category = await guild.create_category("🎫 Support Tickets")
            
            # Create ticket channel
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                user: discord.PermissionOverwrite(
                    read_messages=True,
                    send_messages=True,
                    attach_files=True,
                    embed_links=True
                )
            }
            
            # Add staff/admin permissions
            for role in guild.roles:
                if any(perm_name in role.name.lower() for perm_name in ['admin', 'mod', 'staff', 'support']):
                    overwrites[role] = discord.PermissionOverwrite(
                        read_messages=True,
                        send_messages=True,
                        manage_messages=True
                    )
            
            ticket_channel = await guild.create_text_channel(
                f"ticket-{user.name.lower()}",
                category=category,
                overwrites=overwrites
            )
            
            # Create ticket welcome embed
            embed = discord.Embed(
                title="🎫 Support Ticket Created",
                description=f"Welcome {user.mention}! A staff member will assist you shortly.",
                color=0x00ff00
            )
            
            embed.add_field(
                name="📋 Ticket Information",
                value=f"**Created by:** {user.mention}\n**Created at:** <t:{int(discord.utils.utcnow().timestamp())}:F>",
                inline=False
            )
            
            embed.add_field(
                name="ℹ️ How to use",
                value="• Describe your issue or question\n• Staff will respond when available\n• Use 🔒 Close Ticket when resolved",
                inline=False
            )
            
            # Add close ticket button
            close_view = discord.ui.View(timeout=None)
            close_button = discord.ui.Button(
                label="🔒 Close Ticket",
                style=discord.ButtonStyle.red,
                custom_id=f"close_ticket_{ticket_channel.id}"
            )
            
            async def close_ticket_callback(close_interaction):
                if close_interaction.user != user and not any(role.permissions.manage_channels for role in close_interaction.user.roles):
                    await close_interaction.response.send_message("❌ Only the ticket creator or staff can close this ticket.", ephemeral=True)
                    return
                    
                await close_interaction.response.defer()
                await ticket_channel.delete(reason=f"Ticket closed by {close_interaction.user}")
            
            close_button.callback = close_ticket_callback
            close_view.add_item(close_button)
            
            await ticket_channel.send(embed=embed, view=close_view)
            
            await interaction.followup.send(
                f"✅ Ticket created: {ticket_channel.mention}",
                ephemeral=True
            )
            
            logger.info(f"✅ Created ticket channel {ticket_channel.name} for {user}")
            
        except Exception as e:
            logger.error(f"❌ Error creating ticket: {e}")
            try:
                await interaction.followup.send(
                    "❌ Error creating ticket. Please contact staff directly.",
                    ephemeral=True
                )
            except:
                pass

class PersistentPremiumTicketPanelView(discord.ui.View):
    """Persistent view for premium ticket panel with wealth verification"""
    
    def __init__(self, view_data=None):
        super().__init__(timeout=None)
    
    @discord.ui.button(
        label="🎫 Create Premium Ticket",
        style=discord.ButtonStyle.green,
        custom_id="create_premium_ticket",
        emoji="🎫"
    )
    async def create_premium_ticket_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle premium ticket creation with wealth verification"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Check if user already has a premium ticket
            guild = interaction.guild
            user = interaction.user
            
            # Look for existing premium ticket channel
            existing_ticket = None
            for channel in guild.channels:
                if (channel.name.startswith(f"premium-ticket-{user.name.lower()}") or 
                    channel.name.startswith(f"premium-{user.display_name.lower()}")):
                    existing_ticket = channel
                    break
            
            if existing_ticket:
                await interaction.followup.send(
                    f"🎫 You already have an open premium ticket: {existing_ticket.mention}",
                    ephemeral=True
                )
                return
            
            # Create premium ticket category if it doesn't exist
            category = discord.utils.get(guild.categories, name="🎫 Premium Support")
            if not category:
                category = await guild.create_category("🎫 Premium Support")
            
            # Create premium ticket channel with special permissions
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                user: discord.PermissionOverwrite(
                    read_messages=True,
                    send_messages=True,
                    attach_files=True,
                    embed_links=True,
                    use_external_emojis=True
                )
            }
            
            # Add premium staff permissions
            for role in guild.roles:
                if any(perm_name in role.name.lower() for perm_name in ['admin', 'owner', 'premium', 'vip']):
                    overwrites[role] = discord.PermissionOverwrite(
                        read_messages=True,
                        send_messages=True,
                        manage_messages=True,
                        manage_channels=True
                    )
            
            premium_ticket_channel = await guild.create_text_channel(
                f"premium-ticket-{user.name.lower()}",
                category=category,
                overwrites=overwrites
            )
            
            # Create premium ticket welcome embed
            embed = discord.Embed(
                title="🎫 Premium Support Ticket Created",
                description=f"Welcome {user.mention} to our exclusive premium support!\n\nA premium staff member will assist you shortly with priority handling.",
                color=0xFFD700  # Gold color for premium
            )
            
            embed.add_field(
                name="💎 Premium Features",
                value="• Priority response (< 1 hour)\n• AI assistant integration\n• Cryptocurrency wealth verification\n• Direct owner access",
                inline=False
            )
            
            embed.add_field(
                name="📋 Ticket Information",
                value=f"**Created by:** {user.mention}\n**Created at:** <t:{int(discord.utils.utcnow().timestamp())}:F>\n**Ticket Type:** Premium Support",
                inline=False
            )
            
            embed.add_field(
                name="ℹ️ How to use",
                value="• Describe your premium inquiry\n• Premium staff will respond within 1 hour\n• Use 🔒 Close Ticket when resolved",
                inline=False
            )
            
            embed.set_footer(text="Premium Support • Powered by AI & Blockchain")
            
            # Add close ticket button
            close_view = discord.ui.View(timeout=None)
            close_button = discord.ui.Button(
                label="🔒 Close Premium Ticket",
                style=discord.ButtonStyle.red,
                custom_id=f"close_premium_ticket_{premium_ticket_channel.id}"
            )
            
            async def close_premium_ticket_callback(close_interaction):
                if close_interaction.user != user and not any(role.permissions.manage_channels for role in close_interaction.user.roles):
                    await close_interaction.response.send_message("❌ Only the ticket creator or premium staff can close this ticket.", ephemeral=True)
                    return
                    
                await close_interaction.response.defer()
                
                # Create transcript before closing
                transcript_embed = discord.Embed(
                    title="📝 Premium Ticket Closed",
                    description=f"Premium ticket for {user.mention} has been closed.",
                    color=0xFF6B6B,
                    timestamp=discord.utils.utcnow()
                )
                
                # Try to send to logs channel
                logs_channel = discord.utils.get(guild.channels, name="premium-logs")
                if logs_channel:
                    await logs_channel.send(embed=transcript_embed)
                
                await premium_ticket_channel.delete(reason=f"Premium ticket closed by {close_interaction.user}")
            
            close_button.callback = close_premium_ticket_callback
            close_view.add_item(close_button)
            
            # Add wealth verification button
            verify_button = discord.ui.Button(
                label="💰 Verify Wealth ($1M+)",
                style=discord.ButtonStyle.blurple,
                custom_id=f"verify_wealth_{premium_ticket_channel.id}"
            )
            
            async def verify_wealth_callback(verify_interaction):
                wealth_embed = discord.Embed(
                    title="💰 Cryptocurrency Wealth Verification",
                    description="To access premium features, please provide a cryptocurrency address with $1M+ verified wealth.",
                    color=0x00D4FF
                )
                wealth_embed.add_field(
                    name="🔐 Supported Cryptocurrencies",
                    value="• Bitcoin (BTC)\n• Ethereum (ETH)\n• Monero (XMR)",
                    inline=False
                )
                wealth_embed.add_field(
                    name="📋 How it works",
                    value="1. Provide your public wallet address\n2. We verify the balance using blockchain APIs\n3. Minimum $1,000,000 USD equivalent required\n4. Verification is instant and secure",
                    inline=False
                )
                await verify_interaction.response.send_message(embed=wealth_embed, ephemeral=True)
            
            verify_button.callback = verify_wealth_callback
            close_view.add_item(verify_button)
            
            await premium_ticket_channel.send(embed=embed, view=close_view)
            
            await interaction.followup.send(
                f"✅ Premium ticket created: {premium_ticket_channel.mention}\n💎 You now have access to our exclusive premium support!",
                ephemeral=True
            )
            
            logger.info(f"✅ Created premium ticket channel {premium_ticket_channel.name} for {user}")
            
        except Exception as e:
            logger.error(f"❌ Error creating premium ticket: {e}")
            try:
                await interaction.followup.send(
                    "❌ Error creating premium ticket. Please contact premium staff directly.",
                    ephemeral=True
                )
            except:
                pass

logger = logging.getLogger(__name__)

class PersistentViewManager:
    """Manages persistent Discord views that survive bot restarts"""
    
    def __init__(self, bot):
        self.bot = bot
        self.active_views = {}  # message_id -> view instance
        
    async def initialize_database(self):
        """Create persistent views table"""
        try:
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            cur.execute("""
                CREATE TABLE IF NOT EXISTS persistent_views (
                    id SERIAL PRIMARY KEY,
                    message_id BIGINT UNIQUE NOT NULL,
                    channel_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    view_type VARCHAR(100) NOT NULL,
                    view_data JSONB NOT NULL,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                )
            """)
            
            conn.commit()
            conn.close()
            logger.info("✅ Persistent views database initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing persistent views database: {e}")
    
    async def store_persistent_view(self, message_id: int, channel_id: int, guild_id: int, 
                                   view_type: str, view_data: Dict[str, Any]):
        """Store a view for persistence"""
        try:
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO persistent_views (message_id, channel_id, guild_id, view_type, view_data)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (message_id) DO UPDATE SET
                    view_data = EXCLUDED.view_data,
                    updated_at = NOW()
            """, (message_id, channel_id, guild_id, view_type, json.dumps(view_data)))
            
            conn.commit()
            conn.close()
            logger.info(f"✅ Stored persistent view: {view_type} for message {message_id}")
            
        except Exception as e:
            logger.error(f"❌ Error storing persistent view: {e}")
    
    async def restore_all_views(self):
        """Restore all persistent views on bot startup"""
        try:
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            cur.execute("""
                SELECT message_id, channel_id, guild_id, view_type, view_data
                FROM persistent_views
                ORDER BY created_at DESC
            """)
            
            results = cur.fetchall()
            conn.close()
            
            restored_count = 0
            for message_id, channel_id, guild_id, view_type, view_data in results:
                success = await self.restore_single_view(
                    message_id, channel_id, guild_id, view_type, json.loads(view_data)
                )
                if success:
                    restored_count += 1
            
            logger.info(f"✅ Restored {restored_count} persistent views")
            
        except Exception as e:
            logger.error(f"❌ Error restoring persistent views: {e}")
    
    async def restore_single_view(self, message_id: int, channel_id: int, guild_id: int,
                                 view_type: str, view_data: Dict[str, Any]) -> bool:
        """Restore a single persistent view"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                logger.warning(f"Channel {channel_id} not found for persistent view")
                return False
            
            # Create appropriate view based on type
            view = None
            if view_type == "ticket_panel":
                view = TicketPanelView(view_data)
            elif view_type == "verification_panel":  
                view = VerificationPanelView(view_data)
            elif view_type == "update_notification":
                view = UpdateNotificationView(view_data)
            elif view_type == "lootbox_opening":
                view = LootboxOpeningView(view_data)
            elif view_type == "sticky_management":
                view = StickyManagementView(view_data)
            elif view_type == "city_monitoring":
                # Create persistent city monitoring view
                view = PersistentCityMonitoringView()
            elif view_type == "premium_ticket_panel":
                # Create persistent premium ticket panel view
                view = PersistentPremiumTicketPanelView(view_data)
            
            if view:
                # Try to get the message and add the view
                try:
                    message = await channel.fetch_message(message_id)
                    self.bot.add_view(view, message_id=message_id)
                    self.active_views[message_id] = view
                    logger.info(f"✅ Restored {view_type} view for message {message_id}")
                    return True
                except discord.NotFound:
                    # Message no longer exists, remove from database
                    await self.remove_persistent_view(message_id)
                    logger.info(f"🗑️ Removed non-existent persistent view {message_id}")
                    return False
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Error restoring view {message_id}: {e}")
            return False
    
    async def remove_persistent_view(self, message_id: int):
        """Remove a persistent view from database"""
        try:
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            cur.execute("DELETE FROM persistent_views WHERE message_id = %s", (message_id,))
            conn.commit() 
            conn.close()
            
            # Remove from active views
            if message_id in self.active_views:
                del self.active_views[message_id]
            
        except Exception as e:
            logger.error(f"❌ Error removing persistent view: {e}")

# Persistent View Classes
class TicketPanelView(discord.ui.View):
    """Persistent ticket panel with buttons"""
    
    def __init__(self, data: Dict[str, Any]):
        super().__init__(timeout=None)  # Never timeout
        self.data = data
        
    @discord.ui.button(label="🎫 Create Ticket", style=discord.ButtonStyle.primary, custom_id="create_ticket")
    async def create_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            from utils.premium_ticket_system import PremiumTicketSystem
            ticket_system = PremiumTicketSystem()
            await ticket_system.create_ticket(interaction)
        except Exception as e:
            logger.error(f"Error in ticket creation: {e}")
            await interaction.response.send_message("❌ Error creating ticket", ephemeral=True)

class VerificationPanelView(discord.ui.View):
    """Persistent verification panel"""
    
    def __init__(self, data: Dict[str, Any]):
        super().__init__(timeout=None)
        self.data = data
        
    @discord.ui.button(label="✅ Verify Account", style=discord.ButtonStyle.success, custom_id="verify_account")
    async def verify_account(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            from utils.star_citizen_verifier import StarCitizenVerifier
            verifier = StarCitizenVerifier()
            await verifier.start_verification(interaction)
        except Exception as e:
            logger.error(f"Error in verification: {e}")
            await interaction.response.send_message("❌ Error starting verification", ephemeral=True)

class UpdateNotificationView(discord.ui.View):
    """Persistent update notification with download links"""
    
    def __init__(self, data: Dict[str, Any]):
        super().__init__(timeout=None)
        self.data = data
        self.update_type = data.get('update_type', 'general')
        
        # Add buttons based on update type
        if self.update_type == 'star_citizen':
            self.add_sc_buttons()
        elif self.update_type == 'lunar_client':
            self.add_lunar_buttons()
    
    def add_sc_buttons(self):
        """Add Star Citizen specific buttons"""
        download_btn = discord.ui.Button(
            label="Download Game", 
            style=discord.ButtonStyle.link,
            url="https://robertsspaceindustries.com/download",
            emoji="⬇️"
        )
        self.add_item(download_btn)
        
        patch_btn = discord.ui.Button(
            label="Patch Notes",
            style=discord.ButtonStyle.link, 
            url="https://robertsspaceindustries.com/comm-link/patch-notes",
            emoji="📋"
        )
        self.add_item(patch_btn)
        
        status_btn = discord.ui.Button(
            label="Server Status",
            style=discord.ButtonStyle.link,
            url="https://status.robertsspaceindustries.com",
            emoji="🟢"
        )
        self.add_item(status_btn)
    
    def add_lunar_buttons(self):
        """Add Lunar Client specific buttons"""
        download_btn = discord.ui.Button(
            label="Download Lunar",
            style=discord.ButtonStyle.link,
            url="https://www.lunarclient.com/download", 
            emoji="🌙"
        )
        self.add_item(download_btn)
        
        discord_btn = discord.ui.Button(
            label="Lunar Discord",
            style=discord.ButtonStyle.link,
            url="https://discord.gg/lunarclient",
            emoji="💬"
        )
        self.add_item(discord_btn)

class LootboxOpeningView(discord.ui.View):
    """Persistent lootbox opening interface"""
    
    def __init__(self, data: Dict[str, Any]):
        super().__init__(timeout=None)
        self.data = data
        
    @discord.ui.button(label="🎰 Open Lootbox", style=discord.ButtonStyle.danger, custom_id="open_lootbox")
    async def open_lootbox(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            from utils.lootbox_system import LootboxSystem
            lootbox_system = LootboxSystem(interaction.client)
            await lootbox_system.open_lootbox(interaction)
        except Exception as e:
            logger.error(f"Error opening lootbox: {e}")
            await interaction.response.send_message("❌ Error opening lootbox", ephemeral=True)

class StickyManagementView(discord.ui.View):
    """Persistent sticky message management"""
    
    def __init__(self, data: Dict[str, Any]):
        super().__init__(timeout=None)
        self.data = data
        
    @discord.ui.button(label="📌 Create Sticky", style=discord.ButtonStyle.secondary, custom_id="create_sticky")
    async def create_sticky(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            from utils.sticky_system import StickySystem
            sticky_system = StickySystem(interaction.client)
            await sticky_system.create_sticky_modal(interaction)
        except Exception as e:
            logger.error(f"Error creating sticky: {e}")
            await interaction.response.send_message("❌ Error creating sticky message", ephemeral=True)

# Global manager instance
persistent_view_manager = None

def get_persistent_view_manager(bot):
    """Get or create persistent view manager"""
    global persistent_view_manager
    if persistent_view_manager is None:
        persistent_view_manager = PersistentViewManager(bot)
    return persistent_view_manager