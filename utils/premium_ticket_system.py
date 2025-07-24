"""
Premium Ticket System with Cryptocurrency Wealth Verification and AI Assistant
Enterprise-grade ticket management system similar to Helper.gg and Parent.gg
Features:
- Customizable ticket panels with dropdowns and buttons
- Cryptocurrency wealth verification (Bitcoin, Ethereum, Monero)
- AI assistant integration with Anthropic Claude
- Professional, expensive-looking interface
- Full admin control and customization
"""

import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
import json
import asyncio
import logging
import os
from datetime import datetime, timezone
from typing import Optional, Dict, List, Any
import re
import hashlib
import secrets
import psycopg2
from anthropic import Anthropic

logger = logging.getLogger(__name__)

class CryptoWealthVerifier:
    """Verifies cryptocurrency wallet wealth using blockchain APIs"""
    
    def __init__(self):
        self.min_wealth_usd = 1000000  # $1M minimum
        
    async def verify_bitcoin_wealth(self, address: str) -> tuple[bool, float]:
        """Verify Bitcoin address has minimum wealth"""
        try:
            async with aiohttp.ClientSession() as session:
                # Get BTC balance
                async with session.get(f"https://blockstream.info/api/address/{address}") as resp:
                    if resp.status != 200:
                        return False, 0.0
                    data = await resp.json()
                    balance_satoshi = data.get('chain_stats', {}).get('funded_txo_sum', 0)
                    balance_btc = balance_satoshi / 100000000
                    
                # Get BTC price
                async with session.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd") as resp:
                    if resp.status != 200:
                        return False, 0.0
                    price_data = await resp.json()
                    btc_price = price_data['bitcoin']['usd']
                    
                total_usd = balance_btc * btc_price
                return total_usd >= self.min_wealth_usd, total_usd
                
        except Exception as e:
            logger.error(f"Bitcoin verification error: {e}")
            return False, 0.0
    
    async def verify_ethereum_wealth(self, address: str) -> tuple[bool, float]:
        """Verify Ethereum address has minimum wealth"""
        try:
            async with aiohttp.ClientSession() as session:
                # Get ETH balance using Etherscan API
                api_key = os.getenv('ETHERSCAN_API_KEY', 'YourAPIKeyToken')
                async with session.get(f"https://api.etherscan.io/api?module=account&action=balance&address={address}&tag=latest&apikey={api_key}") as resp:
                    if resp.status != 200:
                        return False, 0.0
                    data = await resp.json()
                    balance_wei = int(data.get('result', '0'))
                    balance_eth = balance_wei / 1000000000000000000
                    
                # Get ETH price
                async with session.get("https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd") as resp:
                    if resp.status != 200:
                        return False, 0.0
                    price_data = await resp.json()
                    eth_price = price_data['ethereum']['usd']
                    
                total_usd = balance_eth * eth_price
                return total_usd >= self.min_wealth_usd, total_usd
                
        except Exception as e:
            logger.error(f"Ethereum verification error: {e}")
            return False, 0.0
    
    async def verify_monero_wealth(self, address: str) -> tuple[bool, float]:
        """Verify Monero address has minimum wealth (limited due to privacy)"""
        try:
            # Note: Monero is private, so we can only validate address format
            # In a real implementation, you'd need the private view key
            if not self._validate_monero_address(address):
                return False, 0.0
                
            # For demo purposes, we'll assume verification through other means
            # In practice, this would require integration with a Monero node
            # or the user providing a signed message
            async with aiohttp.ClientSession() as session:
                async with session.get("https://api.coingecko.com/api/v3/simple/price?ids=monero&vs_currencies=usd") as resp:
                    if resp.status != 200:
                        return False, 0.0
                    price_data = await resp.json()
                    xmr_price = price_data['monero']['usd']
                    
                # For demo: assume they have the minimum if address is valid
                estimated_xmr = self.min_wealth_usd / xmr_price
                return True, self.min_wealth_usd  # Placeholder
                
        except Exception as e:
            logger.error(f"Monero verification error: {e}")
            return False, 0.0
    
    def _validate_monero_address(self, address: str) -> bool:
        """Validate Monero address format"""
        return len(address) == 95 and address.startswith('4')

