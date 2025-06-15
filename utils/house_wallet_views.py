"""
House Wallet Discord Views and Commands
Provides Discord UI components for house wallet management
"""

import discord
from discord.ext import commands
from discord import app_commands
import logging
from typing import Optional, List
from utils.house_wallet import house_wallet_system

logger = logging.getLogger(__name__)

class HouseConfigModal(discord.ui.Modal):
    def __init__(self, currency: str):
        super().__init__(title=f"Configure {currency.upper()} House Wallet")
        self.currency = currency
        
        # Get current config
        config = house_wallet_system.get_house_config(currency)
        
        self.payout_percentage = discord.ui.TextInput(
            label="Payout Percentage (0-100)",
            placeholder="95.0",
            default=str(config['payout_percentage']) if config else "95.0",
            max_length=5
        )
        
        self.min_payout = discord.ui.TextInput(
            label=f"Minimum Payout Amount ({currency.upper()})",
            placeholder="0.001" if currency.lower() == 'btc' else "0.01",
            default=str(config['min_payout_amount']) if config else ("0.001" if currency.lower() == 'btc' else "0.01"),
            max_length=10
        )
        
        self.payout_frequency = discord.ui.TextInput(
            label="Auto Payout Frequency (hours)",
            placeholder="24",
            default=str(config['payout_frequency_hours']) if config else "24",
            max_length=3
        )
        
        self.auto_payout = discord.ui.TextInput(
            label="Auto Payout Enabled (true/false)",
            placeholder="true",
            default=str(config['auto_payout_enabled']).lower() if config else "true",
            max_length=5
        )
        
        self.add_item(self.payout_percentage)
        self.add_item(self.min_payout)
        self.add_item(self.payout_frequency)
        self.add_item(self.auto_payout)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            payout_pct = float(self.payout_percentage.value)
            min_payout = float(self.min_payout.value)
            frequency = int(self.payout_frequency.value)
            auto_enabled = self.auto_payout.value.lower() in ['true', '1', 'yes', 'on']
            
            # Validate inputs
            if not (0 <= payout_pct <= 100):
                await interaction.response.send_message("❌ Payout percentage must be between 0 and 100", ephemeral=True)
                return
            
            if min_payout <= 0:
                await interaction.response.send_message("❌ Minimum payout amount must be positive", ephemeral=True)
                return
            
            if frequency < 1:
                await interaction.response.send_message("❌ Payout frequency must be at least 1 hour", ephemeral=True)
                return
            
            # Update configuration
            house_wallet_system.update_house_config(
                self.currency,
                payout_percentage=payout_pct,
                min_payout_amount=min_payout,
                auto_payout_enabled=auto_enabled,
                payout_frequency_hours=frequency
            )
            
            embed = discord.Embed(
                title=f"✅ {self.currency.upper()} House Wallet Updated",
                color=0x00ff00,
                description=f"Configuration updated successfully"
            )
            embed.add_field(name="Payout Percentage", value=f"{payout_pct}%", inline=True)
            embed.add_field(name="Minimum Payout", value=f"{min_payout:.8f} {self.currency.upper()}", inline=True)
            embed.add_field(name="Auto Payout", value="✅ Enabled" if auto_enabled else "❌ Disabled", inline=True)
            embed.add_field(name="Frequency", value=f"{frequency} hours", inline=True)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except ValueError as e:
            await interaction.response.send_message(f"❌ Invalid input: {e}", ephemeral=True)
        except Exception as e:
            logger.error(f"Error updating house config: {e}")
            await interaction.response.send_message("❌ Failed to update configuration", ephemeral=True)

