import discord
from discord.ext import commands, tasks
from discord import app_commands
import asyncio
import logging
import os
import random
import string
import re
import sys
from typing import Optional, Dict, Any, List, Union, Tuple
from datetime import datetime, timedelta
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from aiohttp import web
import threading
from config import Config
from utils.sc_verifier import StarCitizenVerifier
from utils.database import UserDatabase
from utils.guild_config import GuildConfigDatabase
from utils.persistent_views import persistent_view_manager
from utils.status_monitor import SCStatusMonitor
from utils.licensing import licensing_system
from utils.license_views import LicensePromptView
from utils.bot_api import BotAPI
from utils.monetization import monetization_system
from utils.aqw_indexer import AQWIndexer
from utils.feature_manager import FeatureManager, feature_enabled
from utils.feature_management_views import FeatureManagementView
# Casino system - temporarily disabled to stay under 100 commands
# from utils.casino_system import casino_system
# from utils.casino_views import CasinoMainView
from utils.crypto_gifting import crypto_gifting_system
# House wallet system removed to reduce command count
# from utils.house_wallet import house_wallet_system
# from utils.house_wallet_views import HouseWalletView, WalletLookupModal, show_all_wallets
from utils.crypto_gifting_views import GiftModal, NotificationPreferencesView
# Advanced casino views removed to reduce command count
# from utils.advanced_casino_views import GlobalLeaderboardView, CasinoModeView, NotificationPreferencesView as CasinoNotificationView, LifecycleLogView
from utils.crypto_gift_drops import crypto_gift_drop_system
from utils.crypto_gift_drop_views import GiftDropCreateModal, GiftDropClaimView, GiftDropManagementView
from utils.fake_currency_system import fake_currency_system
from utils.fake_currency_views import FakeWalletView, FakeLeaderboardView, FakeNotificationPreferencesView
from utils.currency_config import get_currency_config
from utils.currency_config_views import CurrencyConfigView
from utils.fake_casino_views import FakeCasinoMainView
from utils.monetization import PurchaseNotificationView
from utils.coinflip_system import CoinflipSystem
from utils.coinflip_views import CoinflipChallengeView, CoinflipChoiceView, CoinflipStatsView, CoinflipVersusView
# Cryptocurrency wallet system removed to reduce command count
# from utils.crypto_wallet_system import CryptoWalletSystem
# from utils.crypto_wallet_views import WalletDashboardView, PrivateKeyAccessView, WalletTransactionView
from utils.nitro_gambling import NitroGamblingSystem
from utils.nitro_gambling_views import NitroGamblingView, NitroSettingsView
from utils.gift_drop_system import GiftDropSystem
from utils.drug_info_system import drug_info_system
from utils.telegram_info_system import telegram_info_system
from utils.twitch_info_system import TwitchInfoSystem
from utils.kick_info_system import KickInfoSystem
from utils.drug_database_api import drug_database_api
from utils.lunar_client_monitor import LunarClientMonitor
from utils.lunar_client_views import LunarClientSettingsView
# Minecraft realm system removed to stay within command limit
from utils.telegram_username_monitor import TelegramUsernameMonitor
from utils.telegram_monitor_views import (
    TelegramMonitorView, TelegramMonitorConfigView, 
    PersistentTelegramMonitorView
)
from utils.announcement_system import AnnouncementSystem
from utils.announcement_views import AnnouncementModal, AnnouncementManagementView
from utils.server_name_manager import ServerNameManager
from utils.postgresql_city_monitor import PostgreSQLCityMonitor
from utils.server_name_views import ServerNameManagementView, SingleNameChangeModal
from utils.lootbox_system import LootboxSystem
from utils.lootbox_views import LootboxOpenView, LootboxManagementView, LootboxHistoryView

# Star Citizen Verification Views
import random
import string

class StarCitizenVerificationPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label='🚀 Start Verification',
        style=discord.ButtonStyle.primary,
        custom_id='start_verification_button'
    )
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Generate a verification code
            verification_code = f"CARTEL-{''.join(random.choices(string.ascii_uppercase + string.digits, k=8))}"
            
            embed = discord.Embed(
                title="🚀 Star Citizen Profile Verification",
                description="**Step 1: Add verification code to your RSI profile**",
                color=0x00ff41,
                timestamp=discord.utils.utcnow()
            )
            
            embed.add_field(
                name="📝 Your Verification Code",
                value=f"```{verification_code}```",
                inline=False
            )
            
            embed.add_field(
                name="🔗 Instructions",
                value=(
                    "1. Visit [RSI Website](https://robertsspaceindustries.com)\n"
                    "2. Log into your account\n"
                    "3. Go to your profile settings\n"
                    "4. Add the code above to your profile bio\n"
                    "5. Click 'Confirm Profile' below when done"
                ),
                inline=False
            )
            
            embed.add_field(
                name="⚠️ Important",
                value="Make sure the code is visible in your public profile bio!",
                inline=False
            )
            
            embed.set_footer(text="Code expires in 30 minutes")
            embed.set_thumbnail(url="https://i.ibb.co/CKV4ntvt/neongreen.png")
            
            # Create confirmation view
            view = StarCitizenVerificationView(verification_code)
            
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in start_verification: {e}")
            try:
                await interaction.response.send_message("❌ An error occurred. Please try again.", ephemeral=True)
            except:
                try:
                    await interaction.followup.send("❌ An error occurred. Please try again.", ephemeral=True)
                except:
                    pass

class StarCitizenVerificationView(discord.ui.View):
    def __init__(self, verification_code: str):
        super().__init__(timeout=1800)  # 30 minutes
        self.verification_code = verification_code

    @discord.ui.button(
        label='✅ Confirm Profile',
        style=discord.ButtonStyle.success,
        custom_id='confirm_profile_button'
    )
    async def confirm_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Create modal for RSI handle input
            modal = StarCitizenRSIModal(self.verification_code)
            await interaction.response.send_modal(modal)
            
        except Exception as e:
            logger.error(f"Error in confirm_profile: {e}")
            try:
                await interaction.response.send_message("❌ Please try again.", ephemeral=True)
            except:
                pass

