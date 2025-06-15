"""
Discord UI components for the Cryptocurrency Gifting System
"""

import discord
from discord.ext import commands
import asyncio
import logging
from typing import Dict, List, Optional
from utils.crypto_gifting import crypto_gifting_system

logger = logging.getLogger(__name__)

class GiftConfirmationView(discord.ui.View):
    """Confirmation view for gift transactions"""
    
    def __init__(self, gift_id: str, bot_instance):
        super().__init__(timeout=3600)  # 1 hour timeout
        self.gift_id = gift_id
        self.bot = bot_instance
        
    @discord.ui.button(label="✅ Approve Gift", style=discord.ButtonStyle.green, custom_id="approve_gift")
    async def approve_gift(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Check if user is bot manager
            if not self.is_bot_manager(interaction.user.id):
                await interaction.response.send_message("Only bot managers can approve gifts.", ephemeral=True)
                return
            
            gift = crypto_gifting_system.get_gift_transaction(self.gift_id)
            if not gift:
                await interaction.response.send_message("Gift transaction not found.", ephemeral=True)
                return
            
            if gift['status'] != 'pending':
                await interaction.response.send_message(f"Gift is already {gift['status']}.", ephemeral=True)
                return
            
            # Show approval modal
            modal = ApprovalNotesModal(self.gift_id, "approve", self.bot)
            await interaction.response.send_modal(modal)
            
        except Exception as e:
            logger.error(f"Error in approve_gift: {e}")
            await interaction.response.send_message("An error occurred while processing approval.", ephemeral=True)
    
    @discord.ui.button(label="❌ Deny Gift", style=discord.ButtonStyle.red, custom_id="deny_gift")
    async def deny_gift(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Check if user is bot manager
            if not self.is_bot_manager(interaction.user.id):
                await interaction.response.send_message("Only bot managers can deny gifts.", ephemeral=True)
                return
            
            gift = crypto_gifting_system.get_gift_transaction(self.gift_id)
            if not gift:
                await interaction.response.send_message("Gift transaction not found.", ephemeral=True)
                return
            
            if gift['status'] != 'pending':
                await interaction.response.send_message(f"Gift is already {gift['status']}.", ephemeral=True)
                return
            
            # Show denial modal
            modal = ApprovalNotesModal(self.gift_id, "deny", self.bot)
            await interaction.response.send_modal(modal)
            
        except Exception as e:
            logger.error(f"Error in deny_gift: {e}")
            await interaction.response.send_message("An error occurred while processing denial.", ephemeral=True)
    
    @discord.ui.button(label="📊 Gift Details", style=discord.ButtonStyle.secondary, custom_id="gift_details")
    async def gift_details(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            gift = crypto_gifting_system.get_gift_transaction(self.gift_id)
            if not gift:
                await interaction.response.send_message("Gift transaction not found.", ephemeral=True)
                return
            
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)
            
            # Get user information
            sender = self.bot.get_user(gift['sender_id'])
            recipient = self.bot.get_user(gift['recipient_id'])
            
            embed = discord.Embed(
                title="📊 Gift Transaction Details",
                color=0x3498db
            )
            
            embed.add_field(
                name="Gift ID",
                value=f"`{gift['gift_id']}`",
                inline=False
            )
            
            embed.add_field(
                name="From",
                value=f"{sender.display_name if sender else 'Unknown User'} ({gift['sender_id']})",
                inline=True
            )
            
            embed.add_field(
                name="To",
                value=f"{recipient.display_name if recipient else 'Unknown User'} ({gift['recipient_id']})",
                inline=True
            )
            
            embed.add_field(
                name="Amount",
                value=f"{gift['amount']:.8f} {gift['currency'].upper()}",
                inline=True
            )
            
            embed.add_field(
                name="Status",
                value=gift['status'].title(),
                inline=True
            )
            
            embed.add_field(
                name="Created",
                value=f"<t:{int(gift['created_at'])}:F>" if gift['created_at'] else "Unknown",
                inline=True
            )
            
            if gift['reason']:
                embed.add_field(
                    name="Reason",
                    value=gift['reason'],
                    inline=False
                )
            
            # Check main wallet balance
            wallet = crypto_gifting_system.get_main_wallet_balance(gift['currency'])
            if wallet:
                embed.add_field(
                    name="Main Wallet Status",
                    value=f"Available: {wallet['available_balance']:.8f} {gift['currency'].upper()}\n"
                          f"Reserved: {wallet['reserved_balance']:.8f} {gift['currency'].upper()}",
                    inline=False
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing gift details: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("Error retrieving gift details.", ephemeral=True)
            else:
                await interaction.followup.send("Error retrieving gift details.", ephemeral=True)
    
    def is_bot_manager(self, user_id: int) -> bool:
        """Check if user is a bot manager"""
        # Import here to avoid circular imports
        try:
            from bot import is_bot_manager
            return is_bot_manager(user_id)
        except:
            return False

class ApprovalNotesModal(discord.ui.Modal):
    """Modal for adding approval/denial notes"""
    
    def __init__(self, gift_id: str, action: str, bot_instance):
        super().__init__(title=f"{action.title()} Gift Transaction")
        self.gift_id = gift_id
        self.action = action
        self.bot = bot_instance
        
        self.notes = discord.ui.TextInput(
            label="Notes (Optional)",
            placeholder=f"Enter reason for {action}...",
            style=discord.TextStyle.paragraph,
            required=False,
            max_length=500
        )
        self.add_item(self.notes)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            gift = crypto_gifting_system.get_gift_transaction(self.gift_id)
            if not gift:
                await interaction.response.send_message("Gift transaction not found.", ephemeral=True)
                return
            
            notes = self.notes.value or ""
            
            if self.action == "approve":
                success = crypto_gifting_system.approve_gift(self.gift_id, interaction.user.id, notes)
                if success:
                    # Complete the transfer
                    transfer_success = await crypto_gifting_system.complete_gift_transfer(self.gift_id)
                    
                    if transfer_success:
                        # Send success response
                        embed = discord.Embed(
                            title="✅ Gift Approved & Completed",
                            description=f"Gift transaction `{self.gift_id}` has been approved and funds transferred.",
                            color=0x00ff00
                        )
                        
                        # Send notification to recipient
                        await self.notify_recipient(gift, "approved")
                        
                        # Log to lifecycle channels
                        await self.log_to_lifecycle_channels(gift, interaction.user, "approved", notes)
                        
                    else:
                        embed = discord.Embed(
                            title="⚠️ Gift Approved (Transfer Failed)",
                            description=f"Gift was approved but transfer failed. Manual intervention required.",
                            color=0xffaa00
                        )
                else:
                    embed = discord.Embed(
                        title="❌ Approval Failed",
                        description="Failed to approve gift transaction.",
                        color=0xff0000
                    )
            
            elif self.action == "deny":
                success = crypto_gifting_system.deny_gift(self.gift_id, interaction.user.id, notes)
                if success:
                    embed = discord.Embed(
                        title="❌ Gift Denied",
                        description=f"Gift transaction `{self.gift_id}` has been denied and funds unreserved.",
                        color=0xff0000
                    )
                    
                    # Send notification to sender
                    await self.notify_sender(gift, "denied", notes)
                    
                    # Log to lifecycle channels
                    await self.log_to_lifecycle_channels(gift, interaction.user, "denied", notes)
                    
                else:
                    embed = discord.Embed(
                        title="❌ Denial Failed",
                        description="Failed to deny gift transaction.",
                        color=0xff0000
                    )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in approval modal: {e}")
            await interaction.response.send_message("An error occurred while processing the request.", ephemeral=True)
    
    async def notify_recipient(self, gift: Dict, status: str):
        """Notify gift recipient"""
        try:
            recipient = self.bot.get_user(gift['recipient_id'])
            if not recipient:
                return
            
            # Check notification preferences
            prefs = crypto_gifting_system.get_user_notification_preferences(gift['recipient_id'])
            currency_pref = prefs.get(f"{gift['currency']}_notifications", True)
            dm_pref = prefs.get('dm_notifications', True)
            
            if not (currency_pref and dm_pref):
                return
            
            embed = discord.Embed(
                title="🎁 Cryptocurrency Gift Received!",
                description=f"You have received {gift['amount']:.8f} {gift['currency'].upper()}!",
                color=0x00ff00
            )
            
            if gift['reason']:
                embed.add_field(
                    name="Message",
                    value=gift['reason'],
                    inline=False
                )
            
            embed.add_field(
                name="Next Steps",
                value="• Funds have been added to your casino wallet\n"
                      "• Use `/casino-balance` to check your balance\n"
                      "• Use `/notification-preferences` to manage alerts",
                inline=False
            )
            
            await recipient.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Failed to notify recipient: {e}")
    
    async def notify_sender(self, gift: Dict, status: str, reason: str = ""):
        """Notify gift sender of denial"""
        try:
            sender = self.bot.get_user(gift['sender_id'])
            if not sender:
                return
            
            embed = discord.Embed(
                title="❌ Gift Transaction Denied",
                description=f"Your gift of {gift['amount']:.8f} {gift['currency'].upper()} was denied.",
                color=0xff0000
            )
            
            if reason:
                embed.add_field(
                    name="Reason",
                    value=reason,
                    inline=False
                )
            
            embed.add_field(
                name="Gift ID",
                value=f"`{gift['gift_id']}`",
                inline=True
            )
            
            await sender.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Failed to notify sender: {e}")
    
    async def log_to_lifecycle_channels(self, gift: Dict, approver: discord.User, action: str, notes: str = ""):
        """Log gift action to lifecycle channels"""
        try:
            # Import here to avoid circular imports
            from bot import guild_config_db
            
            if not guild_config_db:
                return
            
            lifecycle_channels = guild_config_db.get_all_lifecycle_channels()
            
            sender = self.bot.get_user(gift['sender_id'])
            recipient = self.bot.get_user(gift['recipient_id'])
            
            embed = discord.Embed(
                title=f"💰 Crypto Gift {action.title()}",
                color=0x00ff00 if action == "approved" else 0xff0000,
                timestamp=discord.utils.utcnow()
            )
            
            embed.add_field(
                name="Gift Details",
                value=f"**Amount:** {gift['amount']:.8f} {gift['currency'].upper()}\n"
                      f"**From:** {sender.display_name if sender else 'Unknown'} ({gift['sender_id']})\n"
                      f"**To:** {recipient.display_name if recipient else 'Unknown'} ({gift['recipient_id']})",
                inline=False
            )
            
            embed.add_field(
                name="Action Details",
                value=f"**Action:** {action.title()}\n"
                      f"**By:** {approver.display_name} ({approver.id})\n"
                      f"**Gift ID:** `{gift['gift_id']}`",
                inline=True
            )
            
            if gift['reason']:
                embed.add_field(
                    name="Original Reason",
                    value=gift['reason'],
                    inline=False
                )
            
            if notes:
                embed.add_field(
                    name=f"{action.title()} Notes",
                    value=notes,
                    inline=False
                )
            
            # Send to all lifecycle channels
            for channel_id in lifecycle_channels:
                try:
                    channel = self.bot.get_channel(int(channel_id))
                    if channel and hasattr(channel, 'send'):
                        await channel.send(embed=embed)
                except Exception as e:
                    logger.error(f"Failed to send to lifecycle channel {channel_id}: {e}")
            
        except Exception as e:
            logger.error(f"Failed to log to lifecycle channels: {e}")

class GiftModal(discord.ui.Modal):
    """Modal for creating gift transactions"""
    
    def __init__(self, bot_instance):
        super().__init__(title="Send Cryptocurrency Gift")
        self.bot = bot_instance
        
        self.recipient = discord.ui.TextInput(
            label="Recipient User ID",
            placeholder="Enter Discord user ID...",
            required=True,
            max_length=20
        )
        self.add_item(self.recipient)
        
        self.currency = discord.ui.TextInput(
            label="Currency",
            placeholder="btc or eth",
            required=True,
            max_length=3
        )
        self.add_item(self.currency)
        
        self.amount = discord.ui.TextInput(
            label="Amount",
            placeholder="0.001",
            required=True,
            max_length=20
        )
        self.add_item(self.amount)
        
        self.reason = discord.ui.TextInput(
            label="Reason/Message (Optional)",
            placeholder="Birthday gift, bonus, etc...",
            style=discord.TextStyle.paragraph,
            required=False,
            max_length=200
        )
        self.add_item(self.reason)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            # Validate inputs
            recipient_id = int(self.recipient.value)
            currency = self.currency.value.lower()
            amount = float(self.amount.value)
            reason = self.reason.value or ""
            
            if currency not in ['btc', 'eth']:
                await interaction.response.send_message("Invalid currency. Use 'btc' or 'eth'.", ephemeral=True)
                return
            
            if amount <= 0:
                await interaction.response.send_message("Amount must be greater than 0.", ephemeral=True)
                return
            
            # Check if recipient exists
            recipient_user = self.bot.get_user(recipient_id)
            if not recipient_user:
                await interaction.response.send_message("Recipient user not found.", ephemeral=True)
                return
            
            # Create gift transaction
            gift_id = crypto_gifting_system.create_gift_transaction(
                interaction.user.id, recipient_id, currency, amount, reason
            )
            
            # Create confirmation embed and view
            embed = discord.Embed(
                title="🎁 Gift Transaction Created",
                description="Gift transaction created and awaiting approval.",
                color=0xffd700
            )
            
            embed.add_field(
                name="Gift Details",
                value=f"**Amount:** {amount:.8f} {currency.upper()}\n"
                      f"**To:** {recipient_user.display_name} ({recipient_id})\n"
                      f"**Gift ID:** `{gift_id}`",
                inline=False
            )
            
            if reason:
                embed.add_field(
                    name="Reason",
                    value=reason,
                    inline=False
                )
            
            # Get main wallet status
            wallet = crypto_gifting_system.get_main_wallet_balance(currency)
            if wallet:
                embed.add_field(
                    name="Main Wallet Status",
                    value=f"Available: {wallet['available_balance']:.8f} {currency.upper()}\n"
                          f"Reserved: {wallet['reserved_balance']:.8f} {currency.upper()}",
                    inline=True
                )
            
            view = GiftConfirmationView(gift_id, self.bot)
            
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            
            # Log gift creation to lifecycle channels
            await self.log_gift_creation(interaction.user, recipient_user, amount, currency, reason, gift_id)
            
        except ValueError as e:
            await interaction.response.send_message(f"Invalid input: {str(e)}", ephemeral=True)
        except Exception as e:
            logger.error(f"Error creating gift: {e}")
            await interaction.response.send_message("An error occurred while creating the gift.", ephemeral=True)
    
    async def log_gift_creation(self, sender: discord.User, recipient: discord.User, 
                              amount: float, currency: str, reason: str, gift_id: str):
        """Log gift creation to lifecycle channels"""
        try:
            # Import here to avoid circular imports
            from bot import guild_config_db
            
            if not guild_config_db:
                return
            
            lifecycle_channels = guild_config_db.get_all_lifecycle_channels()
            
            embed = discord.Embed(
                title="🎁 New Crypto Gift Request",
                description="A new cryptocurrency gift requires approval.",
                color=0xffd700,
                timestamp=discord.utils.utcnow()
            )
            
            embed.add_field(
                name="Gift Details",
                value=f"**Amount:** {amount:.8f} {currency.upper()}\n"
                      f"**From:** {sender.display_name} ({sender.id})\n"
                      f"**To:** {recipient.display_name} ({recipient.id})",
                inline=False
            )
            
            if reason:
                embed.add_field(
                    name="Reason",
                    value=reason,
                    inline=False
                )
            
            embed.add_field(
                name="Status",
                value=f"**Status:** Pending Approval\n**Gift ID:** `{gift_id}`",
                inline=True
            )
            
            # Send to all lifecycle channels
            for channel_id in lifecycle_channels:
                try:
                    channel = self.bot.get_channel(int(channel_id))
                    if channel and hasattr(channel, 'send'):
                        await channel.send(embed=embed)
                except Exception as e:
                    logger.error(f"Failed to send to lifecycle channel {channel_id}: {e}")
            
        except Exception as e:
            logger.error(f"Failed to log gift creation: {e}")

class NotificationPreferencesView(discord.ui.View):
    """View for managing notification preferences"""
    
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id
        
        # Get current preferences
        self.prefs = crypto_gifting_system.get_user_notification_preferences(user_id)
        
        # Create toggle buttons
        self.update_buttons()
    
    def update_buttons(self):
        """Update button styles based on current preferences"""
        self.clear_items()
        
        # BTC notifications toggle
        btc_style = discord.ButtonStyle.green if self.prefs['btc_notifications'] else discord.ButtonStyle.red
        btc_button = discord.ui.Button(
            label=f"Bitcoin Notifications: {'ON' if self.prefs['btc_notifications'] else 'OFF'}",
            style=btc_style,
            custom_id="toggle_btc"
        )
        btc_button.callback = self.toggle_btc_notifications
        self.add_item(btc_button)
        
        # ETH notifications toggle
        eth_style = discord.ButtonStyle.green if self.prefs['eth_notifications'] else discord.ButtonStyle.red
        eth_button = discord.ui.Button(
            label=f"Ethereum Notifications: {'ON' if self.prefs['eth_notifications'] else 'OFF'}",
            style=eth_style,
            custom_id="toggle_eth"
        )
        eth_button.callback = self.toggle_eth_notifications
        self.add_item(eth_button)
        
        # DM notifications toggle
        dm_style = discord.ButtonStyle.green if self.prefs['dm_notifications'] else discord.ButtonStyle.red
        dm_button = discord.ui.Button(
            label=f"DM Notifications: {'ON' if self.prefs['dm_notifications'] else 'OFF'}",
            style=dm_style,
            custom_id="toggle_dm"
        )
        dm_button.callback = self.toggle_dm_notifications
        self.add_item(dm_button)
    
    async def toggle_btc_notifications(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only manage your own preferences.", ephemeral=True)
            return
        
        new_value = not self.prefs['btc_notifications']
        crypto_gifting_system.update_notification_preferences(self.user_id, btc_notifications=new_value)
        self.prefs['btc_notifications'] = new_value
        self.update_buttons()
        
        await interaction.response.edit_message(view=self)
    
    async def toggle_eth_notifications(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only manage your own preferences.", ephemeral=True)
            return
        
        new_value = not self.prefs['eth_notifications']
        crypto_gifting_system.update_notification_preferences(self.user_id, eth_notifications=new_value)
        self.prefs['eth_notifications'] = new_value
        self.update_buttons()
        
        await interaction.response.edit_message(view=self)
    
    async def toggle_dm_notifications(self, interaction: discord.Interaction):
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("You can only manage your own preferences.", ephemeral=True)
                return
            
            new_value = not self.prefs['dm_notifications']
            crypto_gifting_system.update_notification_preferences(self.user_id, dm_notifications=new_value)
            self.prefs['dm_notifications'] = new_value
            self.update_buttons()
            
            await interaction.response.edit_message(view=self)
        except Exception as e:
            logger.error(f"Error toggling DM notifications: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("Error updating preferences", ephemeral=True)
            else:
                await interaction.followup.send("Error updating preferences", ephemeral=True)