class PayoutModal(discord.ui.Modal):
    def __init__(self, currency: str):
        super().__init__(title=f"Create {currency.upper()} Payout")
        self.currency = currency
        
        self.amount = discord.ui.TextInput(
            label=f"Payout Amount ({currency.upper()})",
            placeholder="0.001" if currency.lower() == 'btc' else "0.01",
            max_length=15
        )
        
        self.recipient_type = discord.ui.TextInput(
            label="Recipient Type",
            placeholder="manager, house, external",
            default="manager",
            max_length=10
        )
        
        self.recipient_id = discord.ui.TextInput(
            label="Recipient User ID (optional)",
            placeholder="Leave empty for house payouts",
            required=False,
            max_length=20
        )
        
        self.reason = discord.ui.TextInput(
            label="Reason",
            placeholder="Profit sharing, operational costs, etc.",
            style=discord.TextStyle.paragraph,
            required=False,
            max_length=200
        )
        
        self.add_item(self.amount)
        self.add_item(self.recipient_type)
        self.add_item(self.recipient_id)
        self.add_item(self.reason)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            amount = float(self.amount.value)
            recipient_type = self.recipient_type.value.lower()
            recipient_id = int(self.recipient_id.value) if self.recipient_id.value else None
            reason = self.reason.value or "Manual payout"
            
            # Validate inputs
            if amount <= 0:
                await interaction.response.send_message("❌ Payout amount must be positive", ephemeral=True)
                return
            
            if recipient_type not in ['manager', 'house', 'external']:
                await interaction.response.send_message("❌ Recipient type must be: manager, house, or external", ephemeral=True)
                return
            
            # Check house balance
            balance = house_wallet_system.get_house_balance(self.currency)
            if not balance or balance['available_balance'] < amount:
                available = balance['available_balance'] if balance else 0
                await interaction.response.send_message(
                    f"❌ Insufficient house funds. Available: {available:.8f} {self.currency.upper()}", 
                    ephemeral=True
                )
                return
            
            # Create payout
            payout_id = house_wallet_system.create_payout(
                self.currency,
                amount,
                recipient_type,
                interaction.user.id,
                recipient_id,
                reason
            )
            
            embed = discord.Embed(
                title="💰 Payout Created",
                color=0xffa500,
                description=f"Payout transaction created successfully"
            )
            embed.add_field(name="Payout ID", value=f"`{payout_id}`", inline=False)
            embed.add_field(name="Amount", value=f"{amount:.8f} {self.currency.upper()}", inline=True)
            embed.add_field(name="Recipient", value=recipient_type.title(), inline=True)
            embed.add_field(name="Status", value="⏳ Pending", inline=True)
            if recipient_id:
                embed.add_field(name="Recipient ID", value=f"<@{recipient_id}>", inline=True)
            embed.add_field(name="Reason", value=reason, inline=False)
            
            view = PayoutConfirmationView(payout_id)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            
        except ValueError as e:
            await interaction.response.send_message(f"❌ Invalid input: {e}", ephemeral=True)
        except Exception as e:
            logger.error(f"Error creating payout: {e}")
            await interaction.response.send_message("❌ Failed to create payout", ephemeral=True)