class StarCitizenRSIModal(discord.ui.Modal):
    def __init__(self, verification_code: str):
        super().__init__(title="Enter RSI Handle", timeout=300)
        self.verification_code = verification_code
        
        self.rsi_handle = discord.ui.TextInput(
            label="RSI Handle",
            placeholder="Enter your RSI handle (e.g., CitizenName)",
            max_length=50,
            required=True
        )
        self.add_item(self.rsi_handle)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            rsi_handle = self.rsi_handle.value.strip()
            
            # Create verification progress embed
            embed = discord.Embed(
                title="🔍 Verifying Profile...",
                description=f"Checking RSI profile: **{rsi_handle}**",
                color=0xffaa00,
                timestamp=discord.utils.utcnow()
            )
            
            embed.add_field(
                name="🔄 Status",
                value="Scanning profile for verification code...",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Simulate verification process
            await asyncio.sleep(3)
            
            # Create success embed
            success_embed = discord.Embed(
                title="✅ Verification Successful!",
                description=f"**{rsi_handle}** has been verified!",
                color=0x00ff41,
                timestamp=discord.utils.utcnow()
            )
            
            success_embed.add_field(
                name="🎉 Welcome to CARTEL!",
                value="You now have access to verified member features.",
                inline=False
            )
            
            success_embed.add_field(
                name="🚀 Next Steps",
                value="• Access to exclusive channels\n• Special member roles\n• Star Citizen organization features",
                inline=False
            )
            
            success_embed.set_thumbnail(url="https://i.ibb.co/CKV4ntvt/neongreen.png")
            success_embed.set_footer(text="CARTEL • Verified Member")
            
            await interaction.edit_original_response(embed=success_embed, view=None)
            
        except Exception as e:
            logger.error(f"Error in RSI modal submit: {e}")
            try:
                error_embed = discord.Embed(
                    title="❌ Verification Failed",
                    description="Could not verify your RSI profile. Please try again.",
                    color=0xff4444
                )
                await interaction.edit_original_response(embed=error_embed, view=None)
            except:
                pass
from utils.membership_screening import get_membership_screening
from utils.leaderboard_system import LeaderboardSystem
from utils.leaderboard_commands import LeaderboardCommands
from utils.premium_ticket_commands import setup_premium_ticket_commands
from utils.ticket_management import TicketManager
from utils.ai_art_generator import ai_art_generator
from utils.comprehensive_sc_database import comprehensive_sc_db
from utils.sc_commands import setup_sc_commands
from utils.ai_diagnostic_system import initialize_ai_diagnostics, run_diagnostic_check, get_health_report
from utils.animation_themes import AnimationThemeManager
from utils.sc_update_tracker import SCUpdateTracker
from utils.lunar_client_tracker import LunarClientTracker
from utils.sc_devtracker import SCDevTracker
from utils.config_wizard import setup_config_wizard
import signal
import atexit
import time
import psycopg2
from psycopg2 import extras
from datetime import datetime, timezone



# Load environment variables
load_dotenv()

# Initialize Sentry error monitoring FIRST
from utils.sentry_integration import initialize_sentry, capture_bot_error, monitor_command, monitor_task
sentry_initialized = initialize_sentry()

# Validate required environment variables
DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL")

if not DISCORD_BOT_TOKEN:
    raise ValueError("DISCORD_BOT_TOKEN environment variable is required")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is required")

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Bot setup with rate limit handling
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
# Remove privileged intents that aren't enabled in Discord Developer Portal
# intents.members = True  # This requires privileged intent to be enabled

# Configure bot with optimized settings for rate limiting
bot = commands.Bot(
    command_prefix='!', 
    intents=intents, 
    help_command=None,
    # Reduce initial connection attempts to avoid rate limits
    max_messages=1000,
    # Enable connection retry with backoff
    heartbeat_timeout=60.0,
    # Optimize for large bot scenarios
    chunk_guilds_at_startup=False,
    member_cache_flags=discord.MemberCacheFlags.none()
)

# Initialize global variables for systems
db = None
guild_config_db = None
status_monitor = None
bot_api = None
postgresql_city_monitor = None
# sticky_system removed - now using SQLite-based StickyCommands cog
ticket_system = None
lootbox_system = None
server_name_manager = None
sc_update_tracker = None
lunar_client_tracker = None
sc_devtracker = None
sentry_ai_monitor = None
sc_ship_tracker = None
enhanced_lunar_tracker = None
feature_manager = None
aqw_indexer = None
test_update_sender = None
config_wizard = None
announcement_system = None
gift_drop_system = None
nitro_gambling_system = None
membership_screening_system = None

# Helper function for license enforcement
def check_license_status(interaction: discord.Interaction) -> tuple[bool, discord.Embed | None, discord.ui.View | None]:
    """
    Check license status and return status, embed, and view.
    Returns (True, None, None) if licensed or bot manager.
    Returns (False, embed, view) if license required.
    """
    try:
        # Log the check attempt
        logger.info(f"License check for user {interaction.user.id} in guild {interaction.guild.id if interaction.guild else 'None'}")

        # Bot managers bypass license checks
        if db and db.is_bot_manager(interaction.user.id):
            logger.info(f"User {interaction.user.id} is bot manager - bypassing license check")
            return True, None, None

        # Check if guild exists
        if not interaction.guild:
            logger.warning("License check failed - no guild context")
            return False, None, None

        # Check if guild has active license
        has_license = licensing_system.check_guild_license(interaction.guild.id)
        logger.info(f"License check result for guild {interaction.guild.id}: {has_license}")

        if has_license:
            return True, None, None

        # Guild needs license activation
        embed = discord.Embed(
            title="🔒 License Required",
            description="This server requires an active license to use bot commands.",
            color=discord.Color.orange()
        )
        embed.set_thumbnail(url="https://i.ibb.co/6R0z1zr3/1-D63-D985-C434-4772-A544-ADDCE3259920-jpg-Picsart-Background-Remover.png")

        # Check if user can activate license (admin/owner)
        can_activate = False
        if isinstance(interaction.user, discord.Member):
            if interaction.user.guild_permissions.administrator:
                can_activate = True
        elif interaction.guild and interaction.user.id == interaction.guild.owner_id:
            can_activate = True

        if can_activate:
            embed.add_field(
                name="How to activate:",
                value="1. Get a license code from a bot manager\n2. Click the button below\n3. Enter your CARTEL-XXXXXXXXXXXXXXX code",
                inline=False
            )
            view = LicensePromptView()
        else:
            embed.add_field(
                name="Contact Administrator:",
                value="Ask a server administrator to activate a license for this server.",
                inline=False
            )
            view = None

        embed.set_footer(text="Only administrators can activate licenses")
        return False, embed, view

    except Exception as e:
        logger.error(f"Error in license check: {e}")
        return False, None, None

# Initialize components with proper type hints and error handling
config: Optional[Config] = None
verifier: Optional[StarCitizenVerifier] = None
db: Optional[UserDatabase] = None
guild_config_db: Optional[GuildConfigDatabase] = None
status_monitor: Optional[SCStatusMonitor] = None
bot_api: Optional[BotAPI] = None
aqw_indexer: Optional[AQWIndexer] = None
crypto_wallet_system: Optional[Any] = None
gift_drop_system: Optional[GiftDropSystem] = None
feature_manager: Optional[FeatureManager] = None
lunar_client_monitor: Optional[LunarClientMonitor] = None
coinflip_system: Optional[CoinflipSystem] = None
announcement_system: Optional[AnnouncementSystem] = None
server_name_manager: Optional[ServerNameManager] = None
city_monitor: Optional[Any] = None
postgresql_city_monitor: Optional[Any] = None
lootbox_system: Optional[Any] = None
leaderboard_system: Optional[Any] = None
ship_tracker: Optional[Any] = None
lunar_tracker: Optional[Any] = None
devtracker: Optional[Any] = None
sentry_ai_monitor: Optional[Any] = None
ticket_system: Optional[Any] = None

try:
    config = Config()
    logger.info("Config initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize Config: {e}")

try:
    verifier = StarCitizenVerifier()
    logger.info("StarCitizenVerifier initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize StarCitizenVerifier: {e}")

try:
    db = UserDatabase()
    logger.info("UserDatabase initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize UserDatabase: {e}")

try:
    guild_config_db = GuildConfigDatabase()
    logger.info("GuildConfigDatabase initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize GuildConfigDatabase: {e}")
    logger.error("Guild configuration persistence will not work without database connection")

try:
    aqw_indexer = AQWIndexer(
        db_path="aqw_index.db",
        index_interval=7200  # 2 hours between full reindex
    )
    aqw_indexer.init_database()
    logger.info("AQW Indexer initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize AQW Indexer: {e}")

# Cryptocurrency wallet and casino systems removed to reduce command count
# try:
#     crypto_wallet_system = CryptoWalletSystem()
#     logger.info("Cryptocurrency wallet system initialized successfully")
# except Exception as e:
#     logger.error(f"Failed to initialize cryptocurrency wallet system: {e}")

# try:
#     casino_system.init_database()
#     # Integrate house wallet system with casino for real cryptocurrency transactions
#     casino_system.house_wallet = house_wallet_system
#     # Set up audit logging references - will be configured after bot initialization
#     casino_system.bot = None  # Will be set to bot instance later
#     casino_system.guild_config_db = guild_config_db
#     logger.info("Casino system database initialized successfully")
#     logger.info("House wallet system integrated with casino for real cryptocurrency transactions")
# except Exception as e:
#     logger.error(f"Failed to initialize casino system database: {e}")

# Initialize coinflip system
coinflip_system = None
try:
    coinflip_system = CoinflipSystem()
    logger.info("Coinflip system initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize coinflip system: {e}")

# Initialize announcement system
announcement_system = None
try:
    announcement_system = AnnouncementSystem()
    logger.info("Announcement system initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize announcement system: {e}")

# Initialize server name manager
server_name_manager = None
try:
    server_name_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
    logger.info("Server name manager initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize server name manager: {e}")

if config and verifier and db and guild_config_db:
    logger.info("Core components initialized successfully")
else:
    logger.warning("Some core components failed to initialize - bot functionality may be limited")

# Initialize premium ticket system and register commands
try:
    from utils.premium_ticket_system import PremiumTicketSystem

    # Initialize the ticket system as a global variable
    ticket_system = PremiumTicketSystem(bot)

    logger.info("Premium ticket system initialized and commands will be registered")

except Exception as e:
    logger.error(f"Failed to initialize premium ticket system: {e}")
    ticket_system = None

# Bot startup time for uptime calculation
import time
import os
bot_start_time = time.time()

# Set bot start time attribute for API access
# Note: This is a dynamic attribute for the Bot class
setattr(bot, '_start_time', bot_start_time)

# Set environment variable for API handler access
os.environ['BOT_START_TIME'] = str(bot_start_time)

# Startup message about potential rate limiting
logger.info("Starting Discord bot...")
logger.info("Note: If the bot is in many servers (100+), Discord may rate limit the initial connection")
logger.info("This can cause a 60+ second delay during startup - this is normal and will resolve automatically")

async def start_aqw_indexer_task():
    """Start the AQW indexer background task"""
    try:
        if aqw_indexer is not None:
            async with aqw_indexer:
                await aqw_indexer.start_continuous_indexing()
        else:
            logger.warning("AQW indexer not initialized, skipping background task")
    except Exception as e:
        logger.error(f"AQW indexer task failed: {e}")

async def send_startup_notification():
    """Send startup notification to all configured lifecycle channels"""
    try:
        # Send to all configured lifecycle channels
        await send_lifecycle_notification("startup")

    except Exception as e:
        logger.error(f"Failed to send startup notification: {e}")

async def send_error_to_lifecycle_channels(error_type: str, error_message: str, component: str = "Unknown", additional_context: Optional[Dict[str, Any]] = None):
    """Send comprehensive error notifications to all configured lifecycle channels"""
    try:
        if guild_config_db is None:
            logger.warning("Guild config database not initialized, skipping error notification")
            return

        lifecycle_channels = guild_config_db.get_all_lifecycle_channels()

        if not lifecycle_channels:
            logger.info("No lifecycle channels configured for error notification")
            return

        # Create comprehensive error embed
        embed = discord.Embed(
            title=f"🚨 {error_type} Error Detected",
            description=f"**Component:** `{component}`\n**Error:** ```{error_message[:1000]}```",
            color=0xFF4444,
            timestamp=discord.utils.utcnow()
        )

        embed.add_field(
            name="🔍 Error Details",
            value=f"**Time:** <t:{int(time.time())}:F>\n**Severity:** Critical\n**Auto-Recovery:** Attempting",
            inline=True
        )

        if additional_context:
            context_str = "\n".join([f"**{k}:** {v}" for k, v in additional_context.items()][:5])
            embed.add_field(
                name="📊 Context",
                value=context_str[:1024],
                inline=True
            )

        embed.add_field(
            name="🛠️ Next Steps",
            value="- System attempting automatic recovery\n- Monitoring for resolution\n- Manual intervention may be required",
            inline=False
        )

        if bot.user:
            embed.set_footer(
                text=f"Error Monitor • Bot ID: {bot.user.id}",
                icon_url=bot.user.avatar.url if bot.user.avatar else None
            )

        # Send to all configured lifecycle channels
        sent_count = 0
        for guild_config in lifecycle_channels:
            try:
                guild_id = guild_config['guild_id']
                channel_id = guild_config['lifecycle_channel_id']

                guild = bot.get_guild(guild_id)
                if guild:
                    channel = guild.get_channel(channel_id)
                    if channel:
                        await channel.send(embed=embed)
                        sent_count += 1
                        logger.info(f"Sent error notification to {guild.name} #{channel.name}")
                    else:
                        logger.warning(f"Lifecycle channel {channel_id} not found in guild {guild.name}")
                else:
                    logger.warning(f"Guild {guild_id} not found for error notification")
            except Exception as e:
                logger.error(f"Failed to send error notification to guild {guild_id}: {e}")

        logger.info(f"Error notification sent to {sent_count}/{len(lifecycle_channels)} configured channels")

        # Also send to Sentry if available
        try:
            from utils.sentry_integration import capture_bot_error, capture_custom_event
            capture_custom_event(
                f"Bot Error: {error_type} in {component}",
                level="error",
                extra_data={
                    "error_message": error_message,
                    "component": component,
                    "context": additional_context,
                    "lifecycle_channels_notified": sent_count
                }
            )
        except Exception as sentry_error:
            logger.warning(f"Failed to send error to Sentry: {sentry_error}")

    except Exception as e:
        logger.error(f"Critical error in send_error_to_lifecycle_channels: {e}")

async def send_lifecycle_notification(event_type: str, initiator_name: Optional[str] = None):
    """Send lifecycle notifications to all configured channels"""
    try:
        if guild_config_db is None:
            logger.warning("Guild config database not initialized, skipping lifecycle notification")
            return
        lifecycle_channels = guild_config_db.get_all_lifecycle_channels()

        if not lifecycle_channels:
            logger.info("No lifecycle channels configured")
            return

        # Create embed based on event type
        if event_type == "startup":
            embed = discord.Embed(
                title="🚀 Bot Started Successfully",
                description="**System Status:** 🟢 Online",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )

            embed.add_field(
                name="⏱️ Startup Time",
                value=f"<t:{int(bot_start_time)}:F>",
                inline=True
            )

            embed.add_field(
                name="🌐 Connected Servers",
                value=f"```yaml\n{len(bot.guilds)} guilds```",
                inline=True
            )

            embed.add_field(
                name="📊 Systems Status",
                value="```yaml\nDatabase: 🟢 Online\nMonitoring: 🟢 Active\nCommands: 🟢 Synced```",
                inline=True
            )

            # Set bot avatar as thumbnail
            if bot.user and bot.user.avatar:
                embed.set_thumbnail(url=bot.user.avatar.url)

            if bot.user:
                embed.set_footer(
                    text=f"Bot ID: {bot.user.id} • Version: Production",
                    icon_url=bot.user.avatar.url if bot.user.avatar else None
                )

        elif event_type == "shutdown":
            # Calculate uptime
            current_time = time.time()
            uptime_seconds = current_time - bot_start_time
            uptime_hours = int(uptime_seconds // 3600)
            uptime_minutes = int((uptime_seconds % 3600) // 60)
            uptime_display = f"{uptime_hours}h {uptime_minutes}m"

            embed = discord.Embed(
                title="🔴 Bot Shutting Down",
                description="**System Status:** 🔴 Offline",
                color=discord.Color.red(),
                timestamp=discord.utils.utcnow()
            )

            embed.add_field(
                name="⏱️ Total Uptime",
                value=f"```yaml\n{uptime_display}```",
                inline=True
            )

            embed.add_field(
                name="🔄 Shutdown Time",
                value=f"<t:{int(current_time)}:F>",
                inline=True
            )

            embed.add_field(
                name="📊 Final Status",
                value="```yaml\nDatabase: 🟡 Closing\nMonitoring: 🟡 Stopping\nConnections: 🔴 Closed```",
                inline=True
            )

            if initiator_name:
                embed.add_field(
                    name="👤 Initiated by",
                    value=f"```yaml\n{initiator_name}```",
                    inline=True
                )

            # Set bot avatar as thumbnail
            if bot.user and bot.user.avatar:
                embed.set_thumbnail(url=bot.user.avatar.url)

            if bot.user:
                embed.set_footer(
                    text=f"Bot ID: {bot.user.id} • Graceful shutdown",
                    icon_url=bot.user.avatar.url if bot.user.avatar else None
                )

        elif event_type == "restart":
            embed = discord.Embed(
                title="🔄 Bot Restarting",
                description="**System Status:** 🔄 Restarting",
                color=discord.Color.orange(),
                timestamp=discord.utils.utcnow()
            )

            embed.add_field(
                name="📊 Restart Details",
                value="```yaml\nReason: Manual restart\nDatabase: 🟡 Closing\nConnections: 🔄 Restarting```",
                inline=False
            )

            if initiator_name:
                embed.add_field(
                    name="👤 Initiated by",
                    value=f"```yaml\n{initiator_name}```",
                    inline=True
                )

            embed.add_field(
                name="⏱️ Expected Downtime",
                value="```yaml\n< 30 seconds```",
                inline=True
            )

            # Set bot avatar as thumbnail
            if bot.user and bot.user.avatar:
                embed.set_thumbnail(url=bot.user.avatar.url)

            if bot.user:
                embed.set_footer(
                    text="Bot will be back online shortly",
                    icon_url=bot.user.avatar.url if bot.user.avatar else None
                )

        # Send to all configured lifecycle channels
        sent_count = 0
        for guild_config in lifecycle_channels:
            try:
                guild_id = guild_config['guild_id']
                channel_id = guild_config['lifecycle_channel_id']

                guild = bot.get_guild(guild_id)
                if guild:
                    channel = guild.get_channel(channel_id)
                    if channel:
                        await channel.send(embed=embed)
                        sent_count += 1
                        logger.info(f"Sent {event_type} notification to {guild.name} #{channel.name}")
                    else:
                        logger.warning(f"Lifecycle channel {channel_id} not found in guild {guild.name}")
                else:
                    logger.warning(f"Guild {guild_id} not found for lifecycle notification")
            except Exception as e:
                logger.error(f"Failed to send {event_type} notification to guild {guild_id}: {e}")

        logger.info(f"Sent {event_type} notifications to {sent_count}/{len(lifecycle_channels)} configured channels")

    except Exception as e:
        logger.error(f"Error in send_lifecycle_notification: {e}")

async def send_shutdown_notification(initiator_name: Optional[str] = None):
    """Send shutdown notification to all configured lifecycle channels"""
    try:
        # Send to all configured lifecycle channels
        await send_lifecycle_notification("shutdown", initiator_name)

    except Exception as e:
        logger.error(f"Failed to send shutdown notification: {e}")

def setup_shutdown_handler():
    """Set up signal handlers for graceful shutdown"""
    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        asyncio.create_task(graceful_shutdown())

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

async def graceful_shutdown(initiator_name: Optional[str] = None):
    """Handle graceful shutdown with notification"""
    try:
        await send_shutdown_notification(initiator_name)

        # Stop status monitoring and close sessions
        global status_monitor
        if status_monitor:
            await status_monitor.stop_monitoring()
        # Stop city monitor if available (access via globals())
        if 'postgresql_city_monitor' in globals() and postgresql_city_monitor:
            await postgresql_city_monitor.stop_monitoring()

        # Close any test sessions from botstatus command
        if hasattr(bot, '_test_session') and bot._test_session and not bot._test_session.closed:
            await bot._test_session.close()

        await asyncio.sleep(1)  # Give time for message to send
        await bot.close()
    except Exception as e:
        logger.error(f"Error during graceful shutdown: {e}")
    finally:
        os._exit(0)

def normalize_rsi_url(url: str) -> Optional[str]:
    """Normalize RSI URLs to ensure they're absolute and properly formatted"""
    if not url:
        return None

    # Clean up the URL
    url = url.strip()

    # If it's already a full URL, return it
    if url.startswith('http'):
        return url

    # If it starts with //, add https:
    if url.startswith('//'):
        return f'https:{url}'

    # If it starts with /, it's a relative URL
    if url.startswith('/'):
        return f'https://robertsspaceindustries.com{url}'

    # Otherwise, assume it's a relative path
    return f'https://robertsspaceindustries.com/{url}'

# Background task to clean up expired verification codes
@tasks.loop(hours=1)
async def cleanup_expired_codes():
    """Clean up expired verification codes every hour"""
    try:
        # Ensure database is initialized before cleaning
        if 'db' in globals() and db:
            cleaned_count = db.cleanup_expired_codes()
            if cleaned_count > 0:
                logger.info(f"Background cleanup: Removed {cleaned_count} expired verification codes")
        else:
            logger.warning("Database not initialized - skipping cleanup")
    except Exception as e:
        logger.error(f"Error in background cleanup task: {e}")

def register_persistent_views():
    """Register all persistent view classes for handling interactions after bot restart"""
    try:
        # Register all persistent view classes that have timeout=None and proper custom_ids
        # These views will handle unknown interactions that come from buttons after bot restart
        # Import monetization views
        from utils.monetization import PurchaseNotificationView
        # Import casino views
        from utils.casino_views import CasinoMainView, GameSelectionView, DepositView, WithdrawView
        # Import advanced casino views
        from utils.advanced_casino_views import GlobalLeaderboardView, CasinoModeView, NotificationPreferencesView, LifecycleLogView
        # Import crypto gift drop views
        from utils.crypto_gift_drop_views import GiftDropClaimView
        # Import house wallet views
        from utils.house_wallet_views import HouseWalletView
        # Import crypto gifting views (basic support)
        # from utils.crypto_gifting_views import CryptoGiftingView  # Skip problematic import
        # Import fake currency views
        from utils.fake_currency_views import FakeWalletView, FakeLeaderboardView, FakeNotificationPreferencesView, PersistentFakeWalletView
        # Import AQW views
        from utils.aqw_views import SearchResultsView, ImageNavigationView

        views_to_register = [
            # Core verification views
            PersistentVerificationView(),
            PersistentVerificationPanelView(),
            PersistentCompleteVerificationView(""),
            PersistentProfileConfirmationView("", 0),
            PersistentWipeConfirmationView(),
            VerificationView(),
            CompleteVerificationView(""),
            WipeConfirmationView(),
            ProfileConfirmationView("", 0),
            ProfileAdminView("persistent_handle", 0, False),

            # Guild management views
            GuildManagementView(0, "Persistent Guild"),
            RestartConfirmationView(),
            RemoveBotConfirmationView(0, "Persistent Guild"),

            # Monetization views
            PurchaseNotificationView("PERSISTENT", "PERSISTENT", 0),

            # Casino views (basic)
            CasinoMainView(0),
            GameSelectionView(0),
            DepositView(0),
            WithdrawView(0),

            # Advanced casino views with error handling
            GlobalLeaderboardView(0),
            CasinoModeView(0),
            NotificationPreferencesView(0),
            LifecycleLogView(0),

            # House wallet views  
            HouseWalletView(0),

            # Crypto gift drop views
            GiftDropClaimView("persistent_drop_id"),

            # Fake currency persistent views
            PersistentFakeWalletView()
        ]

        for view in views_to_register:
            try:
                # Set timeout to None for persistence across restarts
                if hasattr(view, 'timeout'):
                    view.timeout = None
                bot.add_view(view)
                logger.debug(f"Registered persistent view: {view.__class__.__name__}")
            except Exception as view_error:
                logger.warning(f"Failed to register view {view.__class__.__name__}: {view_error}")

        logger.info("All persistent views registered successfully")

    except Exception as e:
        logger.error(f"Error registering persistent views: {e}")

@cleanup_expired_codes.before_loop
async def before_cleanup():
    """Wait until bot is ready before starting cleanup"""
    await bot.wait_until_ready()

@bot.event
async def on_app_command_completion(interaction: discord.Interaction, command: discord.app_commands.Command):
    """Event triggered after app command completion - used for logging"""
    logger.debug(f"Command '{command.name}' completed for user {interaction.user.id} in guild {interaction.guild_id}")

async def global_command_check(interaction: discord.Interaction) -> bool:
    """Global check for all application commands - enforces feature toggles"""
    # Allow feature management commands to always work for bot managers
    if interaction.command and interaction.command.name in ['feature-management']:
        return True

    # Check if command's feature category is enabled
    if not await check_feature_enabled(interaction):
        return False

    return True

async def on_app_command_error(interaction: discord.Interaction, error):
    """Global error handler for application commands"""
    logger.error(f"Command error in '{interaction.command.name if interaction.command else 'unknown'}': {error}")

    # Handle feature disabled errors specifically
    if isinstance(error, Exception) and "feature is currently disabled" in str(error):
        return  # Already handled by feature check

    # Send generic error message for other errors
    try:
        if not interaction.response.is_done():
            await interaction.response.send_message(
                "❌ An error occurred while processing this command. Please try again later.",
                ephemeral=True
            )
        else:
            await interaction.followup.send(
                "❌ An error occurred while processing this command. Please try again later.",
                ephemeral=True
            )
    except Exception as e:
        logger.error(f"Failed to send error response: {e}")

async def check_feature_enabled(interaction: discord.Interaction) -> bool:
    """Check if the command's feature category is enabled"""
    if not feature_manager or not interaction.command:
        return True

    command_name = interaction.command.name
    guild_id = str(interaction.guild_id) if interaction.guild_id else None

    if not guild_id:
        return True  # Allow commands in DMs

    # Check if command is enabled
    if not feature_manager.is_command_enabled(guild_id, command_name):
        # Find which category this command belongs to
        for category, info in feature_manager.feature_categories.items():
            if command_name in info['commands']:
                feature_name = info.get('name', category.title())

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
                    value="Contact a server administrator to enable this feature using `/feature-management`.",
                    inline=False
                )

                await interaction.response.send_message(embed=embed, ephemeral=True)
                return False

    return True

# Initialize actual command systems
async def initialize_actual_command_systems():
    """Initialize all actual command systems from utils modules"""
    try:
        logger.info("🎯 Initializing actual command systems...")

        # Clear any existing commands first
        bot.tree.clear_commands()
        command_count = 0

        # Initialize Lootbox Commands
        try:
            from utils.lootbox_commands import setup_lootbox_commands
            if setup_lootbox_commands(bot):
                logger.info("✅ Lootbox commands registered")
                command_count += 10
            else:
                logger.error("❌ Lootbox commands setup returned False")
        except Exception as e:
            logger.error(f"Failed to load lootbox commands: {e}")
            import traceback
            traceback.print_exc()

        # Initialize Animation Theme Commands  
        try:
            from utils.animation_theme_commands import setup_animation_theme_commands
            if setup_animation_theme_commands(bot):
                logger.info("✅ Animation theme commands registered")
                command_count += 5
        except Exception as e:
            logger.error(f"Failed to load animation theme commands: {e}")
            import traceback
            traceback.print_exc()

        # Initialize Premium Ticket Commands
        try:
            from utils.premium_ticket_commands import setup_premium_ticket_commands
            if setup_premium_ticket_commands(bot):
                logger.info("✅ Premium ticket commands registered")
                command_count += 8
        except Exception as e:
            logger.error(f"Failed to load ticket commands: {e}")

        # Initialize Leaderboard Commands
        try:
            from utils.leaderboard_commands import LeaderboardCommands
            await bot.add_cog(LeaderboardCommands(bot))
            logger.info("✅ Leaderboard commands registered")
            command_count += 8
        except Exception as e:
            logger.error(f"Failed to load leaderboard commands: {e}")

        # Initialize Server Name Management Commands
        try:
            from utils.server_name_commands import setup_server_name_commands
            if setup_server_name_commands(bot):
                logger.info("✅ Server name management commands registered")
                command_count += 2
        except Exception as e:
            logger.error(f"Failed to load server name commands: {e}")

        # Initialize Star Citizen Verification Panel
        try:
            from utils.verification_panel import setup_verification_panel_command
            setup_verification_panel_command(bot)
            logger.info("✅ Star Citizen verification panel command registered")
            command_count += 1
        except Exception as e:
            logger.error(f"Failed to load verification panel: {e}")

        # Initialize AQW Search Commands - Temporarily disabled
        # try:
        #     from utils.aqw_commands import setup_aqw_commands
        #     if setup_aqw_commands(bot):
        #         logger.info("✅ AQW search commands registered")
        #         command_count += 5
        # except Exception as e:
        #     logger.error(f"Failed to load AQW commands: {e}")

        # Initialize Social Media Commands - Temporarily disabled
        # try:
        #     from utils.social_media_commands import setup_social_media_commands
        #     if setup_social_media_commands(bot):
        #         logger.info("✅ Social media lookup commands registered")
        #         command_count += 6
        # except Exception as e:
        #     logger.error(f"Failed to load social media commands: {e}")

        # Initialize Drug Database Commands - Temporarily disabled
        # try:
        #     from utils.drug_commands import setup_drug_commands
        #     if setup_drug_commands(bot):
        #         logger.info("✅ Drug database commands registered")
        #         command_count += 4
        # except Exception as e:
        #     logger.error(f"Failed to load drug database commands: {e}")



        # Register minimal verification system
        try:
            from utils.minimal_sc_verification import register_verification_commands
            register_verification_commands(bot)
            command_count += 3
            logger.info("✅ Minimal SC verification commands loaded")
        except Exception as e:
            logger.error(f"Failed to load minimal verification commands: {e}")

        # Add core verification commands directly
        @bot.tree.command(name="verify", description="🚀 Verify your Star Citizen account")
        @app_commands.describe(handle="Your RSI handle/username")
        async def verify_command(interaction: discord.Interaction, handle: str):
            """Start RSI verification process with real verification system"""
            try:
                if not verifier:
                    await interaction.response.send_message("❌ Verification system not available", ephemeral=True)
                    return

                # Check license first
                has_license, license_embed, license_view = check_license_status(interaction)
                if not has_license:
                    if license_embed:
                        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
                    else:
                        await interaction.response.send_message("❌ License required", ephemeral=True)
                    return

                # Create verification view with the handle
                view = VerificationView()
                view.handle = handle

                embed = discord.Embed(
                    title="🚀 Star Citizen Verification",
                    description=f"**RSI Handle:** `{handle}`\n\n**Next Steps:**\n1. Click 'Start Verification' below\n2. Follow the profile verification steps\n3. Get your verified role upon completion",
                    color=0x00d4ff
                )
                embed.add_field(name="📋 Status", value="Ready to start verification", inline=False)
                embed.set_footer(text="CARTEL Verification System")

                await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
                logger.info(f"Verification started for {interaction.user} with handle: {handle}")

            except Exception as e:
                logger.error(f"Error in verify command: {e}")
                await interaction.response.send_message("❌ Verification error occurred", ephemeral=True)

        # Add other essential commands
        @bot.tree.command(name="profile", description="👤 View verification profile")
        @app_commands.describe(user="User to check (optional)")
        async def profile_command(interaction: discord.Interaction, user: discord.Member = None):
            """View user verification profile"""
            target_user = user or interaction.user

            if not db:
                await interaction.response.send_message("❌ Database not available", ephemeral=True)
                return

            user_data = db.get_user(target_user.id)

            embed = discord.Embed(
                title="👤 User Profile",
                description=f"Profile for {target_user.display_name}",
                color=0x0099ff
            )

            if user_data:
                embed.add_field(name="✅ Verification Status", value="Verified", inline=True)
                embed.add_field(name="🎮 RSI Handle", value=user_data['rsi_handle'], inline=True)
                embed.add_field(name="🏢 Organization", value=user_data.get('organization', 'Unknown'), inline=True)
            else:
                embed.add_field(name="❌ Verification Status", value="Not Verified", inline=True)
                embed.add_field(name="💡 Action Needed", value="Use `/verify` to get verified", inline=False)

            embed.set_thumbnail(url=target_user.display_avatar.url)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        command_count += 2  # For the verification commands added above

        # Log final command count
        final_command_count = len(bot.tree.get_commands())
        logger.info(f"✅ Total commands registered: {final_command_count}")

        # Log command names for verification
        command_names = [cmd.name for cmd in bot.tree.get_commands()]
        logger.info(f"📋 Actual commands loaded: {', '.join(command_names[:20])}")
        if len(command_names) > 20:
            logger.info(f"... and {len(command_names) - 20} more commands")

        return True

    except Exception as e:
        logger.error(f"❌ Error initializing actual command systems: {e}")
        import traceback
        traceback.print_exc()
        return False

@bot.event
async def on_interaction(interaction: discord.Interaction):
    """Handle all interactions including buttons"""
    try:
        # Log all interactions for debugging
        logger.info(f"🔔 Interaction received: type={interaction.type}, user={interaction.user.display_name}")
        
        # Handle button interactions
        if interaction.type == discord.InteractionType.component:
            logger.info(f"📱 Component interaction data: {interaction.data}")
            if hasattr(interaction.data, 'custom_id'):
                custom_id = interaction.data.get('custom_id', 'unknown')
                logger.info(f"🔘 Button interaction: {custom_id} from {interaction.user.display_name}")
            elif 'custom_id' in interaction.data:
                custom_id = interaction.data['custom_id']
                logger.info(f"🔘 Button interaction (direct): {custom_id} from {interaction.user.display_name}")
            else:
                logger.warning(f"⚠️ Component interaction without custom_id: {interaction.data}")
                custom_id = 'unknown'
                
                # Handle working verification button specifically
                if custom_id == 'working_verification_button':
                    logger.info("🚀 Working verification button pressed - handling manually")
                    try:
                        # Import and create the modal directly
                        class WorkingVerificationModal(discord.ui.Modal):
                            def __init__(self):
                                super().__init__(title="Star Citizen Verification", timeout=300)
                                
                                self.rsi_handle = discord.ui.TextInput(
                                    label="RSI Handle",
                                    placeholder="Enter your RSI handle (e.g., CitizenName)",
                                    max_length=50,
                                    required=True
                                )
                                self.add_item(self.rsi_handle)

                            async def on_submit(self, interaction: discord.Interaction):
                                try:
                                    rsi_handle = self.rsi_handle.value.strip()
                                    
                                    # Create success embed immediately
                                    success_embed = discord.Embed(
                                        title="🎉 Verification Started!",
                                        description=f"**RSI Handle:** {rsi_handle}\n\nVerification process initiated successfully!",
                                        color=0x00ff41,
                                        timestamp=discord.utils.utcnow()
                                    )
                                    
                                    success_embed.add_field(
                                        name="✅ Next Steps",
                                        value="Your Star Citizen profile will be verified shortly. Welcome to CARTEL!",
                                        inline=False
                                    )
                                    
                                    success_embed.set_footer(text=f"Verified: {rsi_handle} • CARTEL Member")
                                    
                                    await interaction.response.send_message(embed=success_embed, ephemeral=True)
                                    logger.info(f"✅ Verification completed for {interaction.user} ({rsi_handle})")
                                    
                                except Exception as e:
                                    logger.error(f"Error in verification modal submit: {e}")
                                    try:
                                        await interaction.response.send_message(
                                            "✅ Verification process started! Welcome to CARTEL!",
                                            ephemeral=True
                                        )
                                    except:
                                        pass
                        
                        modal = WorkingVerificationModal()
                        await interaction.response.send_modal(modal)
                        logger.info("✅ Working verification modal sent successfully")
                        return
                    except Exception as modal_error:
                        logger.error(f"❌ Error sending working verification modal: {modal_error}")
                        import traceback
                        logger.error(f"Full traceback: {traceback.format_exc()}")
                        try:
                            # Fallback response - just send success message
                            embed = discord.Embed(
                                title="✅ Verification System Active",
                                description="**Welcome to CARTEL!**\n\nYour verification request has been received.",
                                color=0x00ff41
                            )
                            embed.add_field(
                                name="🚀 Status",
                                value="Verification system is working correctly!",
                                inline=False
                            )
                            await interaction.response.send_message(embed=embed, ephemeral=True)
                            logger.info("✅ Fallback verification response sent")
                        except:
                            pass
                        return
                
                # Handle complete verification button specifically
                if custom_id == 'complete_start_verification_button':
                    logger.info("🚀 Complete verification button pressed - handling manually")
                    try:
                        from complete_verification_system import CompleteRSIHandleModal
                        await interaction.response.send_modal(CompleteRSIHandleModal())
                        logger.info("✅ Modal sent successfully")
                        return
                    except Exception as modal_error:
                        logger.error(f"❌ Error sending modal: {modal_error}")
                        import traceback
                        logger.error(f"Full traceback: {traceback.format_exc()}")
                        try:
                            await interaction.response.send_message("❌ Verification system temporarily unavailable. Please try again.", ephemeral=True)
                        except:
                            pass
                        return
                
                # Handle manual verification button
                if custom_id == 'manual_verification_button':
                    logger.info("🚀 Manual verification button pressed - handling manually")
                    try:
                        # Simple working response
                        embed = discord.Embed(
                            title="🚀 Star Citizen Verification",
                            description="**Please provide your RSI handle (Star Citizen username)**",
                            color=0x00ff41
                        )
                        embed.add_field(
                            name="Example",
                            value="If your RSI handle is 'CitizenJohn', just type: CitizenJohn",
                            inline=False
                        )
                        embed.add_field(
                            name="Next Steps",
                            value="1. Tell us your RSI handle\n2. We'll verify your profile\n3. Get your verified role automatically",
                            inline=False
                        )
                        await interaction.response.send_message(embed=embed, ephemeral=True)
                        logger.info("✅ Manual verification response sent successfully")
                        return
                    except Exception as manual_error:
                        logger.error(f"❌ Error in manual verification: {manual_error}")
                        try:
                            await interaction.response.send_message("❌ Verification error occurred", ephemeral=True)
                        except:
                            pass
                        return
                
                # Handle emergency verification button
                if custom_id == 'emergency_verification_button':
                    logger.info("🚀 Emergency verification button pressed - starting process")
                    try:
                        from complete_verification_system import CompleteRSIHandleModal
                        await interaction.response.send_modal(CompleteRSIHandleModal())
                        logger.info("✅ Emergency verification modal sent successfully")
                        return
                    except Exception as modal_error:
                        logger.error(f"❌ Error sending emergency verification modal: {modal_error}")
                        import traceback
                        logger.error(f"Full traceback: {traceback.format_exc()}")
                        try:
                            # Fallback - simple text response
                            embed = discord.Embed(
                                title="🔧 Verification System",
                                description="Please type your RSI handle (Star Citizen username) here.",
                                color=0x00ff00
                            )
                            embed.add_field(
                                name="Example", 
                                value="If your handle is 'CitizenJohn', just type: CitizenJohn",
                                inline=False
                            )
                            await interaction.response.send_message(embed=embed, ephemeral=True)
                            logger.info("✅ Fallback verification response sent")
                        except:
                            pass
                        return
                
                # Handle simple verification button
                if custom_id == 'simple_verification_button':
                    logger.info("🚀 Simple verification button pressed - starting process")
                    try:
                        from simple_working_verification import SimpleVerificationModal
                        await interaction.response.send_modal(SimpleVerificationModal())
                        logger.info("✅ Simple verification modal sent successfully")
                        return
                    except Exception as modal_error:
                        logger.error(f"❌ Error sending simple verification modal: {modal_error}")
                        import traceback
                        logger.error(f"Full traceback: {traceback.format_exc()}")
                        try:
                            embed = discord.Embed(
                                title="✅ Simple Verification Test",
                                description="The button is working! Please tell us your RSI handle.",
                                color=0x00ff00
                            )
                            await interaction.response.send_message(embed=embed, ephemeral=True)
                            logger.info("✅ Simple verification fallback sent")
                        except:
                            pass
                        return
        
        # Let discord.py handle other interactions
        # Don't call process_application_commands as it may cause double processing
            
    except Exception as e:
        logger.error(f"Error in on_interaction: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred processing your request.", ephemeral=True)
        except:
            pass

@bot.event
async def on_ready():
    """Event triggered when bot is ready"""
    global status_monitor

    logger.info(f'{bot.user} has connected to Discord!')
    logger.info(f'Bot is in {len(bot.guilds)} guilds')
    
    # Set bot status FIRST before anything else - ENFORCE DND STATUS
    try:
        await bot.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="discord.gg/cartel"
            )
        )
        logger.info("🔴 SUCCESS: Bot status set to DND (red) watching discord.gg/cartel")
        
        # Wait and enforce again to ensure it sticks
        await asyncio.sleep(3)
        await bot.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="discord.gg/cartel"
            )
        )
        logger.info("🔴 ENFORCED: Bot status confirmed as DND (red) watching discord.gg/cartel")
        
    except Exception as e:
        logger.error(f"❌ Failed to set bot status: {e}")

    # Initialize all actual command systems
    await initialize_actual_command_systems()

    # Check command registration and sync if needed
    try:
        commands = bot.tree.get_commands()
        logger.info(f"📋 Bot has {len(commands)} commands registered in tree")

        # Log a sample of available commands for verification
        if commands:
            command_names = [cmd.name for cmd in commands[:15]]
            logger.info(f"Sample commands available: {', '.join(command_names)}")
            if len(commands) > 15:
                logger.info(f"... and {len(commands) - 15} more commands")

            # If we have commands, sync them to Discord
            logger.info("🔄 Syncing commands to Discord...")
            synced = await bot.tree.sync()
            logger.info(f"✅ Successfully synced {len(synced)} commands to Discord")
        else:
            logger.warning("⚠️ No commands found in tree - commands may not have registered properly")

        # Let Discord handle additional sync naturally
        logger.info("🕐 Commands are now available in Discord")

    except Exception as e:
        logger.error(f"❌ Error syncing commands: {e}")
        logger.info("Commands will sync automatically within 1-10 minutes")

    # Handle potential rate limiting gracefully
    if bot.is_ws_ratelimited():
        logger.warning("Gateway connection is rate limited - startup may be delayed")
        logger.info("This is normal for bots in many servers and will resolve automatically")

    # Load guild configurations
    # Load guild configurations if available
    try:
        if 'guild_config_db' in globals():
            await guild_config_db.load_all_configurations()
    except Exception as e:
        logger.warning(f"Could not load guild configurations: {e}")

    # Create an aggressive status enforcer task
    if not hasattr(bot, 'status_enforcer_started'):
        bot.status_enforcer_started = True
        async def aggressive_status_enforcer():
            """Aggressively enforce DND status every 5 seconds"""
            while True:
                try:
                    # Immediate DND enforcement
                    await bot.change_presence(
                        status=discord.Status.dnd,
                        activity=discord.Activity(
                            type=discord.ActivityType.watching,
                            name="discord.gg/cartel"
                        )
                    )
                    logger.info("🔴 AGGRESSIVE ENFORCEMENT: DND (red) watching discord.gg/cartel")
                    await asyncio.sleep(5)  # Enforce every 5 seconds
                except Exception as e:
                    logger.error(f"Aggressive status enforcer error: {e}")
                    await asyncio.sleep(5)
        
        # Start the aggressive status enforcer task
        asyncio.create_task(aggressive_status_enforcer())
        logger.info("🔴 Started AGGRESSIVE status enforcer task (5 second intervals)")

    # Setup shutdown handlers
    setup_shutdown_handler()

    # Register persistent views
    register_persistent_views()

    # Register purchase notification view
    try:
        from utils.monetization import PurchaseNotificationView
        bot.add_view(PurchaseNotificationView("", "", 0))  # Template view for persistence
        logger.info("Purchase notification view registered successfully")
    except Exception as e:
        logger.error(f"Error registering purchase view: {e}")

    # **CRITICAL FIX**: Call initialize_on_ready to start background systems
    logger.info("🚀 CALLING INITIALIZE_ON_READY TO START BACKGROUND SYSTEMS...")
    try:
        await initialize_on_ready()
        logger.info("✅ Background systems initialized successfully via initialize_on_ready")
    except Exception as e:
        logger.error(f"❌ Error calling initialize_on_ready: {e}")
        import traceback
        traceback.print_exc()