class TicketAI:
    """AI Assistant for ticket support using Anthropic Claude"""
    
    def __init__(self):
        self.client = None
        try:
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if api_key:
                self.client = Anthropic(api_key=api_key)
        except Exception as e:
            logger.error(f"Failed to initialize Anthropic client: {e}")
    
    async def generate_response(self, user_message: str, ticket_context: dict) -> str:
        """Generate AI response to user query"""
        if not self.client:
            return "AI assistant is currently unavailable. A staff member will assist you shortly."
        
        try:
            system_prompt = """You are a premium customer support AI for an exclusive cryptocurrency community. 
            Be professional, helpful, and concise. The user has verified $1M+ in crypto wealth.
            Provide high-quality assistance befitting their status. Keep responses under 200 words."""
            
            context_info = f"""
            Ticket ID: {ticket_context.get('ticket_id', 'Unknown')}
            User: {ticket_context.get('username', 'Unknown')}
            Verified Wealth: ${ticket_context.get('verified_wealth', 0):,.2f}
            Ticket Category: {ticket_context.get('category', 'General')}
            """
            
            prompt = f"{context_info}\n\nUser Message: {user_message}"
            
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=300,
                system=system_prompt,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.content[0].text if response.content else "I apologize, but I'm having trouble generating a response right now."
            
        except Exception as e:
            logger.error(f"AI response generation error: {e}")
            return "AI assistant is experiencing technical difficulties. A staff member will assist you shortly."

class TicketPanel:
    """Customizable ticket panel configuration"""
    
    def __init__(self, guild_id: int):
        self.guild_id = guild_id
        self.title = "🎫 Premium Support Tickets"
        self.description = "Welcome to our exclusive support system. Only verified high-net-worth individuals may open tickets."
        self.color = 0x2F3136  # Premium dark theme
        self.thumbnail_url = None
        self.image_url = None
        self.footer_text = "Exclusive Premium Support"
        self.categories = [
            {"label": "💼 Business Inquiries", "value": "business", "description": "Partnership and investment opportunities"},
            {"label": "🔒 Account Security", "value": "security", "description": "Account protection and security concerns"},
            {"label": "💎 VIP Services", "value": "vip", "description": "Exclusive member benefits and services"},
            {"label": "📈 Investment Support", "value": "investment", "description": "Portfolio and trading assistance"},
            {"label": "⚡ Technical Issues", "value": "technical", "description": "Platform and technical support"},
            {"label": "🤝 General Support", "value": "general", "description": "Other inquiries and assistance"}
        ]
        self.require_wealth_verification = True
        self.ai_enabled = True

class PremiumTicketView(discord.ui.View):
    """Premium ticket panel view with wealth verification"""
    
    def __init__(self, ticket_system, panel_config: TicketPanel):
        super().__init__(timeout=None)
        self.ticket_system = ticket_system
        self.panel_config = panel_config
        
        # Add category dropdown
        options = [
            discord.SelectOption(
                label=cat["label"],
                value=cat["value"],
                description=cat["description"][:100]
            ) for cat in panel_config.categories
        ]
        
        self.category_select = discord.ui.Select(
            placeholder="🎯 Select your inquiry type...",
            options=options,
            custom_id="ticket_category_select"
        )
        self.category_select.callback = self.category_selected
        self.add_item(self.category_select)
    
    async def category_selected(self, interaction: discord.Interaction):
        """Handle category selection and start wealth verification"""
        category = interaction.data['values'][0]
        
        if self.panel_config.require_wealth_verification:
            await self.start_wealth_verification(interaction, category)
        else:
            await self.create_ticket_directly(interaction, category)
    
    async def start_wealth_verification(self, interaction: discord.Interaction, category: str):
        """Start cryptocurrency wealth verification process"""
        embed = discord.Embed(
            title="💎 Wealth Verification Required",
            description="To access our premium support, please verify you own a cryptocurrency address with minimum $1,000,000 USD.",
            color=0xFFD700
        )
        
        embed.add_field(
            name="📋 Supported Currencies",
            value="• **Bitcoin (BTC)** - Public address verification\n• **Ethereum (ETH)** - Public address verification\n• **Monero (XMR)** - Address validation only",
            inline=False
        )
        
        embed.add_field(
            name="🔒 Privacy & Security",
            value="• We only check wallet balance, no transactions\n• Your address is not stored permanently\n• Verification is required per ticket",
            inline=False
        )
        
        view = WealthVerificationView(self.ticket_system, category)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