class PayoutConfirmationView(discord.ui.View):
    def __init__(self, payout_id: str):
        super().__init__(timeout=300)
        self.payout_id = payout_id
    
    @discord.ui.button(label="Confirm Payout", style=discord.ButtonStyle.green, emoji="✅")
    async def confirm_payout(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            success = house_wallet_system.complete_payout(self.payout_id)
            
            if success:
                embed = discord.Embed(
                    title="✅ Payout Completed",
                    color=0x00ff00,
                    description=f"Payout `{self.payout_id}` has been completed successfully"
                )
                await interaction.response.edit_message(embed=embed, view=None)
            else:
                await interaction.response.send_message("❌ Failed to complete payout", ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error completing payout: {e}")
            await interaction.response.send_message("❌ Error completing payout", ephemeral=True)
    
    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.red, emoji="❌")
    async def cancel_payout(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="❌ Payout Cancelled",
            color=0xff0000,
            description=f"Payout `{self.payout_id}` has been cancelled"
        )
        await interaction.response.edit_message(embed=embed, view=None)

class HouseWalletView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
    
    @discord.ui.button(label="Configure BTC", style=discord.ButtonStyle.primary, emoji="🟨")
    async def configure_btc(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = HouseConfigModal("btc")
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="Configure ETH", style=discord.ButtonStyle.primary, emoji="🔷")
    async def configure_eth(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = HouseConfigModal("eth")
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="Create BTC Payout", style=discord.ButtonStyle.secondary, emoji="💰")
    async def payout_btc(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = PayoutModal("btc")
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="Create ETH Payout", style=discord.ButtonStyle.secondary, emoji="💎")
    async def payout_eth(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = PayoutModal("eth")
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="View All Wallets", style=discord.ButtonStyle.success, emoji="👥")
    async def view_wallets(self, interaction: discord.Interaction, button: discord.ui.Button):
        await show_all_wallets(interaction)

class WalletLookupModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Lookup User Wallet")
        
        self.user_id = discord.ui.TextInput(
            label="User ID",
            placeholder="Enter Discord user ID",
            max_length=20
        )
        
        self.currency = discord.ui.TextInput(
            label="Currency",
            placeholder="btc or eth",
            default="btc",
            max_length=3
        )
        
        self.add_item(self.user_id)
        self.add_item(self.currency)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            user_id = int(self.user_id.value)
            currency = self.currency.value.lower()
            
            if currency not in ['btc', 'eth']:
                await interaction.response.send_message("❌ Currency must be 'btc' or 'eth'", ephemeral=True)
                return
            
            wallet = house_wallet_system.get_user_wallet(user_id, currency)
            
            if not wallet:
                embed = discord.Embed(
                    title="❌ Wallet Not Found",
                    color=0xff0000,
                    description=f"No {currency.upper()} wallet found for user <@{user_id}>"
                )
            else:
                embed = discord.Embed(
                    title=f"👤 User Wallet: {currency.upper()}",
                    color=0x00ff00 if wallet['wallet_type'] == 'real' else 0xffa500
                )
                
                embed.add_field(name="User", value=f"<@{user_id}>", inline=True)
                embed.add_field(name="Wallet Type", 
                               value="🔴 **REAL GAMBLING**" if wallet['wallet_type'] == 'real' else "🟡 **FAKE GAMBLING**", 
                               inline=True)
                embed.add_field(name="Status", 
                               value="✅ Active" if wallet['is_active'] else "❌ Inactive", 
                               inline=True)
                
                embed.add_field(name="Current Balance", value=f"{wallet['current_balance']:.8f} {currency.upper()}", inline=True)
                embed.add_field(name="Total Deposits", value=f"{wallet['total_deposits']:.8f} {currency.upper()}", inline=True)
                embed.add_field(name="Total Withdrawals", value=f"{wallet['total_withdrawals']:.8f} {currency.upper()}", inline=True)
                
                embed.add_field(name="Net Activity", value=f"{wallet['net_activity']:.8f} {currency.upper()}", inline=True)
                embed.add_field(name="Created", value=f"<t:{int(wallet['created_at'])}:R>", inline=True)
                embed.add_field(name="Last Activity", value=f"<t:{int(wallet['last_activity'])}:R>", inline=True)
                
                if wallet['wallet_type'] == 'real':
                    embed.set_footer(text="⚠️ This user is gambling with REAL cryptocurrency")
                else:
                    embed.set_footer(text="ℹ️ This user is using FAKE gambling (demo mode)")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except ValueError:
            await interaction.response.send_message("❌ Invalid user ID format", ephemeral=True)
        except Exception as e:
            logger.error(f"Error looking up wallet: {e}")
            await interaction.response.send_message("❌ Error looking up wallet", ephemeral=True)

async def show_all_wallets(interaction: discord.Interaction):
    """Show all user wallets with real/fake distinction"""
    try:
        btc_wallets = house_wallet_system.get_all_user_wallets('btc')
        eth_wallets = house_wallet_system.get_all_user_wallets('eth')
        
        embed = discord.Embed(
            title="👥 All User Wallets",
            color=0x3498db,
            description="Overview of all user cryptocurrency wallets"
        )
        
        # BTC Summary - Separate real and fake deposits
        btc_real = len([w for w in btc_wallets if w['wallet_type'] == 'real'])
        btc_fake = len([w for w in btc_wallets if w['wallet_type'] == 'fake'])
        btc_real_deposits = sum(w['total_deposits'] for w in btc_wallets if w['wallet_type'] == 'real')
        btc_fake_deposits = sum(w['total_deposits'] for w in btc_wallets if w['wallet_type'] == 'fake')
        
        embed.add_field(
            name="₿ Bitcoin Wallets",
            value=f"🔴 Real: {btc_real} users\n"
                  f"🟡 Fake: {btc_fake} users\n"
                  f"💰 Real Deposits: {btc_real_deposits:.8f} BTC\n"
                  f"🎮 Fake Deposits: {btc_fake_deposits:.8f} BTC",
            inline=True
        )
        
        # ETH Summary - Separate real and fake deposits
        eth_real = len([w for w in eth_wallets if w['wallet_type'] == 'real'])
        eth_fake = len([w for w in eth_wallets if w['wallet_type'] == 'fake'])
        eth_real_deposits = sum(w['total_deposits'] for w in eth_wallets if w['wallet_type'] == 'real')
        eth_fake_deposits = sum(w['total_deposits'] for w in eth_wallets if w['wallet_type'] == 'fake'])
        
        embed.add_field(
            name="Ξ Ethereum Wallets",
            value=f"🔴 Real: {eth_real} users\n"
                  f"🟡 Fake: {eth_fake} users\n"
                  f"💰 Real Deposits: {eth_real_deposits:.8f} ETH\n"
                  f"🎮 Fake Deposits: {eth_fake_deposits:.8f} ETH",
            inline=True
        )
        
        # House Balances - Real cryptocurrency only
        btc_house = house_wallet_system.get_house_balance('btc')
        eth_house = house_wallet_system.get_house_balance('eth')
        
        if btc_house and eth_house:
            house_info = f"₿ {btc_house['total_balance']:.8f} BTC\nΞ {eth_house['total_balance']:.8f} ETH"
        else:
            house_info = "House wallet not initialized"
        
        embed.add_field(name="🏠 House Balance (Real Crypto)", value=house_info, inline=True)
        
        # Recent activity (last 10 wallets)
        recent_wallets = sorted(btc_wallets + eth_wallets, key=lambda x: x['last_activity'], reverse=True)[:10]
        
        if recent_wallets:
            recent_text = ""
            for wallet in recent_wallets:
                wallet_type_emoji = "🔴" if wallet['wallet_type'] == 'real' else "🟡"
                recent_text += f"{wallet_type_emoji} <@{wallet['user_id']}> - {wallet['currency'].upper()}\n"
            
            embed.add_field(name="🕒 Recent Activity", value=recent_text, inline=False)
        
        view = WalletManagementView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error showing all wallets: {e}")
        await interaction.response.send_message("❌ Error retrieving wallet information", ephemeral=True)