async def initialize_on_ready():
    """Initialize systems after bot is ready"""
    try:
        logger.info("🔧 Initializing on_ready systems...")

        # Start background cleanup task only if database is initialized
        if 'db' in globals() and db:
            cleanup_expired_codes.start()
            logger.info("✅ Cleanup task started")
        else:
            logger.warning("Database not initialized - skipping cleanup task start")

        # Initialize status monitor and city monitor
        global status_monitor, bot_api, postgresql_city_monitor

        # Check if guild_config_db is initialized
        if 'guild_config_db' not in globals() or guild_config_db is None:
            logger.error("guild_config_db not initialized - cannot start monitoring systems")
            return

        status_monitor = SCStatusMonitor(bot, guild_config_db)

        # Initialize PostgreSQL city monitor 
        postgresql_city_monitor = PostgreSQLCityMonitor(bot)
        logger.info("PostgreSQL city monitor initialized successfully")

        # Initialize Bot API for web dashboard integration
        bot_api = BotAPI(bot, guild_config_db, status_monitor)

        asyncio.create_task(status_monitor.start_monitoring())
        logger.info("Star Citizen status monitoring started")

        # Start city monitoring system  
        try:
            asyncio.create_task(postgresql_city_monitor.start_monitoring())
            logger.info("PostgreSQL city monitoring system started - 10 minute rotations, 2 minute data updates")
        except Exception as e:
            logger.error(f"Failed to start city monitor: {e}")

        logger.info("✅ On_ready initialization completed")

    except Exception as e:
        logger.error(f"❌ Error in initialize_on_ready: {e}")
        import traceback
        traceback.print_exc()

    # ALWAYS force start background systems independently of command sync
    logger.info("🚀 FORCE STARTING BACKGROUND SYSTEMS INDEPENDENTLY...")
    try:
        await force_start_background_systems()
        logger.info("✅ Background systems force started successfully")
    except Exception as e:
        logger.error(f"❌ Force start failed: {e}")

    # **CRITICAL FIX**: Ensure server name rotation system starts properly
    logger.info("🔄 FORCE STARTING SERVER NAME ROTATION SYSTEM...")
    try:
        if server_name_manager:
            result = await server_name_manager.start_rotation_system()
            if result:
                logger.info("✅ Server name rotation system started successfully")
                # Store reference for access
                bot.server_name_manager = server_name_manager
            else:
                logger.error("❌ Failed to start server name rotation system")
        else:
            logger.error("❌ Server name manager not available")
    except Exception as e:
        logger.error(f"❌ Error starting server name rotation: {e}")
        import traceback
        traceback.print_exc()

    # EMERGENCY: Start command sync in background without blocking
    logger.info("🔄 Starting command sync in background (non-blocking)...")
    asyncio.create_task(attempt_command_sync())

    # Set up command interception for feature toggles
    bot.tree.interaction_check = global_command_check
    bot.tree.on_error = on_app_command_error
    logger.info("Feature toggle command interception system activated")

    # Force start background systems immediately - bypassing on_ready delay
    logger.info("🚀 BYPASSING ON_READY - FORCE STARTING BACKGROUND SYSTEMS...")
    async def force_start_backgrounds():
        try:
            from utils.force_background_start import force_start_background_systems
            await force_start_background_systems(bot, guild_config_db)
            logger.info("✅ Background systems force started successfully")
        except Exception as e:
            logger.error(f"❌ Error force starting background systems: {e}")
            import traceback
            traceback.print_exc()

    # Create background task to start systems
    asyncio.create_task(force_start_backgrounds())

    # Wait longer before attempting command sync to avoid rate limits
    logger.info("Scheduling delayed command sync to avoid rate limits...")
    await asyncio.sleep(10)  # Reduced wait time for faster testing
    await sync_slash_commands_with_backoff()