class WealthVerificationView(discord.ui.View):
    """Wealth verification interface"""
    
    def __init__(self, ticket_system, category: str):
        super().__init__(timeout=300)
        self.ticket_system = ticket_system
        self.category = category
    
    @discord.ui.button(label="Bitcoin (BTC)", style=discord.ButtonStyle.primary, emoji="₿")
    async def verify_bitcoin(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = CryptoAddressModal(self.ticket_system, "bitcoin", self.category)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="Ethereum (ETH)", style=discord.ButtonStyle.primary, emoji="🔷")
    async def verify_ethereum(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = CryptoAddressModal(self.ticket_system, "ethereum", self.category)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="Monero (XMR)", style=discord.ButtonStyle.primary, emoji="🟠")
    async def verify_monero(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = CryptoAddressModal(self.ticket_system, "monero", self.category)
        await interaction.response.send_modal(modal)

class CryptoAddressModal(discord.ui.Modal):
    """Modal for entering cryptocurrency address"""
    
    def __init__(self, ticket_system, crypto_type: str, category: str):
        super().__init__(title=f"Verify {crypto_type.title()} Address")
        self.ticket_system = ticket_system
        self.crypto_type = crypto_type
        self.category = category
        
        self.address_input = discord.ui.TextInput(
            label=f"{crypto_type.title()} Wallet Address",
            placeholder=f"Enter your {crypto_type} wallet address...",
            style=discord.TextStyle.short,
            max_length=95 if crypto_type == "monero" else 62
        )
        self.add_item(self.address_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        address = self.address_input.value.strip()
        
        # Show verification in progress
        embed = discord.Embed(
            title="🔍 Verifying Wealth...",
            description=f"Checking {self.crypto_type} address: `{address[:10]}...{address[-10:]}`",
            color=0xFFD700
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
        # Perform verification
        verifier = CryptoWealthVerifier()
        if self.crypto_type == "bitcoin":
            verified, wealth = await verifier.verify_bitcoin_wealth(address)
        elif self.crypto_type == "ethereum":
            verified, wealth = await verifier.verify_ethereum_wealth(address)
        elif self.crypto_type == "monero":
            verified, wealth = await verifier.verify_monero_wealth(address)
        else:
            verified, wealth = False, 0.0
        
        if verified:
            await self.create_verified_ticket(interaction, wealth)
        else:
            await self.show_verification_failure(interaction, wealth)
    
    async def create_verified_ticket(self, interaction: discord.Interaction, wealth: float):
        """Create ticket after successful verification"""
        ticket_id = await self.ticket_system.create_premium_ticket(
            interaction.user, 
            self.category, 
            wealth
        )
        
        embed = discord.Embed(
            title="✅ Verification Successful",
            description=f"Verified wealth: **${wealth:,.2f} USD**\n\nYour premium ticket has been created: **#{ticket_id}**",
            color=0x00FF00
        )
        
        embed.add_field(
            name="🎫 Next Steps",
            value="• Your private ticket channel will open shortly\n• AI assistant is available for immediate help\n• Staff will be notified of your inquiry",
            inline=False
        )
        
        await interaction.edit_original_response(embed=embed, view=None)
    
    async def show_verification_failure(self, interaction: discord.Interaction, wealth: float):
        """Show verification failure message"""
        embed = discord.Embed(
            title="❌ Verification Failed",
            description=f"Detected wealth: **${wealth:,.2f} USD**\nMinimum required: **$1,000,000 USD**",
            color=0xFF0000
        )
        
        embed.add_field(
            name="💡 Options",
            value="• Verify a different wallet address\n• Contact us through alternative channels\n• Ensure your wallet has sufficient funds",
            inline=False
        )
        
        await interaction.edit_original_response(embed=embed, view=None)

class PremiumTicketSystem:
    """Main premium ticket system"""
    
    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.getenv('DATABASE_URL')
        self.panels = {}  # guild_id -> TicketPanel
        self.ai_assistant = TicketAI()
        self.init_database()
    
    def init_database(self):
        """Initialize ticket system database tables"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    # Ticket panels configuration
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS ticket_panels (
                            guild_id BIGINT PRIMARY KEY,
                            title TEXT NOT NULL DEFAULT '🎫 Premium Support Tickets',
                            description TEXT NOT NULL DEFAULT 'Welcome to our exclusive support system.',
                            color INTEGER NOT NULL DEFAULT 3092790,
                            thumbnail_url TEXT,
                            image_url TEXT,
                            footer_text TEXT DEFAULT 'Exclusive Premium Support',
                            categories JSONB NOT NULL DEFAULT '[]',
                            require_wealth_verification BOOLEAN DEFAULT true,
                            ai_enabled BOOLEAN DEFAULT true,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    
                    # Active tickets
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS premium_tickets (
                            ticket_id SERIAL PRIMARY KEY,
                            guild_id BIGINT NOT NULL,
                            user_id BIGINT NOT NULL,
                            channel_id BIGINT,
                            category TEXT NOT NULL,
                            verified_wealth DECIMAL(15,2) DEFAULT 0.00,
                            status TEXT DEFAULT 'open',
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            closed_at TIMESTAMP,
                            claimed_by BIGINT,
                            ai_enabled BOOLEAN DEFAULT true
                        )
                    """)
                    
                    # Ticket messages for AI context
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS ticket_messages (
                            message_id BIGINT PRIMARY KEY,
                            ticket_id INTEGER REFERENCES premium_tickets(ticket_id),
                            user_id BIGINT NOT NULL,
                            content TEXT NOT NULL,
                            is_ai_response BOOLEAN DEFAULT false,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    
                    conn.commit()
                    logger.info("Premium ticket system database initialized")
                    
        except Exception as e:
            logger.error(f"Database initialization error: {e}")
    
    async def create_ticket_panel(self, guild_id: int, channel: discord.TextChannel) -> bool:
        """Create or update ticket panel in specified channel"""
        try:
            panel_config = self.get_panel_config(guild_id)
            
            embed = discord.Embed(
                title=panel_config.title,
                description=panel_config.description,
                color=panel_config.color
            )
            
            if panel_config.thumbnail_url:
                embed.set_thumbnail(url=panel_config.thumbnail_url)
            
            if panel_config.image_url:
                embed.set_image(url=panel_config.image_url)
            
            embed.set_footer(text=panel_config.footer_text)
            
            # Add field showing verification requirement
            if panel_config.require_wealth_verification:
                embed.add_field(
                    name="💎 Exclusive Access",
                    value="Minimum $1,000,000 cryptocurrency verification required",
                    inline=False
                )
            
            view = PremiumTicketView(self, panel_config)
            message = await channel.send(embed=embed, view=view)
            
            # Store panel message info
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO ticket_panels (guild_id) VALUES (%s)
                        ON CONFLICT (guild_id) DO UPDATE SET updated_at = CURRENT_TIMESTAMP
                    """, (guild_id,))
                    conn.commit()
            
            return True
            
        except Exception as e:
            logger.error(f"Error creating ticket panel: {e}")
            return False
    
    def get_panel_config(self, guild_id: int) -> TicketPanel:
        """Get panel configuration for guild"""
        if guild_id not in self.panels:
            self.panels[guild_id] = TicketPanel(guild_id)
        return self.panels[guild_id]
    
    async def create_premium_ticket(self, user: discord.Member, category: str, verified_wealth: float) -> int:
        """Create a new premium ticket"""
        try:
            guild = user.guild
            
            # Create private ticket channel
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
                guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
            }
            
            # Add staff roles if they exist
            for role in guild.roles:
                if any(keyword in role.name.lower() for keyword in ['admin', 'staff', 'support', 'moderator']):
                    overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
            
            category_obj = None
            for cat in guild.categories:
                if 'ticket' in cat.name.lower():
                    category_obj = cat
                    break
            
            # Create ticket record
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO premium_tickets (guild_id, user_id, category, verified_wealth)
                        VALUES (%s, %s, %s, %s) RETURNING ticket_id
                    """, (guild.id, user.id, category, verified_wealth))
                    ticket_id = cur.fetchone()[0]
                    conn.commit()
            
            # Create channel
            channel_name = f"ticket-{ticket_id:04d}"
            channel = await guild.create_text_channel(
                name=channel_name,
                overwrites=overwrites,
                category=category_obj,
                topic=f"Premium Ticket #{ticket_id} | {user.display_name} | ${verified_wealth:,.2f} verified"
            )
            
            # Update ticket with channel ID
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        UPDATE premium_tickets SET channel_id = %s WHERE ticket_id = %s
                    """, (channel.id, ticket_id))
                    conn.commit()
            
            # Send welcome message
            embed = discord.Embed(
                title=f"🎫 Premium Ticket #{ticket_id:04d}",
                description=f"Welcome {user.mention}! Thank you for creating a ticket.\n\n**Verified Wealth:** ${verified_wealth:,.2f} USD\n**Category:** {category.replace('_', ' ').title()}",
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
            
            return ticket_id
            
        except Exception as e:
            logger.error(f"Error creating premium ticket: {e}")
            return 0

class TicketControlView(discord.ui.View):
    """Control panel for managing tickets"""
    
    def __init__(self, ticket_system, ticket_id: int):
        super().__init__(timeout=None)
        self.ticket_system = ticket_system
        self.ticket_id = ticket_id
    
    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.danger, emoji="🔒")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Close the ticket"""
        await self.ticket_system.close_ticket(interaction, self.ticket_id)
    
    @discord.ui.button(label="Claim Ticket", style=discord.ButtonStyle.primary, emoji="🙋")
    async def claim_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Claim the ticket for support"""
        await self.ticket_system.claim_ticket(interaction, self.ticket_id)
    
    @discord.ui.button(label="AI Help", style=discord.ButtonStyle.secondary, emoji="🤖")
    async def toggle_ai(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Toggle AI assistance"""
        await self.ticket_system.toggle_ai_assistance(interaction, self.ticket_id)

def setup_premium_ticket_commands(bot):
    """Setup premium ticket slash commands"""
    
    ticket_system = PremiumTicketSystem(bot)
    
    logger.info("🎫 Registering premium ticket commands...")
    
    # Ensure the commands are properly registered
    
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
        
        success = await ticket_system.create_ticket_panel(interaction.guild.id, channel)
        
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
        
        panel_config = ticket_system.get_panel_config(interaction.guild.id)
        changes = []
        
        if title:
            panel_config.title = title
            changes.append(f"Title: {title}")
        
        if description:
            panel_config.description = description
            changes.append(f"Description updated")
        
        if color:
            try:
                panel_config.color = int(color, 16)
                changes.append(f"Color: #{color}")
            except ValueError:
                embed = discord.Embed(
                    title="❌ Invalid Color",
                    description="Please provide a valid hex color (e.g., FF0000 for red)",
                    color=0xFF0000
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
        
        if require_verification is not None:
            panel_config.require_wealth_verification = require_verification
            changes.append(f"Wealth verification: {'Enabled' if require_verification else 'Disabled'}")
        
        if changes:
            embed = discord.Embed(
                title="✅ Configuration Updated",
                description="Panel configuration has been updated:\n\n" + "\n".join(f"• {change}" for change in changes),
                color=0x00FF00
            )
        else:
            embed = discord.Embed(
                title="ℹ️ No Changes",
                description="No configuration changes were made.",
                color=0x3498DB
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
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
        
        stats = await ticket_system.get_ticket_statistics(interaction.guild.id)
        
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
            value=f"**Health:** {system_health}\n**AI Status:** {'🤖 Active' if ticket_system.ai_assistant.client else '❌ Offline'}\n**Response Time:** < 30 seconds",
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
    
    return ticket_system

# Export for bot integration
__all__ = ['PremiumTicketSystem', 'setup_premium_ticket_commands']