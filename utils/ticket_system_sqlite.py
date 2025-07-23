
#!/usr/bin/env python3
"""
SQLite-Based Premium Ticket System
Eliminates PostgreSQL dependency issues and provides reliable ticket management
"""

import asyncio
import logging
import os
import sqlite3
from datetime import datetime, timezone
from typing import Optional, Dict, List, Tuple
import discord
from discord.ext import commands
import json
from discord import app_commands

logger = logging.getLogger(__name__)

# Use SQLite for tickets to avoid PostgreSQL issues
TICKET_DB_PATH = "ticket_system.db"

class SQLiteTicketSystem:
    """SQLite-based premium ticket system"""

    def __init__(self, bot):
        self.bot = bot
        self.db_path = TICKET_DB_PATH
        self.init_database()

    def init_database(self):
        """Initialize SQLite database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Ticket panels configuration
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ticket_panels (
                    guild_id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL DEFAULT '🎫 Premium Support Tickets',
                    description TEXT NOT NULL DEFAULT 'Welcome to our exclusive support system.',
                    color INTEGER NOT NULL DEFAULT 3092790,
                    thumbnail_url TEXT,
                    image_url TEXT,
                    footer_text TEXT DEFAULT 'Exclusive Premium Support',
                    require_wealth_verification BOOLEAN DEFAULT 1,
                    ai_enabled BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Active tickets
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS premium_tickets (
                    ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    channel_id INTEGER,
                    category TEXT NOT NULL,
                    verified_wealth REAL DEFAULT 0.0,
                    status TEXT DEFAULT 'open',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    closed_at TIMESTAMP,
                    claimed_by INTEGER,
                    ai_enabled BOOLEAN DEFAULT 1
                )
            ''')

            # Ticket messages
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ticket_messages (
                    message_id INTEGER PRIMARY KEY,
                    ticket_id INTEGER,
                    user_id INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    is_ai_response BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (ticket_id) REFERENCES premium_tickets (ticket_id)
                )
            ''')

            # Create indexes
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_tickets_guild_id ON premium_tickets(guild_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_tickets_status ON premium_tickets(status)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_ticket_id ON ticket_messages(ticket_id)')

            conn.commit()
            conn.close()
            logger.info("SQLite ticket system database initialized successfully")

        except Exception as e:
            logger.error(f"Error initializing ticket system database: {e}")

    async def create_ticket_panel(self, guild_id: int, channel: discord.TextChannel) -> bool:
        """Create a ticket panel in the specified channel"""
        try:
            # Get or create panel configuration
            panel_config = await self.get_panel_config(guild_id)

            embed = discord.Embed(
                title=panel_config['title'],
                description=panel_config['description'],
                color=panel_config['color']
            )

            if panel_config['thumbnail_url']:
                embed.set_thumbnail(url=panel_config['thumbnail_url'])

            if panel_config['image_url']:
                embed.set_image(url=panel_config['image_url'])

            embed.set_footer(text=panel_config['footer_text'])

            # Add verification requirement field
            if panel_config['require_wealth_verification']:
                embed.add_field(
                    name="💎 Exclusive Access",
                    value="Premium ticket system with advanced features",
                    inline=False
                )

            # Create view with ticket creation button
            view = TicketPanelView(self)
            message = await channel.send(embed=embed, view=view)

            # Store panel info in database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT OR REPLACE INTO ticket_panels (guild_id, updated_at)
                VALUES (?, ?)
            ''', (guild_id, datetime.now(timezone.utc)))

            conn.commit()
            conn.close()

            logger.info(f"Created ticket panel {message.id} in guild {guild_id}")
            return True

        except Exception as e:
            logger.error(f"Error creating ticket panel: {e}")
            return False

    async def get_panel_config(self, guild_id: int) -> Dict:
        """Get panel configuration for guild"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('SELECT * FROM ticket_panels WHERE guild_id = ?', (guild_id,))
            result = cursor.fetchone()

            if result:
                return {
                    'guild_id': result[0],
                    'title': result[1],
                    'description': result[2],
                    'color': result[3],
                    'thumbnail_url': result[4],
                    'image_url': result[5],
                    'footer_text': result[6],
                    'require_wealth_verification': bool(result[7]),
                    'ai_enabled': bool(result[8])
                }
            else:
                # Create default configuration
                default_config = {
                    'guild_id': guild_id,
                    'title': '🎫 Premium Support Tickets',
                    'description': 'Welcome to our exclusive support system.',
                    'color': 3092790,
                    'thumbnail_url': None,
                    'image_url': None,
                    'footer_text': 'Exclusive Premium Support',
                    'require_wealth_verification': True,
                    'ai_enabled': True
                }

                cursor.execute('''
                    INSERT INTO ticket_panels 
                    (guild_id, title, description, color, thumbnail_url, image_url, footer_text, require_wealth_verification, ai_enabled)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    guild_id, default_config['title'], default_config['description'],
                    default_config['color'], default_config['thumbnail_url'], 
                    default_config['image_url'], default_config['footer_text'],
                    default_config['require_wealth_verification'], default_config['ai_enabled']
                ))

                conn.commit()
                conn.close()
                return default_config

        except Exception as e:
            logger.error(f"Error getting panel config: {e}")
            return {
                'guild_id': guild_id,
                'title': '🎫 Premium Support Tickets',
                'description': 'Welcome to our exclusive support system.',
                'color': 3092790,
                'thumbnail_url': None,
                'image_url': None,
                'footer_text': 'Exclusive Premium Support',
                'require_wealth_verification': True,
                'ai_enabled': True
            }

    async def configure_panel(self, guild_id: int, title: Optional[str] = None, 
                            description: Optional[str] = None, color: Optional[str] = None,
                            require_verification: Optional[bool] = None) -> bool:
        """Configure panel settings"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            updates = []
            values = []

            if title:
                updates.append('title = ?')
                values.append(title)

            if description:
                updates.append('description = ?')
                values.append(description)

            if color:
                try:
                    color_int = int(color, 16)
                    updates.append('color = ?')
                    values.append(color_int)
                except ValueError:
                    pass

            if require_verification is not None:
                updates.append('require_wealth_verification = ?')
                values.append(require_verification)

            if updates:
                updates.append('updated_at = ?')
                values.append(datetime.now(timezone.utc))
                values.append(guild_id)

                query = f"UPDATE ticket_panels SET {', '.join(updates)} WHERE guild_id = ?"
                cursor.execute(query, values)
                conn.commit()

            conn.close()
            return len(updates) > 1  # More than just updated_at

        except Exception as e:
            logger.error(f"Error configuring panel: {e}")
            return False

    async def create_premium_ticket(self, user: discord.Member, category: str = "general") -> int:
        """Create a new premium ticket"""
        try:
            guild = user.guild

            # Create ticket record first
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO premium_tickets (guild_id, user_id, category)
                VALUES (?, ?, ?)
            ''', (guild.id, user.id, category))

            ticket_id = cursor.lastrowid
            conn.commit()
            conn.close()

            # Create private ticket channel
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
                guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
            }

            # Add staff roles
            for role in guild.roles:
                if any(keyword in role.name.lower() for keyword in ['admin', 'staff', 'support', 'moderator']):
                    overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

            # Find tickets category
            category_obj = None
            for cat in guild.categories:
                if 'ticket' in cat.name.lower():
                    category_obj = cat
                    break

            # Create channel
            channel_name = f"ticket-{ticket_id:04d}"
            channel = await guild.create_text_channel(
                name=channel_name,
                overwrites=overwrites,
                category=category_obj,
                topic=f"Premium Ticket #{ticket_id} | {user.display_name}"
            )

            # Update ticket with channel ID
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('UPDATE premium_tickets SET channel_id = ? WHERE ticket_id = ?', 
                         (channel.id, ticket_id))
            conn.commit()
            conn.close()

            # Send welcome message
            embed = discord.Embed(
                title=f"🎫 Premium Ticket #{ticket_id:04d}",
                description=f"Welcome {user.mention}! Thank you for creating a ticket.\n\n**Category:** {category.replace('_', ' ').title()}",
                color=0x00FF41
            )

            embed.add_field(
                name="🤖 AI Assistant Available",
                value="I can help answer questions immediately. Staff will also be notified.",
                inline=False
            )

            embed.add_field(
                name="📋 Guidelines",
                value="• Provide detailed information about your inquiry\n• Be respectful to staff and other members\n• Do not spam or ping staff directly",
                inline=False
            )

            view = TicketControlView(self, ticket_id)
            await channel.send(embed=embed, view=view)

            logger.info(f"Created ticket {ticket_id} for {user} in guild {guild.id}")
            return ticket_id

        except Exception as e:
            logger.error(f"Error creating premium ticket: {e}")
            return 0

    async def get_ticket_statistics(self, guild_id: int) -> Dict:
        """Get ticket statistics for guild"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Get basic counts
            cursor.execute('SELECT COUNT(*) FROM premium_tickets WHERE guild_id = ?', (guild_id,))
            total_tickets = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM premium_tickets WHERE guild_id = ? AND status = ?', 
                         (guild_id, 'open'))
            open_tickets = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM premium_tickets WHERE guild_id = ? AND status = ?', 
                         (guild_id, 'closed'))
            closed_tickets = cursor.fetchone()[0]

            # Get wealth statistics
            cursor.execute('SELECT COALESCE(SUM(verified_wealth), 0), COALESCE(AVG(verified_wealth), 0) FROM premium_tickets WHERE guild_id = ?', 
                         (guild_id,))
            wealth_result = cursor.fetchone()
            total_wealth = wealth_result[0] if wealth_result else 0
            average_wealth = wealth_result[1] if wealth_result else 0

            conn.close()

            return {
                'total_tickets': total_tickets,
                'open_tickets': open_tickets,
                'closed_tickets': closed_tickets,
                'total_wealth': total_wealth,
                'average_wealth': average_wealth
            }

        except Exception as e:
            logger.error(f"Error getting ticket statistics: {e}")
            return {
                'total_tickets': 0,
                'open_tickets': 0,
                'closed_tickets': 0,
                'total_wealth': 0.0,
                'average_wealth': 0.0
            }

class TicketPanelView(discord.ui.View):
    """View for ticket panel with create ticket button"""

    def __init__(self, ticket_system):
        super().__init__(timeout=None)
        self.ticket_system = ticket_system

    @discord.ui.button(label="🎫 Create Ticket", style=discord.ButtonStyle.primary, custom_id="create_ticket")
    async def create_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Create a new ticket"""
        try:
            if not isinstance(interaction.user, discord.Member):
                await interaction.response.send_message("❌ This can only be used in a server!", ephemeral=True)
                return

            await interaction.response.defer(ephemeral=True)

            # Check if user already has an open ticket
            conn = sqlite3.connect(self.ticket_system.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT ticket_id FROM premium_tickets 
                WHERE guild_id = ? AND user_id = ? AND status = 'open'
            ''', (interaction.guild.id, interaction.user.id))

            existing = cursor.fetchone()
            conn.close()

            if existing:
                embed = discord.Embed(
                    title="❌ Ticket Already Exists",
                    description=f"You already have an open ticket: **#{existing[0]:04d}**",
                    color=0xFF0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            # Create the ticket
            ticket_id = await self.ticket_system.create_premium_ticket(interaction.user)

            if ticket_id:
                embed = discord.Embed(
                    title="✅ Ticket Created",
                    description=f"Your ticket **#{ticket_id:04d}** has been created!\n\nA private channel will be available shortly.",
                    color=0x00FF00
                )
            else:
                embed = discord.Embed(
                    title="❌ Creation Failed",
                    description="Failed to create ticket. Please try again later.",
                    color=0xFF0000
                )

            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in create_ticket: {e}")
            await interaction.followup.send("❌ An error occurred while creating your ticket.", ephemeral=True)

class TicketControlView(discord.ui.View):
    """View for ticket control buttons"""

    def __init__(self, ticket_system, ticket_id: int):
        super().__init__(timeout=None)
        self.ticket_system = ticket_system
        self.ticket_id = ticket_id

    @discord.ui.button(label="🔒 Close Ticket", style=discord.ButtonStyle.danger, custom_id="close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Close the ticket"""
        try:
            # Check permissions
            if not isinstance(interaction.user, discord.Member):
                return

            # Check if user is ticket owner or has manage channels permission
            conn = sqlite3.connect(self.ticket_system.db_path)
            cursor = conn.cursor()

            cursor.execute('SELECT user_id FROM premium_tickets WHERE ticket_id = ?', (self.ticket_id,))
            result = cursor.fetchone()
            conn.close()

            if not result:
                await interaction.response.send_message("❌ Ticket not found!", ephemeral=True)
                return

            ticket_owner_id = result[0]

            if (interaction.user.id != ticket_owner_id and 
                not interaction.user.guild_permissions.manage_channels):
                await interaction.response.send_message("❌ You don't have permission to close this ticket!", ephemeral=True)
                return

            await interaction.response.defer()

            # Update ticket status
            conn = sqlite3.connect(self.ticket_system.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE premium_tickets 
                SET status = 'closed', closed_at = ? 
                WHERE ticket_id = ?
            ''', (datetime.now(timezone.utc), self.ticket_id))
            conn.commit()
            conn.close()

            # Send closure message
            embed = discord.Embed(
                title="🔒 Ticket Closed",
                description=f"Ticket #{self.ticket_id:04d} has been closed.",
                color=0xFF0000,
                timestamp=datetime.now(timezone.utc)
            )
            embed.add_field(
                name="Closed by",
                value=interaction.user.mention,
                inline=True
            )

            await interaction.followup.send(embed=embed)

            # Delete channel after 30 seconds
            await asyncio.sleep(30)
            try:
                await interaction.channel.delete()
            except:
                pass

        except Exception as e:
            logger.error(f"Error closing ticket: {e}")
            await interaction.followup.send("❌ An error occurred while closing the ticket.", ephemeral=True)

