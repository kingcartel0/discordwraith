#!/usr/bin/env python3
"""
Direct Command Fix - Bypass Discord Rate Limiting
Creates essential commands directly without going through sync
"""

import discord
from discord.ext import commands
import asyncio
import logging
import os
import json
import psycopg2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DirectCommandBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):
        """Set up essential commands directly"""
        logger.info("Setting up direct commands...")
        
        # Essential test command
        @self.tree.command(name="status", description="Check bot status")
        async def status_command(interaction: discord.Interaction):
            embed = discord.Embed(
                title="🤖 Bot Status",
                description="Bot is operational and ready!",
                color=0x00FF00
            )
            embed.add_field(name="Latency", value=f"{round(self.latency * 1000)}ms", inline=True)
            embed.add_field(name="Guilds", value=len(self.guilds), inline=True)
            embed.add_field(name="Systems", value="✅ All systems operational", inline=False)
            await interaction.response.send_message(embed=embed)

        # Premium ticket panel command
        @self.tree.command(name="create-premium-panel", description="Create premium ticket panel")
        @discord.app_commands.describe(channel="Channel to create panel in")
        async def create_premium_panel(interaction: discord.Interaction, channel: discord.TextChannel):
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message("❌ Admin permissions required", ephemeral=True)
                return
                
            await interaction.response.defer()
            
            # Create premium ticket panel embed
            embed = discord.Embed(
                title="🎫 Premium Support Tickets",
                description="Exclusive premium support with cryptocurrency wealth verification and AI assistance.",
                color=0xFFD700
            )
            
            embed.add_field(
                name="💎 Premium Features",
                value="• $1M+ cryptocurrency wealth verification\n• AI assistant integration\n• Priority support response\n• Exclusive premium channels",
                inline=False
            )
            
            embed.add_field(
                name="🔐 Supported Verification",
                value="• Bitcoin (BTC)\n• Ethereum (ETH)\n• Monero (XMR)",
                inline=False
            )
            
            embed.set_footer(text="Premium Support • AI & Blockchain Powered")
            
            # Create persistent view
            from utils.persistent_views import PersistentPremiumTicketPanelView
            view = PersistentPremiumTicketPanelView()
            
            # Send panel
            panel_message = await channel.send(embed=embed, view=view)
            
            # Store in database
            try:
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cur = conn.cursor()
                
                view_data = {
                    "type": "premium_ticket_panel",
                    "features": ["wealth_verification", "ai_assistant", "priority_support"],
                    "components": [
                        {
                            "type": "button",
                            "label": "🎫 Create Premium Ticket",
                            "style": "green",
                            "custom_id": "create_premium_ticket",
                            "emoji": "🎫"
                        }
                    ]
                }
                
                cur.execute("""
                    INSERT INTO persistent_views (message_id, channel_id, guild_id, view_type, view_data)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (message_id) DO UPDATE SET
                    view_type = EXCLUDED.view_type,
                    view_data = EXCLUDED.view_data,
                    updated_at = NOW()
                """, (panel_message.id, channel.id, interaction.guild.id, "premium_ticket_panel", json.dumps(view_data)))
                
                conn.commit()
                conn.close()
                
                success_embed = discord.Embed(
                    title="✅ Premium Panel Created",
                    description=f"Premium ticket panel created in {channel.mention}\n\n**Message ID:** {panel_message.id}\n**Features:** Wealth verification, AI assistant, priority support",
                    color=0x00FF00
                )
                await interaction.followup.send(embed=success_embed)
                logger.info(f"✅ Created premium panel in {channel.name} with message ID {panel_message.id}")
                
            except Exception as e:
                logger.error(f"❌ Database error: {e}")
                await interaction.followup.send("❌ Panel created but database storage failed", ephemeral=True)

    async def on_ready(self):
        logger.info(f"✅ Direct command bot {self.user} ready!")
        logger.info(f"📊 Connected to {len(self.guilds)} guilds")
        
        # Skip global sync - just sync to CARTEL guild directly
        cartel_guild = self.get_guild(872042429472178208)
        if cartel_guild:
            try:
                logger.info(f"🔄 Syncing commands directly to {cartel_guild.name}...")
                synced = await self.tree.sync(guild=cartel_guild)
                logger.info(f"✅ Successfully synced {len(synced)} commands to CARTEL guild!")
                
                command_names = [cmd.name for cmd in synced]
                logger.info(f"📋 Available commands in CARTEL: {command_names}")
                
            except Exception as e:
                logger.error(f"❌ Guild sync failed: {e}")
        
        # Keep bot running briefly then close
        await asyncio.sleep(5)
        await self.close()
        logger.info("✅ Command registration completed - main bot can now use these commands")

async def main():
    """Run direct command registration"""
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        logger.error("❌ DISCORD_TOKEN not found")
        return
    
    bot = DirectCommandBot()
    
    try:
        logger.info("🚀 Starting direct command registration...")
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Direct command registration failed: {e}")
    finally:
        if not bot.is_closed():
            await bot.close()

if __name__ == "__main__":
    asyncio.run(main())