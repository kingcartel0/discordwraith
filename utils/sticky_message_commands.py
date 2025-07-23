#!/usr/bin/env python3
"""
Enhanced Sticky Message System with Database Persistence
Automatically reposts messages to keep them at the bottom of channels
"""

import asyncio
import logging
import os
import psycopg2
import json
from datetime import datetime, timezone
from psycopg2.extras import Json
from typing import Optional, Tuple, List, Dict, Any
import discord
from discord.ext import commands

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv('DATABASE_URL')

class StickyMessageSystem:
    def __init__(self, bot):
        self.bot = bot
        self.init_database()

    def init_database(self):
        """Initialize sticky message database table"""
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            # Create sticky messages table with proper structure
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sticky_messages (
                    channel_id BIGINT PRIMARY KEY,
                    content TEXT NOT NULL,
                    embed_data TEXT,
                    message_id BIGINT,
                    guild_id BIGINT NOT NULL,
                    enabled BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Ensure embed_data column is TEXT type
            cur.execute("""
                ALTER TABLE sticky_messages 
                ALTER COLUMN embed_data TYPE TEXT
            """)
            
            conn.commit()

            # Create index for better performance
            cur.execute("CREATE INDEX IF NOT EXISTS idx_sticky_messages_guild_id ON sticky_messages(guild_id)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_sticky_messages_enabled ON sticky_messages(enabled)")

            conn.commit()
            conn.close()
            logger.info("Sticky message database initialized successfully")

        except Exception as e:
            logger.error(f"Error initializing sticky message database: {e}")
            # Ignore ALTER TABLE errors since the column might already be TEXT
            if 'conn' in locals() and conn:
                conn.close()

    def is_daytime(self):
        """Check if it's daytime (6 AM to 6 PM UTC)"""
        current_hour = datetime.now(timezone.utc).hour
        return 6 <= current_hour < 18

    def get_time_embed_color(self):
        """Get embed color based on time of day"""
        if self.is_daytime():
            return 0x87CEEB  # Sky blue for daytime
        else:
            return 0x2F3136  # Dark for nighttime

    def get_time_emoji(self):
        """Get time emoji based on current time"""
        if self.is_daytime():
            return "☀️"  # Sun for daytime
        else:
            return "🌙"  # Moon for nighttime

    async def create_sticky_message(self, guild_id: int, channel_id: int, content: str, embed_data=None, message_type="custom"):
        """Create a new sticky message"""
        try:
            # DELETE ALL existing sticky messages in this channel first
            await self.delete_all_sticky_messages_in_channel(guild_id, channel_id)

            # Get channel
            channel = self.bot.get_channel(channel_id)
            if not channel:
                return None, "Channel not found"

            # Create embed with time-based styling
            embed = discord.Embed(
                description=content,
                color=self.get_time_embed_color(),
                timestamp=datetime.now(timezone.utc)
            )

            # Add time emoji to title
            time_emoji = self.get_time_emoji()
            embed.title = f"{time_emoji} Sticky Message"

            # Set server banner as image if available
            guild = channel.guild
            if guild.banner:
                embed.set_image(url=guild.banner.url)

            # Set server icon as thumbnail
            if guild.icon:
                embed.set_thumbnail(url=guild.icon.url)

            embed.set_footer(
                text=f"Sticky in #{channel.name} • Will repost automatically",
                icon_url=guild.icon.url if guild.icon else None
            )

            # Send sticky message
            sticky_msg = await channel.send(embed=embed)

            # Save to database
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            # Create completely serialized embed data to avoid ANY dict types
            try:
                # Extract all embed properties as individual strings/numbers
                embed_title = str(embed.title) if embed.title else "Sticky Message"
                embed_desc = str(embed.description) if embed.description else str(content)
                embed_color = int(embed.color.value) if embed.color else 0x3498db
                embed_timestamp = embed.timestamp.isoformat() if embed.timestamp else datetime.now(timezone.utc).isoformat()
                footer_text = str(embed.footer.text) if embed.footer and embed.footer.text else f"Sticky in #{channel.name} • Will repost automatically"
                footer_icon = str(embed.footer.icon_url) if embed.footer and embed.footer.icon_url else ""
                thumbnail_url = str(embed.thumbnail.url) if embed.thumbnail and embed.thumbnail.url else ""
                image_url = str(embed.image.url) if embed.image and embed.image.url else ""
                
                # Create a simple string format instead of JSON
                embed_data_string = f"{embed_title}|{embed_desc}|{embed_color}|{embed_timestamp}|{footer_text}|{footer_icon}|{thumbnail_url}|{image_url}"
                
            except Exception as e:
                logger.error(f"Error processing embed properties: {e}")
                embed_data_string = f"Sticky Message|{content}|{0x3498db}|{datetime.now(timezone.utc).isoformat()}|Sticky in #{channel.name}||||"
            
            # Insert with all string parameters
            cur.execute("""
                INSERT INTO sticky_messages (channel_id, guild_id, content, message_id, embed_data, enabled)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (channel_id) DO UPDATE SET
                    content = EXCLUDED.content,
                    message_id = EXCLUDED.message_id,
                    embed_data = EXCLUDED.embed_data,
                    enabled = EXCLUDED.enabled,
                    updated_at = CURRENT_TIMESTAMP
            """, (str(channel_id), str(guild_id), str(content), str(sticky_msg.id), str(embed_data_string), str(True)))

            conn.commit()
            conn.close()

            return sticky_msg, "Success"

        except Exception as e:
            logger.error(f"Error creating sticky message: {e}")
            logger.exception("Full traceback for sticky message creation error:")
            if 'conn' in locals() and conn:
                try:
                    conn.close()
                except:
                    pass
            return None, f"Error: {e}"

    async def delete_all_sticky_messages_in_channel(self, guild_id: int, channel_id: int):
        """Delete ALL previous sticky messages in the channel to prevent spam"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                print(f"DEBUG: Channel {channel_id} not found")
                return

            print(f"DEBUG: Starting comprehensive sticky message cleanup for channel {channel_id}")

            # Method 1: Delete from database records
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("""
                SELECT message_id FROM sticky_messages 
                WHERE channel_id = %s AND guild_id = %s
            """, (channel_id, guild_id))

            sticky_message_ids = [row[0] for row in cur.fetchall() if row[0]]
            print(f"DEBUG: Found {len(sticky_message_ids)} sticky message IDs in database")

            # Delete all previous sticky messages from Discord
            deleted_count = 0
            for message_id in sticky_message_ids:
                try:
                    message = await channel.fetch_message(message_id)
                    if message and message.author.id == self.bot.user.id:
                        await message.delete()
                        deleted_count += 1
                        print(f"DEBUG: Deleted tracked sticky message {message_id}")
                except discord.NotFound:
                    print(f"DEBUG: Tracked sticky message {message_id} already deleted")
                except Exception as e:
                    print(f"DEBUG: Failed to delete tracked sticky message {message_id}: {e}")

            # Method 2: Scan recent messages for bot's sticky messages
            try:
                recent_messages = []
                async for msg in channel.history(limit=50):
                    if (msg.author.id == self.bot.user.id and 
                        msg.embeds and 
                        len(msg.embeds) > 0 and 
                        msg.embeds[0].title and 
                        "Sticky Message" in msg.embeds[0].title):
                        recent_messages.append(msg)

                print(f"DEBUG: Found {len(recent_messages)} recent bot sticky messages")

                for msg in recent_messages:
                    try:
                        await msg.delete()
                        deleted_count += 1
                        print(f"DEBUG: Deleted recent sticky message {msg.id}")
                    except Exception as e:
                        print(f"DEBUG: Failed to delete recent sticky message {msg.id}: {e}")

            except Exception as e:
                print(f"DEBUG: Error scanning recent messages: {e}")

            # Clear database records for this channel
            cur.execute("""
                DELETE FROM sticky_messages 
                WHERE channel_id = %s AND guild_id = %s
            """, (channel_id, guild_id))

            conn.commit()
            conn.close()

            print(f"DEBUG: Comprehensive cleanup complete - deleted {deleted_count} sticky messages in channel {channel_id}")

        except Exception as e:
            print(f"Error in comprehensive sticky message cleanup: {e}")

    async def stop_sticky_message(self, guild_id: int, channel_id: int):
        """Stop sticky message in channel"""
        try:
            # Get current sticky message
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("""
                SELECT message_id FROM sticky_messages 
                WHERE channel_id = %s AND guild_id = %s AND enabled = TRUE
            """, (channel_id, guild_id))

            result = cur.fetchone()

            if result:
                message_id = result[0]

                # Try to delete the sticky message
                if message_id:
                    try:
                        channel = self.bot.get_channel(channel_id)
                        if channel:
                            old_message = await channel.fetch_message(message_id)
                            await old_message.delete()
                    except discord.NotFound:
                        pass  # Message already deleted
                    except Exception as e:
                        logger.warning(f"Could not delete sticky message {message_id}: {e}")

                # Disable sticky message in database
                cur.execute("""
                    UPDATE sticky_messages 
                    SET enabled = FALSE, updated_at = CURRENT_TIMESTAMP 
                    WHERE channel_id = %s AND guild_id = %s
                """, (channel_id, guild_id))

                conn.commit()
                conn.close()
                return True

            conn.close()
            return False

        except Exception as e:
            logger.error(f"Error stopping sticky message: {e}")
            return False

    async def restart_sticky_message(self, guild_id: int, channel_id: int):
        """Restart a stopped sticky message using the previous message"""
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("""
                SELECT content, embed_data FROM sticky_messages 
                WHERE channel_id = %s AND guild_id = %s
            """, (channel_id, guild_id))

            result = cur.fetchone()
            conn.close()

            if result:
                content, embed_data = result
                return await self.create_sticky_message(guild_id, channel_id, content, embed_data)
            else:
                return None, "No previous sticky message found"

        except Exception as e:
            logger.error(f"Error restarting sticky message: {e}")
            return None, f"Error: {e}"

    async def remove_sticky_message(self, guild_id: int, channel_id: int):
        """Permanently remove sticky message from channel"""
        try:
            # Stop the sticky message first
            await self.stop_sticky_message(guild_id, channel_id)

            # Remove from database completely
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("""
                DELETE FROM sticky_messages 
                WHERE channel_id = %s AND guild_id = %s
            """, (channel_id, guild_id))

            conn.commit()
            conn.close()
            return True

        except Exception as e:
            logger.error(f"Error removing sticky message: {e}")
            return False

    async def handle_message_repost(self, message):
        """Handle reposting sticky message when new messages are sent"""
        try:
            # Skip if message is from bot or not in guild
            if message.author == self.bot.user or not message.guild:
                return

            # Check if this channel has an active sticky message
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("""
                SELECT content, embed_data, message_id 
                FROM sticky_messages 
                WHERE channel_id = %s AND enabled = TRUE
            """, (message.channel.id,))

            result = cur.fetchone()

            if not result:
                conn.close()
                return

            content, embed_data, old_message_id = result
            
            if embed_data is None:
                conn.close()
                return

            # Wait a moment to let the triggering message settle
            await asyncio.sleep(2)

            # Delete old sticky message if it exists
            if old_message_id:
                try:
                    old_sticky = await message.channel.fetch_message(old_message_id)
                    await old_sticky.delete()
                except discord.NotFound:
                    pass  # Message already deleted
                except Exception as e:
                    logger.warning(f"Could not delete old sticky message: {e}")

            # Parse embed data from string format (title|desc|color|timestamp|footer_text|footer_icon|thumbnail|image)
            try:
                if isinstance(embed_data, str) and "|" in embed_data:
                    parts = embed_data.split("|")
                    embed_title = parts[0] if len(parts) > 0 else "Sticky Message"
                    embed_desc = parts[1] if len(parts) > 1 else content
                    embed_color = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0x3498db
                    footer_text = parts[4] if len(parts) > 4 else f"Sticky in #{message.channel.name}"
                    footer_icon = parts[5] if len(parts) > 5 and parts[5] else None
                    thumbnail_url = parts[6] if len(parts) > 6 and parts[6] else None
                    image_url = parts[7] if len(parts) > 7 and parts[7] else None
                else:
                    # Fallback format
                    embed_title = "Sticky Message"
                    embed_desc = content
                    embed_color = 0x3498db
                    footer_text = f"Sticky in #{message.channel.name}"
                    footer_icon = None
                    thumbnail_url = None
                    image_url = None
                
                # Create embed from parsed data
                embed = discord.Embed(
                    title=embed_title,
                    description=embed_desc,
                    color=embed_color
                )
                
                # Add footer if available
                if footer_text:
                    embed.set_footer(text=footer_text, icon_url=footer_icon)
                    
                # Add thumbnail if available
                if thumbnail_url:
                    embed.set_thumbnail(url=thumbnail_url)
                    
                # Add image if available
                if image_url:
                    embed.set_image(url=image_url)
                    
            except Exception as e:
                logger.error(f"Error parsing embed data: {e}")
                # Create simple fallback embed
                embed = discord.Embed(
                    title="Sticky Message",
                    description=content,
                    color=0x3498db
                )

            # Update timestamp and time-based styling
            embed.timestamp = datetime.now(timezone.utc)
            embed.color = self.get_time_embed_color()

            # Update title with current time emoji
            time_emoji = self.get_time_emoji()
            embed.title = f"{time_emoji} Sticky Message"

            # Repost sticky message
            new_sticky = await message.channel.send(embed=embed)

            # Update message ID in database
            cur.execute("""
                UPDATE sticky_messages 
                SET message_id = %s, updated_at = CURRENT_TIMESTAMP 
                WHERE channel_id = %s
            """, (new_sticky.id, message.channel.id))

            conn.commit()
            conn.close()

            logger.info(f"Reposted sticky message in #{message.channel.name}")

        except Exception as e:
            logger.exception("Error in handle_message_repost")

def setup_sticky_commands(bot):
    """Setup sticky message slash commands"""

    sticky_system = StickyMessageSystem(bot)

    @bot.tree.command(name="sticky", description="📌 Create a sticky message that will repost automatically")
    @discord.app_commands.describe(message="The message to stick to the channel")
    @discord.app_commands.default_permissions(manage_messages=True)
    async def sticky_command(interaction: discord.Interaction, message: str):
        """Create a sticky message exactly like StickyBot.info"""
        # Check if in guild and has permissions - handle both Member and User types safely
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server!", ephemeral=True)
            return

        has_permissions = False
        if hasattr(interaction.user, 'guild_permissions') and interaction.user.guild_permissions:
            has_permissions = interaction.user.guild_permissions.manage_messages

        if not has_permissions:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return

        await interaction.response.defer()

        sticky_msg, result = await sticky_system.create_sticky_message(
            guild_id=interaction.guild.id,
            channel_id=interaction.channel.id,
            content=message
        )

        if sticky_msg:
            embed = discord.Embed(
                title="✅ Sticky Message Created",
                description=f"Sticky message has been set for {interaction.channel.mention}",
                color=discord.Color.green()
            )
            embed.add_field(
                name="📌 Message Content",
                value=message[:500] + ("..." if len(message) > 500 else ""),
                inline=False
            )
            embed.add_field(
                name="🔄 Auto-Repost",
                value="This message will automatically repost when new messages are sent in the channel.",
                inline=False
            )
            embed.set_footer(text="Use /unstick to remove the sticky message")
        else:
            embed = discord.Embed(
                title="❌ Failed to Create Sticky",
                description=f"Error: {result}",
                color=discord.Color.red()
            )

        await interaction.followup.send(embed=embed, ephemeral=True)

    @bot.tree.command(name="unstick", description="🗑️ Remove sticky message from the current channel")
    @discord.app_commands.default_permissions(manage_messages=True)
    async def unstick_command(interaction: discord.Interaction):
        """Remove sticky message from channel"""
        # Check permissions - handle both Member and User types safely
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server!", ephemeral=True)
            return

        has_permissions = False
        if hasattr(interaction.user, 'guild_permissions') and interaction.user.guild_permissions:
            has_permissions = interaction.user.guild_permissions.manage_messages

        if not has_permissions:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)

        channel_id = getattr(interaction.channel, 'id', None)
        if not channel_id:
            await interaction.followup.send("❌ Invalid channel context.", ephemeral=True)
            return

        success = await sticky_system.remove_sticky_message(interaction.guild.id, channel_id)

        if success:
            embed = discord.Embed(
                title="✅ Sticky Message Removed",
                description=f"Sticky message has been removed from {interaction.channel.mention}",
                color=discord.Color.green()
            )
        else:
            embed = discord.Embed(
                title="❌ No Sticky Message",
                description="There is no sticky message set for this channel.",
                color=discord.Color.orange()
            )

        await interaction.followup.send(embed=embed, ephemeral=True)

    @bot.tree.command(name="stickstop", description="📌 Stop the current sticky message in this channel")
    @discord.app_commands.default_permissions(manage_messages=True)
    async def stickstop_command(interaction: discord.Interaction):
        """Stop the current sticky message like StickyBot.info"""
        if not interaction.guild or not hasattr(interaction.user, 'guild_permissions') or not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return

        await interaction.response.defer()

        result = await sticky_system.stop_sticky_message(interaction.guild.id, interaction.channel.id)

        if result:
            embed = discord.Embed(
                title="⏹️ Sticky Message Stopped",
                description=f"Sticky message has been stopped in {interaction.channel.mention}",
                color=0xffa500
            )
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("❌ No active sticky message found in this channel.", ephemeral=True)

    @bot.tree.command(name="unsticky", description="📌 Stop the current sticky message in this channel (alias for stickstop)")
    @discord.app_commands.default_permissions(manage_messages=True)
    async def unsticky_command(interaction: discord.Interaction):
        """Stop the current sticky message (alias for stickstop)"""
        if not interaction.guild or not hasattr(interaction.user, 'guild_permissions') or not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return

        await interaction.response.defer()

        result = await sticky_system.stop_sticky_message(interaction.guild.id, interaction.channel.id)

        if result:
            embed = discord.Embed(
                title="⏹️ Sticky Message Stopped",
                description=f"Sticky message has been stopped in {interaction.channel.mention}",
                color=0xffa500
            )
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("❌ No active sticky message found in this channel.", ephemeral=True)

    @bot.tree.command(name="stickstart", description="📌 Restart a stopped sticky message using the previous message")
    @discord.app_commands.default_permissions(manage_messages=True)
    async def stickstart_command(interaction: discord.Interaction):
        """Restart a stopped sticky message"""
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return

        await interaction.response.defer()

        sticky_msg, result = await sticky_system.restart_sticky_message(interaction.guild.id, interaction.channel.id)

        if sticky_msg:
            time_emoji = sticky_system.get_time_emoji()
            embed = discord.Embed(
                title="🔄 Sticky Message Restarted",
                description=f"Sticky message has been restarted in {interaction.channel.mention}",
                color=0x00d4ff
            )
            embed.add_field(name=f"{time_emoji} Status", value="✅ Active with time-based styling", inline=False)
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send(f"❌ {result}", ephemeral=True)

    @bot.tree.command(name="stickremove", description="📌 Permanently remove the sticky message from this channel")
    @discord.app_commands.default_permissions(manage_messages=True)
    async def stickremove_command(interaction: discord.Interaction):
        """Permanently remove sticky message"""
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return

        await interaction.response.defer()

        result = await sticky_system.remove_sticky_message(interaction.guild.id, interaction.channel.id)

        if result:
            embed = discord.Embed(
                title="🗑️ Sticky Message Removed",
                description=f"Sticky message has been permanently removed from {interaction.channel.mention}",
                color=0xff4444
            )
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("❌ No sticky message found in this channel.", ephemeral=True)

    @bot.tree.command(name="getstickies", description="📌 List all active sticky messages in this server")
    @discord.app_commands.default_permissions(manage_messages=True)
    async def getstickies_command(interaction: discord.Interaction):
        """List all sticky messages like StickyBot.info"""
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return

        await interaction.response.defer()

        messages = await sticky_system.list_sticky_messages(interaction.guild.id)

        if not messages:
            embed = discord.Embed(
                title="📝 No Active Stickies",
                description="There are no active sticky messages in this server.",
                color=0x00d4ff
            )
        else:
            time_emoji = sticky_system.get_time_emoji()
            embed = discord.Embed(
                title="📝 Active Sticky Messages",
                description=f"Found {len(messages)} active sticky message(s) in this server:",
                color=0x00ff41
            )

            for i, msg in enumerate(messages[:10], 1):  # Limit to 10 for display
                channel = interaction.guild.get_channel(msg['channel_id'])
                channel_mention = channel.mention if channel else f"<#{msg['channel_id']}>"
                content_preview = msg['content'][:50] + "..." if len(msg['content']) > 50 else msg['content']

                embed.add_field(
                    name=f"{i}. {channel_mention}",
                    value=f"**Content:** {content_preview}\n**Type:** {msg['message_type']}\n**Created:** <t:{int(msg['created_at'].timestamp())}:R>",
                    inline=False
                )

            embed.set_footer(text=f"{time_emoji} All sticky messages use time-based styling")

        await interaction.followup.send(embed=embed)

    @bot.tree.command(name="stickremove", description="Remove a sticky message")
    @discord.app_commands.describe(message_id="The ID of the sticky message to remove (optional - removes all in channel if not provided)")
    @discord.app_commands.default_permissions(manage_messages=True)
    async def delete_sticky(interaction: discord.Interaction, message_id: Optional[str] = None):
        """Delete a sticky message"""
        if not interaction.guild or not hasattr(interaction.user, 'guild_permissions') or not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)

        if message_id:
            # Remove specific sticky message
            try:
                msg_id = int(message_id)
                success, result = await sticky_system.delete_sticky_message(msg_id)

                if success:
                    embed = discord.Embed(
                        title="✅ Sticky Message Removed",
                        description=result,
                        color=discord.Color.green()
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Error Removing Sticky Message",
                        description=result,
                        color=discord.Color.red()
                    )
            except ValueError:
                embed = discord.Embed(
                    title="❌ Invalid Message ID",
                    description="Please provide a valid numeric message ID",
                    color=discord.Color.red()
                )
        else:
            # Remove all sticky messages in current channel
            try:
                removed_count = await sticky_system.remove_all_sticky_in_channel(interaction.guild.id, interaction.channel.id)

                if removed_count > 0:
                    embed = discord.Embed(
                        title="✅ Sticky Messages Removed",
                        description=f"Removed {removed_count} sticky message(s) from this channel",
                        color=discord.Color.green()
                    )
                else:
                    embed = discord.Embed(
                        title="ℹ️ No Sticky Messages",
                        description="No sticky messages found in this channel",
                        color=discord.Color.blue()
                    )
            except Exception as e:
                embed = discord.Embed(
                    title="❌ Error Removing Sticky Messages",
                    description=f"Error: {e}",
                    color=discord.Color.red()
                )

        await interaction.followup.send(embed=embed, ephemeral=True)

    # Return the sticky system for use in on_message event
    async def on_message(message):
        await sticky_system.handle_message_repost(message)

    bot.add_listener(on_message)

    logger.info("✅ Sticky message commands registered: /sticky, /unstick, /stickstop, /stickstart, /stickremove, /getstickies")
    return sticky_system

# Add missing methods directly to StickyMessageSystem class
# These methods need to be added as instance methods

# Extension methods for StickyMessageSystem
def _add_missing_methods():
    """Add missing methods to StickyMessageSystem class"""
        """List all active sticky messages in a server"""
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("""
                SELECT channel_id, content, message_type, created_at
                FROM sticky_messages
                WHERE guild_id = %s AND enabled = TRUE
            """, (guild_id,))

            messages = []
            for row in cur.fetchall():
                messages.append({
                    'channel_id': row[0],
                    'content': row[1],
                    'message_type': row[2],
                    'created_at': row[3]
                })

            conn.close()
            return messages
        except Exception as e:
            logger.error(f"Error listing sticky messages: {e}")
            return []

    async def delete_sticky_message(self, message_id: int):
        """Delete a specific sticky message by its ID"""
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            # Get the message details before deleting
            cur.execute("""
                SELECT channel_id FROM sticky_messages WHERE message_id = %s
            """, (message_id,))
            result = cur.fetchone()

            if not result:
                conn.close()
                return False, "Sticky message not found"

            channel_id = result[0]

            # Delete the sticky message
            cur.execute("""
                DELETE FROM sticky_messages WHERE message_id = %s
            """, (message_id,))
            conn.commit()
            conn.close()

            return True, f"Sticky message {message_id} removed from channel {channel_id}"
        except Exception as e:
            logger.error(f"Error deleting sticky message: {e}")
            return False, f"Error: {e}"

    async def remove_all_sticky_in_channel(self, guild_id: int, channel_id: int):
        """Remove all sticky messages in a channel"""
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            # Count the number of removed messages
            cur.execute("""
                SELECT COUNT(*) FROM sticky_messages WHERE channel_id = %s AND guild_id = %s
            """, (channel_id, guild_id))
            count = cur.fetchone()[0]

            # Delete all sticky messages in the channel
            cur.execute("""
                DELETE FROM sticky_messages WHERE channel_id = %s AND guild_id = %s
            """, (channel_id, guild_id))
            conn.commit()
            conn.close()

            return count
        except Exception as e:
            logger.error(f"Error removing all sticky messages in channel: {e}")
            return 0

def init_sticky_system(bot):
    setup_sticky_commands(bot)
    return StickyMessageSystem(bot)