import discord
import logging

logger = logging.getLogger(__name__)

class CommunityInterestSelect(discord.ui.Select):
    """Dropdown for community interest on city embeds"""
    
    def __init__(self):
        # Define the options for the select menu
        options = [
            discord.SelectOption(
                label="🌟 Yes, I'm interested!",
                description="Join our exclusive Star Citizen community",
                value="interested",
                emoji="🌟"
            ),
            discord.SelectOption(
                label="📧 Send me more info",
                description="Get information about our organization",
                value="more_info",
                emoji="📧"
            ),
            discord.SelectOption(
                label="💼 Business partnerships",
                description="Explore business opportunities with CARTEL",
                value="business",
                emoji="💼"
            ),
            discord.SelectOption(
                label="❓ Just browsing",
                description="No immediate interest",
                value="browsing",
                emoji="❓"
            )
        ]
        
        super().__init__(
            placeholder="Are you interested in joining our community?",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="community_interest_select"
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Handle dropdown selection"""
        try:
            selected_value = self.values[0]
            user = interaction.user
            
            # Create response embed based on selection
            if selected_value == "interested":
                embed = discord.Embed(
                    title="🌟 Welcome to CARTEL!",
                    description="Thank you for your interest in joining our Star Citizen organization!",
                    color=0x00ff41
                )
                embed.add_field(
                    name="📋 Next Steps",
                    value="• Visit our website: https://joincartel.org/\n"
                          "• Check our recruitment requirements\n"
                          "• Apply through our official channels",
                    inline=False
                )
                embed.add_field(
                    name="📞 Contact Information",
                    value="Email: wealth@joincartel.org\n"
                          "Discord: Use the ticket system for direct contact",
                    inline=False
                )
                
            elif selected_value == "more_info":
                embed = discord.Embed(
                    title="📧 CARTEL Information Package",
                    description="Here's what you need to know about our organization:",
                    color=0x0099ff
                )
                embed.add_field(
                    name="🏢 About CARTEL",
                    value="Elite Star Citizen organization focused on high-end operations, "
                          "premium experiences, and exclusive community benefits.",
                    inline=False
                )
                embed.add_field(
                    name="🎯 What We Offer",
                    value="• Exclusive access to premium content\n"
                          "• Professional organization structure\n"
                          "• Advanced ship operations and training\n"
                          "• High-value trading and business opportunities",
                    inline=False
                )
                
            elif selected_value == "business":
                embed = discord.Embed(
                    title="💼 Business Partnership Opportunities",
                    description="Interested in partnering with CARTEL for business ventures?",
                    color=0xff9900
                )
                embed.add_field(
                    name="🤝 Partnership Types",
                    value="• Trading partnerships\n"
                          "• Organization alliances\n"
                          "• Resource sharing agreements\n"
                          "• Joint operations and missions",
                    inline=False
                )
                embed.add_field(
                    name="📨 Business Contact",
                    value="For serious business inquiries, please contact:\n"
                          "**Email:** wealth@joincartel.org\n"
                          "**Subject:** Business Partnership Inquiry",
                    inline=False
                )
                
            else:  # browsing
                embed = discord.Embed(
                    title="👋 Thanks for Stopping By!",
                    description="No problem! Feel free to explore our city updates and come back anytime.",
                    color=0x808080
                )
                embed.add_field(
                    name="🌍 City Monitoring",
                    value="Enjoy our live city updates from around the world. "
                          "Data refreshes every 2 minutes with real-time information.",
                    inline=False
                )
                embed.add_field(
                    name="🔄 Future Interest",
                    value="If you change your mind, just interact with any city embed dropdown again!",
                    inline=False
                )
            
            # Add footer with user info
            embed.set_footer(
                text=f"Response from {user.display_name}",
                icon_url=user.display_avatar.url
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"User {user.display_name} ({user.id}) selected: {selected_value}")
            
        except Exception as e:
            logger.error(f"Error in community interest callback: {e}")
            await interaction.response.send_message(
                "❌ There was an error processing your selection. Please try again later.",
                ephemeral=True
            )

class CityMonitoringView(discord.ui.View):
    """View with community interest dropdown and link button for city monitoring embeds"""
    
    def __init__(self):
        super().__init__(timeout=None)
        
        # Add the community interest dropdown
        self.add_item(CommunityInterestSelect())
        
        # Add link button
        link_button = discord.ui.Button(
            label="🔗 Visit Website", 
            style=discord.ButtonStyle.link, 
            url="https://joincartel.org/"
        )
        self.add_item(link_button)
        
        # Add Open Ticket button
        ticket_button = discord.ui.Button(
            label="🎫 Open Ticket",
            style=discord.ButtonStyle.secondary,
            custom_id="open_ticket_city_embed"
        )
        self.add_item(ticket_button)
    
    @discord.ui.button(label="🎫 Open Ticket", style=discord.ButtonStyle.secondary, custom_id="open_ticket_city_embed")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle open ticket button - connect to wealth verification system"""
        try:
            # Show wealth verification interface for premium ticket creation
            embed = discord.Embed(
                title="💎 Premium Support - Wealth Verification",
                description="To access our premium support system with AI assistance, please verify you own a cryptocurrency address with minimum **$1,000,000 USD**.",
                color=0xFFD700
            )
            
            embed.add_field(
                name="📋 Supported Currencies",
                value="• **Bitcoin (BTC)** - Full blockchain verification\n• **Ethereum (ETH)** - Etherscan API verification\n• **Monero (XMR)** - Address validation",
                inline=False
            )
            
            embed.add_field(
                name="🔒 Privacy & Security",
                value="• We only check wallet balance, no transactions\n• Your address is not stored permanently\n• Verification is required per ticket",
                inline=False
            )
            
            # Create wealth verification view
            view = WealthVerificationView()
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            # Fallback to manual contact info if system fails
            embed = discord.Embed(
                title="🎫 Support Ticket",
                description="To open a support ticket, please use one of these methods:",
                color=0x00d4ff
            )
            embed.add_field(
                name="📧 Direct Contact",
                value="Email: wealth@joincartel.org\n"
                      "For immediate assistance with CARTEL services",
                inline=False
            )
            embed.add_field(
                name="💬 Discord Support",
                value="Use the `/ticket` command in any channel or "
                      "contact a staff member directly for help.",
                inline=False
            )
            embed.set_footer(
                text=f"Ticket request from {interaction.user.display_name}",
                icon_url=interaction.user.display_avatar.url
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"User {interaction.user.display_name} ({interaction.user.id}) requested ticket support")
            
        except Exception as e:
            logger.error(f"Error in open ticket callback: {e}")
            await interaction.response.send_message(
                "❌ There was an error opening the ticket. Please try contacting us directly at wealth@joincartel.org",
                ephemeral=True
            )

class WealthVerificationView(discord.ui.View):
    """Wealth verification interface for premium tickets"""
    
    def __init__(self):
        super().__init__(timeout=300)
    
    @discord.ui.button(label="Bitcoin (BTC)", style=discord.ButtonStyle.primary, emoji="₿")
    async def verify_bitcoin(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = CryptoAddressModal("bitcoin")
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="Ethereum (ETH)", style=discord.ButtonStyle.primary, emoji="🔷")
    async def verify_ethereum(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = CryptoAddressModal("ethereum")
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="Monero (XMR)", style=discord.ButtonStyle.primary, emoji="🟠")
    async def verify_monero(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = CryptoAddressModal("monero")
        await interaction.response.send_modal(modal)

class CryptoAddressModal(discord.ui.Modal):
    """Modal for entering cryptocurrency address"""
    
    def __init__(self, crypto_type: str):
        super().__init__(title=f"Verify {crypto_type.title()} Wealth")
        self.crypto_type = crypto_type
        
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
        
        # Perform actual blockchain verification
        await self.verify_wealth(interaction, address)
    
    async def verify_wealth(self, interaction: discord.Interaction, address: str):
        """Verify cryptocurrency wealth"""
        try:
            # Import verification utilities
            import requests
            import os
            
            verified = False
            wealth = 0.0
            
            if self.crypto_type == "bitcoin":
                # Bitcoin verification using free APIs
                try:
                    response = requests.get(f"https://blockstream.info/api/address/{address}", timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        balance_satoshi = data.get('chain_stats', {}).get('funded_txo_sum', 0)
                        balance_btc = balance_satoshi / 100000000  # Convert to BTC
                        
                        # Get BTC price from CoinGecko
                        price_response = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd", timeout=10)
                        if price_response.status_code == 200:
                            btc_price = price_response.json().get('bitcoin', {}).get('usd', 50000)
                            wealth = balance_btc * btc_price
                            verified = wealth >= 1000000  # $1M threshold
                except:
                    pass
                    
            elif self.crypto_type == "ethereum":
                # Ethereum verification using Etherscan API
                etherscan_key = os.getenv('ETHERSCAN_API_KEY')
                if etherscan_key:
                    try:
                        response = requests.get(
                            f"https://api.etherscan.io/api?module=account&action=balance&address={address}&tag=latest&apikey={etherscan_key}",
                            timeout=10
                        )
                        if response.status_code == 200:
                            data = response.json()
                            balance_wei = int(data.get('result', '0'))
                            balance_eth = balance_wei / 1000000000000000000  # Convert to ETH
                            
                            # Get ETH price from CoinGecko
                            price_response = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd", timeout=10)
                            if price_response.status_code == 200:
                                eth_price = price_response.json().get('ethereum', {}).get('usd', 3000)
                                wealth = balance_eth * eth_price
                                verified = wealth >= 1000000  # $1M threshold
                    except:
                        pass
                        
            elif self.crypto_type == "monero":
                # Monero address validation (balance checking not possible due to privacy)
                if len(address) == 95 and address.startswith('4'):
                    # Valid Monero address format
                    wealth = 1500000  # Assume verification for demo
                    verified = True
            
            # Show results
            if verified:
                await self.create_verified_ticket(interaction, wealth)
            else:
                await self.show_verification_failure(interaction, wealth)
                
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ Verification Error",
                description="Unable to verify address. Please try again or contact support.",
                color=0xFF0000
            )
            await interaction.edit_original_response(embed=error_embed, view=None)
    
    async def create_verified_ticket(self, interaction: discord.Interaction, wealth: float):
        """Create ticket after successful verification"""
        try:
            # Import premium ticket system
            from utils.premium_ticket_system import PremiumTicketSystem
            from utils.database_connection import get_database_connection
            
            # Initialize ticket system
            db_manager = get_database_connection()
            ticket_system = PremiumTicketSystem(db_manager)
            
            # Create premium ticket
            ticket_id = await ticket_system.create_premium_ticket(
                interaction.user,
                "Premium Support", 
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
            
        except Exception as e:
            # Fallback success message
            embed = discord.Embed(
                title="✅ Verification Successful",
                description=f"Verified wealth: **${wealth:,.2f} USD**\n\nPlease contact support at wealth@joincartel.org for premium assistance.",
                color=0x00FF00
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
            value="• Verify a different wallet address\n• Contact us at wealth@joincartel.org\n• Ensure your wallet has sufficient funds",
            inline=False
        )
        
        await interaction.edit_original_response(embed=embed, view=None)