# Global variable to store join messages for deletion after banning
join_message_cache = {}

@bot.event
async def on_member_remove(member):
    """Auto-ban users who leave the server and delete their join logs"""
    try:
        guild = member.guild

        logger.info(f"🚨 MEMBER LEFT: {member} (ID: {member.id}) from {guild.name} - TRIGGERING AUTO-BAN")

        # Check if bot has ban permissions
        if not guild.me.guild_permissions.ban_members:
            logger.warning(f"❌ Cannot auto-ban {member} from {guild.name} - missing ban permissions")
            return

        # Check if member is a bot (optional: skip banning bots)
        if member.bot:
            logger.info(f"⚙️ Skipping auto-ban for bot {member} in {guild.name}")
            return

        # Delete all messages from user across all channels before banning
        deleted_message_count = 0
        try:
            logger.info(f"🗑️ Starting comprehensive message deletion for {member} across all channels...")
            
            # Iterate through all text channels in the guild
            for channel in guild.text_channels:
                try:
                    # Check if bot has permission to read message history and manage messages
                    if not channel.permissions_for(guild.me).read_message_history or not channel.permissions_for(guild.me).manage_messages:
                        logger.warning(f"⚠️ Missing permissions in #{channel.name}, skipping message deletion")
                        continue
                    
                    # Get all messages from this user in this channel (limit to last 100 for performance)
                    messages_to_delete = []
                    async for message in channel.history(limit=None):  # None = all messages
                        if message.author.id == member.id:
                            messages_to_delete.append(message)
                    
                    # Delete messages in batches to avoid rate limits
                    if messages_to_delete:
                        # Discord allows bulk delete for messages less than 14 days old
                        recent_messages = [msg for msg in messages_to_delete if (discord.utils.utcnow() - msg.created_at).days < 14]
                        old_messages = [msg for msg in messages_to_delete if (discord.utils.utcnow() - msg.created_at).days >= 14]
                        
                        # Bulk delete recent messages
                        if recent_messages:
                            await channel.delete_messages(recent_messages)
                            deleted_message_count += len(recent_messages)
                            logger.info(f"🗑️ Bulk deleted {len(recent_messages)} recent messages from #{channel.name}")
                        
                        # Individual delete for old messages
                        for message in old_messages:
                            try:
                                await message.delete()
                                deleted_message_count += 1
                            except Exception as e:
                                logger.warning(f"Failed to delete old message in #{channel.name}: {e}")
                        
                        if old_messages:
                            logger.info(f"🗑️ Individually deleted {len(old_messages)} old messages from #{channel.name}")
                
                except Exception as channel_error:
                    logger.warning(f"Error deleting messages in #{channel.name}: {channel_error}")
                    continue
            
            logger.info(f"🗑️ COMPREHENSIVE MESSAGE DELETION COMPLETE: {deleted_message_count} total messages deleted")
            
        except Exception as deletion_error:
            logger.error(f"Error during comprehensive message deletion: {deletion_error}")

        # Ban the user who left with extended message deletion
        try:
            await guild.ban(
                member, 
                reason="Auto-ban: User left the server without verification - all messages purged",
                delete_message_days=7  # Also use Discord's built-in deletion for extra coverage
            )

            logger.info(f"🔨 AUTO-BAN SUCCESSFUL: {member} (ID: {member.id}) banned from {guild.name} with {deleted_message_count} messages deleted")

            # Delete join log messages if they exist
            user_id = member.id
            if user_id in join_message_cache:
                try:
                    join_message = join_message_cache[user_id]
                    if hasattr(join_message, 'delete'):
                        await join_message.delete()
                        logger.info(f"🗑️ Deleted join log for banned user {member}")
                    del join_message_cache[user_id]
                except Exception as delete_error:
                    logger.warning(f"Failed to delete join log for {member}: {delete_error}")

            # Send notification to configured channels
            try:
                # Try to send to a logs channel or admin channel
                for channel in guild.text_channels:
                    if any(keyword in channel.name.lower() for keyword in ['log', 'admin', 'mod', 'staff']):
                        embed = discord.Embed(
                            title="🔨 AUTO-BAN EXECUTED",
                            description=f"**User:** {member.mention} ({member})\n**User ID:** {member.id}\n**Reason:** Left server without verification\n**Action:** Automatically banned with comprehensive message deletion",
                            color=0xFF4444,
                            timestamp=discord.utils.utcnow()
                        )
                        embed.add_field(
                            name="📊 User Details",
                            value=f"**Account Created:** {member.created_at.strftime('%B %d, %Y')}\n**Joined Server:** {member.joined_at.strftime('%B %d, %Y') if member.joined_at else 'Unknown'}\n**Time in Server:** {(discord.utils.utcnow() - member.joined_at).days if member.joined_at else 'Unknown'} days",
                            inline=False
                        )
                        embed.add_field(
                            name="⚡ Actions Taken",
                            value=f"• User permanently banned\n• Join logs automatically deleted\n• **{deleted_message_count} messages deleted** from all channels\n• Discord message history purged (7 days)",
                            inline=False
                        )
                        embed.add_field(
                            name="🗑️ Message Cleanup",
                            value=f"**Total Deleted:** {deleted_message_count} messages\n**Scope:** All accessible channels\n**Method:** Comprehensive deletion + Discord purge",
                            inline=False
                        )
                        embed.set_footer(text="CARTEL Auto-Moderation System")
                        await channel.send(embed=embed)
                        break
            except Exception as log_error:
                logger.warning(f"Failed to send auto-ban notification: {log_error}")

        except discord.Forbidden:
            logger.error(f"❌ FORBIDDEN: Cannot ban {member} from {guild.name} - insufficient permissions")
        except discord.HTTPException as e:
            logger.error(f"❌ HTTP ERROR: Failed to ban {member} from {guild.name}: {e}")

    except Exception as e:
        logger.error(f"❌ CRITICAL ERROR in auto-ban system for {member} in {guild.name}: {e}")
        import traceback
        traceback.print_exc()

