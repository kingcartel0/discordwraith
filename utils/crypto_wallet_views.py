"""
Discord Views for Real Cryptocurrency Wallet System
Interactive UI components for wallet management
"""

import discord
from discord.ext import commands
import asyncio
from typing import Optional
from .crypto_wallet_system import CryptoWalletSystem

class WalletDashboardView(discord.ui.View):
    """Main wallet dashboard with wallet creation and management options"""
    
    def __init__(self, wallet_system: CryptoWalletSystem):
        super().__init__(timeout=300)
        self.wallet_system = wallet_system
    
    @discord.ui.button(label="🟡 Create Bitcoin Wallet", style=discord.ButtonStyle.primary, custom_id="create_btc_wallet")
    async def create_btc_wallet(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        result = await self.wallet_system.create_user_wallet(interaction.user.id, 'btc')
        
        if result['success']:
            embed = discord.Embed(
                title="🟡 Bitcoin Wallet Created",
                description="Your new Bitcoin wallet has been created successfully!",
                color=0xf7931a
            )
            embed.add_field(
                name="Wallet Address",
                value=f"`{result['address']}`",
                inline=False
            )
            embed.add_field(
                name="⚠️ Important Security Notice",
                value="• Your wallet private key is encrypted and stored securely\n"
                      "• Use the 'Get Private Key' button to access your key via DM\n"
                      "• Never share your private key with anyone\n"
                      "• This is a real Bitcoin wallet for actual cryptocurrency",
                inline=False
            )
        else:
            embed = discord.Embed(
                title="❌ Wallet Creation Failed",
                description=result['error'],
                color=0xff0000
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🔵 Create Ethereum Wallet", style=discord.ButtonStyle.primary, custom_id="create_eth_wallet")
    async def create_eth_wallet(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        result = await self.wallet_system.create_user_wallet(interaction.user.id, 'eth')
        
        if result['success']:
            embed = discord.Embed(
                title="🔵 Ethereum Wallet Created",
                description="Your new Ethereum wallet has been created successfully!",
                color=0x627eea
            )
            embed.add_field(
                name="Wallet Address",
                value=f"`{result['address']}`",
                inline=False
            )
            embed.add_field(
                name="⚠️ Important Security Notice",
                value="• Your wallet private key is encrypted and stored securely\n"
                      "• Use the 'Get Private Key' button to access your key via DM\n"
                      "• Never share your private key with anyone\n"
                      "• This is a real Ethereum wallet for actual cryptocurrency",
                inline=False
            )
        else:
            embed = discord.Embed(
                title="❌ Wallet Creation Failed",
                description=result['error'],
                color=0xff0000
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="📊 View Wallet Stats", style=discord.ButtonStyle.secondary, custom_id="view_wallet_stats")
    async def view_wallet_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        stats = self.wallet_system.get_wallet_statistics(interaction.user.id)
        
        embed = discord.Embed(
            title="📊 Your Wallet Statistics",
            color=0x00ff00
        )
        
        if not stats['wallets']:
            embed.description = "You don't have any wallets yet. Create one using the buttons above!"
        else:
            embed.add_field(
                name="📈 Overview",
                value=f"Total Wallets: {stats['currencies_supported']}\n"
                      f"Total Transactions: {stats['total_transactions']}",
                inline=False
            )
            
            for wallet in stats['wallets']:
                embed.add_field(
                    name=f"{wallet['currency']} Wallet",
                    value=f"Address: `{wallet['address'][:20]}...`\n"
                          f"Balance: {wallet['balance']:.8f} {wallet['currency']}\n"
                          f"Total Deposits: {wallet['total_deposits']:.8f}\n"
                          f"Total Withdrawals: {wallet['total_withdrawals']:.8f}",
                    inline=True
                )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🔄 Refresh Balances", style=discord.ButtonStyle.secondary, custom_id="refresh_balances")
    async def refresh_balances(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        stats = self.wallet_system.get_wallet_statistics(interaction.user.id)
        
        if not stats['wallets']:
            embed = discord.Embed(
                title="❌ No Wallets Found",
                description="You need to create wallets first before refreshing balances.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🔄 Refreshing Wallet Balances...",
            description="Checking blockchain for updated balances...",
            color=0xffff00
        )
        
        message = await interaction.followup.send(embed=embed, ephemeral=True)
        
        updated_balances = []
        for wallet in stats['wallets']:
            result = await self.wallet_system.update_wallet_balance(
                interaction.user.id, 
                wallet['currency'].lower()
            )
            if result['success']:
                updated_balances.append(result)
        
        if updated_balances:
            embed = discord.Embed(
                title="✅ Balances Updated",
                description="Your wallet balances have been refreshed from the blockchain!",
                color=0x00ff00
            )
            
            for balance in updated_balances:
                embed.add_field(
                    name=f"{balance['currency']} Balance",
                    value=f"{balance['balance']:.8f} {balance['currency']}",
                    inline=True
                )
        else:
            embed = discord.Embed(
                title="⚠️ Balance Update Failed",
                description="Unable to refresh balances from blockchain APIs at this time.",
                color=0xffaa00
            )
        
        await message.edit(embed=embed)

class PrivateKeyAccessView(discord.ui.View):
    """Secure private key access interface"""
    
    def __init__(self, wallet_system: CryptoWalletSystem, bot):
        super().__init__(timeout=300)
        self.wallet_system = wallet_system
        self.bot = bot
    
    @discord.ui.button(label="🔑 Get Bitcoin Private Key", style=discord.ButtonStyle.danger, custom_id="get_btc_key")
    async def get_btc_key(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        # Check if user has Bitcoin wallet
        wallet = self.wallet_system.get_user_wallet(interaction.user.id, 'btc')
        if not wallet:
            embed = discord.Embed(
                title="❌ No Bitcoin Wallet",
                description="You need to create a Bitcoin wallet first.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Security confirmation
        confirm_embed = discord.Embed(
            title="🔐 Private Key Access Confirmation",
            description="**⚠️ CRITICAL SECURITY WARNING ⚠️**\n\n"
                       "You are about to receive your Bitcoin private key.\n"
                       "This key gives COMPLETE ACCESS to your Bitcoin wallet!\n\n"
                       "**Security Guidelines:**\n"
                       "• Never share this key with anyone\n"
                       "• Store it in a secure, offline location\n"
                       "• Anyone with this key can steal all your Bitcoin\n"
                       "• The key will be sent via DM and auto-delete in 5 minutes\n\n"
                       "**Do you want to proceed?**",
            color=0xff0000
        )
        
        view = PrivateKeyConfirmView(self.wallet_system, self.bot, interaction.user.id, 'btc')
        await interaction.followup.send(embed=confirm_embed, view=view, ephemeral=True)
    
    @discord.ui.button(label="🔑 Get Ethereum Private Key", style=discord.ButtonStyle.danger, custom_id="get_eth_key")
    async def get_eth_key(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        # Check if user has Ethereum wallet
        wallet = self.wallet_system.get_user_wallet(interaction.user.id, 'eth')
        if not wallet:
            embed = discord.Embed(
                title="❌ No Ethereum Wallet",
                description="You need to create an Ethereum wallet first.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Security confirmation
        confirm_embed = discord.Embed(
            title="🔐 Private Key Access Confirmation",
            description="**⚠️ CRITICAL SECURITY WARNING ⚠️**\n\n"
                       "You are about to receive your Ethereum private key.\n"
                       "This key gives COMPLETE ACCESS to your Ethereum wallet!\n\n"
                       "**Security Guidelines:**\n"
                       "• Never share this key with anyone\n"
                       "• Store it in a secure, offline location\n"
                       "• Anyone with this key can steal all your Ethereum\n"
                       "• The key will be sent via DM and auto-delete in 5 minutes\n\n"
                       "**Do you want to proceed?**",
            color=0xff0000
        )
        
        view = PrivateKeyConfirmView(self.wallet_system, self.bot, interaction.user.id, 'eth')
        await interaction.followup.send(embed=confirm_embed, view=view, ephemeral=True)

class PrivateKeyConfirmView(discord.ui.View):
    """Confirmation view for private key access"""
    
    def __init__(self, wallet_system: CryptoWalletSystem, bot, user_id: int, currency: str):
        super().__init__(timeout=60)
        self.wallet_system = wallet_system
        self.bot = bot
        self.user_id = user_id
        self.currency = currency
    
    @discord.ui.button(label="✅ Yes, Send Private Key", style=discord.ButtonStyle.danger, custom_id="confirm_send_key")
    async def confirm_send_key(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        if interaction.user.id != self.user_id:
            await interaction.followup.send("❌ You can only access your own private keys.", ephemeral=True)
            return
        
        # Send private key via DM
        result = await self.wallet_system.send_private_key_dm(self.bot, self.user_id, self.currency)
        
        if result['success']:
            embed = discord.Embed(
                title="✅ Private Key Sent",
                description=f"Your {self.currency.upper()} private key has been sent to your DMs.\n\n"
                           "⚠️ **The message will auto-delete in 5 minutes for security.**\n"
                           "Make sure to copy and store your private key safely before it disappears!",
                color=0x00ff00
            )
        else:
            embed = discord.Embed(
                title="❌ Failed to Send Private Key",
                description=f"Error: {result['error']}\n\n"
                           "Please ensure your DMs are open and try again.",
                color=0xff0000
            )
        
        # Disable all buttons after use
        for item in self.children:
            item.disabled = True
        
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=self)
    
    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.secondary, custom_id="cancel_key_access")
    async def cancel_key_access(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        embed = discord.Embed(
            title="❌ Private Key Access Cancelled",
            description="Your private key was not sent. Your wallet remains secure.",
            color=0x999999
        )
        
        # Disable all buttons
        for item in self.children:
            item.disabled = True
        
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=self)

class WalletTransactionView(discord.ui.View):
    """View for wallet transaction history and management"""
    
    def __init__(self, wallet_system: CryptoWalletSystem):
        super().__init__(timeout=300)
        self.wallet_system = wallet_system
    
    @discord.ui.button(label="📋 Transaction History", style=discord.ButtonStyle.primary, custom_id="view_transactions")
    async def view_transactions(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        transactions = self.wallet_system.get_recent_transactions(interaction.user.id, 20)
        
        embed = discord.Embed(
            title="📋 Recent Wallet Transactions",
            color=0x0099ff
        )
        
        if not transactions:
            embed.description = "No transactions found. Your wallets haven't been used yet."
        else:
            transaction_text = ""
            for tx in transactions[:10]:  # Show last 10 transactions
                status_emoji = "✅" if tx['status'] == 'confirmed' else "⏳" if tx['status'] == 'pending' else "❌"
                transaction_text += f"{status_emoji} {tx['type'].title()} {tx['amount']:.8f} {tx['currency']}\n"
                if tx['tx_hash']:
                    transaction_text += f"   Hash: `{tx['tx_hash'][:16]}...`\n"
                transaction_text += f"   <t:{tx['created']}:R>\n\n"
            
            embed.description = transaction_text
            
            if len(transactions) > 10:
                embed.set_footer(text=f"Showing 10 of {len(transactions)} transactions")
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="💎 Wallet Addresses", style=discord.ButtonStyle.secondary, custom_id="view_addresses")
    async def view_addresses(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        stats = self.wallet_system.get_wallet_statistics(interaction.user.id)
        
        embed = discord.Embed(
            title="💎 Your Wallet Addresses",
            description="Use these addresses to receive cryptocurrency deposits:",
            color=0xffd700
        )
        
        if not stats['wallets']:
            embed.description = "No wallets found. Create wallets first using the main dashboard."
        else:
            for wallet in stats['wallets']:
                embed.add_field(
                    name=f"{wallet['currency']} Wallet",
                    value=f"`{wallet['address']}`\n"
                          f"Balance: {wallet['balance']:.8f} {wallet['currency']}",
                    inline=False
                )
        
        embed.add_field(
            name="⚠️ Security Notice",
            value="• These are your DEPOSIT addresses - safe to share\n"
                  "• Never share your private keys\n"
                  "• Double-check addresses before sending funds\n"
                  "• These are real wallets on live networks",
            inline=False
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)