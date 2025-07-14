"""
Advanced Casino Views with Real Gambling Features
Features: Global leaderboard, fake money mode, notification preferences, lifecycle logging
"""

import discord
from discord.ext import commands
from typing import Dict, List, Optional
import asyncio
import sqlite3
from .currency_config import CurrencyConfig
import logging
from utils.casino_system import casino_system

logger = logging.getLogger(__name__)

class UnifiedNotificationSystem:
    """Unified notification system for both real and fake money gambling"""
    
    def __init__(self):
        self.db_path = "unified_notifications.db"
        self.init_database()
    
    def init_database(self):
        """Initialize unified notification preferences database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS unified_notification_preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    
                    -- Real money gambling notifications
                    real_big_win_notifications BOOLEAN DEFAULT 1,
                    real_deposit_notifications BOOLEAN DEFAULT 1,
                    real_withdrawal_notifications BOOLEAN DEFAULT 1,
                    real_game_result_notifications BOOLEAN DEFAULT 0,
                    real_leaderboard_notifications BOOLEAN DEFAULT 1,
                    real_promotional_notifications BOOLEAN DEFAULT 1,
                    real_security_notifications BOOLEAN DEFAULT 1,
                    real_minimum_notification_amount REAL DEFAULT 0.001,
                    
                    -- Fake money gambling notifications
                    fake_daily_bonus_reminders BOOLEAN DEFAULT 0,
                    fake_balance_updates BOOLEAN DEFAULT 0,
                    fake_game_results BOOLEAN DEFAULT 1,
                    fake_leaderboard_notifications BOOLEAN DEFAULT 1,
                    fake_achievement_notifications BOOLEAN DEFAULT 1,
                    fake_streak_notifications BOOLEAN DEFAULT 1,
                    
                    -- Crypto gifting notifications
                    crypto_gift_received BOOLEAN DEFAULT 1,
                    crypto_gift_approved BOOLEAN DEFAULT 1,
                    crypto_gift_denied BOOLEAN DEFAULT 1,
                    crypto_gift_drop_claims BOOLEAN DEFAULT 1,
                    
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, guild_id)
                )
            ''')
            
            conn.commit()
            conn.close()
            logger.info("Unified notification database initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing unified notification database: {e}")
    
    def get_notification_preferences(self, user_id: int, guild_id: int) -> Dict:
        """Get user's unified notification preferences"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT real_big_win_notifications, real_deposit_notifications, real_withdrawal_notifications,
                       real_game_result_notifications, real_leaderboard_notifications, real_promotional_notifications,
                       real_security_notifications, real_minimum_notification_amount,
                       fake_daily_bonus_reminders, fake_balance_updates, fake_game_results,
                       fake_leaderboard_notifications, fake_achievement_notifications, fake_streak_notifications,
                       crypto_gift_received, crypto_gift_approved, crypto_gift_denied, crypto_gift_drop_claims
                FROM unified_notification_preferences 
                WHERE user_id = ? AND guild_id = ?
            ''', (user_id, guild_id))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return {
                    # Real money gambling
                    'real_big_win_notifications': bool(result[0]),
                    'real_deposit_notifications': bool(result[1]),
                    'real_withdrawal_notifications': bool(result[2]),
                    'real_game_result_notifications': bool(result[3]),
                    'real_leaderboard_notifications': bool(result[4]),
                    'real_promotional_notifications': bool(result[5]),
                    'real_security_notifications': bool(result[6]),
                    'real_minimum_notification_amount': result[7],
                    
                    # Fake money gambling
                    'fake_daily_bonus_reminders': bool(result[8]),
                    'fake_balance_updates': bool(result[9]),
                    'fake_game_results': bool(result[10]),
                    'fake_leaderboard_notifications': bool(result[11]),
                    'fake_achievement_notifications': bool(result[12]),
                    'fake_streak_notifications': bool(result[13]),
                    
                    # Crypto gifting
                    'crypto_gift_received': bool(result[14]),
                    'crypto_gift_approved': bool(result[15]),
                    'crypto_gift_denied': bool(result[16]),
                    'crypto_gift_drop_claims': bool(result[17]),
                }
            else:
                # Return defaults
                return {
                    # Real money gambling defaults
                    'real_big_win_notifications': True,
                    'real_deposit_notifications': True,
                    'real_withdrawal_notifications': True,
                    'real_game_result_notifications': False,
                    'real_leaderboard_notifications': True,
                    'real_promotional_notifications': True,
                    'real_security_notifications': True,
                    'real_minimum_notification_amount': 0.001,
                    
                    # Fake money gambling defaults
                    'fake_daily_bonus_reminders': False,
                    'fake_balance_updates': False,
                    'fake_game_results': True,
                    'fake_leaderboard_notifications': True,
                    'fake_achievement_notifications': True,
                    'fake_streak_notifications': True,
                    
                    # Crypto gifting defaults
                    'crypto_gift_received': True,
                    'crypto_gift_approved': True,
                    'crypto_gift_denied': True,
                    'crypto_gift_drop_claims': True,
                }
        except Exception as e:
            logger.error(f"Error getting notification preferences: {e}")
            return {}
    
    def update_notification_preference(self, user_id: int, guild_id: int, preference_key: str, value: bool) -> bool:
        """Update a specific notification preference"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # First, ensure the user has a record
            cursor.execute('''
                INSERT OR IGNORE INTO unified_notification_preferences (user_id, guild_id) 
                VALUES (?, ?)
            ''', (user_id, guild_id))
            
            # Update the specific preference
            cursor.execute(f'''
                UPDATE unified_notification_preferences 
                SET {preference_key} = ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ? AND guild_id = ?
            ''', (value, user_id, guild_id))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error updating notification preference: {e}")
            return False
    
    def update_notification_preferences(self, user_id: int, guild_id: int, preferences: Dict) -> bool:
        """Update multiple notification preferences"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build dynamic update query
            set_clauses = []
            values = []
            
            for key, value in preferences.items():
                set_clauses.append(f"{key} = ?")
                values.append(value)
            
            set_clauses.append("updated_at = CURRENT_TIMESTAMP")
            values.extend([user_id, guild_id])
            
            cursor.execute(f'''
                INSERT OR REPLACE INTO unified_notification_preferences 
                (user_id, guild_id, {', '.join(preferences.keys())}, updated_at)
                VALUES ({', '.join(['?'] * (len(preferences) + 3))})
            ''', [user_id, guild_id] + list(preferences.values()) + ['CURRENT_TIMESTAMP'])
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error updating notification preferences: {e}")
            return False

# Global notification system instance
notification_system = UnifiedNotificationSystem()

class GlobalLeaderboardView(discord.ui.View):
    """Interactive global casino leaderboard with navigation"""
    
    def __init__(self, bot, currency: str = 'btc', page: int = 0):
        super().__init__(timeout=300)
        self.bot = bot
        self.currency = currency.lower()
        self.page = page
        self.items_per_page = 10
    
    async def get_leaderboard_embed(self) -> discord.Embed:
        """Generate leaderboard embed for current page"""
        start_rank = self.page * self.items_per_page + 1
        leaderboard = casino_system.get_global_leaderboard(
            limit=self.items_per_page, 
            currency=self.currency
        )
        
        if not leaderboard:
            embed = discord.Embed(
                title=f"🏆 Global Casino Leaderboard ({self.currency.upper()})",
                description="No players found. Start gambling to appear on the leaderboard!",
                color=0xFFD700
            )
            return embed
        
        embed = discord.Embed(
            title=f"🏆 Global Casino Leaderboard ({self.currency.upper()})",
            description=f"Top players ranked by net profit",
            color=0xFFD700
        )
        
        leaderboard_text = ""
        for entry in leaderboard:
            rank = entry['rank'] + (self.page * self.items_per_page)
            user_id = entry['user_id']
            
            # Get Discord user for better display
            user = self.bot.get_user(user_id)
            if user:
                username_display = f"{user.display_name} (ID: {user_id})"
            else:
                username_display = f"User ID: {user_id}"
            
            net_profit = entry['net_profit']
            total_wagered = entry['total_wagered']
            games_played = entry['games_played']
            best_streak = entry['best_streak']
            
            # Format profit with appropriate emoji
            profit_emoji = "📈" if net_profit >= 0 else "📉"
            profit_text = f"+{net_profit:.6f}" if net_profit >= 0 else f"{net_profit:.6f}"
            
            leaderboard_text += (
                f"**#{rank}** {username_display}\n"
                f"{profit_emoji} **{profit_text}** {self.currency.upper()} profit\n"
                f"🎰 {games_played} games • 🔥 {best_streak} win streak\n"
                f"💰 {total_wagered:.6f} {self.currency.upper()} wagered\n\n"
            )
        
        embed.description = leaderboard_text
        
        # Add footer with navigation info
        total_pages = max(1, (len(leaderboard) + self.items_per_page - 1) // self.items_per_page)
        embed.set_footer(text=f"Page {self.page + 1}/{total_pages} • Updated live")
        
        return embed
    
    @discord.ui.button(label="◀️ Previous", style=discord.ButtonStyle.secondary, disabled=True, custom_id="leaderboard_prev")
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to previous page"""
        if self.page > 0:
            self.page -= 1
            
        # Update button states
        self.update_button_states()
        
        embed = await self.get_leaderboard_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label="▶️ Next", style=discord.ButtonStyle.secondary, custom_id="leaderboard_next")
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to next page"""
        # Check if there are more entries
        next_leaderboard = casino_system.get_global_leaderboard(
            limit=self.items_per_page, 
            currency=self.currency
        )
        
        if len(next_leaderboard) == self.items_per_page:
            self.page += 1
        
        # Update button states
        self.update_button_states()
        
        embed = await self.get_leaderboard_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label="🔄 Switch Currency", style=discord.ButtonStyle.primary, custom_id="leaderboard_switch")
    async def switch_currency(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Switch between BTC and ETH leaderboards"""
        self.currency = 'eth' if self.currency == 'btc' else 'btc'
        self.page = 0  # Reset to first page
        
        # Update button states
        self.update_button_states()
        
        embed = await self.get_leaderboard_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label="📊 My Stats", style=discord.ButtonStyle.success, custom_id="leaderboard_stats")
    async def my_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show user's personal statistics"""
        try:
            user_stats = casino_system.get_user_stats(interaction.user.id)
            
            embed = discord.Embed(
                title=f"📊 {interaction.user.display_name}'s Casino Stats",
                color=0x00FF00
            )
            
            # Use correct field name from the stats data structure
            total_games = user_stats.get('total_games', 0)
            
            if total_games == 0:
                embed.description = "You haven't played any casino games yet!"
                embed.add_field(
                    name="Getting Started",
                    value="Use `/casino` to access games and start gambling!",
                    inline=False
                )
            else:
                embed.add_field(
                    name="🎰 Games Played",
                    value=f"{total_games} total",
                    inline=True
                )
                embed.add_field(
                    name="💰 Total Wagered",
                    value=f"{user_stats.get('total_wagered', 0):.6f} BTC/ETH",
                    inline=True
                )
                embed.add_field(
                    name="📈 Net Profit",
                    value=f"{user_stats.get('net_profit', 0):.6f} BTC/ETH",
                    inline=True
                )
                embed.add_field(
                    name="💸 Total Won",
                    value=f"{user_stats.get('total_won', 0):.6f} BTC/ETH",
                    inline=True
                )
                
                # Add game breakdown if available
                game_breakdown = user_stats.get('game_breakdown', {})
                if game_breakdown:
                    breakdown_text = "\n".join([f"• {game}: {count} games" for game, count in game_breakdown.items()])
                    embed.add_field(
                        name="🎮 Game Breakdown",
                        value=breakdown_text,
                        inline=False
                    )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing user stats: {e}")
            error_embed = discord.Embed(
                title="❌ Stats Error",
                description="Unable to retrieve your casino statistics. Please try again later.",
                color=0xFF0000
            )
            await interaction.response.send_message(embed=error_embed, ephemeral=True)
    
    @discord.ui.button(label="❌ Close", style=discord.ButtonStyle.danger, custom_id="leaderboard_close")
    async def close_leaderboard(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Close the leaderboard"""
        embed = discord.Embed(
            title="🏆 Casino Leaderboard Closed",
            description="Use `/casino` to access the leaderboard again.",
            color=0xFF0000
        )
        await interaction.response.edit_message(embed=embed, view=None)
    
    def update_button_states(self):
        """Update button enabled/disabled states"""
        # Previous button
        self.previous_page.disabled = (self.page == 0)
        
        # Next button - check if there are more entries
        next_leaderboard = casino_system.get_global_leaderboard(
            limit=self.items_per_page + 1, 
            currency=self.currency
        )
        self.next_page.disabled = (len(next_leaderboard) <= self.items_per_page)

class CasinoModeView(discord.ui.View):
    """Casino mode management view for fake/real money toggle"""
    
    def __init__(self, bot, guild_id: int, user_id: int):
        super().__init__(timeout=300)
        self.bot = bot
        self.guild_id = guild_id
        self.user_id = user_id
    
    async def get_mode_embed(self) -> discord.Embed:
        """Generate casino mode embed"""
        settings = casino_system.get_casino_mode_settings(self.guild_id, self.user_id)
        
        embed = discord.Embed(
            title="🎰 Casino Mode Settings",
            color=0x00FF00 if settings['fake_money_mode'] else 0xFF6B00
        )
        
        # Current mode
        mode_text = "🎮 **FAKE MONEY MODE**" if settings['fake_money_mode'] else "💰 **REAL MONEY MODE**"
        embed.add_field(
            name="Current Mode",
            value=mode_text,
            inline=False
        )
        
        # Balances
        if settings['fake_money_mode']:
            embed.add_field(
                name="🪙 Fake Balances",
                value=f"₿ {settings.get('primary_currency_balance', 0.0):.6f} BTC\n"
                      f"⧫ {settings.get('primary_currency_balance', 0.0):.6f} {currency_config.get_primary_currency_name()}",
                inline=True
            )
            embed.add_field(
                name="🎁 Daily Bonus",
                value=f"{settings['daily_fake_bonus']:.6f} ETH\n"
                      f"Available every 24h",
                inline=True
            )
        else:
            user_account = casino_system.get_user_account(self.user_id)
            if user_account:
                embed.add_field(
                    name="💰 Real Balances",
                    value=f"₿ {user_account['btc_balance']:.6f} BTC\n"
                          f"⧫ {user_account['eth_balance']:.6f} ETH",
                    inline=True
                )
        
        # Authorization status
        auth_status = "✅ Authorized" if settings['real_money_authorized'] else "❌ Not Authorized"
        embed.add_field(
            name="Real Money Authorization",
            value=auth_status,
            inline=True
        )
        
        # Warning for real money mode
        if not settings['fake_money_mode']:
            embed.add_field(
                name="⚠️ Warning",
                value="You are using REAL cryptocurrency. Losses are permanent!",
                inline=False
            )
        
        return embed
    
    @discord.ui.button(label="🎮 Switch to Fake Money", style=discord.ButtonStyle.success, custom_id="mode_fake")
    async def switch_to_fake(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Switch to fake money mode"""
        try:
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer()
            
            success = casino_system.toggle_fake_money_mode(self.guild_id, self.user_id, True)
            
            if success:
                casino_system.log_lifecycle_event(
                    self.user_id, "mode_switch", "Switched to fake money mode",
                    guild_id=self.guild_id, channel_id=interaction.channel_id
                )
                
                embed = await self.get_mode_embed()
                await interaction.edit_original_response(embed=embed, view=self)
            else:
                await interaction.followup.send(
                    "❌ Failed to switch to fake money mode.", ephemeral=True
                )
        except Exception as e:
            logger.error(f"Error in switch_to_fake: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "❌ An error occurred while switching modes.", ephemeral=True
                )
    
    @discord.ui.button(label="💰 Switch to Real Money", style=discord.ButtonStyle.danger, custom_id="mode_real")
    async def switch_to_real(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Switch to real money mode"""
        try:
            # Check if user is authorized for real money gambling
            is_authorized = casino_system.is_user_authorized(self.user_id)
            
            if not is_authorized:
                await interaction.response.send_message(
                    "❌ You are not authorized for real money gambling. Contact bot managers for authorization.",
                    ephemeral=True
                )
                return
            
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer()
            
            success = casino_system.toggle_fake_money_mode(self.guild_id, self.user_id, False)
            
            if success:
                casino_system.log_lifecycle_event(
                    self.user_id, "mode_switch", "Switched to real money mode",
                    guild_id=self.guild_id, channel_id=interaction.channel_id
                )
                
                embed = await self.get_mode_embed()
                await interaction.edit_original_response(embed=embed, view=self)
            else:
                await interaction.followup.send(
                    "❌ Failed to switch to real money mode. Please try again.",
                    ephemeral=True
                )
        except Exception as e:
            logger.error(f"Error in switch_to_real: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "❌ An error occurred while switching modes.", ephemeral=True
                )
    
    @discord.ui.button(label="🎁 Claim Daily Bonus", style=discord.ButtonStyle.primary, custom_id="mode_bonus")
    async def claim_bonus(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Claim daily fake money bonus"""
        try:
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)
            
            result = casino_system.claim_daily_fake_bonus(self.guild_id, self.user_id)
            
            if result['success']:
                casino_system.log_lifecycle_event(
                    self.user_id, "bonus_claim", 
                    f"Claimed daily bonus: {result['btc_bonus']:.6f} BTC, {result['eth_bonus']:.6f} ETH",
                    guild_id=self.guild_id, channel_id=interaction.channel_id
                )
                
                embed = discord.Embed(
                    title="🎁 Daily Bonus Claimed!",
                    description=f"You received:\n"
                               f"₿ **{result['btc_bonus']:.6f} BTC**\n"
                               f"⧫ **{result['eth_bonus']:.6f} ETH**",
                    color=0x00FF00
                )
                embed.add_field(
                    name="New Balances",
                    value=f"₿ {result['new_btc_balance']:.6f} BTC\n"
                          f"⧫ {result['new_eth_balance']:.6f} ETH",
                    inline=True
                )
                
                await interaction.followup.send(embed=embed, ephemeral=True)
                
                # Update main embed
                main_embed = await self.get_mode_embed()
                try:
                    await interaction.edit_original_response(embed=main_embed, view=self)
                except:
                    # If original message edit fails, try via message ID
                    await interaction.followup.edit_message(interaction.message.id, embed=main_embed, view=self)
            else:
                await interaction.followup.send(
                    f"⏰ {result['message']}", ephemeral=True
                )
        except Exception as e:
            logger.error(f"Error in claim_bonus: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "❌ An error occurred while claiming bonus.", ephemeral=True
                )

class NotificationPreferencesView(discord.ui.View):
    """Casino notification preferences management"""
    
    def __init__(self, bot, user_id: int):
        super().__init__(timeout=300)
        self.bot = bot
        self.user_id = user_id
        self.preferences = casino_system.get_notification_preferences(user_id)
    
    async def get_preferences_embed(self) -> discord.Embed:
        """Generate notification preferences embed"""
        embed = discord.Embed(
            title="🔔 Casino Notification Preferences",
            description="Configure which casino notifications you want to receive",
            color=0x0099FF
        )
        
        # Notification types
        notifications = [
            ("🎉 Big Win Notifications", "big_win_notifications"),
            ("💰 Deposit Notifications", "deposit_notifications"),
            ("🏦 Withdrawal Notifications", "withdrawal_notifications"),
            ("🎰 Game Result Notifications", "game_result_notifications"),
            ("🏆 Leaderboard Notifications", "leaderboard_notifications"),
            ("📢 Promotional Notifications", "promotional_notifications"),
            ("🔒 Security Notifications", "security_notifications")
        ]
        
        prefs_text = ""
        for name, key in notifications:
            status = "✅" if self.preferences.get(key, True) else "❌"
            prefs_text += f"{status} {name}\n"
        
        embed.add_field(
            name="Notification Settings",
            value=prefs_text,
            inline=False
        )
        
        # Minimum notification amount
        min_amount = self.preferences.get('minimum_notification_amount', 0.001)
        embed.add_field(
            name="💰 Minimum Notification Amount",
            value=f"{min_amount:.6f} BTC/ETH",
            inline=True
        )
        
        return embed
    
    @discord.ui.select(
        placeholder="Toggle notification types...",
        options=[
            discord.SelectOption(label="Big Win Notifications", value="big_win_notifications", emoji="🎉"),
            discord.SelectOption(label="Deposit Notifications", value="deposit_notifications", emoji="💰"),
            discord.SelectOption(label="Withdrawal Notifications", value="withdrawal_notifications", emoji="🏦"),
            discord.SelectOption(label="Game Result Notifications", value="game_result_notifications", emoji="🎰"),
            discord.SelectOption(label="Leaderboard Notifications", value="leaderboard_notifications", emoji="🏆"),
            discord.SelectOption(label="Promotional Notifications", value="promotional_notifications", emoji="📢"),
            discord.SelectOption(label="Security Notifications", value="security_notifications", emoji="🔒"),
        ],
        custom_id="notification_toggle"
    )
    async def toggle_notification(self, interaction: discord.Interaction, select: discord.ui.Select):
        """Toggle notification preferences"""
        for value in select.values:
            current = self.preferences.get(value, True)
            self.preferences[value] = not current
        
        # Update preferences in database
        casino_system.update_notification_preferences(self.user_id, self.preferences)
        
        # Log the change
        casino_system.log_lifecycle_event(
            self.user_id, "notification_update", 
            f"Updated notification preferences: {', '.join(select.values)}",
            guild_id=interaction.guild_id, channel_id=interaction.channel_id
        )
        
        embed = await self.get_preferences_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label="📊 Test Notifications", style=discord.ButtonStyle.secondary, custom_id="test_notifications")
    async def test_notifications(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Send test notifications"""
        try:
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)
            
            # Send test notification to user
            embed = discord.Embed(
                title="🧪 Test Notification",
                description="This is a test casino notification. Your preferences are working!",
                color=0x00FF00
            )
            
            await interaction.user.send(embed=embed)
            await interaction.followup.send(
                "✅ Test notification sent! Check your DMs.", ephemeral=True
            )
        except discord.Forbidden:
            await interaction.followup.send(
                "❌ Could not send DM. Please enable DMs from server members.", ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error in test_notifications: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ Error sending test notification", ephemeral=True)
            else:
                await interaction.followup.send("❌ Error sending test notification", ephemeral=True)

class LifecycleLogView(discord.ui.View):
    """Casino lifecycle event log viewer"""
    
    def __init__(self, bot, guild_id: int, user_id: int = None):
        super().__init__(timeout=300)
        self.bot = bot
        self.guild_id = guild_id
        self.user_id = user_id
        self.page = 0
        self.items_per_page = 10
        self.event_filter = None
    
    async def get_log_embed(self) -> discord.Embed:
        """Generate lifecycle log embed"""
        events = casino_system.get_lifecycle_events(
            user_id=self.user_id,
            event_type=self.event_filter,
            guild_id=self.guild_id,
            limit=self.items_per_page
        )
        
        embed = discord.Embed(
            title="📋 Casino Lifecycle Log",
            color=0x9932CC
        )
        
        if not events:
            embed.description = "No casino events found."
            return embed
        
        log_text = ""
        for event in events:
            timestamp = event['created_at'][:19]  # Remove microseconds
            user_mention = f"<@{event['user_id']}>"
            event_type = event['event_type'].replace('_', ' ').title()
            description = event['description']
            
            log_text += f"**{timestamp}** - {event_type}\n"
            log_text += f"{user_mention}: {description}\n\n"
        
        embed.description = log_text
        
        # Add filter info
        filter_text = f"User: {'All' if not self.user_id else f'<@{self.user_id}>'}"
        if self.event_filter:
            filter_text += f" • Type: {self.event_filter.replace('_', ' ').title()}"
        
        embed.set_footer(text=f"Filters: {filter_text} • Page {self.page + 1}")
        
        return embed
    
    @discord.ui.select(
        placeholder="Filter by event type...",
        options=[
            discord.SelectOption(label="All Events", value="all", emoji="📋"),
            discord.SelectOption(label="Mode Switches", value="mode_switch", emoji="🔄"),
            discord.SelectOption(label="Bonus Claims", value="bonus_claim", emoji="🎁"),
            discord.SelectOption(label="Real Money Auth", value="real_money_authorization", emoji="💰"),
            discord.SelectOption(label="Notification Updates", value="notification_update", emoji="🔔"),
            discord.SelectOption(label="Game Events", value="game_event", emoji="🎰"),
        ],
        custom_id="log_filter"
    )
    async def filter_events(self, interaction: discord.Interaction, select: discord.ui.Select):
        """Filter lifecycle events"""
        filter_value = select.values[0]
        self.event_filter = None if filter_value == "all" else filter_value
        self.page = 0  # Reset to first page
        
        embed = await self.get_log_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label="◀️ Previous", style=discord.ButtonStyle.secondary, custom_id="log_prev")
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to previous page"""
        if self.page > 0:
            self.page -= 1
            embed = await self.get_log_embed()
            await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label="▶️ Next", style=discord.ButtonStyle.secondary, custom_id="log_next")
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to next page"""
        self.page += 1
        embed = await self.get_log_embed()
        await interaction.response.edit_message(embed=embed, view=self)