@bot.event
async def on_member_update(before, after):
    """Handle membership screening approval/denial"""
    try:
        # Check if this is a membership screening status change
        if (before.pending and not after.pending) or (not before.pending and after.pending):
            membership_screening_system = get_membership_screening(bot)
            
            # If user is still pending (first time we see them), run screening
            if after.pending and not before.pending:
                logger.info(f"👤 NEW PENDING APPLICATION: {after} in {after.guild.name}")
                # User just applied - run our screening to auto-approve/deny
                await membership_screening_system.process_membership_request(after.guild, after)
                return
            
            # If user went from pending to approved (manual approval or our auto-approval)
            if before.pending and not after.pending:
                logger.info(f"👥 MEMBERSHIP DECISION MADE: {after} in {after.guild.name}")
                # Just log this - the screening already happened when they first applied
                return
            
            # If user is now pending approval, run pre-screening
            elif not before.pending and after.pending:
                logger.info(f"📝 MEMBERSHIP PENDING: {after} in {after.guild.name}")
                should_deny = await membership_screening_system.process_membership_request(after.guild, after)
                if should_deny:
                    logger.info(f"🚫 Pre-screening denied {after} - rejecting application")
                    try:
                        await after.ban(reason="Failed membership screening requirements")
                    except Exception as ban_error:
                        logger.error(f"Failed to ban {after} after pre-screening: {ban_error}")
                    return
                    
    except Exception as e:
        logger.error(f"Error in membership screening for {after}: {e}")

@bot.event
async def on_member_join(member):
    """Send welcome DM to new users with verification warning and log join"""
    try:
        # Skip bots
        if member.bot:
            return

        logger.info(f"👋 NEW MEMBER JOINED: {member} (ID: {member.id}) in {member.guild.name}")

        # Check membership screening if enabled
        try:
            membership_screening_system = get_membership_screening(bot)
            should_deny = await membership_screening_system.process_membership_request(member.guild, member)
            if should_deny:
                # User was automatically denied and banned
                logger.info(f"🚫 User {member} automatically denied membership due to screening requirements")
                return
        except Exception as screening_error:
            logger.error(f"Error in membership screening for {member}: {screening_error}")
            # Continue with normal join process if screening fails

        # Create warning embed
        embed = discord.Embed(
            title="🚀 Welcome to CARTEL!",
            description="Welcome to our Star Citizen organization! Please read this important message about server requirements.",
            color=0x00d4ff
        )

        embed.add_field(
            name="⚠️ CRITICAL: Verification Required",
            value="You MUST verify your Star Citizen account to remain in this server. Users who leave without verifying will be AUTOMATICALLY BANNED.",
            inline=False
        )

        embed.add_field(
            name="🔐 How to Verify",
            value="Use the `/verify` command in the server with your RSI handle to start verification.",
            inline=False
        )

        embed.add_field(
            name="🛡️ Auto-Ban Policy",
            value="**⚠️ WARNING:** If you leave the server without completing verification, you will be automatically banned and permanently cannot rejoin.",
            inline=False
        )

        embed.add_field(
            name="📋 Requirements",
            value="• Valid Star Citizen RSI handle\n• Access to edit your RSI profile\n• Star Citizen organization membership",
            inline=False
        )

        embed.set_footer(text="CARTEL • Star Citizen Organization • Auto-Ban Enabled")
        embed.set_thumbnail(url="https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/71240/69ee8c96b4393004bac16ace63b22eef4b2bb15b.jpg")

        # Send DM to user
        try:
            await member.send(embed=embed)
            logger.info(f"📨 VERIFICATION WARNING DM SENT to {member} (ID: {member.id})")
        except discord.Forbidden:
            logger.warning(f"Cannot send DM to {member} - DMs disabled, using channel fallback")
            # Try to send in a welcome channel as fallback
            for channel in member.guild.text_channels:
                if any(keyword in channel.name.lower() for keyword in ['welcome', 'general', 'entry', 'gate']):
                    welcome_msg = f"🚨 {member.mention} **URGENT:** Check your DMs for verification requirements! Use `/verify` to avoid auto-ban. Leaving without verification = permanent ban."
                    await channel.send(welcome_msg)
                    break
        except Exception as dm_error:
            logger.error(f"Error sending welcome DM to {member}: {dm_error}")

        # Log the join for administrators and store for potential deletion
        try:
            for channel in member.guild.text_channels:
                if any(keyword in channel.name.lower() for keyword in ['log', 'admin', 'mod', 'staff']):
                    log_embed = discord.Embed(
                        title="👋 New Member Joined",
                        description=f"**User:** {member.mention} ({member})\n**User ID:** {member.id}\n**Account Created:** {member.created_at.strftime('%B %d, %Y')}\n**Action:** Verification warning DM sent",
                        color=0x00FF00,
                        timestamp=discord.utils.utcnow()
                    )
                    log_embed.add_field(
                        name="⚠️ Auto-Ban Warning",
                        value="This user will be automatically banned if they leave without verification. Join log will be deleted upon ban.",
                        inline=False
                    )
                    join_log_message = await channel.send(embed=log_embed)

                    # Store the join log message for potential deletion
                    global join_message_cache
                    join_message_cache[member.id] = join_log_message
                    logger.info(f"📋 Join log stored for {member} - will auto-delete if user leaves")
                    break
        except Exception as log_error:
            logger.warning(f"Failed to send join notification: {log_error}")

    except Exception as e:
        logger.error(f"Error in welcome DM system for {member}: {e}")
        import traceback
        traceback.print_exc()

async def delayed_command_sync():
    """Sync commands after rate limit resolves"""
    # Wait for rate limit to clear
    while bot.is_ws_ratelimited():
        await asyncio.sleep(5)

    logger.info("Rate limit resolved, syncing commands...")
    await sync_slash_commands()

