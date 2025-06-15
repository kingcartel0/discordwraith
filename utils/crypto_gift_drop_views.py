"""
Discord Views for Crypto Gift Drop System
Interactive UI components for creating and claiming gift drops
"""

import discord
from discord.ext import commands
from typing import Dict, List, Optional
import asyncio
from datetime import datetime, timezone
from utils.crypto_gift_drops import crypto_gift_drop_system
from utils.crypto_gifting import crypto_gifting_system
import logging

logger = logging.getLogger(__name__)

class GiftDropCreateModal(discord.ui.Modal):
    """Modal for creating crypto gift drops"""
    
    def __init__(self):
        super().__init__(title="🎁 Create Crypto Gift Drop", timeout=300)
        
        self.currency = discord.ui.TextInput(
            label="Currency (BTC or ETH)",
            placeholder="btc",
            default="btc",
            max_length=3,
            required=True
        )
        self.add_item(self.currency)
        
        self.amount = discord.ui.TextInput(
            label="Total Amount",
            placeholder="0.001",
            max_length=20,
            required=True
        )
        self.add_item(self.amount)
        
        self.max_claims = discord.ui.TextInput(
            label="Maximum Claims",
            placeholder="5",
            default="5",
            max_length=3,
            required=True
        )
        self.add_item(self.max_claims)
        
        self.duration = discord.ui.TextInput(
            label="Duration (minutes)",
            placeholder="60",
            default="60",
            max_length=4,
            required=True
        )
        self.add_item(self.duration)
        
        self.claim_message = discord.ui.TextInput(
            label="Custom Message (optional)",
            placeholder="Happy holidays! Claim your crypto gift!",
            max_length=200,
            required=False,
            style=discord.TextStyle.paragraph
        )
        self.add_item(self.claim_message)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            # Validate inputs
            currency = self.currency.value.lower()
            if currency not in ['btc', 'eth']:
                await interaction.response.send_message("❌ Invalid currency. Use 'btc' or 'eth'.", ephemeral=True)
                return
            
            try:
                amount = float(self.amount.value)
                max_claims = int(self.max_claims.value)
                duration = int(self.duration.value)
            except ValueError:
                await interaction.response.send_message("❌ Invalid number format. Please check your inputs.", ephemeral=True)
                return
            
            if amount <= 0 or max_claims <= 0 or duration <= 0:
                await interaction.response.send_message("❌ All values must be greater than 0.", ephemeral=True)
                return
            
            if max_claims > 50:
                await interaction.response.send_message("❌ Maximum claims cannot exceed 50.", ephemeral=True)
                return
            
            if duration > 1440:  # 24 hours
                await interaction.response.send_message("❌ Duration cannot exceed 1440 minutes (24 hours).", ephemeral=True)
                return
            
            # Check main wallet balance
            wallet_balance = crypto_gifting_system.get_main_wallet_balance(currency)
            if wallet_balance['available_balance'] < amount:
                await interaction.response.send_message(
                    f"❌ Insufficient wallet balance. Available: {wallet_balance['available_balance']:.8f} {currency.upper()}",
                    ephemeral=True
                )
                return
            
            await interaction.response.defer()
            
            # Create gift drop
            custom_message = self.claim_message.value if self.claim_message.value else None
            drop_id = crypto_gift_drop_system.create_gift_drop(
                creator_id=interaction.user.id,
                guild_id=interaction.guild_id,
                channel_id=interaction.channel_id,
                currency=currency,
                amount=amount,
                max_claims=max_claims,
                duration_minutes=duration,
                claim_message=custom_message
            )
            
            # Create gift drop view and embed
            view = GiftDropClaimView(drop_id)
            embed = await view.get_drop_embed()
            
            # Send the gift drop message
            message = await interaction.followup.send(embed=embed, view=view)
            
            # Update the drop with message ID
            crypto_gift_drop_system.update_message_id(drop_id, message.id)
            
            # Reserve the amount from main wallet
            crypto_gifting_system.reserve_wallet_balance(currency, amount)
            
            logger.info(f"Created gift drop {drop_id} by {interaction.user.id} for {amount} {currency}")
            
        except Exception as e:
            logger.error(f"Error creating gift drop: {e}")
            try:
                await interaction.response.send_message("❌ An error occurred while creating the gift drop.", ephemeral=True)
            except:
                await interaction.followup.send("❌ An error occurred while creating the gift drop.", ephemeral=True)

