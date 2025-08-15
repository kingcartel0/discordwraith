#!/usr/bin/env python3
"""
Isolated Lootbox Bot for Star Citizen Discord Server
Handles all lootbox operations separately from the main bot
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import os
import logging
from dotenv import load_dotenv
from typing import Optional

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Initialize Sentry monitoring
from utils.sentry_config import init_sentry, capture_workflow_exception, add_breadcrumb
init_sentry("Isolated Lootbox Bot")

# Initialize DataDog monitoring
from utils.datadog_config import init_datadog
datadog_monitor = init_datadog("Isolated Lootbox Bot")

# Import lootbox utilities
from utils.lootbox_system import LootboxSystem
from utils.lootbox_commands import LootboxCommands
from utils.lootbox_views import LootboxOpenView, LootboxManagementView, LootboxHistoryView
from utils.animation_theme_commands import AnimationThemeCommands

class IsolatedLootboxBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        
        super().__init__(
            command_prefix='!loot',
            intents=intents,
            help_command=None
        )
        
        # Initialize lootbox system components
        self.lootbox_system = None
        self.lootbox_commands = None
        self.animation_theme_commands = None
        
    async def setup_hook(self):
        """Initialize bot components after login"""
        try:
            # Initialize lootbox system first
            self.lootbox_system = LootboxSystem(self)
            
            # Initialize lootbox commands
            self.lootbox_commands = LootboxCommands(self)
            self.animation_theme_commands = AnimationThemeCommands(self)
            
            # Add slash commands
            await self.setup_slash_commands()
            
            logger.info("🎁 Isolated Lootbox Bot setup complete!")
            
        except Exception as e:
            logger.error(f"❌ Error during setup: {e}")
            import traceback
            traceback.print_exc()
    
    async def setup_slash_commands(self):
        """Setup all lootbox slash commands"""
        
        @self.tree.command(name="lootbox", description="🎁 Open lootboxes and manage prizes")
        @app_commands.describe(
            action="Choose what to do with lootboxes",
            lootbox_name="Name of the lootbox to open (optional)"
        )
        @app_commands.choices(action=[
            app_commands.Choice(name="🎁 Open Lootbox", value="open"),
            app_commands.Choice(name="📦 View Available", value="view_available"), 
            app_commands.Choice(name="⚙️ Prize Management", value="manage"),
            app_commands.Choice(name="📊 View History", value="history"),
            app_commands.Choice(name="🎨 Prize Gallery", value="cards"),
            app_commands.Choice(name="🚚 Prize Delivery", value="delivery"),
            app_commands.Choice(name="📋 List All Lootboxes", value="list")
        ])
        async def lootbox_command(interaction: discord.Interaction, action: str, lootbox_name: Optional[str] = None):
            """Handle lootbox operations with immediate response"""
            try:
                # IMMEDIATE DEFER to prevent timeout
                await interaction.response.defer(ephemeral=False)
                
                if not self.lootbox_system:
                    await interaction.followup.send("❌ Lootbox system not initialized", ephemeral=True)
                    return
                
                # For opening specific lootboxes - get data immediately
                if action == "open" and lootbox_name:
                    # Get lootbox config instantly
                    if not interaction.guild:
                        await interaction.followup.send("❌ This command must be used in a server!", ephemeral=True)
                        return
                    config = await self.lootbox_system.get_lootbox_config(interaction.guild.id, lootbox_name.strip())
                    
                    if not config:
                        await interaction.followup.send(
                            f"❌ Lootbox '{lootbox_name}' not found!\n**Available**: CARTEL Initiates Case, CARTEL Noble/Patron Case, CARTEL Staff Team Case",
                            ephemeral=True
                        )
                        return
                    
                    # Get prize data instantly
                    prizes = await self.lootbox_system.get_lootbox_prizes(config['id'])
                    prize_count = len(prizes) if prizes else 0
                    
                    # Create embed with actual data
                    embed = discord.Embed(
                        title=f"{config['name']}",
                        description=config['description'] or "A mysterious lootbox awaits!",
                        color=0xFFD700
                    )
                    
                    # Cost field
                    cost_amount = float(config['cost_amount'])
                    cost_currency = str(config['cost_currency']).upper()
                    embed.add_field(name="💰 Cost", value=f"{cost_amount:.8f} {cost_currency}", inline=True)
                    
                    # Prize count field - show actual number
                    embed.add_field(name="🎁 Prizes", value=f"**{prize_count}** different prizes", inline=True)
                    
                    # Daily limit field - skip to avoid delays
                    max_opens = config.get('max_daily_opens', 10)
                    embed.add_field(name="📅 Daily Limit", value=f"Max {max_opens} per day", inline=True)
                    
                    # Show ALL rarities with their drop rates, regardless of current prizes
                    rarity_counts = {}
                    if prizes:
                        for prize in prizes:
                            rarity_counts[prize['rarity']] = rarity_counts.get(prize['rarity'], 0) + 1
                    
                    rarity_text = []
                    # Show all rarities in order from common to mythic
                    for rarity in ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']:
                        if rarity in self.lootbox_system.rarities:
                            rarity_info = self.lootbox_system.rarities[rarity]
                            emoji = rarity_info.get('emoji', '⭐')
                            count = rarity_counts.get(rarity, 0)
                            chance = rarity_info['chance']
                            status = f"{count} prizes" if count > 0 else "No prizes"
                            rarity_text.append(f"{emoji} **{rarity_info['name']}**: {status} ({chance}%)")
                    
                    if rarity_text:
                        embed.add_field(name="🎯 Drop Rates & Prize Distribution", value="\n".join(rarity_text), inline=False)
                    
                    # Import and create view
                    from utils.lootbox_views import LootboxOpenView
                    member = interaction.user if isinstance(interaction.user, discord.Member) else None
                    if not member:
                        await interaction.followup.send("❌ This command must be used by a server member!", ephemeral=True)
                        return
                    view = LootboxOpenView(self.lootbox_system, config, member)
                    
                    # Send with followup since we already deferred
                    await interaction.followup.send(embed=embed, view=view)
                    return
                
                # For other actions, use simplified handling
                if action == "list":
                    if not interaction.guild:
                        await interaction.followup.send("❌ This command must be used in a server!", ephemeral=True)
                        return
                    lootboxes = await self.lootbox_system.get_available_lootboxes(interaction.guild.id)
                    if not lootboxes:
                        await interaction.followup.send("❌ No lootboxes found in this server!", ephemeral=True)
                        return
                    
                    embed = discord.Embed(title="Available Lootboxes", color=0xFFD700)
                    for lootbox in lootboxes:
                        prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
                        prize_count = len(prizes) if prizes else 0
                        embed.add_field(
                            name=lootbox['name'],
                            value=f"Cost: {lootbox['cost_amount']:.8f} {lootbox['cost_currency'].upper()}\nPrizes: **{prize_count}**",
                            inline=True
                        )
                    
                    await interaction.followup.send(embed=embed, ephemeral=True)
                    return
                
                # For all other actions, fall back to commands
                await interaction.followup.send("⏳ Loading...", ephemeral=True)
                if self.lootbox_commands:
                    await self.lootbox_commands.lootbox(interaction, action, lootbox_name)
            except Exception as e:
                logger.error(f"❌ Lootbox command error: {e}")
                print(f"❌ Lootbox command error: {e}")
                print(f"❌ Full error details: {repr(e)}")
                import traceback
                print(f"❌ Error traceback: {traceback.format_exc()}")
                try:
                    await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
                except Exception as follow_error:
                    print(f"❌ Could not send followup error: {follow_error}")
                    pass
        
        # Sync commands manually (for debugging)
        @self.tree.command(name="sync_lootbox_commands", description="🔄 Force sync lootbox commands")
        async def sync_commands(interaction: discord.Interaction):
            """Force sync all lootbox commands"""
            await interaction.response.defer(ephemeral=True)
            try:
                target_guild_id = 872042429472178208
                guild = discord.Object(id=target_guild_id)
                synced = await self.tree.sync(guild=guild)
                await interaction.followup.send(f"✅ Force synced {len(synced)} commands to guild!", ephemeral=True)
                logger.info(f"🔄 Force synced {len(synced)} commands to guild {target_guild_id}")
            except Exception as e:
                await interaction.followup.send(f"❌ Sync failed: {str(e)}", ephemeral=True)
                logger.error(f"❌ Force sync failed: {e}")

        # Bot Manager: Reset Daily Limits Command
        @self.tree.command(name="reset_daily_limits", description="🔄 Bot Manager: Reset user's daily lootbox limits")
        @app_commands.describe(
            user="User to reset daily limits for",
            lootbox_name="Specific lootbox to reset (optional - leave empty to reset all)"
        )
        async def reset_daily_limits(interaction: discord.Interaction, user: discord.Member, lootbox_name: Optional[str] = None):
            """Reset a user's daily lootbox limits (Bot Managers only)"""
            # Check if user has administrator permissions or specific bot manager role
            member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
            if not member or not (member.guild_permissions.administrator or member.guild_permissions.manage_roles):
                await interaction.response.send_message("❌ Administrator or Manage Roles permissions required.", ephemeral=True)
                return

            if not interaction.guild:
                await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
                return

            await interaction.response.defer()

            try:
                from utils.lootbox_system import LootboxSystem
                lootbox_system = LootboxSystem(self)
                
                lootbox_id = None
                if lootbox_name:
                    # Find specific lootbox by name
                    lootboxes = await lootbox_system.get_guild_lootboxes(interaction.guild.id)
                    matching_lootbox = None
                    for lootbox in lootboxes:
                        if lootbox['name'].lower() == lootbox_name.lower():
                            matching_lootbox = lootbox
                            break
                    
                    if not matching_lootbox:
                        await interaction.followup.send(f"❌ Lootbox '{lootbox_name}' not found.", ephemeral=True)
                        return
                    
                    lootbox_id = matching_lootbox['id']

                # Reset the daily limits
                success = await lootbox_system.reset_daily_limit(user.id, interaction.guild.id, lootbox_id if lootbox_id is not None else 0)
                
                if success:
                    if lootbox_id:
                        embed = discord.Embed(
                            title="✅ Daily Limit Reset",
                            description=f"Successfully reset daily limit for {user.mention} on lootbox **{lootbox_name}**",
                            color=0x00ff00
                        )
                    else:
                        embed = discord.Embed(
                            title="✅ All Daily Limits Reset",
                            description=f"Successfully reset all daily lootbox limits for {user.mention}",
                            color=0x00ff00
                        )
                    embed.add_field(
                        name="Reset By",
                        value=interaction.user.mention,
                        inline=True
                    )
                    embed.add_field(
                        name="Guild",
                        value=interaction.guild.name,
                        inline=True
                    )
                    await interaction.followup.send(embed=embed)
                else:
                    await interaction.followup.send("❌ Failed to reset daily limits. Please try again.", ephemeral=True)

            except Exception as e:
                logger.error(f"Reset daily limits error: {e}")
                await interaction.followup.send("❌ Error resetting daily limits. Please try again.", ephemeral=True)

        # Animation theme commands
        @self.tree.command(name="lootbox_theme", description="🎨 Customize lootbox animation themes")
        @app_commands.describe(
            action="Choose theme action",
            theme="Theme name (optional)"
        )
        @app_commands.choices(action=[
            app_commands.Choice(name="➕ Add Theme", value="add"),
            app_commands.Choice(name="❌ Remove Theme", value="remove"),
            app_commands.Choice(name="🎨 Set Theme", value="set"),
            app_commands.Choice(name="📋 List Themes", value="list"),
            app_commands.Choice(name="🎯 Current Theme", value="current"),
            app_commands.Choice(name="🔄 Reset to Default", value="reset")
        ])
        async def lootbox_theme_command(interaction: discord.Interaction, action: str, theme: Optional[str] = None):
            """Handle lootbox animation theme operations"""
            if self.animation_theme_commands:
                await self.animation_theme_commands.handle_theme_command(interaction, action, theme or "")
            else:
                await interaction.response.send_message("❌ Animation theme system not initialized", ephemeral=True)
        
        # Add Animation Theme Command for Bot Managers
        @self.tree.command(name="add_animation_theme", description="➕ Bot Manager: Add new lootbox animation theme")
        @app_commands.describe(
            theme_name="Name for the new theme",
            background_image="URL to background image", 
            overlay_opacity="Opacity of overlay (0.0-1.0, default: 0.7)",
            background_color="Background color in RGB format (default: 0,0,0,255 = black)"
        )
        async def add_animation_theme_command(interaction: discord.Interaction, 
                                            theme_name: str,
                                            background_image: str,
                                            overlay_opacity: Optional[float] = 0.7,
                                            background_color: Optional[str] = "0,0,0,255"):
            """Add a new animation theme (Bot Managers only)"""
            if self.animation_theme_commands:
                await self.animation_theme_commands.add_animation_theme_command(
                    interaction, theme_name, background_image, overlay_opacity, background_color
                )
            else:
                await interaction.response.send_message("❌ Animation theme system not initialized", ephemeral=True)
        
        # Sync commands to Discord - guild first, then global
        target_guild_id = 872042429472178208
        try:
            # Clear guild-specific commands first, then sync fresh
            guild = discord.Object(id=target_guild_id)
            self.tree.clear_commands(guild=guild)
            
            # Copy global commands to guild for immediate availability
            self.tree.copy_global_to(guild=guild)
            synced_guild = await self.tree.sync(guild=guild)
            logger.info(f"✅ Synced {len(synced_guild)} slash commands to guild {target_guild_id}")
            
            # Also sync globally for other servers
            synced_global = await self.tree.sync()
            logger.info(f"✅ Synced {len(synced_global)} slash commands globally")
            
        except Exception as e:
            logger.error(f"❌ Failed to sync commands: {e}")
            import traceback
            traceback.print_exc()
    
    async def on_ready(self):
        """Called when bot is ready"""
        logger.info(f'🎁 Isolated Lootbox Bot logged in as {self.user}')
        logger.info(f'🔗 Connected to {len(self.guilds)} guilds')
        
        # Set bot presence
        activity = discord.Activity(type=discord.ActivityType.playing, name="🎁 Managing Lootboxes")
        await self.change_presence(activity=activity)
    
    async def on_guild_join(self, guild):
        """Handle joining a new guild"""
        logger.info(f"🏰 Joined guild: {guild.name} (ID: {guild.id})")
        
        # Sync commands to new guild
        try:
            await self.tree.sync(guild=guild)
            logger.info(f"✅ Synced commands to {guild.name}")
        except Exception as e:
            logger.error(f"❌ Failed to sync commands to {guild.name}: {e}")

# Main execution
async def main():
    """Main function to run the isolated lootbox bot"""
    
    # Get Discord token for lootbox bot
    token = (
        os.environ.get('LOOTBOX_BOT_TOKEN') or
        os.environ.get('DISCORD_BOT_TOKEN') or  
        os.environ.get('MAIN_BOT_TOKEN') or
        os.environ.get('DISCORD_TOKEN')
    )
    
    if not token:
        logger.error("❌ No Discord token found in environment variables")
        logger.error("   Checked: LOOTBOX_BOT_TOKEN, DISCORD_BOT_TOKEN, MAIN_BOT_TOKEN, DISCORD_TOKEN")
        return
    
    # Create and run the bot
    bot = IsolatedLootboxBot()
    
    try:
        logger.info("🚀 Starting Isolated Lootbox Bot...")
        await bot.start(token)
    except discord.LoginFailure:
        logger.error("❌ Invalid Discord token")
    except Exception as e:
        logger.error(f"❌ Error running bot: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if not bot.is_closed():
            await bot.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Bot stopped by user")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")