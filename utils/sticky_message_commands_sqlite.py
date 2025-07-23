#!/usr/bin/env python3
"""
SQLite-Based Sticky Message System
Completely eliminates PostgreSQL dict adaptation issues
"""

import asyncio
import logging
import os
import sqlite3
from datetime import datetime, timezone
from typing import Optional, Tuple, List
import discord
from discord.ext import commands

logger = logging.getLogger(__name__)

# Use SQLite for sticky messages to avoid PostgreSQL issues
STICKY_DB_PATH = "sticky_messages.db"

class StickyMessageSystem:
    def __init__(self, bot):
        self.bot = bot
        self.init_database()

    def init_database(self):
        """Initialize SQLite sticky message database"""
        try:
            conn = sqlite3.connect(STICKY_DB_PATH)
            cur = conn.cursor()

            # Create sticky messages table with simple structure
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sticky_messages (
                    channel_id INTEGER PRIMARY KEY,
                    content TEXT NOT NULL,
                    message_id INTEGER,
                    guild_id INTEGER NOT NULL,
                    enabled INTEGER DEFAULT 1,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            logger.info("✅ SQLite sticky message database initialized successfully")

        except Exception as e:
            logger.error(f"Error initializing SQLite sticky message database: {e}")
        finally:
            if 'conn' in locals():
                conn.close()

    def get_time_emoji(self) -> str:
        """Get time-appropriate emoji"""
        current_hour = datetime.now().hour
        return "<:daytime:1396940729879756850>" if 6 <= current_hour < 18 else "<:nighttime:1396940719658369104>"

    def get_time_embed_color(self) -> int:
        """Get time-appropriate embed color"""
        current_hour = datetime.now().hour
        return 0xFFD700 if 6 <= current_hour < 18 else 0x4169E1

    async def create_sticky_message(self, channel: discord.TextChannel, content: str) -> bool:
        """Create a new sticky message"""
        try:
            # Create embed
            embed = discord.Embed(
                title=f"{self.get_time_emoji()} Sticky Message",
                description=content,
                color=self.get_time_embed_color(),
                timestamp=datetime.now(timezone.utc)
            )
            embed.set_footer(text=f"Sticky in #{channel.name} • Will repost automatically")

            # Send the sticky message
            sticky_msg = await channel.send(embed=embed)

            # Save to SQLite database
            conn = sqlite3.connect(STICKY_DB_PATH)
            cur = conn.cursor()

            # Insert or update sticky message
            cur.execute("""
                INSERT OR REPLACE INTO sticky_messages 
                (channel_id, guild_id, content, message_id, enabled, updated_at)
                VALUES (?, ?, ?, ?, 1, ?)
            """, (channel.id, channel.guild.id, content, sticky_msg.id, datetime.now(timezone.utc).isoformat()))
            
            conn.commit()
            conn.close()

            logger.info(f"✅ Created sticky message in #{channel.name} (ID: {sticky_msg.id})")
            return True

        except Exception as e:
            logger.error(f"❌ Error creating sticky message: {e}")
            return False

    async def handle_message_for_sticky_repost(self, message: discord.Message):
        """Handle messages to check if sticky message needs reposting"""
        if message.author.bot:
            return

        try:
            conn = sqlite3.connect(STICKY_DB_PATH)
            cur = conn.cursor()

            # Check if channel has an active sticky message
            cur.execute("""
                SELECT content, message_id FROM sticky_messages 
                WHERE channel_id = ? AND enabled = 1
            """, (message.channel.id,))
            
            result = cur.fetchone()
            conn.close()

            if not result:
                return

            content, old_message_id = result

            # Delete old sticky message if it exists
            if old_message_id:
                try:
                    old_message = await message.channel.fetch_message(old_message_id)
                    await old_message.delete()
                except:
                    pass  # Message already deleted or doesn't exist

            # Create new sticky message embed
            embed = discord.Embed(
                title=f"{self.get_time_emoji()} Sticky Message",
                description=content,
                color=self.get_time_embed_color(),
                timestamp=datetime.now(timezone.utc)
            )
            embed.set_footer(text=f"Sticky in #{getattr(message.channel, 'name', 'DM')} • Will repost automatically")

            # Send new sticky message
            new_sticky = await message.channel.send(embed=embed)

            # Update database with new message ID
            conn = sqlite3.connect(STICKY_DB_PATH)
            cur = conn.cursor()
            cur.execute("""
                UPDATE sticky_messages 
                SET message_id = ?, updated_at = ?
                WHERE channel_id = ?
            """, (new_sticky.id, datetime.now(timezone.utc).isoformat(), message.channel.id))
            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"Error handling sticky message repost: {e}")

    async def remove_sticky_message(self, channel: discord.TextChannel) -> bool:
        """Remove sticky message from a channel"""
        try:
            conn = sqlite3.connect(STICKY_DB_PATH)
            cur = conn.cursor()

            # Get current sticky message
            cur.execute("""
                SELECT message_id FROM sticky_messages 
                WHERE channel_id = ? AND enabled = 1
            """, (channel.id,))
            
            result = cur.fetchone()
            
            if result:
                message_id = result[0]
                # Try to delete the message
                try:
                    message = await channel.fetch_message(message_id)
                    await message.delete()
                except:
                    pass  # Message already deleted

            # Remove from database
            cur.execute("DELETE FROM sticky_messages WHERE channel_id = ?", (channel.id,))
            conn.commit()
            conn.close()

            logger.info(f"✅ Removed sticky message from #{channel.name}")
            return True

        except Exception as e:
            logger.error(f"Error removing sticky message: {e}")
            return False

    async def toggle_sticky_message(self, channel: discord.TextChannel, enabled: bool) -> bool:
        """Enable or disable sticky message in a channel"""
        try:
            conn = sqlite3.connect(STICKY_DB_PATH)
            cur = conn.cursor()

            cur.execute("""
                UPDATE sticky_messages 
                SET enabled = ?, updated_at = ?
                WHERE channel_id = ?
            """, (1 if enabled else 0, datetime.now(timezone.utc).isoformat(), channel.id))
            
            conn.commit()
            conn.close()

            status = "enabled" if enabled else "disabled"
            logger.info(f"✅ Sticky message {status} in #{channel.name}")
            return True

        except Exception as e:
            logger.error(f"Error toggling sticky message: {e}")
            return False

    async def get_guild_sticky_messages(self, guild: discord.Guild) -> List[Tuple]:
        """Get all sticky messages for a guild"""
        try:
            conn = sqlite3.connect(STICKY_DB_PATH)
            cur = conn.cursor()

            cur.execute("""
                SELECT channel_id, content, enabled, created_at 
                FROM sticky_messages 
                WHERE guild_id = ?
                ORDER BY created_at DESC
            """, (guild.id,))
            
            results = cur.fetchall()
            conn.close()
            
            return results

        except Exception as e:
            logger.error(f"Error getting guild sticky messages: {e}")
            return []