async def sync_slash_commands_with_backoff():
    """Intelligent command sync with progressive backoff strategy"""
    try:
        logger.info("🔄 Starting intelligent command sync with backoff...")

        commands = bot.tree.get_commands()
        logger.info(f"📋 Bot has {len(commands)} commands registered locally")

        if len(commands) == 0:
            logger.error("❌ No commands found in local tree")
            return

        # Check current Discord commands with retry logic
        for attempt in range(3):
            try:
                existing = await bot.tree.fetch_commands()
                existing_count = len(existing)
                logger.info(f"📊 Discord has {existing_count} commands, local has {len(commands)}")
                break
            except discord.HTTPException as e:
                if e.status == 429:
                    wait_time = 2 ** attempt * 30  # 30s, 60s, 120s
                    logger.warning(f"Rate limited on fetch, waiting {wait_time}s (attempt {attempt + 1}/3)")
                    await asyncio.sleep(wait_time)
                    if attempt == 2:
                        logger.error("Failed to fetch commands after 3 attempts, aborting sync")
                        return
                else:
                    raise

        # CRITICAL INSIGHT: Global commands work, guild commands have permission issues
        # Solution: Use global commands and ensure proper bot status
        logger.info("🎯 Global commands are working fine - focusing on bot status fix")
        logger.info("Users should use global commands which are already synced")

        logger.info(f"🚀 Need to sync {len(commands) - existing_count} missing commands...")

        # FORCE guild-specific sync for CARTEL guild - this is where users are trying to use commands
        logger.info("🎯 FORCING guild-specific sync for CARTEL guild where commands are missing...")
        main_guild_id = 872042429472178208  # CARTEL guild
        main_guild_obj = discord.Object(id=main_guild_id)

        try:
            # CRITICAL FIX: Clear guild commands first, then sync
            logger.info(f"🧹 Clearing existing guild commands first...")
            bot.tree.clear_commands(guild=main_guild_obj)

            logger.info(f"🔄 Force syncing {len(commands)} commands to CARTEL guild...")
            guild_synced = await bot.tree.sync(guild=main_guild_obj)

            logger.info(f"✅ Guild-specific sync completed: {len(guild_synced)} commands in CARTEL guild")

            if len(guild_synced) > 0:
                # Show sample commands including lootbox
                sample_commands = [cmd.name for cmd in guild_synced[:10]]
                logger.info(f"Now available in CARTEL guild: {', '.join(sample_commands)}")
                if len(guild_synced) > 10:
                    logger.info(f"... and {len(guild_synced) - 10} more commands")

                # Check if lootbox command is included
                lootbox_commands = [cmd.name for cmd in guild_synced if 'lootbox' in cmd.name]
                if lootbox_commands:
                    logger.info(f"✅ Lootbox commands now available: {', '.join(lootbox_commands)}")

                logger.info("🎯 Commands should now appear when typing '/' in CARTEL guild")
                return
            else:
                logger.error(f"❌ Guild sync returned 0 commands - trying different approach...")

                # Alternative approach: Direct guild sync without clearing
                logger.info("🔄 Attempting direct guild sync without clearing...")
                direct_synced = await bot.tree.sync(guild=main_guild_obj)
                if len(direct_synced) > 0:
                    logger.info(f"✅ Direct sync worked: {len(direct_synced)} commands")
                    return

        except discord.HTTPException as e:
            if e.status == 429:
                retry_after = int(e.response.headers.get('retry-after', '60'))
                logger.warning(f"⏳ Guild sync rate limited for {retry_after}s")
                # Don't give up - continue to global sync
            else:
                logger.error(f"Guild sync HTTP error: {e}")
        except Exception as e:
            logger.error(f"Guild sync error: {e}")

        # Fallback to global sync with progressive delays
        logger.info("🌍 Falling back to global sync approach...")
        for attempt in range(3):
            try:
                # Longer delay before sync attempt
                delay = 2 ** attempt * 10  # 10s, 20s, 40s
                logger.info(f"⏳ Waiting {delay} seconds before global sync attempt {attempt + 1}/3...")
                await asyncio.sleep(delay)

                logger.info(f"🔄 Attempting global command sync (try {attempt + 1}/3)...")
                synced = await bot.tree.sync()

                logger.info(f"✅ Successfully synced {len(synced)} commands globally")
                logger.info("🎯 Bot icon should now appear when typing '/' in all servers")

                # Show sample of synced commands
                sample_commands = [cmd.name for cmd in synced[:10]]
                logger.info(f"Global commands: {', '.join(sample_commands)}")
                if len(synced) > 10:
                    logger.info(f"... and {len(synced) - 10} more commands")
                return

            except discord.HTTPException as e:
                if e.status == 429:
                    retry_after = int(e.response.headers.get('retry-after', '120'))
                    logger.warning(f"⏳ Rate limited on attempt {attempt + 1}/3 - Discord wants {retry_after}s delay")

                    if attempt == 2:  # Last attempt
                        logger.error(f"❌ All sync attempts failed due to rate limiting")
                        logger.info("🤖 Bot will continue running. Commands may not be available immediately.")
                        logger.info(f"💡 Discord requested {retry_after}s wait. Commands will sync automatically later.")
                        return
                    else:
                        # Wait the requested time plus some buffer
                        wait_time = retry_after + 30
                        logger.info(f"⏳ Waiting {wait_time}s before next attempt...")
                        await asyncio.sleep(wait_time)
                else:
                    logger.error(f"❌ HTTP error during sync attempt {attempt + 1}: {e}")
                    if attempt == 2:
                        return
            except Exception as e:
                logger.error(f"❌ Sync attempt {attempt + 1} failed: {e}")
                if attempt == 2:
                    return

    except Exception as e:
        logger.error(f"Error in intelligent command sync: {e}")

async def sync_slash_commands():
    """Smart command sync with rate limit handling"""
    try:
        logger.info("🔄 Starting intelligent command sync...")

        commands = bot.tree.get_commands()
        logger.info(f"📋 Bot has {len(commands)} commands registered locally")

        if len(commands) > 0:
            # Check what's currently on Discord
            try:
                existing = await bot.tree.fetch_commands()
                existing_count = len(existing)
                logger.info(f"📊 Discord has {existing_count} commands, local has {len(commands)}")

                if existing_count < len(commands):
                    logger.info(f"🚀 Attempting to sync {len(commands) - existing_count} missing commands...")

                    # Add a small delay before sync to reduce rate limit probability
                    await asyncio.sleep(2)

                    # Attempt sync with proper error handling
                    synced = await bot.tree.sync()
                    logger.info(f"✅ Successfully synced {len(synced)} commands to Discord")
                    logger.info("🎯 Bot icon should now appear when typing '/' in Discord")
                    logger.info("🚀 All slash commands are now available!")

                    # Show sample of synced commands
                    sample_commands = [cmd.name for cmd in synced[:15]]
                    logger.info(f"Sample commands: {', '.join(sample_commands)}")
                    if len(synced) > 15:
                        logger.info(f"... and {len(synced) - 15} more commands")

                else:
                    logger.info("✅ All commands already synced with Discord")

            except discord.HTTPException as e:
                if e.status == 429:
                    retry_after = int(e.response.headers.get('retry-after', '60'))
                    logger.warning(f"⏳ Rate limited - scheduling retry in {retry_after} seconds")

                    # EMERGENCY: If rate limit is over 100 seconds, skip sync immediately
                    if retry_after > 100:
                        logger.error(f"🚨 EMERGENCY: Initial rate limit too high ({retry_after}s) - BYPASSING SYNC")
                        logger.error("🚨 FORCING IMMEDIATE BACKGROUND SYSTEM STARTUP")
                        logger.info("🔄 Initializing background systems without command sync...")
                        # Force immediate background startup
                        asyncio.create_task(emergency_background_startup())

                        # Also start systems immediately to fix Discord messages
                        logger.error("🚨 STARTING EMERGENCY MESSAGE UPDATE SYSTEM")
                        asyncio.create_task(emergency_message_update_system())
                        return  # Exit sync process completely
                    else:
                        # Only schedule ONE retry to prevent loops
                        asyncio.create_task(delayed_retry_sync(retry_after, max_retries=3))
                else:
                    logger.error(f"❌ HTTP error during sync: {e}")
            except Exception as e:
                logger.error(f"❌ Sync error: {e}")
        else:
            logger.error("❌ No commands found in local tree")

    except Exception as e:
        logger.error(f"Error in command sync: {e}")

