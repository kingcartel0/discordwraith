#!/usr/bin/env python3
"""
Persistent Ticket System - Ticket panels that survive bot restarts
"""

import discord
from discord.ext import commands
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class PersistentTicketPanel:
    """Create persistent ticket panels"""
    
    def __init__(self, bot):
        self.bot = bot
    
    async def create_persistent_ticket_panel(self, channel_id: int, panel_config: Dict[str, Any]):
        """Create a ticket panel with persistent buttons"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                logger.error(f"Channel {channel_id} not found")
                return False
            
            # Create embed
            embed = discord.Embed(
                title="🎫 Support Ticket System",
                description="Need help? Create a support ticket to get assistance from our team.",
                color=0x5865f2
            )
            
            embed.add_field(
                name="📋 How it works:",
                value="• Click the button below to create a ticket\n• A private channel will be created\n• Our support team will assist you\n• Close the ticket when resolved",
                inline=False
            )
            
            embed.add_field(
                name="⚡ Fast Response:",
                value="Tickets are monitored 24/7 with AI assistance",
                inline=True
            )
            
            embed.add_field(
                name="🔒 Private & Secure:",
                value="Only you and staff can see your ticket",
                inline=True
            )
            
            embed.set_footer(text="🎫 Ticket System • Buttons persist across restarts")
            
            # Create persistent view
            from utils.persistent_views import TicketPanelView, get_persistent_view_manager
            view_data = {'panel_config': panel_config}
            view = TicketPanelView(view_data)
            
            # Send message
            message = await channel.send(embed=embed, view=view)
            
            # Store in persistent views database
            persistent_manager = get_persistent_view_manager(self.bot)
            await persistent_manager.store_persistent_view(
                message.id, channel_id, channel.guild.id, 
                "ticket_panel", view_data
            )
            
            logger.info(f"✅ Created persistent ticket panel in channel {channel_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error creating persistent ticket panel: {e}")
            return False