# Command implementations - using bot.tree.command syntax
def setup_sticky_commands(bot):
    """Setup sticky commands using bot.tree.command syntax"""
    
    sticky_system = StickyMessageSystem(bot)

    @bot.tree.command(name="sticky", description="Create a sticky message that will repost automatically")
    async def sticky_command(interaction: discord.Interaction, content: str):
        """Create a sticky message"""
        try:
            success = await sticky_system.create_sticky_message(interaction.channel, content)
            if success:
                await interaction.response.send_message("✅ Sticky message created successfully!", ephemeral=True)
            else:
                await interaction.response.send_message("❌ Failed to create sticky message. Please try again.", ephemeral=True)
        except Exception as e:
            logger.error(f"Error in sticky command: {e}")
            await interaction.response.send_message("❌ An error occurred while creating the sticky message.", ephemeral=True)

    @bot.tree.command(name="unstick", description="Remove the sticky message from this channel")
    async def unstick_command(interaction: discord.Interaction):
        """Remove sticky message"""
        try:
            success = await sticky_system.remove_sticky_message(interaction.channel)
            if success:
                await interaction.response.send_message("✅ Sticky message removed successfully!", ephemeral=True)
            else:
                await interaction.response.send_message("❌ No sticky message found in this channel.", ephemeral=True)
        except Exception as e:
            logger.error(f"Error in unstick command: {e}")
            await interaction.response.send_message("❌ An error occurred while removing the sticky message.", ephemeral=True)

    @bot.tree.command(name="stickstop", description="Disable sticky message reposting without removing it")
    async def stickstop_command(interaction: discord.Interaction):
        """Disable sticky message"""
        try:
            success = await sticky_system.toggle_sticky_message(interaction.channel, False)
            if success:
                await interaction.response.send_message("✅ Sticky message disabled!", ephemeral=True)
            else:
                await interaction.response.send_message("❌ No sticky message found in this channel.", ephemeral=True)
        except Exception as e:
            logger.error(f"Error in stickstop command: {e}")
            await interaction.response.send_message("❌ An error occurred while disabling the sticky message.", ephemeral=True)

    @bot.tree.command(name="stickstart", description="Re-enable sticky message reposting")
    async def stickstart_command(interaction: discord.Interaction):
        """Enable sticky message"""
        try:
            success = await sticky_system.toggle_sticky_message(interaction.channel, True)
            if success:
                await interaction.response.send_message("✅ Sticky message enabled!", ephemeral=True)
            else:
                await interaction.response.send_message("❌ No sticky message found in this channel.", ephemeral=True)
        except Exception as e:
            logger.error(f"Error in stickstart command: {e}")
            await interaction.response.send_message("❌ An error occurred while enabling the sticky message.", ephemeral=True)

    @bot.tree.command(name="getstickies", description="View all sticky messages in this server")
    async def getstickies_command(interaction: discord.Interaction):
        """List all sticky messages"""
        try:
            sticky_messages = await sticky_system.get_guild_sticky_messages(interaction.guild)
            
            if not sticky_messages:
                await ctx.respond("No sticky messages found in this server.", ephemeral=True)
                return

            embed = discord.Embed(
                title="📌 Sticky Messages",
                color=0x3498db,
                timestamp=datetime.now(timezone.utc)
            )

            for channel_id, content, enabled, created_at in sticky_messages:
                try:
                    channel = self.bot.get_channel(channel_id)
                    channel_name = f"#{channel.name}" if channel else f"Channel ID: {channel_id}"
                    status = "✅ Enabled" if enabled else "❌ Disabled"
                    
                    # Truncate content if too long
                    display_content = content[:100] + "..." if len(content) > 100 else content
                    
                    embed.add_field(
                        name=f"{channel_name} - {status}",
                        value=f"`{display_content}`\nCreated: {created_at[:10]}",
                        inline=False
                    )
                except Exception as e:
                    logger.error(f"Error formatting sticky message: {e}")

            await ctx.respond(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in getstickies command: {e}")
            await ctx.respond("❌ An error occurred while retrieving sticky messages.", ephemeral=True)

    @commands.Cog.listener()
    async def on_message(self, message):
        """Handle message events for sticky reposting"""
        if message.author.bot:
            return
            
        await self.sticky_system.handle_message_for_sticky_repost(message)

def setup(bot):
    bot.add_cog(StickyCommands(bot))