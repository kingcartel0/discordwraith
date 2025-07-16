"""
Discord Views and UI Components for Fake Currency System
Completely separate from real money gambling operations
"""

import discord
from .currency_config import CurrencyConfig
from discord.ext import commands
import logging
from typing import Dict, List, Optional, Any
import asyncio
from datetime import datetime, timezone
from utils.fake_currency_system import fake_currency_system

logger = logging.getLogger(__name__)

class FakeWalletView(discord.ui.View):
    """View for displaying fake currency wallet information"""

    def __init__(self, user_id: int, guild_id: int):
        super().__init__(timeout=None)
        self.user_id = user_id
        self.guild_id = guild_id
        self.currency_config = CurrencyConfig()

    @discord.ui.button(label='💰 Daily Bonus', style=discord.ButtonStyle.green, custom_id='fake_daily_bonus')
    async def daily_bonus_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Claim daily fake currency bonus"""
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("❌ This is not your wallet!", ephemeral=True)
                return

            # Check cooldown first
            can_claim, time_remaining = fake_currency_system.can_claim_daily_bonus(self.user_id, self.guild_id)

            if not can_claim:
                cooldown_msg = f"You must wait {time_remaining} before claiming your next daily bonus!" if time_remaining else "You have already claimed your daily bonus!"
                await interaction.response.send_message(f"❌ {cooldown_msg}", ephemeral=True)
                return

            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)

            success, message, bonus_info = fake_currency_system.claim_daily_bonus(self.user_id, self.guild_id)

            if success:
                embed = discord.Embed(
                    title="🎉 Daily Bonus Claimed!",
                    color=0x00ff00,
                    timestamp=datetime.now(timezone.utc)
                )
                embed.add_field(
                    name="Bonus Received",
                    value=f"🟡 **{bonus_info['primary_currency_amount']:.6f} {self.currency_config.get_primary_currency_name()}**\n"
                          f"🔵 **{bonus_info['secondary_currency_amount']:.4f} {self.currency_config.get_secondary_currency_name()}**",
                    inline=False
                )
                embed.add_field(
                    name="Streak Information",
                    value=f"📅 **Daily Streak:** {bonus_info['streak_count']} days\n"
                          f"📈 **Bonus Multiplier:** {bonus_info['multiplier']:.1f}x",
                    inline=False
                )
                embed.set_footer(text="💡 Claim daily bonuses to build your streak and earn more!")

                # Update wallet display
                wallet = fake_currency_system.get_fake_wallet(self.user_id, self.guild_id)
                new_embed = self.create_wallet_embed(wallet)

                await interaction.edit_original_response(embed=new_embed, view=self)
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.followup.send(f"❌ {message}", ephemeral=True)

        except Exception as e:
            logger.error(f"Error claiming daily bonus: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while claiming bonus.", ephemeral=True)
            else:
                await interaction.followup.send("❌ An error occurred while claiming bonus.", ephemeral=True)

    @discord.ui.button(label='📊 Statistics', style=discord.ButtonStyle.blurple, custom_id='fake_wallet_stats')
    async def statistics_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show fake currency statistics"""
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("❌ This is not your wallet!", ephemeral=True)
                return

            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)

            wallet = fake_currency_system.get_fake_wallet(self.user_id, self.guild_id)
            transactions = fake_currency_system.get_fake_transaction_history(self.user_id, self.guild_id, 10)

            embed = discord.Embed(
                title="📊 Fake Currency Statistics",
                color=0x3498db,
                timestamp=datetime.now(timezone.utc)
            )

            embed.add_field(
                name="💰 Current Balance",
                value=f"🟡 **{wallet['primary_currency']:.8f} {self.currency_config.get_primary_currency_name()}**\n"
                      f"🔵 **{wallet.get('secondary_currency', 0.0):.8f} {self.currency_config.get_secondary_currency_name()}**",
                inline=False
            )

            if transactions:
                transaction_text = ""
                for tx in transactions[:5]:  # Show last 5 transactions
                    tx_type = tx.get('transaction_type', 'unknown')
                    amount = tx.get('amount', 0)
                    currency = tx.get('currency', 'unknown')
                    created_at = tx.get('created_at', 'unknown')

                    transaction_text += f"• {tx_type}: {amount:.8f} {currency.upper()}\n"

                embed.add_field(
                    name="📈 Recent Transactions",
                    value=transaction_text if transaction_text else "No transactions yet",
                    inline=False
                )
            else:
                embed.add_field(
                    name="📈 Recent Transactions",
                    value="No transactions yet",
                    inline=False
            )

            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error showing statistics: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while loading statistics.", ephemeral=True)
            else:
                await interaction.followup.send("❌ An error occurred while loading statistics.", ephemeral=True)

    @discord.ui.button(label='🔄 Reset Wallet', style=discord.ButtonStyle.red, custom_id='fake_wallet_reset')
    async def reset_wallet_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Reset fake currency wallet"""
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("❌ This is not your wallet!", ephemeral=True)
                return

            # Show confirmation modal (modals don't need defer)
            modal = FakeWalletResetModal(self.user_id, self.guild_id)
            await interaction.response.send_modal(modal)

        except Exception as e:
            logger.error(f"Error resetting wallet: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while resetting wallet.", ephemeral=True)

    def create_wallet_embed(self, wallet: Dict) -> discord.Embed:
        """Create wallet display embed"""
        embed = discord.Embed(
            title="💳 Fake Currency Wallet",
            description="*Practice gambling with fake cryptocurrency*",
            color=0xf39c12,
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(
            name="💰 Current Balance",
            value=f"🟡 **{wallet['primary_currency']:.6f} {self.currency_config.get_primary_currency_name()}**\n"
                  f"🔵 **{wallet.get('secondary_currency', 0.0):.4f} {self.currency_config.get_secondary_currency_name()}**",
            inline=True
        )

        can_claim, time_remaining = fake_currency_system.can_claim_daily_bonus(self.user_id, self.guild_id)
        if can_claim:
            bonus_status = "✅ Available"
        else:
            bonus_status = f"⏰ Cooldown: {time_remaining}" if time_remaining else "❌ Already claimed today"

        embed.add_field(
            name="🎁 Daily Bonus",
            value=bonus_status,
            inline=True
        )

        embed.add_field(
            name="📊 Lifetime Stats",
            value=f"📈 **Earned:** {wallet['total_earned']:.6f}\n"
                  f"📉 **Lost:** {wallet['total_lost']:.6f}",
            inline=True
        )

        embed.set_footer(text="⚠️ This is fake currency for practice only - no real money involved!")
        return embed

class FakeWalletResetModal(discord.ui.Modal):
    """Modal for confirming fake wallet reset"""

    def __init__(self, user_id: int, guild_id: int):
        super().__init__(title="Reset Fake Currency Wallet")
        self.user_id = user_id
        self.guild_id = guild_id

        self.confirmation = discord.ui.TextInput(
            label="Type 'RESET' to confirm",
            placeholder="Type RESET to confirm wallet reset",
            required=True,
            max_length=10
        )
        self.add_item(self.confirmation)

    async def on_submit(self, interaction: discord.Interaction):
        """Handle reset confirmation"""
        try:
            if self.confirmation.value.upper() != "RESET":
                await interaction.response.send_message("❌ Invalid confirmation. Wallet reset cancelled.", ephemeral=True)
                return

            success = fake_currency_system.reset_fake_wallet(self.user_id, self.guild_id)

            if success:
                embed = discord.Embed(
                    title="🔄 Wallet Reset Complete",
                    description="Your fake currency wallet has been reset to starting balances.",
                    color=0x00ff00,
                    timestamp=datetime.now(timezone.utc)
                )
                embed.add_field(
                    name="New Balance",
                    value="🟡 **0.001000 {self.currency_config.get_primary_currency_name()}**\n🔵 **0.0100 {self.currency_config.get_secondary_currency_name()}**",
                    inline=False
                )
                embed.set_footer(text="You can now start fresh with your fake currency gambling!")

                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message("❌ Failed to reset wallet. Please try again.", ephemeral=True)

        except Exception as e:
            logger.error(f"Error resetting fake wallet: {e}")
            await interaction.response.send_message("❌ An error occurred during wallet reset.", ephemeral=True)

class FakeLeaderboardView(discord.ui.View):
    """View for fake currency leaderboard with pagination"""

    def __init__(self, guild_id: int, currency: str = 'btc', page: int = 0):
        super().__init__(timeout=300)
        self.guild_id = guild_id
        self.currency = currency
        self.page = page
        self.per_page = 10

    @discord.ui.select(
        placeholder="Choose currency...",
        options=[
            discord.SelectOption(label="Fake Bitcoin", value="btc", emoji="🟡"),
            discord.SelectOption(label="Fake Ethereum", value="eth", emoji="🔵")
        ],
        custom_id="fake_currency_select"
    )
    async def currency_select(self, interaction: discord.Interaction, select: discord.ui.Select):
        """Change leaderboard currency"""
        try:
            self.currency = select.values[0]
            self.page = 0  # Reset to first page

            embed = await self.create_leaderboard_embed(interaction.client)
            await interaction.response.edit_message(embed=embed, view=self)

        except Exception as e:
            logger.error(f"Error changing currency: {e}")
            await interaction.response.send_message("❌ Error changing currency.", ephemeral=True)

    @discord.ui.button(label='◀️ Previous', style=discord.ButtonStyle.grey, custom_id='fake_prev_page')
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Go to previous page"""
        try:
            if self.page > 0:
                self.page -= 1
                embed = await self.create_leaderboard_embed(interaction.client)
                await interaction.response.edit_message(embed=embed, view=self)
            else:
                await interaction.response.send_message("❌ Already on first page.", ephemeral=True)

        except Exception as e:
            logger.error(f"Error going to previous page: {e}")
            await interaction.response.send_message("❌ Error loading previous page.", ephemeral=True)

    @discord.ui.button(label='▶️ Next', style=discord.ButtonStyle.grey, custom_id='fake_next_page')
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Go to next page"""
        try:
            # Check if there are more results
            start_rank = self.page * self.per_page + self.per_page
            leaderboard = fake_currency_system.get_fake_leaderboard(self.guild_id, self.currency, start_rank + self.per_page)

            if len(leaderboard) > start_rank:
                self.page += 1
                embed = await self.create_leaderboard_embed(interaction.client)
                await interaction.response.edit_message(embed=embed, view=self)
            else:
                await interaction.response.send_message("❌ No more pages available.", ephemeral=True)

        except Exception as e:
            logger.error(f"Error going to next page: {e}")
            await interaction.response.send_message("❌ Error loading next page.", ephemeral=True)

    async def create_leaderboard_embed(self, client) -> discord.Embed:
        """Create leaderboard embed"""
        try:
            start_rank = self.page * self.per_page
            leaderboard = fake_currency_system.get_fake_leaderboard(
                self.guild_id, 
                self.currency, 
                start_rank + self.per_page
            )

            # Get the slice for this page
            page_data = leaderboard[start_rank:start_rank + self.per_page]

            currency_emoji = "🟡" if self.currency == 'btc' else "🔵"
            currency_name = "Fake Bitcoin" if self.currency == 'btc' else "Fake Ethereum"

            embed = discord.Embed(
                title=f"🏆 Fake Currency Leaderboard - {currency_name}",
                description=f"*Top fake {self.currency.upper()} holders in this server*",
                color=0xffd700,
                timestamp=datetime.now(timezone.utc)
            )

            if not page_data:
                # Try to auto-initialize guild members
                guild = client.get_guild(self.guild_id)
                if guild and guild.member_count <= 100:  # Only for smaller servers
                    user_ids = [member.id for member in guild.members if not member.bot]
                    initialized_count = fake_currency_system.auto_initialize_guild_users(self.guild_id, user_ids[:50])

                    if initialized_count > 0:
                        # Retry getting leaderboard data
                        leaderboard = fake_currency_system.get_fake_leaderboard(
                            self.guild_id, 
                            self.currency, 
                            start_rank + self.per_page
                        )
                        page_data = leaderboard[start_rank:start_rank + self.per_page]

                if not page_data:
                    embed.add_field(
                        name="📭 No Data",
                        value="No fake currency users found in this server.\nUse `/fake-wallet` to get started with fake currency!",
                        inline=False
                    )
            else:
                leaderboard_text = ""
                for entry in page_data:
                    try:
                        user = client.get_user(entry['user_id'])
                        if user:
                            username_display = f"{user.display_name} (ID: {entry['user_id']})"
                        else:
                            username_display = f"User ID: {entry['user_id']}"

                        rank_emoji = "🥇" if entry['rank'] == 1 else "🥈" if entry['rank'] == 2 else "🥉" if entry['rank'] == 3 else "🏅"

                        leaderboard_text += (
                            f"{rank_emoji} **#{entry['rank']}** {username_display}\n"
                            f"{currency_emoji} **{entry['balance']:.6f}** fake {self.currency.upper()}\n"
                            f"📊 Net: {entry['total_earned'] - entry['total_lost']:+.6f}\n\n"
                        )
                    except Exception as e:
                        logger.error(f"Error processing leaderboard entry: {e}")
                        continue

                embed.add_field(
                    name=f"📊 Rankings (Page {self.page + 1})",
                    value=leaderboard_text[:1024] if leaderboard_text else "No data available",
                    inline=False
                )

            embed.set_footer(text="⚠️ This leaderboard shows fake currency for practice gambling only!")
            return embed

        except Exception as e:
            logger.error(f"Error creating leaderboard embed: {e}")
            return discord.Embed(
                title="❌ Error",
                description="Failed to load leaderboard data.",
                color=0xff0000
            )

class FakeNotificationPreferencesView(discord.ui.View):
    """View for managing fake currency notification preferences"""

    def __init__(self, user_id: int, guild_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.guild_id = guild_id

    @discord.ui.button(label='🔔 Daily Bonus Reminders', style=discord.ButtonStyle.grey, custom_id='fake_daily_reminders')
    async def daily_reminders_toggle(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Toggle daily bonus reminder notifications"""
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("❌ You can only manage your own preferences!", ephemeral=True)
                return

            # Import notification system here to avoid circular imports
            from utils.advanced_casino_views import notification_system

            current_prefs = notification_system.get_notification_preferences(self.user_id, self.guild_id)
            new_value = not current_prefs.get('fake_daily_bonus_reminders', False)

            success = notification_system.update_notification_preference(
                self.user_id, 
                self.guild_id, 
                'fake_daily_bonus_reminders', 
                new_value
            )

            if success:
                button.style = discord.ButtonStyle.green if new_value else discord.ButtonStyle.grey
                button.label = f"🔔 Daily Bonus Reminders {'ON' if new_value else 'OFF'}"

                embed = await self.create_preferences_embed()
                await interaction.response.edit_message(embed=embed, view=self)
            else:
                await interaction.response.send_message("❌ Failed to update preference.", ephemeral=True)

        except Exception as e:
            logger.error(f"Error toggling daily reminders: {e}")
            await interaction.response.send_message("❌ Error updating preferences.", ephemeral=True)

    @discord.ui.button(label='📊 Balance Updates', style=discord.ButtonStyle.grey, custom_id='fake_balance_updates')
    async def balance_updates_toggle(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Toggle fake balance update notifications"""
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("❌ You can only manage your own preferences!", ephemeral=True)
                return

            from utils.advanced_casino_views import notification_system

            current_prefs = notification_system.get_notification_preferences(self.user_id, self.guild_id)
            new_value = not current_prefs.get('balance_updates', False)

            success = notification_system.update_notification_preference(
                self.user_id, 
                self.guild_id, 
                'balance_updates', 
                new_value
            )

            if success:
                button.style = discord.ButtonStyle.green if new_value else discord.ButtonStyle.grey
                button.label = f"📊 Balance Updates {'ON' if new_value else 'OFF'}"

                embed = await self.create_preferences_embed()
                await interaction.response.edit_message(embed=embed, view=self)
            else:
                await interaction.response.send_message("❌ Failed to update preference.", ephemeral=True)

        except Exception as e:
            logger.error(f"Error toggling balance updates: {e}")
            await interaction.response.send_message("❌ Error updating preferences.", ephemeral=True)

    @discord.ui.button(label='🎰 Game Results', style=discord.ButtonStyle.grey, custom_id='fake_game_results')
    async def game_results_toggle(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Toggle fake game result notifications"""
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("❌ You can only manage your own preferences!", ephemeral=True)
                return

            from utils.advanced_casino_views import notification_system

            current_prefs = notification_system.get_notification_preferences(self.user_id, self.guild_id)
            new_value = not current_prefs.get('fake_game_results', True)  # Default to True

            success = notification_system.update_notification_preference(
                self.user_id, 
                self.guild_id, 
                'fake_game_results', 
                new_value
            )

            if success:
                button.style = discord.ButtonStyle.green if new_value else discord.ButtonStyle.grey
                button.label = f"🎰 Game Results {'ON' if new_value else 'OFF'}"

                embed = await self.create_preferences_embed()
                await interaction.response.edit_message(embed=embed, view=self)
            else:
                await interaction.response.send_message("❌ Failed to update preference.", ephemeral=True)

        except Exception as e:
            logger.error(f"Error toggling game results: {e}")
            await interaction.response.send_message("❌ Error updating preferences.", ephemeral=True)

    async def create_preferences_embed(self) -> discord.Embed:
        """Create preferences display embed"""
        try:
            from utils.advanced_casino_views import notification_system

            prefs = notification_system.get_notification_preferences(self.user_id, self.guild_id)

            embed = discord.Embed(
                title="🔔 Fake Currency Notification Preferences",
                description="*Manage your fake gambling notification settings*",
                color=0x3498db,
                timestamp=datetime.now(timezone.utc)
            )

            # Update button states based on current preferences
            for item in self.children:
                if hasattr(item, 'custom_id'):
                    if item.custom_id == 'fake_daily_reminders':
                        enabled = prefs.get('fake_daily_bonus_reminders', False)
                        item.style = discord.ButtonStyle.green if enabled else discord.ButtonStyle.grey
                        item.label = f"🔔 Daily Bonus Reminders {'ON' if enabled else 'OFF'}"
                    elif item.custom_id == 'fake_balance_updates':
                        enabled = prefs.get('balance_updates', False)
                        item.style = discord.ButtonStyle.green if enabled else discord.ButtonStyle.grey
                        item.label = f"📊 Balance Updates {'ON' if enabled else 'OFF'}"
                    elif item.custom_id == 'fake_game_results':
                        enabled = prefs.get('fake_game_results', True)
                        item.style = discord.ButtonStyle.green if enabled else discord.ButtonStyle.grey
                        item.label = f"🎰 Game Results {'ON' if enabled else 'OFF'}"

            status_text = ""
            status_text += f"🔔 Daily Bonus Reminders: {'✅ ON' if prefs.get('fake_daily_bonus_reminders', False) else '❌ OFF'}\n"
            status_text += f"📊 Balance Updates: {'✅ ON' if prefs.get('balance_updates', False) else '❌ OFF'}\n"
            status_text += f"🎰 Game Results: {'✅ ON' if prefs.get('fake_game_results', True) else '❌ OFF'}\n"

            embed.add_field(
                name="Current Settings",
                value=status_text,
                inline=False
            )

            embed.set_footer(text="⚠️ These settings only affect fake currency notifications!")
            return embed

        except Exception as e:
            logger.error(f"Error creating preferences embed: {e}")
            return discord.Embed(
                title="❌ Error",
                description="Failed to load notification preferences.",
                color=0xff0000
            )

class PersistentFakeWalletView(discord.ui.View):
    """Persistent view for handling fake currency wallet interactions after bot restarts"""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label='💰 Daily Bonus', style=discord.ButtonStyle.green, custom_id='persistent_fake_daily_bonus')
    async def daily_bonus_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle daily bonus button for persistent view"""
        try:
            user_id = interaction.user.id
            guild_id = interaction.guild.id if interaction.guild else None

            if not guild_id:
                await interaction.response.send_message("❌ This command can only be used in a server!", ephemeral=True)
                return

            # Check cooldown first
            can_claim, time_remaining = fake_currency_system.can_claim_daily_bonus(user_id, guild_id)

            if not can_claim:
                cooldown_msg = f"You must wait {time_remaining} before claiming your next daily bonus!" if time_remaining else "You have already claimed your daily bonus!"
                await interaction.response.send_message(f"❌ {cooldown_msg}", ephemeral=True)
                return

            # Defer the interaction to prevent timeout
            await interaction.response.defer()

            # Get the claim result and handle it properly
            claim_result = fake_currency_system.claim_daily_bonus(user_id, guild_id)

            # Handle both tuple and dict return formats
            if isinstance(claim_result, tuple) and len(claim_result) == 3:
                success, message, bonus_info = claim_result
            elif isinstance(claim_result, dict):
                success = claim_result.get('success', False)
                message = claim_result.get('message', 'Unknown error')
                bonus_info = claim_result.get('bonus_info', {})
            else:
                success = False
                message = "Invalid response format"
                bonus_info = {}

            if success and bonus_info:
                embed = discord.Embed(
                    title="🎉 Daily Bonus Claimed!",
                    color=0x00ff00,
                    timestamp=discord.utils.utcnow()
                )
                embed.add_field(
                    name="Bonus Received",
                    value=f"🟡 **{bonus_info.get('btc_amount', 0):.6f} {self.currency_config.get_primary_currency_name()}**\n"
                          f"🔵 **{bonus_info.get('eth_amount', 0):.4f} {self.currency_config.get_secondary_currency_name()}**",
                    inline=False
                )
                embed.add_field(
                    name="Streak Information",
                    value=f"📅 **Daily Streak:** {bonus_info.get('streak_count', 1)} days\n"
                          f"📈 **Bonus Multiplier:** {bonus_info.get('multiplier', 1.0):.1f}x",
                    inline=False
                )
                embed.set_footer(text="💡 Claim daily bonuses to build your streak and earn more!")

                # Send updated wallet info
                wallet = fake_currency_system.get_fake_wallet(user_id, guild_id)
                new_view = FakeWalletView(user_id, guild_id)
                new_embed = new_view.create_wallet_embed(wallet)

                await interaction.edit_original_response(embed=new_embed, view=new_view)
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.followup.send(f"❌ {message}", ephemeral=True)

        except Exception as e:
            logger.error(f"Error in persistent daily bonus button: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while claiming bonus.", ephemeral=True)
            else:
                await interaction.followup.send("❌ An error occurred while claiming bonus.", ephemeral=True)

    @discord.ui.button(label='📊 Statistics', style=discord.ButtonStyle.blurple, custom_id='persistent_fake_wallet_stats')
    async def statistics_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle statistics button for persistent view"""
        try:
            user_id = interaction.user.id
            guild_id = interaction.guild.id if interaction.guild else None

            if not guild_id:
                await interaction.response.send_message("❌ This command can only be used in a server!", ephemeral=True)
                return

            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)

            wallet = fake_currency_system.get_fake_wallet(user_id, guild_id)
            transactions = fake_currency_system.get_fake_transaction_history(user_id, guild_id, 10)

            embed = discord.Embed(
                title="📊 Fake Currency Statistics",
                color=0x3498db,
                timestamp=datetime.now(timezone.utc)
            )

            embed.add_field(
                name="💰 Current Balance",
                value=f"🟡 **{wallet['primary_currency']:.8f} {self.currency_config.get_primary_currency_name()}**\n"
                      f"🔵 **{wallet.get('secondary_currency', 0.0):.8f} {self.currency_config.get_secondary_currency_name()}**",
                inline=False
            )

            if transactions:
                transaction_text = ""
                for tx in transactions[:5]:  # Show last 5 transactions
                    tx_type = tx.get('transaction_type', 'unknown')
                    amount = tx.get('amount', 0)
                    currency = tx.get('currency', 'unknown')
                    created_at = tx.get('created_at', 'unknown')

                    transaction_text += f"• {tx_type}: {amount:.8f} {currency.upper()}\n"

                embed.add_field(
                    name="📈 Recent Transactions",
                    value=transaction_text if transaction_text else "No transactions yet",
                    inline=False
                )
            else:
                embed.add_field(
                    name="📈 Recent Transactions",
                    value="No transactions yet",
                    inline=False
            )

            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error showing statistics: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while loading statistics.", ephemeral=True)
            else:
                await interaction.followup.send("❌ An error occurred while loading statistics.", ephemeral=True)

    @discord.ui.button(label='🔄 Reset Wallet', style=discord.ButtonStyle.red, custom_id='persistent_fake_wallet_reset')
    async def reset_wallet_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle reset wallet button for persistent view"""
        try:
            user_id = interaction.user.id
            guild_id = interaction.guild.id if interaction.guild else None

            if not guild_id:
                await interaction.response.send_message("❌ This command can only be used in a server!", ephemeral=True)
                return

            # Show confirmation modal
            modal = FakeWalletResetModal(user_id, guild_id)
            await interaction.response.send_modal(modal)

        except Exception as e:
            logger.error(f"Error in persistent reset button: {e}")
            await interaction.response.send_message("❌ An error occurred while resetting wallet.", ephemeral=True)
```