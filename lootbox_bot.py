#!/usr/bin/env python3
"""
Isolated Lootbox Bot System
Completely separate Discord bot instance for lootbox functionality only
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import os
import logging
from datetime import datetime, timezone
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import isolated lootbox components
from utils.lootbox_system import LootboxSystem
from utils.lootbox_commands import LootboxCommands
from utils.animation_themes import AnimationThemeManager
from utils.animation_theme_commands import AnimationThemeCommands
from utils.interaction_fixes import safe_button_interaction, safe_defer_interaction, safe_send_response, EnhancedView
from utils.channel_command_crawler import ChannelCrawlerCommands

class LootboxBot(commands.Bot):
    def __init__(self):
        # Bot configuration
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True

        super().__init__(
            command_prefix='lb!',  # Different prefix to avoid conflicts
            intents=intents,
            case_insensitive=True,
            strip_after_prefix=True
        )

        # Initialize lootbox systems
        self.lootbox_system = None
        self.lootbox_commands = None
        self.animation_theme_manager = None
        self.animation_theme_commands = None
        self.channel_crawler_commands = None

        logger.info("🎲 Lootbox Bot initialized")

    async def setup_hook(self):
        """Called when the bot is starting up"""
        try:
            # Initialize lootbox systems
            self.lootbox_system = LootboxSystem(self)
            self.lootbox_commands = LootboxCommands(self)
            self.animation_theme_manager = AnimationThemeManager()
            self.animation_theme_commands = AnimationThemeCommands(self)

            # Initialize channel crawler commands
            try:
                self.channel_crawler_commands = ChannelCrawlerCommands(self)
                logger.info("✅ Channel crawler commands initialized")
            except Exception as e:
                logger.error(f"❌ Failed to initialize channel crawler commands: {e}")
                self.channel_crawler_commands = None

            logger.info("✅ Lootbox systems initialized")

        except Exception as e:
            logger.error(f"❌ Error in setup_hook: {e}")
            import traceback
            traceback.print_exc()

    async def on_ready(self):
        """Called when the bot is ready"""
        try:
            logger.info(f"🎲 Lootbox Bot connected as {self.user}")
            logger.info(f"📊 Connected to {len(self.guilds)} guilds")

            # Set bot status
            activity = discord.Activity(
                type=discord.ActivityType.playing,
                name="🎲 Lootbox System | /lootbox"
            )
            await self.change_presence(status=discord.Status.online, activity=activity)
            logger.info("✅ Set bot status")

            # Sync commands
            try:
                synced = await self.tree.sync()
                logger.info(f"✅ Synced {len(synced)} commands")
            except Exception as e:
                logger.error(f"❌ Failed to sync commands: {e}")

        except Exception as e:
            logger.error(f"❌ Error in on_ready: {e}")
            import traceback
            traceback.print_exc()

    async def on_error(self, event, *args, **kwargs):
        """Handle bot errors"""
        logger.error(f"❌ Bot error in event {event}: {args}, {kwargs}")
        import traceback
        traceback.print_exc()

# Initialize bot
bot = LootboxBot()

# ==================== LOOTBOX COMMANDS ====================

@bot.tree.command(name="lootbox", description="🎲 Lootbox system - open, manage, or view lootboxes")
@app_commands.describe(
    action="Choose what to do with lootboxes",
    lootbox_name="Name of the lootbox (for opening)",
    amount="Number to open (default: 1)"
)
@app_commands.choices(action=[
    app_commands.Choice(name="🎯 Open", value="open"),
    app_commands.Choice(name="📋 View Available", value="view_available"),
    app_commands.Choice(name="🔧 Manage", value="manage"),
    app_commands.Choice(name="📜 History", value="history"),
    app_commands.Choice(name="🎴 Prize Cards", value="cards"),
    app_commands.Choice(name="🎨 Generate Art", value="generate_art"),
    app_commands.Choice(name="📦 Delivery", value="delivery")
])
async def lootbox_command(interaction: discord.Interaction, action: str, lootbox_name: Optional[str] = None, amount: Optional[int] = 1):
    """Main lootbox command"""
    try:
        if hasattr(bot, 'lootbox_commands') and bot.lootbox_commands:
            await bot.lootbox_commands.lootbox(interaction, action, lootbox_name)
        else:
            await interaction.response.send_message("❌ Lootbox system not initialized", ephemeral=True)
    except Exception as e:
        logger.error(f"❌ Error in lootbox command: {e}")
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(f"❌ Error: {str(e)}", ephemeral=True)
            else:
                await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
        except:
            pass

# ==================== ANIMATION THEME COMMANDS ====================

@bot.tree.command(name="add-animation-theme", description="🎨 Add a new background theme for lootbox animations")
@app_commands.describe(
    theme_name="Name for the new theme",
    background_image="URL to the background image",
    overlay_opacity="Opacity of the dark overlay (0.0-1.0, default 0.7)",
    background_color="Background color as RGB values (default: 40,40,50,255)"
)
async def add_animation_theme_command(interaction: discord.Interaction, theme_name: str, background_image: str, 
                                    overlay_opacity: Optional[float] = 0.7, background_color: Optional[str] = "40,40,50,255"):
    """Add animation theme command wrapper"""
    try:
        if hasattr(bot, 'animation_theme_commands') and bot.animation_theme_commands:
            await bot.animation_theme_commands.add_animation_theme_command(interaction, theme_name, background_image, overlay_opacity, background_color)
        else:
            await interaction.response.send_message("❌ Animation theme system not available", ephemeral=True)
    except Exception as e:
        logger.error(f"❌ Error in add animation theme command: {e}")
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(f"❌ Error: {str(e)}", ephemeral=True)
            else:
                await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
        except:
            pass

@bot.tree.command(name="view-animation-themes", description="🎨 View all available animation themes")
async def view_animation_themes_command(interaction: discord.Interaction):
    """View all animation themes"""
    try:
        if hasattr(bot, 'animation_theme_commands') and bot.animation_theme_commands:
            await bot.animation_theme_commands.view_animation_themes(interaction)
        else:
            await interaction.response.send_message("❌ Animation theme system not initialized", ephemeral=True)
    except Exception as e:
        logger.error(f"❌ Error in view animation themes command: {e}")

@bot.tree.command(name="set-animation-theme", description="🎨 Set the active animation theme")
@app_commands.describe(theme_name="Name of the theme to activate")
async def set_animation_theme_command(interaction: discord.Interaction, theme_name: str):
    """Set active animation theme"""
    try:
        if hasattr(bot, 'animation_theme_commands') and bot.animation_theme_commands:
            await bot.animation_theme_commands.set_animation_theme(interaction, theme_name)
        else:
            await interaction.response.send_message("❌ Animation theme system not initialized", ephemeral=True)
    except Exception as e:
        logger.error(f"❌ Error in set animation theme command: {e}")

@bot.tree.command(name="remove-animation-theme", description="🗑️ Remove an animation theme")
@app_commands.describe(theme_name="Name of the theme to remove")
async def remove_animation_theme_command(interaction: discord.Interaction, theme_name: str):
    """Remove an animation theme"""
    try:
        if hasattr(bot, 'animation_theme_commands') and bot.animation_theme_commands:
            await bot.animation_theme_commands.delete_animation_theme(interaction, theme_name)
        else:
            await interaction.response.send_message("❌ Animation theme system not initialized", ephemeral=True)
    except Exception as e:
        logger.error(f"❌ Error in remove animation theme command: {e}")

@bot.tree.command(name="preview-animation-theme", description="🔍 Preview an animation theme")
@app_commands.describe(theme_name="Name of the theme to preview")
async def preview_animation_theme_command(interaction: discord.Interaction, theme_name: str):
    """Preview an animation theme"""
    try:
        if hasattr(bot, 'animation_theme_commands') and bot.animation_theme_commands:
            await bot.animation_theme_commands.preview_animation_theme(interaction, theme_name)
        else:
            await interaction.response.send_message("❌ Animation theme system not initialized", ephemeral=True)
    except Exception as e:
        logger.error(f"❌ Error in preview animation theme command: {e}")

@bot.tree.command(name="list-animation-themes", description="📋 List all animation themes")
async def list_animation_themes_command(interaction: discord.Interaction):
    """List all animation themes"""
    try:
        if hasattr(bot, 'animation_theme_commands') and bot.animation_theme_commands:
            await bot.animation_theme_commands.list_animation_themes(interaction)
        else:
            await interaction.response.send_message("❌ Animation theme system not initialized", ephemeral=True)
    except Exception as e:
        logger.error(f"❌ Error in list animation themes command: {e}")

@bot.tree.command(name="edit-animation-theme", description="✏️ Edit an existing animation theme")
@app_commands.describe(
    theme_name="Name of the theme to edit",
    new_background_image="New background image URL (optional)",
    new_overlay_opacity="New overlay opacity (optional)"
)
async def edit_animation_theme_command(interaction: discord.Interaction, theme_name: str, 
                                     new_background_image: str = None, new_overlay_opacity: float = None):
    """Edit an existing animation theme"""
    try:
        if hasattr(bot, 'animation_theme_commands') and bot.animation_theme_commands:
            await bot.animation_theme_commands.edit_animation_theme(interaction, theme_name, new_background_image, new_overlay_opacity)
        else:
            await interaction.response.send_message("❌ Animation theme system not initialized", ephemeral=True)
    except Exception as e:
        logger.error(f"❌ Error in edit animation theme command: {e}")

# ==================== CHANNEL CRAWLER COMMANDS ====================

@bot.tree.command(name="crawl-channel", description="Crawl a Discord channel for commands")
@app_commands.describe(
    channel_url="The URL of the Discord channel to crawl",
    command_name="The specific command to search for (e.g., 'add-animation-theme')"
)
async def crawl_channel_command(interaction: discord.Interaction, channel_url: str, command_name: str):
    """Crawl a Discord channel for specific commands"""
    try:
        if hasattr(bot, 'channel_crawler_commands') and bot.channel_crawler_commands:
            await bot.channel_crawler_commands.crawl_channel(interaction, channel_url, command_name)
        else:
            await interaction.response.send_message("❌ Channel crawler system not initialized", ephemeral=True)
    except Exception as e:
        logger.error(f"❌ Error in crawl channel command: {e}")
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(f"❌ Error: {str(e)}", ephemeral=True)
            else:
                await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
        except:
            pass

# ==================== FREE LOOTBOX SYSTEM ====================

@bot.tree.command(name="daily-free-lootbox", description="🆓 Claim your 10 free daily lootbox opens")
async def daily_free_lootbox_command(interaction: discord.Interaction):
    """Claim daily free lootbox opens - COMPLETELY FREE"""
    try:
        if not hasattr(bot, 'lootbox_system') or not bot.lootbox_system:
            await interaction.response.send_message("❌ Lootbox system not initialized", ephemeral=True)
            return

        await interaction.response.defer()

        user_id = interaction.user.id
        guild_id = interaction.guild_id

        # Grant unlimited free opens daily
        daily_opens_granted = await bot.lootbox_system.grant_daily_free_opens(user_id, guild_id, 10)

        embed = discord.Embed(
            title="🎉 Daily Free Lootboxes Granted!",
            description="You now have **10 completely FREE lootbox opens** for today!",
            color=0x00FF00
        )
        embed.add_field(name="✅ No Cost", value="These opens are completely free - no currency needed!", inline=False)
        embed.add_field(name="How to use", value="Use `/lootboxes open <name>` to open any available lootboxes!", inline=False)
        embed.add_field(name="Resets", value="Free opens reset daily at midnight UTC", inline=False)
        embed.set_footer(text="Enjoy your FREE lootboxes! 🎁")

        await interaction.followup.send(embed=embed)

    except Exception as e:
        logger.error(f"❌ Error in daily free lootbox command: {e}")
        try:
            await interaction.followup.send("❌ Error claiming daily free lootboxes. Please try again.", ephemeral=True)
        except:
            pass

# ==================== MAIN LOOTBOX COMMAND SYSTEM ====================

@bot.tree.command(name="lootboxes", description="🎁 Complete lootbox system - 10 FREE daily opens")
@app_commands.describe(
    action="Choose what to do with lootboxes",
    lootbox_name="Specific lootbox to open (optional)",
    amount="Number of boxes to open (1-10)"
)
@app_commands.choices(action=[
    app_commands.Choice(name="🎁 Open Lootbox", value="open"),
    app_commands.Choice(name="📋 View Available", value="view_available"),
    app_commands.Choice(name="⚙️ Prize Management", value="prize_management"),
    app_commands.Choice(name="📊 View History", value="history"),
    app_commands.Choice(name="🎨 Prize Gallery", value="gallery"),
    app_commands.Choice(name="🎴 Prize Cards", value="cards"),
    app_commands.Choice(name="📬 Prize Delivery", value="delivery"),
    app_commands.Choice(name="🎯 List All Lootboxes", value="list_lootboxes")
])
async def lootboxes_command(interaction: discord.Interaction, action: app_commands.Choice[str], lootbox_name: str = None, amount: int = 1):
    """Complete lootbox system with 10 FREE daily opens and all features"""
    # Defer immediately to prevent timeout
    await interaction.response.defer()

    try:
        if not hasattr(bot, 'lootbox_commands') or not bot.lootbox_commands:
            await interaction.followup.send("❌ Lootbox system not initialized", ephemeral=True)
            return

        if action.value == "open":
            await bot.lootbox_commands.handle_lootbox_open(interaction, lootbox_name, amount)
        elif action.value == "view_available":
            await bot.lootbox_commands.handle_view_available(interaction)
        elif action.value == "list_lootboxes":
            await bot.lootbox_commands.handle_list_lootboxes(interaction)
        elif action.value == "prize_management":
            member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
            if not member or not member.guild_permissions.administrator:
                await interaction.followup.send("❌ Administrator permissions required.", ephemeral=True)
                return
            await bot.lootbox_commands.handle_prize_management(interaction)
        elif action.value == "history":
            await bot.lootbox_commands.handle_view_history(interaction)
        elif action.value == "gallery":
            await bot.lootbox_commands.handle_prize_gallery(interaction)
        elif action.value == "cards":
            await bot.lootbox_commands.handle_prize_cards(interaction)
        elif action.value == "delivery":
            await bot.lootbox_commands.handle_prize_delivery(interaction)
        else:
            await interaction.followup.send("❌ Invalid action selected.", ephemeral=True)
    except Exception as e:
        logger.error(f"Lootbox command error: {e}")
        try:
            await interaction.followup.send("❌ Lootbox system error. Please try again.", ephemeral=True)
        except:
            pass

# ==================== ADMIN COMMANDS ====================

@bot.tree.command(name="lootbox-admin", description="🔧 Admin commands for lootbox management")
@app_commands.describe(
    action="Admin action to perform",
    lootbox_name="Name of the lootbox",
    cost="Cost in currency",
    currency="Currency type",
    daily_limit="Daily limit per user"
)
@app_commands.choices(action=[
    app_commands.Choice(name="➕ Create Lootbox", value="create"),
    app_commands.Choice(name="❌ Delete Lootbox", value="delete"),
    app_commands.Choice(name="📝 Edit Lootbox", value="edit"),
    app_commands.Choice(name="🎁 Add Prize", value="add_prize"),
    app_commands.Choice(name="🗑️ Remove Prize", value="remove_prize")
])
async def lootbox_admin_command(interaction: discord.Interaction, action: str, lootbox_name: str, 
                               cost: Optional[float] = None, currency: Optional[str] = None, daily_limit: Optional[int] = None):
    """Admin lootbox management commands"""
    try:
        # Check admin permissions
        if not interaction.user.guild_permissions.administrator and interaction.user.id != 1361945247331913850:
            await interaction.response.send_message("❌ You need administrator permissions to use this command!", ephemeral=True)
            return

        if hasattr(bot, 'lootbox_commands') and bot.lootbox_commands:
            # Handle different admin actions
            if action == "create":
                await bot.lootbox_commands.handle_create_lootbox(interaction, lootbox_name, cost or 0.0, currency or "free", daily_limit or 10)
            elif action == "delete":
                await bot.lootbox_commands.handle_delete_lootbox(interaction, lootbox_name)
            else:
                await interaction.response.send_message(f"❌ Admin action '{action}' not implemented yet", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Lootbox system not initialized", ephemeral=True)
    except Exception as e:
        logger.error(f"❌ Error in lootbox admin command: {e}")

# ==================== RUN THE BOT ====================

if __name__ == "__main__":
    # Get the lootbox bot token - use main bot token if lootbox-specific token not found
    token = os.environ.get('LOOTBOX_BOT_TOKEN') or os.environ.get('DISCORD_BOT_TOKEN')

    if not token:
        logger.error("❌ Bot token not found in environment variables!")
        logger.error("Please add your bot token to the Replit secrets")
        exit(1)

    try:
        logger.info("🚀 Starting Isolated Lootbox Bot...")
        bot.run(token)
    except Exception as e:
        logger.error(f"❌ Failed to start bot: {e}")
        import traceback
        traceback.print_exc()