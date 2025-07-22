import discord
from discord.ext import commands
from discord import app_commands
import logging
import psycopg2
from psycopg2.extras import Json, RealDictCursor
import os
import asyncio
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class StickyMessageSystem:
    """PostgreSQL-based sticky message system that automatically reposts when deleted or after new messages"""
    
    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.getenv('DATABASE_URL')
        self.message_counters = {}  # Track message counts per channel
        self.sticky_trigger_count = 5  # Repost sticky after 5 new messages
        
    async def create_sticky_message(self, guild_id: int, channel_id: int, content: str = None, embed_data: dict = None, message_type: str = "custom"):
        """Create a new sticky message"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                return None, "Channel not found"
                
            # Send the message
            if embed_data:
                embed = discord.Embed.from_dict(embed_data)
                message = await channel.send(content=content, embed=embed)
            else:
                message = await channel.send(content=content)
                
            # Store in PostgreSQL
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Deactivate old sticky messages of same type in same channel
            cur.execute("""
                UPDATE sticky_messages 
                SET is_active = false 
                WHERE guild_id = %s AND channel_id = %s AND message_type = %s
            """, (guild_id, channel_id, message_type))
            
            # Insert new sticky message
            cur.execute("""
                INSERT INTO sticky_messages (guild_id, channel_id, message_id, message_type, content, embed_data, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (guild_id, channel_id, message.id, message_type, content, Json(embed_data) if embed_data else None, 0))
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info(f"Created sticky message {message.id} in #{channel.name}")
            return message, "Sticky message created successfully"
            
        except Exception as e:
            logger.error(f"Error creating sticky message: {e}")
            return None, f"Error: {e}"
            
    async def update_sticky_message(self, message_id: int, content: str = None, embed_data: dict = None):
        """Update an existing sticky message"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get message info from database
            cur.execute("""
                SELECT guild_id, channel_id FROM sticky_messages 
                WHERE message_id = %s AND is_active = true
            """, (message_id,))
            
            result = cur.fetchone()
            if not result:
                return False, "Sticky message not found"
                
            # Get the Discord message
            channel = self.bot.get_channel(result['channel_id'])
            if not channel:
                return False, "Channel not found"
                
            try:
                message = await channel.fetch_message(message_id)
                
                # Update the message
                if embed_data:
                    embed = discord.Embed.from_dict(embed_data)
                    await message.edit(content=content, embed=embed)
                else:
                    await message.edit(content=content)
                    
                # Update database
                cur.execute("""
                    UPDATE sticky_messages 
                    SET content = %s, embed_data = %s, last_updated = CURRENT_TIMESTAMP
                    WHERE message_id = %s
                """, (content, Json(embed_data) if embed_data else None, message_id))
                
                conn.commit()
                cur.close()
                conn.close()
                
                logger.info(f"Updated sticky message {message_id}")
                return True, "Sticky message updated successfully"
                
            except discord.NotFound:
                # Message was deleted, deactivate in database
                cur.execute("""
                    UPDATE sticky_messages 
                    SET is_active = false 
                    WHERE message_id = %s
                """, (message_id,))
                conn.commit()
                return False, "Message was deleted"
                
        except Exception as e:
            logger.error(f"Error updating sticky message: {e}")
            return False, f"Error: {e}"
            
    async def delete_sticky_message(self, message_id: int):
        """Delete a sticky message"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get message info
            cur.execute("""
                SELECT channel_id FROM sticky_messages 
                WHERE message_id = %s AND is_active = true
            """, (message_id,))
            
            result = cur.fetchone()
            if not result:
                return False, "Sticky message not found"
                
            # Delete Discord message
            channel = self.bot.get_channel(result['channel_id'])
            if channel:
                try:
                    message = await channel.fetch_message(message_id)
                    await message.delete()
                except discord.NotFound:
                    pass  # Already deleted
                    
            # Deactivate in database
            cur.execute("""
                UPDATE sticky_messages 
                SET is_active = false 
                WHERE message_id = %s
            """, (message_id,))
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info(f"Deleted sticky message {message_id}")
            return True, "Sticky message deleted successfully"
            
        except Exception as e:
            logger.error(f"Error deleting sticky message: {e}")
            return False, f"Error: {e}"
            
    async def stop_sticky_message(self, guild_id: int, channel_id: int):
        """Stop a sticky message without deleting it - StickyBot.info style"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Set sticky message as inactive but keep the data for restart
            cur.execute("""
                UPDATE sticky_messages 
                SET is_active = false, last_updated = CURRENT_TIMESTAMP
                WHERE guild_id = %s AND channel_id = %s AND is_active = true
            """, (guild_id, channel_id))
            
            success = cur.rowcount > 0
            
            if success:
                # Also try to delete the actual Discord message
                try:
                    cur.execute("""
                        SELECT message_id FROM sticky_messages 
                        WHERE guild_id = %s AND channel_id = %s AND is_active = false
                        ORDER BY last_updated DESC LIMIT 1
                    """, (guild_id, channel_id))
                    
                    result = cur.fetchone()
                    if result and result[0]:
                        channel = self.bot.get_channel(channel_id)
                        if channel:
                            try:
                                message = await channel.fetch_message(result[0])
                                await message.delete()
                            except discord.NotFound:
                                pass  # Message already deleted
                            except discord.Forbidden:
                                pass  # No permission to delete
                except Exception as e:
                    logger.warning(f"Could not delete Discord message: {e}")
            
            conn.commit()
            cur.close()
            conn.close()
            
            if success:
                logger.info(f"Stopped sticky message in channel {channel_id}")
            
            return success
                
        except Exception as e:
            logger.error(f"Error stopping sticky message: {e}")
            return False
            
    async def restart_sticky_message(self, guild_id: int, channel_id: int):
        """Restart a stopped sticky message using the previous message - StickyBot.info style"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Find the most recent stopped sticky message
            cur.execute("""
                SELECT id, content, embed_data FROM sticky_messages 
                WHERE guild_id = %s AND channel_id = %s AND is_active = false
                ORDER BY last_updated DESC LIMIT 1
            """, (guild_id, channel_id))
            
            result = cur.fetchone()
            if not result:
                cur.close()
                conn.close()
                return False
                
            # Reactivate the sticky message
            channel = self.bot.get_channel(channel_id)
            if not channel:
                cur.close()
                conn.close()
                return False
                
            # Send the sticky message again
            if result['embed_data']:
                embed = discord.Embed.from_dict(result['embed_data'])
                new_message = await channel.send(content=result['content'], embed=embed)
            else:
                new_message = await channel.send(content=result['content'])
                
            # Update database with new message ID and reactivate
            cur.execute("""
                UPDATE sticky_messages 
                SET message_id = %s, is_active = true, last_updated = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (new_message.id, result['id']))
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info(f"Restarted sticky message in channel {channel_id}")
            return True
                
        except Exception as e:
            logger.error(f"Error restarting sticky message: {e}")
            return False
            
    async def remove_sticky_message(self, guild_id: int, channel_id: int):
        """Remove sticky message completely - StickyBot.info style"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get active sticky message
            cur.execute("""
                SELECT message_id FROM sticky_messages 
                WHERE guild_id = %s AND channel_id = %s AND is_active = true
            """, (guild_id, channel_id))
            
            result = cur.fetchone()
            if not result:
                cur.close()
                conn.close()
                return False
                
            # Delete Discord message
            channel = self.bot.get_channel(channel_id)
            if channel and result['message_id']:
                try:
                    message = await channel.fetch_message(result['message_id'])
                    await message.delete()
                except discord.NotFound:
                    pass  # Already deleted
                except discord.Forbidden:
                    pass  # No permission to delete
                    
            # Completely remove from database
            cur.execute("""
                DELETE FROM sticky_messages 
                WHERE guild_id = %s AND channel_id = %s
            """, (guild_id, channel_id))
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info(f"Removed sticky message from channel {channel_id}")
            return True
                
        except Exception as e:
            logger.error(f"Error removing sticky message: {e}")
            return False
            
    async def list_sticky_messages(self, guild_id: int, channel_id: int = None):
        """List sticky messages for a guild or channel"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            if channel_id:
                cur.execute("""
                    SELECT message_id, message_type, content, created_at, last_updated
                    FROM sticky_messages 
                    WHERE guild_id = %s AND channel_id = %s AND is_active = true
                    ORDER BY created_at DESC
                """, (guild_id, channel_id))
            else:
                cur.execute("""
                    SELECT message_id, channel_id, message_type, content, created_at, last_updated
                    FROM sticky_messages 
                    WHERE guild_id = %s AND is_active = true
                    ORDER BY created_at DESC
                """, (guild_id,))
                
            results = cur.fetchall()
            cur.close()
            conn.close()
            
            return results
            
        except Exception as e:
            logger.error(f"Error listing sticky messages: {e}")
            return []
            
    async def restore_sticky_messages_on_startup(self):
        """Restore sticky messages that may have been lost due to bot restart"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get all active sticky messages
            cur.execute("""
                SELECT guild_id, channel_id, message_id, message_type, content, embed_data
                FROM sticky_messages 
                WHERE is_active = true
            """)
            
            results = cur.fetchall()
            restored_count = 0
            
            for row in results:
                try:
                    channel = self.bot.get_channel(row['channel_id'])
                    if not channel:
                        continue
                        
                    # Check if message still exists
                    try:
                        await channel.fetch_message(row['message_id'])
                        # Message exists, no need to restore
                        continue
                    except discord.NotFound:
                        # Message deleted, need to restore
                        pass
                        
                    # Recreate the message
                    if row['embed_data']:
                        embed = discord.Embed.from_dict(row['embed_data'])
                        new_message = await channel.send(content=row['content'], embed=embed)
                    else:
                        new_message = await channel.send(content=row['content'])
                        
                    # Update database with new message ID
                    cur.execute("""
                        UPDATE sticky_messages 
                        SET message_id = %s, last_updated = CURRENT_TIMESTAMP
                        WHERE message_id = %s
                    """, (new_message.id, row['message_id']))
                    
                    restored_count += 1
                    logger.info(f"Restored sticky message in #{channel.name}")
                    
                except Exception as e:
                    logger.error(f"Error restoring sticky message {row['message_id']}: {e}")
                    
            if restored_count > 0:
                conn.commit()
                logger.info(f"Restored {restored_count} sticky messages")
                
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error restoring sticky messages: {e}")
            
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
            
    async def handle_message_delete(self, message):
        """Handle message deletions to check if sticky message was deleted"""
        if not message.guild:
            return
            
        # Check if deleted message was a sticky message
        sticky_msg = await self.get_sticky_by_message_id(message.id)
        if sticky_msg:
            # Repost the sticky message immediately
            await self.repost_single_sticky(sticky_msg, message.channel)
            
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
            
    async def repost_sticky_messages(self, sticky_messages, channel):
        """Repost all sticky messages in a channel"""
        for sticky in sticky_messages:
            await self.repost_single_sticky(sticky, channel)
            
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

# Sticky message commands
def setup_sticky_commands(bot):
    """Setup sticky message slash commands"""
    
    sticky_system = StickyMessageSystem(bot)
    
    @bot.tree.command(name="stick", description="📌 Sticks your message to the channel")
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
            embed = discord.Embed(
                title="✅ Sticky Message Created",
                description=f"Message will automatically repost when deleted or after 5 new messages in {interaction.channel.mention}",
                color=0x00ff41
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.followup.send(f"❌ {result}", ephemeral=True)e)
            embed.add_field(name="Auto-Repost", value="✅ Will repost when deleted or after 5 messages", inline=False)
        else:
            embed = discord.Embed(
                title="❌ Error Creating Sticky Message",
                description=result,
                color=discord.Color.red()
            )
            
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    @bot.tree.command(name="stickstop", description="📌 Stops the current sticky in the channel")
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
    
    @bot.tree.command(name="stickstart", description="📌 Restarts a stopped sticky message using the previous message")
    @app_commands.default_permissions(manage_messages=True)
    async def stickstart_command(interaction: discord.Interaction):
        """Restart a stopped sticky message like StickyBot.info"""
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return
            
        await interaction.response.defer()
        
        result = await sticky_system.restart_sticky_message(interaction.guild.id, interaction.channel.id)
        
        if result:
            embed = discord.Embed(
                title="▶️ Sticky Message Restarted",
                description=f"Sticky message has been restarted in {interaction.channel.mention}",
                color=0x00ff41
            )
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("❌ No stopped sticky message found in this channel.", ephemeral=True)
    
    @bot.tree.command(name="stickremove", description="📌 Stops and completely deletes the stickied message in this channel")
    @app_commands.default_permissions(manage_messages=True)
    async def stickremove_command(interaction: discord.Interaction):
        """Remove sticky message completely like StickyBot.info"""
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
    
    @bot.tree.command(name="getstickies", description="📌 Get all active stickies in the server")
    @app_commands.default_permissions(manage_messages=True)
    async def getstickies_command(interaction: discord.Interaction):
        """List all sticky messages like StickyBot.info"""
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ You need **Manage Messages** permission to use sticky commands!", ephemeral=True)
            return
            
        await interaction.response.defer()
        
        messages = await sticky_system.list_sticky_messages(interaction.guild.id, None)
        
        if not messages:
            embed = discord.Embed(
                title="📝 No Active Stickies",
                description="There are no active sticky messages in this server.",
                color=0x00d4ff
            )
        else:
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
        
        await interaction.followup.send(embed=embed)is server"),
                color=discord.Color.blue()
            )
            
            for msg in messages[:10]:  # Limit to 10 messages
                channel_obj = bot.get_channel(msg.get('channel_id', 0))
                channel_name = f"#{channel_obj.name}" if channel_obj else "Unknown Channel"
                
                content_preview = msg.get('content', 'No content')[:50]
                if len(msg.get('content', '')) > 50:
                    content_preview += "..."
                    
                embed.add_field(
                    name=f"{msg.get('message_type', 'custom')} - {channel_name}",
                    value=f"ID: `{msg['message_id']}`\nContent: {content_preview}\nCreated: <t:{int(msg['created_at'].timestamp())}:R>",
                    inline=False
                )
                
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    @bot.tree.command(name="unsticky", description="Remove a sticky message")
    @app_commands.describe(message_id="The ID of the sticky message to remove (optional - removes all in channel if not provided)")
    @app_commands.default_permissions(manage_messages=True) 
    async def delete_sticky(interaction: discord.Interaction, message_id: str = None):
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
    
    # Setup event listeners for automatic reposting
    sticky_system.setup_event_listeners()
    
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