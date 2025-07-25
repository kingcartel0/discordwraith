#!/usr/bin/env python3
"""
Commands to create and manage persistent buttons
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class PersistentButtonCommands(commands.Cog):
    """Commands for creating persistent buttons"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="create-ticket-panel", description="Create a persistent ticket panel")
    @app_commands.default_permissions(administrator=True)
    async def create_ticket_panel(self, interaction: discord.Interaction, 
                                 channel: Optional[discord.TextChannel] = None):
        """Create a persistent ticket panel"""
        try:
            await interaction.response.defer()
            
            target_channel = channel or interaction.channel
            
            from utils.persistent_ticket_system import PersistentTicketPanel
            ticket_system = PersistentTicketPanel(self.bot)
            
            panel_config = {
                "guild_id": interaction.guild.id,
                "created_by": interaction.user.id,
                "created_at": discord.utils.utcnow().isoformat()
            }
            
            success = await ticket_system.create_persistent_ticket_panel(
                target_channel.id, panel_config
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Persistent Ticket Panel Created",
                    description=f"Ticket panel created in {target_channel.mention}",
                    color=0x00ff00
                )
                embed.add_field(
                    name="🔄 Persistence",
                    value="This panel will survive bot restarts and maintain functionality",
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="❌ Failed to Create Panel",
                    description="Could not create the ticket panel",
                    color=0xff0000
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error creating ticket panel: {e}")
            await interaction.followup.send("❌ Error creating ticket panel", ephemeral=True)

    @app_commands.command(name="create-lootbox-panel", description="Create a persistent lootbox panel")
    @app_commands.default_permissions(administrator=True)
    async def create_lootbox_panel(self, interaction: discord.Interaction,
                                  channel: Optional[discord.TextChannel] = None):
        """Create a persistent lootbox panel"""
        try:
            await interaction.response.defer()
            
            target_channel = channel or interaction.channel
            
            from utils.persistent_lootbox_system import PersistentLootboxSystem
            lootbox_system = PersistentLootboxSystem(self.bot)
            
            lootbox_config = {
                "guild_id": interaction.guild.id,
                "created_by": interaction.user.id,
                "created_at": discord.utils.utcnow().isoformat()
            }
            
            success = await lootbox_system.create_persistent_lootbox_interface(
                target_channel.id, lootbox_config
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Persistent Lootbox Panel Created",
                    description=f"Lootbox panel created in {target_channel.mention}",
                    color=0x00ff00
                )
                embed.add_field(
                    name="🔄 Persistence",
                    value="This panel will survive bot restarts and maintain functionality",
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="❌ Failed to Create Panel",
                    description="Could not create the lootbox panel",
                    color=0xff0000
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error creating lootbox panel: {e}")
            await interaction.followup.send("❌ Error creating lootbox panel", ephemeral=True)

    @app_commands.command(name="test-persistent-update", description="Send a test update with persistent buttons")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        update_type="Type of update to test",
        channel="Channel to send update to"
    )
    @app_commands.choices(update_type=[
        app_commands.Choice(name="Star Citizen", value="star_citizen"),
        app_commands.Choice(name="Lunar Client", value="lunar_client")
    ])
    async def test_persistent_update(self, interaction: discord.Interaction, 
                                   update_type: str,
                                   channel: Optional[discord.TextChannel] = None):
        """Send a test update notification with persistent buttons"""
        try:
            await interaction.response.defer()
            
            target_channel = channel or interaction.channel
            
            from utils.enhanced_update_sender_persistent import PersistentEnhancedUpdateSender
            update_sender = PersistentEnhancedUpdateSender(self.bot)
            
            if update_type == "star_citizen":
                update_data = {
                    "version": "Alpha 3.25.0 LIVE",
                    "description": "Major update with new features and improvements!",
                    "release_date": "Live Now",
                    "key_features": "• New locations and missions\n• Enhanced gameplay mechanics\n• Performance optimizations\n• Bug fixes and stability improvements"
                }
                success = await update_sender.send_star_citizen_update_with_persistent_buttons(
                    target_channel.id, update_data
                )
            else:  # lunar_client
                update_data = {
                    "version": "v1.21.2",
                    "description": "New Lunar Client update with exciting features!",
                    "release_date": "Just Released",
                    "changelog": "• Performance improvements\n• New cosmetics and features\n• Bug fixes\n• Enhanced compatibility"
                }
                success = await update_sender.send_lunar_client_update_with_persistent_buttons(
                    target_channel.id, update_data
                )
            
            if success:
                embed = discord.Embed(
                    title="✅ Persistent Update Sent",
                    description=f"Test {update_type.replace('_', ' ').title()} update sent to {target_channel.mention}",
                    color=0x00ff00
                )
                embed.add_field(
                    name="🔄 Persistence",
                    value="The buttons in this update will work even after bot restarts",
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="❌ Failed to Send Update",
                    description="Could not send the test update",
                    color=0xff0000
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error sending persistent update: {e}")
            await interaction.followup.send("❌ Error sending test update", ephemeral=True)

    @app_commands.command(name="list-persistent-views", description="List all persistent views")
    @app_commands.default_permissions(administrator=True)
    async def list_persistent_views(self, interaction: discord.Interaction):
        """List all persistent views in the database"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            from utils.persistent_views import get_persistent_view_manager
            import psycopg2
            import os
            
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            cur.execute("""
                SELECT message_id, channel_id, view_type, created_at
                FROM persistent_views 
                WHERE guild_id = %s
                ORDER BY created_at DESC
                LIMIT 20
            """, (interaction.guild.id,))
            
            results = cur.fetchall()
            conn.close()
            
            if results:
                embed = discord.Embed(
                    title="🔄 Persistent Views in This Server",
                    description=f"Found {len(results)} persistent views",
                    color=0x5865f2
                )
                
                view_text = []
                for message_id, channel_id, view_type, created_at in results:
                    channel = self.bot.get_channel(channel_id)
                    channel_name = channel.mention if channel else f"Unknown ({channel_id})"
                    view_text.append(f"• {view_type} in {channel_name}")
                
                if view_text:
                    embed.add_field(
                        name="📋 Active Views",
                        value="\n".join(view_text[:10]),
                        inline=False
                    )
                    
                    if len(view_text) > 10:
                        embed.add_field(
                            name="📋 Additional Views",
                            value="\n".join(view_text[10:20]),
                            inline=False
                        )
            else:
                embed = discord.Embed(
                    title="📭 No Persistent Views",
                    description="No persistent views found in this server",
                    color=0x95a5a6
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error listing persistent views: {e}")
            await interaction.followup.send("❌ Error listing persistent views", ephemeral=True)

async def setup(bot):
    await bot.add_cog(PersistentButtonCommands(bot))