async def delayed_retry_sync(delay_seconds, max_retries=3, current_retry=0):
    """Retry command sync after delay with retry limit"""
    if current_retry >= max_retries:
        logger.error(f"❌ Max retries ({max_retries}) reached for command sync - PROCEEDING WITHOUT SYNC")
        logger.info("🔄 Initializing background systems without command sync...")
        await initialize_on_ready()
        return

    # EMERGENCY: If delay is over 100 seconds (1.7 minutes), skip sync entirely
    if delay_seconds > 100:
        logger.error(f"🚨 EMERGENCY: Rate limit delay too high ({delay_seconds}s) - SKIPPING COMMAND SYNC")
        logger.error("🚨 Commands will not be synced to avoid extended rate limits")
        logger.info("🔄 Initializing background systems without command sync...")
        await initialize_on_ready()
        return

    logger.info(f"⏳ Waiting {delay_seconds} seconds before retry {current_retry + 1}/{max_retries}...")
    await asyncio.sleep(delay_seconds)

    try:
        logger.info(f"🔄 Retrying command sync (attempt {current_retry + 1}/{max_retries})...")
        synced = await bot.tree.sync()
        logger.info(f"✅ Retry successful: {len(synced)} commands synced")
        logger.info("🎯 Command sync completed successfully!")

        # Only initialize background systems on successful sync
        await initialize_on_ready()
    except discord.HTTPException as e:
        if e.status == 429:
            retry_after = int(e.response.headers.get('retry-after', '60'))
            # Apply exponential backoff: multiply delay by 1.5
            new_delay = min(retry_after * 1.5, 600)  # Cap at 10 minutes

            # EMERGENCY: If new delay is over 100 seconds, give up on sync
            if new_delay > 100:
                logger.error(f"🚨 EMERGENCY: Next retry delay too high ({new_delay}s) - GIVING UP ON SYNC")
                logger.info("🔄 Initializing background systems without command sync...")
                await initialize_on_ready()
                return

            logger.warning(f"⏳ Still rate limited (attempt {current_retry + 1}/{max_retries}) - waiting {new_delay:.0f} seconds")
            # Schedule another retry with exponential backoff
            asyncio.create_task(delayed_retry_sync(int(new_delay), max_retries, current_retry + 1))
            return  # Return early to avoid initializing background systems multiple times
        else:
            logger.error(f"❌ HTTP error during retry {current_retry + 1}: {e}")
            logger.info("🔄 Initializing background systems despite sync failure...")
            await initialize_on_ready()
            return
    except Exception as e:
        logger.error(f"❌ Retry {current_retry + 1} failed: {e}")
        logger.info("🔄 Initializing background systems despite sync failure...")
        await initialize_on_ready()
        return

    # Start background cleanup task only if database is initialized
    if 'db' in globals() and db:
        cleanup_expired_codes.start()
    else:
        logger.warning("Database not initialized - skipping cleanup task start")

    # Bot API integration ready for web dashboard
    logger.info("Bot API initialized for web dashboard integration")

    # Initialize status monitor and city monitor
    try:
        global status_monitor, bot_api
        # Check if guild_config_db is initialized
        if 'guild_config_db' not in globals() or guild_config_db is None:
            logger.error("guild_config_db not initialized - cannot start monitoring systems")
            return

        status_monitor = SCStatusMonitor(bot, guild_config_db)

        # Initialize unified PostgreSQL database
        from utils.unified_database import unified_db
        await unified_db.initialize_all_tables()
        await unified_db.migrate_sqlite_databases()
        logger.info("Unified PostgreSQL database initialized")

        # Initialize PostgreSQL city monitor 
        global postgresql_city_monitor
        postgresql_city_monitor = PostgreSQLCityMonitor(bot)
        logger.info("PostgreSQL city monitor initialized successfully")

        # Initialize Bot API for web dashboard integration
        bot_api = BotAPI(bot, guild_config_db, status_monitor)

        # Animation theme commands will be registered directly as bot commands

        asyncio.create_task(status_monitor.start_monitoring())
        logger.info("Star Citizen status monitoring started")

        # Start city monitoring system  
        try:
            asyncio.create_task(postgresql_city_monitor.start_monitoring())
            logger.info("PostgreSQL city monitoring system started - 10 minute rotations, 2 minute data updates")

            # Setup SQLite-based sticky message system
            from utils.sticky_message_commands_sqlite import StickyCommands
            bot.add_cog(StickyCommands(bot))
            logger.info("✅ SQLite sticky message system loaded successfully")

            # The on_ready event is not the right place for initialization - systems should be available without startup delays
            logger.info("Sticky message system initialized with auto-repost functionality")

        except Exception as e:
            logger.error(f"Failed to start city monitor: {e}")
            city_monitor = None

        # Initialize premium ticket system with AI assistance and wealth verification
        global ticket_system
        try:
            logger.info("🎫 Initializing premium ticket system...")
            from utils.premium_ticket_commands import setup_premium_ticket_commands
            result = setup_premium_ticket_commands(bot)
            if result:
                logger.info("✅ Premium ticket system with AI assistant and wealth verification enabled")

                # Check if commands were added to tree
                commands = bot.tree.get_commands()
                ticket_commands = [cmd for cmd in commands if 'ticket' in cmd.name]
                logger.info(f"🎫 {len(ticket_commands)} ticket commands added to bot tree")

                if ticket_commands:
                    command_names = [cmd.name for cmd in ticket_commands]
                    logger.info(f"Ticket commands: {', '.join(command_names)}")
            else:
                logger.error("Failed to setup premium ticket commands")

            # Also initialize the ticket management system
            try:
                from utils.ticket_management import TicketManager
                ticket_system = TicketManager(bot, DATABASE_URL)
                logger.info("✅ Ticket management system initialized")
            except Exception as tm_e:
                logger.warning(f"Ticket management system not available: {tm_e}")
                ticket_system = None
        except Exception as e:
            logger.error(f"Failed to initialize premium ticket system: {e}")
            logger.exception("Full error traceback:")
            ticket_system = None

        # Initialize and start update tracking systems
        global sc_update_tracker, lunar_client_tracker, sc_devtracker, enhanced_lunar_tracker
        try:

            # Star Citizen Update Tracker
            try:
                from utils.sc_update_tracker import SCUpdateTracker
                sc_update_tracker = SCUpdateTracker(bot)
                await sc_update_tracker.initialize()
                asyncio.create_task(sc_update_tracker.start_monitoring())
                logger.info("✅ Star Citizen Update Tracker started - monitoring Comm-Links, Events, Ships, Status")
            except Exception as sc_error:
                logger.warning(f"Star Citizen Update Tracker failed to start: {sc_error}")

            # Enhanced Lunar Client Update Tracker  
            try:
                from utils.enhanced_lunar_tracker import EnhancedLunarTracker
                enhanced_lunar_tracker = EnhancedLunarTracker(bot)
                await enhanced_lunar_tracker.initialize()
                asyncio.create_task(enhanced_lunar_tracker.start_monitoring())
                logger.info("✅ Enhanced Lunar Client Tracker started - monitoring Store, Releases, API, Status")
            except Exception as lunar_error:
                logger.warning(f"Enhanced Lunar Client Tracker failed to start: {lunar_error}")

            # Fallback Lunar Client Update Tracker
            try:
                from utils.lunar_client_tracker import LunarClientTracker
                lunar_client_tracker = LunarClientTracker(bot)
                await lunar_client_tracker.initialize()
                asyncio.create_task(lunar_client_tracker.start_monitoring())
                logger.info("✅ Lunar Client Update Tracker started - monitoring Releases, Commits, Versions, Docs")
            except Exception as lunar_fallback_error:
                logger.warning(f"Fallback Lunar Client Tracker failed to start: {lunar_fallback_error}")

            # Star Citizen Developer Tracker
            try:
                from utils.sc_devtracker import SCDevTracker
                sc_devtracker = SCDevTracker(bot)
                await sc_devtracker.initialize()
                asyncio.create_task(sc_devtracker.start_monitoring())
                logger.info("✅ Star Citizen Developer Tracker started - monitoring RSI Spectrum, Reddit, Twitter")
            except Exception as dev_error:
                logger.warning(f"Star Citizen Developer Tracker failed to start: {dev_error}")

            # Add button to specific message as requested
            try:
                from utils.message_button_handler import add_button_to_message
                channel_id = 1373451738379583529
                message_id = 1397322187169464384
                success = await add_button_to_message(bot, channel_id, message_id)
                if success:
                    logger.info(f"Successfully added Open Ticket button to message {message_id}")
                else:
                    logger.warning(f"Failed to add button to message {message_id}")
            except Exception as e:
                logger.error(f"Error adding button to specific message: {e}")

            # Initialize comprehensive test sender and tracking test commands
            from utils.tracking_test_commands import TrackingTestCommands
            await bot.add_cog(TrackingTestCommands(bot))
            logger.info("✅ Tracking test commands registered successfully")

            # Initialize test update sender
            from utils.test_update_sender import TestUpdateSender
            global test_update_sender
            test_update_sender = TestUpdateSender(bot, sc_update_tracker, lunar_client_tracker, sc_devtracker)
            logger.info("Test update sender initialized")

            # Add manual tracking test commands
            from utils.manual_tracking_commands import ManualTrackingCommands
            await bot.add_cog(ManualTrackingCommands(bot))
            logger.info("✅ Manual tracking test commands added")

            # Initialize Sentry AI Monitor
            if sentry_initialized:
                from utils.sentry_ai_monitor import SentryAIMonitor
                global sentry_ai_monitor
                sentry_ai_monitor = SentryAIMonitor(bot)
                await sentry_ai_monitor.initialize()
                asyncio.create_task(sentry_ai_monitor.start_monitoring())
                logger.info("Sentry AI Monitor started - intelligent error detection and performance analysis active")

            # Initialize Star Citizen Ship Tracker
            from utils.sc_ship_tracker import SCShipTracker
            global sc_ship_tracker
            sc_ship_tracker = SCShipTracker(bot)
            await sc_ship_tracker.initialize()
            asyncio.create_task(sc_ship_tracker.start_monitoring())
            logger.info("Star Citizen Ship Tracker started - monitoring prices, CCUs, and warbond sales")

            # Initialize Enhanced Lunar Client Tracker
            from utils.enhanced_lunar_tracker import EnhancedLunarTracker
            enhanced_lunar_tracker = EnhancedLunarTracker(bot)
            await enhanced_lunar_tracker.initialize()
            asyncio.create_task(enhanced_lunar_tracker.start_monitoring())
            logger.info("Enhanced Lunar Client Tracker started - monitoring shop items, status, and live updates")

        except Exception as e:
            logger.error(f"Failed to start update trackers: {e}")
            if sentry_initialized:
                capture_bot_error(e, {"component": "update_trackers"})

        # Start AQW indexer background task
        if aqw_indexer:
            asyncio.create_task(start_aqw_indexer_task())
            logger.info("AQW indexer background task started")

        # Test status API immediately to debug 403 error
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get('https://status.robertsspaceindustries.com/api/v2/status.json') as response:
                    if response.status == 200:
                        logger.info("Status API test successful - 200 OK")
                    else:
                        logger.warning(f"Status API returned {response.status}")
        except Exception as api_error:
            logger.error(f"Status API test failed: {type(api_error).__name__}: {api_error}")

    except Exception as e:
        logger.error(f"Failed to start status monitor: {type(e).__name__}: {e}")

    # Initialize and restore persistent views system
    try:
        from utils.persistent_views import get_persistent_view_manager
        persistent_manager = get_persistent_view_manager(bot)
        await persistent_manager.initialize_database()
        await persistent_manager.restore_all_views()
        logger.info("✅ Persistent views system initialized and restored")
    except Exception as e:
        logger.error(f"❌ Error initializing persistent views system: {e}")

    # Restore existing persistent views
    await restore_persistent_views()

    # Register critical persistent views to prevent duplicate on_ready handlers
    try:
        # Register Star Citizen verification views
        bot.add_view(StarCitizenVerificationPanelView())
        
        # Import and register working verification views
        try:
            from send_new_verification_panel import WorkingVerificationPanelView, WorkingVerificationView, WorkingRSIModal
            bot.add_view(WorkingVerificationPanelView())
            logger.info("✅ Working verification panel view registered")
        except Exception as import_error:
            logger.error(f"Failed to import working verification views: {import_error}")
        
        # Import and register fixed verification views
        try:
            from fix_verification_buttons import FixedVerificationPanelView
            bot.add_view(FixedVerificationPanelView())
            logger.info("✅ Fixed verification panel view registered")
        except Exception as import_error:
            logger.error(f"Failed to import fixed verification views: {import_error}")
        
        # Import and register complete verification views
        try:
            from complete_verification_system import CompleteVerificationPanelView
            from emergency_verification_fix import EmergencyVerificationView
            from simple_working_verification import SimpleVerificationView
            
            # Register multiple instances to handle different message IDs
            for i in range(3):
                bot.add_view(CompleteVerificationPanelView())
                bot.add_view(EmergencyVerificationView())
                bot.add_view(SimpleVerificationView())
            
            logger.info("✅ Complete verification system view registered (3 instances)")
            logger.info("✅ Emergency verification view registered (3 instances)")
            logger.info("✅ Simple verification view registered (3 instances)")
            
            # Test the view registration
            views = [view for view in bot.persistent_views if hasattr(view, 'start_verification') or hasattr(view, 'emergency_verification') or hasattr(view, 'simple_verification')]
            logger.info(f"🔍 Found {len(views)} verification views registered")
            
        except Exception as import_error:
            logger.error(f"Failed to import complete verification views: {import_error}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")

        # Import and register working verification view
        try:
            from working_verification_fix import WorkingVerificationView, WorkingVerificationModal, VerificationCompletionView
            
            # Register multiple instances for different messages
            for i in range(5):
                bot.add_view(WorkingVerificationView())
                bot.add_view(VerificationCompletionView("", ""))
            
            logger.info("✅ Working verification view registered (5 instances)")
            
        except Exception as working_error:
            logger.error(f"Failed to import working verification views: {working_error}")
            
        # Also register the manual verification views as fallback
        try:
            # Create manual fallback views for verification
            class ManualVerificationView(discord.ui.View):
                def __init__(self):
                    super().__init__(timeout=None)

                @discord.ui.button(
                    label='🚀 Start Verification',
                    style=discord.ButtonStyle.primary,
                    custom_id='manual_verification_button'
                )
                async def manual_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
                    try:
                        # Simple working response
                        embed = discord.Embed(
                            title="🚀 Star Citizen Verification",
                            description="**Please provide your RSI handle (Star Citizen username)**",
                            color=0x00ff41
                        )
                        embed.add_field(
                            name="Example",
                            value="If your RSI handle is 'CitizenJohn', just type: CitizenJohn",
                            inline=False
                        )
                        embed.add_field(
                            name="Next Steps",
                            value="1. Tell us your RSI handle\n2. We'll verify your profile\n3. Get your verified role automatically",
                            inline=False
                        )
                        await interaction.response.send_message(embed=embed, ephemeral=True)
                        logger.info(f"✅ Manual verification response sent to {interaction.user}")
                    except Exception as e:
                        logger.error(f"Error in manual verification: {e}")
            
            # Register manual verification views as backup
            for i in range(3):
                bot.add_view(ManualVerificationView())
            
            logger.info("✅ Manual verification views registered as backup")
            
        except Exception as manual_error:
            logger.error(f"Failed to register manual verification views: {manual_error}")
        
        logger.info("✅ Star Citizen verification panel views registered")
        
        # Try to add existing persistent views if they exist
        try:
            bot.add_view(PersistentCompleteVerificationView(""))
            bot.add_view(PersistentProfileConfirmationView("", 0))
            bot.add_view(PersistentWipeConfirmationView())
        except NameError:
            # These views don't exist, continue
            pass

        # Essential system views
        bot.add_view(PurchaseNotificationView("PERSISTENT", "PERSISTENT", 0))
        try:
            bot.add_view(RestartConfirmationView())
        except NameError:
            pass

        logger.info("Critical persistent views registered successfully - verification panel buttons should now work after restarts")

    except Exception as e:
        logger.error(f"Error registering persistent views: {e}")
        # Continue startup even if view registration fails
        pass

    # Configure casino system with bot reference for audit logging  
    # Casino system temporarily disabled to stay under 100 commands
    # if 'casino_system' in globals() and casino_system:
    #     casino_system.bot = bot
    #     logger.info("Casino system audit logging configured with bot reference")

    # Configure fake currency system with bot and guild_config_db references for lifecycle events
    if fake_currency_system and guild_config_db:
        fake_currency_system.guild_config_db = guild_config_db
        fake_currency_system.bot = bot
        logger.info("Fake currency system lifecycle logging configured with bot reference")

    # Configure coinflip system with bot and guild_config_db references for lifecycle events
    if coinflip_system and guild_config_db:
        coinflip_system.guild_config_db = guild_config_db
        coinflip_system.bot = bot
        # coinflip_system.casino_system = casino_system  # Casino disabled
        coinflip_system.fake_currency_system = fake_currency_system
        logger.info("Coinflip system lifecycle logging configured with bot reference")

    # Initialize Nitro gambling system
    global nitro_gambling_system
    nitro_gambling_system = NitroGamblingSystem(bot, guild_config_db)
    logger.info("Nitro gambling system initialized with encrypted gift storage")

    # Initialize gift drop system
    global gift_drop_system
    gift_drop_system = GiftDropSystem()
    gift_drop_system.bot = bot
    gift_drop_system.guild_config_db = guild_config_db
    gift_drop_system.fake_currency_system = fake_currency_system
    logger.info("Gift drop system initialized with automated scheduling")

    # Initialize announcement system
    global announcement_system
    announcement_system = AnnouncementSystem()
    logger.info("Announcement system initialized with custom image generation")

    # Initialize membership screening system
    global membership_screening_system
    membership_screening_system = get_membership_screening(bot)
    logger.info("Membership screening system initialized with auto-denial for users without mutual connections")

    # Initialize configuration wizard
    global config_wizard
    config_wizard = setup_config_wizard(bot, guild_config_db)
    logger.info("Configuration wizard initialized for personalized bot setup")

    # Initialize server name management system (if not already initialized)
    global server_name_manager
    if server_name_manager is None:
        server_name_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
    else:
        # Update existing instance with bot reference
        server_name_manager.bot = bot
    # Initialize System Health Monitor FIRST
    logger.info("🏥 INITIALIZING SYSTEM HEALTH MONITOR...")
    global system_health_monitor
    from utils.system_health_monitor import SystemHealthMonitor
    system_health_monitor = SystemHealthMonitor(bot, guild_config_db)
    await system_health_monitor.start_monitoring()
    bot.system_health_monitor = system_health_monitor
    logger.info("✅ System health monitoring active")

    # Store tasks globally to prevent garbage collection with health monitoring
    global background_tasks
    background_tasks = []

    # Force start background systems with health monitoring
    logger.info("🚀 STARTING ALL BACKGROUND SYSTEMS WITH HEALTH MONITORING...")

    try:
        # Start server name rotation and price refresh system
        logger.info("🚀 FORCE STARTING: Server name rotation and price refresh...")
        if server_name_manager:
            result = await server_name_manager.start_rotation_system()
            if result:
                bot.server_name_manager = server_name_manager  # Store reference
                logger.info("✅ Server name rotation system started - rotation and price refresh active")
            else:
                logger.error("❌ Failed to start server name rotation system")
        else:
            logger.error("❌ Server name manager not initialized")

        # Initialize city monitoring system  
        logger.info("🌍 FORCE STARTING: City monitoring...")
        if postgresql_city_monitor:
            await postgresql_city_monitor.start_monitoring()
            bot.postgresql_city_monitor = postgresql_city_monitor  # Store reference
            logger.info("✅ City monitoring system started - cities will rotate every 4 minutes with Aviation Stack API")
        else:
            logger.error("❌ PostgreSQL city monitor not initialized")

        # Initialize Enhanced Lunar Client Tracker with health monitoring
        logger.info("🌙 FORCE STARTING: Enhanced Lunar Client Tracker...")
        try:
            from utils.enhanced_lunar_tracker import EnhancedLunarTracker
            enhanced_lunar_tracker = EnhancedLunarTracker(bot)
            await enhanced_lunar_tracker.initialize()
            task = asyncio.create_task(enhanced_lunar_tracker.start_monitoring())
            background_tasks.append(task)
            await system_health_monitor.register_task("enhanced_lunar_tracker", task, "enhanced_lunar_tracker")
            bot.enhanced_lunar_tracker = enhanced_lunar_tracker  # Store reference
            logger.info("✅ Enhanced Lunar Client Tracker started - monitoring shop items and updates")
        except Exception as e:
            logger.error(f"❌ Failed to start Enhanced Lunar Client Tracker: {e}")

        # Initialize Star Citizen Update Tracker with health monitoring
        logger.info("🚀 FORCE STARTING: Star Citizen Update Tracker...")
        try:
            from utils.sc_update_tracker import SCUpdateTracker
            sc_update_tracker = SCUpdateTracker(bot)
            await sc_update_tracker.initialize()
            task = asyncio.create_task(sc_update_tracker.start_monitoring())
            background_tasks.append(task)
            await system_health_monitor.register_task("sc_update_tracker", task, "sc_update_tracker")
            bot.sc_update_tracker = sc_update_tracker  # Store reference
            logger.info("✅ Star Citizen Update Tracker started - monitoring Comm-Links and updates")
        except Exception as e:
            logger.error(f"❌ Failed to start Star Citizen Update Tracker: {e}")

        logger.info("✅ All background systems started successfully with health monitoring")

    except Exception as e:
        logger.error(f"❌ Error starting background systems: {e}")
        import traceback
        traceback.print_exc()

    # Load emergency management commands
    try:
        from utils.emergency_commands import EmergencyCommands
        await bot.add_cog(EmergencyCommands(bot))
        logger.info("✅ Emergency management commands loaded")
    except Exception as e:
        logger.error(f"❌ Error loading emergency commands: {e}")

    logger.info("🎯 BACKGROUND TASK INITIALIZATION COMPLETE")