# Register ticket system commands
async def setup_ticket_commands(bot):
    """Setup ticket system slash commands"""
    logger.info("Setting up ticket system slash commands...")

    @bot.tree.command(name="ticket-panel", description="🎫 Create a premium ticket panel (Admin only)")
    @app_commands.describe(channel="Channel to create the ticket panel in")
    @app_commands.default_permissions(administrator=True)
    async def create_ticket_panel_command(interaction: discord.Interaction, channel: discord.TextChannel):
        """Create ticket panel command"""
        if not interaction.user.guild_permissions.administrator:
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only administrators can create ticket panels.",
                color=0xFF0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer()

        # Get the global ticket system instance
        if hasattr(bot, 'ticket_system') and bot.ticket_system:
            success = await bot.ticket_system.create_ticket_panel(interaction.guild.id, channel)
        else:
            success = False

        if success:
            embed = discord.Embed(
                title="✅ Ticket Panel Created",
                description=f"Premium ticket panel has been created in {channel.mention}",
                color=0x00FF00
            )
        else:
            embed = discord.Embed(
                title="❌ Creation Failed",
                description="Failed to create ticket panel. Check logs for details.",
                color=0xFF0000
            )

        await interaction.followup.send(embed=embed, ephemeral=True)

    @bot.tree.command(name="ticket-config", description="⚙️ Configure ticket panel settings (Admin only)")
    @app_commands.describe(
        title="Panel title",
        description="Panel description",
        color="Embed color (hex without #)",
        require_verification="Require cryptocurrency verification"
    )
    @app_commands.default_permissions(administrator=True)
    async def configure_ticket_panel(
        interaction: discord.Interaction,
        title: Optional[str] = None,
        description: Optional[str] = None,
        color: Optional[str] = None,
        require_verification: Optional[bool] = None
    ):
        """Configure ticket panel"""
        if not interaction.user.guild_permissions.administrator:
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only administrators can configure ticket panels.",
                color=0xFF0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)

        # Get the global ticket system instance
        if hasattr(bot, 'ticket_system') and bot.ticket_system:
            success = await bot.ticket_system.configure_panel(
                interaction.guild.id, title, description, color, require_verification
            )
            
            changes = []
            if title:
                changes.append(f"Title: {title}")
            if description:
                changes.append("Description updated")
            if color:
                changes.append(f"Color: #{color}")
            if require_verification is not None:
                changes.append(f"Wealth verification: {'Enabled' if require_verification else 'Disabled'}")

            if success and changes:
                embed = discord.Embed(
                    title="✅ Configuration Updated",
                    description="Panel configuration has been updated:\n\n" + "\n".join(f"• {change}" for change in changes),
                    color=0x00FF00
                )
            elif changes:
                embed = discord.Embed(
                    title="⚠️ Partial Update",
                    description="Some configuration changes were applied.",
                    color=0xFFAA00
                )
            else:
                embed = discord.Embed(
                    title="ℹ️ No Changes",
                    description="No configuration changes were made.",
                    color=0x3498DB
                )
        else:
            embed = discord.Embed(
                title="❌ System Error",
                description="Ticket system not available.",
                color=0xFF0000
            )

        await interaction.followup.send(embed=embed, ephemeral=True)

    @bot.tree.command(name="ticket-stats", description="📊 View premium ticket system statistics (Admin only)")
    @app_commands.default_permissions(administrator=True)
    async def ticket_stats_command(interaction: discord.Interaction):
        """View premium ticket system statistics"""
        if not interaction.user.guild_permissions.administrator:
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only administrators can view ticket statistics.",
                color=0xFF0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer()

        # Get the global ticket system instance
        if hasattr(bot, 'ticket_system') and bot.ticket_system:
            stats = await bot.ticket_system.get_ticket_statistics(interaction.guild.id)
        else:
            stats = None

        if not stats:
            embed = discord.Embed(
                title="📊 Ticket Statistics",
                description="No ticket data available for this server.",
                color=0x3498DB
            )
            await interaction.followup.send(embed=embed)
            return

        # Create comprehensive statistics embed
        embed = discord.Embed(
            title="📊 Premium Ticket System Statistics",
            description="Comprehensive overview of your exclusive support system",
            color=0xFFD700,
            timestamp=datetime.now(timezone.utc)
        )

        # Add main statistics
        embed.add_field(
            name="🎫 Ticket Overview",
            value=f"**Total Tickets:** {stats['total_tickets']:,}\n**Open Tickets:** {stats['open_tickets']:,}\n**Closed Tickets:** {stats['closed_tickets']:,}",
            inline=True
        )

        # Add wealth statistics
        embed.add_field(
            name="💎 Wealth Statistics",
            value=f"**Total Verified Wealth:** ${stats['total_wealth']:,.2f}\n**Average Wealth:** ${stats['average_wealth']:,.2f}\n**Premium Users:** {stats['total_tickets']:,}",
            inline=True
        )

        # Add system health
        system_health = "🟢 Excellent" if stats['open_tickets'] < 10 else "🟡 Busy" if stats['open_tickets'] < 20 else "🔴 High Load"
        embed.add_field(
            name="⚡ System Status",
            value=f"**Health:** {system_health}\n**AI Status:** 🤖 Active\n**Response Time:** < 30 seconds",
            inline=True
        )

        # Add performance metrics
        if stats['total_tickets'] > 0:
            close_rate = (stats['closed_tickets'] / stats['total_tickets']) * 100
            embed.add_field(
                name="📈 Performance Metrics",
                value=f"**Resolution Rate:** {close_rate:.1f}%\n**AI Responses:** 24/7 Available\n**Staff Response:** < 24h",
                inline=False
            )

        embed.set_footer(text="Premium Ticket System • Powered by AI & Blockchain")
        await interaction.followup.send(embed=embed)

    logger.info("✅ Ticket system commands registered successfully")
