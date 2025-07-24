#!/usr/bin/env python3
"""
Force Complete Command Sync - Use new bot credentials to bypass rate limits
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Bot setup with fresh credentials
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix='!force_', intents=intents, help_command=None)

@bot.event
async def on_ready():
    logger.info(f'✅ Force sync bot connected as {bot.user}')
    
    # Register core sticky and ticket commands
    @bot.tree.command(name="sticky", description="Create a sticky message in this channel")
    @app_commands.describe(message="The message to make sticky")
    async def sticky(interaction: discord.Interaction, message: str):
        """Create sticky message"""
        try:
            import sqlite3
            from datetime import datetime, timezone
            
            # Initialize database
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
            
            # Insert sticky message
            cursor.execute('''
                INSERT OR REPLACE INTO sticky_messages 
                (channel_id, guild_id, content, enabled, created_at)
                VALUES (?, ?, ?, 1, ?)
            ''', (interaction.channel.id, interaction.guild.id, message, datetime.now(timezone.utc)))
            
            conn.commit()
            conn.close()
            
            embed = discord.Embed(
                title="✅ Sticky Message Created",
                description=f"Sticky message set for {interaction.channel.mention}",
                color=0x00ff41
            )
            embed.add_field(name="Message", value=message, inline=False)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"Sticky created in channel {interaction.channel.id} by {interaction.user.id}")
            
        except Exception as e:
            logger.error(f"Sticky command error: {e}")
            await interaction.response.send_message("❌ Error creating sticky message", ephemeral=True)
    
    @bot.tree.command(name="unsticky", description="Remove sticky message from this channel")
    async def unsticky(interaction: discord.Interaction):
        """Remove sticky message"""
        try:
            import sqlite3
            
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
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"Unsticky executed in channel {interaction.channel.id} by {interaction.user.id}")
            
        except Exception as e:
            logger.error(f"Unsticky command error: {e}")
            await interaction.response.send_message("❌ Error removing sticky message", ephemeral=True)
    
    @bot.tree.command(name="ticket-panel", description="Create a ticket support panel")
    @app_commands.describe(title="Panel title", description="Panel description")
    async def ticket_panel(interaction: discord.Interaction, title: str = "🎫 Support Tickets", description: str = "Create a support ticket for assistance."):
        """Create ticket panel"""
        try:
            import sqlite3
            from datetime import datetime
            
            # Initialize database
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
            
            # Insert panel config
            cursor.execute('''
                INSERT OR REPLACE INTO ticket_panels 
                (guild_id, title, description, created_at)
                VALUES (?, ?, ?, ?)
            ''', (interaction.guild.id, title, description, datetime.now()))
            
            conn.commit()
            conn.close()
            
            embed = discord.Embed(
                title="✅ Ticket Panel Created",
                description="Ticket support panel configured successfully",
                color=0x00ff41
            )
            embed.add_field(name="Title", value=title, inline=False)
            embed.add_field(name="Description", value=description, inline=False)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"Ticket panel created for guild {interaction.guild.id} by {interaction.user.id}")
            
        except Exception as e:
            logger.error(f"Ticket panel error: {e}")
            await interaction.response.send_message("❌ Error creating ticket panel", ephemeral=True)
    
    # Immediate sync attempt
    try:
        main_guild_id = 872042429472178208  # CARTEL guild ID
        guild = bot.get_guild(main_guild_id)
        if guild:
            logger.info(f"Syncing commands to guild: {guild.name}")
            synced = await bot.tree.sync(guild=guild)
            logger.info(f"✅ Guild sync successful: {len(synced)} commands")
            print(f"SUCCESS: {len(synced)} commands synced to {guild.name}")
            for cmd in synced:
                print(f"  - /{cmd.name}: {cmd.description}")
        else:
            # Try global sync as fallback
            synced = await bot.tree.sync()
            logger.info(f"✅ Global sync successful: {len(synced)} commands")
            print(f"SUCCESS: {len(synced)} commands synced globally")
    except Exception as e:
        logger.error(f"Sync failed: {e}")
        print(f"Sync failed but bot is ready: {e}")

async def main():
    """Run force sync"""
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        print("❌ DISCORD_BOT_TOKEN not found")
        return
    
    print("🚀 Starting force command sync...")
    
    try:
        async with bot:
            await bot.start(token)
    except KeyboardInterrupt:
        print("Force sync stopped")
    except Exception as e:
        print(f"Force sync error: {e}")

if __name__ == "__main__":
    asyncio.run(main())