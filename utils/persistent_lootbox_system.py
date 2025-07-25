#!/usr/bin/env python3
"""
Persistent Lootbox System - Lootbox interfaces that survive bot restarts
"""

import discord
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class PersistentLootboxSystem:
    """Create persistent lootbox interfaces"""
    
    def __init__(self, bot):
        self.bot = bot
    
    async def create_persistent_lootbox_interface(self, channel_id: int, lootbox_config: Dict[str, Any]):
        """Create a lootbox interface with persistent buttons"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                logger.error(f"Channel {channel_id} not found")
                return False
            
            # Create embed
            embed = discord.Embed(
                title="🎰 CARTEL Elite Cases",
                description="Premium lootbox system inspired by Stake.com with exclusive rewards!",
                color=0xff6b35
            )
            
            embed.add_field(
                name="💎 Premium Rewards:",
                value="• Exclusive Discord roles\n• Premium currency\n• Special perks and benefits\n• Rare collectibles",
                inline=False
            )
            
            embed.add_field(
                name="🎯 How to Play:",
                value="Click the button below to open a lootbox",
                inline=True
            )
            
            embed.add_field(
                name="🏆 Win Rate:",
                value="Guaranteed rewards on every open!",
                inline=True
            )
            
            embed.set_footer(text="🎰 CARTEL Elite Cases • Buttons persist across restarts")
            
            # Create persistent view
            from utils.persistent_views import LootboxOpeningView, get_persistent_view_manager
            view_data = {'lootbox_config': lootbox_config}
            view = LootboxOpeningView(view_data)
            
            # Send message
            message = await channel.send(embed=embed, view=view)
            
            # Store in persistent views database
            persistent_manager = get_persistent_view_manager(self.bot)
            await persistent_manager.store_persistent_view(
                message.id, channel_id, channel.guild.id, 
                "lootbox_opening", view_data
            )
            
            logger.info(f"✅ Created persistent lootbox interface in channel {channel_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error creating persistent lootbox interface: {e}")
            return False