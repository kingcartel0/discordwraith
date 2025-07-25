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