class GiftDropClaimView(discord.ui.View):
    """Interactive view for claiming crypto gift drops"""
    
    def __init__(self, drop_id: str):
        super().__init__(timeout=None)  # Persistent view
        self.drop_id = drop_id
    
    async def get_drop_embed(self) -> discord.Embed:
        """Generate embed for gift drop display"""
        drop = crypto_gift_drop_system.get_gift_drop(self.drop_id)
        if not drop:
            embed = discord.Embed(
                title="🎁 Gift Drop Expired",
                description="This gift drop is no longer available.",
                color=0xFF0000
            )
            return embed
        
        # Calculate time remaining
        expires_at = datetime.fromisoformat(drop['expires_at'])
        now = datetime.now(timezone.utc)
        time_remaining = expires_at - now
        
        if time_remaining.total_seconds() <= 0:
            embed = discord.Embed(
                title="🎁 Gift Drop Expired",
                description="This gift drop has expired.",
                color=0xFF0000
            )
            return embed
        
        # Format time remaining
        hours, remainder = divmod(int(time_remaining.total_seconds()), 3600)
        minutes, _ = divmod(remainder, 60)
        time_str = f"{hours}h {minutes}m" if hours > 0 else f"{minutes}m"
        
        # Calculate individual claim amount
        if drop['drop_type'] == 'first_come':
            claim_amount = drop['amount'] / drop['max_claims']
        else:
            claim_amount = drop['amount'] / drop['max_claims']  # Average for display
        
        embed = discord.Embed(
            title="🎁 Cryptocurrency Gift Drop",
            color=0xFFD700
        )
        
        if drop['claim_message']:
            embed.description = drop['claim_message']
        
        embed.add_field(
            name="💰 Gift Details",
            value=f"**Currency:** {drop['currency'].upper()}\n"
                  f"**Per Claim:** ~{claim_amount:.8f} {drop['currency'].upper()}\n"
                  f"**Total Pool:** {drop['amount']:.8f} {drop['currency'].upper()}",
            inline=True
        )
        
        embed.add_field(
            name="📊 Claim Status",
            value=f"**Claims:** {drop['current_claims']}/{drop['max_claims']}\n"
                  f"**Remaining:** {drop['max_claims'] - drop['current_claims']}\n"
                  f"**Expires:** {time_str}",
            inline=True
        )
        
        embed.add_field(
            name="🎯 How to Claim",
            value="Click the 🎁 **Claim Gift** button below!\nFirst come, first served.",
            inline=False
        )
        
        # Progress bar
        progress = drop['current_claims'] / drop['max_claims']
        filled = int(progress * 10)
        bar = "🟩" * filled + "⬜" * (10 - filled)
        embed.add_field(
            name="📈 Progress",
            value=f"{bar} {progress*100:.0f}%",
            inline=False
        )
        
        embed.set_footer(text=f"Drop ID: {self.drop_id} • Click ℹ️ for more info")
        
        return embed
    
    @discord.ui.button(label="🎁 Claim Gift", style=discord.ButtonStyle.success, custom_id="crypto_gift_claim")
    async def claim_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle gift claim button"""
        try:
            # Respond immediately to prevent timeout
            await interaction.response.send_message("🔄 Processing your claim...", ephemeral=True)
            
            # Attempt to claim the gift
            success, message, amount_claimed = crypto_gift_drop_system.claim_gift(
                self.drop_id, interaction.user.id
            )
            
            if success:
                # Get drop info for currency
                drop = crypto_gift_drop_system.get_gift_drop(self.drop_id)
                currency = drop['currency']
                
                # Transfer to user's main wallet (via crypto gifting system)
                transfer_success = crypto_gifting_system.transfer_to_user_wallet(
                    recipient_id=interaction.user.id,
                    currency=currency,
                    amount=amount_claimed,
                    gift_type="gift_drop_claim",
                    notes=f"Gift drop claim: {self.drop_id}"
                )
                
                if transfer_success:
                    embed = discord.Embed(
                        title="🎉 Gift Claimed Successfully!",
                        description=f"You claimed **{amount_claimed:.8f} {currency.upper()}**!\n\n"
                                   f"The cryptocurrency has been added to your main wallet.",
                        color=0x00FF00
                    )
                    embed.add_field(
                        name="📱 Next Steps",
                        value="• Check your balance with `/crypto-wallet`\n"
                              "• View transaction history with `/gift-history`",
                        inline=False
                    )
                else:
                    embed = discord.Embed(
                        title="⚠️ Claim Processed with Warning",
                        description=f"You claimed **{amount_claimed:.8f} {currency.upper()}**, but there was an issue transferring to your wallet.\n\nContact an administrator for assistance.",
                        color=0xFFAA00
                    )
                
                await interaction.edit_original_response(content="", embed=embed)
                
                # Update the main message in background
                try:
                    updated_embed = await self.get_drop_embed()
                    
                    # Check if drop is now full or expired
                    updated_drop = crypto_gift_drop_system.get_gift_drop(self.drop_id)
                    if not updated_drop or not updated_drop['is_active']:
                        # Disable all buttons
                        for item in self.children:
                            item.disabled = True
                        updated_embed.color = 0x808080
                        updated_embed.title = "🎁 Gift Drop Completed"
                    
                    # Get the original message and update it
                    if hasattr(interaction, 'message') and interaction.message:
                        await interaction.message.edit(embed=updated_embed, view=self)
                except Exception as update_error:
                    logger.error(f"Failed to update gift drop message: {update_error}")
                
            else:
                embed = discord.Embed(
                    title="❌ Claim Failed",
                    description=message,
                    color=0xFF0000
                )
                await interaction.edit_original_response(content="", embed=embed)
                
        except Exception as e:
            logger.error(f"Error in gift claim: {e}")
            embed = discord.Embed(
                title="❌ Error",
                description="An error occurred while processing your claim. Please try again.",
                color=0xFF0000
            )
            try:
                if interaction.response.is_done():
                    await interaction.followup.send(embed=embed, ephemeral=True)
                else:
                    await interaction.response.send_message(embed=embed, ephemeral=True)
            except Exception as response_error:
                logger.error(f"Failed to send error response: {response_error}")
    
    @discord.ui.button(label="ℹ️ Info", style=discord.ButtonStyle.secondary, custom_id="gift_info")
    async def info_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show detailed gift drop information"""
        try:
            drop = crypto_gift_drop_system.get_gift_drop(self.drop_id)
            if not drop:
                await interaction.response.send_message("❌ Gift drop not found.", ephemeral=True)
                return
            
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)
            
            # Get claims for this drop
            import sqlite3
            conn = sqlite3.connect(crypto_gift_drop_system.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT user_id, amount_claimed, claimed_at 
                FROM gift_claims 
                WHERE drop_id = ? 
                ORDER BY claimed_at ASC
            ''', (self.drop_id,))
            
            claims = cursor.fetchall()
            conn.close()
            
            embed = discord.Embed(
                title="ℹ️ Gift Drop Information",
                color=0x0099FF
            )
            
            # Basic info
            created_at = datetime.fromisoformat(drop['created_at'])
            expires_at = datetime.fromisoformat(drop['expires_at'])
            
            embed.add_field(
                name="📋 Details",
                value=f"**Drop ID:** {self.drop_id}\n"
                      f"**Creator:** <@{drop['creator_id']}>\n"
                      f"**Created:** <t:{int(created_at.timestamp())}:R>\n"
                      f"**Expires:** <t:{int(expires_at.timestamp())}:R>",
                inline=True
            )
            
            embed.add_field(
                name="💰 Distribution",
                value=f"**Total:** {drop['amount']:.8f} {drop['currency'].upper()}\n"
                      f"**Max Claims:** {drop['max_claims']}\n"
                      f"**Per Claim:** ~{drop['amount']/drop['max_claims']:.8f} {drop['currency'].upper()}\n"
                      f"**Type:** {drop['drop_type'].replace('_', ' ').title()}",
                inline=True
            )
            
            # Claims list
            if claims:
                claims_text = ""
                for i, (user_id, amount, claimed_at) in enumerate(claims[:10], 1):
                    claim_time = datetime.fromisoformat(claimed_at)
                    claims_text += f"{i}. <@{user_id}> - {amount:.8f} {drop['currency'].upper()}\n"
                
                if len(claims) > 10:
                    claims_text += f"... and {len(claims) - 10} more"
                
                embed.add_field(
                    name=f"🏆 Claims ({len(claims)})",
                    value=claims_text if claims_text else "No claims yet",
                    inline=False
                )
            else:
                embed.add_field(
                    name="🏆 Claims",
                    value="No claims yet - be the first!",
                    inline=False
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing gift info: {e}")
            try:
                if interaction.response.is_done():
                    await interaction.followup.send("❌ Error loading gift information.", ephemeral=True)
                else:
                    await interaction.response.send_message("❌ Error loading gift information.", ephemeral=True)
            except Exception as response_error:
                logger.error(f"Failed to send info error response: {response_error}")

class GiftDropManagementView(discord.ui.View):
    """View for managing active gift drops"""
    
    def __init__(self, guild_id: int, user_id: int):
        super().__init__(timeout=300)
        self.guild_id = guild_id
        self.user_id = user_id
        self.page = 0
        self.items_per_page = 5
    
    async def get_management_embed(self) -> discord.Embed:
        """Generate embed for gift drop management"""
        # Get active drops for this guild
        active_drops = crypto_gift_drop_system.get_active_drops(self.guild_id)
        
        embed = discord.Embed(
            title="🎁 Active Gift Drops",
            color=0x9932CC
        )
        
        if not active_drops:
            embed.description = "No active gift drops in this server."
            return embed
        
        # Paginate results
        start_idx = self.page * self.items_per_page
        end_idx = start_idx + self.items_per_page
        page_drops = active_drops[start_idx:end_idx]
        
        drops_text = ""
        for drop in page_drops:
            created_at = datetime.fromisoformat(drop['created_at'])
            expires_at = datetime.fromisoformat(drop['expires_at'])
            
            drops_text += f"**{drop['drop_id']}** by <@{drop['creator_id']}>\n"
            drops_text += f"💰 {drop['amount']:.6f} {drop['currency'].upper()} "
            drops_text += f"({drop['current_claims']}/{drop['max_claims']} claimed)\n"
            drops_text += f"⏰ Expires <t:{int(expires_at.timestamp())}:R>\n\n"
        
        embed.description = drops_text
        
        # Add pagination info
        total_pages = (len(active_drops) + self.items_per_page - 1) // self.items_per_page
        embed.set_footer(text=f"Page {self.page + 1}/{total_pages} • {len(active_drops)} total drops")
        
        return embed
    
    @discord.ui.button(label="◀️ Previous", style=discord.ButtonStyle.secondary, disabled=True)
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to previous page"""
        if self.page > 0:
            self.page -= 1
        
        self.update_button_states()
        embed = await self.get_management_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label="▶️ Next", style=discord.ButtonStyle.secondary)
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to next page"""
        active_drops = crypto_gift_drop_system.get_active_drops(self.guild_id)
        total_pages = (len(active_drops) + self.items_per_page - 1) // self.items_per_page
        
        if self.page < total_pages - 1:
            self.page += 1
        
        self.update_button_states()
        embed = await self.get_management_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label="🔄 Refresh", style=discord.ButtonStyle.primary)
    async def refresh(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Refresh the gift drops list"""
        # Clean up expired drops
        crypto_gift_drop_system.cleanup_expired_drops()
        
        self.update_button_states()
        embed = await self.get_management_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    def update_button_states(self):
        """Update button enabled/disabled states"""
        active_drops = crypto_gift_drop_system.get_active_drops(self.guild_id)
        total_pages = max(1, (len(active_drops) + self.items_per_page - 1) // self.items_per_page)
        
        self.previous_page.disabled = (self.page == 0)
        self.next_page.disabled = (self.page >= total_pages - 1) or (len(active_drops) == 0)