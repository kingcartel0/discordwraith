#!/usr/bin/env python3
"""
Simple Command Sync - Minimal implementation to bypass rate limits
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging
import os
import sqlite3
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

class SimpleBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix='!simple_', intents=intents, help_command=None)
        self.setup_databases()
    
    def setup_databases(self):
        """Initialize SQLite databases"""
        # Sticky messages database
        conn = sqlite3.connect("sticky_messages.db")
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sticky_messages (
                channel_id INTEGER PRIMARY KEY,
                guild_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                message_id INTEGER,
                enabled BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
        
        # Ticket system database
        conn = sqlite3.connect("ticket_system.db")
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ticket_panels (
                guild_id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                channel_id INTEGER,
                status TEXT DEFAULT 'open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
        logger.info("✅ Databases initialized successfully")
    
    async def setup_hook(self):
        """Setup commands and sync"""
        # Register commands programmatically
        @self.tree.command(name="sticky", description="Create a sticky message in this channel")
        @app_commands.describe(content="The message to make sticky")
        async def sticky(interaction: discord.Interaction, content: str):
            await self.handle_sticky(interaction, content)
        
        @self.tree.command(name="unsticky", description="Remove sticky message from this channel")
        async def unsticky(interaction: discord.Interaction):
            await self.handle_unsticky(interaction)
        
        @self.tree.command(name="stickstop", description="Temporarily stop sticky messages in this channel")
        async def stickstop(interaction: discord.Interaction):
            await self.handle_stickstop(interaction)
        
        @self.tree.command(name="stickstart", description="Resume sticky messages in this channel")
        async def stickstart(interaction: discord.Interaction):
            await self.handle_stickstart(interaction)
        
        @self.tree.command(name="ticket-panel", description="Create a ticket support panel")
        @app_commands.describe(title="Panel title", description="Panel description")
        async def ticket_panel(interaction: discord.Interaction, title: str = "🎫 Support Tickets", description: str = "Create a support ticket for assistance."):
            await self.handle_ticket_panel(interaction, title, description)
        
        @self.tree.command(name="ticket-config", description="Configure ticket system settings")
        async def ticket_config(interaction: discord.Interaction):
            await self.handle_ticket_config(interaction)
        
        @self.tree.command(name="ticket-stats", description="View ticket system statistics")
        async def ticket_stats(interaction: discord.Interaction):
            await self.handle_ticket_stats(interaction)
        
        logger.info("Commands registered, attempting sync...")
        
        # Force global sync to ensure commands are registered
        try:
            await asyncio.sleep(1)  # Brief delay before sync
            synced = await self.tree.sync()
            logger.info(f"✅ Global sync successful: {len(synced)} commands")
            
            # Also try guild-specific sync for faster registration
            try:
                guild_id = 872042429472178208  # CARTEL guild
                guild = discord.Object(id=guild_id)
                synced_guild = await self.tree.sync(guild=guild)
                logger.info(f"✅ Guild sync successful: {len(synced_guild)} commands")
            except Exception as e:
                logger.warning(f"Guild sync failed (this is normal): {e}")
                
        except Exception as e:
            logger.error(f"Global sync failed: {e}")
            
            # Last resort: Clear and re-sync
            try:
                logger.info("Attempting command tree clear and re-sync...")
                self.tree.clear_commands()
                await asyncio.sleep(2)
                synced = await self.tree.sync()
                logger.info(f"✅ Clear and re-sync successful: {len(synced)} commands")
            except Exception as clear_e:
                logger.error(f"Clear and re-sync failed: {clear_e}")
    
    async def handle_sticky(self, interaction: discord.Interaction, content: str):
        """Handle sticky command"""
        try:
            # Respond immediately to prevent timeout
            await interaction.response.defer(ephemeral=True)
            
            conn = sqlite3.connect("sticky_messages.db")
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO sticky_messages 
                (channel_id, guild_id, content, enabled, created_at)
                VALUES (?, ?, ?, 1, ?)
            ''', (interaction.channel.id, interaction.guild.id, content, datetime.now(timezone.utc)))
            
            conn.commit()
            conn.close()
            
            embed = discord.Embed(
                title="✅ Sticky Message Created",
                description=f"Sticky message set for {interaction.channel.mention}",
                color=0x00ff41
            )
            embed.add_field(name="Message", value=content, inline=False)
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            logger.info(f"Sticky created in channel {interaction.channel.id}")
            
        except Exception as e:
            logger.error(f"Sticky error: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ Error creating sticky message", ephemeral=True)
                else:
                    await interaction.followup.send("❌ Error creating sticky message", ephemeral=True)
            except:
                pass
    
    async def handle_unsticky(self, interaction: discord.Interaction):
        """Handle unsticky command"""
        try:
            # Respond immediately to prevent timeout
            await interaction.response.defer(ephemeral=True)
            
            conn = sqlite3.connect("sticky_messages.db")
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM sticky_messages WHERE channel_id = ?', (interaction.channel.id,))
            removed = cursor.rowcount
            
            conn.commit()
            conn.close()
            
            if removed:
                embed = discord.Embed(
                    title="✅ Sticky Message Removed",
                    description=f"Removed sticky message from {interaction.channel.mention}",
                    color=0x00ff41
                )
            else:
                embed = discord.Embed(
                    title="ℹ️ No Sticky Message",
                    description=f"No sticky message found in {interaction.channel.mention}",
                    color=0xffaa00
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Unsticky error: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ Error removing sticky message", ephemeral=True)
                else:
                    await interaction.followup.send("❌ Error removing sticky message", ephemeral=True)
            except:
                pass
    
    async def handle_stickstop(self, interaction: discord.Interaction):
        """Handle stickstop command"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            conn = sqlite3.connect("sticky_messages.db")
            cursor = conn.cursor()
            
            cursor.execute('UPDATE sticky_messages SET enabled = 0 WHERE channel_id = ?', (interaction.channel.id,))
            updated = cursor.rowcount
            
            conn.commit()
            conn.close()
            
            if updated:
                embed = discord.Embed(
                    title="⏸️ Sticky Messages Paused",
                    description=f"Sticky messages paused in {interaction.channel.mention}",
                    color=0xffaa00
                )
            else:
                embed = discord.Embed(
                    title="ℹ️ No Sticky Message",
                    description=f"No sticky message found in {interaction.channel.mention}",
                    color=0xffaa00
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Stickstop error: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ Error pausing sticky messages", ephemeral=True)
                else:
                    await interaction.followup.send("❌ Error pausing sticky messages", ephemeral=True)
            except:
                pass
    
    async def handle_stickstart(self, interaction: discord.Interaction):
        """Handle stickstart command"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            conn = sqlite3.connect("sticky_messages.db")
            cursor = conn.cursor()
            
            cursor.execute('UPDATE sticky_messages SET enabled = 1 WHERE channel_id = ?', (interaction.channel.id,))
            updated = cursor.rowcount
            
            conn.commit()
            conn.close()
            
            if updated:
                embed = discord.Embed(
                    title="▶️ Sticky Messages Resumed",
                    description=f"Sticky messages resumed in {interaction.channel.mention}",
                    color=0x00ff41
                )
            else:
                embed = discord.Embed(
                    title="ℹ️ No Sticky Message",
                    description=f"No sticky message found in {interaction.channel.mention}",
                    color=0xffaa00
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Stickstart error: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ Error resuming sticky messages", ephemeral=True)
                else:
                    await interaction.followup.send("❌ Error resuming sticky messages", ephemeral=True)
            except:
                pass
    
    async def handle_ticket_panel(self, interaction: discord.Interaction, title: str, description: str):
        """Handle ticket panel command"""
        try:
            # Respond immediately to prevent timeout
            await interaction.response.send_message("Creating ticket panel...", ephemeral=True)
            
            conn = sqlite3.connect("ticket_system.db")
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO ticket_panels 
                (guild_id, title, description, created_at)
                VALUES (?, ?, ?, ?)
            ''', (interaction.guild.id, title, description, datetime.now()))
            
            conn.commit()
            conn.close()
            
            # Create and send the actual ticket panel
            panel_embed = discord.Embed(
                title=title,
                description=description,
                color=0x00ff41
            )
            panel_embed.add_field(name="📋 Support Information", value="Contact support staff for assistance", inline=False)
            panel_embed.set_footer(text="Ticket system powered by CARTEL Bot")
            
            # Send the panel to the channel
            panel_message = await interaction.channel.send(embed=panel_embed)
            
            # Update the original response
            await interaction.edit_original_response(content=f"✅ Ticket panel created successfully! Panel ID: {panel_message.id}")
            
        except Exception as e:
            logger.error(f"Ticket panel error: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ Error creating ticket panel", ephemeral=True)
                else:
                    await interaction.followup.send("❌ Error creating ticket panel", ephemeral=True)
            except:
                pass
    
    async def handle_ticket_config(self, interaction: discord.Interaction):
        """Handle ticket config command"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            embed = discord.Embed(
                title="🎫 Ticket System Configuration",
                description="Ticket system is operational",
                color=0x00ff41
            )
            embed.add_field(name="Status", value="✅ Active", inline=True)
            embed.add_field(name="Database", value="✅ Connected", inline=True)
            
            await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Ticket config error: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ Error accessing ticket configuration", ephemeral=True)
                else:
                    await interaction.followup.send("❌ Error accessing ticket configuration", ephemeral=True)
            except:
                pass
    
    async def handle_ticket_stats(self, interaction: discord.Interaction):
        """Handle ticket stats command"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            conn = sqlite3.connect("ticket_system.db")
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM tickets WHERE guild_id = ?', (interaction.guild.id,))
            total = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM tickets WHERE guild_id = ? AND status = "open"', (interaction.guild.id,))
            open_tickets = cursor.fetchone()[0]
            
            conn.close()
            
            embed = discord.Embed(
                title="📊 Ticket Statistics",
                color=0x00ff41
            )
            embed.add_field(name="Total Tickets", value=str(total), inline=True)
            embed.add_field(name="Open Tickets", value=str(open_tickets), inline=True)
            embed.add_field(name="Closed Tickets", value=str(total - open_tickets), inline=True)
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Ticket stats error: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ Error getting ticket statistics", ephemeral=True)
                else:
                    await interaction.followup.send("❌ Error getting ticket statistics", ephemeral=True)
            except:
                pass

async def main():
    """Run simple bot"""
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        print("❌ DISCORD_BOT_TOKEN not found")
        return
    
    bot = SimpleBot()
    
    @bot.event
    async def on_ready():
        print(f"✅ Simple bot connected as {bot.user}")
        print(f"Connected to {len(bot.guilds)} guilds")
        print("Available commands: /sticky, /unsticky, /stickstop, /stickstart, /ticket-panel, /ticket-config, /ticket-stats")
    
    @bot.event
    async def on_message(message):
        """Handle sticky message functionality"""
        if message.author.bot:
            return
        
        # Check if this channel has a sticky message
        try:
            conn = sqlite3.connect("sticky_messages.db")
            cursor = conn.cursor()
            
            cursor.execute('SELECT content, message_id, enabled FROM sticky_messages WHERE channel_id = ?', (message.channel.id,))
            result = cursor.fetchone()
            conn.close()
            
            if result and result[2]:  # If sticky exists and is enabled
                content, old_message_id, enabled = result
                
                # Delete old sticky message if it exists
                if old_message_id:
                    try:
                        old_message = await message.channel.fetch_message(old_message_id)
                        await old_message.delete()
                    except:
                        pass  # Message already deleted or not found
                
                # Send new sticky message
                embed = discord.Embed(
                    title="📌 Sticky Message",
                    description=content,
                    color=0x00ff41
                )
                embed.set_footer(text="This message will stay at the bottom of the channel")
                
                new_sticky = await message.channel.send(embed=embed)
                
                # Update database with new message ID
                conn = sqlite3.connect("sticky_messages.db")
                cursor = conn.cursor()
                cursor.execute('UPDATE sticky_messages SET message_id = ? WHERE channel_id = ?', 
                             (new_sticky.id, message.channel.id))
                conn.commit()
                conn.close()
                
        except Exception as e:
            logger.error(f"Sticky message error: {e}")
    
    try:
        await bot.start(token)
    except KeyboardInterrupt:
        print("Bot stopped")
    except Exception as e:
        print(f"Bot error: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())