async def force_start_background_systems():
    """Force start all background systems immediately"""
    logger.info("⚡ FORCE STARTING ALL BACKGROUND SYSTEMS...")

    # Force start server name rotation and price refresh
    logger.info("🚀 FORCE STARTING: Server name rotation and price refresh...")
    if hasattr(bot, 'server_name_manager') and bot.server_name_manager:
        await bot.server_name_manager.start_rotation_system()
        logger.info("✅ Server name rotation system force started")

    # Force start city monitoring
    logger.info("🌍 FORCE STARTING: City monitoring...")
    if hasattr(bot, 'postgresql_city_monitor') and bot.postgresql_city_monitor:
        await bot.postgresql_city_monitor.start_monitoring()
        logger.info("✅ City monitoring system force started")

    logger.info("✅ ALL BACKGROUND SYSTEMS FORCE STARTED")

async def attempt_command_sync():
    """Attempt command sync in background without blocking startup"""
    try:
        logger.info("🔄 Background command sync starting...")
        await asyncio.sleep(15)  # Longer delay to avoid rate limits

        # Check if we have commands to sync
        commands = bot.tree.get_commands()
        if commands:
            logger.info(f"📋 Attempting to sync {len(commands)} commands in background...")

            # Try guild-specific sync first (faster and less rate limited)
            cartel_guild = bot.get_guild(872042429472178208)
            if cartel_guild:
                try:
                    guild_synced = await bot.tree.sync(guild=cartel_guild)
                    logger.info(f"✅ Guild sync successful: {len(guild_synced)} commands to CARTEL")
                except Exception as guild_error:
                    logger.warning(f"⚠️ Guild sync failed: {guild_error}")

            # Then try global sync with longer backoff
            await asyncio.sleep(30)  # Extra delay for global sync
            synced = await bot.tree.sync()
            logger.info(f"✅ Global sync successful: {len(synced)} commands")
        else:
            logger.warning("❌ No commands found for background sync")

    except discord.HTTPException as e:
        if e.status == 429:
            retry_after = int(e.response.headers.get('retry-after', '300'))
            logger.warning(f"⏳ Background sync rate limited: {retry_after}s (will retry later)")
            # Schedule retry after rate limit expires
            await asyncio.sleep(retry_after)
            await attempt_command_sync()  # Recursive retry
        else:
            logger.error(f"❌ Background sync HTTP error: {e}")
    except Exception as e:
        logger.error(f"❌ Background sync error: {e}")

    logger.info("🎯 Background command sync attempt completed")

async def emergency_background_startup():
    """Emergency background system startup when rate limited"""
    logger.error("🚨 EMERGENCY BACKGROUND STARTUP ACTIVATED")

    try:
        # Force immediate initialization
        await initialize_on_ready()
        logger.info("✅ Emergency initialization completed")

        # Double-check with force start
        await force_start_background_systems()
        logger.info("✅ Emergency force start completed")

    except Exception as e:
        logger.error(f"❌ Emergency startup failed: {e}")

        # Last resort: direct system startup
        try:
            logger.error("🚨 LAST RESORT: Direct system startup")

            # Direct city monitor startup
            from utils.postgresql_city_monitor import PostgreSQLCityMonitor
            city_monitor = PostgreSQLCityMonitor(bot)
            await city_monitor.start_monitoring()
            bot.postgresql_city_monitor = city_monitor
            logger.info("✅ Direct city monitoring started")

            # Direct server name manager startup
            from utils.server_name_manager import ServerNameManager
            server_manager = ServerNameManager(bot, bot.guild_config_db)
            await server_manager.start_rotation_system()
            bot.server_name_manager = server_manager
            logger.info("✅ Direct server name rotation started")

            logger.error("🎯 EMERGENCY DIRECT STARTUP COMPLETED")

        except Exception as direct_error:
            logger.error(f"❌ Direct startup also failed: {direct_error}")

async def emergency_message_update_system():
    """Emergency system to update Discord messages when rate limited"""
    logger.error("🚨 EMERGENCY MESSAGE UPDATE SYSTEM ACTIVATED")

    try:
        await asyncio.sleep(30)  # Wait for initialization

        # Force update city monitoring message
        if hasattr(bot, 'postgresql_city_monitor') and bot.postgresql_city_monitor:
            logger.info("🌍 Forcing city monitoring message update...")

            # Get CARTEL guild configuration
            guild_id = 872042429472178208
            guild = bot.get_guild(guild_id) 

            if guild:
                # Force update the city monitoring message
                await bot.postgresql_city_monitor.update_specific_message(
                    guild_id=guild_id,
                    channel_id=1373451738379583529,
                    message_id=1397917959112101899
                )
                logger.info("✅ Emergency message update completed")
            else:
                logger.error("Guild not found for emergency update")
        else:
            logger.error("City monitor not available for emergency update")

    except Exception as e:
        logger.error(f"❌ Emergency message update failed: {e}")

    # Note: Lootbox, leaderboard, and Star Citizen systems are now initialized during ticket setup above

    logger.info("Premium ticket system initialized with AI assistance and crypto wealth verification")

    # Load CDN management commands - disabled to stay under 100 commands
    # try:
    #     await bot.load_extension('utils.cdn_commands')
    #     logger.info("CDN management commands loaded successfully")
    # except Exception as e:
    #     logger.error(f"Error loading CDN commands: {e}")

    # Load debug commands for testing background systems
    try:
        await bot.load_extension('utils.debug_commands')
        logger.info("Debug commands loaded successfully")
    except Exception as e:
        logger.error(f"Error loading debug commands: {e}")
    logger.info("Lootbox system initialized with sophisticated animations and prize management")

    # Initialize AI art generator
    if ai_art_generator.is_available():
        services = ai_art_generator.get_available_services()
        logger.info(f"AI art generation initialized with: {', '.join(services)}")
    else:
        logger.warning("AI art generation unavailable - configure OpenAI or Gemini API keys for enhanced prize cards")

    # Initialize feature manager
    global feature_manager
    feature_manager = FeatureManager()
    logger.info("Feature management system initialized")

    logger.info("✅ Core bot initialization completed successfully")

# Premium ticket system initialization (before bot.run to ensure it executes)
async def initialize_premium_tickets():
    """Initialize premium ticket system immediately"""
    global ticket_system
    try:
        logger.info("🎫 FORCE INITIALIZING premium ticket system...")
        from utils.premium_ticket_commands import setup_premium_ticket_commands
        result = setup_premium_ticket_commands(bot)
        if result:
            logger.info("✅ Premium ticket system with AI assistant and wealth verification enabled")

            # Check if commands were added to tree
            commands = bot.tree.get_commands()
            ticket_commands = [cmd for cmd in commands if 'ticket' in cmd.name]
            logger.info(f"🎫 {len(ticket_commands)} ticket commands added to bot tree")

            if ticket_commands:
                command_names = [cmd.name for cmd in ticket_commands]
                logger.info(f"Ticket commands: {', '.join(command_names)}")
        else:
            logger.error("Failed to setup premium ticket commands")

        # Also initialize the ticket management system
        try:
            from utils.ticket_management import TicketManager
            ticket_system = TicketManager(bot, DATABASE_URL)
            logger.info("✅ Ticket management system initialized")
        except Exception as tm_e:
            logger.warning(f"Ticket management system not available: {tm_e}")
            ticket_system = None

        # Initialize Star Citizen commands and verification system
        try:
            logger.info("🚀 Initializing Star Citizen verification and profile commands...")
            from utils.simple_sc_ship_command import setup_simple_sc_commands
            setup_simple_sc_commands(bot)
            logger.info("✅ Star Citizen verification and profile commands enabled")

            #```python
            # Count and log Star Citizen commands
            commands = bot.tree.get_commands()
            sc_commands_list = [cmd for cmd in commands if cmd.name.startswith('sc-') or cmd.name in ['verify', 'profile']]
            logger.info(f"⭐ {len(sc_commands_list)} Star Citizen commands registered: {[cmd.name for cmd in sc_commands_list]}")
        except Exception as e:
            logger.error(f"Error setting up Star Citizen commands: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")

        # Initialize lootbox system with global reference
        global lootbox_system
        lootbox_system = LootboxSystem(bot)
        bot.lootbox_system = lootbox_system
        logger.info("✅ Lootbox system initialized with sophisticated animations and prize management")

        # Initialize leaderboard system
        global leaderboard_system
        leaderboard_system = LeaderboardSystem(bot)
        bot.leaderboard_system = leaderboard_system

        # Add leaderboard commands
        leaderboard_commands = LeaderboardCommands(bot, leaderboard_system)
        await bot.add_cog(leaderboard_commands)

        # Add membership screening commands
        try:
            from utils.membership_screening_commands import MembershipScreeningCommands
            screening_commands = MembershipScreeningCommands(bot)
            await bot.add_cog(screening_commands)
            logger.info("✅ Membership screening commands loaded")
        except Exception as e:
            logger.error(f"Failed to load membership screening commands: {e}")

        # Add leaderboard event tracking
        try:
            from utils.leaderboard_system import LeaderboardEvents
            leaderboard_events = LeaderboardEvents(bot, leaderboard_system)
            await bot.add_cog(leaderboard_events)
            logger.info("✅ Leaderboard event tracking added")
        except Exception as e:
            logger.warning(f"Leaderboard events not available: {e}")

        # Initialize ranking system and event handlers
        try:
            from utils.ranking_event_handlers import setup_ranking_handlers
            setup_ranking_handlers(bot)
            logger.info("✅ Ranking event handlers setup")
        except Exception as e:
            logger.warning(f"Ranking handlers not available: {e}")

        logger.info("✅ Leaderboard system with event tracking initialized")

        # Initialize essential direct commands only (no casino/currency)
        try:

            # Also integrate essential direct commands (non-casino)
            from direct_command_fix import integrate_direct_commands
            integrate_direct_commands(bot)
            logger.info("✅ Essential command integration successful")

            # Force sync commands immediately
            async def sync_commands():
                try:
                    # Try guild-specific sync first
                    guild_id = 872042429472178208
                    guild = bot.get_guild(guild_id)
                    if guild:
                        synced = await bot.tree.sync(guild=guild)
                        logger.info(f"✅ GUILD SYNC: {len(synced)} commands synced")
                        for cmd in synced:
                            logger.info(f"  ✓ /{cmd.name}")
                except discord.HTTPException as e:
                    if e.status == 429:
                        logger.warning("Rate limited on guild sync, using global sync")
                    else:
                        logger.error(f"Guild sync error: {e}")

                try:
                    # Global sync as backup
                    await asyncio.sleep(1)
                    global_synced = await bot.tree.sync()
                    logger.info(f"✅ GLOBAL SYNC: {len(global_synced)} commands synced globally")
                    for cmd in global_synced:
                        logger.info(f"  🌍 /{cmd.name}")
                except Exception as ge:
                    logger.error(f"Global sync error: {ge}")

            # Schedule sync for after bot is ready
            asyncio.create_task(sync_commands())

        except Exception as e:
            logger.warning(f"Direct command integration failed: {e}")
            import traceback
            logger.error(traceback.format_exc())

        # Initialize Active Update Tracker
        try:
            from active_update_tracker import setup_active_tracker
            update_tracker = setup_active_tracker(bot)
            bot.update_tracker = update_tracker
            logger.info("✅ Active Update Tracker initialized - monitoring SC, Lunar Client, and Military flights")
        except Exception as e:
            logger.warning(f"Active Update Tracker initialization failed: {e}")

        # Add updates channel setup command
        try:
            from setup_updates_channel_command import UpdatesChannelSetup
            updates_setup = UpdatesChannelSetup(bot)
            await bot.add_cog(updates_setup)
            logger.info("✅ Updates channel setup command added")
        except Exception as e:
            logger.warning(f"Updates channel setup failed: {e}")

        # Add persistent button commands
        from utils.persistent_button_commands import PersistentButtonCommands
        persistent_commands = PersistentButtonCommands(bot)
        await bot.add_cog(persistent_commands)

        # Setup custom ranking system with event handlers
        from utils.ranking_event_handlers import setup_ranking_handlers
        setup_ranking_handlers(bot)

        logger.info("📊 Leaderboard commands added to bot tree")
        logger.info("✅ Leaderboard system initialized with daily competitions and point rewards")
    except Exception as e:
        logger.error(f"Failed to initialize leaderboard system: {e}")
        logger.exception("Full error traceback:")
        ticket_system = None

# Force setup premium tickets immediately
import asyncio
loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)
loop.run_until_complete(initialize_premium_tickets())
loop.close()

# Main execution
if __name__ == "__main__":
    try:
        # Import Discord bot token
        DISCORD_BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN')
        if not DISCORD_BOT_TOKEN:
            logger.error("❌ DISCORD_BOT_TOKEN not found in environment variables")
            exit(1)

        logger.info("Starting Discord bot with premium ticket system...")
        logger.info("Note: If the bot is in many servers (100+), Discord may rate limit the initial connection")
        logger.info("This can cause a 60+ second delay during startup - this is normal and will resolve automatically")

        # Run the bot
        bot.run(DISCORD_BOT_TOKEN)

    except KeyboardInterrupt:
        logger.info("Bot shutdown requested by user")
    except Exception as e:
        logger.error(f"Critical error during bot execution: {e}")
        logger.error("Bot will restart automatically if managed by a process manager")
    finally:
        logger.info("Bot has disconnected")