import discord
from discord.ext import commands
from discord import app_commands
import psycopg2
import os
import logging
import asyncio
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)

DATABASE_URL = os.environ.get('DATABASE_URL')

class StickyMessageSystem:
    def __init__(self, bot):
        self.bot = bot
        self.init_database()

    def init_database(self):
        """Initialize sticky messages database"""
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("""
                CREATE TABLE IF NOT EXISTS sticky_messages (
                    channel_id BIGINT PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    content TEXT NOT NULL,
                    embed_data JSONB,
                    message_id BIGINT,
                    message_type TEXT DEFAULT 'custom',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()
            conn.close()
            logger.info("Sticky messages database initialized")

        except Exception as e:
            logger.error(f"Error initializing sticky database: {e}")

    def is_daytime(self):
        """Check if it's daytime (6 AM to 6 PM UTC)"""
        current_hour = datetime.now(timezone.utc).hour
        return 6 <= current_hour < 18

    def get_time_embed_color(self):
        """Get embed color based on time of day"""
        if self.is_daytime():
            return 0xFFD700  # Yellow for daytime
        else:
            return 0x4682B4  # Blue steel grey for nighttime

    def get_time_emoji(self):
        """Get time emoji based on current time"""
        if self.is_daytime():
            return "<:daytime:1396940729879756850>"
        else:
            return "<:nighttime:1396940719658369104>"

    async def create_sticky_message(self, guild_id: int, channel_id: int, content: str, embed_data=None, message_type="custom"):
        """Create a new sticky message"""
        try:
            # Remove existing sticky in channel
            await self.stop_sticky_message(guild_id, channel_id)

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

            cur.execute("""
                INSERT INTO sticky_messages (channel_id, guild_id, content, message_id, message_type)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (channel_id) DO UPDATE SET
                    content = EXCLUDED.content,
                    message_id = EXCLUDED.message_id,
                    message_type = EXCLUDED.message_type,
                    updated_at = CURRENT_TIMESTAMP
            """, (channel_id, guild_id, content, sticky_msg.id, message_type))

            conn.commit()
            conn.close()

            return sticky_msg, "Success"

        except Exception as e:
            logger.error(f"Error creating sticky message: {e}")
            return None, f"Error: {e}"

    async def stop_sticky_message(self, guild_id: int, channel_id: int):
        """Stop sticky message in channel"""
        try:
            # Get current sticky message
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("SELECT message_id FROM sticky_messages WHERE channel_id = %s", (channel_id,))
            result = cur.fetchone()

            if result:
                message_id = result[0]

                # Delete the message
                try:
                    channel = self.bot.get_channel(channel_id)
                    if channel:
                        message = await channel.fetch_message(message_id)
                        await message.delete()
                except:
                    pass  # Message might already be deleted

                # Remove from database
                cur.execute("DELETE FROM sticky_messages WHERE channel_id = %s", (channel_id,))
                conn.commit()
                conn.close()
                return True

            conn.close()
            return False

        except Exception as e:
            logger.error(f"Error stopping sticky message: {e}")
            return False

    async def restart_sticky_message(self, guild_id: int, channel_id: int):
        """Restart a stopped sticky message"""
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("SELECT content, message_type FROM sticky_messages WHERE channel_id = %s", (channel_id,))
            result = cur.fetchone()
            conn.close()

            if result:
                content, message_type = result
                return await self.create_sticky_message(guild_id, channel_id, content, None, message_type)

            return None, "No previous sticky message found"

        except Exception as e:
            logger.error(f"Error restarting sticky message: {e}")
            return None, f"Error: {e}"

    async def remove_sticky_message(self, guild_id: int, channel_id: int):
        """Completely remove sticky message"""
        return await self.stop_sticky_message(guild_id, channel_id)

    async def list_sticky_messages(self, guild_id: int, channel_id: int = None):
        """List sticky messages"""
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            if channel_id:
                cur.execute("SELECT * FROM sticky_messages WHERE guild_id = %s AND channel_id = %s", (guild_id, channel_id))
            else:
                cur.execute("SELECT * FROM sticky_messages WHERE guild_id = %s", (guild_id,))

            results = cur.fetchall()
            conn.close()

            messages = []
            for row in results:
                messages.append({
                    'channel_id': row[0],
                    'guild_id': row[1],
                    'content': row[2],
                    'embed_data': row[3],
                    'message_id': row[4],
                    'message_type': row[5],
                    'created_at': row[6],
                    'updated_at': row[7]
                })

            return messages

        except Exception as e:
            logger.error(f"Error listing sticky messages: {e}")
            return []

    async def handle_message(self, message):
        """Handle new messages to repost sticky if needed"""
        if message.author.bot:
            return

        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("SELECT content, message_id FROM sticky_messages WHERE channel_id = %s", (message.channel.id,))
            result = cur.fetchone()

            if not result:
                conn.close()
                return

            content, old_message_id = result

            # Delete old sticky message
            if old_message_id:
                try:
                    old_sticky = await message.channel.fetch_message(old_message_id)
                    await old_sticky.delete()
                except:
                    pass

            # Wait a moment
            await asyncio.sleep(2)

            # Create new embed with current time styling
            embed = discord.Embed(
                description=content,
                color=self.get_time_embed_color(),
                timestamp=datetime.now(timezone.utc)
            )

            # Add time emoji to title
            time_emoji = self.get_time_emoji()
            embed.title = f"{time_emoji} Sticky Message"

            # Set server banner as image if available
            guild = message.guild
            if guild.banner:
                embed.set_image(url=guild.banner.url)

            # Set server icon as thumbnail
            if guild.icon:
                embed.set_thumbnail(url=guild.icon.url)

            embed.set_footer(
                text=f"Sticky in #{message.channel.name} • Will repost automatically",
                icon_url=guild.icon.url if guild.icon else None
            )

            # Repost sticky message
            new_sticky = await message.channel.send(embed=embed)

            # Update message ID in database
            cur.execute("UPDATE sticky_messages SET message_id = %s, updated_at = CURRENT_TIMESTAMP WHERE channel_id = %s", 
                       (new_sticky.id, message.channel.id))
            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"Error handling sticky repost: {e}")

    async def restore_sticky_messages_on_startup(self):
        """Restore all sticky messages when bot starts"""
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            cur.execute("SELECT channel_id, content, embed_data FROM sticky_messages")
            results = cur.fetchall()

            for channel_id, content, embed_data in results:
                try:
                    channel = self.bot.get_channel(channel_id)
                    if channel:
                        embed = discord.Embed.from_dict(embed_data)
                        await channel.send(embed=embed)
                        logger.info(f"Restored sticky message in #{channel.name}")
                except Exception as e:
                    logger.error(f"Failed to restore sticky message in channel {channel_id}: {e}")

            conn.close()
            logger.info("Sticky message restoration completed")

            # Start city monitoring integration
            await self.initialize_city_monitoring()

        except Exception as e:
            logger.error(f"Error restoring sticky messages: {e}")
            if 'conn' in locals():
                conn.close()

    async def initialize_city_monitoring(self):
        """Initialize city monitoring for configured channels"""
        try:
            # Import here to avoid circular imports
            from utils.city_monitor import CityMonitor

            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            # Get guilds with city monitoring enabled
            cur.execute("""
                SELECT guild_id, updates_channel_id 
                FROM guild_config 
                WHERE updates_channel_id IS NOT NULL
            """)

            monitoring_guilds = cur.fetchall()
            conn.close()

            if monitoring_guilds:
                # Initialize city monitor if not already done
                if not hasattr(self.bot, 'city_monitor') or not self.bot.city_monitor:
                    from utils.guild_config import GuildConfigDatabase
                    guild_config_db = GuildConfigDatabase()
                    self.bot.city_monitor = CityMonitor(self.bot, guild_config_db)
                    await self.bot.city_monitor.start_monitoring()
                    logger.info("City monitoring system initialized and started")

                logger.info(f"City monitoring enabled for {len(monitoring_guilds)} guilds")

        except Exception as e:
            logger.error(f"Error initializing city monitoring: {e}")

