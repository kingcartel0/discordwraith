#!/usr/bin/env python3
"""
Emergency Command Sync System
This bypasses the rate limit by using a minimal bot that just syncs essential commands
"""

import discord
from discord.ext import commands
import asyncio
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MinimalBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        super().__init__(
            command_prefix='/',
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):
        """Add minimal essential commands"""
        logger.info("Setting up minimal commands...")
        
        # Essential test command
        @self.tree.command(name="ping", description="Check if bot is responding")
        async def ping_command(interaction: discord.Interaction):
            embed = discord.Embed(title="🏓 Pong!", description=f"Bot latency: {round(self.latency * 1000)}ms", color=0x00FF00)
            await interaction.response.send_message(embed=embed)

        # Premium ticket panel command
        @self.tree.command(name="ticket-panel", description="Create premium ticket panel (Admin only)")
        @discord.app_commands.describe(channel="Channel to create the panel in")
        async def ticket_panel_command(interaction: discord.Interaction, channel: discord.TextChannel):
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message("❌ Admin only command", ephemeral=True)
                return
                
            await interaction.response.defer()
            
            embed = discord.Embed(
                title="🎫 Premium Support Tickets",
                description="Welcome to our exclusive premium support system with cryptocurrency wealth verification.",
                color=0xFFD700
            )
            
            embed.add_field(
                name="💎 Premium Features",
                value="• $1M+ cryptocurrency wealth verification\n• AI assistant integration\n• Priority support (< 1 hour)\n• Exclusive premium channels",
                inline=False
            )
            
            embed.add_field(
                name="🔐 Wealth Verification",
                value="Supported currencies: Bitcoin, Ethereum, Monero\nMinimum verified wealth: $1,000,000 USD",
                inline=False
            )
            
            embed.set_footer(text="Premium Support • Powered by AI & Blockchain")
            
            # Add persistent view
            from utils.persistent_views import PersistentPremiumTicketPanelView
            view = PersistentPremiumTicketPanelView()
            
            panel_message = await channel.send(embed=embed, view=view)
            
            # Store in persistent views database
            try:
                import psycopg2
                import json
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cur = conn.cursor()
                
                view_data = {
                    "type": "premium_ticket_panel",
                    "components": [{"type": "button", "label": "🎫 Create Premium Ticket", "style": "green", "custom_id": "create_premium_ticket"}]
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
                logger.info(f"✅ Stored persistent view for message {panel_message.id}")
                
            except Exception as e:
                logger.error(f"❌ Error storing persistent view: {e}")
            
            success_embed = discord.Embed(
                title="✅ Premium Ticket Panel Created",
                description=f"Panel created in {channel.mention} with persistent buttons",
                color=0x00FF00
            )
            await interaction.followup.send(embed=success_embed)

        # City monitoring command
        @self.tree.command(name="city-monitor", description="Create city monitoring panel (Admin only)")
        async def city_monitor_command(interaction: discord.Interaction):
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message("❌ Admin only command", ephemeral=True)
                return
                
            await interaction.response.send_message("✅ City monitoring is handled by the modular system", ephemeral=True)

    async def on_ready(self):
        logger.info(f"✅ Minimal bot {self.user} connected!")
        logger.info(f"📊 Guilds: {len(self.guilds)}")
        
        # Force sync commands immediately
        try:
            logger.info("🔄 Force syncing commands...")
            synced = await self.tree.sync()
            logger.info(f"✅ Synced {len(synced)} commands successfully!")
            
            # Also sync to CARTEL guild specifically
            cartel_guild = self.get_guild(872042429472178208)
            if cartel_guild:
                guild_synced = await self.tree.sync(guild=cartel_guild)
                logger.info(f"✅ Synced {len(guild_synced)} commands to CARTEL guild")
            
            # List commands
            commands = [cmd.name for cmd in self.tree.get_commands()]
            logger.info(f"📋 Available commands: {commands}")
            
        except Exception as e:
            logger.error(f"❌ Sync error: {e}")

async def main():
    """Run minimal bot to sync commands"""
    
    # Get token from environment
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        logger.error("❌ DISCORD_TOKEN not found!")
        return
    
    bot = MinimalBot()
    
    try:
        logger.info("🚀 Starting minimal command sync bot...")
        await bot.start(token)
    except KeyboardInterrupt:
        logger.info("⏹️ Bot stopped by user")
    except Exception as e:
        logger.error(f"❌ Bot error: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())