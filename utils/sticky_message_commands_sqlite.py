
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
    """SQLite-based sticky message system"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db_path = STICKY_DB_PATH
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sticky_messages (
                    channel_id INTEGER PRIMARY KEY,
                    guild_id INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    message_id INTEGER,
                    enabled BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_sticky_guild_id ON sticky_messages(guild_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_sticky_enabled ON sticky_messages(enabled)')
            
            conn.commit()
            conn.close()
            logger.info("SQLite sticky messages database initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing sticky messages database: {e}")
    
    async def create_sticky_message(self, channel: discord.TextChannel, content: str) -> Tuple[Optional[discord.Message], str]:
        """Create a sticky message in the channel"""
        try:
            # Remove any existing sticky message in this channel
            await self.remove_sticky_message(channel)
            
            # Create styled embed
            embed = discord.Embed(
                description=content,
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add time-based emoji
            current_hour = datetime.now().hour
            if 6 <= current_hour < 12:
                time_emoji = "🌅"
            elif 12 <= current_hour < 18:
                time_emoji = "☀️"
            elif 18 <= current_hour < 22:
                time_emoji = "🌆"
            else:
                time_emoji = "🌙"
            
            embed.title = f"{time_emoji} Sticky Message"
            
            # Set server info if available
            if channel.guild.banner:
                embed.set_image(url=channel.guild.banner.url)
            if channel.guild.icon:
                embed.set_thumbnail(url=channel.guild.icon.url)
            
            embed.set_footer(
                text=f"Sticky in #{channel.name} • Will repost automatically",
                icon_url=channel.guild.icon.url if channel.guild.icon else None
            )
            
            # Send the sticky message
            sticky_msg = await channel.send(embed=embed)
            
            # Store in database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO sticky_messages 
                (channel_id, guild_id, content, message_id, enabled, updated_at)
                VALUES (?, ?, ?, ?, 1, ?)
            ''', (channel.id, channel.guild.id, content, sticky_msg.id, datetime.now(timezone.utc)))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Created sticky message {sticky_msg.id} in channel {channel.id}")
            return sticky_msg, "Sticky message created successfully!"
            
        except Exception as e:
            logger.error(f"Error creating sticky message: {e}")
            return None, f"Failed to create sticky message: {e}"
    
    async def remove_sticky_message(self, channel: discord.TextChannel) -> int:
        """Remove sticky message from channel"""
        try:
            removed_count = 0
            
            # Get sticky message info from database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT message_id FROM sticky_messages WHERE channel_id = ?', (channel.id,))
            result = cursor.fetchone()
            
            if result:
                message_id = result[0]
                
                # Try to delete the message
                try:
                    if message_id:
                        old_message = await channel.fetch_message(message_id)
                        await old_message.delete()
                        removed_count += 1
                except (discord.NotFound, discord.HTTPException):
                    pass  # Message already deleted
                
                # Remove from database
                cursor.execute('DELETE FROM sticky_messages WHERE channel_id = ?', (channel.id,))
                conn.commit()
            
            # Also scan for recent bot sticky messages
            try:
                async for msg in channel.history(limit=50):
                    if (msg.author.id == self.bot.user.id and 
                        msg.embeds and 
                        len(msg.embeds) > 0 and 
                        msg.embeds[0].title and 
                        "Sticky Message" in msg.embeds[0].title):
                        try:
                            await msg.delete()
                            removed_count += 1
                        except:
                            pass
            except:
                pass
            
            conn.close()
            return removed_count
            
        except Exception as e:
            logger.error(f"Error removing sticky message: {e}")
            return 0
    
    async def toggle_sticky_message(self, channel: discord.TextChannel, enabled: bool) -> bool:
        """Enable or disable sticky message"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('UPDATE sticky_messages SET enabled = ? WHERE channel_id = ?', (enabled, channel.id))
            conn.commit()
            
            affected_rows = cursor.rowcount
            conn.close()
            
            return affected_rows > 0
            
        except Exception as e:
            logger.error(f"Error toggling sticky message: {e}")
            return False
    
    async def get_guild_sticky_messages(self, guild: discord.Guild) -> List[dict]:
        """Get all sticky messages for a guild"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT channel_id, content, message_id, enabled, created_at, updated_at
                FROM sticky_messages 
                WHERE guild_id = ?
                ORDER BY created_at DESC
            ''', (guild.id,))
            
            results = cursor.fetchall()
            conn.close()
            
            sticky_messages = []
            for row in results:
                channel = guild.get_channel(row[0])
                if channel:
                    sticky_messages.append({
                        'channel': channel,
                        'content': row[1],
                        'message_id': row[2],
                        'enabled': bool(row[3]),
                        'created_at': row[4],
                        'updated_at': row[5]
                    })
            
            return sticky_messages
            
        except Exception as e:
            logger.error(f"Error getting guild sticky messages: {e}")
            return []
    
    async def handle_message_repost(self, message: discord.Message):
        """Handle message for sticky repost"""
        # Skip bot messages
        if message.author.bot:
            return
        
        # Skip if not in a guild
        if not message.guild:
            return
        
        try:
            # Check if this channel has a sticky message
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT content, message_id FROM sticky_messages 
                WHERE channel_id = ? AND enabled = 1
            ''', (message.channel.id,))
            
            result = cursor.fetchone()
            conn.close()
            
            if not result:
                return
            
            content, old_message_id = result
            
            # Wait a moment for the message to settle
            await asyncio.sleep(2)
            
            # Delete old sticky message
            if old_message_id:
                try:
                    old_sticky = await message.channel.fetch_message(old_message_id)
                    await old_sticky.delete()
                except (discord.NotFound, discord.HTTPException):
                    pass
            
            # Create new styled sticky message
            embed = discord.Embed(
                description=content,
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add time-based emoji
            current_hour = datetime.now().hour
            if 6 <= current_hour < 12:
                time_emoji = "🌅"
            elif 12 <= current_hour < 18:
                time_emoji = "☀️"
            elif 18 <= current_hour < 22:
                time_emoji = "🌆"
            else:
                time_emoji = "🌙"
            
            embed.title = f"{time_emoji} Sticky Message"
            
            # Set server styling
            if message.guild.banner:
                embed.set_image(url=message.guild.banner.url)
            if message.guild.icon:
                embed.set_thumbnail(url=message.guild.icon.url)
            
            # Safe channel name handling
            channel_name = getattr(message.channel, 'name', 'Unknown Channel')
            embed.set_footer(
                text=f"Sticky in #{channel_name} • Will repost automatically",
                icon_url=message.guild.icon.url if message.guild.icon else None
            )
            
            # Send new sticky message
            new_sticky = await message.channel.send(embed=embed)
            
            # Update database with new message ID
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE sticky_messages 
                SET message_id = ?, updated_at = ?
                WHERE channel_id = ?
            ''', (new_sticky.id, datetime.now(timezone.utc), message.channel.id))
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error handling sticky message repost in {message.channel.id}: {e}")


class StickyCommands(commands.Cog):
    """Sticky message commands cog"""
    
    def __init__(self, bot):
        self.bot = bot
        self.sticky_system = StickyMessageSystem(bot)
        
        # Register commands directly to bot tree
        self._register_commands()
    
    def _register_commands(self):
        """Register sticky commands to bot tree"""
        
        @self.bot.tree.command(name="sticky", description="📌 Create a sticky message that will repost automatically")
        @discord.app_commands.describe(message="The message to stick to the channel")
        @discord.app_commands.default_permissions(manage_messages=True)
        async def sticky_command(interaction: discord.Interaction, message: str):
            """Create a sticky message"""
            if not interaction.guild:
                await interaction.response.send_message("❌ This command can only be used in a server!", ephemeral=True)
                return

            if not hasattr(interaction.user, 'guild_permissions') or not interaction.user.guild_permissions.manage_messages:
                await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
                return

            await interaction.response.defer()

            # Ensure we have a text channel
            if not isinstance(interaction.channel, discord.TextChannel):
                await interaction.followup.send("❌ Sticky messages can only be created in text channels!", ephemeral=True)
                return

            sticky_msg, result = await self.sticky_system.create_sticky_message(interaction.channel, message)
            
            if sticky_msg:
                channel_mention = getattr(interaction.channel, 'mention', '#unknown-channel')
                embed = discord.Embed(
                    title="✅ Sticky Message Created",
                    description=f"Successfully created sticky message in {channel_mention}",
                    color=discord.Color.green()
                )
                embed.add_field(name="Content Preview", value=message[:100] + ("..." if len(message) > 100 else ""), inline=False)
                embed.add_field(name="Message ID", value=f"`{sticky_msg.id}`", inline=True)
            else:
                embed = discord.Embed(
                    title="❌ Failed to Create Sticky Message",
                    description=result,
                    color=discord.Color.red()
                )

            await interaction.followup.send(embed=embed, ephemeral=True)

        @self.bot.tree.command(name="unstick", description="📌 Remove the sticky message from this channel")
        @discord.app_commands.default_permissions(manage_messages=True)
        async def unstick_command(interaction: discord.Interaction):
            """Remove sticky message from channel"""
            if not interaction.guild:
                await interaction.response.send_message("❌ This command can only be used in a server!", ephemeral=True)
                return

            if not hasattr(interaction.user, 'guild_permissions') or not interaction.user.guild_permissions.manage_messages:
                await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
                return

            await interaction.response.defer(ephemeral=True)

            # Ensure we have a text channel
            if not isinstance(interaction.channel, discord.TextChannel):
                await interaction.followup.send("❌ Sticky messages can only be removed from text channels!", ephemeral=True)
                return

            removed_count = await self.sticky_system.remove_sticky_message(interaction.channel)
            
            if removed_count > 0:
                embed = discord.Embed(
                    title="✅ Sticky Message Removed",
                    description=f"Removed {removed_count} sticky message(s) from {getattr(interaction.channel, 'mention', '#unknown-channel')}",
                    color=discord.Color.green()
                )
            else:
                embed = discord.Embed(
                    title="ℹ️ No Sticky Messages",
                    description=f"No sticky messages found in {getattr(interaction.channel, 'mention', '#unknown-channel')}",
                    color=discord.Color.blue()
                )

            await interaction.followup.send(embed=embed, ephemeral=True)

        @self.bot.tree.command(name="stickstop", description="📌 Temporarily disable sticky message reposting")
        @discord.app_commands.default_permissions(manage_messages=True)
        async def stickstop_command(interaction: discord.Interaction):
            """Disable sticky message reposting"""
            if not interaction.guild or not hasattr(interaction.user, 'guild_permissions') or not interaction.user.guild_permissions.manage_messages:
                await interaction.response.send_message("❌ You need **Manage Messages** permission!", ephemeral=True)
                return

            # Ensure we have a text channel
            if not isinstance(interaction.channel, discord.TextChannel):
                await interaction.response.send_message("❌ Sticky commands can only be used in text channels!", ephemeral=True)
                return

            success = await self.sticky_system.toggle_sticky_message(interaction.channel, False)
            if success:
                await interaction.response.send_message("⏸️ Sticky message reposting disabled!", ephemeral=True)
            else:
                await interaction.response.send_message("❌ No sticky message found in this channel.", ephemeral=True)

        @self.bot.tree.command(name="stickstart", description="📌 Re-enable sticky message reposting")
        @discord.app_commands.default_permissions(manage_messages=True)
        async def stickstart_command(interaction: discord.Interaction):
            """Enable sticky message reposting"""
            if not interaction.guild or not hasattr(interaction.user, 'guild_permissions') or not interaction.user.guild_permissions.manage_messages:
                await interaction.response.send_message("❌ You need **Manage Messages** permission!", ephemeral=True)
                return

            # Ensure we have a text channel
            if not isinstance(interaction.channel, discord.TextChannel):
                await interaction.response.send_message("❌ Sticky commands can only be used in text channels!", ephemeral=True)
                return

            success = await self.sticky_system.toggle_sticky_message(interaction.channel, True)
            if success:
                await interaction.response.send_message("▶️ Sticky message reposting enabled!", ephemeral=True)
            else:
                await interaction.response.send_message("❌ No sticky message found in this channel.", ephemeral=True)

        @self.bot.tree.command(name="getstickies", description="📌 View all sticky messages in this server")
        @discord.app_commands.default_permissions(manage_messages=True)
        async def getstickies_command(interaction: discord.Interaction):
            """List all sticky messages"""
            if not interaction.guild or not hasattr(interaction.user, 'guild_permissions') or not interaction.user.guild_permissions.manage_messages:
                await interaction.response.send_message("❌ You need **Manage Messages** permission!", ephemeral=True)
                return

            await interaction.response.defer(ephemeral=True)

            sticky_messages = await self.sticky_system.get_guild_sticky_messages(interaction.guild)
            
            if not sticky_messages:
                embed = discord.Embed(
                    title="📌 No Sticky Messages",
                    description="No sticky messages found in this server.",
                    color=discord.Color.blue()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            embed = discord.Embed(
                title="📌 Sticky Messages",
                description=f"Found {len(sticky_messages)} sticky message(s) in this server",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )

            for i, sticky in enumerate(sticky_messages[:10]):  # Limit to 10
                status = "🟢 Enabled" if sticky['enabled'] else "🔴 Disabled"
                preview = sticky['content'][:50] + ("..." if len(sticky['content']) > 50 else "")
                
                embed.add_field(
                    name=f"#{sticky['channel'].name} {status}",
                    value=f"**Content:** {preview}\n**Message ID:** `{sticky['message_id']}`",
                    inline=False
                )

            if len(sticky_messages) > 10:
                embed.set_footer(text=f"Showing first 10 of {len(sticky_messages)} sticky messages")

            await interaction.followup.send(embed=embed, ephemeral=True)

        logger.info("✅ Sticky message commands registered successfully")

    @commands.Cog.listener()
    async def on_message(self, message):
        """Handle message for sticky repost"""
        await self.sticky_system.handle_message_repost(message)