def setup_sticky_commands(bot):
    """Setup sticky message slash commands"""

    sticky_system = StickyMessageSystem(bot)

    @bot.tree.command(name="stick", description="📌 Create a sticky message that will repost automatically")
    @app_commands.describe(message="The message to stick to the channel")
    @app_commands.default_permissions(manage_messages=True)
    async def stick_command(interaction: discord.Interaction, message: str):
        """Create a sticky message exactly like StickyBot.info"""
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return

        await interaction.response.defer()

        sticky_msg, result = await sticky_system.create_sticky_message(
            interaction.guild.id,
            interaction.channel.id,
            content=message,
            embed_data=None,
            message_type="custom"
        )

        if sticky_msg:
            time_emoji = sticky_system.get_time_emoji()
            embed = discord.Embed(
                title="✅ Sticky Message Created",
                description=f"Message will automatically repost when deleted or after new messages in {interaction.channel.mention}",
                color=0x00ff41
            )
            embed.add_field(name=f"{time_emoji} Auto-Repost", value="✅ Will repost when needed with time-based styling", inline=False)
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.followup.send(f"❌ {result}", ephemeral=True)

    @bot.tree.command(name="stickstop", description="📌 Stop the current sticky message in this channel")
    @app_commands.default_permissions(manage_messages=True)
    async def stickstop_command(interaction: discord.Interaction):
        """Stop the current sticky message like StickyBot.info"""
        if not interaction.user.guild_permissions.manage_messages:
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
    @app_commands.default_permissions(manage_messages=True)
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
    @app_commands.default_permissions(manage_messages=True)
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
                description=f"Sticky message has been completely removed from {interaction.channel.mention}",
                color=0xff4444
            )
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("❌ No sticky message found in this channel.", ephemeral=True)

    @bot.tree.command(name="getstickies", description="📌 List all active sticky messages in this server")
    @app_commands.default_permissions(manage_messages=True)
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

    @bot.tree.command(name="unsticky", description="Remove a sticky message")
    @app_commands.describe(message_id="The ID of the sticky message to remove (optional - removes all in channel if not provided)")
    @app_commands.default_permissions(manage_messages=True) 
    async def delete_sticky(interaction: discord.Interaction, message_id: Optional[str] = None):
        """Delete a sticky message"""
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
                removed_count = await sticky_system.remove_all_sticky_in_channel(interaction.guild_id, interaction.channel_id)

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

    return sticky_system