class WalletManagementView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
    
    @discord.ui.button(label="Lookup User", style=discord.ButtonStyle.primary, emoji="🔍")
    async def lookup_user(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = WalletLookupModal()
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="Real Wallets Only", style=discord.ButtonStyle.danger, emoji="🔴")
    async def show_real_wallets(self, interaction: discord.Interaction, button: discord.ui.Button):
        await show_filtered_wallets(interaction, wallet_type='real')
    
    @discord.ui.button(label="Fake Wallets Only", style=discord.ButtonStyle.secondary, emoji="🟡")
    async def show_fake_wallets(self, interaction: discord.Interaction, button: discord.ui.Button):
        await show_filtered_wallets(interaction, wallet_type='fake')

async def show_filtered_wallets(interaction: discord.Interaction, wallet_type: str):
    """Show wallets filtered by type (real/fake)"""
    try:
        btc_wallets = house_wallet_system.get_all_user_wallets('btc', wallet_type)
        eth_wallets = house_wallet_system.get_all_user_wallets('eth', wallet_type)
        
        title_emoji = "🔴" if wallet_type == 'real' else "🟡"
        title_text = "REAL GAMBLING" if wallet_type == 'real' else "FAKE GAMBLING"
        
        embed = discord.Embed(
            title=f"{title_emoji} {title_text} Wallets",
            color=0xff0000 if wallet_type == 'real' else 0xffa500,
            description=f"All users with {wallet_type} cryptocurrency wallets"
        )
        
        # Combine and sort by balance
        all_wallets = btc_wallets + eth_wallets
        all_wallets.sort(key=lambda x: x['total_deposits'], reverse=True)
        
        if not all_wallets:
            embed.add_field(name="No Wallets", value=f"No {wallet_type} wallets found", inline=False)
        else:
            # Show top 15 wallets
            wallet_list = ""
            for i, wallet in enumerate(all_wallets[:15]):
                balance_str = f"{wallet['current_balance']:.8f}"
                deposits_str = f"{wallet['total_deposits']:.8f}"
                wallet_list += f"{i+1}. <@{wallet['user_id']}> - {wallet['currency'].upper()}\n"
                wallet_list += f"   💰 Balance: {balance_str} | 📥 Deposits: {deposits_str}\n"
            
            embed.add_field(name=f"Top {len(all_wallets[:15])} Users", value=wallet_list, inline=False)
            
            if len(all_wallets) > 15:
                embed.set_footer(text=f"Showing top 15 of {len(all_wallets)} total wallets")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error showing filtered wallets: {e}")
        await interaction.response.send_message("❌ Error retrieving wallet information", ephemeral=True)