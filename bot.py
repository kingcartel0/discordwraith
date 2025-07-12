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
from typing import Optional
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
from utils.casino_system import casino_system
from utils.casino_views import CasinoMainView
from utils.crypto_gifting import crypto_gifting_system
from utils.house_wallet import house_wallet_system
from utils.house_wallet_views import HouseWalletView, WalletLookupModal, show_all_wallets
from utils.crypto_gifting_views import GiftModal, NotificationPreferencesView
from utils.advanced_casino_views import GlobalLeaderboardView, CasinoModeView, NotificationPreferencesView as CasinoNotificationView, LifecycleLogView
from utils.crypto_gift_drops import crypto_gift_drop_system
from utils.crypto_gift_drop_views import GiftDropCreateModal, GiftDropClaimView, GiftDropManagementView
from utils.fake_currency_system import fake_currency_system
from utils.fake_currency_views import FakeWalletView, FakeLeaderboardView, FakeNotificationPreferencesView
from utils.fake_casino_views import FakeCasinoMainView
from utils.monetization import PurchaseNotificationView
from utils.coinflip_system import CoinflipSystem
from utils.coinflip_views import CoinflipChallengeView, CoinflipChoiceView, CoinflipStatsView, CoinflipVersusView
from utils.crypto_wallet_system import CryptoWalletSystem
from utils.crypto_wallet_views import WalletDashboardView, PrivateKeyAccessView, WalletTransactionView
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
from utils.minecraft_realm_system import MinecraftRealmSystem
from utils.minecraft_realm_views import (
    RealmInviteView, RealmAdminView, RealmConfigModal, 
    PersistentRealmView, MinecraftUsernameModal, RealmApprovalView
)
from utils.telegram_username_monitor import TelegramUsernameMonitor
from utils.telegram_monitor_views import (
    TelegramMonitorView, TelegramMonitorConfigView, 
    PersistentTelegramMonitorView
)
from utils.announcement_system import AnnouncementSystem
from utils.announcement_views import AnnouncementModal, AnnouncementManagementView
from utils.server_name_manager import ServerNameManager
from utils.server_name_views import ServerNameManagementView, SingleNameChangeModal
import signal
import atexit
import time
import psycopg2
from psycopg2 import extras
from datetime import datetime, timezone



# Load environment variables
load_dotenv()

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
intents.members = True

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
        if is_bot_manager(interaction.user.id):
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

# Initialize components with error handling
config = None
verifier = None
db = None
guild_config_db = None
status_monitor = None
bot_api = None
aqw_indexer = None
crypto_wallet_system = None
gift_drop_system = None
feature_manager = None
lunar_client_monitor = None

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

try:
    crypto_wallet_system = CryptoWalletSystem()
    logger.info("Cryptocurrency wallet system initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize cryptocurrency wallet system: {e}")

try:
    casino_system.init_database()
    # Integrate house wallet system with casino for real cryptocurrency transactions
    casino_system.house_wallet = house_wallet_system
    # Set up audit logging references - will be configured after bot initialization
    casino_system.bot = None  # Will be set to bot instance later
    casino_system.guild_config_db = guild_config_db
    logger.info("Casino system database initialized successfully")
    logger.info("House wallet system integrated with casino for real cryptocurrency transactions")
except Exception as e:
    logger.error(f"Failed to initialize casino system database: {e}")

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

async def send_lifecycle_notification(event_type: str, initiator_name: str | None = None):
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
            
            embed.set_footer(
                text=f"Bot ID: {bot.user.id} • Version: Production",
                icon_url=bot.user.avatar.url if bot.user and bot.user.avatar else None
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
            
            embed.set_footer(
                text=f"Bot ID: {bot.user.id} • Graceful shutdown",
                icon_url=bot.user.avatar.url if bot.user and bot.user.avatar else None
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
            
            embed.set_footer(
                text="Bot will be back online shortly",
                icon_url=bot.user.avatar.url if bot.user and bot.user.avatar else None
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

async def send_shutdown_notification(initiator_name: str = None):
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

async def graceful_shutdown(initiator_name: str = None):
    """Handle graceful shutdown with notification"""
    try:
        await send_shutdown_notification(initiator_name)
        
        # Stop status monitoring and close sessions
        global status_monitor
        if status_monitor:
            await status_monitor.stop_monitoring()
        
        # Close any test sessions from botstatus command
        if hasattr(bot, '_test_session') and bot._test_session and not bot._test_session.closed:
            await bot._test_session.close()
        
        await asyncio.sleep(1)  # Give time for message to send
        await bot.close()
    except Exception as e:
        logger.error(f"Error during graceful shutdown: {e}")
    finally:
        os._exit(0)

def normalize_rsi_url(url: str) -> str | None:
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
        cleaned_count = db.cleanup_expired_codes()
        if cleaned_count > 0:
            logger.info(f"Background cleanup: Removed {cleaned_count} expired verification codes")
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
            GlobalLeaderboardView(bot, 0),
            CasinoModeView(bot, 0, 0),
            NotificationPreferencesView(0),
            LifecycleLogView(0),
            
            # House wallet views  
            HouseWalletView(bot, 0),
            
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

@bot.event
async def on_ready():
    """Event triggered when bot is ready"""
    global status_monitor
    
    logger.info(f'{bot.user} has connected to Discord!')
    logger.info(f'Bot is in {len(bot.guilds)} guilds')
    
    # Handle potential rate limiting gracefully
    if bot.is_ws_ratelimited():
        logger.warning("Gateway connection is rate limited - startup may be delayed")
        logger.info("This is normal for bots in many servers and will resolve automatically")
    
    # Load guild configurations
    await load_guild_configurations()
    
    # Set bot status to DND (red) after configurations are loaded
    try:
        await bot.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="discord.gg/cartel"
            )
        )
        logger.info("Bot status set to DND (red) with watching activity: Star Citizen Status")
    except Exception as e:
        logger.error(f"Failed to set bot status: {e}")
    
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
        logger.error(f"Error registering purchase notification view: {e}")
    
    # Set up command interception for feature toggles
    bot.tree.interaction_check = global_command_check
    bot.tree.on_error = on_app_command_error
    logger.info("Feature toggle command interception system activated")
    
    # Wait for potential rate limits to resolve before syncing commands
    if bot.is_ws_ratelimited():
        logger.info("Waiting for rate limit to resolve before syncing commands...")
        # Don't block startup, defer command sync
        asyncio.create_task(delayed_command_sync())
    else:
        # Proceed with immediate sync
        await sync_slash_commands()

async def delayed_command_sync():
    """Sync commands after rate limit resolves"""
    # Wait for rate limit to clear
    while bot.is_ws_ratelimited():
        await asyncio.sleep(5)
    
    logger.info("Rate limit resolved, syncing commands...")
    await sync_slash_commands()

async def sync_slash_commands():
    """Sync slash commands with error handling"""
    try:
        logger.info("Starting force sync of all slash commands...")
        
        # Get all registered commands for debugging
        commands = bot.tree.get_commands()
        logger.info(f"Found {len(commands)} commands registered in tree")
        
        # Force sync globally with cache clear
        synced_commands = await bot.tree.sync()
        logger.info(f"Successfully synced {len(synced_commands)} slash commands globally")
        
        # Log synced commands
        for cmd in synced_commands:
            cmd_name = cmd.get('name', 'Unknown') if isinstance(cmd, dict) else getattr(cmd, 'name', 'Unknown')
            logger.info(f"Synced: /{cmd_name}")
        
    except Exception as e:
        logger.error(f"Failed to force sync slash commands: {e}")
        # Retry after delay
        logger.info("Will retry command sync in 30 seconds...")
        await asyncio.sleep(30)
        await sync_slash_commands()
    
    # Start background cleanup task
    cleanup_expired_codes.start()
    
    # Bot API integration ready for web dashboard
    logger.info("Bot API initialized for web dashboard integration")
    
    # Initialize and start status monitor with debugging
    try:
        global status_monitor, bot_api
        status_monitor = SCStatusMonitor(bot, guild_config_db)
        
        # Initialize Bot API for web dashboard integration
        bot_api = BotAPI(bot, guild_config_db, status_monitor)
        
        asyncio.create_task(status_monitor.start_monitoring())
        logger.info("Star Citizen status monitoring started")
        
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
    
    # Restore persistent views
    await restore_persistent_views()
    
    # Register critical persistent views to prevent duplicate on_ready handlers
    try:
        # Core verification views - these are the critical ones for the user's issue
        bot.add_view(PersistentVerificationPanelView())
        bot.add_view(PersistentVerificationView())
        bot.add_view(PersistentCompleteVerificationView(""))
        bot.add_view(PersistentProfileConfirmationView("", 0))
        bot.add_view(PersistentWipeConfirmationView())
        
        # Essential system views
        bot.add_view(PurchaseNotificationView("PERSISTENT", "PERSISTENT", 0))
        bot.add_view(RestartConfirmationView())
        
        logger.info("Critical persistent views registered successfully - verification panel buttons should now work after restarts")
        
    except Exception as e:
        logger.error(f"Error registering persistent views: {e}")
        # Continue startup even if view registration fails
        pass
    
    # Configure casino system with bot reference for audit logging
    if casino_system:
        casino_system.bot = bot
        logger.info("Casino system audit logging configured with bot reference")
    
    # Configure fake currency system with bot and guild_config_db references for lifecycle events
    if fake_currency_system and guild_config_db:
        fake_currency_system.guild_config_db = guild_config_db
        fake_currency_system.bot = bot
        logger.info("Fake currency system lifecycle logging configured with bot reference")
    
    # Configure coinflip system with bot and guild_config_db references for lifecycle events
    if coinflip_system and guild_config_db:
        coinflip_system.guild_config_db = guild_config_db
        coinflip_system.bot = bot
        coinflip_system.casino_system = casino_system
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
    
    # Initialize server name management system (if not already initialized)
    global server_name_manager
    if server_name_manager is None:
        server_name_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
    else:
        # Update existing instance with bot reference
        server_name_manager.bot = bot
    await server_name_manager.start_rotation_system()
    logger.info("Server name rotation system initialized and started")
    
    # Initialize feature manager
    global feature_manager
    feature_manager = FeatureManager()
    logger.info("Feature management system initialized")
    
    # Start automated gift drop background task
    bot.loop.create_task(gift_drop_system.start_automated_drops())
    
    # Initialize enhanced social media profile lookup systems
    global twitch_info_system, kick_info_system
    twitch_info_system = TwitchInfoSystem()
    kick_info_system = KickInfoSystem()
    logger.info("Enhanced social media profile lookup systems initialized with API integration")
    
    # Initialize Lunar Client monitor
    global lunar_client_monitor
    try:
        lunar_client_monitor = LunarClientMonitor(bot)
        await lunar_client_monitor.start_monitoring()
        logger.info("Lunar Client monitoring system initialized and started")
    except Exception as e:
        logger.error(f"Failed to initialize Lunar Client monitor: {e}")
    
    # Initialize Minecraft Realm system
    global minecraft_realm_system
    minecraft_realm_system = MinecraftRealmSystem()
    logger.info("Minecraft realm management system initialized successfully")
    
    # Initialize Telegram Username Monitoring system
    # Telegram monitoring disabled per user request
    # global telegram_monitor
    # telegram_monitor = TelegramUsernameMonitor()
    # telegram_monitor.bot = bot  # Pass bot instance for Discord notifications
    # await telegram_monitor.start_monitoring()
    # logger.info("Telegram username monitoring system initialized and started")
    logger.info("Telegram username monitoring system disabled")
    
    # Send startup notification
    await send_startup_notification()

@bot.event
async def on_connect():
    """Event triggered when bot connects to Discord Gateway"""
    logger.info("Bot successfully connected to Discord Gateway")

@bot.event
async def on_disconnect():
    """Event triggered when bot disconnects from Discord Gateway"""
    logger.warning("Bot disconnected from Discord Gateway")

@bot.event
async def on_resumed():
    """Event triggered when bot resumes connection"""
    logger.info("Bot resumed connection to Discord Gateway")

@bot.event
async def on_guild_join(guild: discord.Guild):
    """Send notification when bot joins a new server"""
    try:
        logger.info(f"Bot joined guild: {guild.name} (ID: {guild.id}) with {guild.member_count} members")
        await send_guild_join_notification(guild)
    except Exception as e:
        logger.error(f"Error handling guild join: {e}")

@bot.event
async def on_interaction(interaction: discord.Interaction):
    """Handle all interactions and prevent unknown interaction errors"""
    try:
        # Check if interaction is expired (older than 15 minutes)
        import time
        current_time = time.time()
        interaction_time = interaction.created_at.timestamp()
        
        if current_time - interaction_time > 900:  # 15 minutes in seconds
            logger.warning(f"Interaction {interaction.id} is expired (age: {current_time - interaction_time:.1f}s)")
            return
        
        # Handle unknown interactions by attempting to route them manually
        if interaction.type == discord.InteractionType.component:
            custom_id = getattr(interaction.data, 'custom_id', None)
            logger.debug(f"Processing component interaction with custom_id: {custom_id}")
            
            # Manual routing for casino buttons
            if custom_id and custom_id.startswith('casino_'):
                try:
                    # Import and handle casino interactions
                    from utils.casino_views import CasinoMainView
                    
                    if custom_id == 'casino_balance':
                        # Handle balance check directly
                        from utils.casino_system import casino_system
                        account = casino_system.get_user_account(interaction.user.id)
                        
                        embed = discord.Embed(title="🏦 Casino Balance", color=0x00ff00)
                        embed.add_field(name="Bitcoin (BTC)", value=f"{account['btc_balance']:.8f} BTC", inline=True)
                        embed.add_field(name="Ethereum (ETH)", value=f"{account['eth_balance']:.8f} ETH", inline=True)
                        # Check authorization status instead of activation (which was removed)
                        is_authorized = casino_system.is_user_authorized(interaction.user.id)
                        embed.add_field(name="Account Status", value="✅ Authorized" if is_authorized else "❌ Not Authorized", inline=True)
                        
                        await interaction.response.send_message(embed=embed, ephemeral=True)
                        return
                        
                    elif custom_id == 'casino_games':
                        # Handle games menu directly
                        from utils.casino_views import GameSelectionView
                        view = GameSelectionView(interaction.user.id)
                        
                        embed = discord.Embed(title="🎮 Casino Games", description="Choose a game to play:", color=0x3498db)
                        embed.add_field(name="🃏 Blackjack", value="Beat the dealer to 21", inline=True)
                        embed.add_field(name="🎰 Slots", value="Spin to win big", inline=True)
                        embed.add_field(name="🎲 Dice", value="Roll over or under", inline=True)
                        embed.add_field(name="🪙 Coinflip", value="Heads or tails", inline=True)
                        
                        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
                        return
                        
                except Exception as casino_error:
                    logger.error(f"Error handling casino interaction {custom_id}: {casino_error}")
            
            # Manual routing for verification buttons
            elif custom_id and ('verify' in custom_id or 'profile' in custom_id):
                try:
                    if custom_id == 'verify_button':
                        # Handle verification start
                        embed = discord.Embed(
                            title="🔒 Star Citizen Verification",
                            description="Please enter your Star Citizen handle to begin verification:",
                            color=0x3498db
                        )
                        embed.add_field(
                            name="Instructions:",
                            value="1. Enter your exact Star Citizen handle\n2. Bot will check your organization membership\n3. You'll receive verification role if eligible",
                            inline=False
                        )
                        
                        modal = VerificationModal()
                        await interaction.response.send_modal(modal)
                        return
                        
                except Exception as verify_error:
                    logger.error(f"Error handling verification interaction {custom_id}: {verify_error}")
            
            # Manual routing for gift drop interactions
            elif custom_id == 'gift_drop_claim':
                try:
                    # Handle gift drop claiming directly
                    message_id = interaction.message.id
                    user_id = interaction.user.id
                    
                    # Claim the drop
                    claim_result = await gift_drop_system.claim_drop(message_id, user_id)
                    
                    await interaction.response.defer(ephemeral=True)
                    
                    if claim_result['success']:
                        # Update embed to show successful claim
                        embed = discord.Embed(
                            title="✅ Gift Claimed Successfully!",
                            description=f"**{claim_result['amount']:.4f} {claim_result['currency']}** claimed by {interaction.user.mention}!",
                            color=0x00ff00,
                            timestamp=discord.utils.utcnow()
                        )
                        
                        embed.add_field(
                            name="🎉 Congratulations!",
                            value=f"{interaction.user.mention} was the first to claim this drop!",
                            inline=False
                        )
                        
                        embed.add_field(
                            name="💰 Balance Updated",
                            value=f"+{claim_result['amount']:.4f} CARTEL Dollars added to your wallet!",
                            inline=False
                        )
                        
                        embed.set_footer(text="Gift Drop System • Successfully Claimed")
                        
                        # Disable the button
                        view = discord.ui.View()
                        button = discord.ui.Button(label="💰 Claimed", style=discord.ButtonStyle.success, emoji="✅", disabled=True)
                        view.add_item(button)
                        
                        try:
                            await interaction.message.edit(embed=embed, view=view)
                        except discord.NotFound:
                            logger.warning("Gift drop message not found during claim")
                        
                        await interaction.followup.send(
                            f"🎉 Congratulations! You claimed **{claim_result['amount']:.4f} {claim_result['currency']}**!",
                            ephemeral=True
                        )
                    else:
                        await interaction.followup.send(f"❌ {claim_result['reason']}", ephemeral=True)
                    
                    return
                    
                except Exception as gift_error:
                    logger.error(f"Error handling gift drop claim: {gift_error}")
                    try:
                        if not interaction.response.is_done():
                            await interaction.response.send_message("❌ An error occurred while processing your claim.", ephemeral=True)
                        else:
                            await interaction.followup.send("❌ An error occurred while processing your claim.", ephemeral=True)
                    except:
                        pass
                    return
            
            # Manual routing for other persistent interactions
            elif custom_id:
                logger.warning(f"Unhandled interaction with custom_id: {custom_id}")
        
        # This event is automatically called for all interactions
        # Discord.py handles the routing to appropriate handlers
        pass
        
    except discord.InteractionResponded:
        # Interaction was already responded to, ignore
        logger.debug(f"Interaction {interaction.id} already responded to")
        pass
    except discord.NotFound as e:
        # Interaction expired or not found, log and ignore
        logger.warning(f"Interaction not found or expired: {interaction.id} - {e}")
    except discord.HTTPException as e:
        # Handle HTTP errors from Discord API
        if e.status == 404:
            logger.warning(f"Interaction {interaction.id} not found (404)")
        elif e.status == 400 and "10062" in str(e):
            logger.warning(f"Unknown interaction {interaction.id} (10062) - attempting manual routing")
            # Try manual routing for unknown interactions
            pass
        else:
            logger.error(f"HTTP error in interaction {interaction.id}: {e}")
    except Exception as e:
        # Log unexpected interaction errors but don't crash
        logger.error(f"Unexpected interaction error {interaction.id}: {type(e).__name__}: {e}")
        try:
            if not interaction.response.is_done() and interaction.is_expired() == False:
                await interaction.response.send_message(
                    "An error occurred processing this interaction. Please try again.",
                    ephemeral=True
                )
        except Exception as response_error:
            # If we can't respond, just log it
            logger.debug(f"Failed to send error response for interaction {interaction.id}: {response_error}")

@bot.event
async def on_guild_remove(guild: discord.Guild):
    """Send notification when bot leaves a server"""
    try:
        logger.info(f"Bot removed from guild: {guild.name} (ID: {guild.id}) with {guild.member_count} members")
        await send_guild_remove_notification(guild)
    except Exception as e:
        logger.error(f"Error handling guild remove: {e}")

async def send_guild_join_notification(guild: discord.Guild):
    """Send notification when bot joins a server"""
    try:
        import datetime
        # Get all configured lifecycle channels
        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT guild_id, lifecycle_channel_id 
            FROM guild_config 
            WHERE lifecycle_channel_id IS NOT NULL
        """)
        
        results = cursor.fetchall()
        lifecycle_configs = [{'guild_id': row[0], 'lifecycle_channel_id': row[1]} for row in results]
        cursor.close()
        conn.close()
        
        if not lifecycle_configs:
            logger.info("No lifecycle channels configured for guild join notification")
            return
        
        # Create embed with server info
        embed = discord.Embed(
            title="🟢 Bot Added to Server",
            color=0x00FF00,
            timestamp=datetime.datetime.now()
        )
        
        # Add server icon as thumbnail
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        
        embed.add_field(
            name="📋 Server Details",
            value=f"**Name:** {guild.name}\n"
                  f"**ID:** `{guild.id}`\n"
                  f"**Members:** {guild.member_count:,}\n"
                  f"**Owner:** {guild.owner.mention if guild.owner else 'Unknown'}\n"
                  f"**Created:** <t:{int(guild.created_at.timestamp())}:F>",
            inline=False
        )
        
        embed.add_field(
            name="📊 Server Stats",
            value=f"**Text Channels:** {len(guild.text_channels)}\n"
                  f"**Voice Channels:** {len(guild.voice_channels)}\n"
                  f"**Roles:** {len(guild.roles)}\n"
                  f"**Boost Level:** {guild.premium_tier}",
            inline=True
        )
        
        embed.add_field(
            name="🤖 Bot Status",
            value=f"**Total Servers:** {len(bot.guilds):,}\n"
                  f"**Total Members:** {sum(g.member_count or 0 for g in bot.guilds):,}",
            inline=True
        )
        
        embed.set_footer(
            text="Star Citizen Verification Bot",
            icon_url=bot.user.avatar.url if bot.user and bot.user.avatar else None
        )
        
        # Send to all configured lifecycle channels
        sent_count = 0
        for config in lifecycle_configs:
            try:
                notification_guild = bot.get_guild(config['guild_id'])
                if not notification_guild:
                    continue
                
                channel = notification_guild.get_channel(config['lifecycle_channel_id'])
                if not channel:
                    continue
                
                # Create view with remove bot button
                view = GuildManagementView(guild.id, guild.name)
                await channel.send(embed=embed, view=view)
                sent_count += 1
                
            except Exception as e:
                logger.error(f"Failed to send guild join notification to {config['guild_id']}: {e}")
        
        logger.info(f"Sent guild join notifications to {sent_count}/{len(lifecycle_configs)} channels")
        
    except Exception as e:
        logger.error(f"Error sending guild join notification: {e}")

async def send_guild_remove_notification(guild: discord.Guild):
    """Send notification when bot is removed from a server with redundancy"""
    try:
        import datetime
        
        # Multiple methods to get lifecycle channels with redundancy
        lifecycle_configs = []
        
        # Method 1: PostgreSQL database
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT guild_id, lifecycle_channel_id 
                FROM guild_config 
                WHERE lifecycle_channel_id IS NOT NULL
            """)
            
            results = cursor.fetchall()
            lifecycle_configs = [{'guild_id': row[0], 'lifecycle_channel_id': row[1]} for row in results]
            cursor.close()
            conn.close()
            logger.info(f"Retrieved {len(lifecycle_configs)} lifecycle configs from PostgreSQL")
            
        except Exception as e:
            logger.error(f"Failed to retrieve from PostgreSQL: {e}")
            
            # Method 2: Fallback to guild_config utility
            try:
                from utils.guild_config import GuildConfigDatabase
                guild_config_db = GuildConfigDatabase()
                all_configs = guild_config_db.get_all_guild_configs()
                lifecycle_configs = [
                    {'guild_id': config['guild_id'], 'lifecycle_channel_id': config['lifecycle_channel_id']}
                    for config in all_configs 
                    if config.get('lifecycle_channel_id')
                ]
                logger.info(f"Retrieved {len(lifecycle_configs)} lifecycle configs from fallback method")
            except Exception as e2:
                logger.error(f"Fallback method also failed: {e2}")
        
        if not lifecycle_configs:
            logger.warning("No lifecycle channels configured for guild remove notification")
            return
        
        # Create comprehensive embed with server info
        embed = discord.Embed(
            title="🔴 Bot Removed from Server",
            color=0xFF0000,
            timestamp=datetime.datetime.now()
        )
        
        # Add server icon as thumbnail with fallback
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        else:
            # Use default Discord server icon
            embed.set_thumbnail(url="https://cdn.discordapp.com/embed/avatars/0.png")
        
        # Enhanced server details with safe attribute access
        owner_info = "Unknown"
        if guild.owner:
            owner_info = f"{guild.owner.display_name} (`{guild.owner.id}`)"
        
        embed.add_field(
            name="📋 Server Details",
            value=f"**Name:** {guild.name}\n"
                  f"**ID:** `{guild.id}`\n"
                  f"**Members:** {guild.member_count:,}\n"
                  f"**Owner:** {owner_info}\n"
                  f"**Created:** <t:{int(guild.created_at.timestamp())}:F>",
            inline=False
        )
        
        # Safe channel and role counting
        text_channels = len([c for c in guild.channels if hasattr(c, 'send')])
        voice_channels = len([c for c in guild.channels if hasattr(c, 'connect')])
        
        embed.add_field(
            name="📊 Server Stats",
            value=f"**Text Channels:** {text_channels}\n"
                  f"**Voice Channels:** {voice_channels}\n"
                  f"**Roles:** {len(guild.roles)}\n"
                  f"**Boost Level:** {guild.premium_tier}",
            inline=True
        )
        
        # Current bot statistics
        total_members = sum(g.member_count or 0 for g in bot.guilds if g.member_count)
        embed.add_field(
            name="🤖 Bot Status",
            value=f"**Total Servers:** {len(bot.guilds):,}\n"
                  f"**Total Members:** {total_members:,}",
            inline=True
        )
        
        # Reason for leaving (if available)
        embed.add_field(
            name="❓ Removal Reason",
            value="Server admin removed bot or server was deleted",
            inline=False
        )
        
        embed.set_footer(
            text="Star Citizen Verification Bot • Server Removed",
            icon_url=bot.user.avatar.url if bot.user and bot.user.avatar else None
        )
        
        # Send to all configured lifecycle channels with enhanced error handling
        sent_count = 0
        failed_channels = []
        
        for config in lifecycle_configs:
            try:
                # Get notification guild with multiple attempts
                notification_guild = None
                for attempt in range(3):  # 3 attempts
                    notification_guild = bot.get_guild(config['guild_id'])
                    if notification_guild:
                        break
                    await asyncio.sleep(0.5)  # Brief delay between attempts
                
                if not notification_guild:
                    failed_channels.append(f"Guild {config['guild_id']} not found")
                    continue
                
                # Get channel with multiple attempts
                channel = None
                for attempt in range(3):  # 3 attempts
                    channel = notification_guild.get_channel(config['lifecycle_channel_id'])
                    if channel:
                        break
                    # Try fetching channel if get_channel fails
                    try:
                        channel = await notification_guild.fetch_channel(config['lifecycle_channel_id'])
                        if channel:
                            break
                    except:
                        pass
                    await asyncio.sleep(0.5)
                
                if not channel:
                    failed_channels.append(f"Channel {config['lifecycle_channel_id']} in {notification_guild.name}")
                    continue
                
                # Send notification with retry logic
                success = False
                for attempt in range(2):  # 2 attempts
                    try:
                        await channel.send(embed=embed)
                        sent_count += 1
                        success = True
                        logger.info(f"Sent guild remove notification to {notification_guild.name} #{channel.name}")
                        break
                    except discord.HTTPException as e:
                        if attempt == 0:  # First attempt failed, try once more
                            await asyncio.sleep(1)
                            continue
                        else:
                            failed_channels.append(f"{notification_guild.name} #{channel.name}: {e}")
                    except Exception as e:
                        failed_channels.append(f"{notification_guild.name} #{channel.name}: {e}")
                        break
                
            except Exception as e:
                failed_channels.append(f"Config {config}: {e}")
                logger.error(f"Failed to send guild remove notification to {config['guild_id']}: {e}")
        
        # Log results
        if sent_count > 0:
            logger.info(f"Successfully sent guild remove notifications to {sent_count}/{len(lifecycle_configs)} channels")
        
        if failed_channels:
            logger.warning(f"Failed to send to {len(failed_channels)} channels: {failed_channels}")
        
        # Clean up guild-specific data if removal was successful
        try:
            from utils.guild_config import GuildConfigDatabase
            guild_config_db = GuildConfigDatabase()
            if guild_config_db.delete_guild_config(guild.id):
                logger.info(f"Cleaned up configuration data for removed guild {guild.id}")
        except Exception as e:
            logger.error(f"Failed to clean up guild config for {guild.id}: {e}")
        
    except Exception as e:
        logger.error(f"Error sending guild remove notification: {e}")

async def restore_persistent_views():
    """Restore all persistent views after bot restart"""
    try:
        persistent_messages = persistent_view_manager.get_persistent_messages()
        restored_count = 0
        
        for message_data in persistent_messages:
            try:
                view_type = message_data['view_type']
                message_id = message_data['message_id']
                channel_id = message_data['channel_id']
                
                # Get the channel
                channel = bot.get_channel(channel_id)
                if not channel:
                    logger.warning(f"Could not find channel {channel_id} for persistent message {message_id}")
                    persistent_view_manager.remove_persistent_message(message_id)
                    continue
                
                # Try to get the message
                try:
                    message = await channel.fetch_message(message_id)
                except discord.NotFound:
                    logger.warning(f"Message {message_id} not found, removing from persistent storage")
                    persistent_view_manager.remove_persistent_message(message_id)
                    continue
                
                # Create and attach the appropriate view
                view = None
                if view_type == 'verification_panel':
                    view = PersistentVerificationPanelView()
                elif view_type == 'complete_verification':
                    # Extract SC handle from embed or database
                    sc_handle = extract_sc_handle_from_message(message)
                    if sc_handle:
                        view = PersistentCompleteVerificationView(sc_handle)
                elif view_type == 'profile_confirmation':
                    # Extract data from embed
                    sc_handle, discord_user_id = extract_profile_confirmation_data(message)
                    if sc_handle and discord_user_id:
                        view = PersistentProfileConfirmationView(sc_handle, discord_user_id)
                elif view_type == 'wipe_confirmation':
                    view = PersistentWipeConfirmationView()
                
                if view:
                    bot.add_view(view, message_id=message_id)
                    restored_count += 1
                    logger.debug(f"Restored {view_type} view for message {message_id}")
                
            except Exception as e:
                logger.error(f"Error restoring persistent view for message {message_data['message_id']}: {e}")
        
        logger.info(f"Successfully restored {restored_count} persistent views")
        
    except Exception as e:
        logger.error(f"Error restoring persistent views: {e}")

def extract_sc_handle_from_message(message: discord.Message) -> str | None:
    """Extract SC handle from message embed or content"""
    try:
        if message.embeds:
            embed = message.embeds[0]
            # Look for SC handle in embed fields
            for field in embed.fields:
                if field.name and ('handle' in field.name.lower() or 'sc handle' in field.name.lower()):
                    # Extract handle from field value (remove backticks and formatting)
                    return field.value.strip('`').strip() if field.value else None
                # Check if the field value contains a handle pattern
                if field.value and '`' in field.value:
                    potential_handle = field.value.strip('`').strip()
                    if potential_handle and not potential_handle.startswith('/'):
                        return potential_handle
    except Exception as e:
        logger.error(f"Error extracting SC handle from message: {e}")
    return None

def extract_profile_confirmation_data(message: discord.Message) -> tuple:
    """Extract SC handle and discord user ID from profile confirmation message"""
    try:
        if message.embeds:
            embed = message.embeds[0]
            sc_handle = None
            
            # Extract handle from embed description or fields
            for field in embed.fields:
                if field.name and 'handle' in field.name.lower():
                    if field.value and '**' in field.value:
                        sc_handle = field.value.split('**')[1]
                    elif field.value:
                        sc_handle = field.value.strip()
                    break
            
            # The discord user ID would need to be stored or extracted from interaction context
            # For now, we'll return None for user ID as it's harder to extract reliably
            return sc_handle, None
    except Exception as e:
        logger.error(f"Error extracting profile confirmation data: {e}")
    return None, None

async def load_guild_configurations():
    """Load guild-specific configurations from database and validate across all guilds"""
    try:
        all_configs = guild_config_db.get_all_guild_configs()
        current_guilds = {guild.id: guild for guild in bot.guilds}
        
        logger.info(f"Bot is active in {len(current_guilds)} guilds")
        logger.info(f"Found {len(all_configs)} stored guild configurations")
        
        valid_configs = 0
        invalid_configs = 0
        unconfigured_guilds = []
        
        # Process existing configurations
        for guild_config in all_configs:
            guild_id = guild_config['guild_id']
            org = guild_config['organization'] or "Not set"
            role = guild_config['verified_role_name'] or "Not set"
            log_channel_id = guild_config.get('log_channel_id')
            updates_channel_id = guild_config.get('updates_channel_id')
            
            if guild_id in current_guilds:
                guild = current_guilds[guild_id]
                logger.info(f"✓ '{guild.name}' ({guild_id}): org={org}, role={role}")
                
                # Validate channels exist
                if log_channel_id:
                    log_channel = guild.get_channel(log_channel_id)
                    if log_channel:
                        logger.info(f"  - Log channel: #{log_channel.name}")
                    else:
                        logger.warning(f"  - Invalid log channel ID: {log_channel_id}")
                
                if updates_channel_id:
                    updates_channel = guild.get_channel(updates_channel_id)
                    if updates_channel:
                        logger.info(f"  - Updates channel: #{updates_channel.name}")
                    else:
                        logger.warning(f"  - Invalid updates channel ID: {updates_channel_id}")
                
                valid_configs += 1
            else:
                logger.warning(f"⚠ Configuration exists for guild {guild_id} but bot is no longer in that server")
                invalid_configs += 1
        
        # Find unconfigured guilds
        configured_guild_ids = {cfg['guild_id'] for cfg in all_configs}
        for guild_id, guild in current_guilds.items():
            if guild_id not in configured_guild_ids:
                unconfigured_guilds.append(guild)
        
        # Set default configuration from most active configured guild
        if all_configs:
            # Use the configuration from the largest configured guild
            largest_guild_config = None
            largest_member_count = 0
            
            for guild_config in all_configs:
                guild_id = guild_config['guild_id']
                if guild_id in current_guilds:
                    guild = current_guilds[guild_id]
                    if guild.member_count > largest_member_count:
                        largest_member_count = guild.member_count
                        largest_guild_config = guild_config
            
            if largest_guild_config:
                if largest_guild_config['organization']:
                    config.SC_ORGANIZATION = largest_guild_config['organization']
                    logger.info(f"Set default organization to: {config.SC_ORGANIZATION}")
                if largest_guild_config['verified_role_name']:
                    config.VERIFIED_ROLE_NAME = largest_guild_config['verified_role_name']
                    logger.info(f"Set default verified role to: {config.VERIFIED_ROLE_NAME}")
        
        # Log summary
        logger.info(f"Configuration summary:")
        logger.info(f"  - Valid configurations: {valid_configs}")
        logger.info(f"  - Invalid configurations: {invalid_configs}")
        logger.info(f"  - Unconfigured guilds: {len(unconfigured_guilds)}")
        
        if unconfigured_guilds:
            logger.info("Unconfigured guilds (using defaults):")
            # Sort by member count for better visibility
            unconfigured_guilds.sort(key=lambda g: g.member_count, reverse=True)
            for guild in unconfigured_guilds[:10]:  # Show top 10 largest
                logger.info(f"  - '{guild.name}' ({guild.id}) - {guild.member_count} members")
            if len(unconfigured_guilds) > 10:
                logger.info(f"  ... and {len(unconfigured_guilds) - 10} more guilds")
                
    except Exception as e:
        logger.error(f"Error loading guild configurations: {e}")

def get_guild_organization(guild_id: int) -> str:
    """Get organization for a specific guild, fallback to default"""
    try:
        if guild_config_db:
            guild_org = guild_config_db.get_organization(guild_id)
            if guild_org:
                logger.debug(f"Found guild-specific organization for {guild_id}: {guild_org}")
                return guild_org
        
        # Fallback to default if no guild-specific setting
        fallback = config.SC_ORGANIZATION if config else "CARTEL"
        logger.debug(f"Using fallback organization for {guild_id}: {fallback}")
        return fallback
    except Exception as e:
        logger.error(f"Error getting guild organization for {guild_id}: {e}")
        return config.SC_ORGANIZATION if config else "CARTEL"

def get_guild_verified_role(guild_id: int) -> str:
    """Get verified role for a specific guild, fallback to default"""
    try:
        if guild_config_db:
            guild_role = guild_config_db.get_verified_role_name(guild_id)
            if guild_role:
                logger.debug(f"Found guild-specific verified role for {guild_id}: {guild_role}")
                return guild_role
        
        # Fallback to default if no guild-specific setting
        fallback = config.VERIFIED_ROLE_NAME if config else "Verified"
        logger.debug(f"Using fallback verified role for {guild_id}: {fallback}")
        return fallback
    except Exception as e:
        logger.error(f"Error getting guild verified role for {guild_id}: {e}")
        return config.VERIFIED_ROLE_NAME if config else "Verified"

def get_guild_log_channel_id(guild_id: int) -> Optional[int]:
    """Get log channel ID for a specific guild, fallback to None"""
    return guild_config_db.get_log_channel_id(guild_id)

def get_guild_updates_channel_id(guild_id: int) -> Optional[int]:
    """Get updates channel ID for a specific guild, fallback to None"""
    return guild_config_db.get_updates_channel_id(guild_id)

def validate_user_verification_data(user_data: dict) -> dict:
    """Validate and sanitize user verification data before display"""
    if not user_data:
        return {}
    
    validated = {}
    validated['sc_handle'] = user_data.get('sc_handle', 'Unknown Handle')
    validated['organization'] = user_data.get('organization', 'Unknown Organization')
    validated['verified_at'] = user_data.get('verified_at')
    
    # Ensure strings are not empty
    if not validated['sc_handle'] or validated['sc_handle'].strip() == "":
        validated['sc_handle'] = "Unknown Handle"
    if not validated['organization'] or validated['organization'].strip() == "":
        validated['organization'] = "Unknown Organization"
    
    # Validate timestamp
    if validated['verified_at']:
        try:
            validated['verified_at_timestamp'] = f"<t:{int(validated['verified_at'].timestamp())}:F>"
        except (AttributeError, ValueError):
            validated['verified_at_timestamp'] = "Unknown Date"
    else:
        validated['verified_at_timestamp'] = "Unknown Date"
    
    return validated

def validate_code_data(code_data: dict) -> dict:
    """Validate and sanitize verification code data before display"""
    if not code_data:
        return {}
    
    from datetime import datetime
    validated = {}
    validated['sc_handle'] = code_data.get('sc_handle', 'Unknown Handle')
    validated['created_at'] = code_data.get('created_at', '')
    validated['expires_at'] = code_data.get('expires_at', '')
    
    if not validated['sc_handle'] or validated['sc_handle'].strip() == "":
        validated['sc_handle'] = "Unknown Handle"
    
    # Safely parse timestamps
    try:
        created_at = datetime.fromisoformat(validated['created_at'].replace('Z', '+00:00'))
        validated['created_timestamp'] = f"<t:{int(created_at.timestamp())}:R>"
    except (ValueError, AttributeError):
        validated['created_timestamp'] = "Unknown Date"
        
    try:
        expires_at = datetime.fromisoformat(validated['expires_at'].replace('Z', '+00:00'))
        validated['expires_timestamp'] = f"<t:{int(expires_at.timestamp())}:R>"
    except (ValueError, AttributeError):
        validated['expires_timestamp'] = "Unknown Date"
    
    return validated

def check_user_verification_status(user_id: int, guild_id: int, guild_roles: list) -> dict:
    """Comprehensive verification status check with validated data"""
    # Get and validate database information
    user_data = db.get_verified_user(user_id)
    code_data = db.get_verification_code(user_id)
    guild_org = get_guild_organization(guild_id)
    guild_role = get_guild_verified_role(guild_id)
    
    # Validate guild configuration
    if not guild_org or guild_org.strip() == "":
        guild_org = "Unknown Organization"
    if not guild_role or guild_role.strip() == "":
        guild_role = "Unknown Role"
    
    # Check if user has the verified role
    role = discord.utils.get(guild_roles, name=guild_role)
    has_role = bool(role)
    
    return {
        'user_data': validate_user_verification_data(user_data) if user_data else {},
        'code_data': validate_code_data(code_data) if code_data else {},
        'guild_org': guild_org,
        'guild_role': guild_role,
        'is_verified_in_db': bool(user_data),
        'has_pending_code': bool(code_data),
        'has_role': has_role,
        'role_object': role
    }



@bot.command(name='unverify')
async def unverify_user(ctx):
    """
    Remove verification and associated role
    Usage: !unverify
    """
    user_data = db.get_verified_user(ctx.author.id)
    
    if not user_data:
        embed = discord.Embed(
            title="❌ Not Verified",
            description="You are not currently verified.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    try:
        # Get guild-specific role name
        guild_role = get_guild_verified_role(ctx.guild.id)
        
        # Remove verified role
        role = discord.utils.get(ctx.guild.roles, name=guild_role)
        if role and role in ctx.author.roles:
            await ctx.author.remove_roles(role)

        # Remove from database
        db.remove_verified_user(ctx.author.id)

        embed = discord.Embed(
            title="✅ Unverified",
            description="Your verification has been removed and associated roles have been revoked.",
            color=discord.Color.green()
        )
        await ctx.send(embed=embed)
        
        logger.info(f"Unverified {ctx.author} ({ctx.author.id})")

    except Exception as e:
        error_embed = discord.Embed(
            title="🚫 Error",
            description="An error occurred while removing verification.",
            color=discord.Color.red()
        )
        logger.error(f"Unverify error for {ctx.author} ({ctx.author.id}): {str(e)}")
        await ctx.send(embed=error_embed)

@bot.tree.command(name="unverify_user", description="Remove verification from another user (Bot Manager only)")
@app_commands.describe(user="The user to unverify")
async def slash_unverify_user(interaction: discord.Interaction, user: discord.Member):
    """Bot manager command to unverify other users"""
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="This command is restricted to bot managers only.",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    await interaction.response.defer()
    
    try:
        # Check if target user is verified
        user_data = db.get_verified_user(user.id)
        
        if not user_data:
            embed = discord.Embed(
                title="❌ User Not Verified",
                description=f"{user.mention} is not currently verified.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed)
            return
        
        # Get guild-specific role name
        guild_role = get_guild_verified_role(interaction.guild.id)
        
        # Remove verified role
        role_removed = False
        role = discord.utils.get(interaction.guild.roles, name=guild_role)
        if role and role in user.roles:
            try:
                await user.remove_roles(role)
                role_removed = True
                logger.info(f"Removed {guild_role} role from {user} by bot manager {interaction.user}")
            except discord.Forbidden:
                logger.warning(f"Could not remove role from {user} - insufficient permissions")
            except Exception as e:
                logger.error(f"Error removing role from {user}: {e}")

        # Remove from database
        db.remove_verified_user(user.id)
        
        # Log the unverification to channel
        await log_verification_to_channel(user, user_data['sc_handle'], user_data['organization'], interaction.guild.id, action="unverified", admin=interaction.user)

        embed = discord.Embed(
            title="✅ User Unverified",
            description=f"Successfully removed verification for {user.mention}",
            color=discord.Color.green()
        )
        embed.add_field(name="Star Citizen Handle", value=f"`{user_data['sc_handle']}`", inline=True)
        embed.add_field(name="Organization", value=f"`{user_data['organization']}`", inline=True)
        embed.add_field(name="Role Removed", value="✅ Yes" if role_removed else "⚠️ Failed", inline=True)
        embed.add_field(name="Performed by", value=interaction.user.mention, inline=False)
        
        await interaction.followup.send(embed=embed)
        
        logger.info(f"Bot manager {interaction.user} unverified {user} (ID: {user.id}) - SC Handle: {user_data['sc_handle']}, Role removed: {role_removed}")

    except Exception as e:
        error_embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while removing verification. Please try again.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=error_embed)
        logger.error(f"Error in unverify_user command by {interaction.user} for {user}: {str(e)}")

@bot.command(name='status')
async def check_status(ctx):
    """
    Check your current verification status
    Usage: !status
    """
    try:
        # Get guild settings first
        guild_org = get_guild_organization(ctx.guild.id)
        guild_role = get_guild_verified_role(ctx.guild.id)
        
        # Check current verification status in database
        user_data = db.get_verified_user(ctx.author.id)
        
        # Check if user has pending verification code
        code_data = db.get_verification_code(ctx.author.id)
        
        # Check if user actually has the verified role
        role = discord.utils.get(ctx.guild.roles, name=guild_role)
        has_role = role and role in ctx.author.roles
        
        if user_data and has_role:
            # User is fully verified (database + role)
            embed = discord.Embed(
                title="✅ Verification Status",
                description="You are currently verified!",
                color=discord.Color.green()
            )
            embed.add_field(name="Star Citizen Handle", value=f"`{user_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{user_data['organization']}`", inline=True)
            embed.add_field(name="Verified Since", value=f"<t:{int(user_data['verified_at'].timestamp())}:F>", inline=False)
            embed.add_field(name="Role Status", value=f"✅ {guild_role}", inline=True)
                
        elif user_data and not has_role:
            # User is in database but missing role
            embed = discord.Embed(
                title="⚠️ Verification Issue",
                description="You are verified in the database but missing the required role.",
                color=discord.Color.orange()
            )
            embed.add_field(name="Star Citizen Handle", value=f"`{user_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{user_data['organization']}`", inline=True)
            embed.add_field(name="Verified Since", value=f"<t:{int(user_data['verified_at'].timestamp())}:F>", inline=False)
            embed.add_field(name="Role Status", value=f"⚠️ Missing role: {guild_role}", inline=True)
            embed.add_field(
                name="Action Required",
                value="Contact an administrator to get the verified role assigned.",
                inline=False
            )
                
        elif code_data:
            # User has pending verification code
            from datetime import datetime
            created_at = datetime.fromisoformat(code_data['created_at'].replace('Z', '+00:00'))
            expires_at = datetime.fromisoformat(code_data['expires_at'].replace('Z', '+00:00'))
            
            embed = discord.Embed(
                title="🔄 Verification In Progress",
                description=f"You have a pending verification for **{guild_org}**",
                color=discord.Color.orange()
            )
            embed.add_field(name="SC Handle", value=f"`{code_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
            embed.add_field(name="Code Status", value=f"Generated: <t:{int(created_at.timestamp())}:R>\nExpires: <t:{int(expires_at.timestamp())}:R>", inline=False)
            
            # Check if user mistakenly has role without being verified
            if has_role:
                embed.add_field(
                    name="⚠️ Role Issue",
                    value=f"You have the {guild_role} role but aren't verified. Complete verification or contact an admin.",
                    inline=False
                )
            
            embed.add_field(
                name="Next Steps",
                value=f"1. Add your verification code to your SC profile bio/signature\n2. Use the complete verification button\n3. Use `/generate_code` to get a new code if needed",
                inline=False
            )
            
        else:
            # User is not verified and has no pending code
            embed = discord.Embed(
                title="❌ Not Verified",
                description=f"You are not verified for **{guild_org}**",
                color=discord.Color.red()
            )
            embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
            embed.add_field(name="Target Role", value=f"`{guild_role}`", inline=True)
            
            # Check if user mistakenly has role without being verified
            if has_role:
                embed.add_field(
                    name="⚠️ Role Issue",
                    value=f"You have the {guild_role} role but aren't verified. This will be corrected - please verify properly.",
                    inline=False
                )
                embed.color = discord.Color.orange()
                embed.title = "⚠️ Unverified (Role Inconsistency)"
            
            embed.add_field(
                name="How to Verify",
                value="1. Use `/generate_code <your_sc_handle>` to start\n2. Add the code to your SC profile bio/signature\n3. use the complete verification button",
                inline=False
            )
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Error in status command for {ctx.author}: {str(e)}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while checking your status. Please try again.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)

# Admin commands
@bot.command(name='setorg')
@commands.has_permissions(administrator=True)
async def set_organization(ctx, *, org_name: str):
    """
    Admin command to set the Star Citizen organization
    Usage: !setorg <organization_name>
    """
    # Save to guild-specific database
    success = guild_config_db.set_organization(ctx.guild.id, org_name)
    
    if success:
        embed = discord.Embed(
            title="✅ Configuration Updated",
            description=f"Star Citizen organization set to: `{org_name}`",
            color=discord.Color.green()
        )
        embed.add_field(
            name="Next Steps",
            value="Users can now verify their membership using:\n1. `/generate_code <sc_handle>` to get a verification code\n2. Add the code to their SC profile bio/signature\n3. `/check_code` or with the complete verification button to finish verification",
            inline=False
        )
        logger.info(f"Organization set to {org_name} for guild {ctx.guild.id} by {ctx.author}")
    else:
        embed = discord.Embed(
            title="❌ Configuration Error",
            description="Failed to save organization setting. Please try again.",
            color=discord.Color.red()
        )
    
    await ctx.send(embed=embed)

@bot.command(name='setrole')
@commands.has_permissions(administrator=True)
async def set_verified_role(ctx, *, role_name: str):
    """
    Admin command to set the verified role name
    Usage: !setrole <role_name>
    """
    role = discord.utils.get(ctx.guild.roles, name=role_name)
    if not role:
        embed = discord.Embed(
            title="❌ Role Not Found",
            description=f"Role `{role_name}` doesn't exist on this server.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    # Save to guild-specific database
    success = guild_config_db.set_verified_role(ctx.guild.id, role_name)
    
    if success:
        embed = discord.Embed(
            title="✅ Configuration Updated",
            description=f"Verified role set to: `{role_name}`",
            color=discord.Color.green()
        )
        logger.info(f"Verified role set to {role_name} for guild {ctx.guild.id} by {ctx.author}")
    else:
        embed = discord.Embed(
            title="❌ Configuration Error",
            description="Failed to save role setting. Please try again.",
            color=discord.Color.red()
        )
    
    await ctx.send(embed=embed)

@bot.command(name='listverified')
@commands.has_permissions(administrator=True)
async def list_verified_users(ctx):
    """
    Admin command to list all verified users
    Usage: !listverified
    """
    verified_users = db.get_all_verified_users()
    
    if not verified_users:
        embed = discord.Embed(
            title="📋 Verified Users",
            description="No verified users found.",
            color=discord.Color.blue()
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title="📋 Verified Users",
        description=f"Total verified users: {len(verified_users)}",
        color=discord.Color.blue()
    )

    for i, user_data in enumerate(verified_users[:10]):  # Limit to first 10 users
        try:
            discord_user = bot.get_user(user_data['discord_id'])
            username = discord_user.display_name if discord_user else f"User ID: {user_data['discord_id']}"
            embed.add_field(
                name=f"{i+1}. {username}",
                value=f"SC Handle: `{user_data['sc_handle']}`\nVerified: <t:{int(user_data['verified_at'].timestamp())}:R>",
                inline=False
            )
        except Exception:
            continue

    if len(verified_users) > 10:
        embed.set_footer(text=f"Showing first 10 of {len(verified_users)} verified users")

    await ctx.send(embed=embed)

@bot.command(name='setup')
@commands.has_permissions(administrator=True)
async def setup_server(ctx):
    """
    Admin command to setup the server with required roles
    Usage: !setup
    """
    try:
        # Get guild-specific role name
        guild_role = get_guild_verified_role(ctx.guild.id)
        
        # Check if verified role exists
        role = discord.utils.get(ctx.guild.roles, name=guild_role)
        
        if role:
            embed = discord.Embed(
                title="✅ Setup Complete",
                description=f"The '{guild_role}' role already exists.",
                color=discord.Color.green()
            )
        else:
            # Create the verified role
            role = await ctx.guild.create_role(
                name=guild_role,
                color=discord.Color.green(),
                reason="Created by Star Citizen verification bot"
            )
            embed = discord.Embed(
                title="✅ Setup Complete",
                description=f"Created the '{guild_role}' role successfully.",
                color=discord.Color.green()
            )
        
        embed.add_field(
            name="Next Steps",
            value="1. Set your organization with `!setorg <org_name>`\n2. Users can now verify with `/generate_code <sc_handle>` then `/check_code` with the complete verification button",
            inline=False
        )
        
    except discord.Forbidden:
        embed = discord.Embed(
            title="❌ Permission Error",
            description="I don't have permission to create roles. Please ensure I have 'Manage Roles' permission.",
            color=discord.Color.red()
        )
    except Exception as e:
        embed = discord.Embed(
            title="❌ Setup Error",
            description=f"An error occurred during setup: {str(e)}",
            color=discord.Color.red()
        )
    
    await ctx.send(embed=embed)

@bot.command(name='botinfo')
async def bot_info(ctx):
    """
    Display bot information and configuration
    Usage: !botinfo
    """
    # Get guild-specific settings
    guild_org = get_guild_organization(ctx.guild.id)
    guild_role = get_guild_verified_role(ctx.guild.id)
    
    # Check if verified role exists
    role_exists = discord.utils.get(ctx.guild.roles, name=guild_role) is not None
    
    embed = discord.Embed(
        title="🤖 Star Citizen Verification Bot",
        description="Bot for verifying Star Citizen organization membership",
        color=discord.Color.blue()
    )
    embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
    embed.add_field(name="Verified Role", value=f"`{guild_role}` {'✅' if role_exists else '❌'}", inline=True)
    embed.add_field(name="Total Verified", value=f"`{len(db.get_all_verified_users())}`", inline=True)
    
    embed.add_field(
        name="Commands",
        value="• `!verify <handle>` - Verify organization membership\n• `!unverify` - Remove verification\n• `!status` - Check verification status\n• `!setup` - Setup server (Admin)\n• `!setorg <name>` - Set organization (Admin)\n• `!setrole <name>` - Set verified role (Admin)",
        inline=False
    )
    
    if not role_exists:
        embed.add_field(
            name="⚠️ Setup Required",
            value="Run `!setup` to create the verified role.",
            inline=False
        )
    
    if ctx.author.guild_permissions.administrator:
        embed.add_field(
            name="Admin Commands",
            value="• `!setorg <org>` - Set organization\n• `!setrole <role>` - Set verified role\n• `!listverified` - List verified users",
            inline=False
        )

    await ctx.send(embed=embed)

@bot.command(name='help')
async def help_command(ctx, command_name: str = ""):
    """
    Display help information for commands
    Usage: !help [command_name]
    """
    if not command_name:
        embed = discord.Embed(
            title="🤖 Star Citizen Verification Bot - Help",
            description="Use `!help <command>` for detailed information about a command.",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="🔍 User Commands",
            value="• `/generate_code <handle>` - Generate verification code\n• `/check_code` or with the complete verification button - Complete verification\n• `/unverify` - Remove your verification\n• `/status` - Check your verification status\n• `/botinfo` - View bot information",
            inline=False
        )
        
        if ctx.author.guild_permissions.administrator:
            embed.add_field(
                name="⚙️ Admin Commands",
                value="• `!setup` - Setup server roles\n• `!setorg <name>` - Set organization\n• `!setrole <name>` - Set verified role\n• `!listverified` - List verified users",
                inline=False
            )
        
        embed.add_field(
            name="🚀 Quick Start",
            value="1. Admin runs `!setup` to create roles\n2. Admin runs `!setorg <organization_name>`\n3. Users verify with `/generate_code <handle>` then `/check_code` or with the complete verification button",
            inline=False
        )
        
    else:
        # Detailed help for specific commands
        command_help = {
            "setup": {
                "title": "Setup Command (Admin Only)",
                "usage": "`!setup`",
                "description": "Creates the verified role on the server. Required before users can be verified.",
                "example": "`!setup`"
            },
            "setorg": {
                "title": "Set Organization Command (Admin Only)",
                "usage": "`!setorg <organization_name>`",
                "description": "Sets the Star Citizen organization to verify against.",
                "example": "`!setorg Test Squadron`"
            }
        }
        
        if command_name.lower() in command_help:
            help_info = command_help[command_name.lower()]
            embed = discord.Embed(
                title=f"📖 {help_info['title']}",
                description=help_info['description'],
                color=discord.Color.blue()
            )
            embed.add_field(name="Usage", value=help_info['usage'], inline=False)
            embed.add_field(name="Example", value=help_info['example'], inline=False)
        else:
            embed = discord.Embed(
                title="❌ Command Not Found",
                description=f"No help available for command `{command_name}`.\nUse `!help` to see all available commands.",
                color=discord.Color.red()
            )
    
    await ctx.send(embed=embed)

@bot.event
async def on_command_error(ctx, error):
    """Handle command errors"""
    if isinstance(error, commands.CommandNotFound):
        return  # Ignore unknown commands
    
    if isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Permission Denied",
            description="You don't have permission to use this command.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    if isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="❌ Missing Argument",
            description=f"Missing required argument: `{error.param.name}`\nUse `!help {ctx.command}` for usage information.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    # Log unexpected errors
    logger.error(f"Unexpected error in command {ctx.command}: {str(error)}")
    
    embed = discord.Embed(
        title="🚫 Unexpected Error",
        description="An unexpected error occurred. Please try again later.",
        color=discord.Color.red()
    )
    await ctx.send(embed=embed)

# LOGGING FUNCTIONS
async def log_verification_to_channel(user, sc_handle: str, organization: str, guild_id: int = None, action: str = "verified", admin = None):
    """Log verification to the specified channel with profile information"""
    try:
        # Get the guild-specific logging channel ID
        if guild_id:
            log_channel_id = get_guild_log_channel_id(guild_id)
        else:
            log_channel_id = None
            
        if not log_channel_id:
            logger.info(f"No log channel configured for guild {guild_id}, skipping verification log")
            return
            
        log_channel = bot.get_channel(log_channel_id)
        
        if not log_channel:
            logger.warning(f"Could not find logging channel {log_channel_id} for guild {guild_id}")
            return
        
        # Get current timestamp
        from datetime import datetime
        current_time = datetime.utcnow()
        
        # Fetch Star Citizen profile information for the log
        profile_info = await fetch_sc_profile_info(sc_handle)
        
        # Create log embed based on action
        if action == "unverified":
            log_embed = discord.Embed(
                title="❌ User Unverified",
                description=f"**{user.display_name}** has been unverified by an administrator.",
                color=discord.Color.red()
            )
        else:
            log_embed = discord.Embed(
                title="✅ New Verification Complete",
                description=f"**{user.display_name}** has been successfully verified!",
                color=discord.Color.green()
            )
        
        # Format the enlisted date for better readability
        enlisted_date = profile_info.get('enlisted', 'Date not found')
        formatted_enlisted = format_enlisted_date(enlisted_date) if enlisted_date else 'Date not available'
        
        log_embed.add_field(
            name="👤 Profile Information",
            value=f"**Discord:** {user.mention}\n**SC Handle:** {sc_handle}\n**Enlisted:** {formatted_enlisted}",
            inline=False
        )
        
        log_embed.add_field(
            name="🏢 Organization",
            value=organization,
            inline=True
        )
        
        log_embed.add_field(
            name="🔗 Profile Link",
            value=f"[View SC Profile](https://robertsspaceindustries.com/citizens/{sc_handle})",
            inline=True
        )
        
        # Set profile picture as thumbnail if available
        if profile_info.get('profile_picture'):
            log_embed.set_thumbnail(url=profile_info['profile_picture'])
        
        # Set user's Discord avatar as author icon
        log_embed.set_author(name=f"{user.display_name} ({user.name})", icon_url=user.display_avatar.url)
        
        # Add admin information for unverification actions
        if action == "unverified" and admin:
            log_embed.add_field(
                name="🛡️ Action Performed By",
                value=f"{admin.mention} ({admin.display_name})",
                inline=False
            )
        
        # Set embed image
        log_embed.set_image(url="https://i.ibb.co/Zz96jJH8/Untitled-2-2.jpg")
        
        # Set timestamp in footer
        if action == "unverified":
            log_embed.set_footer(text=f"Unverified on {current_time.strftime('%B %d, %Y at %I:%M %p UTC')}")
        else:
            log_embed.set_footer(text=f"Verified on {current_time.strftime('%B %d, %Y at %I:%M %p UTC')}")
        log_embed.timestamp = current_time
        
        await log_channel.send(embed=log_embed)
        logger.info(f"Logged verification for {user} ({user.id}) to channel {log_channel_id}")
        
    except Exception as e:
        logger.error(f"Failed to log verification to channel: {str(e)}")

async def log_unverify_to_channel(user: discord.User, sc_handle: str, organization: str, guild_id: int = None):
    """Log unverification to the specified channel"""
    try:
        # Get the guild-specific logging channel ID
        if guild_id:
            log_channel_id = get_guild_log_channel_id(guild_id)
        else:
            log_channel_id = None
            
        if not log_channel_id:
            logger.info(f"No log channel configured for guild {guild_id}, skipping unverify log")
            return
            
        log_channel = bot.get_channel(log_channel_id)
        
        if not log_channel:
            logger.warning(f"Could not find logging channel {log_channel_id} for guild {guild_id}")
            return
        
        # Get current timestamp
        from datetime import datetime
        current_time = datetime.utcnow()
        
        # Create log embed
        log_embed = discord.Embed(
            title="🔓 Verification Removed",
            description=f"**{user.display_name}** has removed their verification",
            color=discord.Color.orange()
        )
        
        log_embed.add_field(
            name="👤 User Information",
            value=f"**Discord:** {user.mention}\n**SC Handle:** {sc_handle}",
            inline=False
        )
        
        log_embed.add_field(
            name="🏢 Organization",
            value=organization,
            inline=True
        )
        
        log_embed.add_field(
            name="🔗 Profile Link",
            value=f"[View SC Profile](https://robertsspaceindustries.com/citizens/{sc_handle})",
            inline=True
        )
        
        # Set user's Discord avatar as author icon
        log_embed.set_author(name=f"{user.display_name} ({user.name})", icon_url=user.display_avatar.url)
        
        # Set timestamp in footer
        log_embed.set_footer(text=f"Unverified on {current_time.strftime('%B %d, %Y at %I:%M %p UTC')}")
        log_embed.timestamp = current_time
        
        await log_channel.send(embed=log_embed)
        logger.info(f"Logged unverification for {user} ({user.id}) to channel {log_channel_id}")
        
    except Exception as e:
        logger.error(f"Failed to log unverification to channel: {str(e)}")

async def fetch_sc_profile_info(sc_handle: str) -> dict:
    """Fetch Star Citizen profile information for logging"""
    profile_info = {
        'enlisted': 'Date not found',
        'profile_picture': None
    }
    
    try:
        # Get profile URL and fetch page content
        profile_url = f"https://robertsspaceindustries.com/citizens/{sc_handle}"
        
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: verifier.session.get(profile_url, timeout=10)
        )
        
        if response.status_code != 200:
            return profile_info
        
        # Parse profile information
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Try to find RSI avatar - multiple approaches for better detection (same as main profile function)
        avatar_selectors = [
            '.profile .thumb img',  # Main profile thumbnail
            '.profile-content .thumb img',  # Profile content area
            '.citizen-record .thumb img',  # Citizen record section
            '.profile-card img',  # Profile card image
            'img.thumb',  # General thumbnail class
            '.avatar img',  # Avatar container
            'img[alt*="avatar"]',  # Alt text containing avatar
            'img[alt*="profile"]',  # Alt text containing profile
            'img[src*="rsi/static/images/avatars"]',  # RSI avatar path
            'img[src*="/avatars/"]',  # Avatar directory
            'img[src*="citizen"]',  # Citizen in URL
            'img[src*="thumb"]',  # Thumbnail in URL
        ]
        
        def normalize_rsi_url(url: str) -> str | None:
            """Normalize RSI URLs to ensure they're absolute and properly formatted"""
            if not url:
                return None
            
            # Handle protocol-relative URLs
            if url.startswith('//'):
                return f"https:{url}"
            
            # Handle relative URLs
            if url.startswith('/'):
                return f"https://robertsspaceindustries.com{url}"
            
            # Return absolute URLs as-is
            return url
        
        for selector in avatar_selectors:
            try:
                element = soup.select_one(selector)
                if element and element.get('src'):
                    pic_src = element.get('src')
                    if pic_src:
                        # More permissive check for any profile-related image
                        normalized_url = normalize_rsi_url(pic_src)
                        if normalized_url:
                            profile_info['profile_picture'] = normalized_url
                            logger.info(f"Found profile picture using selector '{selector}': {normalized_url}")
                            break
            except Exception as e:
                logger.debug(f"Selector '{selector}' failed: {str(e)}")
                continue
        
        # Method 2: Look for background image avatars in divs
        if not profile_info['profile_picture']:
            div_selectors = [
                '.thumb',
                '.avatar',
                '.profile-avatar',
                '.citizen-avatar'
            ]
            
            for selector in div_selectors:
                elements = soup.find_all('div', class_=selector) if selector.startswith('.') else soup.find_all('div', id=selector.replace('#', ''))
                for element in elements:
                    style = element.get('style', '')
                    if style:
                        pic_match = re.search(r'background-image:\s*url\(["\']?([^"\']+)["\']?\)', style)
                        if pic_match:
                            pic_src = pic_match.group(1)
                            if 'avatar' in pic_src.lower() or 'citizen' in pic_src.lower():
                                profile_info['profile_picture'] = normalize_rsi_url(pic_src)
                                break
                if profile_info['profile_picture']:
                    break
        
        # Method 3: Enhanced fallback - look for any Star Citizen profile images
        if not profile_info['profile_picture']:
            all_images = soup.find_all('img')
            
            for img in all_images:
                src = img.get('src', '') or ''
                alt = img.get('alt', '') or ''
                class_name = ' '.join(img.get('class', []))
                
                # Check various indicators that this might be a profile image
                profile_indicators = [
                    'avatar', 'profile', 'citizen', 'thumb', 'portrait',
                    'character', 'player', 'user', 'member'
                ]
                
                # Check src URL
                if any(indicator in src.lower() for indicator in profile_indicators):
                    normalized_url = normalize_rsi_url(src)
                    if normalized_url:
                        profile_info['profile_picture'] = normalized_url
                        break
                
                # Check alt text
                elif any(indicator in alt.lower() for indicator in profile_indicators):
                    normalized_url = normalize_rsi_url(src)
                    if normalized_url:
                        profile_info['profile_picture'] = normalized_url
                        break
                
                # Check class names
                elif any(indicator in class_name.lower() for indicator in profile_indicators):
                    normalized_url = normalize_rsi_url(src)
                    if normalized_url:
                        profile_info['profile_picture'] = normalized_url
                        break
        
        # Try to find enlisted date
        enlisted_patterns = [
            r'enlisted[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',  # "Enlisted: Apr 15, 2023"
            r'joined[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',    # "Joined: Apr 15, 2023"
            r'member since[:\s]+(\w+\s+\d{1,2},?\s+\d{4})', # "Member since: Apr 15, 2023"
            r'(\w+\s+\d{1,2},?\s+\d{4})',                # Just the date format
        ]
        
        # Search in all text content
        page_text = soup.get_text().lower()
        for pattern in enlisted_patterns:
            matches = re.finditer(pattern, page_text, re.IGNORECASE)
            for match in matches:
                date_str = match.group(1)
                # Validate it looks like a reasonable date
                if any(month in date_str.lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                                                               'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                    # Format the date more consistently - simple formatting for logging
                    formatted_date = date_str.strip()
                    profile_info['enlisted'] = formatted_date
                    break
            if profile_info['enlisted'] != "Date not found":
                break
                
    except Exception as e:
        logger.error(f"Error fetching profile info for {sc_handle}: {str(e)}")
    
    return profile_info

def format_enlisted_date(date_str: str) -> str:
    """Format enlisted date to a consistent, readable format"""
    try:
        if not date_str or date_str.lower() in ['date not found', 'not found', '']:
            return "Date not available"
            
        # Clean the input string
        date_str = date_str.strip()
        
        # Common month abbreviations mapping
        month_mapping = {
            'jan': 'January', 'feb': 'February', 'mar': 'March', 'apr': 'April',
            'may': 'May', 'jun': 'June', 'jul': 'July', 'aug': 'August',
            'sep': 'September', 'oct': 'October', 'nov': 'November', 'dec': 'December'
        }
        
        # Clean the date string
        date_str = date_str.strip().replace(',', '')
        
        # Try to parse and reformat
        for abbrev, full_name in month_mapping.items():
            if abbrev in date_str.lower():
                # Replace abbreviated month with full name
                formatted = re.sub(abbrev, full_name, date_str, flags=re.IGNORECASE)
                # Ensure proper format: Month Day, Year
                parts = formatted.split()
                if len(parts) >= 3:
                    month = parts[0]
                    day = parts[1].replace(',', '')
                    year = parts[2]
                    return f"{month} {day}, {year}"
                break
        
        # If no abbreviation found, return as-is but ensure comma format
        if ',' not in date_str and len(date_str.split()) == 3:
            parts = date_str.split()
            return f"{parts[0]} {parts[1]}, {parts[2]}"
        
        return date_str
        
    except Exception:
        return date_str

# SLASH COMMANDS
# These provide the same functionality as prefix commands but using Discord's slash command interface


@bot.tree.command(name="generate-microsoft-token", description="Generate a Microsoft API token for Minecraft realm automation")
async def generate_microsoft_token(interaction: discord.Interaction):
    """Generate Microsoft API token for Minecraft realm management"""
    try:
        # Respond immediately to prevent timeout
        await interaction.response.defer(ephemeral=True)
        
        # Check if user is a bot manager with improved fallback
        user_is_manager = False
        try:
            # Try database check first
            user_is_manager = is_bot_manager(interaction.user.id)
        except Exception as e:
            print(f"Database bot manager check failed: {e}")
            # Fallback: Check for Bot Manager role
            if interaction.guild:
                manager_role = discord.utils.get(interaction.guild.roles, name="Bot Manager")
                if manager_role and manager_role in interaction.user.roles:
                    user_is_manager = True
            
            # Additional fallback: Check if no bot managers exist (allow first setup)
            if not user_is_manager:
                try:
                    conn = sqlite3.connect('sessions.db')
                    cursor = conn.cursor()
                    cursor.execute('SELECT COUNT(*) FROM bot_managers')
                    manager_count = cursor.fetchone()[0]
                    conn.close()
                    # If no managers exist, allow this user to proceed
                    if manager_count == 0:
                        user_is_manager = True
                except:
                    # If table doesn't exist, allow setup
                    user_is_manager = True
        
        if not user_is_manager:
            await interaction.followup.send("❌ This command is restricted to Bot Managers only. Use `/setup-bot-manager` first if you're the server owner.", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🔐 Microsoft API Token Generation",
            description="To generate a Microsoft API token for Minecraft realm automation:",
            color=0x00ff00
        )
        
        embed.add_field(
            name="📋 Step-by-Step Instructions",
            value=(
                "1. **Open Terminal/Command Prompt**\n"
                "2. **Run this command:**\n"
                "```\nnode get_microsoft_token.js\n```\n"
                "3. **Follow the browser authentication:**\n"
                "   • Open the provided URL\n"
                "   • Sign in with your Microsoft account\n"
                "   • Enter the displayed code\n"
                "   • Grant Minecraft permissions\n"
                "4. **Copy the generated token**\n"
                "5. **Use in `/setup-minecraft-automation`**"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🔧 Alternative Method",
            value=(
                "If you prefer a Python script:\n"
                "```\npython microsoft_token_interactive.py\n```\n"
                "This will guide you through the same process."
            ),
            inline=False
        )
        
        embed.add_field(
            name="⚠️ Important Notes",
            value=(
                "• You need a **Microsoft account that owns Minecraft**\n"
                "• The token is valid for **24 hours**\n"
                "• Keep the token secure - it provides API access\n"
                "• Each realm setup needs its own configuration"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🎯 After Getting Your Token",
            value=(
                "Use the `/setup-minecraft-automation` command:\n"
                "• Choose **API Integration** method\n"
                "• Enter your realm name\n"
                "• Paste the generated token\n"
                "• Configure auto-approval settings"
            ),
            inline=False
        )
        
        embed.set_footer(text="Authentication requires browser interaction for security")
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        print(f"Error in generate-microsoft-token command: {e}")
        await interaction.followup.send("❌ An error occurred. Please try again.", ephemeral=True)


@bot.tree.command(name="setup-bot-manager", description="One-time setup to add yourself as a bot manager")
async def setup_bot_manager(interaction: discord.Interaction):
    """Special setup command to add the first bot manager"""
    try:
        await interaction.response.defer(ephemeral=True)
        
        # Check if any bot managers exist
        try:
            conn = sqlite3.connect('sessions.db')
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM bot_managers')
            manager_count = cursor.fetchone()[0]
            conn.close()
            
            if manager_count > 0:
                await interaction.followup.send("❌ Bot managers already exist. Contact an existing bot manager for access.", ephemeral=True)
                return
                
        except Exception as e:
            # If table doesn't exist, create it
            conn = sqlite3.connect('sessions.db')
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bot_managers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER UNIQUE NOT NULL,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    added_by TEXT DEFAULT 'system'
                )
            ''')
            conn.commit()
            conn.close()
        
        # Add user as bot manager
        try:
            conn = sqlite3.connect('sessions.db')
            cursor = conn.cursor()
            cursor.execute('INSERT INTO bot_managers (user_id, added_by) VALUES (?, ?)', 
                         (interaction.user.id, 'self-setup'))
            conn.commit()
            conn.close()
            
            embed = discord.Embed(
                title="✅ Bot Manager Setup Complete",
                description="You have been successfully added as a bot manager!",
                color=0x00ff00
            )
            embed.add_field(
                name="🎯 What's Next?",
                value="You can now use all bot manager commands including:\n• `/generate-microsoft-token`\n• `/setup-minecraft-automation`\n• All administrative commands",
                inline=False
            )
            embed.add_field(
                name="⚠️ Important",
                value="This setup command will no longer work now that you're added as a manager.",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except sqlite3.IntegrityError:
            await interaction.followup.send("❌ You are already a bot manager.", ephemeral=True)
        except Exception as e:
            print(f"Error adding bot manager: {e}")
            await interaction.followup.send("❌ Failed to add bot manager. Please try again.", ephemeral=True)
            
    except Exception as e:
        print(f"Error in setup-bot-manager command: {e}")
        await interaction.followup.send("❌ An error occurred. Please try again.", ephemeral=True)


@bot.tree.command(name="minecraft-realm", description="Manage Minecraft realm invitations and membership")
@app_commands.describe(
    action="Action to perform (panel, admin, configure, status)"
)
@app_commands.choices(action=[
    app_commands.Choice(name="Panel - User Interface", value="panel"),
    app_commands.Choice(name="Admin - Manage Requests", value="admin"),
    app_commands.Choice(name="Configure - Setup Realm", value="configure"),
    app_commands.Choice(name="Status - View Realm Info", value="status")
])
async def minecraft_realm_command(interaction: discord.Interaction, action: str):
    """Unified Minecraft realm management command"""
    guild_id = interaction.guild_id
    if not guild_id:
        embed = discord.Embed(
            title="❌ Server Only",
            description="This command can only be used in a Discord server.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Handle configure action with modal
    if action == "configure":
        if not is_bot_manager(interaction.user.id):
            embed = discord.Embed(
                title="❌ Admin Only",
                description="Only bot managers can configure realms.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        current_config = minecraft_realm_system.get_realm_config(guild_id)
        modal = RealmConfigModal(minecraft_realm_system, current_config)
        await interaction.response.send_modal(modal)
        return
    
    # Defer for other actions with timeout protection
    try:
        if not interaction.response.is_done():
            await interaction.response.defer(ephemeral=True)
    except (discord.errors.NotFound, discord.errors.InteractionResponded):
        # Interaction expired or already responded, exit gracefully
        return
    
    try:
        if action == "panel":
            # Create user interaction panel
            view = RealmInviteView(minecraft_realm_system)
            embed = discord.Embed(
                title="🏠 Minecraft Realm Management",
                description="Use the buttons below to manage your realm membership:",
                color=0x3498db
            )
            embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
            embed.add_field(
                name="Available Actions",
                value="• **Join Realm** - Request an invitation\n"
                      "• **Leave Realm** - Remove yourself from the realm\n"
                      "• **Check Status** - View your current status",
                inline=False
            )
            embed.set_footer(text="Minecraft Realm System")
            await interaction.followup.send(embed=embed, view=view)
            
        elif action == "admin":
            if not is_bot_manager(interaction.user.id):
                embed = discord.Embed(
                    title="❌ Admin Only",
                    description="Only bot managers can access admin features.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
                
            view = RealmAdminView(minecraft_realm_system)
            embed = discord.Embed(
                title="🛠️ Realm Administration",
                description="Manage realm invitations and members:",
                color=0x9b59b6
            )
            embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
            embed.add_field(
                name="Admin Functions",
                value="• **Pending Requests** - Review invitation requests\n"
                      "• **Member List** - View all realm members\n"
                      "• **Statistics** - View realm activity stats",
                inline=False
            )
            embed.set_footer(text="Minecraft Realm Administration")
            await interaction.followup.send(embed=embed, view=view)
            
        elif action == "status":
            config = minecraft_realm_system.get_realm_config(guild_id)
            stats = minecraft_realm_system.get_realm_stats(guild_id)
            
            if not config:
                embed = discord.Embed(
                    title="❌ Realm Not Configured",
                    description="No realm has been configured for this server. Use `/minecraft-realm configure` to set up a realm.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
                
            embed = discord.Embed(
                title=f"📊 {config['realm_name']} Status",
                description="Current realm configuration and statistics:",
                color=0x2ecc71
            )
            embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
            
            # Configuration info
            embed.add_field(
                name="⚙️ Configuration",
                value=f"**Max Players:** {config.get('max_players', 10)}\n"
                      f"**Realm Code:** {'Set' if config.get('realm_code') else 'Not provided'}\n"
                      f"**Verification Required:** {'Yes' if config.get('verification_required') else 'No'}\n"
                      f"**API Integration:** {'Enabled' if config.get('api_token') else 'Disabled'}\n"
                      f"**Auto-Invite:** {'Yes' if config.get('auto_invite') else 'No'}",
                inline=True
            )
            
            # Statistics
            embed.add_field(
                name="📈 Statistics",
                value=f"**Active Members:** {stats.get('active_members', 0)}\n"
                      f"**Pending Requests:** {stats.get('pending_invitations', 0)}\n"
                      f"**Total Removed:** {stats.get('removed_members', 0)}\n"
                      f"**Recent Activity:** {stats.get('recent_activity', 0)} (7 days)",
                inline=True
            )
            
            embed.set_footer(text="Minecraft Realm System")
            await interaction.followup.send(embed=embed)
            
    except Exception as e:
        logger.error(f"Error in minecraft-realm command: {e}")
        embed = discord.Embed(
            title="❌ Command Error",
            description="An error occurred while processing the command.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="realm-codes", description="Manage invitation codes for Minecraft realm (Bot Manager only)")
@app_commands.describe(
    action="Action to perform with invitation codes",
    max_uses="Maximum number of times the code can be used (default: 1)",
    expires_hours="How many hours until the code expires (default: 24)",
    code="Invitation code to deactivate"
)
@app_commands.choices(action=[
    app_commands.Choice(name="Generate - Create new code", value="generate"),
    app_commands.Choice(name="List - View all codes", value="list"),
    app_commands.Choice(name="Deactivate - Disable a code", value="deactivate")
])
async def realm_codes_command(interaction: discord.Interaction, action: str, max_uses: int = 1, expires_hours: int = 24, code: str = None):
    """Manage invitation codes for Minecraft realm"""
    # Check if user is bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can manage invitation codes.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    guild_id = interaction.guild_id
    if not guild_id:
        embed = discord.Embed(
            title="❌ Server Only",
            description="This command can only be used in a Discord server.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        if action == "generate":
            # Validate parameters
            if max_uses < 1 or max_uses > 100:
                embed = discord.Embed(
                    title="❌ Invalid Parameters",
                    description="Max uses must be between 1 and 100.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            if expires_hours < 1 or expires_hours > 8760:  # 1 year max
                embed = discord.Embed(
                    title="❌ Invalid Parameters",
                    description="Expiration must be between 1 hour and 8760 hours (1 year).",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Generate new code
            result = minecraft_realm_system.generate_invitation_code(guild_id, interaction.user.id, max_uses, expires_hours)
            
            if result['success']:
                embed = discord.Embed(
                    title="✅ Invitation Code Generated",
                    description=f"New invitation code created successfully!",
                    color=0x00ff00
                )
                embed.add_field(name="Code", value=f"`{result['code']}`", inline=True)
                embed.add_field(name="Max Uses", value=f"{result['max_uses']}", inline=True)
                embed.add_field(name="Expires", value=f"<t:{int(result['expires_at'].timestamp())}:R>", inline=True)
                embed.add_field(
                    name="Usage Instructions",
                    value="Users can enter this code in the realm invitation form for automatic approval.",
                    inline=False
                )
                embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
                embed.set_footer(text="Share this code with users who should get instant access")
            else:
                embed = discord.Embed(
                    title="❌ Generation Failed",
                    description=f"Failed to generate code: {result['error']}",
                    color=0xff0000
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        elif action == "list":
            # Get all codes for this guild
            codes = minecraft_realm_system.get_invitation_codes(guild_id, include_inactive=True)
            
            embed = discord.Embed(
                title="📋 Invitation Codes",
                description=f"All invitation codes for this server",
                color=0x0099ff
            )
            
            if not codes:
                embed.add_field(
                    name="No Codes Found",
                    value="No invitation codes have been generated yet.\nUse `/realm-codes generate` to create one.",
                    inline=False
                )
            else:
                active_codes = []
                inactive_codes = []
                
                for code_data in codes:
                    code_info = f"`{code_data['code']}` - {code_data['uses_remaining']}/{code_data['max_uses']} uses"
                    if code_data['expires_at']:
                        expires_at = datetime.fromisoformat(code_data['expires_at'])
                        code_info += f" (expires <t:{int(expires_at.timestamp())}:R>)"
                    
                    code_info += f" - Used {code_data['times_used']} times"
                    
                    if code_data['is_active'] and code_data['uses_remaining'] > 0:
                        if code_data['expires_at']:
                            expires_at = datetime.fromisoformat(code_data['expires_at'])
                            if datetime.now() < expires_at:
                                active_codes.append(code_info)
                            else:
                                inactive_codes.append(code_info + " (expired)")
                        else:
                            active_codes.append(code_info)
                    else:
                        inactive_codes.append(code_info + " (inactive)")
                
                if active_codes:
                    embed.add_field(
                        name="🟢 Active Codes",
                        value="\n".join(active_codes[:10]),  # Limit to 10 codes
                        inline=False
                    )
                
                if inactive_codes:
                    embed.add_field(
                        name="🔴 Inactive Codes",
                        value="\n".join(inactive_codes[:10]),  # Limit to 10 codes
                        inline=False
                    )
            
            embed.set_thumbnail(url="https://cdn.joincartel.org/wmremove-transformed-2.webp")
            embed.set_footer(text="Minecraft Realm Invitation Codes")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        elif action == "deactivate":
            if not code:
                embed = discord.Embed(
                    title="❌ Missing Code",
                    description="Please provide the invitation code to deactivate.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Deactivate the code
            success = minecraft_realm_system.deactivate_invitation_code(guild_id, code.strip().upper(), interaction.user.id)
            
            if success:
                embed = discord.Embed(
                    title="✅ Code Deactivated",
                    description=f"Invitation code `{code.strip().upper()}` has been deactivated.",
                    color=0x00ff00
                )
            else:
                embed = discord.Embed(
                    title="❌ Deactivation Failed",
                    description=f"Could not deactivate code `{code.strip().upper()}`. Code may not exist or is already inactive.",
                    color=0xff0000
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
    except Exception as e:
        logger.error(f"Error in realm-codes command: {e}")
        embed = discord.Embed(
            title="❌ Command Error",
            description="An error occurred while processing the command.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

# ==================== TELEGRAM USERNAME MONITORING ====================

@bot.tree.command(name="telegram-monitor", description="Monitor Telegram username availability and changes")
@app_commands.describe(
    action="Action to perform",
    username="Username to check or manage (optional)",
    channel="Channel for notifications (optional)"
)
@app_commands.choices(action=[
    app_commands.Choice(name="📊 Dashboard", value="dashboard"),
    app_commands.Choice(name="➕ Add Username", value="add"),
    app_commands.Choice(name="➖ Remove Username", value="remove"),
    app_commands.Choice(name="🔍 Check Username", value="check"),
    app_commands.Choice(name="🔧 Configure", value="configure"),
    app_commands.Choice(name="📝 History", value="history")
])
async def telegram_monitor(interaction: discord.Interaction, action: str, username: str = None, channel: discord.TextChannel = None):
    """Main Telegram username monitoring command"""
    try:
        # Check if user is bot manager for configuration actions
        if action in ["configure"] and not is_bot_manager(interaction.user.id):
            embed = discord.Embed(
                title="🔒 Access Denied",
                description="Only bot managers can configure Telegram monitoring.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Defer the interaction early to prevent timeout
        if not interaction.response.is_done():
            await interaction.response.defer()
        
        if action == "dashboard":
            # Show monitoring dashboard
            view = TelegramMonitorView(telegram_monitor)
            
            embed = discord.Embed(
                title="📱 Telegram Username Monitor",
                description="Monitor when Telegram usernames become available and track account changes",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            
            # Get quick stats
            stats = telegram_monitor.get_monitoring_stats(interaction.guild_id)
            
            embed.add_field(
                name="📊 Current Status",
                value=f"**Tracking:** {stats['tracked_count']} usernames\n**Available:** {stats['available_count']}\n**Monitoring:** {'🟢 Active' if telegram_monitor.monitoring_active else '🔴 Inactive'}",
                inline=True
            )
            
            embed.add_field(
                name="🔄 Recent Activity",
                value=f"**Changes (24h):** {stats['recent_changes']}\n**Check Interval:** 5 minutes",
                inline=True
            )
            
            embed.add_field(
                name="🎯 How It Works",
                value="• Add usernames to track\n• Get notified when they become available\n• Monitor account changes and swaps\n• View detailed change history",
                inline=False
            )
            
            embed.set_thumbnail(url="https://telegram.org/img/t_logo.png")
            embed.set_footer(text="Use the buttons below to manage monitoring")
            
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
        elif action == "add":
            if not username:
                embed = discord.Embed(
                    title="❌ Username Required",
                    description="Please provide a username to add to monitoring.\nUsage: `/telegram-monitor add username:@example`",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            username = username.lower().replace('@', '')
            
            # Validate username format
            if not username.replace('_', '').isalnum() or len(username) < 5:
                embed = discord.Embed(
                    title="❌ Invalid Username",
                    description="Username must be at least 5 characters and contain only letters, numbers, and underscores.",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Add to tracking
            success = telegram_monitor.add_username_to_track(
                username, 
                interaction.guild_id, 
                interaction.user.id
            )
            
            if success:
                # Check current status
                status_result = await telegram_monitor.check_username_availability(username)
                
                embed = discord.Embed(
                    title="✅ Username Added to Monitoring",
                    description=f"Now tracking **@{username}** for availability changes",
                    color=discord.Color.green(),
                    timestamp=discord.utils.utcnow()
                )
                
                status_color = "🟢" if status_result['status'] == 'available' else "🔴" if status_result['status'] == 'taken' else "⚪"
                embed.add_field(
                    name="Current Status",
                    value=f"{status_color} **{status_result['status'].title()}**",
                    inline=True
                )
                
                embed.add_field(
                    name="Confidence",
                    value=f"{status_result.get('confidence', 0):.0%}",
                    inline=True
                )
                
                if status_result['status'] == 'taken' and 'profile_data' in status_result:
                    profile = status_result['profile_data']
                    if profile.get('display_name'):
                        embed.add_field(
                            name="Profile Info",
                            value=f"**Name:** {profile['display_name']}\n**Type:** {'Channel' if profile.get('is_channel') else 'User/Group'}",
                            inline=False
                        )
                
                embed.set_thumbnail(url="https://telegram.org/img/t_logo.png")
                embed.set_footer(text="You'll receive notifications when this username becomes available")
                
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                embed = discord.Embed(
                    title="❌ Already Tracking",
                    description=f"Username **@{username}** is already being tracked for this server.",
                    color=discord.Color.orange()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
        
        elif action == "remove":
            if not username:
                embed = discord.Embed(
                    title="❌ Username Required",
                    description="Please provide a username to remove from monitoring.\nUsage: `/telegram-monitor remove username:@example`",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            username = username.lower().replace('@', '')
            
            success = telegram_monitor.remove_username_from_tracking(
                username, 
                interaction.guild_id
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Username Removed",
                    description=f"No longer monitoring **@{username}**",
                    color=discord.Color.green(),
                    timestamp=discord.utils.utcnow()
                )
                embed.set_thumbnail(url="https://telegram.org/img/t_logo.png")
                embed.set_footer(text="You will no longer receive notifications for this username")
                
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                embed = discord.Embed(
                    title="❌ Username Not Found",
                    description=f"Username **@{username}** is not being tracked.",
                    color=discord.Color.orange()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
        
        elif action == "check":
            if not username:
                embed = discord.Embed(
                    title="❌ Username Required",
                    description="Please provide a username to check.\nUsage: `/telegram-monitor check username:@example`",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            username = username.lower().replace('@', '')
            
            # Check username availability
            result = await telegram_monitor.check_username_availability(username)
            
            embed = discord.Embed(
                title=f"🔍 Username Check: @{username}",
                timestamp=discord.utils.utcnow()
            )
            
            if result['status'] == 'available':
                embed.color = discord.Color.green()
                embed.add_field(
                    name="Status",
                    value="🟢 **Available**",
                    inline=True
                )
            elif result['status'] == 'taken':
                embed.color = discord.Color.red()
                embed.add_field(
                    name="Status",
                    value="🔴 **Taken**",
                    inline=True
                )
            else:
                embed.color = discord.Color.orange()
                embed.add_field(
                    name="Status",
                    value="⚪ **Unknown**",
                    inline=True
                )
            
            embed.add_field(
                name="Confidence",
                value=f"{result.get('confidence', 0):.0%}",
                inline=True
            )
            
            embed.add_field(
                name="Method",
                value=result.get('method', 'unknown'),
                inline=True
            )
            
            if result['status'] == 'taken' and 'profile_data' in result:
                profile = result['profile_data']
                if profile.get('display_name'):
                    embed.add_field(
                        name="Profile Info",
                        value=f"**Name:** {profile['display_name']}\n**Type:** {'Channel' if profile.get('is_channel') else 'User/Group'}",
                        inline=False
                    )
            
            embed.set_thumbnail(url="https://telegram.org/img/t_logo.png")
            embed.set_footer(text=f"Checked at {discord.utils.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
        
        elif action == "configure":
            if not channel:
                embed = discord.Embed(
                    title="❌ Channel Required",
                    description="Please specify a channel for notifications.\nUsage: `/telegram-monitor configure channel:#updates`",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Configure monitoring
            notification_types = ['available', 'taken', 'profile_changes']
            success = telegram_monitor.configure_guild_monitoring(
                interaction.guild_id,
                channel.id,
                notification_types,
                interaction.user.id
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Monitoring Configured",
                    description="Telegram username monitoring has been configured successfully",
                    color=discord.Color.green(),
                    timestamp=discord.utils.utcnow()
                )
                
                embed.add_field(
                    name="📺 Notification Channel",
                    value=channel.mention,
                    inline=False
                )
                
                embed.add_field(
                    name="🔔 Notification Types",
                    value="• Username becomes available\n• Username becomes taken\n• Profile changes detected",
                    inline=False
                )
                
                embed.set_thumbnail(url="https://telegram.org/img/t_logo.png")
                embed.set_footer(text="Monitoring system is now active")
                
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                embed = discord.Embed(
                    title="❌ Configuration Failed",
                    description="Failed to configure monitoring. Please try again.",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
        
        elif action == "history":
            if not username:
                embed = discord.Embed(
                    title="❌ Username Required",
                    description="Please provide a username to check history.\nUsage: `/telegram-monitor history username:@example`",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            username = username.lower().replace('@', '')
            
            # Get username history
            history = telegram_monitor.get_username_history(username)
            
            embed = discord.Embed(
                title=f"📈 Change History for @{username}",
                description=f"Showing recent changes for **@{username}**",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            
            if not history:
                embed.add_field(
                    name="No History Found",
                    value="No change history found for this username.\nIt may not be tracked or have no recorded changes.",
                    inline=False
                )
            else:
                # Show recent changes
                recent_changes = history[:5]
                
                for i, change in enumerate(recent_changes, 1):
                    change_time = datetime.fromisoformat(change['change_timestamp'].replace('Z', '+00:00'))
                    time_str = change_time.strftime('%Y-%m-%d %H:%M UTC')
                    
                    change_type = change['change_type']
                    method = change['detected_method']
                    
                    # Format change description
                    if change_type == 'became_available':
                        desc = "🟢 **Became Available**"
                    elif change_type == 'became_taken':
                        desc = "🔴 **Became Taken**"
                    else:
                        desc = f"🔄 **{change_type.replace('_', ' ').title()}**"
                    
                    embed.add_field(
                        name=f"#{i} - {time_str}",
                        value=f"{desc}\n*Method: {method}*",
                        inline=True
                    )
            
            embed.set_thumbnail(url="https://telegram.org/img/t_logo.png")
            embed.set_footer(text=f"Showing {min(len(history), 5)} most recent changes")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
        
    except discord.InteractionResponded:
        logger.debug("Telegram monitor interaction already responded to")
        return
    except discord.NotFound:
        logger.warning("Telegram monitor interaction not found (timeout)")
        return
    except Exception as e:
        logger.error(f"Error in telegram-monitor command: {e}")
        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
            
            embed = discord.Embed(
                title="❌ Error",
                description="An error occurred while processing the Telegram monitor command.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as response_error:
            logger.error(f"Failed to send error response for telegram-monitor: {response_error}")

@bot.tree.command(name="status", description="Check your current verification status")
async def slash_status(interaction: discord.Interaction):
    """Slash command version of status"""
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    try:
        await interaction.response.defer(ephemeral=True)
        
        # Validate guild and user context
        if not interaction.guild:
            await interaction.followup.send("This command can only be used in a server.", ephemeral=True)
            return
            
        # Get comprehensive verification status with validated data
        status_data = check_user_verification_status(
            interaction.user.id, 
            interaction.guild.id, 
            list(interaction.guild.roles)
        )
        
        user_data = status_data['user_data']
        code_data = status_data['code_data']
        guild_org = status_data['guild_org']
        guild_role = status_data['guild_role']
        is_verified = status_data['is_verified_in_db']
        has_pending_code = status_data['has_pending_code']
        role = status_data['role_object']
        has_role = role and role in interaction.user.roles
        
        # If user is fully verified, show their status
        if user_data and has_role:
            embed = discord.Embed(
                title="✅ Verification Status",
                description="You are currently verified!",
                color=discord.Color.green()
            )
            embed.add_field(name="Star Citizen Handle", value=f"`{user_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{user_data['organization']}`", inline=True)
            embed.add_field(name="Verified Since", value=user_data['verified_at_timestamp'], inline=False)
            embed.add_field(name="Role Status", value=f"✅ {guild_role}", inline=True)
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Check for pending verification code
        elif code_data:
            embed = discord.Embed(
                title="🔄 Verification In Progress",
                description=f"You have a pending verification for **{guild_org}**",
                color=discord.Color.orange()
            )
            embed.add_field(name="SC Handle", value=f"`{code_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
            embed.add_field(name="Code Status", value=f"Generated: {code_data['created_timestamp']}\nExpires: {code_data['expires_timestamp']}", inline=False)
            
            # Check if user mistakenly has role without being verified
            if has_role:
                embed.add_field(
                    name="⚠️ Role Issue",
                    value=f"You have the {guild_role} role but aren't verified. Complete verification or contact an admin.",
                    inline=False
                )
            
            embed.add_field(
                name="Next Steps",
                value=f"1. Add your verification code to your SC profile bio/signature\n2. Use the complete verification button\n3. Use `/generate_code` to get a new code if needed",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Handle remaining cases after early returns
        elif user_data and not has_role:
            # User is in database but missing role
            
            embed = discord.Embed(
                title="⚠️ Verification Issue",
                description="You are verified in the database but missing the required role.",
                color=discord.Color.orange()
            )
            embed.add_field(name="Star Citizen Handle", value=f"`{user_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{user_data['organization']}`", inline=True)
            embed.add_field(name="Verified Since", value=user_data['verified_at_timestamp'], inline=False)
            embed.add_field(name="Role Status", value=f"⚠️ Missing role: {guild_role}", inline=True)
            embed.add_field(
                name="Action Required",
                value="Contact an administrator to get the verified role assigned.",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
            
        else:
            # User is not verified and has no pending code
            embed = discord.Embed(
                title="❌ Not Verified",
                description=f"You are not verified for **{guild_org}**",
                color=discord.Color.red()
            )
            embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
            embed.add_field(name="Target Role", value=f"`{guild_role}`", inline=True)
            
            # Check if user mistakenly has role without being verified
            if has_role:
                embed.add_field(
                    name="⚠️ Role Issue",
                    value=f"You have the {guild_role} role but aren't verified. This will be corrected - please verify properly.",
                    inline=False
                )
                embed.color = discord.Color.orange()
                embed.title = "⚠️ Unverified (Role Inconsistency)"
            
            embed.add_field(
                name="How to Verify",
                value="1. Use `/generate_code <your_sc_handle>` to start\n2. Add the code to your SC profile bio/signature\n3. Use the complete verification button",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except discord.NotFound:
        logger.warning(f"Interaction expired for status command from {interaction.user}")
    except Exception as e:
        logger.error(f"Error in status command for {interaction.user}: {str(e)}")
        try:
            embed = discord.Embed(
                title="❌ Error",
                description="An error occurred while checking your status. Please try again.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except:
            pass

# Setup slash command removed as requested

@bot.tree.command(name="setorg", description="Set the Star Citizen organization (Admin only)")
@app_commands.describe(org_name="Name of the Star Citizen organization")
@app_commands.default_permissions(administrator=True)
async def slash_setorg(interaction: discord.Interaction, org_name: str):
    """Slash command version of setorg"""
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    await interaction.response.defer()
    
    org_name = org_name.strip()
    
    # Save to guild configuration database
    success = guild_config_db.set_organization(interaction.guild.id, org_name)
    
    if success:
        # Update the config for current session
        config.SC_ORGANIZATION = org_name
        
        embed = discord.Embed(
            title="✅ Organization Set",
            description=f"Star Citizen organization has been set to: `{org_name}`\n\n💾 This setting will persist across bot restarts.",
            color=discord.Color.green()
        )
        embed.add_field(
            name="Next Steps",
            value="Users can now verify their membership using:\n1. `/generate_code <sc_handle>` to get a verification code\n2. Add the code to their SC profile bio/signature\n3. `/check_code` or with the complete verification button to finish verification",
            inline=False
        )
        
        logger.info(f"Organization set to {org_name} by {interaction.user}")
        await interaction.followup.send(embed=embed)
    else:
        embed = discord.Embed(
            title="❌ Error",
            description="Failed to save organization setting. Please try again.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed)

# Removed duplicate setup-minecraft-automation command

@bot.tree.command(name="setrole", description="Set the verified role (Admin only)")
@app_commands.describe(role="Role to assign to verified users")
@app_commands.default_permissions(administrator=True)
async def slash_setrole(interaction: discord.Interaction, role: discord.Role):
    """Slash command version of setrole"""
    # Check license enforcement first
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    # Pre-validate inputs to catch errors early
    if not role:
        await interaction.response.send_message("❌ Invalid role provided.", ephemeral=True)
        return
        
    # Check if guild_config_db is available
    if not guild_config_db:
        await interaction.response.send_message("❌ Database not available. Please try again later.", ephemeral=True)
        return
        
    # Defer after validation to prevent timeouts
    await interaction.response.defer()
    
    try:
        role_name = role.name
        
        # Save to guild configuration database
        success = guild_config_db.set_verified_role(interaction.guild.id, role_name)
        
        if success:
            # Update the config for current session
            config.VERIFIED_ROLE_NAME = role_name
            
            embed = discord.Embed(
                title="✅ Verified Role Set",
                description=f"Verified role has been set to: {role.mention}\n\n💾 This setting will persist across bot restarts.",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Role Details",
                value=f"**Name:** {role.name}\n**ID:** `{role.id}`\n**Color:** {role.color}\n**Position:** {role.position}",
                inline=False
            )
            embed.add_field(
                name="What happens next?",
                value="• Users who verify will automatically receive this role\n• Existing verified users can re-verify to get the new role\n• Use `/setup` if you need to adjust role permissions",
                inline=False
            )
            
            logger.info(f"Verified role set to {role_name} by {interaction.user}")
            await interaction.followup.send(embed=embed)
        else:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to save verified role setting. Please try again.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed)
            
    except Exception as e:
        logger.error(f"Error in setrole command: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while setting the role. Please try again.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed)

@bot.tree.command(name="setlogchannel", description="Set the verification logs channel (Admin only)")
@app_commands.describe(channel="Channel where verification logs will be sent")
@app_commands.default_permissions(administrator=True)
async def slash_setlogchannel(interaction: discord.Interaction, channel: discord.TextChannel):
    """Slash command to set the verification logs channel"""
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    await interaction.response.defer()
    
    # Save to guild configuration database
    success = guild_config_db.set_log_channel(interaction.guild.id, channel.id)
    
    if success:
        embed = discord.Embed(
            title="✅ Log Channel Set",
            description=f"Verification logs will now be sent to {channel.mention}\n\n💾 This setting will persist across bot restarts.",
            color=discord.Color.green()
        )
        embed.add_field(
            name="What gets logged?",
            value="• Successful verifications\n• User profile information\n• Organization membership confirmation",
            inline=False
        )
        
        logger.info(f"Log channel set to {channel.name} ({channel.id}) by {interaction.user}")
        await interaction.followup.send(embed=embed)
    else:
        embed = discord.Embed(
            title="❌ Error",
            description="Failed to save log channel setting. Please try again.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed)

@bot.tree.command(name="setupdateschannel", description="Set the Star Citizen updates channel (Admin only)")
@app_commands.describe(channel="Channel where Star Citizen status updates will be sent")
@app_commands.default_permissions(administrator=True)
async def slash_setupdateschannel(interaction: discord.Interaction, channel: discord.TextChannel):
    """Slash command to set the updates channel using channel selector"""
    try:
        # Acknowledge interaction immediately to prevent timeout
        await interaction.response.defer()
        
        # Check license enforcement after acknowledgment
        licensed, license_embed, license_view = check_license_status(interaction)
        if not licensed:
            if license_embed:
                await interaction.followup.send(embed=license_embed, ephemeral=True)
            return
        
        # Validate channel permissions
        if not channel.permissions_for(interaction.guild.me).send_messages:
            embed = discord.Embed(
                title="❌ Permission Error",
                description=f"I don't have permission to send messages in {channel.mention}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed)
            return
        
        # Save to guild configuration database
        success = guild_config_db.set_updates_channel(interaction.guild.id, channel.id)
        
        if success:
            embed = discord.Embed(
                title="✅ Updates Channel Set",
                description=f"Star Citizen status updates will now be sent to {channel.mention}",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Channel Details",
                value=f"**Name:** {channel.name}\n**ID:** `{channel.id}`\n**Server:** {channel.guild.name}",
                inline=False
            )
            embed.add_field(
                name="What gets sent here?",
                value="• Star Citizen service status updates\n• Incident notifications and resolutions\n• Maintenance schedules and announcements\n• Critical system alerts",
                inline=False
            )
            
            logger.info(f"Updates channel set to {channel.name} ({channel.id}) by {interaction.user}")
            await interaction.followup.send(embed=embed)
            
            # Send initial status update to the new channel with comprehensive monitoring
            try:
                # Create new status monitor instance if needed
                from utils.status_monitor import SCStatusMonitor
                temp_monitor = SCStatusMonitor(bot, guild_config_db)
                
                # Fetch current status data to validate it works
                status_data = await temp_monitor.fetch_status_data()
                if status_data:
                    # Send comprehensive initial status report with enhanced data
                    embed = await temp_monitor.create_comprehensive_status_embed(interaction.guild.id, status_data)
                    if embed:
                        # Set outage image for status reports
                        embed.set_image(url="https://i.ibb.co/4nBr27ML/BCIch-L0-jpg.webp")
                        await channel.send(embed=embed)
                        logger.info(f"Sent comprehensive initial status report to {channel.name} in {interaction.guild.name}")
                        
                        # Also send a setup confirmation message with API information
                        setup_embed = discord.Embed(
                            title="🚀 Star Citizen Status Monitoring Active",
                            description="Real-time monitoring of Star Citizen services and infrastructure.",
                            color=0x00ff00
                        )
                        
                        # Add current API status information
                        api_info = await temp_monitor.get_api_status_info()
                        if api_info:
                            setup_embed.add_field(
                                name="📡 Data Sources",
                                value=api_info,
                                inline=True
                            )
                        
                        setup_embed.add_field(
                            name="📊 Monitored Services",
                            value="• RSI Website & Authentication\n• Game Services & Servers\n• Platform & Account System\n• Electronic Access & Store\n• Spectrum Community Platform",
                            inline=True
                        )
                        setup_embed.add_field(
                            name="🔄 Monitoring Details",
                            value="• Checks every 2 minutes\n• Real-time incident alerts\n• Service degradation warnings\n• Maintenance notifications\n• Performance metrics",
                            inline=False
                        )
                        
                        # Add current system health summary
                        health_summary = await temp_monitor.get_system_health_summary(status_data)
                        if health_summary:
                            setup_embed.add_field(
                                name="🎯 Current System Health",
                                value=health_summary,
                                inline=False
                            )
                        
                        setup_embed.set_footer(text="Powered by RSI Status API and StarCitizen-API.com")
                        await channel.send(embed=setup_embed)
                    else:
                        # Send basic status if embed creation fails
                        await channel.send("✅ **Star Citizen Status Monitoring Activated**\n\nThis channel will receive real-time updates about Star Citizen service status, incidents, and announcements.")
                        
                    logger.info(f"Sent initial status monitoring setup to {channel.name} in {interaction.guild.name}")
                else:
                    logger.warning("Could not fetch status data for initial update - API may be unavailable")
                    # Send notification about monitoring setup even if initial fetch fails
                    await channel.send("⚠️ **Status Monitoring Setup Complete**\n\nMonitoring is active but initial status fetch failed. Updates will be posted here when services are available.")
                    
            except Exception as e:
                logger.error(f"Failed to send initial status update: {type(e).__name__}: {e}")
                # Send basic confirmation even if status fetch fails
                try:
                    await channel.send("✅ **Updates Channel Configured**\n\nStar Citizen status updates will be posted here. Monitoring is active.")
                except Exception as fallback_error:
                    logger.error(f"Failed to send fallback message: {fallback_error}")
            finally:
                # Ensure session cleanup for temporary monitor
                try:
                    if 'temp_monitor' in locals() and temp_monitor.session and not temp_monitor.session.closed:
                        await temp_monitor.session.close()
                        logger.debug("Cleaned up temporary monitor session")
                except Exception as cleanup_error:
                    logger.error(f"Error cleaning up temporary monitor session: {cleanup_error}")
        else:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to save updates channel setting. Please try again.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed)
            
    except Exception as e:
        logger.error(f"Error in setupdateschannel command: {type(e).__name__}: {e}")
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while setting up the updates channel.", ephemeral=True)
            else:
                await interaction.followup.send("❌ An error occurred while setting up the updates channel.", ephemeral=True)
        except Exception as response_error:
            logger.error(f"Failed to send error response: {response_error}")
            
    except Exception as e:
        logger.error(f"Error setting updates channel: {e}")
        embed = discord.Embed(
            title="❌ Unexpected Error",
            description="An unexpected error occurred while setting the updates channel.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed)

@bot.tree.command(name="listverified", description="List all verified users (Admin only)")
@app_commands.default_permissions(administrator=True)
async def slash_listverified(interaction: discord.Interaction):
    """Slash command version of listverified"""
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    await interaction.response.defer()
    
    verified_users = db.get_all_verified_users()
    
    if not verified_users:
        embed = discord.Embed(
            title="📋 Verified Users",
            description="No verified users found.",
            color=discord.Color.blue()
        )
        await interaction.followup.send(embed=embed)
        return

    embed = discord.Embed(
        title="📋 Verified Users",
        description=f"Total verified users: {len(verified_users)}",
        color=discord.Color.blue()
    )

    for i, user_data in enumerate(verified_users[:10]):  # Limit to first 10 users
        try:
            discord_user = bot.get_user(user_data['discord_id'])
            username = discord_user.display_name if discord_user else f"User ID: {user_data['discord_id']}"
            embed.add_field(
                name=f"{i+1}. {username}",
                value=f"SC Handle: `{user_data['sc_handle']}`\nVerified: <t:{int(user_data['verified_at'].timestamp())}:R>",
                inline=False
            )
        except Exception:
            continue

    if len(verified_users) > 10:
        embed.set_footer(text=f"Showing first 10 of {len(verified_users)} verified users")

    await interaction.followup.send(embed=embed)

@bot.tree.command(name="wipe_verifications", description="Wipe all verifications from database (Admin only - DANGER)")
@app_commands.default_permissions(administrator=True)
async def slash_wipe_verifications(interaction: discord.Interaction):
    """Admin command to wipe all verifications with confirmation"""
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    try:
        await interaction.response.defer(ephemeral=True)
    except discord.NotFound:
        logger.warning(f"Interaction expired for wipe_verifications from {interaction.user}")
        return
    except Exception as e:
        logger.error(f"Error deferring wipe_verifications interaction: {e}")
        return
    
    # Get current verification count
    all_users = db.get_all_verified_users()
    verification_count = len(all_users)
    
    if verification_count == 0:
        embed = discord.Embed(
            title="🗑️ No Verifications Found",
            description="There are no verifications in the database to wipe.",
            color=discord.Color.orange()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    # Create warning embed
    embed = discord.Embed(
        title="⚠️ DANGER: Wipe All Verifications",
        description=f"**This action will permanently delete ALL {verification_count} verifications from the database.**",
        color=discord.Color.red()
    )
    
    embed.add_field(
        name="⚠️ Warning",
        value="• This action is **IRREVERSIBLE**\n• All verified users will lose their status\n• All verification codes will be deleted\n• Users will need to re-verify from scratch",
        inline=False
    )
    
    embed.add_field(
        name="📊 Current Data",
        value=f"• **{verification_count}** verified users\n• All verification codes\n• All verification history",
        inline=False
    )
    
    embed.set_footer(text="Only proceed if you are absolutely certain you want to delete all data")
    
    # Create confirmation view
    view = WipeConfirmationView()
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

@bot.tree.command(name="botinfo", description="Display bot information and configuration")
async def slash_botinfo(interaction: discord.Interaction):
    """Slash command version of botinfo"""
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    await interaction.response.defer()
    
    # Get guild-specific settings
    guild_org = get_guild_organization(interaction.guild.id)
    guild_role = get_guild_verified_role(interaction.guild.id)
    
    # Check if verified role exists
    role_exists = discord.utils.get(interaction.guild.roles, name=guild_role) is not None
    
    embed = discord.Embed(
        title="🤖 Star Citizen Verification Bot",
        description="Bot for verifying Star Citizen organization membership",
        color=discord.Color.blue()
    )
    embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
    embed.add_field(name="Verified Role", value=f"`{guild_role}` {'✅' if role_exists else '❌'}", inline=True)
    embed.add_field(name="Total Verified", value=f"`{len(db.get_all_verified_users())}`", inline=True)
    
    # User Commands
    embed.add_field(
        name="👤 User Commands",
        value="• `/generate_code <handle>` - Generate verification code\n• `/check_code` - Complete profile verification\n• `/unverify` - Remove verification\n• `/status` - Check verification status\n• `/profile <handle>` - View Star Citizen profile\n• `/help` - Show detailed help information",
        inline=False
    )
    
    # Admin Commands (shown to all for transparency)
    embed.add_field(
        name="⚙️ Admin Commands",
        value="• `/setup` - Setup server with required roles\n• `/setorg <organization>` - Set Star Citizen organization\n• `/setrole <role>` - Set verified role name\n• `/setlogchannel <channel>` - Set verification logs channel\n• `/setupdateschannel <channel>` - Set SC status updates channel\n• `/listverified` - List all verified users\n• `/verification_panel` - Send verification panel with button\n• `/wipe_verifications` - Wipe all verifications (DANGER)\n• `/botinfo` - Display this information\n• `/botstatus` - Show bot system status\n• `/scstatus` - Send current Star Citizen status",
        inline=False
    )
    
    # Current Process Information
    embed.add_field(
        name="🔄 Process",
        value="1. Use `/generate_code <handle>` to get a verification code\n2. Add the code to your SC profile biography\n3. Use `/check_code` to complete verification\n4. Receive the verified role automatically",
        inline=False
    )
    
    if not role_exists:
        embed.add_field(
            name="⚠️ Setup Required",
            value="Run `/setup` to create the verified role.",
            inline=False
        )

    await interaction.followup.send(embed=embed)

@bot.tree.command(name="help", description="Display help information for commands")
@app_commands.describe(command_name="Specific command to get help for (optional)")
async def slash_help(interaction: discord.Interaction, command_name: str = ""):
    """Slash command version of help"""
    await interaction.response.defer(ephemeral=True)
    
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.followup.send(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.followup.send(embed=license_embed, ephemeral=True)
        return
    
    if not command_name:
        embed = discord.Embed(
            title="🤖 Star Citizen Verification Bot - Help",
            description="Available slash commands:",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="🔍 User Commands",
            value="• `/generate_code <handle>` - Generate verification code\n• `/check_code` - Complete profile verification\n• `/unverify` - Remove verification\n• `/status` - Check verification status\n• `/profile <handle>` - View Star Citizen profile\n• `/botinfo` - View bot information",
            inline=False
        )
        
        if interaction.user.guild_permissions.administrator:
            embed.add_field(
                name="⚙️ Admin Commands",
                value="• `/setup` - Setup server roles\n• `/setorg <name>` - Set organization\n• `/setrole <name>` - Set verified role\n• `/setlogchannel <channel>` - Set verification log channel\n• `/listverified` - List verified users",
                inline=False
            )
        
        embed.add_field(
            name="🚀 New Verification Process",
            value="1. Admin runs `/setup` to create roles\n2. Admin runs `/setorg <organization_name>`\n3. Users run `/generate_code <sc_handle>` to get a verification code\n4. Users add the code to their Star Citizen profile biography\n5. Users run `/check_code` or with the complete verification button to finish",
            inline=False
        )
        
    else:
        # Detailed help for specific commands
        command_help = {

            "setup": {
                "title": "Setup Command (Admin Only)",
                "usage": "`/setup`",
                "description": "Creates the verified role on the server. Required before users can be verified.",
                "example": "`/setup`"
            },
            "setorg": {
                "title": "Set Organization Command (Admin Only)",
                "usage": "`/setorg <organization_name>`",
                "description": "Sets the Star Citizen organization to verify against.",
                "example": "`/setorg Test Squadron`"
            }
        }
        
        if command_name.lower() in command_help:
            help_info = command_help[command_name.lower()]
            embed = discord.Embed(
                title=f"📖 {help_info['title']}",
                description=help_info['description'],
                color=discord.Color.blue()
            )
            embed.add_field(name="Usage", value=help_info['usage'], inline=False)
            embed.add_field(name="Example", value=help_info['example'], inline=False)
        else:
            embed = discord.Embed(
                title="❌ Command Not Found",
                description=f"No help available for command `{command_name}`.\nUse `/help` to see all available commands.",
                color=discord.Color.red()
            )
    
    await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="generate_code", description="Generate a verification code to add to your Star Citizen profile")
@app_commands.describe(sc_handle="Your Star Citizen handle")
async def slash_generate_code(interaction: discord.Interaction, sc_handle: str):
    """Generate a unique verification code for profile verification"""
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    try:
        await interaction.response.defer(ephemeral=True)
    except discord.NotFound:
        return
    
    # Check if user is already verified
    existing_user = db.get_verified_user(interaction.user.id)
    if existing_user:
        embed = discord.Embed(
            title="⚠️ Already Verified",
            description=f"You are already verified with handle `{existing_user['sc_handle']}`.\nUse `/unverify` first if you want to change your handle.",
            color=discord.Color.orange()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    # Check if SC handle is already used by someone else
    existing_handle = db.get_verified_user_by_handle(sc_handle)
    if existing_handle:
        embed = discord.Embed(
            title="❌ Handle Already Used",
            description=f"The handle `{sc_handle}` is already verified by another user.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    # Generate a globally unique verification code with retry logic for this specific user
    # The database will automatically remove any existing codes for this user
    verification_code = None
    max_attempts = 10
    user_id = interaction.user.id
    
    # Log if user has existing code that will be replaced
    existing_code = db.get_verification_code(user_id)
    if existing_code:
        logger.info(f"User {user_id} has existing code for handle {existing_code['sc_handle']}, will replace with new code for {sc_handle}")
    
    for retry in range(max_attempts):
        candidate_code = f"CARTEL-{''.join(random.choices(string.digits, k=10))}"
        success = db.create_verification_code(user_id, sc_handle, candidate_code)
        
        if success:
            verification_code = candidate_code
            logger.info(f"Generated unique verification code {candidate_code} for user {user_id}")
            break
        else:
            logger.warning(f"Code generation failed for user {user_id} - code {candidate_code} already exists")
    
    if not verification_code:
        embed = discord.Embed(
            title="❌ Error",
            description="Failed to generate unique verification code. Please try again in a moment.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    # Get the profile URL
    profile_url = await verifier.get_citizen_profile_url(sc_handle)
    
    embed = discord.Embed(
        title="🔢 Verification Code Generated",
        description=f"Your unique verification code for handle `{sc_handle}` is:",
        color=discord.Color.blue()
    )
    
    embed.add_field(
        name="📋 Your Verification Code",
        value=f"```{verification_code}```",
        inline=False
    )
    
    embed.add_field(
        name="📝 Instructions",
        value=f"1. Go to your Star Citizen profile: [Click Here]({profile_url})\n"
              f"2. Edit your profile and add the code `{verification_code}` to your **short bio** or **signature**\n"
              f"3. Save your profile changes\n"
              f"4. Click the button below to complete verification",
        inline=False
    )
    
    embed.add_field(
        name="⏰ Important",
        value="• This code expires in 24 hours\n• Add the code to your short bio or signature section\n• The code must be visible in your public profile",
        inline=False
    )
    
    embed.set_footer(text="Keep this code private - only share it in your SC profile bio")
    
    # Add complete verification button
    view = CompleteVerificationView(sc_handle)
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)
    
    logger.info(f"Generated verification code for {interaction.user} ({interaction.user.id}) with SC handle {sc_handle}")

# =============================================
# CRYPTOCURRENCY WALLET SYSTEM COMMANDS
# =============================================

@bot.tree.command(name="wallet-dashboard", description="Access your cryptocurrency wallet dashboard")
async def slash_wallet_dashboard(interaction: discord.Interaction):
    """Main cryptocurrency wallet dashboard"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    if not crypto_wallet_system:
        embed = discord.Embed(
            title="❌ System Unavailable",
            description="The cryptocurrency wallet system is currently unavailable.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    embed = discord.Embed(
        title="💎 Cryptocurrency Wallet Dashboard",
        description="Manage your real Bitcoin and Ethereum wallets",
        color=0xffd700
    )
    
    embed.add_field(
        name="🛡️ Security Notice",
        value="• These are real cryptocurrency wallets\n"
              "• You have full control of your private keys\n"
              "• Private keys are encrypted and stored securely\n"
              "• Never share your private keys with anyone",
        inline=False
    )
    
    embed.add_field(
        name="🔧 Available Actions",
        value="• Create Bitcoin or Ethereum wallets\n"
              "• View wallet statistics and balances\n"
              "• Refresh balances from blockchain\n"
              "• Access private keys securely via DM",
        inline=False
    )
    
    embed.set_footer(text="Use buttons below to manage your wallets")
    
    view = WalletDashboardView(crypto_wallet_system)
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

@bot.tree.command(name="wallet-private-keys", description="Access your wallet private keys securely")
async def slash_wallet_private_keys(interaction: discord.Interaction):
    """Secure private key access interface"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    if not crypto_wallet_system:
        embed = discord.Embed(
            title="❌ System Unavailable",
            description="The cryptocurrency wallet system is currently unavailable.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    embed = discord.Embed(
        title="🔐 Private Key Access",
        description="**⚠️ CRITICAL SECURITY WARNING ⚠️**\n\n"
                   "You are about to access your cryptocurrency private keys.\n"
                   "These keys give COMPLETE CONTROL over your wallets!",
        color=0xff0000
    )
    
    embed.add_field(
        name="🛡️ Security Guidelines",
        value="• Private keys will be sent via DM only\n"
              "• Messages auto-delete after 5 minutes\n"
              "• Never share keys with anyone\n"
              "• Store keys securely offline\n"
              "• Anyone with your keys can steal your crypto",
        inline=False
    )
    
    embed.add_field(
        name="🔑 Available Keys",
        value="• Bitcoin wallet private key\n"
              "• Ethereum wallet private key",
        inline=False
    )
    
    view = PrivateKeyAccessView(crypto_wallet_system, bot)
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

@bot.tree.command(name="wallet-transactions", description="View your wallet transaction history")
async def slash_wallet_transactions(interaction: discord.Interaction):
    """View wallet transaction history and addresses"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    if not crypto_wallet_system:
        embed = discord.Embed(
            title="❌ System Unavailable",
            description="The cryptocurrency wallet system is currently unavailable.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    embed = discord.Embed(
        title="📊 Wallet Transaction Management",
        description="View your transaction history and wallet addresses",
        color=0x0099ff
    )
    
    embed.add_field(
        name="📋 Available Information",
        value="• Recent transaction history\n"
              "• Wallet deposit addresses\n"
              "• Transaction status and confirmations\n"
              "• Balance information",
        inline=False
    )
    
    view = WalletTransactionView(crypto_wallet_system)
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

@bot.tree.command(name="wallet-deposit", description="Get your cryptocurrency deposit addresses")
async def slash_wallet_deposit(interaction: discord.Interaction):
    """Get deposit addresses for cryptocurrency wallets"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    if not crypto_wallet_system:
        embed = discord.Embed(
            title="❌ System Unavailable",
            description="The cryptocurrency wallet system is currently unavailable.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    stats = crypto_wallet_system.get_wallet_statistics(interaction.user.id)
    
    embed = discord.Embed(
        title="💰 Cryptocurrency Deposit Addresses",
        description="Use these addresses to receive cryptocurrency deposits",
        color=0x00ff00
    )
    
    if not stats['wallets']:
        embed.description = "You don't have any wallets yet. Use `/wallet-dashboard` to create wallets first."
        embed.color = 0xffaa00
    else:
        for wallet in stats['wallets']:
            embed.add_field(
                name=f"{wallet['currency'].upper()} Deposit Address",
                value=f"`{wallet['address']}`\n"
                      f"Current Balance: {wallet['balance']:.8f} {wallet['currency'].upper()}",
                inline=False
            )
        
        embed.add_field(
            name="⚠️ Important Security Information",
            value="• These are your DEPOSIT addresses - safe to share\n"
                  "• Double-check addresses before sending funds\n"
                  "• These are real wallets on live blockchain networks\n"
                  "• Never share your private keys\n"
                  "• Transactions are irreversible",
            inline=False
        )
    
    await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="wallet-balance", description="Check your cryptocurrency wallet balances")
async def slash_wallet_balance(interaction: discord.Interaction):
    """Check current wallet balances"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    if not crypto_wallet_system:
        embed = discord.Embed(
            title="❌ System Unavailable",
            description="The cryptocurrency wallet system is currently unavailable.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    stats = crypto_wallet_system.get_wallet_statistics(interaction.user.id)
    
    embed = discord.Embed(
        title="💳 Wallet Balance Summary",
        color=0x00ff00
    )
    
    if not stats['wallets']:
        embed.description = "You don't have any wallets yet. Use `/wallet-dashboard` to create wallets first."
        embed.color = 0xffaa00
    else:
        total_value_info = "Balances shown are live from blockchain networks"
        
        for wallet in stats['wallets']:
            embed.add_field(
                name=f"{wallet['currency'].upper()} Balance",
                value=f"**{wallet['balance']:.8f} {wallet['currency'].upper()}**\n"
                      f"Address: `{wallet['address'][:20]}...`",
                inline=True
            )
        
        embed.add_field(
            name="📊 Wallet Overview",
            value=f"Total Wallets: {len(stats['wallets'])}\n"
                  f"Total Transactions: {stats['total_transactions']}\n"
                  f"Currencies: {', '.join([w['currency'].upper() for w in stats['wallets']])}",
            inline=False
        )
        
        embed.set_footer(text="Use /wallet-dashboard to refresh balances from blockchain")
    
    await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="drug-info", description="Look up educational drug information and harm reduction resources")
@app_commands.describe(substance="Name of substance to look up (e.g., alcohol, caffeine, nicotine)")
async def slash_drug_info(interaction: discord.Interaction, substance: str):
    """Educational drug information lookup for harm reduction"""
    await interaction.response.defer()
    
    try:
        # Search for drug information
        drug_info = await drug_info_system.search_drug_info(substance)
        
        # Create embed with information
        embed = drug_info_system.create_info_embed(substance, drug_info)
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Error in drug info lookup: {e}")
        
        error_embed = discord.Embed(
            title="❌ Information Unavailable",
            description="Unable to retrieve drug information at this time. Please try again later.",
            color=0xff0000
        )
        
        error_embed.add_field(
            name="📞 Resources",
            value="• SAMHSA National Helpline: 1-800-662-4357\n"
                  "• Crisis Text Line: Text HOME to 741741\n"
                  "• Poison Control: 1-800-222-1222",
            inline=False
        )
        
        await interaction.followup.send(embed=error_embed)

@bot.tree.command(name="drug-database", description="Create free API key for comprehensive drug information database")
@app_commands.describe(key_name="Optional name for your API key (default: 'Default')")
async def slash_drug_database(interaction: discord.Interaction, key_name: str = "Default"):
    """Create free API key for drug database access"""
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Generate new API key for user
        result = drug_database_api.generate_api_key(
            user_id=str(interaction.user.id),
            guild_id=str(interaction.guild.id),
            key_name=key_name
        )
        
        if result['success']:
            embed = discord.Embed(
                title="✅ Drug Database API Key Created",
                description="Your free API key has been generated successfully!",
                color=0x00ff00
            )
            
            embed.add_field(
                name="🔑 API Key",
                value=f"```{result['api_key']}```",
                inline=False
            )
            
            embed.add_field(
                name="📊 Usage Limits",
                value=f"• **Daily Requests:** {result['daily_limit']}\n"
                      f"• **Rate Limit:** {result['rate_limit']}\n"
                      f"• **Key Name:** {result['key_name']}\n"
                      f"• **Created:** Just now",
                inline=False
            )
            
            embed.add_field(
                name="🔬 Database Sources",
                value="• PubChem (NIH/NCBI)\n"
                      "• OpenFDA (FDA)\n"
                      "• DrugBank Open Data\n"
                      "• ChEMBL (EMBL-EBI)",
                inline=True
            )
            
            embed.add_field(
                name="💊 Search Capabilities",
                value="• Chemical information\n"
                      "• Medical uses\n"
                      "• Safety data\n"
                      "• Harm reduction tips",
                inline=True
            )
            
            embed.set_footer(text="Keep your API key secure • Educational use only")
            
        else:
            embed = discord.Embed(
                title="❌ API Key Generation Failed",
                description=result.get('error', 'Unknown error occurred'),
                color=0xff0000
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in drug-database command: {e}")
        error_embed = discord.Embed(
            title="❌ Database Error",
            description="An error occurred while creating your API key.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="drug-search", description="Search comprehensive drug database with API key")
@app_commands.describe(
    query="Drug name to search for",
    api_key="Your drug database API key (use /drug-database to get one)"
)
async def slash_drug_search(interaction: discord.Interaction, query: str, api_key: str):
    """Search drug database with user's API key"""
    await interaction.response.defer()
    
    try:
        # Validate API key first
        validation = drug_database_api.validate_api_key(api_key)
        
        if not validation['valid']:
            embed = discord.Embed(
                title="❌ Invalid API Key",
                description=validation.get('error', 'API key is not valid'),
                color=0xff0000
            )
            embed.add_field(
                name="💡 Get API Key",
                value="Use `/drug-database` to create a free API key",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Perform comprehensive drug search
        search_results = await drug_database_api.search_drug_comprehensive(query, api_key)
        
        if search_results['success'] and search_results['results']:
            # Create comprehensive results embed
            embed = discord.Embed(
                title=f"🔬 Drug Database Results: {query.title()}",
                description=f"Found {len(search_results['results'])} results from multiple databases",
                color=0x00ff00
            )
            
            # Display top results with comprehensive information
            for i, result in enumerate(search_results['results'][:3]):  # Show top 3 results
                source_emoji = {
                    'pubchem': '🧪',
                    'openfda': '🏛️', 
                    'drugbank': '💊',
                    'chembl': '🔬'
                }
                
                field_name = f"{source_emoji.get(result['source'], '📊')} {result['source'].upper()} - {result['name']}"
                
                field_value = ""
                if result.get('description'):
                    field_value += f"**Description:** {result['description'][:100]}...\n"
                if result.get('molecular_formula'):
                    field_value += f"**Formula:** {result['molecular_formula']}\n"
                if result.get('indication'):
                    field_value += f"**Uses:** {result['indication'][:80]}...\n"
                if result.get('mechanism'):
                    field_value += f"**Mechanism:** {result['mechanism'][:80]}...\n"
                
                if not field_value:
                    field_value = "Detailed information available in source database"
                
                embed.add_field(
                    name=field_name,
                    value=field_value,
                    inline=False
                )
            
            # Add usage info
            embed.add_field(
                name="📈 API Usage",
                value=f"Daily requests remaining: {validation['requests_remaining']}\n"
                      f"Search sources: {search_results['sources_searched']}",
                inline=False
            )
            
            embed.set_footer(text="Educational information only • Consult healthcare professionals for medical advice")
            
        else:
            embed = discord.Embed(
                title="❌ No Results Found",
                description=f"No information found for '{query}' in drug databases",
                color=0xffaa00
            )
            embed.add_field(
                name="💡 Try Different Terms",
                value="• Use generic drug names\n"
                      "• Try brand names\n"
                      "• Check spelling\n"
                      "• Use common names",
                inline=False
            )
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Error in drug-search command: {e}")
        error_embed = discord.Embed(
            title="❌ Search Failed",
            description="An error occurred while searching the drug database.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed)

@bot.tree.command(name="check_code", description="Check your current verification code status or validate license code (Admin)")
async def slash_check_code(interaction: discord.Interaction, license_code: str = None):
    """Check the user's current verification code status or validate license code for admins"""
    
    # If license_code is provided, check if user has admin permissions
    if license_code:
        # Check if user is server admin, owner, or bot manager
        if not (interaction.user.guild_permissions.administrator or 
                interaction.user.id == interaction.guild.owner_id or 
                is_bot_manager(interaction.user.id)):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only server administrators, server owners, or bot managers can validate license codes.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Validate license code format
        if not license_code.upper().startswith('CARTEL-') or len(license_code) != 22:
            embed = discord.Embed(
                title="❌ Invalid Format",
                description=f"License codes must be in format: CARTEL-XXXXXXXXXXXXXXX (22 characters)\nReceived: `{license_code}` (length: {len(license_code)})",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Check license code validity
            license_info = licensing_system.search_license_by_serial(license_code.upper())
        except Exception as e:
            logger.error(f"Error checking license code {license_code}: {e}")
            embed = discord.Embed(
                title="❌ Database Error",
                description="An error occurred while checking the license code. Please try again later.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        if license_info:
            embed = discord.Embed(
                title="✅ Valid License Code",
                description=f"License code `{license_code.upper()}` is valid and active.",
                color=discord.Color.green()
            )
            embed.add_field(
                name="License Details",
                value=f"• **Code:** `{license_info['serial_code']}`\n• **Status:** {'🟢 Active' if license_info['is_active'] else '🔴 Inactive'}\n• **Created:** <t:{int(license_info['created_at'].timestamp())}:F>",
                inline=False
            )
            if license_info.get('guild_id'):
                embed.add_field(
                    name="Guild Assignment",
                    value=f"• **Guild ID:** {license_info['guild_id']}\n• **Activated:** <t:{int(license_info['activated_at'].timestamp())}:F>",
                    inline=False
                )
        else:
            embed = discord.Embed(
                title="❌ Invalid License Code",
                description=f"License code `{license_code.upper()}` is not valid or does not exist.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    # Original verification code check functionality
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    user_id = interaction.user.id
    
    try:
        await interaction.response.defer(ephemeral=True)
        
        # Check if user has a verification code first
        code_data = db.get_verification_code(user_id)
        
        if not code_data:
            # No code exists - guide user to verification panel
            guild_org = get_guild_organization(interaction.guild.id)
            
            embed = discord.Embed(
                title="❌ No Verification Code Found",
                description="You haven't generated a verification code yet.",
                color=discord.Color.red()
            )
            
            embed.add_field(
                name="🎯 Target Organization",
                value=f"`{guild_org}`",
                inline=False
            )
            
            embed.add_field(
                name="🚀 Get Started",
                value="Use the verification panel below to begin your verification process.",
                inline=False
            )
            
            # Add verification panel
            view = VerificationView()
            try:
                await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            except:
                pass
            return
        
        # Code exists - get additional state information
        try:
            verification_state = db.get_user_verification_state(user_id)
        except Exception as e:
            logger.error(f"Error getting verification state for user {user_id}: {e}")
            verification_state = None
        guild_org = get_guild_organization(interaction.guild.id)
        guild_role = get_guild_verified_role(interaction.guild.id)
        
        from datetime import datetime
        created_at = datetime.fromisoformat(code_data['created_at'].replace('Z', '+00:00'))
        expires_at = datetime.fromisoformat(code_data['expires_at'].replace('Z', '+00:00'))
        
        embed = discord.Embed(
            title="🔢 Active Verification Code",
            description=f"You have an active verification code for handle `{code_data['sc_handle']}`",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="📋 Your Latest Code",
            value=f"```{code_data['verification_code']}```",
            inline=False
        )
        
        embed.add_field(
            name="🎯 Target Organization",
            value=f"`{guild_org}`",
            inline=True
        )
        
        embed.add_field(
            name="🎭 Role Reward", 
            value=f"`{guild_role}`",
            inline=True
        )
        
        embed.add_field(
            name="⏰ Timing",
            value=f"Created: <t:{int(created_at.timestamp())}:R>\nExpires: <t:{int(expires_at.timestamp())}:R>",
            inline=False
        )
        
        if verification_state:
            current_step = verification_state.get('current_step', 'unknown')
            
            step_display = {
                'not_started': '📋 Not Started',
                'code_generated': '🔑 Code Generated',
                'code_placed': '📝 Code Placed in Profile',
                'verification_complete': '✅ Complete'
            }.get(current_step, f'❓ {current_step}')
            
            embed.add_field(name="Progress", value=step_display, inline=True)
        
        profile_url = await verifier.get_citizen_profile_url(code_data['sc_handle'])
        embed.add_field(
            name="📝 Next Steps",
            value=f"1. Add the code above to your [Star Citizen profile]({profile_url}) **short bio** or **signature**\n2. Click the button below to complete verification",
            inline=False
        )
        
        embed.set_footer(text=f"Code expires in 24 hours • {guild_org} verification")
        
        # Add complete verification button
        view = CompleteVerificationView(code_data['sc_handle'])
        try:
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        except discord.NotFound:
            logger.warning(f"Interaction expired for check_code command from {interaction.user}")
        except Exception as send_error:
            logger.warning(f"Could not send response for check_code command from {interaction.user}: {send_error}")
        
    except discord.NotFound:
        logger.warning(f"Interaction expired for check_code command from {interaction.user}")
    except Exception as e:
        logger.error(f"Unexpected error in check_code command for user {user_id}: {str(e)}")
        try:
            embed = discord.Embed(
                title="❌ Unexpected Error",
                description="An error occurred while checking your verification code status.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except:
            pass

# Modal for verification panel
class VerificationModal(discord.ui.Modal, title='Star Citizen Verification'):
    def __init__(self):
        super().__init__()

    sc_handle = discord.ui.TextInput(
        label='Star Citizen Handle',
        placeholder='Enter your Star Citizen username...',
        required=True,
        max_length=50
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Check if SC handle is already used by someone else
        existing_handle = db.get_verified_user_by_handle(self.sc_handle.value)
        if existing_handle:
            embed = discord.Embed(
                title="❌ Handle Already Used",
                description=f"The handle `{self.sc_handle.value}` is already verified by another user.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        # Fetch Star Citizen profile information for confirmation
        await self.fetch_and_confirm_profile(interaction, self.sc_handle.value)

    def _normalize_rsi_url(self, url: str) -> str:
        """Normalize RSI URLs to ensure they're absolute and properly formatted"""
        if not url:
            return None
        
        # Handle protocol-relative URLs
        if url.startswith('//'):
            return f"https:{url}"
        
        # Handle relative URLs
        if url.startswith('/'):
            return f"https://robertsspaceindustries.com{url}"
        
        # Return absolute URLs as-is
        return url

    def _format_enlisted_date(self, date_str: str) -> str:
        """Format enlisted date to a consistent format"""
        try:
            from datetime import datetime
            
            # Common month abbreviations mapping
            month_mapping = {
                'jan': 'January', 'feb': 'February', 'mar': 'March', 'apr': 'April',
                'may': 'May', 'jun': 'June', 'jul': 'July', 'aug': 'August',
                'sep': 'September', 'oct': 'October', 'nov': 'November', 'dec': 'December'
            }
            
            # Clean the date string
            date_str = date_str.strip().replace(',', '')
            
            # Try to parse and reformat
            for abbrev, full_name in month_mapping.items():
                if abbrev in date_str.lower():
                    # Replace abbreviated month with full name
                    formatted = re.sub(abbrev, full_name, date_str, flags=re.IGNORECASE)
                    # Ensure proper format: Month Day, Year
                    parts = formatted.split()
                    if len(parts) >= 3:
                        month = parts[0]
                        day = parts[1].replace(',', '')
                        year = parts[2]
                        return f"{month} {day}, {year}"
                    break
            
            # If no abbreviation found, return as-is but ensure comma format
            if ',' not in date_str and len(date_str.split()) == 3:
                parts = date_str.split()
                return f"{parts[0]} {parts[1]}, {parts[2]}"
            
            return date_str
            
        except Exception:
            return date_str

    async def fetch_and_confirm_profile(self, interaction: discord.Interaction, sc_handle: str):
        # Create loading message
        loading_embed = discord.Embed(
            title="🔍 Fetching Profile Information...",
            description=f"Looking up Star Citizen profile for **{sc_handle}**...",
            color=discord.Color.blue()
        )
        loading_message = await interaction.followup.send(embed=loading_embed, ephemeral=True)
        
        try:
            # Get profile URL and fetch page content
            profile_url = f"https://robertsspaceindustries.com/citizens/{sc_handle}"
            
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: verifier.session.get(profile_url, timeout=10)
            )
            
            if response.status_code != 200:
                error_embed = discord.Embed(
                    title="❌ Profile Not Found",
                    description=f"Could not find a Star Citizen profile for handle `{sc_handle}`.\n\nPlease check your handle spelling and try again.",
                    color=discord.Color.red()
                )
                try:
                    await loading_message.edit(embed=error_embed)
                except discord.NotFound:
                    await interaction.followup.send(embed=error_embed, ephemeral=True)
                except Exception as edit_error:
                    logger.error(f"Failed to edit loading message: {edit_error}")
                    await interaction.followup.send(embed=error_embed, ephemeral=True)
                return
            
            # Parse profile information
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract profile information
            profile_info = {}
            
            # Try to find username/moniker
            username_element = soup.find('div', class_='entry') or soup.find('h1') or soup.find('span', class_='entry')
            if username_element:
                profile_info['username'] = username_element.get_text(strip=True)
            else:
                profile_info['username'] = sc_handle
            
            # Try to find RSI avatar - multiple approaches for better detection
            profile_info['profile_picture'] = None
            
            # Method 1: Look for Star Citizen specific profile image elements
            avatar_selectors = [
                '.profile .thumb img',  # Main profile thumbnail
                '.profile-content .thumb img',  # Profile content area
                '.citizen-record .thumb img',  # Citizen record section
                '.profile-card img',  # Profile card image
                'img.thumb',  # General thumbnail class
                '.avatar img',  # Avatar container
                'img[alt*="avatar"]',  # Alt text containing avatar
                'img[alt*="profile"]',  # Alt text containing profile
                'img[src*="rsi/static/images/avatars"]',  # RSI avatar path
                'img[src*="/avatars/"]',  # Avatar directory
                'img[src*="citizen"]',  # Citizen in URL
                'img[src*="thumb"]',  # Thumbnail in URL
            ]
            
            for selector in avatar_selectors:
                try:
                    element = soup.select_one(selector)
                    if element and element.get('src'):
                        pic_src = element.get('src')
                        if pic_src:
                            # More permissive check for any profile-related image
                            normalized_url = self._normalize_rsi_url(pic_src)
                            if normalized_url:
                                profile_info['profile_picture'] = normalized_url
                                logger.info(f"Found profile picture using selector '{selector}': {normalized_url}")
                                break
                except Exception as e:
                    logger.debug(f"Selector '{selector}' failed: {str(e)}")
                    continue
            
            # Method 2: Look for background image avatars in divs
            if not profile_info['profile_picture']:
                div_selectors = [
                    '.thumb',
                    '.avatar',
                    '.profile-avatar',
                    '.citizen-avatar'
                ]
                
                for selector in div_selectors:
                    elements = soup.find_all('div', class_=selector) if selector.startswith('.') else soup.find_all('div', id=selector.replace('#', ''))
                    for element in elements:
                        style = element.get('style', '')
                        if style:
                            pic_match = re.search(r'background-image:\s*url\(["\']?([^"\']+)["\']?\)', style)
                            if pic_match:
                                pic_src = pic_match.group(1)
                                if 'avatar' in pic_src.lower() or 'citizen' in pic_src.lower():
                                    profile_info['profile_picture'] = self._normalize_rsi_url(pic_src)
                                    break
                    if profile_info['profile_picture']:
                        break
            
            # Method 3: Enhanced fallback - look for any Star Citizen profile images
            if not profile_info['profile_picture']:
                all_images = soup.find_all('img')
                logger.info(f"Checking {len(all_images)} images for profile picture")
                
                for img in all_images:
                    src = img.get('src', '') or ''
                    alt = img.get('alt', '') or ''
                    class_name = ' '.join(img.get('class', []))
                    
                    # Log each image for debugging
                    logger.debug(f"Image: src='{src}', alt='{alt}', class='{class_name}'")
                    
                    # Check various indicators that this might be a profile image
                    profile_indicators = [
                        'avatar', 'profile', 'citizen', 'thumb', 'portrait',
                        'character', 'player', 'user', 'member'
                    ]
                    
                    # Check src URL
                    if any(indicator in src.lower() for indicator in profile_indicators):
                        normalized_url = self._normalize_rsi_url(src)
                        if normalized_url:
                            profile_info['profile_picture'] = normalized_url
                            logger.info(f"Found profile picture via src keyword: {normalized_url}")
                            break
                    
                    # Check alt text
                    elif any(indicator in alt.lower() for indicator in profile_indicators):
                        normalized_url = self._normalize_rsi_url(src)
                        if normalized_url:
                            profile_info['profile_picture'] = normalized_url
                            logger.info(f"Found profile picture via alt text: {normalized_url}")
                            break
                    
                    # Check class names
                    elif any(indicator in class_name.lower() for indicator in profile_indicators):
                        normalized_url = self._normalize_rsi_url(src)
                        if normalized_url:
                            profile_info['profile_picture'] = normalized_url
                            logger.info(f"Found profile picture via class: {normalized_url}")
                            break
            
            # Method 4: Last resort - take the first reasonably sized image
            if not profile_info['profile_picture']:
                for img in soup.find_all('img'):
                    src = img.get('src', '')
                    if src and not any(exclude in src.lower() for exclude in ['icon', 'logo', 'banner', 'background']):
                        normalized_url = self._normalize_rsi_url(src)
                        if normalized_url:
                            profile_info['profile_picture'] = normalized_url
                            logger.info(f"Using fallback profile picture: {normalized_url}")
                            break
            
            # Try to find enlisted date with improved extraction
            profile_info['enlisted'] = "Date not found"
            
            # Look for enlisted date in various formats and locations
            enlisted_patterns = [
                r'enlisted[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',  # "Enlisted: Apr 15, 2023"
                r'joined[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',    # "Joined: Apr 15, 2023"
                r'member since[:\s]+(\w+\s+\d{1,2},?\s+\d{4})', # "Member since: Apr 15, 2023"
                r'(\w+\s+\d{1,2},?\s+\d{4})',                # Just the date format
            ]
            
            # Search in all text content
            page_text = soup.get_text().lower()
            for pattern in enlisted_patterns:
                matches = re.finditer(pattern, page_text, re.IGNORECASE)
                for match in matches:
                    date_str = match.group(1)
                    # Validate it looks like a reasonable date
                    if any(month in date_str.lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                                                                   'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                        # Format the date more consistently
                        formatted_date = self._format_enlisted_date(date_str.strip())
                        profile_info['enlisted'] = formatted_date
                        break
                if profile_info['enlisted'] != "Date not found":
                    break
            
            # Alternative: Look for specific date-related elements
            if profile_info['enlisted'] == "Date not found":
                date_elements = soup.find_all(['time', 'span', 'div'], {'class': re.compile(r'date|time|enlisted', re.I)})
                for element in date_elements:
                    text = element.get_text(strip=True)
                    date_match = re.search(r'(\w+\s+\d{1,2},?\s+\d{4})', text)
                    if date_match and any(month in text.lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                                                                               'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                        formatted_date = self._format_enlisted_date(date_match.group(1))
                        profile_info['enlisted'] = formatted_date
                        break
            
            # Try to find organization info
            org_element = soup.find('div', class_='org-visibility')
            if org_element:
                profile_info['organization'] = org_element.get_text(strip=True)
            else:
                profile_info['organization'] = "Not visible"
            
            # Get guild-specific settings for display
            guild_org = get_guild_organization(interaction.guild.id)
            guild_role = get_guild_verified_role(interaction.guild.id)

            # Create confirmation embed with guild-specific information
            confirm_embed = discord.Embed(
                title="🎯 Confirm Your Star Citizen Profile",
                description=f"Please confirm this is your Star Citizen profile for **{guild_org}** verification:",
                color=discord.Color.blue()
            )
            
            # Set the specified image
            confirm_embed.set_image(url="https://i.imgur.com/BCIchL0.jpg")
            
            # Set profile picture as thumbnail if available
            if profile_info.get('profile_picture'):
                confirm_embed.set_thumbnail(url=profile_info['profile_picture'])
                logger.info(f"Added profile picture thumbnail: {profile_info['profile_picture']}")
            
            confirm_embed.add_field(
                name="👤 Profile Information",
                value=f"**Handle:** {sc_handle}\n**Enlisted:** {profile_info['enlisted']}",
                inline=False
            )
            
            if profile_info['organization'] != "Not visible":
                confirm_embed.add_field(
                    name="🏢 Current Organization",
                    value=profile_info['organization'],
                    inline=True
                )
            
            confirm_embed.add_field(
                name="🎯 Verifying For",
                value=f"**{guild_org}**",
                inline=True
            )
            
            confirm_embed.add_field(
                name="🎭 Role Reward",
                value=f"**{guild_role}**",
                inline=True
            )
            
            confirm_embed.add_field(
                name="🔗 Profile Link",
                value=f"[View Profile]({profile_url})",
                inline=False
            )
            
            confirm_embed.set_footer(text=f"Profile verification for {guild_org} membership")
            
            # Create confirmation view
            view = ProfileConfirmationView(sc_handle, interaction.user.id)
            
            await loading_message.edit(embed=confirm_embed, view=view)
            
        except Exception as e:
            logger.error(f"Error fetching profile for {sc_handle}: {str(e)}")
            error_embed = discord.Embed(
                title="❌ Error Fetching Profile",
                description=f"Could not retrieve profile information for `{sc_handle}`.\n\nThis might be due to:\n• Profile privacy settings\n• Temporary connection issues\n• Invalid handle\n\nPlease verify your handle and try again.",
                color=discord.Color.red()
            )
            try:
                await loading_message.edit(embed=error_embed)
            except discord.NotFound:
                await interaction.followup.send(embed=error_embed, ephemeral=True)
            except Exception as edit_error:
                logger.error(f"Failed to edit loading message: {edit_error}")
                await interaction.followup.send(embed=error_embed, ephemeral=True)

class CryptoInfoView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id
    
    @discord.ui.button(label="₿ Bitcoin Transactions", style=discord.ButtonStyle.primary, emoji="🟠")
    async def view_btc_transactions(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View Bitcoin transactions only"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only view your own transactions.", ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        if not casino_system:
            await interaction.followup.send("Casino system is not available.", ephemeral=True)
            return
        
        try:
            # Get Bitcoin transactions only
            btc_transactions = casino_system.get_transaction_history(self.user_id, limit=10, currency='BTC')
            
            embed = discord.Embed(
                title="₿ Bitcoin Transaction History",
                color=0xf7931a,
                timestamp=discord.utils.utcnow()
            )
            
            if btc_transactions:
                transaction_text = ""
                for tx in btc_transactions:
                    tx_type = tx['type']
                    amount = tx['amount']
                    status = tx['status']
                    created_at = tx['created_at']
                    tx_hash = tx.get('tx_hash', 'N/A')
                    
                    transaction_text += f"**{tx_type.title()}** - {amount:.8f} BTC\n"
                    transaction_text += f"Status: {status} | Date: {created_at}\n"
                    if tx_hash != 'N/A':
                        transaction_text += f"Hash: `{tx_hash[:16]}...`\n"
                    transaction_text += "\n"
                
                embed.description = transaction_text
            else:
                embed.description = "No Bitcoin transactions found."
            
            embed.set_thumbnail(url="https://cryptologos.cc/logos/bitcoin-btc-logo.png")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error fetching Bitcoin transactions: {e}")
            await interaction.followup.send("Error loading Bitcoin transactions.", ephemeral=True)
    
    @discord.ui.button(label="Ξ Ethereum Transactions", style=discord.ButtonStyle.secondary, emoji="🔵")
    async def view_eth_transactions(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View Ethereum transactions only"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only view your own transactions.", ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        if not casino_system:
            await interaction.followup.send("Casino system is not available.", ephemeral=True)
            return
        
        try:
            # Get Ethereum transactions only
            eth_transactions = casino_system.get_transaction_history(self.user_id, limit=10, currency='ETH')
            
            embed = discord.Embed(
                title="Ξ Ethereum Transaction History",
                color=0x627eea,
                timestamp=discord.utils.utcnow()
            )
            
            if eth_transactions:
                transaction_text = ""
                for tx in eth_transactions:
                    tx_type = tx['type']
                    amount = tx['amount']
                    status = tx['status']
                    created_at = tx['created_at']
                    tx_hash = tx.get('tx_hash', 'N/A')
                    
                    transaction_text += f"**{tx_type.title()}** - {amount:.8f} ETH\n"
                    transaction_text += f"Status: {status} | Date: {created_at}\n"
                    if tx_hash != 'N/A':
                        transaction_text += f"Hash: `{tx_hash[:16]}...`\n"
                    transaction_text += "\n"
                
                embed.description = transaction_text
            else:
                embed.description = "No Ethereum transactions found."
            
            embed.set_thumbnail(url="https://cryptologos.cc/logos/ethereum-eth-logo.png")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error fetching Ethereum transactions: {e}")
            await interaction.followup.send("Error loading Ethereum transactions.", ephemeral=True)

# View for profile confirmation with Yes/No buttons
class ProfileConfirmationView(discord.ui.View):
    def __init__(self, sc_handle: str, discord_user_id: int):
        super().__init__(timeout=None)  # No timeout for persistent buttons
        self.sc_handle = sc_handle
        self.discord_user_id = discord_user_id

    @discord.ui.button(label='✅ Yes, this is my profile', style=discord.ButtonStyle.success, custom_id='temp_confirm_yes')
    async def confirm_yes(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        # Generate verification code and proceed
        await self.generate_verification_code(interaction)

    @discord.ui.button(label='❌ No, this is not correct', style=discord.ButtonStyle.danger, custom_id='temp_confirm_no')
    async def confirm_no(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        # Show message asking to verify again
        retry_embed = discord.Embed(
            title="🔄 Please Try Again",
            description="Please verify again with the correct Star Citizen handle.\n\nClick the **Start Verification** button on the original panel to begin again with the correct information.",
            color=discord.Color.orange()
        )
        
        retry_embed.add_field(
            name="💡 Tips",
            value="• Double-check your handle spelling\n• Make sure you're using your exact Star Citizen handle\n• Your handle is case-sensitive",
            inline=False
        )
        
        await interaction.followup.send(embed=retry_embed, ephemeral=True)

    async def generate_verification_code(self, interaction: discord.Interaction):
        # Check if user is already verified
        can_generate, reason = db.can_generate_new_code(self.discord_user_id)
        if not can_generate:
            embed = discord.Embed(
                title="❌ Already Verified",
                description=reason,
                color=discord.Color.orange()
            )
            embed.add_field(
                name="ℹ️ Information",
                value="You are already verified. Use `/unverify` first if you want to change your Star Citizen handle.",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Generate a unique 10-digit verification code with retry logic
        verification_code = None
        max_attempts = 10  # Prevent infinite loop
        
        for attempt in range(max_attempts):
            candidate_code = f"CARTEL-{''.join(random.choices(string.digits, k=10))}"
            success = db.create_verification_code(self.discord_user_id, self.sc_handle, candidate_code)
            
            if success:
                verification_code = candidate_code
                break
        
        if not verification_code:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to generate unique verification code after multiple attempts. Please try again later.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Update verification state
        db.update_verification_state(self.discord_user_id, 'code_generated', self.sc_handle, verification_code)

        # Get guild-specific settings
        guild_org = get_guild_organization(interaction.guild.id)
        guild_role = get_guild_verified_role(interaction.guild.id)

        # Get the profile URL
        profile_url = await verifier.get_citizen_profile_url(self.sc_handle)
        
        # Create success embed with guild-specific information
        embed = discord.Embed(
            title="✅ Verification Code Generated",
            description=f"A verification code has been generated for **{self.sc_handle}** to join **{guild_org}**",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="🔢 Your Verification Code",
            value=f"```{verification_code}```",
            inline=False
        )
        
        embed.add_field(
            name="📝 Instructions",
            value=f"1. Go to your Star Citizen profile: [Click Here]({profile_url})\n"
                  f"2. Edit your profile and add the code `{verification_code}` to your **short bio** or **signature**\n"
                  f"3. Save your profile changes\n"
                  f"4. Click the **Complete Verification** button below when ready",
            inline=False
        )
        
        embed.add_field(
            name="🎯 Organization",
            value=f"You're verifying for: **{guild_org}**",
            inline=True
        )
        
        embed.add_field(
            name="🎭 Role Reward",
            value=f"You'll receive: **{guild_role}**",
            inline=True
        )
        
        embed.add_field(
            name="⏰ Important",
            value="• This code expires in 24 hours\n• Add the code to your short bio or signature section\n• The code must be visible in your public profile",
            inline=False
        )
        
        embed.set_footer(text="Keep this code private - only share it in your SC profile bio")
        
        # Create view with complete verification button
        view = PersistentCompleteVerificationView(self.sc_handle)
        
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        logger.info(f"Generated verification code for user {self.discord_user_id} with SC handle {self.sc_handle}")

# View for complete verification button
class CompleteVerificationView(discord.ui.View):
    def __init__(self, sc_handle: str):
        super().__init__(timeout=None)  # Never timeout
        self.sc_handle = sc_handle

    @discord.ui.button(label='✅ Complete Verification', style=discord.ButtonStyle.success, custom_id='complete_verification_temp')
    async def complete_verification_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        # Get verification code data
        code_data = db.get_verification_code(interaction.user.id)
        
        if not code_data:
            embed = discord.Embed(
                title="❌ No Verification Code",
                description="You don't have an active verification code. Please generate one first.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Check if handles match
        if code_data['sc_handle'].lower() != self.sc_handle.lower():
            embed = discord.Embed(
                title="❌ Handle Mismatch",
                description=f"Your verification code was generated for `{code_data['sc_handle']}`, but you're trying to verify `{self.sc_handle}`.",
                color=discord.Color.red()
            )
            embed.add_field(
                name="🔄 How to Fix",
                value=f"• Use the correct handle: `{code_data['sc_handle']}`\n• Or generate a new code for `{self.sc_handle}` using the verification panel",
                inline=False
            )
            embed.add_field(
                name="🔍 Debug Information",
                value=f"**Expected handle:** {code_data['sc_handle']}\n**Provided handle:** {self.sc_handle}\n**Verification code:** {code_data['verification_code']}",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            logger.warning(f"Handle mismatch: expected '{code_data['sc_handle']}', got '{self.sc_handle}' for user {interaction.user.id}")
            return
        
        verification_code = code_data['verification_code']
        
        # Create processing message
        processing_embed = discord.Embed(
            title="🔍 Checking Profile...",
            description=f"Scanning your Star Citizen profile for verification code `{verification_code}`...",
            color=discord.Color.blue()
        )
        message = await interaction.followup.send(embed=processing_embed, ephemeral=True)
        
        # Check if verification code is in the profile biography
        profile_has_code = await verifier.check_profile_biography(self.sc_handle, verification_code)
        
        if not profile_has_code:
            fail_embed = discord.Embed(
                title="❌ Code Not Found in Profile",
                description=f"The verification code `{verification_code}` was not found in your Star Citizen profile short bio or signature.",
                color=discord.Color.red()
            )
            
            profile_url = await verifier.get_citizen_profile_url(self.sc_handle)
            fail_embed.add_field(
                name="📝 Next Steps",
                value=f"1. Go to [your profile]({profile_url})\n"
                      f"2. Edit your profile and add `{verification_code}` to your **short bio** or **signature**\n"
                      f"3. Save changes and try again\n"
                      f"4. Make sure the code is visible in your public profile",
                inline=False
            )
            
            # Check if there are other CARTEL codes in the profile for debugging
            import re
            try:
                # Get all bio text and check for old codes
                response = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: verifier.session.get(profile_url, timeout=10)
                )
                if response.status_code == 200:
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(response.content, 'html.parser')
                    bio_elements = soup.find_all(text=re.compile(r'CARTEL-\d{10}'))
                    if bio_elements:
                        old_codes = [match.group() for element in bio_elements for match in re.finditer(r'CARTEL-\d{10}', str(element))]
                        if old_codes and old_codes[0] != verification_code:
                            fail_embed.add_field(
                                name="⚠️ Old Code Detected",
                                value=f"Found old verification code: `{old_codes[0]}`\nPlease replace it with the new code: `{verification_code}`",
                                inline=False
                            )
            except Exception:
                pass  # Silent fail for debugging feature
            
            await message.edit(embed=fail_embed)
            return
        
        # Get guild-specific organization
        guild_org = get_guild_organization(interaction.guild.id)
        
        # Check organization membership
        is_member = await verifier.verify_membership(self.sc_handle, guild_org)
        
        if not is_member:
            fail_embed = discord.Embed(
                title="❌ Organization Verification Failed",
                description=f"Handle `{self.sc_handle}` was not found in the **{guild_org}** organization.",
                color=discord.Color.red()
            )
            fail_embed.add_field(
                name="Please check:",
                value="• Your handle spelling\n• Your organization membership status\n• Organization visibility settings",
                inline=False
            )
            await message.edit(embed=fail_embed)
            return
        
        # All verification steps completed successfully - now add to database
        success = db.add_verified_user(interaction.user.id, self.sc_handle, guild_org)
        if not success:
            error_embed = discord.Embed(
                title="❌ Database Error",
                description="Failed to save verification. Please try again or contact an administrator.",
                color=discord.Color.red()
            )
            await message.edit(embed=error_embed)
            return
        
        # Update verification state to complete
        db.update_verification_state(interaction.user.id, 'verification_complete', self.sc_handle)
        
        # Mark verification code as used
        db.mark_verification_code_used(interaction.user.id)
        
        # Immediately assign role and set nickname after database operations
        guild_role = get_guild_verified_role(interaction.guild.id)
        role_assigned = False
        nickname_set = False
        role_error = None
        nickname_error = None
        
        try:
            role = discord.utils.get(interaction.guild.roles, name=guild_role)
            member = interaction.guild.get_member(interaction.user.id)
            
            if role and member:
                # Check if bot can manage this role
                bot_member = interaction.guild.get_member(bot.user.id)
                if bot_member and role < bot_member.top_role:
                    await member.add_roles(role)
                    role_assigned = True
                    logger.info(f"Successfully added {guild_role} role to {interaction.user}")
                else:
                    role_error = f"Bot's role is too low to assign {guild_role} role"
                    logger.warning(f"Cannot assign role {guild_role} to {interaction.user} - bot role hierarchy insufficient")
                
                # Set nickname to Star Citizen handle
                try:
                    if interaction.guild.me.guild_permissions.manage_nicknames:
                        if interaction.user.id != interaction.guild.owner_id:
                            await member.edit(nick=self.sc_handle)
                            nickname_set = True
                            logger.info(f"Successfully set nickname to '{self.sc_handle}' for {interaction.user}")
                        else:
                            nickname_error = "Cannot change server owner's nickname"
                            logger.info(f"Skipped nickname change for server owner {interaction.user}")
                    else:
                        nickname_error = "Bot lacks Manage Nicknames permission"
                        logger.warning(f"Bot lacks manage_nicknames permission in {interaction.guild.name}")
                except discord.Forbidden:
                    nickname_error = "Insufficient permissions to change nickname"
                    logger.warning(f"Cannot set nickname for {interaction.user} - insufficient permissions")
                except discord.HTTPException as e:
                    nickname_error = f"Discord API error: {str(e)}"
                    logger.warning(f"Failed to set nickname for {interaction.user}: {e}")
            elif not role:
                role_error = f"Role '{guild_role}' not found in server"
                logger.warning(f"Role {guild_role} not found in guild {interaction.guild.id}")
            elif not member:
                role_error = "Member not found in guild"
                logger.error(f"Could not find member {interaction.user} in guild {interaction.guild.id}")
                
        except Exception as e:
            role_error = f"Unexpected error: {str(e)}"
            logger.error(f"Error during role assignment for {interaction.user}: {e}")
        
        # Log verification to channel before creating success message
        await log_verification_to_channel(interaction.user, self.sc_handle, guild_org, interaction.guild.id)
        
        # Create success embed with detailed status
        success_embed = discord.Embed(
            title="🎉 Verification Complete!",
            description=f"Successfully verified **{self.sc_handle}** as a member of **{guild_org}**!",
            color=discord.Color.green()
        )
        
        # Role assignment status
        if role_assigned:
            success_embed.add_field(
                name="✅ Role Assigned",
                value=f"You have been given the **{guild_role}** role.",
                inline=False
            )
        elif role_error:
            success_embed.add_field(
                name="⚠️ Role Assignment Failed",
                value=f"Verification complete, but role assignment failed: {role_error}\nPlease contact an administrator.",
                inline=False
            )
        else:
            success_embed.add_field(
                name="⚠️ Role Not Found",
                value=f"Verification complete, but the **{guild_role}** role doesn't exist. Please contact an administrator.",
                inline=False
            )
        
        # Nickname setting status
        if nickname_set:
            success_embed.add_field(
                name="🏷️ Nickname Updated",
                value=f"Your server nickname has been set to: `{self.sc_handle}`",
                inline=False
            )
        elif nickname_error:
            success_embed.add_field(
                name="⚠️ Nickname Not Set",
                value=f"Could not update nickname: {nickname_error}",
                inline=False
            )
        
        success_embed.add_field(
            name="🎯 What's Next?",
            value="You now have full access to the server! Welcome aboard!",
            inline=False
        )
        
        await message.edit(embed=success_embed)
        logger.info(f"Successfully verified {interaction.user} ({interaction.user.id}) with SC handle {self.sc_handle}")
        
        # Disable the button after successful verification
        for item in self.children:
            item.disabled = True
        await message.edit(view=self)

# View for wipe confirmation with safety buttons
class WipeConfirmationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # No timeout for admin operations
        self.confirmed = False

    @discord.ui.button(label='🗑️ YES - WIPE ALL DATA', style=discord.ButtonStyle.danger, custom_id='temp_confirm_wipe')
    async def confirm_wipe(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        # Double check permissions
        if not interaction.user.guild_permissions.administrator:
            embed = discord.Embed(
                title="❌ Permission Denied",
                description="You must be an administrator to perform this action.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Get counts before wiping
        verified_users = db.get_all_verified_users()
        verification_count = len(verified_users)
        
        try:
            # Remove all verified roles from users
            guild = interaction.guild
            guild_role = get_guild_verified_role(guild.id)
            role = discord.utils.get(guild.roles, name=guild_role)
            
            roles_removed = 0
            if role:
                for member in guild.members:
                    if role in member.roles:
                        try:
                            await member.remove_roles(role)
                            roles_removed += 1
                        except discord.Forbidden:
                            pass  # Skip if we can't remove role from this user
                        except Exception:
                            pass  # Skip any other errors
            
            # Wipe database tables
            # Use complete user removal for each verified user to ensure consistency
            for user in verified_users:
                db.complete_user_removal(user['discord_id'])
            
            # Also ensure all remaining data is cleared with direct database cleanup
            import sqlite3
            conn = sqlite3.connect(db.db_file)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM verification_codes")
            cursor.execute("DELETE FROM verification_states")
            cursor.execute("DELETE FROM verification_attempts")
            cursor.execute("DELETE FROM verified_users")
            conn.commit()
            conn.close()
            
            # Create success embed
            embed = discord.Embed(
                title="✅ Database Wiped Successfully",
                description="All verification data has been permanently deleted.",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="📊 Data Removed",
                value=f"• **{verification_count}** verified users\n• **{roles_removed}** roles removed\n• All verification codes\n• All verification history",
                inline=False
            )
            
            embed.add_field(
                name="🔄 Next Steps",
                value="• Users can now start fresh verification\n• Use `/verification_panel` to set up verification again\n• Make sure organization and role settings are configured",
                inline=False
            )
            
            embed.set_footer(text=f"Wipe completed by {interaction.user.display_name}")
            
            # Disable all buttons
            for item in self.children:
                item.disabled = True
            
            await interaction.edit_original_response(embed=embed, view=self)
            
            logger.warning(f"Database wiped by {interaction.user} ({interaction.user.id}) - {verification_count} verifications removed")
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ Error During Wipe",
                description=f"An error occurred while wiping the database: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.edit_original_response(embed=error_embed, view=None)
            logger.error(f"Error during database wipe by {interaction.user}: {str(e)}")

    @discord.ui.button(label='✅ Cancel - Keep Data Safe', style=discord.ButtonStyle.success, custom_id='temp_cancel_wipe')
    async def cancel_wipe(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        embed = discord.Embed(
            title="✅ Wipe Cancelled",
            description="Database wipe has been cancelled. All verification data remains safe.",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="📊 Data Status",
            value="• All verified users remain verified\n• All verification codes are still active\n• No data was deleted",
            inline=False
        )
        
        # Disable all buttons
        for item in self.children:
            item.disabled = True
        
        await interaction.edit_original_response(embed=embed, view=self)

# Persistent view classes
class PersistentVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label='🚀 Start Verification', style=discord.ButtonStyle.secondary, custom_id='persistent_verification_button')
    async def verification_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Handle unknown interactions gracefully
        try:
            # Check if interaction is expired before processing
            if interaction.is_expired():
                logger.warning(f"Interaction expired for verification button from {interaction.user}")
                return
                
            modal = VerificationModal()
            await interaction.response.send_modal(modal)
            logger.debug(f"Sent verification modal to {interaction.user}")
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded for verification button from {interaction.user}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired/unknown) for verification button from {interaction.user}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Unknown interaction for verification button from {interaction.user}")
                return
            logger.error(f"HTTP error in verification button: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in verification button: {e}")
            try:
                if not interaction.response.is_done():
                    embed = discord.Embed(
                        title="❌ Error",
                        description="An error occurred. Please try again.",
                        color=discord.Color.red()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
            except Exception:
                # Silent fail for error handling errors
                pass

class PersistentVerificationPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        
        # Add link button to Cartel PMC organization page
        self.add_item(discord.ui.Button(
            label='@CARTELPMC',
            style=discord.ButtonStyle.link,
            url='https://robertsspaceindustries.com/en/orgs/CARTELPMC',
            emoji='<:rsi_icon:1175183152105390080>'
        ))

    @discord.ui.button(label='🚀 Start Verification', style=discord.ButtonStyle.secondary, custom_id='persistent_panel_verification_button')
    async def verification_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Enhanced logging for debugging persistence issues
        logger.info(f"Verification panel button clicked by {interaction.user} (ID: {interaction.user.id}) in guild {interaction.guild.id}")
        
        # Handle unknown interactions gracefully
        try:
            # Check if interaction is expired before processing
            if interaction.is_expired():
                logger.warning(f"Interaction expired for panel verification button from {interaction.user}")
                return
                
            modal = VerificationModal()
            await interaction.response.send_modal(modal)
            logger.info(f"Successfully sent verification modal to {interaction.user} from persistent panel")
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded for panel verification button from {interaction.user}")
            return
        except discord.NotFound:
            logger.error(f"Interaction not found (expired/unknown) for panel verification button from {interaction.user} - this indicates persistence failure")
            try:
                # Try to send an error message if possible
                embed = discord.Embed(
                    title="❌ Button Expired",
                    description="This verification panel button has expired. Please ask an admin to create a new panel with `/verification_panel`.",
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
            except:
                pass
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.error(f"Unknown interaction (404) for panel verification button from {interaction.user} - persistence system failed")
                return
            logger.error(f"HTTP error in panel verification button: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in panel verification button: {e}")
            try:
                if not interaction.response.is_done():
                    embed = discord.Embed(
                        title="❌ Error",
                        description="An error occurred. Please try again or contact an administrator.",
                        color=discord.Color.red()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
            except Exception:
                # Silent fail for error handling errors
                pass



class PersistentCompleteVerificationView(discord.ui.View):
    def __init__(self, sc_handle: str):
        super().__init__(timeout=None)
        self.sc_handle = sc_handle

    @discord.ui.button(label='✅ Complete Verification', style=discord.ButtonStyle.success, custom_id='persistent_complete_verification_main')
    async def complete_verification_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Handle unknown interactions gracefully
        try:
            # Check if interaction is expired before processing
            if interaction.is_expired():
                logger.warning(f"Interaction expired for complete verification from {interaction.user}")
                return
                
            await interaction.response.defer(ephemeral=True)
            logger.debug(f"Deferred complete verification interaction for {interaction.user}")
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded for complete verification from {interaction.user}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired/unknown) for complete verification from {interaction.user}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Unknown interaction for complete verification from {interaction.user}")
                return
            logger.error(f"HTTP error in complete verification: {e}")
            return
        except Exception as e:
            logger.error(f"Unexpected error deferring complete verification interaction: {e}")
            return
        
        # Get verification code data
        code_data = db.get_verification_code(interaction.user.id)
        
        if not code_data:
            embed = discord.Embed(
                title="❌ No Verification Code",
                description="You don't have an active verification code. Please generate one first.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Check if handles match
        if code_data['sc_handle'].lower() != self.sc_handle.lower():
            embed = discord.Embed(
                title="❌ Handle Mismatch",
                description=f"This verification button is for handle `{self.sc_handle}` but your code is for `{code_data['sc_handle']}`.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Process the verification using the existing logic
        from datetime import datetime
        
        # Get guild-specific settings
        guild_org = get_guild_organization(interaction.guild.id)
        guild_role = get_guild_verified_role(interaction.guild.id)
        
        try:
            # Verify the user using the existing verification logic
            is_verified, message = await verifier.verify_user_with_code(
                code_data['sc_handle'], 
                code_data['verification_code'], 
                guild_org
            )
            
            if is_verified:
                # Add user to verified database
                success = db.add_verified_user(
                    interaction.user.id, 
                    code_data['sc_handle'], 
                    guild_org
                )
                
                if success:
                    # Mark verification code as used
                    db.mark_verification_code_used(interaction.user.id)
                    
                    # Role assignment and nickname setting with comprehensive error handling
                    role_assigned = False
                    nickname_set = False
                    role_error = None
                    nickname_error = None
                    
                    try:
                        # Get role and member objects
                        role = discord.utils.get(interaction.guild.roles, name=guild_role)
                        member = interaction.user if hasattr(interaction.user, 'add_roles') else interaction.guild.get_member(interaction.user.id)
                        bot_member = interaction.guild.get_member(bot.user.id)
                        
                        logger.info(f"Starting role assignment for {interaction.user} in {interaction.guild.name}")
                        logger.info(f"Target role: '{guild_role}' - Found: {role is not None}")
                        logger.info(f"Member object: {member is not None}")
                        logger.info(f"Bot member: {bot_member is not None}")
                        
                        # Role assignment
                        if role and member and bot_member:
                            # Comprehensive permission checks
                            can_manage_roles = bot_member.guild_permissions.manage_roles
                            role_hierarchy_ok = role < bot_member.top_role
                            user_has_role = role in member.roles
                            
                            logger.info(f"Bot permissions - Manage Roles: {can_manage_roles}")
                            logger.info(f"Role hierarchy - Bot: {bot_member.top_role.position}, Target: {role.position}")
                            logger.info(f"User already has role: {user_has_role}")
                            
                            if can_manage_roles and role_hierarchy_ok:
                                if not user_has_role:
                                    try:
                                        await member.add_roles(role, reason="Star Citizen verification completed")
                                        role_assigned = True
                                        logger.info(f"✅ Successfully assigned role '{guild_role}' to {interaction.user}")
                                    except discord.Forbidden:
                                        role_error = "Bot forbidden from assigning role (check server permissions)"
                                    except discord.HTTPException as e:
                                        role_error = f"Discord API error: {str(e)}"
                                    except Exception as e:
                                        role_error = f"Unexpected error: {str(e)}"
                                else:
                                    role_assigned = True
                                    logger.info(f"✅ User already has role '{guild_role}'")
                            else:
                                if not can_manage_roles:
                                    role_error = "Bot lacks 'Manage Roles' permission"
                                else:
                                    role_error = f"Bot role too low (bot: {bot_member.top_role.position}, target: {role.position})"
                        else:
                            if not role:
                                role_error = f"Role '{guild_role}' not found in server"
                            elif not member:
                                role_error = "Member not found in guild"
                            else:
                                role_error = "Bot member not found"
                        
                        # Nickname setting
                        if member and bot_member:
                            can_manage_nicknames = bot_member.guild_permissions.manage_nicknames
                            is_owner = interaction.user.id == interaction.guild.owner_id
                            
                            logger.info(f"Nickname setting - Can manage: {can_manage_nicknames}, Is owner: {is_owner}")
                            
                            if can_manage_nicknames and not is_owner:
                                try:
                                    await member.edit(nick=code_data['sc_handle'], reason="Star Citizen verification completed")
                                    nickname_set = True
                                    logger.info(f"✅ Successfully set nickname to '{code_data['sc_handle']}'")
                                except discord.Forbidden:
                                    nickname_error = "Bot forbidden from changing nicknames"
                                except discord.HTTPException as e:
                                    nickname_error = f"Discord API error: {str(e)}"
                                except Exception as e:
                                    nickname_error = f"Unexpected error: {str(e)}"
                            else:
                                if not can_manage_nicknames:
                                    nickname_error = "Bot lacks 'Manage Nicknames' permission"
                                elif is_owner:
                                    nickname_error = "Cannot change server owner's nickname"
                        
                    except Exception as e:
                        logger.error(f"Critical error in role/nickname assignment: {e}")
                        if not role_error:
                            role_error = f"Critical error: {str(e)}"
                    
                    # Log verification to channel
                    await log_verification_to_channel(interaction.user, code_data['sc_handle'], guild_org, interaction.guild.id)
                    
                    embed = discord.Embed(
                        title="✅ Verification Complete!",
                        description=f"You have been successfully verified as a member of **{guild_org}**!",
                        color=discord.Color.green()
                    )
                    embed.add_field(name="Star Citizen Handle", value=f"`{code_data['sc_handle']}`", inline=True)
                    embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
                    
                    # Role assignment status
                    if role_assigned:
                        embed.add_field(name="✅ Role Assigned", value=f"You have been given the **{guild_role}** role.", inline=False)
                    elif role_error:
                        embed.add_field(name="⚠️ Role Assignment Failed", value=f"Verification complete, but role assignment failed: {role_error}\nPlease contact an administrator.", inline=False)
                    else:
                        embed.add_field(name="⚠️ Role Not Found", value=f"Verification complete, but the **{guild_role}** role doesn't exist. Please contact an administrator.", inline=False)
                    
                    # Nickname setting status
                    if nickname_set:
                        embed.add_field(name="🏷️ Nickname Updated", value=f"Your server nickname has been set to: `{code_data['sc_handle']}`", inline=False)
                    elif nickname_error:
                        embed.add_field(name="⚠️ Nickname Not Set", value=f"Could not update nickname: {nickname_error}", inline=False)
                    
                    # Disable the button
                    for item in self.children:
                        item.disabled = True
                    
                    try:
                        await interaction.edit_original_response(embed=embed, view=self)
                        logger.info(f"Successfully sent verification completion message to {interaction.user}")
                    except discord.NotFound:
                        # If edit fails, try followup
                        await interaction.followup.send(embed=embed, ephemeral=True)
                        logger.warning(f"Used followup instead of edit for verification completion message to {interaction.user}")
                    except Exception as e:
                        logger.error(f"Failed to send verification completion message to {interaction.user}: {e}")
                        await interaction.followup.send(embed=embed, ephemeral=True)
                    
                else:
                    embed = discord.Embed(
                        title="❌ Database Error",
                        description="Verification successful but failed to save to database. Please contact an admin.",
                        color=discord.Color.red()
                    )
                    await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                # Enhanced error display with detailed guidance
                embed = discord.Embed(
                    title="❌ RSI Profile Sync Failed",
                    description=message,  # Use the detailed message from the enhanced verifier
                    color=discord.Color.red()
                )
                
                # Add helpful guidance based on common issues
                if "not found in your RSI profile" in message:
                    embed.add_field(
                        name="🔧 Quick Fix Steps",
                        value=(
                            f"1. Go to: https://robertsspaceindustries.com/citizens/{code_data['sc_handle']}\n"
                            f"2. Click **Edit Profile**\n"
                            f"3. Add `{code_data['verification_code']}` to your **Biography** section\n"
                            f"4. **Save** your profile\n"
                            f"5. Try verification again"
                        ),
                        inline=False
                    )
                elif "not a member of organization" in message:
                    embed.add_field(
                        name="🏢 Organization Required",
                        value=(
                            f"Join the **{guild_org}** organization first:\n"
                            f"https://robertsspaceindustries.com/orgs/CARTELPMC\n"
                            f"Wait a few minutes, then try verification again."
                        ),
                        inline=False
                    )
                elif "private or access denied" in message:
                    embed.add_field(
                        name="🔓 Privacy Settings",
                        value="Make your RSI profile **public** during verification, then try again.",
                        inline=False
                    )
                elif "not found" in message:
                    embed.add_field(
                        name="📝 Handle Check",
                        value=f"Verify your handle spelling: `{code_data['sc_handle']}`\nCheck it matches exactly on the RSI website.",
                        inline=False
                    )
                
                embed.add_field(
                    name="🆘 Still Need Help?",
                    value="Contact an administrator if the issue persists after following these steps.",
                    inline=False
                )
                
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error in complete verification: {e}")
            embed = discord.Embed(
                title="❌ Verification Error",
                description="An error occurred during verification. Please try again later.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class PersistentProfileConfirmationView(discord.ui.View):
    def __init__(self, sc_handle: str, discord_user_id: int):
        super().__init__(timeout=None)
        self.sc_handle = sc_handle
        self.discord_user_id = discord_user_id

    @discord.ui.button(label='✅ Yes, this is my profile', style=discord.ButtonStyle.success, custom_id='persistent_confirm_yes')
    async def confirm_yes(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Handle unknown interactions gracefully before processing
        try:
            if interaction.is_expired():
                logger.warning(f"Interaction expired for confirm yes from {interaction.user}")
                return
            await self.generate_verification_code(interaction)
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired/unknown) for confirm yes from {interaction.user}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Unknown interaction for confirm yes from {interaction.user}")
                return
            logger.error(f"HTTP error in confirm yes: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in confirm yes: {e}")

    @discord.ui.button(label='❌ No, try again', style=discord.ButtonStyle.danger, custom_id='persistent_confirm_no')
    async def confirm_no(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Check if interaction is expired before processing
            if interaction.is_expired():
                logger.warning(f"Interaction expired for confirm no from {interaction.user}")
                return
                
            await interaction.response.defer(ephemeral=True)
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded for confirm no from {interaction.user}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired/unknown) for confirm no from {interaction.user}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Unknown interaction for confirm no from {interaction.user}")
                return
            logger.error(f"HTTP error in confirm no: {e}")
            return
        except Exception as e:
            logger.error(f"Unexpected error deferring confirm no interaction: {e}")
            return
        
        embed = discord.Embed(
            title="🔄 Try Again",
            description="Please use the verification panel again with the correct Star Citizen handle.",
            color=discord.Color.orange()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

    async def generate_verification_code(self, interaction: discord.Interaction):
        try:
            await interaction.response.defer(ephemeral=True)
        except discord.NotFound:
            logger.warning(f"Interaction expired for generate code from {interaction.user}")
            return
        except Exception as e:
            logger.error(f"Error deferring generate code interaction: {e}")
            return
        
        # Generate unique verification code
        verification_code = f"CARTEL-{random.randint(1000000000, 9999999999)}"
        
        # Store in database
        success = db.create_verification_code(self.discord_user_id, self.sc_handle, verification_code)
        
        if not success:
            embed = discord.Embed(
                title="❌ Code Generation Failed",
                description="Failed to generate verification code after multiple attempts. Please try again later.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Update verification state
        db.update_verification_state(self.discord_user_id, 'code_generated', self.sc_handle, verification_code)

        # Get guild-specific settings
        guild_org = get_guild_organization(interaction.guild.id)
        guild_role = get_guild_verified_role(interaction.guild.id)

        # Get the profile URL
        profile_url = await verifier.get_citizen_profile_url(self.sc_handle)
        
        # Create success embed with guild-specific information
        embed = discord.Embed(
            title="✅ Verification Code Generated",
            description=f"A verification code has been generated for **{self.sc_handle}** to join **{guild_org}**",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="🔢 Your Verification Code",
            value=f"```{verification_code}```",
            inline=False
        )
        
        embed.add_field(
            name="📝 Instructions",
            value=f"1. Go to your Star Citizen profile: [Click Here]({profile_url})\n"
                  f"2. Edit your profile and add the code `{verification_code}` to your **short bio** or **signature**\n"
                  f"3. Save your profile changes\n"
                  f"4. Click the **Complete Verification** button below",
            inline=False
        )
        
        embed.add_field(
            name="🎯 Organization", 
            value=f"`{guild_org}`",
            inline=True
        )
        
        embed.add_field(
            name="🎭 Role Reward", 
            value=f"`{guild_role}`",
            inline=True
        )
        
        embed.add_field(
            name="⏰ Code Expiry",
            value="24 hours",
            inline=True
        )
        
        embed.add_field(
            name="⚠️ Important",
            value="Make sure the code is visible in your **public profile**",
            inline=False
        )
        
        embed.set_footer(text="Keep this code private - only share it in your SC profile bio")
        
        # Add complete verification button
        view = PersistentCompleteVerificationView(self.sc_handle)
        message = await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
        # Store this message as persistent
        if message:
            persistent_view_manager.store_persistent_message(
                message.id, message.channel.id, interaction.guild.id, 
                'complete_verification', {'sc_handle': self.sc_handle}
            )
        
        logger.info(f"Generated verification code for user {self.discord_user_id} with SC handle {self.sc_handle}")

class PersistentWipeConfirmationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label='🗑️ Yes, Wipe All', style=discord.ButtonStyle.danger, custom_id='persistent_confirm_wipe')
    async def confirm_wipe(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Check if interaction is expired before processing
            if interaction.is_expired():
                logger.warning(f"Interaction expired for confirm wipe from {interaction.user}")
                return
                
            await interaction.response.defer(ephemeral=True)
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded for confirm wipe from {interaction.user}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired/unknown) for confirm wipe from {interaction.user}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Unknown interaction for confirm wipe from {interaction.user}")
                return
            logger.error(f"HTTP error in confirm wipe: {e}")
            return
        except Exception as e:
            logger.error(f"Unexpected error deferring confirm wipe interaction: {e}")
            return
        
        if not interaction.user.guild_permissions.administrator:
            embed = discord.Embed(
                title="❌ Permission Denied",
                description="Only administrators can perform this action.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Get all verified users and remove their roles
        verified_users = db.get_all_verified_users()
        removed_roles = 0
        
        guild_role = get_guild_verified_role(interaction.guild.id)
        role = discord.utils.get(interaction.guild.roles, name=guild_role)
        
        if role:
            for user_data in verified_users:
                try:
                    member = interaction.guild.get_member(user_data['discord_id'])
                    if member and role in member.roles:
                        await member.remove_roles(role)
                        removed_roles += 1
                except Exception as e:
                    logger.error(f"Error removing role from {user_data['discord_id']}: {e}")
        
        # Wipe database
        total_removed = 0
        for user_data in verified_users:
            if db.complete_user_removal(user_data['discord_id']):
                total_removed += 1
        
        embed = discord.Embed(
            title="✅ Verification Data Wiped",
            description=f"Successfully removed all verification data.",
            color=discord.Color.green()
        )
        embed.add_field(name="Users Removed", value=str(total_removed), inline=True)
        embed.add_field(name="Roles Removed", value=str(removed_roles), inline=True)
        
        # Disable all buttons
        for item in self.children:
            item.disabled = True
        
        await interaction.edit_original_response(embed=embed, view=self)

    @discord.ui.button(label='❌ Cancel', style=discord.ButtonStyle.secondary, custom_id='persistent_cancel_wipe')
    async def cancel_wipe(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Check if interaction is expired before processing
            if interaction.is_expired():
                logger.warning(f"Interaction expired for cancel wipe from {interaction.user}")
                return
                
            await interaction.response.defer(ephemeral=True)
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded for cancel wipe from {interaction.user}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired/unknown) for cancel wipe from {interaction.user}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Unknown interaction for cancel wipe from {interaction.user}")
                return
            logger.error(f"HTTP error in cancel wipe: {e}")
            return
        except Exception as e:
            logger.error(f"Unexpected error deferring cancel wipe interaction: {e}")
            return
        
        embed = discord.Embed(
            title="✅ Operation Cancelled",
            description="No verification data was removed.",
            color=discord.Color.green()
        )
        
        # Disable all buttons
        for item in self.children:
            item.disabled = True
        
        await interaction.edit_original_response(embed=embed, view=self)

# Legacy view classes for backward compatibility
class VerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label='🚀 Start Verification', style=discord.ButtonStyle.secondary, custom_id='verification_panel_start')
    async def verification_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Handle unknown interactions gracefully
        try:
            # Check if interaction is expired before processing
            if interaction.is_expired():
                logger.warning(f"Interaction expired for legacy verification button from {interaction.user}")
                return
                
            modal = VerificationModal()
            await interaction.response.send_modal(modal)
            logger.debug(f"Sent verification modal to {interaction.user} from legacy panel")
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded for legacy verification button from {interaction.user}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired/unknown) for legacy verification button from {interaction.user}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Unknown interaction for legacy verification button from {interaction.user}")
                return
            logger.error(f"HTTP error in legacy verification button: {e}")
        except Exception as e:
            logger.error(f"Unexpected error sending verification modal: {e}")
            try:
                if not interaction.response.is_done():
                    embed = discord.Embed(
                        title="❌ Error",
                        description="An error occurred. Please try again.",
                        color=discord.Color.red()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
            except Exception:
                # Silent fail for error handling errors
                pass

@bot.tree.command(name="profile", description="View a Star Citizen profile")
@app_commands.describe(sc_handle="Star Citizen handle to look up")
async def slash_profile(interaction: discord.Interaction, sc_handle: str):
    """Fetch and display Star Citizen profile information"""
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    try:
        # Check if interaction is already expired
        if interaction.is_expired():
            logger.warning(f"Profile command interaction expired for user {interaction.user}")
            return
        
        await interaction.response.defer(ephemeral=True)
    except discord.NotFound:
        logger.warning(f"Unknown interaction for profile command from {interaction.user}")
        return
    except discord.HTTPException as e:
        if e.status == 404:
            logger.warning(f"Unknown interaction (404) for profile command from {interaction.user}")
            return
        logger.error(f"HTTP error during profile defer: {e}")
        return
    except Exception as e:
        logger.error(f"Error deferring profile interaction: {e}")
        return
    
    try:
        # Create loading embed
        loading_embed = discord.Embed(
            title="🔍 Fetching Profile",
            description=f"Retrieving profile information for `{sc_handle}`...",
            color=discord.Color.blue()
        )
        loading_message = await interaction.followup.send(embed=loading_embed)
        
        # Get profile URL and fetch profile data
        profile_url = await verifier.get_citizen_profile_url(sc_handle)
        
        try:
            response = verifier.session.get(profile_url, timeout=10)
            response.raise_for_status()
            
            from bs4 import BeautifulSoup
            import re
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Initialize profile data
            profile_data = {
                'handle': sc_handle,
                'display_name': sc_handle,
                'enlisted': "Not found",
                'profile_picture': None,
                'rank': "Not found",
                'organization': "Not visible",
                'bio': "Not available"
            }
            
            # Extract display name
            display_name_element = soup.find('div', class_='profile')
            if display_name_element:
                name_element = display_name_element.find('p', class_='entry')
                if name_element:
                    profile_data['display_name'] = name_element.get_text(strip=True)
            
            # Extract profile picture with comprehensive methods
            # Method 1: Look for profile image in common selectors
            img_selectors = [
                '.profile .thumb img',
                '.citizen-profile .thumb img', 
                '.profile-avatar img',
                '.avatar img',
                '.citizen-avatar img',
                '.profile img[src*="avatar"]',
                '.profile img[src*="citizen"]',
                '.profile img[src*="profile"]',
                'img[alt*="avatar"]',
                'img[alt*="profile"]',
                'img[class*="avatar"]',
                'img[class*="profile"]',
                '.profile-picture img',
                '.user-avatar img',
                '.citizen-image img'
            ]
            
            for selector in img_selectors:
                try:
                    img_element = soup.select_one(selector)
                    if img_element and img_element.get('src'):
                        src = str(img_element.get('src'))
                        # Filter for actual profile images or accept any image from profile selectors
                        if (any(indicator in src.lower() for indicator in ['avatar', 'citizen', 'profile', 'portrait']) or
                            any(profile_selector in selector for profile_selector in ['.profile', '.citizen', '.avatar'])):
                            normalized_url = normalize_rsi_url(src)
                            if normalized_url:
                                profile_data['profile_picture'] = normalized_url
                                break
                except Exception:
                    continue
            
            # Method 2: Look for background images in style attributes
            if not profile_data['profile_picture']:
                elements_with_style = soup.find_all(['div', 'span'], style=True)
                for element in elements_with_style:
                    style = str(element.get('style', ''))
                    if style and 'background-image' in style:
                        pic_match = re.search(r'background-image:\s*url\(["\']?([^"\']+)["\']?\)', style)
                        if pic_match:
                            pic_src = pic_match.group(1)
                            if any(indicator in pic_src.lower() for indicator in ['avatar', 'citizen', 'profile', 'portrait']):
                                normalized_url = normalize_rsi_url(pic_src)
                                if normalized_url:
                                    profile_data['profile_picture'] = normalized_url
                                    break
            
            # Method 3: Search for any profile-related images with broader criteria
            if not profile_data['profile_picture']:
                all_images = soup.find_all('img')
                
                for img in all_images:
                    src = str(img.get('src', ''))
                    alt = str(img.get('alt', ''))
                    class_list = img.get('class', [])
                    class_attr = ' '.join(str(c) for c in class_list) if class_list else ''
                    
                    # Check if this looks like a profile image
                    profile_indicators = ['avatar', 'citizen', 'profile', 'portrait', 'headshot', 'thumb']
                    combined_text = (src + ' ' + alt + ' ' + class_attr).lower()
                    
                    if any(indicator in combined_text for indicator in profile_indicators):
                        if src and src.startswith(('http', '/')):
                            normalized_url = normalize_rsi_url(src)
                            if normalized_url:
                                profile_data['profile_picture'] = normalized_url
                                break
            
            # Method 4: Fallback - get the first reasonable image
            if not profile_data['profile_picture']:
                all_images = soup.find_all('img')
                for img in all_images:
                    src = str(img.get('src', ''))
                    if src and src.startswith(('http', '/')) and not any(exclude in src.lower() for exclude in ['icon', 'logo', 'banner', 'background']):
                        normalized_url = normalize_rsi_url(src)
                        if normalized_url:
                            profile_data['profile_picture'] = normalized_url
                            break
            
            # Extract enlisted date
            enlisted_patterns = [
                r'enlisted[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',
                r'joined[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',
                r'member since[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',
                r'(\w+\s+\d{1,2},?\s+\d{4})'
            ]
            
            page_text = soup.get_text().lower()
            for pattern in enlisted_patterns:
                import re
                matches = re.finditer(pattern, page_text, re.IGNORECASE)
                for match in matches:
                    date_str = match.group(1)
                    if any(month in date_str.lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                                                                   'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                        profile_data['enlisted'] = date_str.title()
                        break
                if profile_data['enlisted'] != "Not found":
                    break
            
            # Extract rank from Star Citizen profile - multiple approaches
            # Method 1: Look for rank in profile sections
            profile_sections = soup.find_all(['div', 'section'], class_=re.compile(r'profile|info|details'))
            for section in profile_sections:
                section_text = section.get_text()
                # Look for "Rank:" or similar patterns
                rank_patterns = [
                    r'rank[:\s]+([a-zA-Z\s]+)',
                    r'citizen\s+rank[:\s]+([a-zA-Z\s]+)',
                    r'title[:\s]+([a-zA-Z\s]+)'
                ]
                for pattern in rank_patterns:
                    match = re.search(pattern, section_text, re.IGNORECASE)
                    if match:
                        rank_value = match.group(1).strip()
                        if len(rank_value) > 1 and len(rank_value) < 30:
                            profile_data['rank'] = rank_value
                            break
                if profile_data['rank'] != "Not found":
                    break
            
            # Method 2: Check for specific Star Citizen rank elements
            if profile_data['rank'] == "Not found":
                rank_elements = soup.find_all(['span', 'div', 'p'], string=re.compile(r'\b(citizen|recruit|private|corporal|sergeant|lieutenant|captain|major|colonel|general|admiral|wing commander)\b', re.IGNORECASE))
                for element in rank_elements:
                    rank_text = element.get_text(strip=True)
                    # Validate it's actually a rank context
                    parent_text = element.parent.get_text() if element.parent else ""
                    if any(keyword in parent_text.lower() for keyword in ['rank', 'title', 'citizen']):
                        profile_data['rank'] = rank_text.title()
                        break
            
            # Method 3: Look in data attributes and meta tags
            if profile_data['rank'] == "Not found":
                # Check data attributes
                elements_with_data = soup.find_all(attrs={'data-rank': True})
                for elem in elements_with_data:
                    rank_value = elem.get('data-rank', '').strip()
                    if rank_value:
                        profile_data['rank'] = rank_value
                        break
                
                # Check meta tags
                if profile_data['rank'] == "Not found":
                    meta_rank = soup.find('meta', attrs={'name': re.compile(r'rank|title', re.IGNORECASE)})
                    if meta_rank:
                        content = meta_rank.get('content', '').strip()
                        if content and len(content) < 30:
                            profile_data['rank'] = content
            
            # Method 4: Text-based extraction with better context
            if profile_data['rank'] == "Not found":
                full_text = soup.get_text()
                lines = [line.strip() for line in full_text.split('\n') if line.strip()]
                
                for i, line in enumerate(lines):
                    line_lower = line.lower()
                    if 'rank' in line_lower or 'citizen' in line_lower:
                        # Check current line and next few lines for rank value
                        for j in range(i, min(i + 3, len(lines))):
                            potential_rank = lines[j].strip()
                            # Filter for valid rank-like strings
                            if (len(potential_rank) > 1 and len(potential_rank) < 30 and 
                                not any(skip in potential_rank.lower() for skip in ['rank', 'citizen', ':', 'profile', 'member'])):
                                profile_data['rank'] = potential_rank
                                break
                        if profile_data['rank'] != "Not found":
                            break
            
            # Extract organization
            org_element = soup.find('div', class_='org-visibility')
            if org_element:
                profile_data['organization'] = org_element.get_text(strip=True)
            else:
                # Look for organization in other common locations
                org_selectors = ['.organization', '.org', '.affiliation']
                for selector in org_selectors:
                    org_elem = soup.select_one(selector)
                    if org_elem:
                        profile_data['organization'] = org_elem.get_text(strip=True)
                        break
            
            # Extract bio/description with comprehensive methods
            # Method 1: Standard bio selectors
            bio_selectors = [
                '.bio', '.biography', '.description', '.about', '.profile-description',
                '.user-bio', '.citizen-bio', '.profile-bio', '.signature',
                '.user-signature', '.profile-signature', '[class*="bio"]',
                '[class*="signature"]', '[class*="description"]'
            ]
            
            for selector in bio_selectors:
                bio_elem = soup.select_one(selector)
                if bio_elem:
                    bio_text = bio_elem.get_text(strip=True)
                    if len(bio_text) > 10 and len(bio_text) < 2000:  # Meaningful content
                        # Clean any label prefixes from the bio
                        cleaned_text = re.sub(r'^(bio[:\s]*|biography[:\s]*|about[:\s]*|description[:\s]*)', '', bio_text, flags=re.IGNORECASE).strip()
                        profile_data['bio'] = cleaned_text[:500] + "..." if len(cleaned_text) > 500 else cleaned_text
                        break
            
            # Method 2: Look for profile content sections
            if profile_data['bio'] == "Not available":
                content_sections = soup.find_all(['div', 'section'], class_=re.compile(r'profile.*content|content.*profile|citizen.*info'))
                for section in content_sections:
                    text_content = section.get_text(strip=True)
                    # Filter for bio-like content
                    if (len(text_content) > 30 and len(text_content) < 1000 and 
                        not any(skip in text_content.lower() for skip in ['enlisted', 'rank', 'organization', 'handle'])):
                        profile_data['bio'] = text_content[:500] + "..." if len(text_content) > 500 else text_content
                        break
            
            # Method 3: Check meta description
            if profile_data['bio'] == "Not available":
                meta_desc = soup.find('meta', attrs={'name': 'description'})
                if meta_desc:
                    desc_content = meta_desc.get('content', '').strip()
                    if desc_content and len(desc_content) > 20:
                        profile_data['bio'] = desc_content
            
            # Method 4: Look for editable areas or text blocks
            if profile_data['bio'] == "Not available":
                text_blocks = soup.find_all(['p', 'div'], string=re.compile(r'.{30,}'))
                for block in text_blocks:
                    text = block.get_text(strip=True)
                    # Check if it looks like a personal description
                    personal_indicators = ['pilot', 'explorer', 'commander', 'captain', 'citizen', 'freelancer']
                    if (len(text) > 30 and len(text) < 800 and 
                        any(indicator in text.lower() for indicator in personal_indicators)):
                        # Clean the bio text by removing common prefixes
                        cleaned_text = re.sub(r'^(bio[:\s]*|biography[:\s]*|about[:\s]*|description[:\s]*)', '', text, flags=re.IGNORECASE).strip()
                        profile_data['bio'] = cleaned_text[:500] + "..." if len(cleaned_text) > 500 else cleaned_text
                        break
            
            # Method 5: Enhanced text processing with better filtering
            if profile_data['bio'] == "Not available":
                # Look for any substantial text that might be a bio
                all_text_elements = soup.find_all(['p', 'div', 'span'], string=True)
                for element in all_text_elements:
                    text = element.get_text(strip=True)
                    if (len(text) > 50 and len(text) < 500 and
                        not any(exclude in text.lower() for exclude in ['enlisted', 'rank', 'organization', 'handle', 'profile', 'citizen number'])):
                        # Clean any label prefixes from the bio
                        cleaned_text = re.sub(r'^(bio[:\s]*|biography[:\s]*|about[:\s]*|description[:\s]*)', '', text, flags=re.IGNORECASE).strip()
                        if cleaned_text and len(cleaned_text) > 20:
                            profile_data['bio'] = cleaned_text
                            break
            
            # Create profile embed
            embed = discord.Embed(
                title=f"🚀 Star Citizen Profile",
                description=f"Profile information for **{profile_data['display_name']}**",
                color=0x00d4ff,
                url=profile_url
            )
            
            # Set embed image
            embed.set_image(url="https://i.imgur.com/BCIchL0.jpg")
            
            # Set profile picture as thumbnail if available
            if profile_data['profile_picture']:
                embed.set_thumbnail(url=profile_data['profile_picture'])
            
            # Add profile fields - only show actual values
            embed.add_field(
                name="👤 Handle",
                value=profile_data['handle'],
                inline=True
            )
            
            if profile_data['enlisted'] and profile_data['enlisted'] != "Not found":
                # Format the enlisted date for better readability
                formatted_enlisted = format_enlisted_date(profile_data['enlisted'])
                embed.add_field(
                    name="📅 Enlisted",
                    value=formatted_enlisted,
                    inline=True
                )
            
            if profile_data['rank'] and profile_data['rank'] not in ["Not found", "rank", ""]:
                embed.add_field(
                    name="🎖️ Rank",
                    value=profile_data['rank'],
                    inline=True
                )
            
            if profile_data['organization'] and profile_data['organization'] not in ["Not visible", "Not found", ""]:
                embed.add_field(
                    name="🏢 Organization",
                    value=profile_data['organization'],
                    inline=True
                )
            
            if profile_data['bio'] and profile_data['bio'] not in ["Not available", "Not found", "bio", ""]:
                embed.add_field(
                    name="📝 Bio",
                    value=profile_data['bio'],
                    inline=False
                )
            
            # Check for admin notes
            if interaction.guild:
                admin_note = db.get_admin_note(sc_handle, interaction.guild.id)
                if admin_note:
                    embed.add_field(
                        name="📋 Admin Note",
                        value=admin_note['note_content'],
                        inline=False
                    )
            
            embed.add_field(
                name="🔗 Profile Link",
                value=f"[View on RSI]({profile_url})",
                inline=False
            )
            
            embed.set_footer(text=f"RSI Profile • Requested by {interaction.user.display_name}")
            
            # Create view with admin button if user has permissions
            view = None
            if interaction.guild and interaction.user.guild_permissions.administrator:
                existing_note = db.get_admin_note(sc_handle, interaction.guild.id)
                view = ProfileAdminView(sc_handle, interaction.guild.id, existing_note is not None)
            
            await loading_message.edit(embed=embed, view=view)
            
        except Exception as e:
            logger.error(f"Error fetching profile for {sc_handle}: {str(e)}")
            error_embed = discord.Embed(
                title="❌ Profile Not Found",
                description=f"Could not retrieve profile for `{sc_handle}`.\n\nPossible reasons:\n• Invalid handle\n• Profile is private\n• RSI website issues\n• Network connectivity problems",
                color=discord.Color.red()
            )
            await loading_message.edit(embed=error_embed)
            
    except Exception as e:
        logger.error(f"Unexpected error in profile command: {str(e)}")
        try:
            error_embed = discord.Embed(
                title="❌ Error",
                description="An unexpected error occurred while fetching the profile.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=error_embed, ephemeral=True)
        except:
            pass

@bot.tree.command(name="verification_panel", description="Send a verification panel to the current channel (Admin only)")
@app_commands.default_permissions(administrator=True)
async def slash_verification_panel(interaction: discord.Interaction):
    """Send an embedded verification panel with button to the current channel"""
    try:
        await interaction.response.defer(ephemeral=True)
    except discord.NotFound:
        return
    
    # Check license enforcement
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.followup.send(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.followup.send(embed=license_embed, ephemeral=True)
        return
    
    # Get guild-specific settings
    guild_org = get_guild_organization(interaction.guild.id)
    guild_role = get_guild_verified_role(interaction.guild.id)
    
    embed = discord.Embed(
        title="🌟 Star Citizen Organization Verification",
        description=f"Welcome to **{guild_org}** verification!\n\nClick the button below to start the verification process and prove your membership in our organization.",
        color=0xfbca01
    )
    
    # Set the specified image
    if interaction.guild.banner:
        embed.set_image(url=interaction.guild.banner.url)
    
    # Set guild icon as thumbnail if available
    if interaction.guild.icon:
        embed.set_thumbnail(url=interaction.guild.icon.url)
        logger.info(f"Added guild icon thumbnail: {interaction.guild.icon.url}")
    
    embed.add_field(
        name="📋 How It Works",
        value="1. Click the **Start Verification** button\n2. Enter your Star Citizen handle\n3. Add the generated code to your SC profile bio/signature\n4. Use `/check_code` or click the complete verification button",
        inline=False
    )
    
    embed.add_field(
        name="✨ Benefits",
        value=f"• Access to exclusive {guild_role} role\n• Verified member status\n• Full server access",
        inline=False
    )
    
    embed.add_field(
        name="ℹ️ Need Help?",
        value="Use `/help` for detailed instructions or contact a server administrator.",
        inline=False
    )
    
    embed.set_footer(text=f"Verifying for: {guild_org} • Persistent verification system")
    
    try:
        # Create persistent verification view with organization link and send directly to channel as bot
        view = PersistentVerificationPanelView()
        
        # Send the embed directly to the channel without showing who triggered it
        panel_message = await interaction.channel.send(embed=embed, view=view)
        
        # Store the persistent message in the database
        embed_data = {
            'title': embed.title,
            'description': embed.description,
            'color': embed.color.value if embed.color else None,
            'fields': [{'name': f.name, 'value': f.value, 'inline': f.inline} for f in embed.fields],
            'footer': {'text': embed.footer.text} if embed.footer else None,
            'image': {'url': embed.image.url} if embed.image else None,
            'thumbnail': {'url': embed.thumbnail.url} if embed.thumbnail else None
        }
        
        persistent_view_manager.store_persistent_message(
            panel_message.id,
            panel_message.channel.id,
            interaction.guild.id,
            'verification_panel',
            embed_data
        )
        
        logger.info(f"Stored verification panel message {panel_message.id} in persistent database")
        
        # Send ephemeral confirmation to admin only
        confirmation_embed = discord.Embed(
            title="✅ Verification Panel Created",
            description="The verification panel has been posted to this channel.",
            color=discord.Color.green()
        )
        confirmation_embed.add_field(
            name="Configuration",
            value=f"**Organization:** {guild_org}\n**Verified Role:** {guild_role}",
            inline=False
        )
        confirmation_embed.add_field(
            name="⚠️ Persistent System",
            value="• Buttons never timeout\n• Works after bot restarts\n• Handles multiple users simultaneously",
            inline=False
        )
        await interaction.followup.send(embed=confirmation_embed, ephemeral=True)
        
    except Exception as e:
        error_embed = discord.Embed(
            title="❌ Error Creating Panel",
            description="Failed to create the verification panel. Please check bot permissions.",
            color=discord.Color.red()
        )
        error_embed.add_field(name="Error", value=f"```{str(e)[:500]}```", inline=False)
        await interaction.followup.send(embed=error_embed, ephemeral=True)

class ProfileAdminView(discord.ui.View):
    def __init__(self, sc_handle: str, guild_id: int, has_existing_note: bool = False):
        super().__init__(timeout=None)  # Make persistent
        self.sc_handle = sc_handle
        self.guild_id = guild_id
        self.has_existing_note = has_existing_note
        self.note_cleared = False  # Track if note has been cleared
        
        # Add appropriate buttons based on whether note exists
        if has_existing_note:
            self.add_item(EditNoteButton(sc_handle, guild_id, has_existing_note))
            self.add_item(ClearNoteButton(sc_handle, guild_id))
        else:
            self.add_item(AddNoteButton(sc_handle, guild_id, has_existing_note))

    async def on_timeout(self):
        """Handle view timeout"""
        try:
            # Disable all buttons when view times out
            for item in self.children:
                if hasattr(item, 'disabled'):
                    item.disabled = True
        except Exception as e:
            logger.error(f"Error handling ProfileAdminView timeout: {e}")

    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item):
        """Handle view errors"""
        logger.error(f"ProfileAdminView error: {error}")
        try:
            if not interaction.response.is_done():
                embed = discord.Embed(
                    title="❌ Error",
                    description="An error occurred while processing your request.",
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Error sending error response: {e}")

class AddNoteButton(discord.ui.Button):
    def __init__(self, sc_handle: str, guild_id: int, has_existing_note: bool = False):
        super().__init__(
            label='Add Note', 
            style=discord.ButtonStyle.secondary,
            custom_id=f'add_note_{sc_handle}_{guild_id}'
        )
        self.sc_handle = sc_handle
        self.guild_id = guild_id
        self.has_existing_note = has_existing_note
    
    async def callback(self, interaction: discord.Interaction):
        try:
            # Check if interaction is expired
            if interaction.is_expired():
                logger.warning(f"Interaction expired for add note button from {interaction.user}")
                return
            
            # Check if user has administrator permissions
            if not interaction.user.guild_permissions.administrator:
                embed = discord.Embed(
                    title="❌ Access Denied",
                    description="Only server administrators can add notes.",
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            modal = AdminNoteModal(self.sc_handle, self.guild_id, "", is_edit=False)
            await interaction.response.send_modal(modal)
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded for add note from {interaction.user}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired/unknown) for add note from {interaction.user}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Unknown interaction for add note from {interaction.user}")
                return
            logger.error(f"HTTP error in add note button: {e}")
            await self._send_error_response(interaction, "Network error occurred. Please try again.")
        except Exception as e:
            logger.error(f"Error in add note button: {e}")
            await self._send_error_response(interaction, "An error occurred. Please try again.")
    
    async def _send_error_response(self, interaction: discord.Interaction, message: str):
        """Send error response safely"""
        try:
            if not interaction.response.is_done():
                embed = discord.Embed(
                    title="❌ Error",
                    description=message,
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Failed to send error response: {e}")

class EditNoteButton(discord.ui.Button):
    def __init__(self, sc_handle: str, guild_id: int, has_existing_note: bool = False):
        super().__init__(
            label='Edit Note', 
            style=discord.ButtonStyle.secondary,
            custom_id=f'edit_note_{sc_handle}_{guild_id}'
        )
        self.sc_handle = sc_handle
        self.guild_id = guild_id
        self.has_existing_note = has_existing_note
    
    async def callback(self, interaction: discord.Interaction):
        try:
            # Check if interaction is expired
            if interaction.is_expired():
                logger.warning(f"Interaction expired for edit note button from {interaction.user}")
                return
            
            # Check if note has been cleared
            if hasattr(self.view, 'note_cleared') and self.view.note_cleared:
                embed = discord.Embed(
                    title="❌ Action Not Available",
                    description="This note has been cleared and can no longer be edited.",
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Check if user has administrator permissions
            if not interaction.user.guild_permissions.administrator:
                embed = discord.Embed(
                    title="❌ Access Denied",
                    description="Only server administrators can edit notes.",
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Get existing note content
            existing_note = db.get_admin_note(self.sc_handle, self.guild_id)
            existing_content = existing_note['note_content'] if existing_note else ""
            
            modal = AdminNoteModal(self.sc_handle, self.guild_id, existing_content, is_edit=True)
            await interaction.response.send_modal(modal)
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded for edit note from {interaction.user}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired/unknown) for edit note from {interaction.user}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Unknown interaction for edit note from {interaction.user}")
                return
            logger.error(f"HTTP error in edit note button: {e}")
            await self._send_error_response(interaction, "Network error occurred. Please try again.")
        except Exception as e:
            logger.error(f"Error in edit note button: {e}")
            await self._send_error_response(interaction, "An error occurred. Please try again.")
    
    async def _send_error_response(self, interaction: discord.Interaction, message: str):
        """Send error response safely"""
        try:
            if not interaction.response.is_done():
                embed = discord.Embed(
                    title="❌ Error",
                    description=message,
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Failed to send error response: {e}")

class ClearNoteButton(discord.ui.Button):
    def __init__(self, sc_handle: str, guild_id: int):
        super().__init__(
            label='Clear Note', 
            style=discord.ButtonStyle.danger,
            custom_id=f'clear_note_{sc_handle}_{guild_id}'
        )
        self.sc_handle = sc_handle
        self.guild_id = guild_id
    
    async def callback(self, interaction: discord.Interaction):
        try:
            # Check if interaction is expired
            if interaction.is_expired():
                logger.warning(f"Interaction expired for clear note button from {interaction.user}")
                return
            
            # Check if note has been cleared
            if hasattr(self.view, 'note_cleared') and self.view.note_cleared:
                embed = discord.Embed(
                    title="❌ Action Not Available",
                    description="This note has already been cleared.",
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Check if user has administrator permissions
            if not interaction.user.guild_permissions.administrator:
                embed = discord.Embed(
                    title="❌ Access Denied",
                    description="Only server administrators can clear notes.",
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Remove the note from database
            success = db.delete_admin_note(self.sc_handle, self.guild_id)
            
            if success:
                # Set the note_cleared flag
                self.view.note_cleared = True
                
                # Remove all buttons from the view
                self.view.clear_items()
                
                embed = discord.Embed(
                    title="✅ Note Cleared",
                    description=f"Admin note for `{self.sc_handle}` has been removed.",
                    color=discord.Color.green()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
                # Update the original message to remove buttons completely
                try:
                    await interaction.edit_original_response(view=self.view)
                except:
                    pass
            else:
                embed = discord.Embed(
                    title="❌ Error",
                    description="Failed to clear the note. It may not exist.",
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded for clear note from {interaction.user}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired/unknown) for clear note from {interaction.user}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Unknown interaction for clear note from {interaction.user}")
                return
            logger.error(f"HTTP error in clear note button: {e}")
            await self._send_error_response(interaction, "Network error occurred. Please try again.")
        except Exception as e:
            logger.error(f"Error in clear note button: {e}")
            await self._send_error_response(interaction, "An error occurred. Please try again.")
    
    async def _send_error_response(self, interaction: discord.Interaction, message: str):
        """Send error response safely"""
        try:
            if not interaction.response.is_done():
                embed = discord.Embed(
                    title="❌ Error",
                    description=message,
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Failed to send error response: {e}")

class AdminNoteModal(discord.ui.Modal, title='Admin Note'):
    def __init__(self, sc_handle: str, guild_id: int, existing_content: str = "", is_edit: bool = False):
        super().__init__()
        self.sc_handle = sc_handle
        self.guild_id = guild_id
        self.is_edit = is_edit
        
        # Set up the text input with existing content if available
        self.note_input.default = existing_content
        if is_edit:
            self.title = f'Edit Note for {sc_handle}'
        else:
            self.title = f'Add Note for {sc_handle}'
    
    note_input = discord.ui.TextInput(
        label='Admin Note',
        placeholder='Enter admin note for this user profile...',
        style=discord.TextStyle.paragraph,
        required=True,
        max_length=1000
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            note_content = self.note_input.value.strip()
            
            if not note_content:
                embed = discord.Embed(
                    title="❌ Invalid Note",
                    description="Note cannot be empty.",
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Save the note to database
            success = db.add_admin_note(self.sc_handle, self.guild_id, interaction.user.id, note_content)
            
            if success:
                embed = discord.Embed(
                    title="✅ Note Saved",
                    description=f"Admin note has been saved for **{self.sc_handle}**.",
                    color=discord.Color.green()
                )
                embed.add_field(
                    name="Note Content",
                    value=note_content,
                    inline=False
                )
                logger.info(f"Admin note saved for {self.sc_handle} by {interaction.user.id}")
            else:
                embed = discord.Embed(
                    title="❌ Error",
                    description="Failed to save admin note. Please try again.",
                    color=discord.Color.red()
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in admin note modal submit: {e}")
            try:
                embed = discord.Embed(
                    title="❌ Error",
                    description="An error occurred while saving the note.",
                    color=discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
            except:
                pass

@bot.tree.command(name="scstatus", description="Send current Star Citizen service status to updates channel")
@app_commands.default_permissions(administrator=True)
async def slash_sc_status(interaction: discord.Interaction):
    """Admin command to manually send current Star Citizen status"""
    try:
        # Check if interaction is still valid before deferring
        if not interaction.response.is_done():
            await interaction.response.defer(ephemeral=True)
        
        guild_id = interaction.guild.id if interaction.guild else None
        if not guild_id:
            await safe_followup(interaction, "❌ This command can only be used in a server.", ephemeral=True)
            return
        
        # Check if guild has updates channel configured
        guild_config = guild_config_db.get_guild_config(guild_id)
        updates_channel_id = guild_config.get('updates_channel_id') if guild_config else None
        
        if not updates_channel_id:
            embed = discord.Embed(
                title="❌ No Updates Channel",
                description="This server doesn't have an updates channel configured.\n\nUse `/setupdateschannel` to set one first.",
                color=discord.Color.red()
            )
            await safe_followup(interaction, embed=embed, ephemeral=True)
            return
        
        # Get the updates channel
        updates_channel = interaction.guild.get_channel(updates_channel_id)
        if not updates_channel:
            embed = discord.Embed(
                title="❌ Channel Not Found",
                description="The configured updates channel no longer exists.\n\nUse `/setupdateschannel` to configure a new one.",
                color=discord.Color.red()
            )
            await safe_followup(interaction, embed=embed, ephemeral=True)
            return
        
        # Create status monitor instance and send enhanced status
        from utils.status_monitor import SCStatusMonitor
        temp_monitor = SCStatusMonitor(bot, guild_config_db)
        
        # Create session for fresh data fetch
        await temp_monitor.create_session()
        
        # Force fresh data fetch by clearing any cached data
        temp_monitor.last_status_check = {}
        temp_monitor.last_check_time = None
        
        # Fetch current status data
        status_data = await temp_monitor.fetch_status_data()
        if not status_data:
            embed = discord.Embed(
                title="❌ Status Data Unavailable",
                description="Unable to fetch current Star Citizen status. APIs may be temporarily unavailable.",
                color=discord.Color.red()
            )
            await safe_followup(interaction, embed=embed, ephemeral=True)
            return
        
        # Create comprehensive status embed
        status_embed = await temp_monitor.create_comprehensive_status_embed(guild_id, status_data)
        if status_embed:
            # Set outage image
            status_embed.set_image(url="https://i.ibb.co/4nBr27ML/BCIch-L0-jpg.webp")
            await updates_channel.send(embed=status_embed)
            
            # Send monitoring activation notification
            monitoring_embed = discord.Embed(
                title="⚡ Star Citizen Status Monitoring",
                description="**Real-time monitoring is now ACTIVE for this server**\n\n🚀 You'll receive instant notifications for service changes, outages, and restorations across all Star Citizen infrastructure.",
                color=0x00d4ff,  # Star Citizen blue
                timestamp=discord.utils.utcnow()
            )
            
            # Add thumbnail image
            monitoring_embed.set_thumbnail(url="https://i.imgur.com/Qr4nQJ6.png")  # Star Citizen logo
            
            monitoring_embed.add_field(
                name="⚙️ **Monitoring Features**",
                value="""
                🔹 **Real-time tracking** - 2-minute intervals
                🔹 **Instant alerts** - Outage notifications
                🔹 **Performance monitoring** - Degradation detection
                🔹 **Recovery updates** - Service restoration alerts
                🔹 **Multi-source data** - RSI + fallback APIs
                """,
                inline=True
            )
            monitoring_embed.add_field(
                name="🎮 **Tracked Services**",
                value="""
                🌐 **Platform** - Login/Launcher
                🚀 **Persistent Universe** - Live servers
                🎯 **Electronic Access** - Game access
                ⚔️ **Arena Commander** - Combat module
                🏃 **Star Marine** - FPS module
                📡 **RSI Website** - Web services
                """,
                inline=True
            )
            monitoring_embed.add_field(
                name="📈 **Status Coverage**",
                value="```yaml\nOperational: ✅ Green\nDegraded:    🟡 Yellow\nOutage:      🔴 Red\nMaintenance: 🔧 Blue```",
                inline=False
            )
            
            # Add real-time API status information
            api_status = await temp_monitor.get_api_status_info()
            monitoring_embed.add_field(
                name="🔌 **Data Sources**",
                value=api_status,
                inline=False
            )
            monitoring_embed.set_footer(
                text="🛡️ Powered by RSI Status API • Monitoring initiated",
                icon_url="https://i.imgur.com/8qvl9Zy.png"
            )
            monitoring_msg = await updates_channel.send(embed=monitoring_embed)
            logger.info(f"Successfully sent monitoring activation message (ID: {monitoring_msg.id}) to {updates_channel.name} in {interaction.guild.name}")
            
            embed = discord.Embed(
                title="✅ Status Update & Monitoring Activated",
                description=f"Current status and monitoring notification sent to {updates_channel.mention}",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Status Summary",
                value=await temp_monitor.get_system_health_summary(status_data),
                inline=False
            )
            await safe_followup(interaction, embed=embed, ephemeral=True)
        else:
            embed = discord.Embed(
                title="❌ Status Embed Creation Failed",
                description="Could not create status embed. Check logs for details.",
                color=discord.Color.red()
            )
            await safe_followup(interaction, embed=embed, ephemeral=True)
            
    except Exception as e:
        logger.error(f"Error in slash_sc_status: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while sending the status update. Please try again.",
            color=discord.Color.red()
        )
        await safe_followup(interaction, embed=embed, ephemeral=True)

@bot.tree.command(name="botstatus", description="Display bot system status and uptime")
async def slash_bot_status(interaction: discord.Interaction):
    """Display comprehensive bot status information"""
    try:
        await interaction.response.defer(ephemeral=True)
        
        # Calculate uptime
        current_time = time.time()
        uptime_seconds = current_time - bot_start_time
        uptime_hours = int(uptime_seconds // 3600)
        uptime_minutes = int((uptime_seconds % 3600) // 60)
        uptime_display = f"{uptime_hours}h {uptime_minutes}m"
        
        # Get bot latency (ping)
        latency_ms = round(bot.latency * 1000, 2)
        
        # Test database connection
        try:
            # Quick database test
            start_time = time.time()
            verification_count = db.get_verification_count()
            db_ping = round((time.time() - start_time) * 1000, 2)
            database_status = "🟢 Online"
            database_ping = f"{db_ping}ms"
        except Exception as db_error:
            database_status = "🔴 Error"
            database_ping = f"Error: {str(db_error)[:30]}..."
        
        # Get guild count
        guild_count = len(bot.guilds)
        
        # Get total verified users
        try:
            verified_count = len(db.get_all_verified_users())
        except:
            verified_count = "Unknown"
        
        # Determine overall status color
        if database_status.startswith("🔴") or latency_ms > 500:
            status_color = discord.Color.red()
            overall_status = "🔴 Degraded"
        elif latency_ms > 200:
            status_color = discord.Color.orange()
            overall_status = "🟡 Slow"
        else:
            status_color = discord.Color.green()
            overall_status = "🟢 Operational"
        
        embed = discord.Embed(
            title="🤖 Bot System Status",
            description=f"**Overall Status:** {overall_status}",
            color=status_color,
            timestamp=discord.utils.utcnow()
        )
        
        # System Core Information
        embed.add_field(
            name="⏱️ Uptime",
            value=f"```\n{uptime_display}```",
            inline=True
        )
        
        embed.add_field(
            name="📡 Latency",
            value=f"```\n{latency_ms}ms```",
            inline=True
        )
        
        embed.add_field(
            name="🔄 Restart",
            value=f"<t:{int(bot_start_time)}:R>",
            inline=True
        )
        
        # Database & Storage
        embed.add_field(
            name="💾 Database",
            value=f"```\n{database_status}\n{database_ping}```",
            inline=True
        )
        
        # Server & User Statistics
        embed.add_field(
            name="🌐 Servers",
            value=f"```\n{guild_count} guilds```",
            inline=True
        )
        
        embed.add_field(
            name="✅ Users",
            value=f"```\n{verified_count} verified```",
            inline=True
        )
        
        # Comprehensive Monitoring Status
        monitor_details = []
        if status_monitor:
            monitor_details.append("🟢 Status Monitor: Active")
            monitor_details.append("⏱️ Check Interval: 2min (Real-time)")
            
            # Get monitoring statistics
            try:
                last_check = getattr(status_monitor, 'last_check_time', None)
                check_count = getattr(status_monitor, 'check_count', 0)
                success_count = getattr(status_monitor, 'success_count', 0)
                error_count = getattr(status_monitor, 'error_count', 0)
                monitoring_stats = getattr(status_monitor, 'monitoring_stats', {})
                
                if last_check:
                    monitor_details.append(f"🔄 Last Check: <t:{int(last_check)}:R>")
                else:
                    monitor_details.append("🔄 Last Check: Starting...")
                
                # Success rate calculation
                if check_count > 0:
                    success_rate = (success_count / check_count) * 100
                    monitor_details.append(f"📈 Success Rate: {success_rate:.1f}%")
                    monitor_details.append(f"✅ Total Checks: {check_count}")
                    
                    if error_count > 0:
                        monitor_details.append(f"❌ Errors: {error_count}")
                
                # API usage statistics
                if monitoring_stats:
                    rsi_attempts = monitoring_stats.get('rsi_api_attempts', 0)
                    rsi_success = monitoring_stats.get('rsi_api_success', 0)
                    sc_attempts = monitoring_stats.get('sc_api_attempts', 0)
                    sc_success = monitoring_stats.get('sc_api_success', 0)
                    fallback_usage = monitoring_stats.get('fallback_usage', 0)
                    
                    if rsi_attempts > 0:
                        rsi_rate = (rsi_success / rsi_attempts) * 100
                        monitor_details.append(f"🌐 RSI API: {rsi_rate:.0f}% ({rsi_success}/{rsi_attempts})")
                    
                    if sc_attempts > 0:
                        sc_rate = (sc_success / sc_attempts) * 100
                        monitor_details.append(f"🚀 SC API: {sc_rate:.0f}% ({sc_success}/{sc_attempts})")
                    
                    if fallback_usage > 0:
                        monitor_details.append(f"🔄 Fallbacks: {fallback_usage}")
                        
            except Exception as stats_error:
                monitor_details.append("📊 Stats: Unavailable")
        else:
            monitor_details.append("🔴 Status Monitor: Offline")
            monitor_details.append("⚠️ Real-time monitoring disabled")
            
        embed.add_field(
            name="📊 Monitoring System",
            value="\n".join(monitor_details),
            inline=False
        )
        
        # API Integration Status with Live Testing
        api_details = []
        sc_api_key = os.getenv('STARCITIZEN_API_KEY')
        
        if sc_api_key:
            api_details.append("🔑 StarCitizen API: Available")
            # Test StarCitizen API connectivity
            try:
                from utils.status_monitor import SCStatusMonitor
                temp_monitor = SCStatusMonitor(bot, guild_config_db)
                # Quick API test
                sc_data = await temp_monitor.fetch_sc_api_data()
                if sc_data:
                    api_details.append("🟢 SC API Test: Success")
                else:
                    api_details.append("🔴 SC API Test: Failed")
            except Exception as api_error:
                api_details.append(f"🔴 SC API Test: Error")
        else:
            api_details.append("🟡 StarCitizen API: Not Set")
        
        # Test RSI Status API
        try:
            import aiohttp
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            timeout = aiohttp.ClientTimeout(total=5)
            
            async with aiohttp.ClientSession(timeout=timeout) as test_session:
                async with test_session.get(
                    'https://status.robertsspaceindustries.com/api/v2/status.json',
                    headers=headers
                ) as response:
                    if response.status == 200:
                        api_details.append("🟢 RSI API Test: Success")
                    elif response.status == 403:
                        api_details.append("🟡 RSI API Test: 403 (Fallback)")
                    else:
                        api_details.append(f"🔴 RSI API Test: {response.status}")
        except Exception:
            api_details.append("🔴 RSI API Test: Failed")
        
        embed.add_field(
            name="🔗 API Status",
            value="\n".join(api_details),
            inline=False
        )
        
        # Guild Configuration Statistics
        configured_guilds = 0
        updates_channels = 0
        log_channels = 0
        
        try:
            all_configs = guild_config_db.get_all_guild_configs()
            for config in all_configs:
                configured_guilds += 1
                if config.get('updates_channel_id'):
                    updates_channels += 1
                if config.get('log_channel_id'):
                    log_channels += 1
        except Exception:
            pass
        
        guild_stats = []
        guild_stats.append(f"📊 Total Guilds: {guild_count}")
        guild_stats.append(f"⚙️ Configured: {configured_guilds}")
        guild_stats.append(f"📢 Updates Channels: {updates_channels}")
        guild_stats.append(f"📝 Log Channels: {log_channels}")
        
        embed.add_field(
            name="🏰 Guild Statistics",
            value="\n".join(guild_stats),
            inline=True
        )
        
        # Performance Metrics
        if latency_ms < 100:
            perf_indicator = "🟢 Excellent"
        elif latency_ms < 200:
            perf_indicator = "🟡 Good"
        elif latency_ms < 500:
            perf_indicator = "🟠 Fair"
        else:
            perf_indicator = "🔴 Poor"
            
        perf_details = []
        perf_details.append(f"📊 Overall: {perf_indicator}")
        perf_details.append(f"📡 Discord: {latency_ms}ms")
        perf_details.append(f"💾 Database: {database_ping}")
        
        embed.add_field(
            name="⚡ Performance",
            value="\n".join(perf_details),
            inline=True
        )
        
        # Set bot avatar as thumbnail
        if bot.user.avatar:
            embed.set_thumbnail(url=bot.user.avatar.url)
        
        embed.set_footer(
            text=f"Bot ID: {bot.user.id} • Started: {int(bot_start_time)}",
            icon_url=bot.user.avatar.url if bot.user.avatar else None
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in bot status command: {e}")
        
        # Check if interaction has been responded to
        try:
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)
            
            error_embed = discord.Embed(
                title="❌ Status Check Failed",
                description=f"Unable to retrieve bot status information.\nError: {str(e)[:100]}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=error_embed, ephemeral=True)
        except Exception as followup_error:
            logger.error(f"Failed to send error response: {followup_error}")

# Bot Manager System - Uses database for persistence
BOT_OWNER_ID = 272659147974148096  # Hardcoded bot owner ID

def is_bot_manager(user_id: int) -> bool:
    """Check if user is a bot manager or bot owner"""
    if user_id == BOT_OWNER_ID:
        return True
    return db.is_bot_manager(user_id)

async def safe_followup(interaction: discord.Interaction, content: str = None, *, embed: discord.Embed = None, ephemeral: bool = False):
    """Safely send a followup message, handling expired interactions"""
    try:
        if interaction.response.is_done():
            return await interaction.followup.send(content=content, embed=embed, ephemeral=ephemeral)
        else:
            return await interaction.response.send_message(content=content, embed=embed, ephemeral=ephemeral)
    except discord.NotFound:
        logger.warning(f"Interaction expired for user {interaction.user.id}")
        return None
    except Exception as e:
        logger.error(f"Error sending interaction response: {e}")
        return None

async def safe_edit_response(interaction: discord.Interaction, content: str = None, *, embed: discord.Embed = None):
    """Safely edit an interaction response, handling expired interactions"""
    try:
        return await interaction.edit_original_response(content=content, embed=embed)
    except discord.NotFound:
        logger.warning(f"Interaction expired for user {interaction.user.id}")
        return None
    except Exception as e:
        logger.error(f"Error editing interaction response: {e}")
        return None

def check_license_or_send_prompt():
    """Decorator to check license and send activation prompt if needed"""
    def decorator(func):
        async def wrapper(interaction: discord.Interaction, *args, **kwargs):
            # Bot manager commands bypass license check
            if is_bot_manager(interaction.user.id):
                return await func(interaction, *args, **kwargs)
            
            # Check if guild has active license
            if not licensing_system.check_guild_license(interaction.guild.id):
                embed = discord.Embed(
                    title="🔒 License Required",
                    description="This server requires an active license to use bot commands.",
                    color=discord.Color.orange()
                )
                embed.add_field(
                    name="How to activate:",
                    value="1. Get a license code from a bot manager\n2. Click the button below\n3. Enter your CARTEL-XXXXXXXXXXXXXXX code",
                    inline=False
                )
                embed.set_footer(text="Contact your server administrators for a license code")
                
                view = LicensePromptView()
                await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
                return
            
            # License is active, proceed with command
            return await func(interaction, *args, **kwargs)
        return wrapper
    return decorator

def add_bot_manager(user_id: int, added_by: int) -> bool:
    """Add a user as bot manager"""
    return db.add_bot_manager(user_id, added_by)

def remove_bot_manager(user_id: int) -> bool:
    """Remove a user as bot manager"""
    return db.remove_bot_manager(user_id)

def get_bot_managers() -> list:
    """Get list of all bot managers"""
    managers = db.get_all_bot_managers()
    return [manager['user_id'] for manager in managers]

# Import and initialize monetization system after is_bot_manager is defined
from utils.monetization import MonetizationSystem
monetization_system = MonetizationSystem()

@bot.tree.command(name="add_bot_manager", description="Add a user as bot manager (Bot Manager only)")
@app_commands.describe(user="User to add as bot manager")
async def add_bot_manager_command(interaction: discord.Interaction, user: discord.User):
    """Add a user as bot manager"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is already a bot manager or is the bot owner
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can add other bot managers.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    if user.bot:
        embed = discord.Embed(
            title="❌ Invalid User",
            description="Cannot add bots as bot managers.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    if is_bot_manager(user.id):
        embed = discord.Embed(
            title="⚠️ Already Manager",
            description=f"{user.display_name} is already a bot manager.",
            color=discord.Color.orange()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    success = add_bot_manager(user.id, interaction.user.id)
    if not success:
        embed = discord.Embed(
            title="❌ Database Error",
            description="Failed to add bot manager. Please try again.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    embed = discord.Embed(
        title="✅ Bot Manager Added",
        description=f"{user.display_name} has been added as a bot manager.",
        color=discord.Color.green()
    )
    embed.add_field(
        name="New Permissions",
        value="• Service notification management\n• Bot status monitoring\n• Cross-server configuration",
        inline=False
    )
    await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="remove_bot_manager", description="Remove a user as bot manager (Bot Manager only)")
@app_commands.describe(user="User to remove as bot manager")
async def remove_bot_manager_command(interaction: discord.Interaction, user: discord.User):
    """Remove a user as bot manager"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is a bot manager or is the bot owner
    if not is_bot_manager(interaction.user.id) and interaction.user.id != 272659147974148096:
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can remove other bot managers.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    if not is_bot_manager(user.id):
        embed = discord.Embed(
            title="⚠️ Not a Manager",
            description=f"{user.display_name} is not a bot manager.",
            color=discord.Color.orange()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    remove_bot_manager(user.id)
    
    embed = discord.Embed(
        title="✅ Bot Manager Removed",
        description=f"{user.display_name} has been removed as a bot manager.",
        color=discord.Color.green()
    )
    await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="list_bot_managers", description="List all bot managers (Bot Manager only)")
async def list_bot_managers_command(interaction: discord.Interaction):
    """List all bot managers"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id) and interaction.user.id != 272659147974148096:
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can view the manager list.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    managers = db.get_all_bot_managers()
    
    embed = discord.Embed(
        title="👥 Bot Managers",
        color=discord.Color.blue()
    )
    
    manager_list = []
    
    # Add bot owner first
    try:
        owner = bot.get_user(BOT_OWNER_ID)
        if owner:
            manager_list.append(f"• {owner.display_name} (`{owner.id}`) - **Bot Owner**")
        else:
            manager_list.append(f"• Unknown User (`{BOT_OWNER_ID}`) - **Bot Owner**")
    except:
        manager_list.append(f"• Unknown User (`{BOT_OWNER_ID}`) - **Bot Owner**")
    
    # Add database managers
    for manager in managers[:9]:  # Limit to 9 + owner = 10 total
        try:
            user = bot.get_user(manager['user_id'])
            added_by = bot.get_user(manager['added_by'])
            
            if user and added_by:
                manager_list.append(f"• {user.display_name} (`{user['user_id']}`) - Added by {added_by.display_name}")
            elif user:
                manager_list.append(f"• {user.display_name} (`{user.id}`) - Added by Unknown User")
            else:
                manager_list.append(f"• Unknown User (`{manager['user_id']}`)")
        except:
            manager_list.append(f"• Unknown User (`{manager['user_id']}`)")
    
    embed.add_field(
        name="Current Managers",
        value="\n".join(manager_list) if manager_list else "Only bot owner configured",
        inline=False
    )
    
    total_managers = len(managers) + 1  # +1 for bot owner
    embed.set_footer(text=f"Total: {total_managers} manager(s)")
    
    if len(managers) > 9:
        embed.description = f"Showing first 10 of {total_managers} managers"
    
    await interaction.followup.send(embed=embed, ephemeral=True)





@bot.tree.command(name="set_lifecycle_channel", description="Set channel for bot lifecycle notifications (Bot Manager only)")
@app_commands.describe(channel="Channel to receive bot startup/shutdown notifications")
async def set_lifecycle_channel(interaction: discord.Interaction, channel: discord.TextChannel):
    """Set channel for bot lifecycle notifications"""
    # Check if interaction is already responded to
    if interaction.response.is_done():
        logger.warning("Interaction already acknowledged in set_lifecycle_channel")
        return
    
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can set lifecycle channels.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    try:
        # Store the lifecycle channel in guild config
        success = guild_config_db.set_lifecycle_channel(interaction.guild.id, channel.id)
        
        if success:
            embed = discord.Embed(
                title="✅ Lifecycle Channel Set",
                description=f"Bot lifecycle notifications will be sent to {channel.mention}",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Notifications Include",
                value="• Bot startup\n• Bot shutdown\n• Bot restart\n• Service status updates",
                inline=False
            )
        else:
            embed = discord.Embed(
                title="❌ Database Error",
                description="Failed to save lifecycle channel configuration.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error setting lifecycle channel: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description=f"Failed to set lifecycle channel: {str(e)}",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

# Announcement System Commands
@bot.tree.command(name="announcement", description="Create and manage announcements with custom backgrounds (Bot Manager only)")
@app_commands.describe(
    action="Choose what to do with announcements",
    title="Title for the announcement",
    content="Content of the announcement",
    background="Background style for the announcement image",
    color="Color for the announcement (hex format like #FF0000)",
    options="Additional options (format: key=value, key2=value2)"
)
@app_commands.choices(action=[
    app_commands.Choice(name="Create General Announcement", value="create_general"),
    app_commands.Choice(name="Create Recruitment Announcement", value="create_recruitment"),
    app_commands.Choice(name="Configure Settings", value="configure"),
    app_commands.Choice(name="Manage Recruitment Status", value="recruitment_status"),
    app_commands.Choice(name="View History", value="history"),
    app_commands.Choice(name="Management Panel", value="panel")
])
@app_commands.choices(background=[
    app_commands.Choice(name="Space", value="space"),
    app_commands.Choice(name="Gradient", value="gradient"),
    app_commands.Choice(name="Dark", value="dark"),
    app_commands.Choice(name="Gaming", value="gaming"),
    app_commands.Choice(name="Professional", value="professional"),
    app_commands.Choice(name="Custom URL", value="custom")
])
async def announcement_command(interaction: discord.Interaction, action: str, title: str = None, content: str = None, background: str = "space", color: str = "#7289DA", options: str = None):
    """Handle announcement system commands"""
    
    # Check if user is a bot manager first
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can manage announcements.",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    try:
        # Handle modal actions first (without deferring)
        if action in ["create_general", "create_recruitment"]:
            # Check if interaction is already responded to
            if interaction.response.is_done():
                logger.warning("Announcement interaction already responded to")
                return
            
            # Create announcement with modal
            from utils.announcement_views import AnnouncementModal
            modal = AnnouncementModal(announcement_system, action.replace("create_", ""), interaction.guild_id)
            
            # Show modal for user to fill in details
            await interaction.response.send_modal(modal)
            return
            
        elif action == "configure":
            # Check if interaction is already responded to
            if interaction.response.is_done():
                logger.warning("Announcement config interaction already responded to")
                return
            
            # Show configuration modal
            from utils.announcement_views import AnnouncementConfigModal
            modal = AnnouncementConfigModal(announcement_system)
            await interaction.response.send_modal(modal)
            return
            
        elif action == "recruitment_status":
            # Check if interaction is already responded to
            if interaction.response.is_done():
                logger.warning("Recruitment status interaction already responded to")
                return
            
            # Show recruitment status modal
            from utils.announcement_views import RecruitmentStatusModal
            modal = RecruitmentStatusModal(announcement_system)
            await interaction.response.send_modal(modal)
            return
        
        # For other actions, defer the response
        await interaction.response.defer(ephemeral=True)
        
        if action == "panel":
            # Show management panel
            from utils.announcement_views import AnnouncementManagementView
            view = AnnouncementManagementView(announcement_system)
            
            embed = discord.Embed(
                title="📢 Announcement Management Panel",
                description="Select an action to manage announcements and recruitment status.",
                color=discord.Color.blue()
            )
            embed.add_field(
                name="Available Actions",
                value="• Create announcements with custom backgrounds\n• Manage recruitment status\n• Configure settings\n• View announcement history",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            
        elif action == "history":
            # Show announcement history
            history = announcement_system.get_announcement_history(interaction.guild.id)
            
            if not history:
                embed = discord.Embed(
                    title="📋 Announcement History",
                    description="No announcements found for this server.",
                    color=discord.Color.blue()
                )
            else:
                embed = discord.Embed(
                    title="📋 Announcement History",
                    description=f"Recent announcements for **{interaction.guild.name}**",
                    color=discord.Color.blue()
                )
                
                for i, announcement in enumerate(history[:5], 1):
                    embed.add_field(
                        name=f"{i}. {announcement['title']}",
                        value=f"Type: {announcement['announcement_type'].title()}\nAuthor: {announcement['author_name']}\nDate: <t:{int(announcement['created_at'])}:R>",
                        inline=False
                    )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
    except discord.InteractionResponded:
        logger.debug("Announcement interaction already responded to (modal sent)")
        return
    except discord.NotFound as e:
        logger.error(f"Discord interaction not found in announcement command: {e}")
        return
    except Exception as e:
        logger.error(f"Error in announcement command: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description=f"An error occurred: {str(e)}",
            color=discord.Color.red()
        )
        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except discord.InteractionResponded:
            logger.debug("Could not send error message - interaction already responded")
        except discord.NotFound:
            logger.debug("Could not send error message - interaction not found")
        except Exception as followup_error:
            logger.error(f"Failed to send error response: {followup_error}")

# Server Name Management Commands
@bot.tree.command(name="add-server-name", description="Add a single server name to rotation (Bot Manager only)")
@app_commands.describe(
    name="Server name to add (supports {crypto_price} tokens like {btc_price}, {eth_price})"
)
async def add_server_name_command(interaction: discord.Interaction, name: str):
    """Add a single server name to the rotation system"""
    try:
        # Check if user is a bot manager BEFORE deferring
        if not is_bot_manager(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only bot managers can manage server names.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Now defer the interaction
        await interaction.response.defer(ephemeral=True)
        
        # Validate name length
        if len(name) > 100:
            embed = discord.Embed(
                title="❌ Name Too Long",
                description="Server name must be 100 characters or less.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Check if this is the first name being added
        existing_names = server_name_manager.get_guild_names(interaction.guild.id)
        is_first_addition = len(existing_names) == 0
        
        # Add the server name
        success = server_name_manager.add_server_name(interaction.guild.id, name, interaction.user.id)
        
        if success:
            # Process dynamic tokens if present
            processed_name = await server_name_manager.process_dynamic_name(name)
            
            # If this is the first name, automatically change server name
            if is_first_addition:
                try:
                    await interaction.guild.edit(name=processed_name)
                    logger.info(f"Changed server name to '{processed_name}' for guild {interaction.guild.id}")
                    name_changed = True
                except discord.Forbidden:
                    logger.warning(f"No permission to change server name for guild {interaction.guild.id}")
                    name_changed = False
                except Exception as e:
                    logger.error(f"Error changing server name: {e}")
                    name_changed = False
            else:
                name_changed = False
            
            embed = discord.Embed(
                title="✅ Server Name Added",
                description=f"Successfully added server name to rotation!",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Added Name",
                value=f"`{name}`",
                inline=False
            )
            
            if processed_name != name:
                embed.add_field(
                    name="Preview with Live Prices",
                    value=f"`{processed_name}`",
                    inline=False
                )
            
            if name_changed:
                embed.add_field(
                    name="Server Name Changed",
                    value="✅ Server name automatically changed to first name",
                    inline=False
                )
            
            # Get current count
            updated_names = server_name_manager.get_guild_names(interaction.guild.id)
            embed.add_field(
                name="Total Names",
                value=f"{len(updated_names)} names configured",
                inline=True
            )
            
            # Check if rotation is enabled
            config = server_name_manager.get_guild_config(interaction.guild.id)
            if config and config.get('rotation_enabled', False):
                embed.add_field(
                    name="Rotation Status",
                    value="✅ Active",
                    inline=True
                )
            else:
                embed.add_field(
                    name="Rotation Status",
                    value="⏸️ Stopped",
                    inline=True
                )
            
            embed.set_footer(text="Use /server-names to manage rotation settings")
            
        else:
            embed = discord.Embed(
                title="❌ Failed to Add",
                description="Failed to add server name. It may already exist or there was a database error.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in add-server-name command: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while adding the server name.",
            color=discord.Color.red()
        )
        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except:
            pass

@bot.tree.command(name="set-rotation-interval", description="Change server name rotation interval (Bot Manager only)")
@app_commands.describe(
    hours="Hours between name changes (1-24)"
)
async def set_rotation_interval_command(interaction: discord.Interaction, hours: int):
    """Change the rotation interval for server names"""
    try:
        # Check if user is a bot manager BEFORE deferring
        if not is_bot_manager(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only bot managers can manage server names.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Now defer the interaction
        await interaction.response.defer(ephemeral=True)
        
        # Validate interval
        if hours < 1 or hours > 24:
            embed = discord.Embed(
                title="❌ Invalid Interval",
                description="Rotation interval must be between 1 and 24 hours.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Get current config
        config = server_name_manager.get_guild_config(interaction.guild.id)
        if not config:
            # Create default config if none exists
            server_name_manager.create_default_config(interaction.guild.id, interaction.guild.name)
        
        # Update the rotation interval
        success = server_name_manager.update_guild_config(
            interaction.guild.id,
            rotation_interval_hours=hours
        )
        
        if success:
            embed = discord.Embed(
                title="✅ Interval Updated",
                description=f"Server name rotation interval changed to {hours} hours.",
                color=discord.Color.green()
            )
            
            # Show current status
            updated_config = server_name_manager.get_guild_config(interaction.guild.id)
            names = server_name_manager.get_guild_names(interaction.guild.id)
            
            embed.add_field(
                name="Current Settings",
                value=f"• Interval: {hours} hours\n• Mode: {updated_config.get('rotation_mode', 'sequential').title()}\n• Names: {len(names)} configured",
                inline=False
            )
            
            if updated_config.get('rotation_enabled', False):
                embed.add_field(
                    name="Rotation Status",
                    value="✅ Active - New interval will apply to next rotation",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Rotation Status",
                    value="⏸️ Stopped - Use `/server-names` action:`Start Rotation` to begin",
                    inline=False
                )
            
        else:
            embed = discord.Embed(
                title="❌ Failed to Update",
                description="Failed to update rotation interval. Please try again.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in set-rotation-interval command: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while updating the rotation interval.",
            color=discord.Color.red()
        )
        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except:
            pass

@bot.tree.command(name="set-rotation-mode", description="Toggle server name rotation between sequential and random modes (Bot Manager only)")
@app_commands.describe(
    mode="Choose rotation mode: sequential (in order) or random (random selection)"
)
@app_commands.choices(mode=[
    app_commands.Choice(name="Sequential", value="sequential"),
    app_commands.Choice(name="Random", value="random")
])
async def set_rotation_mode_command(interaction: discord.Interaction, mode: str):
    """Set server name rotation mode between sequential and random"""
    try:
        # Check if user is a bot manager BEFORE deferring
        if not is_bot_manager(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only bot managers can manage server names.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Now defer the interaction
        await interaction.response.defer(ephemeral=True)
        
        # Get current config
        config = server_name_manager.get_guild_config(interaction.guild.id)
        if not config:
            # Create default config if none exists
            server_name_manager.create_default_config(interaction.guild.id, interaction.guild.name)
            config = server_name_manager.get_guild_config(interaction.guild.id)
        
        # Get current mode for comparison
        current_mode = config.get('rotation_mode', 'sequential')
        
        # Update the rotation mode
        success = server_name_manager.update_guild_config(
            interaction.guild.id,
            rotation_mode=mode
        )
        
        if success:
            embed = discord.Embed(
                title="✅ Rotation Mode Updated",
                description=f"Server name rotation mode changed from **{current_mode.title()}** to **{mode.title()}**.",
                color=discord.Color.green()
            )
            
            # Show current status
            names = server_name_manager.get_guild_names(interaction.guild.id)
            updated_config = server_name_manager.get_guild_config(interaction.guild.id)
            
            embed.add_field(
                name="Current Settings",
                value=f"• Mode: {mode.title()}\n• Interval: {updated_config.get('rotation_interval_hours', 3)} hours\n• Names: {len(names)} configured",
                inline=False
            )
            
            # Add mode explanation
            if mode == "sequential":
                embed.add_field(
                    name="Sequential Mode",
                    value="Names will rotate in order: 1 → 2 → 3 → 1 → 2...",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Random Mode",
                    value="Names will be selected randomly from the list",
                    inline=False
                )
            
            if updated_config.get('rotation_enabled', False):
                embed.add_field(
                    name="Rotation Status",
                    value="✅ Active - New mode will apply to next rotation",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Rotation Status",
                    value="⏸️ Stopped - Use `/server-names` action:`Start Rotation` to begin",
                    inline=False
                )
            
        else:
            embed = discord.Embed(
                title="❌ Failed to Update",
                description="Failed to update rotation mode. Please try again.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in set-rotation-mode command: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while updating the rotation mode.",
            color=discord.Color.red()
        )
        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except:
            pass

@bot.tree.command(name="set-price-refresh", description="Configure cryptocurrency price refresh interval for server names (Bot Manager only)")
@app_commands.describe(
    interval="Minutes between price updates (5-120 minutes, default: 15)",
    enable="Enable or disable automatic price refresh"
)
async def set_price_refresh_command(interaction: discord.Interaction, interval: int = 15, enable: bool = True):
    """Set cryptocurrency price refresh interval for server names"""
    try:
        # Check if user is a bot manager BEFORE deferring
        if not is_bot_manager(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only bot managers can configure price refresh settings.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Validate interval
        if interval < 5 or interval > 120:
            embed = discord.Embed(
                title="❌ Invalid Interval",
                description="Price refresh interval must be between 5 and 120 minutes.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Now defer the interaction
        await interaction.response.defer(ephemeral=True)
        
        # Get current config
        config = server_name_manager.get_guild_config(interaction.guild.id)
        current_enabled = config.get('price_refresh_enabled', False)
        current_interval = config.get('price_refresh_interval_minutes', 15)
        
        # Update the price refresh settings
        success = server_name_manager.update_guild_config(
            interaction.guild.id,
            price_refresh_enabled=enable,
            price_refresh_interval_minutes=interval
        )
        
        if success:
            embed = discord.Embed(
                title="✅ Price Refresh Updated",
                description=f"Cryptocurrency price refresh settings have been updated.",
                color=discord.Color.green()
            )
            
            # Show current vs new settings
            embed.add_field(
                name="Previous Settings",
                value=f"• Enabled: {'Yes' if current_enabled else 'No'}\n• Interval: {current_interval} minutes",
                inline=True
            )
            
            embed.add_field(
                name="New Settings",
                value=f"• Enabled: {'Yes' if enable else 'No'}\n• Interval: {interval} minutes",
                inline=True
            )
            
            # Show explanation
            if enable:
                embed.add_field(
                    name="How it Works",
                    value=f"When rotation is active, cryptocurrency prices in your server names will automatically update every {interval} minutes, even without changing the server name itself.",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Price Refresh Disabled",
                    value="Prices will only update when the server name rotates to a new name.",
                    inline=False
                )
            
            # Show current server name status
            names = server_name_manager.get_guild_names(interaction.guild.id)
            updated_config = server_name_manager.get_guild_config(interaction.guild.id)
            
            if updated_config.get('rotation_enabled', False):
                embed.add_field(
                    name="Current Status",
                    value=f"✅ Rotation Active - {len(names)} names configured",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Current Status",
                    value="⏸️ Rotation Stopped - Use `/server-names` to start rotation",
                    inline=False
                )
            
        else:
            embed = discord.Embed(
                title="❌ Failed to Update",
                description="Failed to update price refresh settings. Please try again.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in set-price-refresh command: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while updating price refresh settings.",
            color=discord.Color.red()
        )
        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except:
            pass

@bot.tree.command(name="server-names", description="Manage dynamic server name rotation (Bot Manager only)")
@app_commands.describe(
    action="Choose what to do with server names",
    names="List of server names (separated by | for multiple names)",
    interval="Hours between name changes (default: 3)",
    mode="Name rotation mode"
)
@app_commands.choices(action=[
    app_commands.Choice(name="Add Names", value="add"),
    app_commands.Choice(name="Remove Names", value="remove"),
    app_commands.Choice(name="Reset All Names", value="reset"),
    app_commands.Choice(name="Start Rotation", value="start"),
    app_commands.Choice(name="Stop Rotation", value="stop"),
    app_commands.Choice(name="Rotate Now", value="rotate"),
    app_commands.Choice(name="View Status", value="status"),
    app_commands.Choice(name="List All Names", value="list"),
    app_commands.Choice(name="Management Panel", value="panel")
])
@app_commands.choices(mode=[
    app_commands.Choice(name="Sequential", value="sequential"),
    app_commands.Choice(name="Random", value="random")
])
async def server_names_command(interaction: discord.Interaction, action: str, names: str = None, interval: int = 3, mode: str = "sequential"):
    """Handle server name management commands"""
    try:
        # Check if user is a bot manager BEFORE deferring
        if not is_bot_manager(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only bot managers can manage server names.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Now defer the interaction
        await interaction.response.defer(ephemeral=True)
        if action == "panel":
            # Show management panel
            from utils.server_name_views import ServerNameManagementView
            view = ServerNameManagementView(server_name_manager)
            
            embed = discord.Embed(
                title="🏷️ Server Name Management Panel",
                description="Manage dynamic server name rotation system.",
                color=discord.Color.purple()
            )
            embed.add_field(
                name="Available Actions",
                value="• Add server names to rotation list\n• Start/stop automatic rotation\n• Manually trigger rotation\n• View rotation status and statistics",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            
        elif action == "add":
            if not names:
                embed = discord.Embed(
                    title="❌ Missing Names",
                    description="Please provide server names to add (separated by | for multiple names).",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Check if this is the first name being added (before adding)
            existing_names = server_name_manager.get_guild_names(interaction.guild.id)
            is_first_addition = len(existing_names) == 0
            
            # Add names to rotation list
            name_list = [name.strip() for name in names.split('|')]
            added_count = 0
            first_added_name = None
            
            for name in name_list:
                if len(name) > 0 and len(name) <= 100:  # Discord server name limit
                    success = server_name_manager.add_server_name(interaction.guild.id, name, interaction.user.id)
                    if success:
                        added_count += 1
                        if first_added_name is None:
                            first_added_name = name
            
            # If this was the first name added, automatically change server name
            if is_first_addition and first_added_name and added_count > 0:
                try:
                    # Process dynamic tokens in the name (e.g., cryptocurrency prices)
                    processed_name = await server_name_manager.process_dynamic_name(first_added_name)
                    await interaction.guild.edit(name=processed_name)
                    logger.info(f"Changed server name to '{processed_name}' for guild {interaction.guild.id}")
                    name_changed = True
                    actual_name_used = processed_name
                except discord.Forbidden:
                    logger.warning(f"No permission to change server name for guild {interaction.guild.id}")
                    name_changed = False
                    actual_name_used = first_added_name
                except Exception as e:
                    logger.error(f"Error changing server name: {e}")
                    name_changed = False
                    actual_name_used = first_added_name
            else:
                name_changed = False
                actual_name_used = first_added_name
            
            embed = discord.Embed(
                title="✅ Names Added",
                description=f"Successfully added {added_count} server names to rotation list.",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Added Names",
                value="\n".join([f"• {name}" for name in name_list[:5]]),
                inline=False
            )
            
            # Add server name change status
            if is_first_addition and first_added_name:
                if name_changed:
                    embed.add_field(
                        name="🏷️ Server Name Changed",
                        value=f"Server name automatically changed to: **{actual_name_used}**",
                        inline=False
                    )
                else:
                    embed.add_field(
                        name="⚠️ Server Name",
                        value="Could not automatically change server name (permission required)",
                        inline=False
                    )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        elif action == "remove":
            if not names:
                embed = discord.Embed(
                    title="❌ Missing Names",
                    description="Please provide server names to remove (separated by | for multiple names).",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Remove names from rotation list
            name_list = [name.strip() for name in names.split('|')]
            removed_count = 0
            not_found = []
            
            for name in name_list:
                if len(name) > 0:
                    success = server_name_manager.remove_server_name(interaction.guild.id, name)
                    if success:
                        removed_count += 1
                    else:
                        not_found.append(name)
            
            embed = discord.Embed(
                title="🗑️ Names Removed",
                description=f"Successfully removed {removed_count} server names from rotation list.",
                color=discord.Color.orange()
            )
            
            if removed_count > 0:
                removed_names = [name for name in name_list if name not in not_found]
                embed.add_field(
                    name="Removed Names",
                    value="\n".join([f"• {name}" for name in removed_names[:5]]),
                    inline=False
                )
            
            if not_found:
                embed.add_field(
                    name="⚠️ Not Found",
                    value="\n".join([f"• {name}" for name in not_found[:5]]),
                    inline=False
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        elif action == "reset":
            # Reset all server names to clean slate
            logger.info(f"Resetting all server names for guild {interaction.guild.id}")
            success = server_name_manager.reset_all_server_names(interaction.guild.id)
            
            if success:
                # Verify the reset worked and force cleanup if needed
                remaining_names = server_name_manager.get_guild_names(interaction.guild.id)
                logger.info(f"After reset: {len(remaining_names)} names remaining")
                
                if len(remaining_names) > 0:
                    # Force cleanup if names still exist
                    logger.warning(f"Reset incomplete, forcing cleanup for guild {interaction.guild.id}")
                    server_name_manager.fix_database_inconsistencies(interaction.guild.id)
                    remaining_names = server_name_manager.get_guild_names(interaction.guild.id)
                    logger.info(f"After cleanup: {len(remaining_names)} names remaining")
                
                embed = discord.Embed(
                    title="🗑️ Names Reset",
                    description="All server names have been cleared. You now have a clean slate.",
                    color=discord.Color.orange()
                )
                embed.add_field(
                    name="What Happened",
                    value="• All server names removed from rotation\n• Rotation automatically stopped\n• Configuration reset to defaults\n• Ready to add new names",
                    inline=False
                )
                embed.add_field(
                    name="Status",
                    value=f"✅ Complete - {len(remaining_names)} names in database" if len(remaining_names) == 0 else f"⚠️ {len(remaining_names)} names still remain",
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="❌ Reset Failed",
                    description="Failed to reset server names. Please try again.",
                    color=discord.Color.red()
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        elif action == "start":
            # Start rotation system
            config = server_name_manager.get_guild_config(interaction.guild.id)
            if not config:
                server_name_manager.create_default_config(interaction.guild.id, interaction.guild.name)
            
            success = server_name_manager.update_guild_config(
                interaction.guild.id,
                rotation_enabled=True,
                rotation_interval=interval,
                rotation_mode=mode
            )
            
            if success:
                await server_name_manager.start_rotation_system()
                embed = discord.Embed(
                    title="🔄 Rotation Started",
                    description=f"Server name rotation enabled with {interval}-hour interval in {mode} mode.",
                    color=discord.Color.green()
                )
            else:
                embed = discord.Embed(
                    title="❌ Failed to Start",
                    description="Failed to enable server name rotation.",
                    color=discord.Color.red()
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        elif action == "stop":
            # Stop rotation system
            success = server_name_manager.update_guild_config(interaction.guild.id, rotation_enabled=False)
            
            if success:
                await server_name_manager.stop_rotation_system()
                embed = discord.Embed(
                    title="⏹️ Rotation Stopped",
                    description="Server name rotation has been disabled.",
                    color=discord.Color.orange()
                )
            else:
                embed = discord.Embed(
                    title="❌ Failed to Stop",
                    description="Failed to disable server name rotation.",
                    color=discord.Color.red()
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        elif action == "rotate":
            # Manually trigger rotation
            config = server_name_manager.get_guild_config(interaction.guild.id)
            names = server_name_manager.get_guild_names(interaction.guild.id)
            
            if not config or not names:
                embed = discord.Embed(
                    title="❌ No Configuration",
                    description="No server name configuration found. Add names first.",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Get current server name to show the change
            old_name = interaction.guild.name
            
            # Trigger manual rotation
            current_index = config.get('current_name_index', 0)
            mode = config.get('rotation_mode', 'sequential')
            
            await server_name_manager.rotate_guild_name(interaction.guild.id, current_index, mode)
            
            # Get the new server name
            new_name = interaction.guild.name
            
            embed = discord.Embed(
                title="🔄 Manual Rotation Complete",
                description="Server name has been manually rotated with cryptocurrency prices processed.",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Previous Name",
                value=old_name,
                inline=False
            )
            embed.add_field(
                name="New Name",
                value=new_name,
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        elif action == "status":
            # Show rotation status
            logger.info(f"Getting status for guild {interaction.guild.id}")
            try:
                config = server_name_manager.get_guild_config(interaction.guild.id)
                names = server_name_manager.get_guild_names(interaction.guild.id)
                logger.info(f"Status retrieved {len(names)} server names: {names}")
                stats = server_name_manager.get_name_statistics(interaction.guild.id)
                logger.info(f"Status retrieved stats: {stats}")
                
                if not config:
                    embed = discord.Embed(
                        title="📊 Server Name Status",
                        description="No server name configuration found.",
                        color=discord.Color.blue()
                    )
                else:
                    embed = discord.Embed(
                        title="📊 Server Name Status",
                        description=f"Status for **{interaction.guild.name}**",
                        color=discord.Color.blue()
                    )
                    
                    status = "🟢 Enabled" if config.get('rotation_enabled', False) else "🔴 Disabled"
                    embed.add_field(
                        name="Rotation Status",
                        value=status,
                        inline=True
                    )
                    
                    embed.add_field(
                        name="Interval",
                        value=f"{config.get('rotation_interval', 3)} hours",
                        inline=True
                    )
                    
                    embed.add_field(
                        name="Mode",
                        value=config.get('rotation_mode', 'sequential').title(),
                        inline=True
                    )
                    
                    embed.add_field(
                        name="Total Names",
                        value=f"{len(names)} names",
                        inline=True
                    )
                    
                    embed.add_field(
                        name="Total Rotations",
                        value=f"{stats.get('total_rotations', 0)}",
                        inline=True
                    )
                    
                    if config.get('last_rotation'):
                        try:
                            # Convert timestamp string to Unix timestamp
                            from datetime import datetime
                            if isinstance(config['last_rotation'], str):
                                # Parse timestamp string to datetime
                                dt = datetime.fromisoformat(config['last_rotation'].replace('Z', '+00:00'))
                                timestamp = int(dt.timestamp())
                            else:
                                timestamp = int(config['last_rotation'])
                            
                            embed.add_field(
                                name="Last Rotation",
                                value=f"<t:{timestamp}:R>",
                                inline=True
                            )
                        except (ValueError, TypeError) as e:
                            # Fallback to showing the raw timestamp
                            embed.add_field(
                                name="Last Rotation",
                                value=str(config.get('last_rotation', 'Never')),
                                inline=True
                            )
                    else:
                        embed.add_field(
                            name="Last Rotation",
                            value="Never",
                            inline=True
                        )
                
                # Send response with error handling
                try:
                    await interaction.followup.send(embed=embed, ephemeral=True)
                except discord.NotFound:
                    logger.warning("Status interaction expired, cannot send response")
                except Exception as e:
                    logger.error(f"Error sending status response: {e}")
                    
            except Exception as e:
                logger.error(f"Error getting server name status: {e}")
                try:
                    error_embed = discord.Embed(
                        title="❌ Status Error",
                        description="Unable to retrieve server name status at this time.",
                        color=discord.Color.red()
                    )
                    await interaction.followup.send(embed=error_embed, ephemeral=True)
                except discord.NotFound:
                    logger.warning("Status interaction expired, cannot send error response")
                except Exception as send_error:
                    logger.error(f"Error sending status error response: {send_error}")
            
        elif action == "list":
            # Show detailed list of all server names
            try:
                logger.info(f"Getting server names for guild {interaction.guild.id}")
                names = server_name_manager.get_server_names(interaction.guild.id)
                logger.info(f"Retrieved {len(names)} server names: {[n.get('name_text', 'Unknown') for n in names]}")
                config = server_name_manager.get_guild_config(interaction.guild.id)
                logger.info(f"Retrieved config: {config}")
            except Exception as e:
                logger.error(f"Error getting server names or config: {e}")
                names = []
                config = {}
            
            if not names:
                embed = discord.Embed(
                    title="📋 Server Names List",
                    description="No server names configured yet.",
                    color=discord.Color.blue()
                )
                embed.add_field(
                    name="Getting Started",
                    value="Use `/server-names add` to add server names to the rotation list.",
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="📋 Server Names List",
                    description=f"All server names configured for **{interaction.guild.name}**",
                    color=discord.Color.blue()
                )
                
                # Add configuration info
                rotation_status = "🟢 Enabled" if config and config.get('rotation_enabled', False) else "🔴 Disabled"
                embed.add_field(
                    name="Rotation Status",
                    value=rotation_status,
                    inline=True
                )
                
                embed.add_field(
                    name="Total Names",
                    value=f"{len(names)} names",
                    inline=True
                )
                
                if config:
                    embed.add_field(
                        name="Interval",
                        value=f"{config.get('rotation_interval_hours', 3)} hours",
                        inline=True
                    )
                
                # Show current server name
                embed.add_field(
                    name="Current Server Name",
                    value=f"**{interaction.guild.name}**",
                    inline=False
                )
                
                # Create detailed list of names
                name_list = []
                for i, name_data in enumerate(names, 1):
                    name_text = name_data['name_text']
                    usage_count = name_data.get('usage_count', 0)
                    last_used = name_data.get('last_used', 'Never')
                    
                    # Format last used time
                    if last_used and last_used != 'Never':
                        try:
                            from datetime import datetime
                            dt = datetime.fromisoformat(last_used.replace('Z', '+00:00'))
                            timestamp = int(dt.timestamp())
                            last_used_formatted = f"<t:{timestamp}:R>"
                        except:
                            last_used_formatted = last_used
                    else:
                        last_used_formatted = "Never"
                    
                    # Add name with details
                    name_list.append(f"`{i}.` **{name_text}**\n   └ Used: {usage_count} times, Last: {last_used_formatted}")
                
                # Split into chunks if too long
                if len(name_list) <= 5:
                    embed.add_field(
                        name="Server Names",
                        value="\n\n".join(name_list),
                        inline=False
                    )
                else:
                    # Split into multiple fields
                    chunk_size = 5
                    for i in range(0, len(name_list), chunk_size):
                        chunk = name_list[i:i+chunk_size]
                        field_name = f"Server Names ({i+1}-{min(i+chunk_size, len(name_list))})"
                        embed.add_field(
                            name=field_name,
                            value="\n\n".join(chunk),
                            inline=False
                        )
            
            try:
                await interaction.followup.send(embed=embed, ephemeral=True)
            except discord.InteractionResponded:
                logger.warning("List command interaction already responded to")
            except Exception as send_error:
                logger.error(f"Error sending list response: {send_error}")
                # Try alternative sending method
                try:
                    if not interaction.response.is_done():
                        await interaction.response.send_message(embed=embed, ephemeral=True)
                except:
                    logger.error("Failed to send list response via alternative method")
            
    except discord.InteractionResponded:
        logger.debug("Server-names interaction already responded to")
        return
    except discord.NotFound as e:
        logger.error(f"Discord interaction not found in server-names command: {e}")
        return
    except Exception as e:
        logger.error(f"Error in server-names command: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description=f"An error occurred: {str(e)}",
            color=discord.Color.red()
        )
        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except discord.InteractionResponded:
            logger.debug("Could not send error message - interaction already responded")
        except discord.NotFound:
            logger.debug("Could not send error message - interaction not found")
        except Exception as followup_error:
            logger.error(f"Failed to send error message: {followup_error}")


class RestartConfirmationView(discord.ui.View):
    """View for bot restart confirmation"""
    
    def __init__(self):
        super().__init__(timeout=None)  # No timeout for persistence
        self.restart_confirmed = False
    
    @discord.ui.button(label='Restart Bot', style=discord.ButtonStyle.danger, emoji='🔄', custom_id='confirm_restart_bot')
    async def restart_bot(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle bot restart confirmation"""
        # Double-check bot manager status
        if not is_bot_manager(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only bot managers can restart the bot.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        self.restart_confirmed = True
        
        # Create restart notification embed
        embed = discord.Embed(
            title="🔄 Bot Restart Initiated",
            description="The bot is restarting now...",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(
            name="👤 Initiated By",
            value=interaction.user.display_name,
            inline=True
        )
        embed.add_field(
            name="⏱️ Restart Time",
            value=f"<t:{int(discord.utils.utcnow().timestamp())}:R>",
            inline=True
        )
        embed.set_footer(text="Bot will be back online shortly")
        
        # Update the original message
        await interaction.response.edit_message(embed=embed, view=None)
        
        # Log the restart
        logger.info(f"Bot restart initiated by {interaction.user} ({interaction.user.id})")
        
        # Use the proper restart function
        asyncio.create_task(restart_bot_process(interaction.user.display_name))
    
    @discord.ui.button(label='Cancel', style=discord.ButtonStyle.secondary, emoji='❌', custom_id='cancel_restart_bot')
    async def cancel_restart(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Cancel the restart"""
        embed = discord.Embed(
            title="❌ Restart Cancelled",
            description="Bot restart has been cancelled.",
            color=discord.Color.green()
        )
        await interaction.response.edit_message(embed=embed, view=None)
        self.stop()
    


@bot.tree.command(name="change_sku_id", description="Change SKU ID across all monetization configs (Bot Manager only)")
@app_commands.describe(new_sku_id="New Discord SKU ID for monetization")
async def change_sku_id_command(interaction: discord.Interaction, new_sku_id: str):
    """Change SKU ID across all monetization configurations"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can change the SKU ID.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    try:
        # Validate SKU ID format (should be numeric)
        try:
            int(new_sku_id)
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid SKU ID",
                description="SKU ID must be a valid numeric Discord SKU ID.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Get current SKU ID from database (more reliable than instance)
        old_sku = db.get_sku_id() if db else 'Unknown'
        
        # Store new SKU ID in database (primary storage)
        database_updated = False
        if db:
            database_updated = db.set_sku_id(new_sku_id, interaction.user.id)
            if database_updated:
                logger.info(f"Updated SKU ID in database: {old_sku} -> {new_sku_id}")
        
        # Update monetization system instance in memory
        if monetization_system:
            monetization_system.license_sku_id = new_sku_id
            logger.info(f"Updated monetization_system SKU ID in memory: {old_sku} -> {new_sku_id}")
        
        # Keep file updates as backup (for compatibility with existing code)
        config_files_updated = []
        
        # Update utils/monetization.py fallback value
        try:
            with open('utils/monetization.py', 'r') as f:
                monetization_content = f.read()
            
            if 'Fallback CARTEL Bot License SKU ID' in monetization_content:
                import re
                updated_content = re.sub(
                    r'self\.license_sku_id\s*=\s*[\'"]?\d+[\'"]?\s*#\s*Fallback CARTEL Bot License SKU ID',
                    f'self.license_sku_id = "{new_sku_id}"  # Fallback CARTEL Bot License SKU ID',
                    monetization_content
                )
                
                with open('utils/monetization.py', 'w') as f:
                    f.write(updated_content)
                config_files_updated.append('utils/monetization.py (fallback)')
        except FileNotFoundError:
            pass
        
        # Update utils/licensing.py if it exists
        try:
            with open('utils/licensing.py', 'r') as f:
                licensing_content = f.read()
            
            if 'SKU_ID' in licensing_content:
                import re
                updated_content = re.sub(
                    r'SKU_ID\s*=\s*[\'"]?\d+[\'"]?',
                    f'SKU_ID = "{new_sku_id}"',
                    licensing_content
                )
                
                with open('utils/licensing.py', 'w') as f:
                    f.write(updated_content)
                config_files_updated.append('utils/licensing.py')
        except FileNotFoundError:
            pass
        
        # Create success embed
        embed = discord.Embed(
            title="✅ SKU ID Updated Successfully",
            description=f"Discord SKU ID has been updated across all monetization configurations.",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )
        
        embed.add_field(
            name="📊 Update Details",
            value=f"```yaml\nPrevious SKU: {old_sku}\nNew SKU: {new_sku_id}\nUpdated by: {interaction.user.display_name}\nStorage: {'Database ✓' if database_updated else 'Database ✗'}```",
            inline=False
        )
        
        storage_info = []
        if database_updated:
            storage_info.append("• Database (primary) ✓")
        if monetization_system:
            storage_info.append("• Memory instance ✓")
        if config_files_updated:
            storage_info.extend([f"• {file}" for file in config_files_updated])
        
        if storage_info:
            embed.add_field(
                name="💾 Storage Updated",
                value="\n".join(storage_info),
                inline=False
            )
        
        embed.add_field(
            name="⚠️ Important Note",
            value="Database-based SKU ID persists across restarts. Bot restart recommended for full synchronization.",
            inline=False
        )
        
        # Send lifecycle notification to all configured channels first
        try:
            if guild_config_db:
                lifecycle_channels = guild_config_db.get_all_lifecycle_channels()
                notification_count = 0
                
                for guild_id, channel_id in lifecycle_channels:
                    try:
                        guild = bot.get_guild(int(guild_id))
                        if guild:
                            channel = guild.get_channel(int(channel_id))
                            if channel and hasattr(channel, 'send'):
                                # Create lifecycle notification embed
                                lifecycle_embed = discord.Embed(
                                    title="🔧 SKU ID Configuration Updated",
                                    description="Discord monetization SKU ID has been updated by bot manager.",
                                    color=0x00ff00,
                                    timestamp=discord.utils.utcnow()
                                )
                                
                                lifecycle_embed.add_field(
                                    name="📊 Change Details",
                                    value=f"```yaml\nPrevious SKU: {old_sku}\nNew SKU: {new_sku_id}\nUpdated by: {interaction.user.display_name}\nUser ID: {interaction.user.id}```",
                                    inline=False
                                )
                                
                                if config_files_updated:
                                    lifecycle_embed.add_field(
                                        name="📁 Files Updated",
                                        value="\n".join([f"• {file}" for file in config_files_updated]),
                                        inline=False
                                    )
                                
                                lifecycle_embed.add_field(
                                    name="⚠️ Impact",
                                    value="• Bot restart recommended for full effect\n• New purchases will use updated SKU ID\n• Existing licenses remain valid",
                                    inline=False
                                )
                                
                                lifecycle_embed.set_footer(text="Bot Manager Action • Monetization System")
                                
                                await channel.send(embed=lifecycle_embed)
                                notification_count += 1
                                logger.info(f"Sent SKU ID change notification to {channel.name} in {guild.name}")
                    except Exception as e:
                        logger.error(f"Failed to send SKU ID change notification to guild {guild_id}: {e}")
                        continue
                
                if notification_count > 0:
                    logger.info(f"SKU ID change notifications sent to {notification_count} lifecycle channels")
                else:
                    logger.warning("No valid lifecycle channels found for SKU ID change notification")
        except Exception as e:
            logger.error(f"Failed to send SKU ID change lifecycle notifications: {e}")
        
        # Log the change after notifications
        logger.info(f"SKU ID changed from {old_sku} to {new_sku_id} by {interaction.user} ({interaction.user.id})")
        
        # Send response to user
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Failed to change SKU ID: {e}")
        embed = discord.Embed(
            title="❌ Update Failed",
            description=f"Failed to update SKU ID: {str(e)[:100]}",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="force_sync", description="Force sync all slash commands (Bot Manager only)")
async def force_sync_command(interaction: discord.Interaction):
    """Force sync all slash commands globally"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can force sync slash commands.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed)
        return
    
    try:
        # Force sync all commands globally
        synced = await bot.tree.sync()
        
        embed = discord.Embed(
            title="✅ Commands Synced Successfully",
            description=f"Successfully synced {len(synced)} slash commands globally.",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )
        
        embed.add_field(
            name="📊 Sync Details",
            value=f"```yaml\nCommands: {len(synced)}\nScope: Global\nInitiated by: {interaction.user.display_name}```",
            inline=False
        )
        
        # Log sync details
        logger.info(f"Force sync initiated by {interaction.user} ({interaction.user.id})")
        for i, command in enumerate(synced, 1):
            logger.info(f"Synced command {i}: {command.name} (ID: {command.id})")
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Failed to force sync commands: {e}")
        embed = discord.Embed(
            title="❌ Sync Failed",
            description=f"Failed to sync commands: {str(e)}",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed)

@bot.tree.command(name="restart_bot", description="Restart the bot (Bot Manager only)")
async def restart_bot_command(interaction: discord.Interaction):
    """Allow bot managers to restart the bot with confirmation"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can restart the bot.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    # Calculate current uptime
    current_time = time.time()
    uptime_seconds = current_time - bot_start_time
    uptime_hours = int(uptime_seconds // 3600)
    uptime_minutes = int((uptime_seconds % 3600) // 60)
    uptime_display = f"{uptime_hours}h {uptime_minutes}m"
    
    # Create confirmation embed
    embed = discord.Embed(
        title="⚠️ Bot Restart Confirmation",
        description="**Are you sure you want to restart the bot?**",
        color=discord.Color.orange(),
        timestamp=discord.utils.utcnow()
    )
    
    embed.add_field(
        name="🔄 Current Status",
        value=f"• Uptime: {uptime_display}\n• Servers: {len(bot.guilds)}\n• Latency: {round(bot.latency * 1000)}ms",
        inline=True
    )
    
    embed.add_field(
        name="⚠️ Impact",
        value="• Temporary bot downtime\n• Active verifications may be interrupted\n• Status monitoring will pause",
        inline=True
    )
    
    embed.add_field(
        name="👤 Manager",
        value=interaction.user.display_name,
        inline=True
    )
    
    embed.add_field(
        name="📋 Restart Process",
        value="1. Bot will send shutdown notification\n2. All connections will close\n3. Process will restart automatically\n4. Startup notification will be sent",
        inline=False
    )
    
    embed.set_footer(text="This action cannot be undone • Confirmation expires in 30 seconds")
    
    # Create the view with restart/cancel buttons
    view = RestartConfirmationView()
    
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

async def restart_bot_process(initiator_name: str = None):
    """Properly restart the bot process in Replit environment"""
    try:
        logger.info(f"Bot restart initiated by {initiator_name}")
        
        # Send restart notification
        await send_lifecycle_notification("restart", initiator_name)
        
        # Stop status monitoring gracefully
        global status_monitor
        if status_monitor:
            logger.info("Stopping status monitoring...")
            await status_monitor.stop_monitoring()
        
        # Close any test sessions
        if hasattr(bot, '_test_session') and bot._test_session and not bot._test_session.closed:
            await bot._test_session.close()
        
        # Give time for notifications to send
        await asyncio.sleep(2)
        
        logger.info("Closing bot connection...")
        # Close bot connection gracefully
        await bot.close()
        
        # Wait for cleanup to complete
        await asyncio.sleep(1)
        
        logger.info("Bot restart complete - Replit will automatically restart the workflow")
        
        # In Replit, we should exit cleanly and let the workflow restart automatically
        import sys
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"Error during bot restart: {e}")
        # Force exit if graceful restart fails
        import sys
        sys.exit(1)

class GuildManagementView(discord.ui.View):
    def __init__(self, guild_id: int, guild_name: str):
        super().__init__(timeout=None)
        self.guild_id = guild_id
        self.guild_name = guild_name
        
    @discord.ui.button(label='🚫 Remove Bot from Server', style=discord.ButtonStyle.danger, custom_id='remove_bot')
    async def remove_bot(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle bot removal from server - Bot Manager only"""
        try:
            # Check if user is a bot manager
            if not is_bot_manager(interaction.user.id):
                await interaction.response.send_message("❌ Only bot managers can remove the bot from servers.", ephemeral=True)
                return
            
            # Get the target guild
            target_guild = bot.get_guild(self.guild_id)
            if not target_guild:
                await interaction.response.send_message("❌ Target server not found or bot is no longer in that server.", ephemeral=True)
                return
            
            # Create confirmation embed
            embed = discord.Embed(
                title="⚠️ Confirm Bot Removal",
                description=f"Are you sure you want to remove the bot from **{self.guild_name}** (ID: `{self.guild_id}`)?",
                color=0xFF9500
            )
            embed.add_field(
                name="⚠️ Warning",
                value="This action cannot be undone. All server-specific data will be lost.",
                inline=False
            )
            
            # Create confirmation view
            view = RemoveBotConfirmationView(self.guild_id, self.guild_name)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in remove bot button: {e}")
            await interaction.response.send_message("❌ An error occurred while processing the request.", ephemeral=True)

class RemoveBotConfirmationView(discord.ui.View):
    def __init__(self, guild_id: int, guild_name: str):
        super().__init__(timeout=None)  # No timeout for persistence
        self.guild_id = guild_id
        self.guild_name = guild_name
        
    @discord.ui.button(label='✅ Confirm Removal', style=discord.ButtonStyle.danger, custom_id='confirm_bot_removal')
    async def confirm_removal(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm bot removal from server"""
        try:
            # Get the target guild
            target_guild = bot.get_guild(self.guild_id)
            if not target_guild:
                await interaction.response.send_message("❌ Target server not found or bot is no longer in that server.", ephemeral=True)
                return
            
            # Log the removal action
            logger.info(f"Bot manually removed from guild: {self.guild_name} (ID: {self.guild_id}) by bot manager {interaction.user.name}")
            
            # Send confirmation message
            embed = discord.Embed(
                title="✅ Bot Removal Initiated",
                description=f"Bot is being removed from **{self.guild_name}**",
                color=0x00FF00
            )
            
            # Disable buttons
            for item in self.children:
                item.disabled = True
            
            await interaction.response.edit_message(embed=embed, view=self)
            
            # Leave the guild
            await target_guild.leave()
            
        except Exception as e:
            logger.error(f"Error confirming bot removal: {e}")
            await interaction.response.send_message("❌ An error occurred while removing the bot.", ephemeral=True)
    
    @discord.ui.button(label='❌ Cancel', style=discord.ButtonStyle.secondary, custom_id='cancel_bot_removal')
    async def cancel_removal(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Cancel bot removal"""
        try:
            embed = discord.Embed(
                title="❌ Removal Cancelled",
                description="Bot removal has been cancelled.",
                color=0xFF0000
            )
            
            # Disable buttons
            for item in self.children:
                item.disabled = True
            
            await interaction.response.edit_message(embed=embed, view=self)
            
        except Exception as e:
            logger.error(f"Error cancelling bot removal: {e}")
            await interaction.response.send_message("❌ An error occurred.", ephemeral=True)

# LICENSE MANAGEMENT COMMANDS (Bot Manager Only)

@bot.tree.command(name="generate_license", description="Generate a new license code (Bot Manager only)")
async def generate_license_command(interaction: discord.Interaction):
    """Generate a new license code for bot managers"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can generate license codes.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    try:
        # Generate new license
        serial_code = licensing_system.generate_serial_code(interaction.user.id)
        
        if serial_code:
            embed = discord.Embed(
                title="✅ License Generated",
                description="New license code generated successfully!",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Serial Code",
                value=f"`{serial_code}`",
                inline=False
            )
            embed.add_field(
                name="Generated By",
                value=f"{interaction.user.mention}",
                inline=True
            )
            embed.add_field(
                name="Status",
                value="🟡 Pending Activation",
                inline=True
            )
            embed.set_footer(text="This code can be activated once by any server")
        else:
            embed = discord.Embed(
                title="❌ Generation Failed",
                description="Failed to generate license code. Please try again.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error generating license: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while generating the license.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="list_licenses", description="List all license codes (Bot Manager only)")
async def list_licenses_command(interaction: discord.Interaction):
    """List all license codes for bot managers"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can view license codes.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    try:
        # Get all licenses
        licenses = licensing_system.list_all_licenses()
        
        embed = discord.Embed(
            title="📋 License Management",
            description=f"Total licenses: {len(licenses)}",
            color=discord.Color.blue()
        )
        
        if licenses:
            active_count = sum(1 for license in licenses if license['is_active'])
            pending_count = len(licenses) - active_count
            
            embed.add_field(
                name="📊 Summary",
                value=f"🟢 Active: {active_count}\n🟡 Pending: {pending_count}",
                inline=False
            )
            
            # Show recent licenses (last 10)
            recent_licenses = licenses[:10]
            license_list = []
            
            for license in recent_licenses:
                status = "🟢 Active" if license['is_active'] else "🟡 Pending"
                guild_info = f" (Guild: {license['guild_id']})" if license['is_active'] else ""
                license_list.append(f"`{license['serial_code']}` - {status}{guild_info}")
            
            embed.add_field(
                name="📝 Recent Licenses",
                value="\n".join(license_list[:5]) + ("\n... and more" if len(license_list) > 5 else ""),
                inline=False
            )
        else:
            embed.add_field(
                name="📝 Licenses",
                value="No licenses generated yet.",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error listing licenses: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while listing licenses.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="revoke_license", description="Revoke a license code (Bot Manager only)")
async def revoke_license_command(interaction: discord.Interaction, serial_code: str):
    """Revoke a license code for bot managers"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can revoke license codes.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    try:
        # Clean and validate format
        serial_code = serial_code.strip().upper()
        
        # Debug logging
        logger.info(f"Attempting to revoke license: '{serial_code}' (length: {len(serial_code)})")
        
        if not serial_code.startswith("CARTEL-") or len(serial_code) != 22:
            embed = discord.Embed(
                title="❌ Invalid Format",
                description=f"License code must be in format: CARTEL-XXXXXXXXXXXXXXX (22 characters)\nReceived: `{serial_code}` (length: {len(serial_code)})",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Revoke license
        success = licensing_system.revoke_license(serial_code)
        
        if success:
            embed = discord.Embed(
                title="✅ License Revoked",
                description=f"License `{serial_code.upper()}` has been revoked successfully.",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Action",
                value="License deactivated and unlinked from any server",
                inline=False
            )
        else:
            embed = discord.Embed(
                title="❌ Revocation Failed",
                description=f"Could not find license `{serial_code.upper()}` or it's already inactive.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error revoking license: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while revoking the license.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="search_transaction", description="Search for license by transaction ID (Bot Manager only)")
@app_commands.describe(
    transaction_id="Transaction ID to search for",
    serial_code="Serial code to search for (alternative to transaction ID)"
)
async def search_transaction_command(interaction: discord.Interaction, transaction_id: str = None, serial_code: str = None):
    """Search for license information using transaction ID or serial code - Bot Manager only"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can search transaction records.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    # Validate that at least one search parameter is provided
    if not transaction_id and not serial_code:
        embed = discord.Embed(
            title="❌ Missing Parameters",
            description="You must provide either a transaction ID or serial code to search.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    try:
        from utils.monetization import MonetizationSystem
        from utils.licensing import LicensingSystem
        
        monetization_system = MonetizationSystem()
        licensing_system = LicensingSystem()
        
        # Search by transaction ID if provided
        purchase_record = None
        license_record = None
        
        if transaction_id:
            purchase_record = monetization_system.search_by_transaction_id(transaction_id.strip())
            if purchase_record:
                # Also get the license record using the license code
                license_record = licensing_system.search_license_by_serial(purchase_record['license_code'])
            else:
                # Try searching license table directly by transaction ID
                license_record = licensing_system.search_license_by_transaction_id(transaction_id.strip())
                if license_record:
                    # Try to find corresponding purchase record using license code
                    purchase_record = monetization_system.search_by_license_code(license_record['serial_code'])
        
        # Search by serial code if provided (and no transaction ID result)
        if serial_code and not purchase_record and not license_record:
            serial_code = serial_code.strip().upper()
            
            # Validate serial code format
            if not serial_code.startswith('CARTEL-') or len(serial_code) != 22:
                embed = discord.Embed(
                    title="❌ Invalid Format",
                    description="Serial codes must be in format: CARTEL-XXXXXXXXXXXXXXX (22 characters)",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            license_record = licensing_system.search_license_by_serial(serial_code)
            if license_record:
                # Try to find corresponding purchase record
                purchase_record = monetization_system.search_by_license_code(serial_code)
        
        # Create result embed
        if license_record or purchase_record:
            embed = discord.Embed(
                title="🔍 Transaction Search Results",
                color=discord.Color.blue()
            )
            
            # License information
            if license_record:
                status = "🟢 Active" if license_record['is_active'] else "🔴 Inactive"
                guild_info = f"Guild: {license_record['guild_id']}" if license_record['guild_id'] else "Not activated"
                
                # Get transaction ID from purchase record if available
                transaction_id_display = 'N/A'
                if purchase_record and purchase_record.get('entitlement_id'):
                    transaction_id_display = purchase_record['entitlement_id']
                
                embed.add_field(
                    name="📄 License Information",
                    value=f"**Serial:** `{license_record['serial_code']}`\n**Status:** {status}\n**{guild_info}**\n**Transaction ID:** `{transaction_id_display}`",
                    inline=False
                )
                
                if license_record.get('activated_at'):
                    try:
                        timestamp = int(license_record['activated_at'].timestamp())
                        embed.add_field(
                            name="📅 Activated",
                            value=f"<t:{timestamp}:F>",
                            inline=True
                        )
                    except (AttributeError, ValueError):
                        embed.add_field(
                            name="📅 Activated",
                            value=str(license_record['activated_at']),
                            inline=True
                        )
                
                if license_record.get('created_at'):
                    try:
                        timestamp = int(license_record['created_at'].timestamp())
                        embed.add_field(
                            name="📅 Created",
                            value=f"<t:{timestamp}:F>",
                            inline=True
                        )
                    except (AttributeError, ValueError):
                        embed.add_field(
                            name="📅 Created",
                            value=str(license_record['created_at']),
                            inline=True
                        )
                
                if license_record['created_by']:
                    embed.add_field(
                        name="👤 Created By",
                        value=f"<@{license_record['created_by']}>\n`{license_record['created_by']}`",
                        inline=True
                    )
            
            # Purchase information
            if purchase_record:
                dm_status = "✅ Sent" if purchase_record['dm_sent'] else ("❌ Failed" if purchase_record['dm_failed'] else "⏳ Pending")
                
                embed.add_field(
                    name="💳 Purchase Information",
                    value=f"**Entitlement ID:** `{purchase_record['entitlement_id']}`\n**SKU ID:** `{purchase_record['sku_id']}`\n**DM Status:** {dm_status}",
                    inline=False
                )
                
                embed.add_field(
                    name="👤 Purchaser",
                    value=f"<@{purchase_record['user_id']}>\n`{purchase_record['user_id']}`",
                    inline=True
                )
            
            # Search parameters used
            search_params = []
            if transaction_id:
                search_params.append(f"Transaction ID: `{transaction_id}`")
            if serial_code:
                search_params.append(f"Serial Code: `{serial_code}`")
            
            embed.set_footer(text=f"Search: {' | '.join(search_params)}")
            
        else:
            # No results found
            embed = discord.Embed(
                title="❌ No Results Found",
                description="No license or purchase records found matching your search criteria.",
                color=discord.Color.red()
            )
            
            search_params = []
            if transaction_id:
                search_params.append(f"Transaction ID: `{transaction_id}`")
            if serial_code:
                search_params.append(f"Serial Code: `{serial_code}`")
            
            embed.add_field(
                name="Search Parameters",
                value="\n".join(search_params),
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error searching transaction: {e}")
        embed = discord.Embed(
            title="❌ Search Error",
            description="An error occurred while searching transaction records.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="check_server_license", description="Check this server's license status (Admin/Owner/Bot Manager)")
async def check_server_license_command(interaction: discord.Interaction):
    """Check server license status for administrators, owners, and bot managers"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user has permission (bot manager, server admin, or server owner)
    has_permission = (
        is_bot_manager(interaction.user.id) or
        (isinstance(interaction.user, discord.Member) and interaction.user.guild_permissions.administrator) or
        (interaction.guild and interaction.user.id == interaction.guild.owner_id)
    )
    
    if not has_permission:
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only server administrators, server owners, or bot managers can check server license status.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    try:
        # Check license
        has_license = licensing_system.check_guild_license(interaction.guild.id)
        license_info = licensing_system.get_guild_license_info(interaction.guild.id)
        
        if has_license and license_info:
            embed = discord.Embed(
                title="✅ Active License",
                description="This server has an active license.",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Serial Code",
                value=f"`{license_info['serial_code']}`",
                inline=False
            )
            embed.add_field(
                name="Activated",
                value=f"<t:{int(license_info['activated_at'].timestamp())}:F>",
                inline=True
            )
            embed.add_field(
                name="Server",
                value=f"{interaction.guild.name}",
                inline=True
            )
        else:
            embed = discord.Embed(
                title="❌ No Active License",
                description="This server does not have an active license.",
                color=discord.Color.red()
            )
            embed.add_field(
                name="Required Action",
                value="Generate a license code and have a server admin activate it using the license activation system.",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error checking server license: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while checking server license.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

# AQW commands temporarily removed to stay under 100 command limit

# ==================== MINECRAFT REALM AUTOMATION SETUP ====================

@bot.tree.command(name="setup-minecraft-automation", description="[Bot Manager] Configure Minecraft realm automation methods")
@app_commands.describe(
    method="Choose automation setup method",
    realm_code="Realm invitation code (for invite link method)",
    api_token="Microsoft API token (for API integration method)"
)
@app_commands.choices(method=[
    app_commands.Choice(name="Realm Invite Link", value="invite_link"),
    app_commands.Choice(name="Manual Instructions", value="manual"),
    app_commands.Choice(name="API Integration", value="api")
])
async def setup_minecraft_automation_command(interaction: discord.Interaction, 
                                           method: app_commands.Choice[str],
                                           realm_code: str = None,
                                           api_token: str = None):
    """Configure Minecraft realm automation through Discord interface"""
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can configure Minecraft realm automation.",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    guild_id = interaction.guild.id
    method_value = method.value
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Import minecraft realm system
        from utils.minecraft_realm_system import MinecraftRealmSystem
        
        # Initialize realm system
        realm_system = MinecraftRealmSystem()
        
        if method_value == "invite_link":
            if not realm_code:
                embed = discord.Embed(
                    title="❌ Missing Realm Code",
                    description="Please provide a realm invitation code for the invite link method.",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Configure invite link method
            success = realm_system.configure_invite_link(guild_id, "CARTEL Realm", realm_code)
            
            if success:
                embed = discord.Embed(
                    title="✅ Invite Link Method Configured",
                    description=f"Minecraft realm automation configured with invite link method.",
                    color=discord.Color.green()
                )
                embed.add_field(
                    name="🔗 Realm Code",
                    value=f"`{realm_code}`",
                    inline=False
                )
                embed.add_field(
                    name="📋 How It Works",
                    value="• Users will receive realm invitation links\n• Manual approval process\n• Direct realm access through Minecraft",
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="❌ Configuration Failed",
                    description="Failed to configure invite link method. Please check the realm code.",
                    color=discord.Color.red()
                )
            
        elif method_value == "manual":
            # Configure manual instructions method
            success = realm_system.configure_manual_instructions()
            
            if success:
                embed = discord.Embed(
                    title="✅ Manual Instructions Method Configured",
                    description="Minecraft realm automation configured with manual instructions method.",
                    color=discord.Color.green()
                )
                embed.add_field(
                    name="📋 How It Works",
                    value="• Users receive step-by-step instructions\n• Manual setup process\n• Administrator provides guidance",
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="❌ Configuration Failed",
                    description="Failed to configure manual instructions method.",
                    color=discord.Color.red()
                )
            
        elif method_value == "api":
            if not api_token:
                embed = discord.Embed(
                    title="❌ Missing API Token",
                    description="Please provide a Microsoft API token for the API integration method.",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Configure API integration method
            success = realm_system.configure_api_integration(guild_id, "CARTEL Realm", api_token)
            
            if success:
                embed = discord.Embed(
                    title="✅ API Integration Method Configured",
                    description="Minecraft realm automation configured with API integration method.",
                    color=discord.Color.green()
                )
                embed.add_field(
                    name="🔑 API Token",
                    value="Token configured (hidden for security)",
                    inline=False
                )
                embed.add_field(
                    name="📋 How It Works",
                    value="• Automatic realm invitations\n• Microsoft API integration\n• Seamless user experience",
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="❌ Configuration Failed",
                    description="Failed to configure API integration method. Please check the API token.",
                    color=discord.Color.red()
                )
        
        embed.add_field(
            name="🎮 Next Steps",
            value="Users can now use `/minecraft-realm panel` to request realm access.",
            inline=False
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in setup-minecraft-automation command: {e}")
        embed = discord.Embed(
            title="❌ Setup Error",
            description="An error occurred while configuring Minecraft realm automation.",
            color=discord.Color.red()
        )
        embed.add_field(
            name="Error Details",
            value=f"```{str(e)[:1000]}```",
            inline=False
        )
        await interaction.followup.send(embed=embed, ephemeral=True)


# Casino System Commands
@bot.tree.command(name="casino", description="Access the cryptocurrency casino")
async def casino_command(interaction: discord.Interaction):
    """Main casino dashboard command"""
    try:
        # Check license status first
        is_licensed, license_embed, license_view = check_license_status(interaction)
        if not is_licensed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
            return
        
        user_id = interaction.user.id
        
        # Early validation before deferring
        if not casino_system:
            await interaction.response.send_message("❌ Casino system is not available.", ephemeral=True)
            return
            
        await interaction.response.defer(ephemeral=True)
        
        # Check if user has casino account
        account = casino_system.get_user_account(user_id)
        has_account = account is not None
        
        # Check authorization for real money gambling
        is_authorized = casino_system.is_user_authorized(user_id)
        
        # Create account if doesn't exist
        if not has_account:
            account = casino_system.get_user_account(user_id)  # This creates if doesn't exist
            if not account:
                embed = discord.Embed(
                    title="❌ Casino Error",
                    description="Failed to create casino account. Please try again later.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
        
        # Get casino mode settings
        mode_settings = casino_system.get_casino_mode_settings(interaction.guild_id if interaction.guild else 0, user_id)
        is_fake_mode = mode_settings.get('fake_money_mode', True)
        
        # Create main casino view
        view = CasinoMainView(user_id)
        
        # Set embed color and title based on mode and authorization
        if is_authorized and not is_fake_mode:
            embed_color = 0xFF6B00  # Orange for real money mode
            title = "🎰 Cryptocurrency Casino - Real Money Mode"
            description = "Welcome to real cryptocurrency gambling!"
        else:
            embed_color = 0x00FF00  # Green for fake money mode
            title = "🎰 Cryptocurrency Casino - Practice Mode"
            description = "Welcome to the practice casino!"
        
        embed = discord.Embed(
            title=title,
            description=description,
            color=embed_color
        )
        
        # Show appropriate balance based on mode
        if is_fake_mode:
            fake_btc = mode_settings.get('fake_btc_balance', 1.0)
            fake_eth = mode_settings.get('fake_eth_balance', 10.0)
            embed.add_field(
                name="💰 Your Practice Balance",
                value=f"₿ {fake_btc:.6f} BTC (Fake)\nΞ {fake_eth:.6f} ETH (Fake)",
                inline=True
            )
        else:
            embed.add_field(
                name="💰 Your Real Balance",
                value=f"₿ {account['btc_balance']:.8f} BTC\nΞ {account['eth_balance']:.8f} ETH",
                inline=True
            )
        
        embed.add_field(
            name="📊 Stats",
            value=f"Games Played: {account.get('games_played', 0)}\nTotal Wagered: {account.get('total_wagered', 0):.8f}",
            inline=True
        )
        
        embed.add_field(
            name="🎮 Available Games",
            value="🃏 Blackjack • 🎰 Slots • 🎲 Dice • 🪙 Coinflip",
            inline=False
        )
        
        # Authorization status only (activation system removed)
        auth_status = "✅ Authorized" if is_authorized else "❌ Not Authorized"
        mode_status = "🎮 Practice Mode" if is_fake_mode else "💰 Real Money Mode"
        
        embed.add_field(
            name="Account Status",
            value=auth_status,
            inline=True
        )
        
        embed.add_field(
            name="Current Mode",
            value=mode_status,
            inline=True
        )
        
        # Add warnings and instructions
        if not is_authorized:
            embed.add_field(
                name="⚠️ Authorization Required",
                value="Contact a bot manager to get authorized for real money gambling. You can practice with fake money in the meantime.",
                inline=False
            )
        elif is_fake_mode and is_authorized:
            embed.add_field(
                name="💡 Ready for Real Money",
                value="You're authorized! Use `/casino-mode` to switch to real cryptocurrency gambling.",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in casino command: {e}")
        error_embed = discord.Embed(
            title="❌ Casino Error",
            description="An error occurred while accessing the casino.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="casino-balance", description="Check your casino cryptocurrency balance")
async def casino_balance_command(interaction: discord.Interaction):
    """Check casino balance"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        account = casino_system.get_user_account(interaction.user.id)
        
        embed = discord.Embed(
            title="💰 Casino Balance",
            color=0x00ff00
        )
        
        embed.add_field(
            name="Bitcoin (BTC)",
            value=f"{account['btc_balance']:.8f} BTC",
            inline=True
        )
        
        embed.add_field(
            name="Ethereum (ETH)",
            value=f"{account['eth_balance']:.8f} ETH",
            inline=True
        )
        
        total_usd = 0  # Would need real-time price data
        embed.add_field(
            name="Total Value",
            value="Enable price API for USD value",
            inline=True
        )
        
        # Check authorization status instead of activation (which was removed)
        is_authorized = casino_system.is_user_authorized(interaction.user.id)
        embed.add_field(
            name="Account Status",
            value="✅ Authorized" if is_authorized else "❌ Not Authorized",
            inline=False
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error checking casino balance: {e}")
        await interaction.followup.send("Error checking balance.", ephemeral=True)

@bot.tree.command(name="casino-deposit", description="Get cryptocurrency deposit addresses")
@app_commands.describe(currency="Cryptocurrency to deposit (btc or eth)")
async def casino_deposit_command(interaction: discord.Interaction, currency: str):
    """Generate deposit address"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Check if user is authorized for real money gambling
        is_authorized = casino_system.is_user_authorized(interaction.user.id)
        
        if not is_authorized:
            embed = discord.Embed(
                title="❌ Authorization Required",
                description="You must be authorized for real money gambling to deposit cryptocurrency.",
                color=0xff0000
            )
            embed.add_field(
                name="What You Can Do",
                value="• Use `/casino` to access fake money gambling\n"
                      "• Contact bot managers for real money authorization\n"
                      "• Practice with fake currency while waiting for authorization",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        currency = currency.lower()
        if currency not in ['btc', 'eth']:
            await interaction.followup.send("Invalid currency. Use 'btc' or 'eth'.", ephemeral=True)
            return
        
        address = await casino_system.generate_crypto_address(interaction.user.id, currency)
        
        currency_names = {'btc': 'Bitcoin', 'eth': 'Ethereum'}
        currency_symbols = {'btc': '₿', 'eth': 'Ξ'}
        currency_colors = {'btc': 0xf7931a, 'eth': 0x627eea}
        
        embed = discord.Embed(
            title=f"{currency_symbols[currency]} {currency_names[currency]} Deposit",
            description=f"Send {currency_names[currency]} to this address:",
            color=currency_colors[currency]
        )
        
        embed.add_field(
            name="Deposit Address",
            value=f"`{address}`",
            inline=False
        )
        
        min_deposits = {'btc': '0.0001 BTC', 'eth': '0.001 ETH'}
        confirmations = {'btc': '3', 'eth': '12'}
        
        embed.add_field(
            name="Important Information",
            value=f"• Minimum deposit: {min_deposits[currency]}\n"
                  f"• Deposits credited after {confirmations[currency]} confirmations\n"
                  f"• Only send {currency_names[currency]} to this address\n"
                  f"• Deposits are automatically credited to your account",
            inline=False
        )
        
        embed.set_footer(text="⚠️ Double-check the address before sending funds")
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error generating deposit address: {e}")
        await interaction.followup.send("Error generating deposit address.", ephemeral=True)

@bot.tree.command(name="casino-withdraw", description="Withdraw cryptocurrency from casino")
@app_commands.describe(
    currency="Cryptocurrency to withdraw (btc or eth)",
    amount="Amount to withdraw",
    address="Your cryptocurrency address"
)
async def casino_withdraw_command(interaction: discord.Interaction, currency: str, amount: float, address: str):
    """Process cryptocurrency withdrawal"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Check if user is authorized for real money gambling
        is_authorized = casino_system.is_user_authorized(interaction.user.id)
        
        if not is_authorized:
            embed = discord.Embed(
                title="❌ Authorization Required",
                description="You must be authorized for real money gambling to withdraw cryptocurrency.",
                color=0xff0000
            )
            embed.add_field(
                name="What You Can Do",
                value="• Use `/casino` to access fake money gambling\n"
                      "• Contact bot managers for real money authorization\n"
                      "• Only authorized users can withdraw real cryptocurrency",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        currency = currency.lower()
        if currency not in ['btc', 'eth']:
            await interaction.followup.send("Invalid currency. Use 'btc' or 'eth'.", ephemeral=True)
            return
        
        if amount <= 0:
            await interaction.followup.send("Amount must be greater than 0.", ephemeral=True)
            return
        
        account = casino_system.get_user_account(interaction.user.id)
        balance_key = f"{currency}_balance"
        
        if account[balance_key] < amount:
            await interaction.followup.send(
                f"Insufficient balance. You have {account[balance_key]:.8f} {currency.upper()}",
                ephemeral=True
            )
            return
        
        tx_hash = await casino_system.process_withdrawal(interaction.user.id, currency, amount, address.strip())
        
        embed = discord.Embed(
            title=f"✅ {currency.upper()} Withdrawal Initiated",
            color=0x00ff00
        )
        
        embed.add_field(
            name="Amount",
            value=f"{amount:.8f} {currency.upper()}",
            inline=True
        )
        
        embed.add_field(
            name="Destination Address",
            value=f"`{address}`",
            inline=False
        )
        
        embed.add_field(
            name="Transaction Hash",
            value=f"`{tx_hash}`",
            inline=False
        )
        
        embed.add_field(
            name="Status",
            value="⏳ Processing - Allow 10-30 minutes for completion",
            inline=False
        )
        
        embed.set_footer(text="You will receive a confirmation when the transaction is complete")
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except ValueError as e:
        await interaction.followup.send(f"Error: {str(e)}", ephemeral=True)
    except Exception as e:
        logger.error(f"Error processing withdrawal: {e}")
        await interaction.followup.send("Error processing withdrawal.", ephemeral=True)

@bot.tree.command(name="casino-stats", description="View your casino gaming statistics")
async def casino_stats_command(interaction: discord.Interaction):
    """Display user casino statistics"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Check if user has casino account
        account = casino_system.get_user_account(interaction.user.id)
        if not account:
            embed = discord.Embed(
                title="❌ No Casino Account",
                description="You don't have a casino account yet. Use `/casino` to create one.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        stats = casino_system.get_user_stats(interaction.user.id)
        
        embed = discord.Embed(
            title="📊 Your Casino Statistics",
            color=0x9b59b6
        )
        
        embed.add_field(
            name="Overall Stats",
            value=f"Total Games: {stats['total_games']:,}\n"
                  f"Total Wagered: {stats['total_wagered']:.8f}\n"
                  f"Total Won: {stats['total_won']:.8f}\n"
                  f"Net Profit/Loss: {stats['net_profit']:+.8f}",
            inline=True
        )
        
        # Check authorization status instead of activation (which was removed)
        is_authorized = casino_system.is_user_authorized(interaction.user.id)
        embed.add_field(
            name="Account Info",
            value=f"VIP Level: {account['vip_level']}\n"
                  f"Member Since: {account['created_at'][:10]}\n"
                  f"Status: {'✅ Authorized' if is_authorized else '❌ Not Authorized'}",
            inline=True
        )
        
        if stats['game_breakdown']:
            game_text = ""
            for game, data in stats['game_breakdown'].items():
                win_rate = (data['won'] / data['wagered'] * 100) if data['wagered'] > 0 else 0
                game_text += f"**{game.title()}**\n"
                game_text += f"  Games: {data['games']}\n"
                game_text += f"  Profit: {data['profit']:+.8f}\n"
                game_text += f"  Win Rate: {win_rate:.1f}%\n\n"
            
            embed.add_field(
                name="Game Breakdown",
                value=game_text or "No games played yet",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error getting casino stats: {e}")
        await interaction.followup.send("Error retrieving statistics.", ephemeral=True)

@bot.tree.command(name="casino-transactions", description="View your recent casino transactions")
@app_commands.describe(limit="Number of transactions to show (1-20)")
async def casino_transactions_command(interaction: discord.Interaction, limit: int = 10):
    """Display recent transactions"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Check if user has casino account
        account = casino_system.get_user_account(interaction.user.id)
        if not account:
            embed = discord.Embed(
                title="❌ No Casino Account",
                description="You don't have a casino account yet. Use `/casino` to create one.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        if limit < 1 or limit > 20:
            limit = 10
        
        transactions = casino_system.get_transaction_history(interaction.user.id, limit)
        
        embed = discord.Embed(
            title="💳 Recent Transactions",
            color=0x3498db
        )
        
        if not transactions:
            embed.description = "No transactions found."
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        for i, tx in enumerate(transactions, 1):
            status_emoji = {"completed": "✅", "pending": "⏳", "failed": "❌"}.get(tx['status'], "❓")
            type_emoji = {"deposit": "📥", "withdrawal": "📤"}.get(tx['type'], "💸")
            
            embed.add_field(
                name=f"{i}. {type_emoji} {tx['type'].title()}",
                value=f"Amount: {tx['amount']:.8f} {tx['currency']}\n"
                      f"Status: {status_emoji} {tx['status'].title()}\n"
                      f"Date: {tx['created_at'][:16]}\n"
                      f"Hash: `{tx['tx_hash'][:16]}...`",
                inline=True
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error getting transactions: {e}")
        await interaction.followup.send("Error retrieving transactions.", ephemeral=True)

# Casino Administration Commands


@bot.tree.command(name="casino-admin", description="Casino administration panel (Bot Managers only)")
async def casino_admin_command(interaction: discord.Interaction):
    """Casino admin dashboard"""
    await interaction.response.defer(ephemeral=True)
    
    try:
        if not is_bot_manager(interaction.user.id):
            await interaction.followup.send("Access denied. Bot managers only.", ephemeral=True)
            return
        
        # Get casino statistics with proper error handling
        import sqlite3
        try:
            conn = sqlite3.connect(casino_system.db_path, timeout=10.0)
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM casino_users')
            total_users = cursor.fetchone()[0]
            
            cursor.execute('SELECT SUM(btc_balance), SUM(eth_balance) FROM casino_users')
            balances = cursor.fetchone()
            total_btc = balances[0] or 0
            total_eth = balances[1] or 0
            
            cursor.execute('SELECT COUNT(*) FROM transactions WHERE status = "pending"')
            pending_txs = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM game_history WHERE created_at > datetime("now", "-24 hours")')
            games_24h = cursor.fetchone()[0]
            
            conn.close()
        except sqlite3.Error as db_error:
            logger.error(f"Casino database error: {db_error}")
            await interaction.followup.send("❌ Casino database error. Please check system status.", ephemeral=True)
            return
        
        # Count authorized users from the authorization database
        try:
            auth_conn = sqlite3.connect(casino_system.auth_db_path, timeout=10.0)
            auth_cursor = auth_conn.cursor()
            auth_cursor.execute('SELECT COUNT(*) FROM authorized_users')
            authorized_users = auth_cursor.fetchone()[0]
            auth_conn.close()
        except sqlite3.Error as auth_error:
            logger.error(f"Authorization database error: {auth_error}")
            authorized_users = 0  # Fallback value
        
        embed = discord.Embed(
            title="🎰 Casino Administration Panel",
            color=0xffd700
        )
        
        embed.add_field(
            name="User Statistics",
            value=f"Total Users: {total_users:,}\n"
                  f"Authorized Users: {authorized_users:,}\n"
                  f"Authorization Rate: {(authorized_users/max(total_users,1)*100):.1f}%",
            inline=True
        )
        
        embed.add_field(
            name="Platform Balances",
            value=f"Total BTC: {total_btc:.8f}\n"
                  f"Total ETH: {total_eth:.8f}",
            inline=True
        )
        
        embed.add_field(
            name="Activity",
            value=f"Pending Transactions: {pending_txs:,}\n"
                  f"Games (24h): {games_24h:,}",
            inline=True
        )
        
        embed.add_field(
            name="Available Commands",
            value="• `/casino-authorize` - Authorize users for real money gambling\n"
                  "• `/casino-transactions` - View transaction history\n"
                  "• `/casino-stats` - Platform statistics",
            inline=False
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in casino admin: {e}")
        await interaction.followup.send("Error accessing admin panel.", ephemeral=True)

# ========================= ADVANCED REAL GAMBLING FEATURES =========================

@bot.tree.command(name="casino-leaderboard", description="View the global casino leaderboard with navigation")
@app_commands.describe(currency="Currency to display (btc or eth)")
async def casino_leaderboard_command(interaction: discord.Interaction, currency: str = "btc"):
    """Display the global casino leaderboard"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        if currency.lower() not in ['btc', 'eth']:
            await interaction.followup.send("❌ Invalid currency. Use 'btc' or 'eth'.", ephemeral=True)
            return
        
        view = GlobalLeaderboardView(bot, currency.lower())
        embed = await view.get_leaderboard_embed()
        
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in casino leaderboard command: {e}")
        error_embed = discord.Embed(
            title="❌ Leaderboard Error",
            description="An error occurred while loading the leaderboard.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="casino-mode", description="Manage fake/real money gambling mode")
async def casino_mode_command(interaction: discord.Interaction):
    """Casino mode management"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Check if user is authorized for real money gambling
        is_authorized = casino_system.is_user_authorized(interaction.user.id)
        
        if not is_authorized:
            # User is not authorized - they can only use fake money mode
            embed = discord.Embed(
                title="🎰 Casino Mode - Fake Money Only",
                description="You are currently **not authorized** for real money gambling.\n\n"
                           "You can only use **fake money mode** until authorized by bot managers.",
                color=0xffa500
            )
            embed.add_field(
                name="Current Status",
                value="❌ **Not Authorized** for real money\n✅ **Fake money mode** available",
                inline=False
            )
            embed.add_field(
                name="What You Can Do",
                value="• Use `/casino` to access fake money casino\n"
                      "• Practice with fake currency\n"
                      "• Contact bot managers for real money authorization",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # User is authorized - show full mode management
        casino_system.initialize_casino_mode(interaction.guild_id, interaction.user.id)
        
        view = CasinoModeView(bot, interaction.guild_id, interaction.user.id)
        embed = await view.get_mode_embed()
        
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in casino mode command: {e}")
        error_embed = discord.Embed(
            title="❌ Mode Error",
            description="An error occurred while accessing casino mode settings.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="casino-notifications", description="Configure your casino notification preferences")
async def casino_notifications_command(interaction: discord.Interaction):
    """Manage casino notification preferences"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        view = CasinoNotificationView(bot, interaction.user.id)
        embed = await view.get_preferences_embed()
        
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in casino notifications command: {e}")
        error_embed = discord.Embed(
            title="❌ Notifications Error",
            description="An error occurred while accessing notification preferences.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="casino-lifecycle", description="View casino lifecycle events and logs")
@app_commands.describe(
    user="View logs for specific user (optional)",
    event_type="Filter by event type (optional)"
)
async def casino_lifecycle_command(interaction: discord.Interaction, user: discord.User = None, event_type: str = None):
    """View casino lifecycle logs"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Only bot managers can view other users' logs
        if user and user.id != interaction.user.id and not is_bot_manager(interaction.user.id):
            await interaction.followup.send("❌ You can only view your own lifecycle events.", ephemeral=True)
            return
        
        target_user_id = user.id if user else interaction.user.id
        view = LifecycleLogView(bot, interaction.guild_id, target_user_id)
        view.event_filter = event_type
        
        embed = await view.get_log_embed()
        
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in casino lifecycle command: {e}")
        error_embed = discord.Embed(
            title="❌ Lifecycle Error",
            description="An error occurred while accessing lifecycle logs.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="casino-authorize", description="Authorize a user for real money gambling (Bot Managers only)")
@app_commands.describe(
    user="User to authorize",
    notes="Authorization notes (optional)"
)
async def casino_authorize_command(interaction: discord.Interaction, user: discord.User, notes: str = ""):
    """Authorize user for real money gambling"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        if not is_bot_manager(interaction.user.id):
            await interaction.followup.send("❌ Access denied. Bot managers only.", ephemeral=True)
            return
        
        # Check if user is already authorized
        if casino_system.is_user_authorized(user.id):
            embed = discord.Embed(
                title="ℹ️ User Already Authorized",
                description=f"{user.mention} is already authorized for real money gambling.",
                color=0x3498db
            )
            embed.add_field(
                name="Status",
                value="✅ Real money gambling access active",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Use the corrected authorization method
        casino_system.authorize_user(user.id, interaction.user.id, notes)
        
        # Log the authorization
        casino_system.log_lifecycle_event(
            user.id, "real_money_authorization", 
            f"Authorized for real money gambling by {interaction.user.display_name}",
            metadata=notes, guild_id=interaction.guild_id, channel_id=interaction.channel_id
        )
        
        embed = discord.Embed(
            title="✅ Real Money Gambling Authorized",
            description=f"Successfully authorized {user.mention} for real money gambling.",
            color=0x00ff00
        )
        
        embed.add_field(
            name="User",
            value=f"{user.display_name} ({user.id})",
            inline=True
        )
        
        embed.add_field(
            name="Authorized By",
            value=f"{interaction.user.display_name}",
            inline=True
        )
        
        if notes:
            embed.add_field(
                name="Notes",
                value=notes,
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
        # Notify the user
        try:
            user_embed = discord.Embed(
                title="🎰 Real Money Gambling Authorized!",
                description="You have been authorized for real money gambling in the casino.",
                color=0x00ff00
            )
            user_embed.add_field(
                name="Next Steps",
                value="• Use `/casino-mode` to switch between fake and real money modes\n"
                      "• Use `/casino` to access the casino dashboard\n"
                      "• Start playing with real cryptocurrency!",
                inline=False
            )
            await user.send(embed=user_embed)
        except:
            pass  # User has DMs disabled
        
    except Exception as e:
        logger.error(f"Error in casino authorize command: {e}")
        await interaction.followup.send("❌ Error authorizing user.", ephemeral=True)

@bot.tree.command(name="casino-check-auth", description="Check if a user is authorized for real money gambling (Bot Managers only)")
@app_commands.describe(user="User to check authorization status for")
async def casino_check_auth_command(interaction: discord.Interaction, user: discord.User):
    """Check user authorization status for real money gambling"""
    await interaction.response.defer(ephemeral=True)
    
    try:
        if not is_bot_manager(interaction.user.id):
            await interaction.followup.send("❌ Access denied. Bot managers only.", ephemeral=True)
            return
        
        # Check authorization status
        is_authorized = casino_system.is_user_authorized(user.id)
        
        # Get authorization details if authorized
        auth_details = None
        if is_authorized:
            import sqlite3
            conn = sqlite3.connect('casino_auth.db', timeout=5.0)
            cursor = conn.cursor()
            cursor.execute('''
                SELECT authorized_by, authorization_date, notes, authorization_level, real_money_enabled
                FROM authorized_users WHERE user_id = ?
            ''', (user.id,))
            auth_details = cursor.fetchone()
            conn.close()
        
        # Create status embed
        if is_authorized and auth_details:
            embed = discord.Embed(
                title="✅ User Authorization Status",
                description=f"{user.mention} is **authorized** for real money gambling.",
                color=0x00ff00
            )
            
            embed.add_field(
                name="Authorization Level",
                value=auth_details[3] or "basic",
                inline=True
            )
            
            embed.add_field(
                name="Real Money Enabled",
                value="✅ Yes" if auth_details[4] else "❌ No",
                inline=True
            )
            
            embed.add_field(
                name="Authorization Date",
                value=auth_details[1][:16] if auth_details[1] else "Unknown",
                inline=True
            )
            
            # Try to get authorizer name
            authorizer_name = "Unknown"
            if auth_details[0]:
                try:
                    authorizer = await bot.fetch_user(auth_details[0])
                    authorizer_name = authorizer.display_name
                except:
                    authorizer_name = f"User ID: {auth_details[0]}"
            
            embed.add_field(
                name="Authorized By",
                value=authorizer_name,
                inline=True
            )
            
            if auth_details[2]:  # Notes
                embed.add_field(
                    name="Notes",
                    value=auth_details[2],
                    inline=False
                )
        else:
            embed = discord.Embed(
                title="❌ User Authorization Status",
                description=f"{user.mention} is **not authorized** for real money gambling.",
                color=0xff0000
            )
            
            embed.add_field(
                name="Status",
                value="❌ Not authorized for real money gambling",
                inline=False
            )
            
            embed.add_field(
                name="Next Steps",
                value="Use `/casino-authorize` to authorize this user for real money gambling.",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error checking authorization status: {e}")
        await interaction.followup.send("❌ Error checking authorization status.", ephemeral=True)

@bot.tree.command(name="casino-events", description="Configure casino events logging channel (Bot Managers only)")
@app_commands.describe(
    channel="Channel where casino wins/losses will be logged",
    min_bet="Minimum bet amount to log (default: 0.0)",
    disable="Disable events logging"
)
async def casino_events_command(interaction: discord.Interaction, 
                               channel: discord.TextChannel = None, 
                               min_bet: float = 0.0,
                               disable: bool = False):
    # Check if user is bot manager
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("❌ Only bot managers can configure casino events.", ephemeral=True)
        return
    
    # Pre-validate inputs to prevent timeouts
    if disable:
        await interaction.response.defer()
        # Disable events logging
        success = casino_system.disable_events_logging(interaction.guild.id)
        
        if success:
            embed = discord.Embed(
                title="🔇 Casino Events Disabled",
                description="Casino events logging has been disabled for this server.",
                color=discord.Color.orange()
            )
        else:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to disable casino events logging.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed)
        return
    
    if not channel:
        await interaction.response.defer()
        # Show current configuration
        config = casino_system.get_events_config(interaction.guild.id)
        
        if config and config['events_enabled']:
            try:
                events_channel = bot.get_channel(config['channel_id'])
                embed = discord.Embed(
                    title="🎰 Casino Events Configuration",
                    description="Current casino events logging settings:",
                    color=discord.Color.blue()
                )
                embed.add_field(
                    name="Events Channel",
                    value=events_channel.mention if events_channel else "Channel not found",
                    inline=False
                )
                embed.add_field(
                    name="Minimum Bet Threshold",
                    value=f"{config['min_bet_threshold']:.6f} BTC/ETH",
                    inline=True
                )
                embed.add_field(
                    name="Track Wins",
                    value="✅ Yes" if config['track_wins'] else "❌ No",
                    inline=True
                )
                embed.add_field(
                    name="Track Losses",
                    value="✅ Yes" if config['track_losses'] else "❌ No",
                    inline=True
                )
                embed.add_field(
                    name="Status",
                    value="🟢 Active" if config['events_enabled'] else "🔴 Disabled",
                    inline=False
                )
            except Exception as e:
                embed = discord.Embed(
                    title="❌ Error",
                    description="Failed to retrieve events configuration.",
                    color=discord.Color.red()
                )
        else:
            embed = discord.Embed(
                title="🎰 Casino Events Not Configured",
                description="Casino events logging is not set up for this server.",
                color=discord.Color.orange()
            )
            embed.add_field(
                name="Setup Instructions",
                value="Use `/casino-events channel:#your-channel` to set up events logging.",
                inline=False
            )
        
        await interaction.followup.send(embed=embed)
        return
    
    await interaction.response.defer()
    
    try:
        # Set events channel
        success = casino_system.set_events_channel(interaction.guild.id, channel.id, min_bet)
        
        if success:
            embed = discord.Embed(
                title="✅ Casino Events Configured",
                description=f"Casino events will now be logged in {channel.mention}",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Events Channel",
                value=channel.mention,
                inline=False
            )
            embed.add_field(
                name="Minimum Bet Threshold",
                value=f"{min_bet:.6f} BTC/ETH",
                inline=True
            )
            embed.add_field(
                name="What gets logged?",
                value="• Game wins and losses\n• Player names and amounts\n• Timestamps and game types\n• Win/loss amounts and payouts",
                inline=False
            )
            embed.add_field(
                name="Example Log",
                value="🎰 **Win** | @Player won **0.005 BTC** playing Blackjack (bet: 0.002 BTC)",
                inline=False
            )
            
            # Send test message to events channel
            test_embed = discord.Embed(
                title="🎰 Casino Events Logging Activated",
                description="This channel will now receive casino game activity logs.",
                color=discord.Color.green()
            )
            test_embed.add_field(
                name="What you'll see here:",
                value="• Player wins and losses\n• Game types and bet amounts\n• Timestamps and payouts\n• Real-time casino activity",
                inline=False
            )
            
            try:
                await channel.send(embed=test_embed)
            except:
                pass  # Channel permissions might not allow bot to send
                
        else:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to configure casino events logging.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Error configuring casino events: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while configuring casino events.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed)

# ========================= CRYPTO GIFTING COMMANDS =========================

@bot.tree.command(name="crypto-gift", description="Send cryptocurrency gifts to players (Bot Managers only)")
async def crypto_gift(interaction: discord.Interaction):
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("Only bot managers can send crypto gifts.", ephemeral=True)
        return
    
    try:
        # Get main wallet balances
        btc_wallet = crypto_gifting_system.get_main_wallet_balance('btc')
        eth_wallet = crypto_gifting_system.get_main_wallet_balance('eth')
        
        embed = discord.Embed(
            title="💰 Send Cryptocurrency Gift",
            description="Send real money to players from the main wallet.",
            color=0xffd700
        )
        
        embed.add_field(
            name="Main Wallet Status",
            value=f"**BTC Available:** {btc_wallet['available_balance']:.8f} BTC\n"
                  f"**ETH Available:** {eth_wallet['available_balance']:.8f} ETH",
            inline=True
        )
        
        embed.add_field(
            name="Instructions",
            value="• Click 'Send Gift' to create a new gift\n"
                  "• Gifts require approval before completion\n"
                  "• All transactions are logged for audit",
            inline=False
        )
        
        # Create view with send gift button
        view = discord.ui.View(timeout=300)
        
        send_button = discord.ui.Button(
            label="💸 Send Gift",
            style=discord.ButtonStyle.primary,
            custom_id="send_crypto_gift"
        )
        
        async def send_gift_callback(button_interaction):
            if button_interaction.user.id != interaction.user.id:
                await button_interaction.response.send_message("Only the command user can send gifts.", ephemeral=True)
                return
            
            modal = GiftModal(bot)
            await button_interaction.response.send_modal(modal)
        
        send_button.callback = send_gift_callback
        view.add_item(send_button)
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in crypto gift command: {e}")
        await interaction.response.send_message("Error accessing crypto gift system.", ephemeral=True)

@bot.tree.command(name="crypto-wallet", description="Manage main cryptocurrency wallet (Bot Managers only)")
async def crypto_wallet(interaction: discord.Interaction):
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("Only bot managers can access the main wallet.", ephemeral=True)
        return
    
    try:
        # Get wallet balances
        btc_wallet = crypto_gifting_system.get_main_wallet_balance('btc')
        eth_wallet = crypto_gifting_system.get_main_wallet_balance('eth')
        
        # Get pending gifts
        pending_gifts = crypto_gifting_system.get_pending_gifts()
        
        embed = discord.Embed(
            title="💰 Main Cryptocurrency Wallet",
            color=0x00ff00
        )
        
        embed.add_field(
            name="BTC Wallet",
            value=f"**Total:** {btc_wallet['total_balance']:.8f} BTC\n"
                  f"**Available:** {btc_wallet['available_balance']:.8f} BTC\n"
                  f"**Reserved:** {btc_wallet['reserved_balance']:.8f} BTC",
            inline=True
        )
        
        embed.add_field(
            name="ETH Wallet",
            value=f"**Total:** {eth_wallet['total_balance']:.8f} ETH\n"
                  f"**Available:** {eth_wallet['available_balance']:.8f} ETH\n"
                  f"**Reserved:** {eth_wallet['reserved_balance']:.8f} ETH",
            inline=True
        )
        
        embed.add_field(
            name="Pending Gifts",
            value=f"**Count:** {len(pending_gifts)}\n"
                  f"**Total Value:** Varies",
            inline=True
        )
        
        if pending_gifts:
            pending_list = []
            for gift in pending_gifts[:5]:  # Show first 5
                pending_list.append(f"• {gift['amount']:.8f} {gift['currency'].upper()} to <@{gift['recipient_id']}>")
            
            embed.add_field(
                name="Recent Pending Gifts",
                value="\n".join(pending_list) + (f"\n... and {len(pending_gifts) - 5} more" if len(pending_gifts) > 5 else ""),
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in crypto wallet command: {e}")
        await interaction.response.send_message("Error accessing wallet information.", ephemeral=True)

@bot.tree.command(name="gift-history", description="View cryptocurrency gift history")
async def gift_history(interaction: discord.Interaction):
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    try:
        # Get user's gift history
        history = crypto_gifting_system.get_gift_history(interaction.user.id, 10)
        
        embed = discord.Embed(
            title="🎁 Your Gift History",
            color=0x3498db
        )
        
        if not history:
            embed.description = "No gift transactions found."
        else:
            for i, gift in enumerate(history, 1):
                status_emoji = {
                    'pending': '⏳',
                    'approved': '✅',
                    'denied': '❌',
                    'completed': '🎉'
                }.get(gift['status'], '❓')
                
                direction = "Sent to" if gift['sender_id'] == interaction.user.id else "Received from"
                other_user_id = gift['recipient_id'] if gift['sender_id'] == interaction.user.id else gift['sender_id']
                
                embed.add_field(
                    name=f"{status_emoji} {direction} <@{other_user_id}>",
                    value=f"**Amount:** {gift['amount']:.8f} {gift['currency'].upper()}\n"
                          f"**Status:** {gift['status'].title()}\n"
                          f"**Date:** <t:{int(gift['created_at'])}:d>",
                    inline=True
                )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in gift history command: {e}")
        await interaction.response.send_message("Error retrieving gift history.", ephemeral=True)

@bot.tree.command(name="notification-preferences", description="Manage your cryptocurrency notification settings")
async def notification_preferences(interaction: discord.Interaction):
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    try:
        # Pre-load preferences to check if database is accessible
        prefs = crypto_gifting_system.get_user_notification_preferences(interaction.user.id)
        
        # Only defer after confirming database access works
        await interaction.response.defer(ephemeral=True)
        
        embed = discord.Embed(
            title="🔔 Notification Preferences",
            description="Manage when you receive notifications about cryptocurrency gifts and transactions.",
            color=0x9b59b6
        )
        
        embed.add_field(
            name="Current Settings",
            value=f"**Bitcoin Notifications:** {'✅ Enabled' if prefs['btc_notifications'] else '❌ Disabled'}\n"
                  f"**Ethereum Notifications:** {'✅ Enabled' if prefs['eth_notifications'] else '❌ Disabled'}\n"
                  f"**DM Notifications:** {'✅ Enabled' if prefs['dm_notifications'] else '❌ Disabled'}",
            inline=False
        )
        
        embed.add_field(
            name="What This Controls",
            value="• Bitcoin/Ethereum: Notifications when you receive those currencies\n"
                  "• DM Notifications: Whether to send notifications via direct message\n"
                  "• Settings apply to gift confirmations and wallet updates",
            inline=False
        )
        
        view = NotificationPreferencesView(interaction.user.id)
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in notification preferences command: {e}")
        # Check if interaction was already acknowledged
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message("Error accessing notification preferences. Please try again later.", ephemeral=True)
            else:
                await interaction.followup.send("Error accessing notification preferences. Please try again later.", ephemeral=True)
        except discord.errors.InteractionResponded:
            # If interaction was already responded to, try followup
            try:
                await interaction.followup.send("Error accessing notification preferences. Please try again later.", ephemeral=True)
            except:
                logger.error("Failed to send error message to user - interaction may have expired")

# ========================= CRYPTO GIFT DROP COMMANDS =========================

@bot.tree.command(name="drop-gift", description="Drop a cryptocurrency gift in this channel for others to claim")
@app_commands.describe(
    currency="Currency to drop (btc or eth)",
    amount="Total amount to drop",
    max_claims="Maximum number of users who can claim",
    duration="Duration in minutes (default: 60)",
    message="Custom message for the gift drop"
)
async def drop_gift_command(interaction: discord.Interaction, currency: str, amount: float, max_claims: int, duration: int = 60, message: str = None):
    """Create a cryptocurrency gift drop in the current channel"""
    try:
        # Check license status first
        is_licensed, license_embed, license_view = check_license_status(interaction)
        if not is_licensed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
            return
        
        # Validate bot manager permission before any interaction response
        if not is_bot_manager(interaction.user.id):
            await interaction.response.send_message("❌ Only bot managers can create crypto gift drops.", ephemeral=True)
            return
        
        # Pre-validate inputs to catch errors early
        if currency.lower() not in ['btc', 'eth']:
            await interaction.response.send_message("❌ Invalid currency. Use 'btc' or 'eth'.", ephemeral=True)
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
        
        # Check wallet balance before responding
        wallet_balance = crypto_gifting_system.get_main_wallet_balance(currency.lower())
        if wallet_balance['available_balance'] < amount:
            await interaction.response.send_message(
                f"❌ Insufficient wallet balance. Available: {wallet_balance['available_balance']:.8f} {currency.upper()}",
                ephemeral=True
            )
            return
        
        # Now defer for the longer operations
        await interaction.response.defer(ephemeral=True)
        
        # Create gift drop
        drop_id = crypto_gift_drop_system.create_gift_drop(
            creator_id=interaction.user.id,
            guild_id=interaction.guild_id,
            channel_id=interaction.channel_id,
            currency=currency.lower(),
            amount=amount,
            max_claims=max_claims,
            duration_minutes=duration,
            claim_message=message
        )
        
        if not drop_id:
            await interaction.edit_original_response(content="❌ Failed to create gift drop. Please try again.")
            return
        
        # Create gift drop embed and view with error handling
        try:
            # Get drop data to create embed manually
            drop = crypto_gift_drop_system.get_gift_drop(drop_id)
            if not drop:
                await interaction.edit_original_response(content="❌ Failed to retrieve created gift drop. Please try again.")
                return
            
            # Create embed manually to avoid view initialization issues
            from datetime import datetime, timezone, timedelta
            expires_at = datetime.fromisoformat(drop['expires_at'])
            now = datetime.now(timezone.utc)
            time_remaining = expires_at - now
            
            # Format time remaining
            hours, remainder = divmod(int(time_remaining.total_seconds()), 3600)
            minutes, _ = divmod(remainder, 60)
            time_str = f"{hours}h {minutes}m" if hours > 0 else f"{minutes}m"
            
            # Calculate individual claim amount
            claim_amount = drop['amount'] / drop['max_claims']
            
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
            
            embed.set_footer(text=f"Drop ID: {drop_id} | Created by bot manager")
            
            # Create view after embed is ready
            view = GiftDropClaimView(drop_id)
            
            # Send the gift drop message to the channel
            channel = interaction.channel
            drop_message = await channel.send(embed=embed, view=view)
            
            # Update the drop with message ID
            crypto_gift_drop_system.update_message_id(drop_id, drop_message.id)
            
            # Reserve the amount from main wallet
            crypto_gifting_system.reserve_wallet_balance(currency.lower(), amount)
            
            # Notify success
            await interaction.edit_original_response(
                content=f"✅ Gift drop created successfully! Drop ID: `{drop_id}`\n"
                       f"💰 Amount: {amount:.8f} {currency.upper()}\n"
                       f"👥 Max Claims: {max_claims}\n"
                       f"⏰ Duration: {duration} minutes"
            )
            
            logger.info(f"Created gift drop {drop_id} by {interaction.user.id} for {amount} {currency}")
            
        except Exception as view_error:
            logger.error(f"Error creating gift drop view: {view_error}")
            import traceback
            logger.error(f"View error traceback: {traceback.format_exc()}")
            
            # Try to clean up the failed drop
            try:
                crypto_gift_drop_system.delete_gift_drop(drop_id)
                logger.info(f"Cleaned up failed gift drop {drop_id}")
            except:
                pass
            
            await interaction.edit_original_response(content=f"❌ Gift drop display failed: {str(view_error)}")
        
    except Exception as e:
        logger.error(f"Error in drop gift command: {e}")
        import traceback
        logger.error(f"Drop gift command traceback: {traceback.format_exc()}")
        
        try:
            if interaction.response.is_done():
                await interaction.edit_original_response(content=f"❌ Gift drop error: {str(e)}")
            else:
                await interaction.response.send_message(f"❌ Gift drop error: {str(e)}", ephemeral=True)
        except Exception as response_error:
            logger.error(f"Failed to send error response: {response_error}")

@bot.tree.command(name="gift-drops", description="View active gift drops in this server")
async def gift_drops_command(interaction: discord.Interaction):
    """View active gift drops in the current server"""
    try:
        view = GiftDropManagementView(interaction.guild_id, interaction.user.id)
        embed = await view.get_management_embed()
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in gift drops command: {e}")
        await interaction.response.send_message("❌ An error occurred while loading gift drops.", ephemeral=True)

@bot.tree.command(name="my-claims", description="View your recent gift drop claims")
async def my_claims_command(interaction: discord.Interaction):
    """View user's recent gift drop claims"""
    try:
        claims = crypto_gift_drop_system.get_user_claims(interaction.user.id, 10)
        
        embed = discord.Embed(
            title="🎁 Your Gift Claims",
            color=0x00FF00
        )
        
        if not claims:
            embed.description = "You haven't claimed any gift drops yet."
        else:
            claims_text = ""
            total_btc = 0
            total_eth = 0
            
            for i, claim in enumerate(claims[:10], 1):
                claimed_at = datetime.fromisoformat(claim['claimed_at'])
                claims_text += f"**{i}.** {claim['amount_claimed']:.8f} {claim['currency'].upper()}\n"
                claims_text += f"   📅 <t:{int(claimed_at.timestamp())}:R> from <@{claim['creator_id']}>\n\n"
                
                if claim['currency'] == 'btc':
                    total_btc += claim['amount_claimed']
                else:
                    total_eth += claim['amount_claimed']
            
            embed.description = claims_text
            
            # Add totals
            totals_text = ""
            if total_btc > 0:
                totals_text += f"**Bitcoin:** {total_btc:.8f} BTC\n"
            if total_eth > 0:
                totals_text += f"**Ethereum:** {total_eth:.8f} ETH\n"
            
            if totals_text:
                embed.add_field(
                    name="💰 Total Claimed",
                    value=totals_text,
                    inline=False
                )
        
        embed.set_footer(text=f"Showing last {min(len(claims), 10)} claims")
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in my claims command: {e}")
        await interaction.response.send_message("❌ An error occurred while loading your claims.", ephemeral=True)

# ========================= HOUSE WALLET COMMANDS =========================

@bot.tree.command(name="house-wallet", description="Manage house cryptocurrency wallet configuration (Bot Managers only)")
async def house_wallet(interaction: discord.Interaction):
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("Only bot managers can access house wallet management.", ephemeral=True)
        return
    
    try:
        # Get house wallet configurations and balances
        btc_config = house_wallet_system.get_house_config('btc')
        eth_config = house_wallet_system.get_house_config('eth')
        btc_balance = house_wallet_system.get_house_balance('btc')
        eth_balance = house_wallet_system.get_house_balance('eth')
        
        embed = discord.Embed(
            title="🏠 House Wallet Management",
            description="Configure house wallet settings and manage cryptocurrency payouts.",
            color=0x2f3136
        )
        
        # BTC Configuration
        if btc_config:
            embed.add_field(
                name="₿ Bitcoin Configuration",
                value=f"**Payout %:** {btc_config['payout_percentage']:.1f}%\n"
                      f"**Min Payout:** {btc_config['min_payout_amount']:.8f} BTC\n"
                      f"**Auto Payout:** {'✅' if btc_config['auto_payout_enabled'] else '❌'}\n"
                      f"**Frequency:** {btc_config['payout_frequency_hours']}h",
                inline=True
            )
        else:
            embed.add_field(
                name="₿ Bitcoin Configuration",
                value="**Not configured**\nUse Configure BTC button",
                inline=True
            )
        
        # ETH Configuration
        if eth_config:
            embed.add_field(
                name="Ξ Ethereum Configuration",
                value=f"**Payout %:** {eth_config['payout_percentage']:.1f}%\n"
                      f"**Min Payout:** {eth_config['min_payout_amount']:.8f} ETH\n"
                      f"**Auto Payout:** {'✅' if eth_config['auto_payout_enabled'] else '❌'}\n"
                      f"**Frequency:** {eth_config['payout_frequency_hours']}h",
                inline=True
            )
        else:
            embed.add_field(
                name="Ξ Ethereum Configuration",
                value="**Not configured**\nUse Configure ETH button",
                inline=True
            )
        
        # House Balances
        if btc_balance and eth_balance:
            embed.add_field(
                name="💰 House Balances",
                value=f"**BTC:** {btc_balance['total_balance']:.8f}\n"
                      f"**ETH:** {eth_balance['total_balance']:.8f}\n"
                      f"**BTC Earnings:** {btc_balance['net_earnings']:.8f}\n"
                      f"**ETH Earnings:** {eth_balance['net_earnings']:.8f}",
                inline=False
            )
        
        embed.add_field(
            name="🔧 Available Actions",
            value="• Configure BTC/ETH settings\n• Create manual payouts\n• View all user wallets\n• Monitor payout history",
            inline=False
        )
        
        view = HouseWalletView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in house wallet command: {e}")
        await interaction.response.send_message("Error accessing house wallet system.", ephemeral=True)

@bot.tree.command(name="wallet-lookup", description="Look up individual user wallet information (Bot Managers only)")
async def wallet_lookup(interaction: discord.Interaction):
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("Only bot managers can lookup user wallets.", ephemeral=True)
        return
    
    try:
        modal = WalletLookupModal()
        await interaction.response.send_modal(modal)
        
    except Exception as e:
        logger.error(f"Error in wallet lookup command: {e}")
        await interaction.response.send_message("Error accessing wallet lookup.", ephemeral=True)

@bot.tree.command(name="all-wallets", description="View all user wallets with real/fake distinction (Bot Managers only)")
async def all_wallets(interaction: discord.Interaction):
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("Only bot managers can view all wallets.", ephemeral=True)
        return
    
    try:
        await show_all_wallets(interaction)
        
    except Exception as e:
        logger.error(f"Error in all wallets command: {e}")
        await interaction.response.send_message("Error accessing wallet information.", ephemeral=True)

@bot.tree.command(name="payout-history", description="View house wallet payout history (Bot Managers only)")
async def payout_history(interaction: discord.Interaction):
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("Only bot managers can view payout history.", ephemeral=True)
        return
    
    try:
        history = house_wallet_system.get_payout_history(20)
        
        embed = discord.Embed(
            title="💸 House Wallet Payout History",
            color=0x3498db,
            description="Recent house wallet payout transactions"
        )
        
        if not history:
            embed.add_field(name="No History", value="No payout transactions found", inline=False)
        else:
            for i, payout in enumerate(history[:10]):
                status_emoji = {
                    'pending': '⏳',
                    'completed': '✅',
                    'failed': '❌'
                }.get(payout['status'], '❓')
                
                recipient_text = f"<@{payout['recipient_id']}>" if payout['recipient_id'] else "Multiple Recipients"
                
                embed.add_field(
                    name=f"{status_emoji} {payout['amount']:.8f} {payout['currency'].upper()}",
                    value=f"**To:** {recipient_text}\n"
                          f"**Type:** {payout['recipient_type'].title()}\n"
                          f"**Date:** <t:{int(payout['created_at'].timestamp())}:R>\n"
                          f"**By:** <@{payout['initiated_by']}>",
                    inline=True
                )
        
        if len(history) > 10:
            embed.set_footer(text=f"Showing 10 of {len(history)} total payouts")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in payout history command: {e}")
        await interaction.response.send_message("Error accessing payout history.", ephemeral=True)

@bot.tree.command(name="fund-house", description="Get deposit addresses to fund the house wallet (Bot Managers only)")
@app_commands.describe(currency="Currency to fund (btc or eth)")
async def fund_house_command(interaction: discord.Interaction, currency: str):
    """Get deposit addresses for funding house wallet"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.send_message("🔄 Retrieving deposit address...", ephemeral=True)
    
    if not is_bot_manager(interaction.user.id):
        await interaction.edit_original_response(content="❌ Only bot managers can access house wallet funding.")
        return
    
    try:
        if currency.lower() not in ['btc', 'eth']:
            await interaction.edit_original_response(content="❌ Invalid currency. Use 'btc' or 'eth'.")
            return
        
        # Generate or retrieve deposit address
        address_info = house_wallet_system.generate_deposit_address(currency.lower())
        
        embed = discord.Embed(
            title=f"💰 House Wallet Funding - {address_info['currency']}",
            description=f"Send {address_info['currency']} to this address to fund the house wallet.",
            color=0xf39c12
        )
        
        embed.add_field(
            name=f"{address_info['currency']} Deposit Address",
            value=f"```{address_info['deposit_address']}```",
            inline=False
        )
        
        embed.add_field(
            name="Important Notes",
            value="• Only send the specified cryptocurrency to this address\n"
                  "• Deposits may take time to confirm on the blockchain\n"
                  "• Use `/house-deposit-history` to track deposits\n"
                  "• Contact bot managers if you need assistance",
            inline=False
        )
        
        if address_info['status'] == 'new':
            embed.add_field(
                name="Status",
                value="🆕 New address generated",
                inline=True
            )
        else:
            embed.add_field(
                name="Status", 
                value="♻️ Existing address retrieved",
                inline=True
            )
            
        embed.add_field(
            name="Created",
            value=f"<t:{int(datetime.fromisoformat(address_info['created_at'].replace('Z', '+00:00')).timestamp())}:R>",
            inline=True
        )
        
        embed.set_footer(text="⚠️ Bot Manager Only - Keep this information secure")
        
        await interaction.edit_original_response(content="", embed=embed)
        
    except Exception as e:
        logger.error(f"Error in fund house command: {e}")
        await interaction.edit_original_response(content="❌ Error retrieving deposit address.")

@bot.tree.command(name="record-house-deposit", description="Record a deposit to house wallet (Bot Managers only)")
@app_commands.describe(
    currency="Currency deposited (btc or eth)",
    amount="Amount deposited",
    transaction_hash="Blockchain transaction hash (optional)",
    from_address="Source address (optional)"
)
async def record_house_deposit_command(interaction: discord.Interaction, currency: str, amount: float, 
                                     transaction_hash: str = None, from_address: str = None):
    """Record a manual deposit to house wallet"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.send_message("🔄 Recording deposit...", ephemeral=True)
    
    if not is_bot_manager(interaction.user.id):
        await interaction.edit_original_response(content="❌ Only bot managers can record house deposits.")
        return
    
    try:
        if currency.lower() not in ['btc', 'eth']:
            await interaction.edit_original_response(content="❌ Invalid currency. Use 'btc' or 'eth'.")
            return
        
        if amount <= 0:
            await interaction.edit_original_response(content="❌ Amount must be greater than 0.")
            return
        
        # Record the deposit
        deposit_id = house_wallet_system.record_deposit(
            currency=currency.lower(),
            amount=amount,
            from_address=from_address,
            transaction_hash=transaction_hash,
            deposited_by=interaction.user.id
        )
        
        # Get updated balance
        balance = house_wallet_system.get_house_balance(currency.lower())
        
        embed = discord.Embed(
            title="✅ House Deposit Recorded",
            description=f"Successfully recorded deposit to house wallet.",
            color=0x27ae60
        )
        
        embed.add_field(
            name="Deposit Details",
            value=f"**Currency:** {currency.upper()}\n"
                  f"**Amount:** {amount:.8f} {currency.upper()}\n"
                  f"**Deposit ID:** `{deposit_id}`",
            inline=True
        )
        
        embed.add_field(
            name="Updated Balance",
            value=f"**Total:** {balance['total_balance']:.8f} {currency.upper()}\n"
                  f"**Available:** {balance['available_balance']:.8f} {currency.upper()}\n"
                  f"**Reserved:** {balance['reserved_balance']:.8f} {currency.upper()}",
            inline=True
        )
        
        if transaction_hash:
            embed.add_field(
                name="Transaction Hash",
                value=f"```{transaction_hash}```",
                inline=False
            )
        
        if from_address:
            embed.add_field(
                name="From Address",
                value=f"```{from_address}```",
                inline=False
            )
        
        embed.set_footer(text=f"Recorded by {interaction.user.display_name}")
        
        await interaction.edit_original_response(content="", embed=embed)
        
        # Log to lifecycle channel if configured
        try:
            lifecycle_channels = guild_config_db.get_lifecycle_channel_id(interaction.guild.id) if guild_config_db and interaction.guild else None
            if lifecycle_channels:
                log_embed = discord.Embed(
                    title="🏠 House Wallet Deposit",
                    description=f"New deposit recorded by {interaction.user.mention}",
                    color=0x27ae60
                )
                log_embed.add_field(
                    name="Details",
                    value=f"Amount: {amount:.8f} {currency.upper()}\nDeposit ID: {deposit_id}",
                    inline=False
                )
                
                channel = bot.get_channel(lifecycle_channels)
                if channel:
                    await channel.send(embed=log_embed)
        except Exception as log_error:
            logger.error(f"Failed to send lifecycle log: {log_error}")
        
    except Exception as e:
        logger.error(f"Error recording house deposit: {e}")
        await interaction.edit_original_response(content="❌ Error recording deposit.")

@bot.tree.command(name="house-deposit-history", description="View house wallet deposit history (Bot Managers only)")
@app_commands.describe(currency="Filter by currency (optional)")
async def house_deposit_history_command(interaction: discord.Interaction, currency: str = None):
    """View house wallet deposit history"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    if not is_bot_manager(interaction.user.id):
        await interaction.followup.send("❌ Only bot managers can view deposit history.")
        return
    
    try:
        if currency and currency.lower() not in ['btc', 'eth']:
            await interaction.followup.send("❌ Invalid currency. Use 'btc' or 'eth'.")
            return
        
        deposits = house_wallet_system.get_deposit_history(currency.lower() if currency else None, 20)
        
        embed = discord.Embed(
            title=f"💰 House Deposit History{f' - {currency.upper()}' if currency else ''}",
            description="Recent deposits to house wallet",
            color=0x3498db
        )
        
        if not deposits:
            embed.add_field(
                name="No Deposits",
                value="No deposits found matching the criteria.",
                inline=False
            )
        else:
            for i, deposit in enumerate(deposits[:10]):
                status_emoji = {
                    'pending': '🟡',
                    'confirmed': '✅',
                    'failed': '❌'
                }.get(deposit['status'], '⚪')
                
                embed.add_field(
                    name=f"{status_emoji} {deposit['currency'].upper()} Deposit",
                    value=f"**Amount:** {deposit['amount']:.8f}\n"
                          f"**Status:** {deposit['status'].title()}\n"
                          f"**Date:** <t:{int(datetime.fromisoformat(deposit['created_at']).timestamp())}:R>\n"
                          f"**ID:** `{deposit['deposit_id']}`",
                    inline=True
                )
        
        if len(deposits) > 10:
            embed.set_footer(text=f"Showing 10 of {len(deposits)} total deposits")
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Error in house deposit history command: {e}")
        await interaction.followup.send("❌ Error retrieving deposit history.")

@bot.tree.command(name="house-funding-summary", description="View comprehensive house wallet funding summary (Bot Managers only)")
async def house_funding_summary_command(interaction: discord.Interaction):
    """View comprehensive house funding summary"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    if not is_bot_manager(interaction.user.id):
        await interaction.followup.send("❌ Only bot managers can view funding summary.")
        return
    
    try:
        summary = house_wallet_system.get_house_funding_summary()
        
        embed = discord.Embed(
            title="🏠 House Wallet Funding Summary",
            description="Complete overview of house wallet funding and balances",
            color=0x2f3136
        )
        
        # Current Balances
        for currency, data in summary['balances'].items():
            embed.add_field(
                name=f"{currency.upper()} Balance",
                value=f"**Current:** {data['balance']:.8f}\n"
                      f"**Collected:** {data['collected']:.8f}",
                inline=True
            )
        
        # Deposit Addresses
        if summary['addresses']:
            address_text = ""
            for currency, address in summary['addresses'].items():
                address_text += f"**{currency.upper()}:** `{address[:20]}...`\n"
            
            embed.add_field(
                name="Deposit Addresses",
                value=address_text or "No addresses generated",
                inline=False
            )
        
        # Recent Activity
        if summary['recent_deposits']:
            activity_text = ""
            for currency, data in summary['recent_deposits'].items():
                activity_text += f"**{currency.upper()}:** {data['count']} deposits ({data['total']:.8f})\n"
            
            embed.add_field(
                name="Last 30 Days",
                value=activity_text,
                inline=True
            )
        
        embed.set_footer(text=f"Generated: {summary['summary_generated'][:19]}")
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Error in house funding summary command: {e}")
        await interaction.followup.send("❌ Error generating funding summary.")

# Discord Monetization Event Handlers
@bot.event
async def on_entitlement_create(entitlement: discord.Entitlement):
    """Handle when a user purchases a license through Discord"""
    try:
        logger.info(f"🔥 ENTITLEMENT EVENT RECEIVED: {entitlement.id} for user {entitlement.user_id}")
        logger.info(f"SKU ID: {entitlement.sku_id}, Expected: {monetization_system.license_sku_id}")
        
        # Process the entitlement directly without duplicate notifications
        await monetization_system.handle_entitlement_create(entitlement, bot)
        logger.info(f"✅ Successfully processed entitlement {entitlement.id}")
        
    except Exception as e:
        logger.error(f"❌ Error handling entitlement creation: {e}")
        import traceback
        logger.error(traceback.format_exc())

@bot.event
async def on_entitlement_update(entitlement: discord.Entitlement):
    """Handle entitlement updates"""
    try:
        logger.info(f"Entitlement updated: {entitlement.id}")
        # Handle any entitlement updates if needed
    except Exception as e:
        logger.error(f"Error handling entitlement update: {e}")

@bot.event
async def on_entitlement_delete(entitlement: discord.Entitlement):
    """Handle entitlement deletions"""
    try:
        logger.info(f"Entitlement deleted: {entitlement.id}")
        # Handle entitlement deletions if needed (e.g., revoke licenses)
    except Exception as e:
        logger.error(f"Error handling entitlement deletion: {e}")

# Bot Manager Commands for Monetization Management
@bot.tree.command(name="monetization_stats", description="View Discord monetization statistics")
async def monetization_stats_command(interaction: discord.Interaction):
    """View monetization statistics for bot managers"""
    try:
        if not is_bot_manager(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only bot managers can access this command.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        # Get purchase statistics
        failed_dms = monetization_system.get_failed_dms()
        
        embed = discord.Embed(
            title="📊 Discord Monetization Statistics",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="🔄 Failed DMs",
            value=f"{len(failed_dms)} purchases with failed DM delivery",
            inline=False
        )
        
        if failed_dms:
            failed_list = "\n".join([
                f"• User ID: `{purchase['user_id']}` - License: `{purchase['license_code']}`"
                for purchase in failed_dms[:5]  # Show first 5
            ])
            if len(failed_dms) > 5:
                failed_list += f"\n... and {len(failed_dms) - 5} more"
            
            embed.add_field(
                name="Failed DM Details",
                value=failed_list,
                inline=False
            )
        
        embed.set_footer(text="Use /retry_failed_dms to resend failed license DMs")
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in monetization_stats_command: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while fetching monetization statistics.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="retry_failed_dms", description="Retry sending failed license DMs")
async def retry_failed_dms_command(interaction: discord.Interaction):
    """Retry sending failed license DMs for bot managers"""
    try:
        if not is_bot_manager(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="Only bot managers can access this command.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        failed_dms = monetization_system.get_failed_dms()
        
        if not failed_dms:
            embed = discord.Embed(
                title="✅ No Failed DMs",
                description="There are no failed license DMs to retry.",
                color=discord.Color.green()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        retry_count = 0
        success_count = 0
        
        for purchase in failed_dms:
            try:
                await monetization_system.send_license_dm(
                    purchase['user_id'],
                    purchase['license_code'],
                    purchase['entitlement_id']
                )
                success_count += 1
            except Exception as e:
                logger.error(f"Failed to retry DM for user {purchase['user_id']}: {e}")
            retry_count += 1
        
        embed = discord.Embed(
            title="📨 DM Retry Complete",
            color=discord.Color.green() if success_count > 0 else discord.Color.red()
        )
        
        embed.add_field(
            name="Results",
            value=f"Attempted: {retry_count}\nSuccessful: {success_count}\nFailed: {retry_count - success_count}",
            inline=False
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in retry_failed_dms_command: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while retrying failed DMs.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="test_purchase_notification", description="Test the complete purchase notification system with revoke button")
async def test_purchase_notification_command(interaction: discord.Interaction):
    """Test the complete purchase notification system - Bot Manager only"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can test the purchase notification system.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    try:
        from utils.monetization import monetization_system, PurchaseNotificationView
        
        # Create a mock entitlement for testing
        class MockEntitlement:
            def __init__(self):
                self.id = f"test_entitlement_{int(time.time())}"
                # Use a different user ID for testing - NOT the bot manager
                # This simulates a real purchase from another user
                self.user_id = 1361945247331913850  # Bot manager ID for testing
                self.sku_id = "1383656093900734566"
                self.guild_id = interaction.guild.id if interaction.guild else None
        
        mock_entitlement = MockEntitlement()
        
        # Test the complete purchase notification flow
        await monetization_system.handle_entitlement_create(mock_entitlement, bot)
        
        # Send confirmation to the manager
        embed = discord.Embed(
            title="✅ Purchase Notification Test Complete",
            description="Successfully tested the complete purchase notification system.",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="Test Details",
            value=f"• **Entitlement ID:** `{mock_entitlement.id}`\n• **User ID:** `{mock_entitlement.user_id}`\n• **Guild ID:** `{mock_entitlement.guild_id}`",
            inline=False
        )
        
        embed.add_field(
            name="What Was Tested",
            value="• License code generation\n• Purchase record storage\n• DM delivery to purchaser\n• Lifecycle channel notification\n• Revoke button functionality",
            inline=False
        )
        
        embed.add_field(
            name="Next Steps",
            value="Check the lifecycle channel for the notification with revoke button. Test the revoke functionality if needed.",
            inline=False
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in test_purchase_notification_command: {e}")
        import traceback
        traceback.print_exc()
        
        embed = discord.Embed(
            title="❌ Test Failed",
            description="An error occurred while testing the purchase notification system.",
            color=discord.Color.red()
        )
        embed.add_field(name="Error", value=f"```{str(e)[:500]}```", inline=False)
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="wipe_all_purchases", description="[DANGER] Completely wipe all purchase data, transactions, and license codes")
async def wipe_all_purchases_command(interaction: discord.Interaction):
    """Completely wipe all purchase data, transactions, and license codes - Bot Manager only"""
    # Check permissions first
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="❌ Access Denied",
            description="Only bot managers can access this command.",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Defer the response early to avoid acknowledgment issues
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Get current data counts for confirmation display
        purchase_count = 0
        license_count = 0
        
        try:
            import os
            import psycopg2
            database_url = os.getenv('DATABASE_URL')
            
            if database_url:
                # Count purchase records from PostgreSQL
                try:
                    conn = psycopg2.connect(database_url)
                    cursor = conn.cursor()
                    
                    cursor.execute("SELECT COUNT(*) FROM purchase_records")
                    purchase_count = cursor.fetchone()[0]
                    
                    cursor.close()
                    conn.close()
                except Exception as e:
                    logger.error(f"Error counting purchase records: {e}")
                    purchase_count = 0
                
                # Count license codes from PostgreSQL 
                try:
                    conn = psycopg2.connect(database_url)
                    cursor = conn.cursor()
                    
                    cursor.execute("SELECT COUNT(*) FROM license_codes")
                    license_count = cursor.fetchone()[0]
                    
                    cursor.close()
                    conn.close()
                except Exception as e:
                    logger.error(f"Error counting license codes: {e}")
                    license_count = 0
            else:
                logger.error("DATABASE_URL not found")
                
        except Exception as e:
            logger.error(f"Error counting data before wipe: {e}")
            purchase_count = 0
            license_count = 0
        
        # Create confirmation embed
        confirm_embed = discord.Embed(
            title="⚠️ CRITICAL WARNING: Complete Data Wipe",
            description="You are about to **permanently delete ALL purchase data**. This action cannot be undone.",
            color=discord.Color.red()
        )
        
        confirm_embed.add_field(
            name="🗑️ Data to be deleted:",
            value=f"• **{purchase_count}** purchase records\n• **{license_count}** license codes\n• **All** transaction history\n• **All** user purchase data",
            inline=False
        )
        
        confirm_embed.add_field(
            name="💥 Consequences:",
            value="• All users will lose their licenses\n• All purchase history will be lost\n• Users will need to re-purchase\n• This cannot be reversed",
            inline=False
        )
        
        confirm_embed.set_footer(
            text=f"Requested by {interaction.user.display_name} • Think carefully before proceeding",
            icon_url=interaction.user.display_avatar.url
        )
        
        # Create confirmation view
        view = WipeAllPurchasesConfirmationView(purchase_count, license_count)
        
        await interaction.followup.send(embed=confirm_embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in wipe_all_purchases_command: {e}")
        try:
            await interaction.followup.send("An error occurred while preparing the wipe command.", ephemeral=True)
        except:
            logger.error(f"Failed to send error message for wipe command: {e}")

class WipeAllPurchasesConfirmationView(discord.ui.View):
    def __init__(self, purchase_count, license_count):
        super().__init__(timeout=None)  # Persistent view
        self.purchase_count = purchase_count
        self.license_count = license_count

    @discord.ui.button(label="🗑️ CONFIRM WIPE", style=discord.ButtonStyle.danger, custom_id="confirm_wipe_all_purchases")
    async def confirm_wipe_all(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Execute the complete purchase data wipe"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Perform the complete wipe
            wipe_results = {
                "purchase_records": False,
                "license_codes": False
            }
            
            try:
                import os
                import psycopg2
                database_url = os.getenv('DATABASE_URL')
                
                conn = psycopg2.connect(database_url)
                cursor = conn.cursor()
                
                # Wipe purchase records
                cursor.execute("DELETE FROM purchase_records")
                wipe_results["purchase_records"] = True
                logger.info("Wiped all purchase records")
                
                # Wipe all license codes
                cursor.execute("DELETE FROM license_codes")
                wipe_results["license_codes"] = True
                logger.info("Wiped all license codes")
                
                # Commit all changes
                conn.commit()
                cursor.close()
                conn.close()
                
                logger.info("Successfully completed full purchase data wipe")
                
            except Exception as e:
                logger.error(f"Error during purchase data wipe: {e}")
                if 'conn' in locals() and conn:
                    try:
                        conn.rollback()
                        conn.close()
                    except:
                        pass
            
            # Create results embed
            embed = discord.Embed(
                title="🧹 Purchase Data Wipe Complete",
                description="**ALL purchase data has been permanently deleted**",
                color=discord.Color.red()
            )
            
            embed.add_field(
                name="📊 Data Removed",
                value=f"• Purchase Records: `{self.purchase_count}` entries\n"
                      f"• License Codes: `{self.license_count}` entries\n"
                      f"• All transaction IDs and entitlement data",
                inline=False
            )
            
            # Show operation results
            results_text = ""
            for operation, success in wipe_results.items():
                status = "✅ Success" if success else "❌ Failed"
                results_text += f"• {operation.replace('_', ' ').title()}: {status}\n"
            
            embed.add_field(
                name="🔧 Operation Results",
                value=results_text,
                inline=False
            )
            
            embed.set_footer(
                text=f"Wipe executed by {interaction.user.display_name} • This action cannot be undone",
                icon_url=interaction.user.display_avatar.url
            )
            
            # Clear buttons and update view
            self.clear_items()
            await interaction.edit_original_response(embed=embed, view=self)
            
        except Exception as e:
            logger.error(f"Error in wipe confirmation: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("An error occurred while wiping purchase data.", ephemeral=True)
            else:
                await interaction.followup.send("An error occurred while wiping purchase data.", ephemeral=True)

    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.secondary, custom_id="cancel_wipe_all_purchases")
    async def cancel_wipe_all(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Cancel the purchase data wipe"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            embed = discord.Embed(
                title="❌ Wipe Cancelled",
                description="No purchase data was deleted. All data remains intact.",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="📊 Data Preserved",
                value=f"• Purchase Records: `{self.purchase_count}` entries\n"
                      f"• License Codes: `{self.license_count}` entries\n"
                      f"• All transaction data intact",
                inline=False
            )
            
            # Clear buttons and update view
            self.clear_items()
            await interaction.edit_original_response(embed=embed, view=self)
            
            logger.info(f"Purchase wipe cancelled by {interaction.user.display_name}")
            
        except Exception as e:
            logger.error(f"Error in cancel wipe: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("An error occurred while cancelling.", ephemeral=True)
                else:
                    await interaction.followup.send("An error occurred while cancelling.", ephemeral=True)
            except:
                logger.error(f"Failed to send cancel error message: {e}")

    async def on_timeout(self):
        """Handle view timeout"""
        self.clear_items()

# ==================== FAKE CURRENCY SLASH COMMANDS ====================
# Completely separate from real money gambling operations

@bot.tree.command(name="fake-wallet", description="View your fake currency wallet for practice gambling")
async def fake_wallet_command(interaction: discord.Interaction):
    """Display fake currency wallet with daily bonus and statistics"""
    await interaction.response.defer(ephemeral=True)
    
    try:
        wallet = fake_currency_system.get_fake_wallet(interaction.user.id, interaction.guild.id)
        view = FakeWalletView(interaction.user.id, interaction.guild.id)
        embed = view.create_wallet_embed(wallet)
        
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in fake-wallet command: {e}")
        error_embed = discord.Embed(
            title="❌ Wallet Error",
            description="An error occurred while accessing your fake currency wallet.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="fake-leaderboard", description="View fake currency leaderboard for this server")
@app_commands.describe(currency="Currency to display leaderboard for")
@app_commands.choices(currency=[
    app_commands.Choice(name="Fake Bitcoin", value="btc"),
    app_commands.Choice(name="Fake Ethereum", value="eth")
])
async def fake_leaderboard_command(interaction: discord.Interaction, currency: str = "btc"):
    """Display fake currency leaderboard"""
    await interaction.response.defer()
    
    try:
        view = FakeLeaderboardView(interaction.guild.id, currency)
        embed = await view.create_leaderboard_embed(interaction.client)
        
        await interaction.followup.send(embed=embed, view=view)
        
    except Exception as e:
        logger.error(f"Error in fake-leaderboard command: {e}")
        error_embed = discord.Embed(
            title="❌ Leaderboard Error",
            description="An error occurred while loading the fake currency leaderboard.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed)

@bot.tree.command(name="fake-transactions", description="View your fake currency transaction history")
async def fake_transactions_command(interaction: discord.Interaction):
    """Display fake currency transaction history"""
    await interaction.response.defer(ephemeral=True)
    
    try:
        transactions = fake_currency_system.get_fake_transaction_history(interaction.user.id, interaction.guild.id)
        
        embed = discord.Embed(
            title="📋 Fake Currency Transaction History",
            description="*Recent fake currency transactions for practice gambling*",
            color=0x3498db,
            timestamp=datetime.now(timezone.utc)
        )
        
        if not transactions:
            embed.add_field(
                name="📭 No Transactions",
                value="You haven't made any fake currency transactions yet.\nUse `/fake-wallet` to claim your daily bonus!",
                inline=False
            )
        else:
            transaction_text = ""
            for tx in transactions[:15]:  # Show last 15 transactions
                amount_str = f"+{tx['amount']:.6f}" if tx['amount'] >= 0 else f"{tx['amount']:.6f}"
                transaction_text += f"**{tx['transaction_type'].replace('_', ' ').title()}**\n"
                transaction_text += f"{'📈' if tx['amount'] >= 0 else '📉'} {amount_str} fake {tx['currency'].upper()}\n"
                if tx['description']:
                    transaction_text += f"*{tx['description']}*\n"
                transaction_text += f"<t:{int(datetime.fromisoformat(tx['created_at']).timestamp())}:R>\n\n"
            
            embed.add_field(
                name="💰 Recent Transactions",
                value=transaction_text[:1024] if transaction_text else "No transactions found",
                inline=False
            )
            
            # Get wallet summary
            wallet = fake_currency_system.get_fake_wallet(interaction.user.id, interaction.guild.id)
            embed.add_field(
                name="📊 Current Balance",
                value=f"🟡 **{wallet['fake_btc']:.6f} Fake BTC**\n🔵 **{wallet['fake_eth']:.4f} Fake ETH**",
                inline=True
            )
            embed.add_field(
                name="📈 Lifetime Stats",
                value=f"✅ **Earned:** {wallet['total_earned']:.6f}\n❌ **Lost:** {wallet['total_lost']:.6f}",
                inline=True
            )
        
        embed.set_footer(text="⚠️ This is fake currency for practice gambling only!")
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in fake-transactions command: {e}")
        error_embed = discord.Embed(
            title="❌ Transaction Error",
            description="An error occurred while loading your transaction history.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="fake-notifications", description="Configure fake currency notification preferences")
async def fake_notifications_command(interaction: discord.Interaction):
    """Manage fake currency notification preferences"""
    await interaction.response.defer(ephemeral=True)
    
    try:
        view = FakeNotificationPreferencesView(interaction.user.id, interaction.guild.id)
        embed = await view.create_preferences_embed()
        
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in fake-notifications command: {e}")
        error_embed = discord.Embed(
            title="❌ Notification Error",
            description="An error occurred while loading notification preferences.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="fake-stats", description="View fake currency statistics for this server")
async def fake_stats_command(interaction: discord.Interaction):
    """Display fake currency server statistics"""
    await interaction.response.defer()
    
    try:
        stats = fake_currency_system.get_fake_stats(interaction.guild.id)
        
        embed = discord.Embed(
            title="📊 Fake Currency Server Statistics",
            description=f"*Statistics for {interaction.guild.name}*",
            color=0xf39c12,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(
            name="👥 User Statistics",
            value=f"**Total Users:** {stats['total_users']}\n**Active Wallets:** {stats['total_users']}",
            inline=True
        )
        
        embed.add_field(
            name="💰 Currency Totals",
            value=f"🟡 **Total Fake BTC:** {stats['total_btc']:.6f}\n🔵 **Total Fake ETH:** {stats['total_eth']:.4f}",
            inline=True
        )
        
        embed.add_field(
            name="📈 Economic Activity",
            value=f"✅ **Total Earned:** {stats['total_earned']:.6f}\n❌ **Total Lost:** {stats['total_lost']:.6f}\n📊 **Net Activity:** {stats['total_earned'] - stats['total_lost']:+.6f}",
            inline=True
        )
        
        embed.set_footer(text="⚠️ All values are fake currency for practice gambling only!")
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Error in fake-stats command: {e}")
        error_embed = discord.Embed(
            title="❌ Statistics Error",
            description="An error occurred while loading server statistics.",
            color=0xff0000
        )
        await interaction.followup.send(embed=error_embed)

# Removed fake-casino command to make room for setup-bot-manager command
# Users can access fake casino through /fake-wallet command instead

# ==================== PERSISTENT VIEW HANDLERS ====================



# ================================================================================
# COINFLIP SYSTEM COMMANDS
# ================================================================================



@bot.tree.command(name="coinflip", description="Challenge another user to a coinflip with amount or full balance vs balance")
@app_commands.describe(
    user="User to challenge",
    amount="Amount to wager (leave 0 for balance vs balance mode)",
    mode="Real money or fake money gambling",
    currency="Cryptocurrency to use (real money mode only)"
)
@app_commands.choices(mode=[
    discord.app_commands.Choice(name="Real Money", value="real"),
    discord.app_commands.Choice(name="Fake Money", value="fake")
])
@app_commands.choices(currency=[
    discord.app_commands.Choice(name="Bitcoin (BTC)", value="btc"),
    discord.app_commands.Choice(name="Ethereum (ETH)", value="eth")
])
async def coinflip_command(interaction: discord.Interaction, user: discord.Member, amount: float = 0.0, mode: str = "fake", currency: str = "btc"):
    """Create a coinflip challenge with amount or balance vs balance mode"""
    # Check license status first for real money mode
    if mode == "real":
        is_licensed, license_embed, license_view = check_license_status(interaction)
        if not is_licensed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
            return
    
    await interaction.response.defer()
    
    if coinflip_system is None:
        await interaction.followup.send("❌ Coinflip system is not available.", ephemeral=True)
        return
    
    # Can't challenge yourself
    if user.id == interaction.user.id:
        await interaction.followup.send("❌ You cannot challenge yourself.", ephemeral=True)
        return
    
    # Can't challenge bots
    if user.bot:
        await interaction.followup.send("❌ You cannot challenge bots.", ephemeral=True)
        return
    
    # Determine if this is versus mode (balance vs balance) or regular mode
    # Treat amounts less than 0.001 as versus mode (including 0.0)
    is_versus_mode = amount < 0.001
    
    if is_versus_mode:
        # Balance vs Balance Mode - check both users' balances
        if mode == "real":
            # Check if both users are authorized for real money gambling
            if not casino_system.is_user_authorized(interaction.user.id):
                await interaction.followup.send("❌ You are not authorized for real money gambling. Contact a bot manager.", ephemeral=True)
                return
            
            if not casino_system.is_user_authorized(user.id):
                await interaction.followup.send(f"❌ {user.display_name} is not authorized for real money gambling.", ephemeral=True)
                return
            
            # Get both users' balances
            challenger_balance = casino_system.get_balance(interaction.user.id)
            challenged_balance = casino_system.get_balance(user.id)
            
            challenger_amount = challenger_balance.get(currency, 0)
            challenged_amount = challenged_balance.get(currency, 0)
            
            if challenger_amount <= 0:
                await interaction.followup.send(f"❌ You have no {currency.upper()} balance to wager.", ephemeral=True)
                return
            
            if challenged_amount <= 0:
                await interaction.followup.send(f"❌ {user.display_name} has no {currency.upper()} balance to wager.", ephemeral=True)
                return
            
        else:
            # Check fake currency balances
            challenger_balance = fake_currency_system.get_balance(interaction.user.id, interaction.guild.id)
            challenged_balance = fake_currency_system.get_balance(user.id, interaction.guild.id)
            
            if challenger_balance <= 0:
                await interaction.followup.send("❌ You have no CARTEL Dollars balance to wager.", ephemeral=True)
                return
            
            if challenged_balance <= 0:
                await interaction.followup.send(f"❌ {user.display_name} has no CARTEL Dollars balance to wager.", ephemeral=True)
                return
            
            currency = "fake"  # Use fake currency identifier
    
    else:
        # Regular Mode - check if challenger has enough balance for specified amount
        if amount <= 0:
            await interaction.followup.send("❌ Amount must be greater than 0 for regular coinflip.", ephemeral=True)
            return
        
        if mode == "real":
            # Check if user is authorized for real money gambling
            if not casino_system.is_user_authorized(interaction.user.id):
                await interaction.followup.send("❌ You are not authorized for real money gambling. Contact a bot manager.", ephemeral=True)
                return
            
            # Check challenger's balance
            balance = casino_system.get_balance(interaction.user.id)
            currency_balance = balance.get(currency, 0)
            if currency_balance < amount:
                await interaction.followup.send(
                    f"❌ Insufficient balance. You need {amount:.8f} {currency.upper()} but only have {currency_balance:.8f}.", 
                    ephemeral=True
                )
                return
        else:
            # Check fake currency balance
            balance = fake_currency_system.get_balance(interaction.user.id, interaction.guild.id)
            if balance < amount:
                await interaction.followup.send(
                    f"❌ Insufficient CARTEL Dollars. You need {amount:.2f} but only have {balance:.2f}.", 
                    ephemeral=True
                )
                return
            currency = "fake"
    
    # Create the challenge
    challenge_id = coinflip_system.create_challenge(
        interaction.user.id, 
        interaction.guild.id, 
        amount,  # Use actual amount (0 for versus mode)
        currency, 
        mode
    )
    
    if not challenge_id:
        await interaction.followup.send("❌ Failed to create coinflip challenge.", ephemeral=True)
        return
    
    # Create embed for the challenge
    if is_versus_mode:
        embed = discord.Embed(
            title="🪙 Balance vs Balance Coinflip Challenge",
            description=f"{interaction.user.display_name} challenges {user.display_name} to a coinflip where **winner takes all**!",
            color=discord.Color.gold()
        )
        
        if mode == "real":
            embed.add_field(
                name="💰 Wager Details",
                value=f"**Challenger Balance:** {challenger_amount:.8f} {currency.upper()}\n**Challenged Balance:** {challenged_amount:.8f} {currency.upper()}\n**Winner Takes:** All {currency.upper()} from loser",
                inline=False
            )
            embed.add_field(
                name="💱 Mode",
                value="Real Money 💎",
                inline=True
            )
            # Add Bitcoin/Ethereum logo based on currency
            if currency == "btc":
                embed.set_thumbnail(url="https://cryptologos.cc/logos/bitcoin-btc-logo.png")
            elif currency == "eth":
                embed.set_thumbnail(url="https://cryptologos.cc/logos/ethereum-eth-logo.png")
        else:
            embed.add_field(
                name="💰 Wager Details", 
                value=f"**Challenger Balance:** {challenger_balance:.2f} CARTEL Dollars\n**Challenged Balance:** {challenged_balance:.2f} CARTEL Dollars\n**Winner Takes:** All CARTEL Dollars from loser",
                inline=False
            )
            embed.add_field(
                name="💱 Mode",
                value="Practice Mode 🎭",
                inline=True
            )
        
        embed.set_footer(text=f"Challenge ID: {challenge_id} • Versus Mode: Winner Takes Everything!")
        
        # Create versus view
        view = CoinflipVersusView(challenge_id, user.id, coinflip_system, casino_system, fake_currency_system)
        
    else:
        embed = discord.Embed(
            title="🪙 Coinflip Challenge",
            description=f"{interaction.user.display_name} challenges {user.display_name} to a coinflip!",
            color=0xf39c12
        )
        
        if mode == "real":
            # Handle versus mode (amount = 0) properly for real money
            if amount == 0:
                wager_value = "All Balance (Winner Takes Everything)"
            else:
                wager_value = f"{amount:.8f} {currency.upper()}"
            
            embed.add_field(
                name="💰 Wager",
                value=wager_value,
                inline=True
            )
            embed.add_field(
                name="💱 Mode",
                value="Real Money 💎",
                inline=True
            )
            # Add Bitcoin/Ethereum logo based on currency
            if currency == "btc":
                embed.set_thumbnail(url="https://cryptologos.cc/logos/bitcoin-btc-logo.png")
            elif currency == "eth":
                embed.set_thumbnail(url="https://cryptologos.cc/logos/ethereum-eth-logo.png")
        else:
            # Handle versus mode (amount < 0.001) properly for fake currency
            logger.info(f"Regular mode fake currency: amount={amount}, type={type(amount)}")
            if amount < 0.001:
                wager_value = "All Balance (Winner Takes Everything)"
                logger.info(f"Set wager_value to: {wager_value}")
            else:
                wager_value = f"{amount:.2f} CARTEL Dollars"
                logger.info(f"Set wager_value to: {wager_value}")
            
            embed.add_field(
                name="💰 Wager",
                value=wager_value,
                inline=True
            )
            embed.add_field(
                name="💱 Mode",
                value="Practice Mode 🎭",
                inline=True
            )
        
        embed.set_footer(text=f"Challenge ID: {challenge_id} • {user.display_name} can accept or challenger can cancel")
        
        # Create regular challenge view
        view = CoinflipChallengeView(challenge_id, coinflip_system, casino_system, fake_currency_system)
    
    embed.add_field(
        name="⏰ Expires",
        value="<t:" + str(int(datetime.now().timestamp()) + 300) + ":R>",
        inline=True
    )
    
    await interaction.followup.send(f"{user.mention}", embed=embed, view=view)

@bot.tree.command(name="coinflip-stats", description="View your coinflip statistics")
@app_commands.describe(mode="Filter statistics by mode")
@app_commands.choices(mode=[
    app_commands.Choice(name="All Games", value="all"),
    app_commands.Choice(name="Real Money Only", value="real"),
    app_commands.Choice(name="Fake Currency Only", value="fake")
])
async def coinflip_stats_command(interaction: discord.Interaction, mode: str = "all"):
    """View coinflip statistics"""
    await interaction.response.defer(ephemeral=True)
    
    if coinflip_system is None:
        await interaction.followup.send("❌ Coinflip system is not available.", ephemeral=True)
        return
    
    # Create stats view
    view = CoinflipStatsView(interaction.user.id, coinflip_system)
    await view.update_stats(interaction, mode)

@bot.tree.command(name="crypto-info", description="Get current Bitcoin and Ethereum information with prices and balances")
async def crypto_info_command(interaction: discord.Interaction):
    """Display comprehensive cryptocurrency information including prices and user balances"""
    await interaction.response.defer(ephemeral=True)
    
    import aiohttp
    import json
    from datetime import datetime, timezone
    
    try:
        # Fetch real-time cryptocurrency data from CoinGecko API
        async with aiohttp.ClientSession() as session:
            # Get Bitcoin data
            async with session.get('https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_24hr_change=true&include_market_cap=true&include_24hr_vol=true') as btc_response:
                btc_data = await btc_response.json()
            
            # Get Ethereum data
            async with session.get('https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd&include_24hr_change=true&include_market_cap=true&include_24hr_vol=true') as eth_response:
                eth_data = await eth_response.json()
        
        # Get user's real cryptocurrency balances
        real_btc_balance = 0.0
        real_eth_balance = 0.0
        if casino_system:
            user_balance = casino_system.get_balance(interaction.user.id)
            real_btc_balance = user_balance.get('btc', 0.0)
            real_eth_balance = user_balance.get('eth', 0.0)
        
        # Get user's fake currency balance with breakdown
        fake_btc_balance = 0.0
        fake_eth_balance = 0.0
        fake_total_balance = 0.0
        if fake_currency_system:
            fake_wallet = fake_currency_system.get_fake_wallet(interaction.user.id, interaction.guild.id)
            fake_btc_balance = fake_wallet.get('fake_btc', 0.0)
            fake_eth_balance = fake_wallet.get('fake_eth', 0.0)
            fake_total_balance = fake_btc_balance + fake_eth_balance
        
        # Create comprehensive embed
        embed = discord.Embed(
            title="📊 Cryptocurrency Market Information",
            description="Live market data and your portfolio overview",
            color=0xf7931a,  # Bitcoin orange
            timestamp=datetime.now(timezone.utc)
        )
        
        # Bitcoin information
        btc_info = btc_data.get('bitcoin', {})
        btc_price = btc_info.get('usd', 0)
        btc_change = btc_info.get('usd_24h_change', 0)
        btc_market_cap = btc_info.get('usd_market_cap', 0)
        btc_volume = btc_info.get('usd_24h_vol', 0)
        
        change_emoji = "📈" if btc_change >= 0 else "📉"
        change_color = "+" if btc_change >= 0 else ""
        
        embed.add_field(
            name="₿ Bitcoin (BTC)",
            value=f"**Price:** ${btc_price:,.2f}\n"
                  f"**24h Change:** {change_emoji} {change_color}{btc_change:.2f}%\n"
                  f"**Market Cap:** ${btc_market_cap:,.0f}\n"
                  f"**24h Volume:** ${btc_volume:,.0f}",
            inline=True
        )
        
        # Ethereum information
        eth_info = eth_data.get('ethereum', {})
        eth_price = eth_info.get('usd', 0)
        eth_change = eth_info.get('usd_24h_change', 0)
        eth_market_cap = eth_info.get('usd_market_cap', 0)
        eth_volume = eth_info.get('usd_24h_vol', 0)
        
        change_emoji = "📈" if eth_change >= 0 else "📉"
        change_color = "+" if eth_change >= 0 else ""
        
        embed.add_field(
            name="Ξ Ethereum (ETH)",
            value=f"**Price:** ${eth_price:,.2f}\n"
                  f"**24h Change:** {change_emoji} {change_color}{eth_change:.2f}%\n"
                  f"**Market Cap:** ${eth_market_cap:,.0f}\n"
                  f"**24h Volume:** ${eth_volume:,.0f}",
            inline=True
        )
        
        # User's portfolio value
        btc_usd_value = real_btc_balance * btc_price
        eth_usd_value = real_eth_balance * eth_price
        total_portfolio_value = btc_usd_value + eth_usd_value
        
        embed.add_field(
            name="💼 Your Portfolio",
            value=f"**Real BTC:** {real_btc_balance:.8f}\n"
                  f"**Real ETH:** {real_eth_balance:.8f}\n"
                  f"**Portfolio Value:** ${total_portfolio_value:.2f}\n"
                  f"**CARTEL Dollars:** {fake_total_balance:.8f}\n"
                  f"└ Fake BTC: {fake_btc_balance:.8f}\n"
                  f"└ Fake ETH: {fake_eth_balance:.8f}",
            inline=True
        )
        
        # Recent transactions summary
        transaction_info = "No recent transactions"
        if casino_system:
            try:
                # Get recent transactions using proper method
                recent_transactions = casino_system.get_transaction_history(interaction.user.id, limit=3)
                
                if recent_transactions:
                    transaction_lines = []
                    for tx in recent_transactions:
                        tx_type = tx['type']
                        amount = tx['amount']
                        currency = tx['currency']
                        created_at = tx['created_at']
                        # Format amount
                        amount_str = f"{amount:.8f}" if currency.lower() in ['btc', 'eth'] else f"{amount:.2f}"
                        transaction_lines.append(f"• {tx_type} {amount_str} {currency.upper()}")
                    
                    transaction_info = "\n".join(transaction_lines)
            except Exception as e:
                logger.error(f"Error fetching transactions: {e}")
                transaction_info = "Error loading transactions"
        
        embed.add_field(
            name="📝 Recent Transactions",
            value=transaction_info,
            inline=False
        )
        
        # Market insights
        if btc_change > 5:
            market_sentiment = "🚀 Bitcoin is surging!"
        elif btc_change < -5:
            market_sentiment = "⚠️ Bitcoin is declining"
        elif eth_change > 5:
            market_sentiment = "🌟 Ethereum is rising!"
        elif eth_change < -5:
            market_sentiment = "⚠️ Ethereum is falling"
        else:
            market_sentiment = "📊 Markets are stable"
        
        embed.add_field(
            name="📈 Market Sentiment",
            value=market_sentiment,
            inline=False
        )
        
        embed.set_footer(text="Data from CoinGecko API • Prices update in real-time")
        embed.set_thumbnail(url="https://cryptologos.cc/logos/bitcoin-btc-logo.png")
        
        # Create view with separate Bitcoin and Ethereum transaction buttons
        view = CryptoInfoView(interaction.user.id)
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in crypto_info_command: {e}")
        
        # Fallback with database balances only
        embed = discord.Embed(
            title="💳 Your Cryptocurrency Balances",
            description="Current balances from database",
            color=0xf7931a
        )
        
        # Get balances from database
        real_btc_balance = 0.0
        real_eth_balance = 0.0
        if casino_system:
            user_balance = casino_system.get_balance(interaction.user.id)
            real_btc_balance = user_balance.get('btc', 0.0)
            real_eth_balance = user_balance.get('eth', 0.0)
        
        fake_balance = 0.0
        if fake_currency_system:
            fake_balance = fake_currency_system.get_balance(interaction.user.id, interaction.guild.id)
        
        embed.add_field(
            name="💰 Real Cryptocurrency",
            value=f"**Bitcoin:** {real_btc_balance:.8f} BTC\n**Ethereum:** {real_eth_balance:.8f} ETH",
            inline=True
        )
        
        embed.add_field(
            name="🎮 Practice Mode",
            value=f"**CARTEL Dollar{'s' if fake_balance != 1 else ''}:** {fake_balance:.2f}",
            inline=True
        )
        
        embed.add_field(
            name="⚠️ Note",
            value="Live market data temporarily unavailable",
            inline=False
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="crypto-search", description="Search for cryptocurrency transactions by hash or user")
@app_commands.describe(
    search_type="Type of search to perform",
    search_value="Transaction hash, user ID, or username to search for"
)
@app_commands.choices(search_type=[
    discord.app_commands.Choice(name="Transaction Hash", value="hash"),
    discord.app_commands.Choice(name="User ID", value="user_id"),
    discord.app_commands.Choice(name="Username", value="username")
])
async def crypto_search_command(interaction: discord.Interaction, search_type: str, search_value: str):
    """Search for cryptocurrency transactions with detailed information"""
    # Check license status first
    is_licensed, license_embed, license_view = check_license_status(interaction)
    if not is_licensed:
        await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    if not casino_system:
        embed = discord.Embed(
            title="❌ System Unavailable",
            description="The cryptocurrency system is currently unavailable.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    try:
        transactions = []
        
        if search_type == "hash":
            # Search by transaction hash across casino system
            try:
                conn = casino_system.get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT user_id, transaction_type, amount, currency, timestamp, description, tx_hash
                    FROM casino_transactions 
                    WHERE tx_hash = ? OR description LIKE ?
                    ORDER BY timestamp DESC
                """, (search_value, f"%{search_value}%"))
                
                results = cursor.fetchall()
                cursor.close()
                conn.close()
                
                for row in results:
                    transactions.append({
                        'user_id': row[0],
                        'type': row[1],
                        'amount': row[2],
                        'currency': row[3],
                        'created_at': row[4],
                        'description': row[5],
                        'tx_hash': row[6],
                        'status': 'confirmed'
                    })
            except Exception as e:
                logger.error(f"Error searching transactions by hash: {e}")
                
        elif search_type == "user_id":
            # Search by user ID
            try:
                user_id = int(search_value)
                conn = casino_system.get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT user_id, transaction_type, amount, currency, timestamp, description, tx_hash
                    FROM casino_transactions 
                    WHERE user_id = ?
                    ORDER BY timestamp DESC
                    LIMIT 50
                """, (user_id,))
                
                results = cursor.fetchall()
                cursor.close()
                conn.close()
                
                for row in results:
                    transactions.append({
                        'user_id': row[0],
                        'type': row[1],
                        'amount': row[2],
                        'currency': row[3],
                        'created_at': row[4],
                        'description': row[5],
                        'tx_hash': row[6],
                        'status': 'confirmed'
                    })
            except ValueError:
                embed = discord.Embed(
                    title="❌ Invalid User ID",
                    description="Please provide a valid numeric user ID.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
                
        elif search_type == "username":
            # Search by username - find user first
            target_user = None
            for member in interaction.guild.members:
                if member.display_name.lower() == search_value.lower() or member.name.lower() == search_value.lower():
                    target_user = member
                    break
            
            if not target_user:
                embed = discord.Embed(
                    title="❌ User Not Found",
                    description=f"No user found with username '{search_value}' in this server.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            try:
                conn = casino_system.get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT user_id, transaction_type, amount, currency, timestamp, description, tx_hash
                    FROM casino_transactions 
                    WHERE user_id = ?
                    ORDER BY timestamp DESC
                    LIMIT 50
                """, (target_user.id,))
                
                results = cursor.fetchall()
                cursor.close()
                conn.close()
                
                for row in results:
                    transactions.append({
                        'user_id': row[0],
                        'type': row[1],
                        'amount': row[2],
                        'currency': row[3],
                        'created_at': row[4],
                        'description': row[5],
                        'tx_hash': row[6],
                        'status': 'confirmed'
                    })
            except Exception as e:
                logger.error(f"Error searching transactions by username: {e}")
        
        if not transactions:
            embed = discord.Embed(
                title="🔍 No Transactions Found",
                description=f"No cryptocurrency transactions found for {search_type}: `{search_value}`",
                color=0xffa500
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Create detailed transaction report
        embed = discord.Embed(
            title="💰 Cryptocurrency Transaction Search Results",
            description=f"Found {len(transactions)} transaction(s) for {search_type}: `{search_value}`",
            color=0x00ff00
        )
        
        # Show up to 10 most recent transactions
        for i, tx in enumerate(transactions[:10]):
            user_info = f"<@{tx['user_id']}> (ID: {tx['user_id']})"
            
            # Format transaction details
            tx_details = []
            tx_details.append(f"**Type:** {tx.get('type', 'Unknown').title()}")
            
            # Format amount with proper currency display
            amount = tx.get('amount', 0)
            currency = tx.get('currency', 'unknown').upper()
            if currency in ['BTC', 'ETH']:
                tx_details.append(f"**Amount:** {amount:.8f} {currency}")
            else:
                tx_details.append(f"**Amount:** {amount:.2f} {currency}")
            
            tx_details.append(f"**Status:** {tx.get('status', 'Unknown').title()}")
            
            if tx.get('tx_hash'):
                tx_details.append(f"**Hash:** `{tx['tx_hash']}`")
            
            if tx.get('created_at'):
                try:
                    timestamp = int(tx['created_at'])
                    tx_details.append(f"**Date:** <t:{timestamp}:F>")
                except:
                    tx_details.append(f"**Date:** {tx['created_at']}")
            
            if tx.get('description'):
                tx_details.append(f"**Details:** {tx['description']}")
            
            embed.add_field(
                name=f"🔗 Transaction #{i+1} - {user_info}",
                value="\n".join(tx_details),
                inline=False
            )
        
        if len(transactions) > 10:
            embed.set_footer(text=f"Showing 10 of {len(transactions)} transactions found")
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in crypto search command: {e}")
        embed = discord.Embed(
            title="❌ Search Error",
            description="An error occurred while searching for transactions.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

# ==================== NITRO GAMBLING COMMANDS ====================

@bot.tree.command(name="nitro-gambling", description="Access Discord Nitro gambling system for coinflip and number guessing games")
async def slash_nitro_gambling(interaction: discord.Interaction):
    """Main Nitro gambling interface"""
    # Check license enforcement first
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    # Defer interaction only if not already responded
    if not interaction.response.is_done():
        await interaction.response.defer(ephemeral=True)
    
    # Check if there are any gifts in stock
    gift_count = nitro_gambling_system.get_gift_count()
    stats = nitro_gambling_system.get_gambling_stats()
    
    embed = discord.Embed(
        title="🎁 Discord Nitro Gambling System",
        description="Challenge yourself with coinflip or number guessing games to win Discord Nitro gifts!",
        color=0x5865f2
    )
    
    embed.add_field(
        name="📊 Current Stock",
        value=f"**Available Gifts:** {gift_count}\n**Total Games Played:** {stats.get('total_games', 0)}\n**Gifts Won:** {stats.get('total_gifts_won', 0)}",
        inline=True
    )
    
    embed.add_field(
        name="🎲 Game Options",
        value="• **Coinflip Challenge** - 50/50 chance\n• **Number Guess** - Pick the right number",
        inline=True
    )
    
    embed.add_field(
        name="💰 Requirements",
        value="• Must have sufficient cryptocurrency balance\n• Costs vary by server settings\n• Winners receive real Discord Nitro gifts!",
        inline=False
    )
    
    if gift_count == 0:
        embed.add_field(
            name="⚠️ No Stock Available",
            value="Bot managers need to add Nitro gift links before gambling can begin.",
            inline=False
        )
        embed.color = 0xff6b6b
    
    view = NitroGamblingView(nitro_gambling_system, casino_system, fake_currency_system)
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

@bot.tree.command(name="nitro-settings", description="Configure Nitro gambling settings for your server (Bot Manager Only)")
async def slash_nitro_settings(interaction: discord.Interaction):
    """Configure Nitro gambling settings"""
    # Check license enforcement first
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="🔒 Access Denied",
            description="Only bot managers can configure Nitro gambling settings.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Defer interaction only if not already responded
    if not interaction.response.is_done():
        await interaction.response.defer(ephemeral=True)
    
    settings = nitro_gambling_system.get_guild_settings(interaction.guild_id)
    
    embed = discord.Embed(
        title="⚙️ Nitro Gambling Settings",
        description=f"Configure gambling settings for **{interaction.guild.name}**",
        color=0x5865f2
    )
    
    embed.add_field(
        name="💰 Current Bet Costs",
        value=f"**Coinflip:** {settings['coinflip_cost']} {settings['currency']}\n**Number Guess:** {settings['number_guess_cost']} {settings['currency']}",
        inline=True
    )
    
    embed.add_field(
        name="🎯 Number Range",
        value=f"**Min:** {settings['number_range_min']}\n**Max:** {settings['number_range_max']}",
        inline=True
    )
    
    embed.add_field(
        name="⚡ Punishment Settings",
        value=f"**Type:** {settings['punishment_type']}\n**Duration:** {settings['punishment_duration']} minutes" if settings['punishment_duration'] else "Permanent",
        inline=False
    )
    
    view = NitroSettingsView(nitro_gambling_system)
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

@bot.tree.command(name="add-nitro-gift", description="Add encrypted Nitro gift links to the gambling pool (Bot Manager Only)")
@app_commands.describe(gift_link="The Discord Nitro gift link to add")
async def slash_add_nitro_gift(interaction: discord.Interaction, gift_link: str):
    """Add a Nitro gift link to the encrypted database"""
    # Check license enforcement first
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    # Check if user is a bot manager
    if not is_bot_manager(interaction.user.id):
        embed = discord.Embed(
            title="🔒 Access Denied",
            description="Only bot managers can add Nitro gift links.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Defer interaction only if not already responded
    if not interaction.response.is_done():
        await interaction.response.defer(ephemeral=True)
    
    # Validate gift link format
    if not gift_link.startswith(("https://discord.gift/", "https://discord.com/gifts/")):
        embed = discord.Embed(
            title="❌ Invalid Gift Link",
            description="Please provide a valid Discord Nitro gift link starting with `https://discord.gift/` or `https://discord.com/gifts/`",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    # Add gift to encrypted database
    success = nitro_gambling_system.add_nitro_gift(gift_link, interaction.user.id)
    
    if success:
        gift_count = nitro_gambling_system.get_gift_count()
        embed = discord.Embed(
            title="✅ Nitro Gift Added",
            description="Discord Nitro gift link has been securely encrypted and added to the gambling pool.",
            color=0x00ff00
        )
        embed.add_field(
            name="📊 Current Stock",
            value=f"**Total Available Gifts:** {gift_count}",
            inline=False
        )
        embed.add_field(
            name="🔒 Security Note",
            value="Gift links are encrypted and can only be accessed when won in gambling games.",
            inline=False
        )
    else:
        embed = discord.Embed(
            title="❌ Failed to Add Gift",
            description="An error occurred while adding the Nitro gift link. Please try again.",
            color=0xff0000
        )
    
    await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="nitro-stats", description="View Nitro gambling statistics")
async def slash_nitro_stats(interaction: discord.Interaction):
    """View Nitro gambling statistics"""
    # Check license enforcement first
    licensed, license_embed, license_view = check_license_status(interaction)
    if not licensed:
        if license_view and license_embed:
            await interaction.response.send_message(embed=license_embed, view=license_view, ephemeral=True)
        elif license_embed:
            await interaction.response.send_message(embed=license_embed, ephemeral=True)
        return
    
    # Defer interaction only if not already responded
    if not interaction.response.is_done():
        await interaction.response.defer(ephemeral=True)
    
    stats = nitro_gambling_system.get_gambling_stats()
    guild_stats = nitro_gambling_system.get_gambling_stats(interaction.guild_id)
    gift_count = nitro_gambling_system.get_gift_count()
    daily_stats = nitro_gambling_system.get_daily_stats(interaction.user.id, interaction.guild_id)
    
    embed = discord.Embed(
        title="📊 Nitro Gambling Statistics",
        description="Global and server-specific Nitro gambling statistics",
        color=0x5865f2
    )
    
    embed.add_field(
        name="🌍 Global Statistics",
        value=f"**Total Games:** {stats.get('total_games', 0)}\n**Gifts Won:** {stats.get('total_gifts_won', 0)}\n**Available Stock:** {gift_count}",
        inline=True
    )
    
    embed.add_field(
        name=f"🏠 {interaction.guild.name}",
        value=f"**Server Games:** {guild_stats.get('total_games', 0)}\n**Server Wins:** {guild_stats.get('total_gifts_won', 0)}\n**Win Rate:** {(guild_stats.get('total_gifts_won', 0) / max(guild_stats.get('total_games', 1), 1) * 100):.1f}%",
        inline=True
    )
    
    # Add daily limit information
    embed.add_field(
        name="📅 Daily Limits (Per User)",
        value=f"**Your Coinflip Attempts:** {daily_stats.get('coinflip_attempts', 0)}/1\n**Your Number Guess Attempts:** {daily_stats.get('number_guess_attempts', 0)}/1\n**Reset Time:** {daily_stats.get('reset_time', 'Unknown')}",
        inline=False
    )
    
    # Add minimum bet requirements information
    embed.add_field(
        name="💰 Minimum Bet Requirements",
        value="**Coinflip:** 0.001 BTC or 0.01 ETH\n**Number Guess:** 0.001 BTC or 0.01 ETH\n**Range:** 1-10 (Number Guessing)",
        inline=False
    )
    
    if stats.get('total_games', 0) > 0:
        global_win_rate = (stats.get('total_gifts_won', 0) / stats.get('total_games', 1)) * 100
        embed.add_field(
            name="🎯 Performance Metrics",
            value=f"**Global Win Rate:** {global_win_rate:.1f}%\n**Most Popular Game:** Coinflip\n**Average Games per Server:** {stats.get('total_games', 0) // max(len(bot.guilds), 1)}",
            inline=False
        )
    
    await interaction.followup.send(embed=embed, ephemeral=True)

# ==================== GIFT DROP SYSTEM COMMANDS ====================

@bot.tree.command(name="set-drop-channel", description="[Bot Manager] Set automated gift drop channel")
async def slash_set_drop_channel(interaction: discord.Interaction, channel: discord.TextChannel, interval_minutes: int = 30):
    """Set drop channel configuration for automated gift drops"""
    # Check bot manager permissions
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("❌ This command is restricted to bot managers only.", ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Check if configuration already exists
        existing_config = gift_drop_system.get_drop_config(interaction.guild_id)
        is_update = existing_config is not None
        
        success = gift_drop_system.set_drop_channel(interaction.guild_id, channel.id, interval_minutes)
        
        if success:
            title = "✅ Drop Interval Updated" if is_update else "✅ Drop Channel Configured"
            description = f"Automated gift drop interval updated to {interval_minutes} minutes in {channel.mention}" if is_update else f"Automated gift drops enabled in {channel.mention}"
            
            embed = discord.Embed(
                title=title,
                description=description,
                color=0x00ff00,
                timestamp=discord.utils.utcnow()
            )
            
            if is_update and existing_config:
                embed.add_field(
                    name="🔄 Changes Made",
                    value=f"**Previous Interval:** {existing_config['interval_minutes']} minutes\n**New Interval:** {interval_minutes} minutes",
                    inline=False
                )
            
            embed.add_field(
                name="⏰ Interval",
                value=f"{interval_minutes} minutes",
                inline=True
            )
            
            embed.add_field(
                name="💰 Amount Range",
                value="0.01 - 0.05 CARTEL Dollars",
                inline=True
            )
            
            embed.add_field(
                name="🎯 Rules",
                value="• First person to claim gets the reward\n• One claim per drop\n• Expires in 10 minutes",
                inline=False
            )
            
            embed.set_footer(text="Gift Drop System • Bot Manager Configuration")
            
            # Send debug log
            if is_update and existing_config:
                await gift_drop_system.send_debug_log(interaction.guild_id, f"Drop interval updated: {existing_config['interval_minutes']} → {interval_minutes} minutes in {channel.mention}")
            else:
                await gift_drop_system.send_debug_log(interaction.guild_id, f"Drop channel configured: {channel.mention} with {interval_minutes} minute intervals")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.followup.send("❌ Failed to configure drop channel. Please try again.", ephemeral=True)
            
    except Exception as e:
        logger.error(f"Error setting drop channel: {e}")
        await interaction.followup.send("❌ An error occurred while configuring the drop channel.", ephemeral=True)

@bot.tree.command(name="toggle-drops", description="[Bot Manager] Enable or disable gift drops")
async def slash_toggle_drops(interaction: discord.Interaction, enabled: bool):
    """Toggle gift drops on/off for the server"""
    # Check bot manager permissions
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("❌ This command is restricted to bot managers only.", ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        success = gift_drop_system.toggle_drops(interaction.guild_id, enabled)
        
        if success:
            status = "enabled" if enabled else "disabled"
            color = 0x00ff00 if enabled else 0xff0000
            emoji = "✅" if enabled else "❌"
            
            embed = discord.Embed(
                title=f"{emoji} Gift Drops {status.title()}",
                description=f"Automated gift drops have been {status} for this server",
                color=color,
                timestamp=discord.utils.utcnow()
            )
            
            config = gift_drop_system.get_drop_config(interaction.guild_id)
            if config and enabled:
                channel = interaction.guild.get_channel(config['channel_id'])
                if channel:
                    embed.add_field(
                        name="📍 Drop Channel",
                        value=channel.mention,
                        inline=True
                    )
                    embed.add_field(
                        name="⏰ Interval",
                        value=f"{config['interval_minutes']} minutes",
                        inline=True
                    )
            
            embed.set_footer(text="Gift Drop System • Bot Manager Configuration")
            
            # Send debug log
            await gift_drop_system.send_debug_log(interaction.guild_id, f"Gift drops {status} by bot manager")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.followup.send("❌ Failed to toggle gift drops. Please configure a drop channel first.", ephemeral=True)
            
    except Exception as e:
        logger.error(f"Error toggling drops: {e}")
        await interaction.followup.send("❌ An error occurred while toggling gift drops.", ephemeral=True)

@bot.tree.command(name="drop-stats", description="View gift drop statistics")
async def slash_drop_stats(interaction: discord.Interaction):
    """View gift drop statistics for the server"""
    await interaction.response.defer(ephemeral=True)
    
    try:
        stats = gift_drop_system.get_drop_stats(interaction.guild_id)
        config = gift_drop_system.get_drop_config(interaction.guild_id)
        
        embed = discord.Embed(
            title="📊 Gift Drop Statistics",
            description=f"Statistics for {interaction.guild.name}",
            color=0x3498db,
            timestamp=discord.utils.utcnow()
        )
        
        embed.add_field(
            name="📈 Drop Statistics",
            value=f"**Total Drops:** {stats.get('total_drops', 0)}\n**Claimed Drops:** {stats.get('claimed_drops', 0)}\n**Unclaimed:** {stats.get('unclaimed_drops', 0)}",
            inline=True
        )
        
        embed.add_field(
            name="💰 Currency Statistics",
            value=f"**Total Amount:** {stats.get('total_amount', 0):.4f}\n**Claimed Amount:** {stats.get('claimed_amount', 0):.4f}\n**Claim Rate:** {stats.get('claim_rate', 0):.1f}%",
            inline=True
        )
        
        if config:
            channel = interaction.guild.get_channel(config['channel_id'])
            status = "🟢 Enabled" if config['enabled'] else "🔴 Disabled"
            
            embed.add_field(
                name="⚙️ Configuration",
                value=f"**Status:** {status}\n**Channel:** {channel.mention if channel else 'Not found'}\n**Interval:** {config['interval_minutes']} minutes",
                inline=False
            )
        else:
            embed.add_field(
                name="⚙️ Configuration",
                value="**Status:** Not configured\nUse `/set-drop-channel` to enable drops",
                inline=False
            )
        
        embed.set_footer(text="Gift Drop System • Server Statistics")
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error getting drop stats: {e}")
        await interaction.followup.send("❌ An error occurred while retrieving drop statistics.", ephemeral=True)

@bot.tree.command(name="manual-drop", description="[Bot Manager] Create a manual gift drop")
async def slash_manual_drop(interaction: discord.Interaction):
    """Manually create a gift drop in the configured channel"""
    # Check bot manager permissions
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("❌ This command is restricted to bot managers only.", ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        success = await gift_drop_system.create_drop(interaction.guild_id)
        
        if success:
            embed = discord.Embed(
                title="✅ Manual Drop Created",
                description="A gift drop has been manually created in the configured channel",
                color=0x00ff00,
                timestamp=discord.utils.utcnow()
            )
            embed.set_footer(text="Gift Drop System • Manual Drop")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.followup.send("❌ Failed to create manual drop. Please ensure drops are configured and enabled.", ephemeral=True)
            
    except Exception as e:
        logger.error(f"Error creating manual drop: {e}")
        await interaction.followup.send("❌ An error occurred while creating the manual drop.", ephemeral=True)

# Feature Management Commands
@bot.tree.command(name="feature-management", description="[Bot Manager] Manage bot feature categories")
async def feature_management(interaction: discord.Interaction):
    """Main feature management interface for bot managers"""
    if not is_bot_manager(interaction.user.id):
        await interaction.response.send_message("❌ This command is restricted to bot managers only.", ephemeral=True)
        return
        
    if not feature_manager:
        await interaction.response.send_message(
            "❌ Feature management system not initialized", 
            ephemeral=True
        )
        return
    
    guild_id = str(interaction.guild_id)
    guild_name = interaction.guild.name
    
    embed = feature_manager.create_features_embed(guild_id, guild_name)
    view = FeatureManagementView(feature_manager, guild_id, guild_name)
    
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

# Removed toggle-feature command to stay under Discord's 100 command limit
# Users can use /feature-management instead for full feature control

# ==================== MINECRAFT REALM CODES COMMANDS ====================
# (Command already exists at line 2937)

# ==================== LUNAR CLIENT COMMANDS (REMOVED) ====================
# @bot.tree.command(name="lunar-client", description="[Admin] Manage Lunar Client updates monitoring")
# @app_commands.describe(
#     action="Action to perform",
#     channel="Channel to configure (for set-channel action)"
# )
# @app_commands.choices(action=[
#     app_commands.Choice(name="Set Channel", value="set-channel"),
#     app_commands.Choice(name="Settings", value="settings"),
#     app_commands.Choice(name="Test Updates", value="test"),
#     app_commands.Choice(name="Status", value="status")
# ])
# async def lunar_client(interaction: discord.Interaction, action: str, channel: discord.TextChannel = None):
#     """Unified Lunar Client monitoring command"""
#     
    # Check permissions for admin actions
#     if action in ["set-channel", "settings", "test"] and not interaction.user.guild_permissions.administrator:
#         await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
#         return
#     
#     if not lunar_client_monitor:
#         await interaction.response.send_message("❌ Lunar Client monitor not initialized.", ephemeral=True)
#         return
#     
#     await interaction.response.defer(ephemeral=True)
#     
#     try:
#         if action == "set-channel":
#             if not channel:
#                 embed = discord.Embed(
#                     title="❌ Missing Channel",
#                     description="Please specify a channel for Lunar Client updates.",
#                     color=discord.Color.red()
#                 )
#                 await interaction.followup.send(embed=embed, ephemeral=True)
#                 return
#             
#             success = lunar_client_monitor.set_updates_channel(interaction.guild_id, channel.id)
#             
#             if success:
#                 embed = discord.Embed(
#                     title="🌙 Lunar Client Updates Configured",
#                     description=f"Lunar Client updates will now be sent to {channel.mention}",
#                     color=discord.Color.from_rgb(139, 69, 255),
#                     timestamp=discord.utils.utcnow()
#                 )
#                 
#                 embed.add_field(
#                     name="📋 What You'll Receive",
#                     value="• 🛒 Shop updates and new items\n• 🔥 Version releases and changelogs\n• 📢 Official announcements\n• 📰 News and community updates",
#                     inline=False
#                 )
#                 
#                 embed.set_thumbnail(url="https://lunarclient.com/favicon.ico")
#                 embed.set_footer(text="Use '/lunar-client settings' to customize update types")
#                 
#                 await interaction.followup.send(embed=embed, ephemeral=True)
#                 
                # Send test notification to the channel
#                 test_embed = discord.Embed(
#                     title="🌙 Lunar Client Updates Active",
#                     description="This channel will now receive Lunar Client updates including shop changes, version releases, and announcements.",
#                     color=discord.Color.from_rgb(139, 69, 255),
#                     timestamp=discord.utils.utcnow()
#                 )
#                 test_embed.set_thumbnail(url="https://lunarclient.com/favicon.ico")
#                 test_embed.set_footer(text="Lunar Client Monitor • Channel Configured")
#                 
#                 await channel.send(embed=test_embed)
#             else:
#                 embed = discord.Embed(
#                     title="❌ Configuration Failed",
#                     description="Failed to configure Lunar Client updates channel.",
#                     color=discord.Color.red()
#                 )
#                 await interaction.followup.send(embed=embed, ephemeral=True)
#         
#         elif action == "settings":
#             config = lunar_client_monitor.get_guild_config(interaction.guild_id)
#             
#             embed = discord.Embed(
#                 title="🌙 Lunar Client Update Settings",
#                 description=f"Configure update preferences for **{interaction.guild.name}**",
#                 color=discord.Color.from_rgb(139, 69, 255),
#                 timestamp=discord.utils.utcnow()
#             )
#             
#             if config and config.get('updates_channel_id'):
#                 channel = interaction.guild.get_channel(config['updates_channel_id'])
#                 embed.add_field(
#                     name="📍 Updates Channel",
#                     value=channel.mention if channel else "Channel not found",
#                     inline=False
#                 )
#                 
                # Show current settings with status indicators
#                 shop_status = "🟢 Enabled" if config.get('shop_updates', True) else "🔴 Disabled"
#                 version_status = "🟢 Enabled" if config.get('version_updates', True) else "🔴 Disabled"
#                 announcement_status = "🟢 Enabled" if config.get('announcement_updates', True) else "🔴 Disabled"
#                 news_status = "🟢 Enabled" if config.get('news_updates', True) else "🔴 Disabled"
#                 
#                 embed.add_field(
#                     name="⚙️ Current Settings",
#                     value=f"🛒 Shop Updates: {shop_status}\n🔄 Version Updates: {version_status}\n📢 Announcements: {announcement_status}\n📰 News Updates: {news_status}",
#                     inline=False
#                 )
#             else:
#                 embed.add_field(
#                     name="⚠️ Not Configured",
#                     value="Use '/lunar-client set-channel' to configure updates first",
#                     inline=False
#                 )
#             
#             embed.set_thumbnail(url="https://lunarclient.com/favicon.ico")
#             embed.set_footer(text="Click buttons below to toggle update types")
#             
#             view = LunarClientSettingsView(lunar_client_monitor, interaction.guild_id)
#             await interaction.followup.send(embed=embed, view=view, ephemeral=True)
#         
#         elif action == "test":
#             config = lunar_client_monitor.get_guild_config(interaction.guild_id)
#             
#             if not config or not config.get('updates_channel_id'):
#                 embed = discord.Embed(
#                     title="⚠️ No Channel Configured",
#                     description="Please configure an updates channel first using '/lunar-client set-channel'",
#                     color=discord.Color.orange()
#                 )
#                 await interaction.followup.send(embed=embed, ephemeral=True)
#                 return
#             
#             embed = discord.Embed(
#                 title="🌙 Lunar Client Test Updates",
#                 description="Send test updates to see how they'll look in your channel",
#                 color=discord.Color.from_rgb(139, 69, 255),
#                 timestamp=discord.utils.utcnow()
#             )
#             
#             embed.add_field(
#                 name="🧪 Available Tests",
#                 value="• 🛒 Shop update with new/updated items\n• 🔥 Version release with changelog\n• 📢 Official announcement",
#                 inline=False
#             )
#             
#             channel = interaction.guild.get_channel(config['updates_channel_id'])
#             embed.add_field(
#                 name="📍 Target Channel",
#                 value=channel.mention if channel else "Channel not found",
#                 inline=False
#             )
#             
#             embed.set_thumbnail(url="https://lunarclient.com/favicon.ico")
#             embed.set_footer(text="Test embeds will be marked as (TEST)")
#             
#             view = LunarClientTestView(lunar_client_monitor, interaction.guild_id)
#             await interaction.followup.send(embed=embed, view=view, ephemeral=True)
#         
#         elif action == "status":
#             config = lunar_client_monitor.get_guild_config(interaction.guild_id)
#             stats = lunar_client_monitor.get_update_stats(interaction.guild_id)
#             
#             embed = discord.Embed(
#                 title="🌙 Lunar Client Monitor Status",
#                 color=discord.Color.from_rgb(139, 69, 255),
#                 timestamp=discord.utils.utcnow()
#             )
#             
            # Configuration status
#             if config and config.get('updates_channel_id'):
#                 channel = interaction.guild.get_channel(config['updates_channel_id'])
#                 config_status = f"✅ Configured\n📍 Channel: {channel.mention if channel else 'Not found'}"
#             else:
#                 config_status = "❌ Not configured\nUse '/lunar-client set-channel' to set up"
#             
#             embed.add_field(
#                 name="⚙️ Configuration",
#                 value=config_status,
#                 inline=True
#             )
#             
            # Monitoring status
#             monitor_status = "🟢 Active" if lunar_client_monitor.monitoring_active else "🔴 Inactive"
#             embed.add_field(
#                 name="📡 Monitoring",
#                 value=f"{monitor_status}\nChecking every 5 minutes",
#                 inline=True
#             )
#             
            # Statistics
#             embed.add_field(
#                 name="📊 Statistics",
#                 value=f"**Total Updates:** {stats['total_updates']}\n**Categories:** {len(stats['by_type'])} tracked",
#                 inline=True
#             )
#             
            # Update types status
#             if config:
#                 type_status = []
#                 if config.get('shop_updates', True):
#                     type_status.append("🛒 Shop")
#                 if config.get('version_updates', True):
#                     type_status.append("🔄 Versions")
#                 if config.get('announcement_updates', True):
#                     type_status.append("📢 Announcements")
#                 if config.get('news_updates', True):
#                     type_status.append("📰 News")
#                 
#                 enabled_types = " • ".join(type_status) if type_status else "None"
#                 embed.add_field(
#                     name="📋 Enabled Update Types",
#                     value=enabled_types,
#                     inline=False
#                 )
#             
            # Recent activity
#             if stats['recent']:
#                 recent_list = []
#                 for update_type, title, created_at in stats['recent'][:3]:
#                     recent_list.append(f"• {update_type.title()}: {title[:30]}...")
#                 
#                 embed.add_field(
#                     name="🕒 Recent Activity",
#                     value="\n".join(recent_list) if recent_list else "No recent activity",
#                     inline=False
#                 )
#             
#             embed.set_thumbnail(url="https://lunarclient.com/favicon.ico")
#             embed.set_footer(text="Lunar Client Monitor • Status Overview")
#             
#             await interaction.followup.send(embed=embed, ephemeral=True)
#             
#     except Exception as e:
#         logger.error(f"Error in lunar-client command: {e}")
#         embed = discord.Embed(
#             title="❌ Error",
#             description="An error occurred while processing the Lunar Client command.",
#             color=discord.Color.red()
#         )
#         await interaction.followup.send(embed=embed, ephemeral=True)
# 

# ==================== MINECRAFT REALM MANAGEMENT ====================
# 
# 
# 
# ==================== HTTP SERVER FOR DEPLOYMENT ====================
# 
async def health_check(request):
    """Simple health check endpoint for deployment"""
    return web.Response(text="Discord Bot is running", status=200)

async def bot_status(request):
    """Bot status endpoint"""
    guild_count = len(bot.guilds) if bot.is_ready() else 0
    status = {
        "status": "online" if bot.is_ready() else "starting",
        "guilds": guild_count,
        "user": str(bot.user) if bot.user else "Not logged in"
    }
    return web.json_response(status)

async def start_web_server():
    """Start the web server on port 5000 for deployment recognition"""
    app = web.Application()
    app.router.add_get('/', health_check)
    app.router.add_get('/health', health_check)
    app.router.add_get('/status', bot_status)
    
    try:
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', 5000)
        await site.start()
        logger.info("Web server started on port 5000 for deployment recognition")
        return runner
    except Exception as e:
        logger.error(f"Web server error: {e}")
        return None

# ==================== MAIN EXECUTION ====================

async def main():
    """Main async function to start both web server and bot"""
    # Start web server for deployment recognition
    web_runner = await start_web_server()
    
    # Get bot token from environment
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        logger.error("DISCORD_BOT_TOKEN environment variable not set!")
        exit(1)
    
    # Initialize PostgreSQL databases before starting bot
    try:
        logger.info("Initializing PostgreSQL databases...")
        
        # Test database connection first
        import psycopg2
        with psycopg2.connect(DATABASE_URL) as test_conn:
            with test_conn.cursor() as cursor:
                cursor.execute("SELECT 1;")
                logger.info("Database connection successful")
        
        # Initialize monetization system database
        from utils.monetization import MonetizationSystem
        monetization_init = MonetizationSystem()
        logger.info("Monetization database initialized")
        
        # Initialize licensing system database
        from utils.licensing import LicensingSystem
        licensing_init = LicensingSystem()
        logger.info("Licensing database initialized")
        
    except Exception as e:
        logger.error(f"Failed to initialize databases: {e}")
        logger.error("Bot will start but database features may not work properly")
        # Continue anyway - some features might still work
    
    try:
        await bot.start(token)
    except discord.LoginFailure:
        logger.error("Invalid bot token provided!")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Failed to start bot: {str(e)}")
        sys.exit(1)
    finally:
        if web_runner:
            await web_runner.cleanup()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot shutdown requested")
    except Exception as e:
        logger.error(f"Critical error: {e}")
        sys.exit(1)