# Add method to remove all sticky messages in channel
async def remove_all_sticky_in_channel(self, guild_id: int, channel_id: int):
    """Remove all sticky messages in a channel"""
    try:
        conn = psycopg2.connect(self.database_url)
        cur = conn.cursor(cursor_factory=RealDictCursor)

        # Get all active sticky messages in channel
        cur.execute("""
            SELECT message_id FROM sticky_messages 
            WHERE guild_id = %s AND channel_id = %s AND is_active = true
        """, (guild_id, channel_id))

        messages = cur.fetchall()

        # Delete Discord messages
        channel = self.bot.get_channel(channel_id)
        deleted_count = 0

        if channel:
            for msg_record in messages:
                try:
                    message = await channel.fetch_message(msg_record['message_id'])
                    await message.delete()
                    deleted_count += 1
                except discord.NotFound:
                    pass  # Already deleted
                except discord.Forbidden:
                    pass  # No permission

        # Deactivate in database
        cur.execute("""
            UPDATE sticky_messages 
            SET is_active = false 
            WHERE guild_id = %s AND channel_id = %s
        """, (guild_id, channel_id))

        conn.commit()
        cur.close()
        conn.close()

        logger.info(f"Removed {len(messages)} sticky messages from channel {channel_id}")
        return len(messages)

    except Exception as e:
        logger.error(f"Error removing sticky messages from channel: {e}")
        return 0

# Add the method to the StickyMessageSystem class
StickyMessageSystem.remove_all_sticky_in_channel = remove_all_sticky_in_channel

async def handle_message_event(self, message):
    """Handle new messages to trigger sticky reposting"""
    if message.author.bot:
        return

    channel_id = message.channel.id
    guild_id = message.guild.id if message.guild else None

    if not guild_id:
        return

    # Check if channel has sticky messages
    sticky_messages = await self.get_active_sticky_messages(guild_id, channel_id)
    if not sticky_messages:
        return

    # Increment message counter
    if channel_id not in self.message_counters:
        self.message_counters[channel_id] = 0

    self.message_counters[channel_id] += 1

    # Check if we should repost sticky messages
    if self.message_counters[channel_id] >= self.sticky_trigger_count:
        await self.repost_sticky_messages(sticky_messages, message.channel)
        self.message_counters[channel_id] = 0

