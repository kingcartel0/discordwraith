"""
Feature Manager System
Allows bot managers to enable/disable entire categories of bot functionality
"""

import sqlite3
import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import discord
from discord.ext import commands

class FeatureManager:
    def __init__(self, db_path: str = "feature_toggles.db"):
        self.db_path = db_path
        self.init_database()

        # Define feature categories and their associated commands
        self.feature_categories = {
            "verification": {
                "name": "Star Citizen Verification",
                "description": "RSI profile verification and organization membership checking",
                "commands": [
                    "verify", "profile", "unverify", "setup", "setorg", "setrole", 
                    "setlogchannel", "listverified", "verification_panel"
                ],
                "icon": "🔐",
                "enabled_by_default": False
            },
            "casino": {
                "name": "Cryptocurrency Casino",
                "description": "Real money gambling with Bitcoin/Ethereum support",
                "commands": [
                    "casino", "casino-balance", "casino-deposit", "casino-withdraw",
                    "casino-stats", "casino-transactions", "casino-activate", "casino-admin",
                    "casino-leaderboard", "casino-mode", "casino-notifications", 
                    "casino-lifecycle", "casino-authorize", "casino-check-auth"
                ],
                "icon": "🎰",
                "enabled_by_default": True
            },
            "fake_currency": {
                "name": "Practice Gambling",
                "description": "CARTEL Dollars practice gambling system",
                "commands": [
                    "fake-wallet", "fake-leaderboard", "fake-transactions", 
                    "fake-notifications", "fake-stats", "fake-casino"
                ],
                "icon": "💰",
                "enabled_by_default": True
            },
            "coinflip": {
                "name": "Coinflip Games",
                "description": "Real money and practice coinflip challenges",
                "commands": ["coinflip", "coinflip-stats"],
                "icon": "🪙",
                "enabled_by_default": True
            },
            "crypto_features": {
                "name": "Cryptocurrency Features",
                "description": "Crypto wallets, gifting, and house wallet management",
                "commands": [
                    "crypto-gift", "crypto-wallet", "gift-history", "notification-preferences",
                    "wallet-dashboard", "wallet-private-keys", "wallet-transactions",
                    "wallet-deposit", "wallet-balance", "crypto-info", "crypto-search",
                    "house-wallet", "wallet-lookup", "all-wallets", "payout-history",
                    "fund-house", "record-house-deposit", "house-deposit-history", 
                    "house-funding-summary"
                ],
                "icon": "💳",
                "enabled_by_default": True
            },
            "nitro_gambling": {
                "name": "Discord Nitro Gambling",
                "description": "Nitro gift gambling games and rewards",
                "commands": [
                    "nitro-gambling", "nitro-settings", "add-nitro-gift", "nitro-stats"
                ],
                "icon": "🎁",
                "enabled_by_default": True
            },
            "gift_drops": {
                "name": "Gift Drop System",
                "description": "Automated and manual gift drop management",
                "commands": [
                    "set-drop-channel", "toggle-drops", "drop-stats", "manual-drop",
                    "drop-gift", "gift-drops", "my-claims"
                ],
                "icon": "🎊",
                "enabled_by_default": True
            },
            "social_media": {
                "name": "Social Media Lookup",
                "description": "Profile lookup for Twitch, Telegram, Kick.com platforms",
                "commands": [
                    "twitch-profile", "telegram-profile", "kick-profile"
                ],
                "icon": "📱",
                "enabled_by_default": True
            },
            "drug_database": {
                "name": "Drug Information System",
                "description": "Educational drug information and harm reduction resources",
                "commands": [
                    "drug-info", "drug-search", "drug-database", "my-drug-keys"
                ],
                "icon": "💊",
                "enabled_by_default": True
            },
            "aqw_search": {
                "name": "AQW Wiki Search",
                "description": "AdventureQuest Worlds item and world search system",
                "commands": ["aqw-search", "aqw-worlds"],
                "icon": "🗡️",
                "enabled_by_default": True
            },
            "status_monitoring": {
                "name": "Star Citizen Monitoring",
                "description": "Real-time Star Citizen server status monitoring",
                "commands": ["status", "scstatus", "botstatus"],
                "icon": "🚀",
                "enabled_by_default": True
            },
            "monetization": {
                "name": "Licensing & Monetization",
                "description": "Premium licensing and Discord monetization features",
                "commands": [
                    "generate_license", "check_server_license", "monetization_stats",
                    "retry_failed_dms", "test_purchase_notification", "wipe_all_purchases"
                ],
                "icon": "💳",
                "enabled_by_default": True
            }
        }

    def init_database(self):
        """Initialize the feature toggles database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS feature_toggles (
                    guild_id TEXT,
                    category TEXT,
                    enabled BOOLEAN DEFAULT 1,
                    modified_by TEXT,
                    modified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (guild_id, category)
                )
            ''')

            conn.execute('''
                CREATE TABLE IF NOT EXISTS toggle_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id TEXT,
                    category TEXT,
                    action TEXT,
                    previous_state BOOLEAN,
                    new_state BOOLEAN,
                    modified_by TEXT,
                    modified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    reason TEXT
                )
            ''')

    def is_feature_enabled(self, guild_id: str, category: str) -> bool:
        """Check if a feature category is enabled for a guild"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                'SELECT enabled FROM feature_toggles WHERE guild_id = ? AND category = ?',
                (guild_id, category)
            )
            result = cursor.fetchone()

            if result is None:
                # Feature not configured, use default
                return self.feature_categories.get(category, {}).get('enabled_by_default', True)

            return bool(result[0])

    def is_command_enabled(self, guild_id: str, command_name: str) -> bool:
        """Check if a specific command is enabled for a guild"""
        for category, info in self.feature_categories.items():
            if command_name in info['commands']:
                return self.is_feature_enabled(guild_id, category)

        # Command not in any category, assume enabled
        return True

    def toggle_feature(self, guild_id: str, category: str, enabled: bool, 
                      modified_by: str, reason: str = "") -> Tuple[bool, str]:
        """Enable or disable a feature category for a guild"""
        if category not in self.feature_categories:
            return False, f"Unknown feature category: {category}"

        # Get current state from database directly
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                'SELECT enabled FROM feature_toggles WHERE guild_id = ? AND category = ?',
                (guild_id, category)
            )
            result = cursor.fetchone()
            
            if result is None:
                # No record exists, use default
                current_state = self.feature_categories.get(category, {}).get('enabled_by_default', True)
            else:
                current_state = bool(result[0])

            # Allow toggle even if states appear the same (fixes stuck states)
            # Update or insert feature toggle
            conn.execute('''
                INSERT OR REPLACE INTO feature_toggles 
                (guild_id, category, enabled, modified_by, modified_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (guild_id, category, enabled, modified_by, datetime.now().isoformat()))

            # Record in history
            action = "enabled" if enabled else "disabled"
            conn.execute('''
                INSERT INTO toggle_history 
                (guild_id, category, action, previous_state, new_state, modified_by, reason)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (guild_id, category, action, current_state, enabled, modified_by, reason))

        return True, f"Feature '{category}' {action} successfully"

    def get_guild_features(self, guild_id: str) -> Dict[str, Dict]:
        """Get all feature states for a guild"""
        features = {}

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                'SELECT category, enabled, modified_by, modified_at FROM feature_toggles WHERE guild_id = ?',
                (guild_id,)
            )
            configured_features = {row[0]: {
                'enabled': bool(row[1]),
                'modified_by': row[2],
                'modified_at': row[3]
            } for row in cursor.fetchall()}

        # Include all categories with their current state
        for category, info in self.feature_categories.items():
            if category in configured_features:
                features[category] = {
                    **info,
                    **configured_features[category]
                }
            else:
                features[category] = {
                    **info,
                    'enabled': info['enabled_by_default'],
                    'modified_by': None,
                    'modified_at': None
                }

        return features

    def get_disabled_commands(self, guild_id: str) -> List[str]:
        """Get list of all disabled commands for a guild"""
        disabled_commands = []

        for category, info in self.feature_categories.items():
            if not self.is_feature_enabled(guild_id, category):
                disabled_commands.extend(info['commands'])

        return disabled_commands

    def get_toggle_history(self, guild_id: str, limit: int = 50) -> List[Dict]:
        """Get feature toggle history for a guild"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute('''
                SELECT category, action, previous_state, new_state, modified_by, modified_at, reason
                FROM toggle_history 
                WHERE guild_id = ? 
                ORDER BY modified_at DESC 
                LIMIT ?
            ''', (guild_id, limit))

            return [{
                'category': row[0],
                'action': row[1],
                'previous_state': bool(row[2]),
                'new_state': bool(row[3]),
                'modified_by': row[4],
                'modified_at': row[5],
                'reason': row[6]
            } for row in cursor.fetchall()]

    def create_features_embed(self, guild_id: str, guild_name: str) -> discord.Embed:
        """Create Discord embed showing feature status"""
        features = self.get_guild_features(guild_id)

        embed = discord.Embed(
            title=f"🔧 Feature Management - {guild_name}",
            description="Control which bot features are available in your server",
            color=0x2F3136
        )

        enabled_features = []
        disabled_features = []

        for category, info in features.items():
            status_icon = "✅" if info['enabled'] else "❌"
            feature_text = f"{info['icon']} **{info['name']}**"

            if info['enabled']:
                enabled_features.append(f"{status_icon} {feature_text}")
            else:
                disabled_features.append(f"{status_icon} {feature_text}")

        if enabled_features:
            embed.add_field(
                name="🟢 Enabled Features",
                value="\n".join(enabled_features[:10]),  # Limit to prevent embed size issues
                inline=False
            )

        if disabled_features:
            embed.add_field(
                name="🔴 Disabled Features", 
                value="\n".join(disabled_features[:10]),
                inline=False
            )

        if not enabled_features and not disabled_features:
            embed.add_field(
                name="Status",
                value="All features are using default settings",
                inline=False
            )

        embed.set_footer(text="Use the buttons below to manage features")
        return embed

# Command check decorator
def feature_enabled(category: str):
    """Decorator to check if a feature category is enabled before running command"""
    def decorator(func):
        async def wrapper(self, interaction: discord.Interaction, *args, **kwargs):
            # Import here to avoid circular imports
            from bot import feature_manager

            if not feature_manager.is_feature_enabled(str(interaction.guild_id), category):
                feature_info = feature_manager.feature_categories.get(category, {})
                feature_name = feature_info.get('name', category.title())

                embed = discord.Embed(
                    title="❌ Feature Disabled",
                    description=f"The **{feature_name}** feature is currently disabled in this server.",
                    color=0xFF6B6B
                )
                embed.add_field(
                    name="What does this mean?",
                    value="A server administrator has disabled this feature category.",
                    inline=False
                )
                embed.add_field(
                    name="How to enable?",
                    value="Contact a server administrator to enable this feature in the bot management panel.",
                    inline=False
                )

                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            return await func(self, interaction, *args, **kwargs)
        return wrapper
    return decorator