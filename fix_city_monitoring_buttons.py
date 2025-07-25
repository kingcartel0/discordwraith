#!/usr/bin/env python3
"""
Fix City Monitoring Buttons - Make Open Ticket button persistent
"""

import discord
from discord.ext import commands
import asyncio
import logging
import os
import psycopg2
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
    


async def fix_city_monitoring_persistence():
    """Fix city monitoring button persistence"""
    
    logger.info("🔧 Fixing city monitoring button persistence...")
    
    try:
        # Connect to database
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Find city monitoring messages that need persistent buttons
        cur.execute("""
            SELECT guild_id, channel_id, message_id, enabled
            FROM city_monitoring
            WHERE enabled = true
        """)
        
        results = cur.fetchall()
        logger.info(f"Found {len(results)} city monitoring messages to fix")
        
        for guild_id, channel_id, message_id, enabled in results:
            if message_id:  # Only process if we have a message ID
                # Store persistent view data
                view_data = {
                    "view_class": "PersistentCityMonitoringView",
                    "guild_id": guild_id,
                    "channel_id": channel_id,
                    "buttons": [
                        {
                            "custom_id": "persistent_open_ticket",
                            "label": "🎫 Open Ticket",
                            "style": "green"
                        },
                        {
                            "custom_id": "visit_website",
                            "label": "🌐 Visit Website", 
                            "style": "link",
                            "url": "https://joincartel.org/"
                        }
                    ]
                }
                
                # Insert into persistent views
                cur.execute("""
                    INSERT INTO persistent_views (message_id, channel_id, guild_id, view_type, view_data)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (message_id) DO UPDATE SET
                        view_data = EXCLUDED.view_data,
                        updated_at = NOW()
                """, (message_id, channel_id, guild_id, "city_monitoring", json.dumps(view_data)))
                
                logger.info(f"✅ Added persistent view for city monitoring message {message_id}")
        
        conn.commit()
        conn.close()
        
        logger.info("✅ City monitoring button persistence fixed!")
        
    except Exception as e:
        logger.error(f"❌ Error fixing city monitoring persistence: {e}")

if __name__ == "__main__":
    asyncio.run(fix_city_monitoring_persistence())