StickyMessageSystem.handle_message_event = handle_message_event

async def handle_message_delete(self, message):
    """Handle message deletions to check if sticky message was deleted"""
    if not message.guild:
        return

    # Check if deleted message was a sticky message
    sticky_msg = await self.get_sticky_by_message_id(message.id)
    if sticky_msg:
        # Repost the sticky message immediately
        await self.repost_single_sticky(sticky_msg, message.channel)

StickyMessageSystem.handle_message_delete = handle_message_delete

async def get_active_sticky_messages(self, guild_id: int, channel_id: int):
    """Get all active sticky messages for a channel"""
    try:
        conn = psycopg2.connect(self.database_url)
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT * FROM sticky_messages 
            WHERE guild_id = %s AND channel_id = %s AND is_active = true
            ORDER BY created_at ASC
        """, (guild_id, channel_id))

        results = cur.fetchall()
        cur.close()
        conn.close()

        return results

    except Exception as e:
        logger.error(f"Error getting active sticky messages: {e}")
        return []

StickyMessageSystem.get_active_sticky_messages = get_active_sticky_messages

async def get_sticky_by_message_id(self, message_id: int):
    """Get sticky message record by message ID"""
    try:
        conn = psycopg2.connect(self.database_url)
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT * FROM sticky_messages 
            WHERE message_id = %s AND is_active = true
        """, (message_id,))

        result = cur.fetchone()
        cur.close()
        conn.close()

        return result

    except Exception as e:
        logger.error(f"Error getting sticky by message ID: {e}")
        return None

StickyMessageSystem.get_sticky_by_message_id = get_sticky_by_message_id

async def repost_sticky_messages(self, sticky_messages, channel):
    """Repost all sticky messages in a channel"""
    for sticky in sticky_messages:
        await self.repost_single_sticky(sticky, channel)

StickyMessageSystem.repost_sticky_messages = repost_sticky_messages

async def repost_single_sticky(self, sticky_record, channel):
    """Repost a single sticky message"""
    try:
        # Delete the old message if it exists
        if sticky_record['message_id']:
            try:
                old_message = await channel.fetch_message(sticky_record['message_id'])
                await old_message.delete()
            except discord.NotFound:
                pass  # Message already deleted
            except discord.Forbidden:
                logger.warning(f"No permission to delete sticky message in #{channel.name}")

        # Send new sticky message
        content = sticky_record.get('content')
        embed_data = sticky_record.get('embed_data')

        if embed_data:
            embed = discord.Embed.from_dict(embed_data)
            new_message = await channel.send(content=content, embed=embed)
        else:
            new_message = await channel.send(content=content)

        # Update database with new message ID and increment repost count
        conn = psycopg2.connect(self.database_url)
        cur = conn.cursor()

        cur.execute("""
            UPDATE sticky_messages 
            SET message_id = %s, last_updated = CURRENT_TIMESTAMP, repost_count = repost_count + 1
            WHERE id = %s
        """, (new_message.id, sticky_record['id']))

        conn.commit()
        cur.close()
        conn.close()

        logger.info(f"Reposted sticky message in #{channel.name}")

    except Exception as e:
        logger.error(f"Error reposting sticky message: {e}")

StickyMessageSystem.repost_single_sticky = repost_single_sticky

def setup_event_listeners(self):
    """Setup event listeners for message monitoring"""
    original_on_message = self.bot.on_message if hasattr(self.bot, 'on_message') else None
    original_on_message_delete = self.bot.on_message_delete if hasattr(self.bot, 'on_message_delete') else None

    async def on_message(message):
        # Call original handler first if it exists
        if original_on_message:
            await original_on_message(message)

        # Then handle sticky message logic
        await self.handle_message_event(message)

    async def on_message_delete(message):
        # Call original handler first if it exists  
        if original_on_message_delete:
            await original_on_message_delete(message)

        # Then handle sticky message deletion
        await self.handle_message_delete(message)

    # Replace bot event handlers
    self.bot.on_message = on_message
    self.bot.on_message_delete = on_message_delete

StickyMessageSystem.setup_event_listeners = setup_event_listeners