#!/usr/bin/env python3
"""
Lootbox System Standalone Workflow
A dedicated workflow for running the lootbox system independently
"""

import discord
from discord.ext import commands
import asyncio
import logging
import os
import sys
from datetime import datetime, timedelta
import signal
import random

# Add utils to path
sys.path.insert(0, '.')

# Import the existing lootbox system
from utils.lootbox_system import LootboxSystem
from utils.lootbox_commands import LootboxCommands
from utils.currency_config import CurrencyConfig
# Database connection will be handled by LootboxSystem

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class LootboxBot(commands.Bot):
    """Dedicated bot for lootbox system management"""
    
    def __init__(self):
        # Set up bot intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        
        super().__init__(
            command_prefix='!lootbox_',
            intents=intents,
            help_command=None
        )
        
        # Initialize systems
        self.lootbox_system = None
        self.lootbox_commands = None
        self.currency_config = None
        # Database connection handled by lootbox system
        self.target_guild_id = 872042429472178208
        self.lifecycle_channel_id = 1328948377810894858
        
        # Monitoring
        self.start_time = datetime.now()
        self.operation_count = 0
        self.error_count = 0
        
        logger.info("🎲 Lootbox System Bot initialized")

    async def setup_hook(self):
        """Set up the bot systems"""
        try:
            logger.info("🔧 Setting up lootbox systems...")
            
            # Database connection handled by lootbox system
            
            # Initialize currency config
            self.currency_config = CurrencyConfig()
            
            # Initialize lootbox system
            self.lootbox_system = LootboxSystem(self)
            
            # Initialize lootbox commands
            self.lootbox_commands = LootboxCommands(self)
            
            # Add lootbox commands to bot
            await self.add_lootbox_commands()
            
            logger.info("✅ Lootbox systems setup completed")
            
        except Exception as e:
            logger.error(f"❌ Setup error: {e}")
            raise

    async def add_lootbox_commands(self):
        """Add lootbox slash commands"""
        try:
            @self.tree.command(name="lootbox", description="Open, manage, or view lootboxes")
            @discord.app_commands.describe(
                action="What to do with lootboxes",
                lootbox_name="Name of the lootbox (for opening)",
                amount="Number of lootboxes to open (default: 1)"
            )
            @discord.app_commands.choices(action=[
                discord.app_commands.Choice(name="Open", value="open"),
                discord.app_commands.Choice(name="List Available", value="list"),
                discord.app_commands.Choice(name="View History", value="history"),
                discord.app_commands.Choice(name="Manage (Admin)", value="manage"),
                discord.app_commands.Choice(name="Prize Cards", value="cards"),
                discord.app_commands.Choice(name="Prize Delivery", value="delivery")
            ])
            async def lootbox_command(
                interaction: discord.Interaction, 
                action: str, 
                lootbox_name: str = None,
                amount: int = 1
            ):
                """Main lootbox command handler"""
                self.operation_count += 1
                
                try:
                    if self.lootbox_commands is None:
                        await interaction.response.send_message(
                            "❌ Lootbox system not initialized", 
                            ephemeral=True
                        )
                        return
                        
                    if action == "open" and amount > 1:
                        await self.lootbox_commands.handle_lootbox_open(interaction, lootbox_name, amount)
                    else:
                        await self.lootbox_commands.lootbox(interaction, action, lootbox_name)
                        
                except Exception as e:
                    self.error_count += 1
                    logger.error(f"❌ Lootbox command error: {e}")
                    
                    try:
                        if not interaction.response.is_done():
                            await interaction.response.send_message(
                                f"❌ An error occurred: {str(e)}", 
                                ephemeral=True
                            )
                        else:
                            await interaction.followup.send(
                                f"❌ An error occurred: {str(e)}", 
                                ephemeral=True
                            )
                    except:
                        pass

            @self.tree.command(name="lootbox_admin", description="Administrative lootbox functions")
            @discord.app_commands.describe(
                action="Administrative action to perform",
                lootbox_name="Name of the lootbox",
                user="Target user for operations"
            )
            @discord.app_commands.choices(action=[
                discord.app_commands.Choice(name="Create Lootbox", value="create"),
                discord.app_commands.Choice(name="Delete Lootbox", value="delete"),
                discord.app_commands.Choice(name="Add Prize", value="add_prize"),
                discord.app_commands.Choice(name="Remove Prize", value="remove_prize"),
                discord.app_commands.Choice(name="View Statistics", value="stats"),
                discord.app_commands.Choice(name="Reset User Limits", value="reset_limits"),
                discord.app_commands.Choice(name="Grant Free Opens", value="grant_opens")
            ])
            async def lootbox_admin_command(
                interaction: discord.Interaction,
                action: str,
                lootbox_name: str = None,
                user: discord.Member = None
            ):
                """Administrative lootbox command handler"""
                self.operation_count += 1
                
                # Check permissions - handle both Member and User types
                if hasattr(interaction.user, 'guild_permissions') and not interaction.user.guild_permissions.administrator:
                    await interaction.response.send_message(
                        "❌ Administrator permissions required",
                        ephemeral=True
                    )
                    return
                
                try:
                    await self.handle_admin_command(interaction, action, lootbox_name, user)
                except Exception as e:
                    self.error_count += 1
                    logger.error(f"❌ Admin command error: {e}")

            @self.tree.command(name="lootbox_status", description="Check lootbox system status")
            async def lootbox_status_command(interaction: discord.Interaction):
                """Show lootbox system status"""
                try:
                    await self.show_system_status(interaction)
                except Exception as e:
                    logger.error(f"❌ Status command error: {e}")

            logger.info("✅ Lootbox commands added successfully")
            
        except Exception as e:
            logger.error(f"❌ Error adding commands: {e}")
            raise

    async def handle_admin_command(self, interaction, action, lootbox_name, user):
        """Handle administrative lootbox commands"""
        await interaction.response.defer(ephemeral=True)
        
        if action == "stats":
            await self.show_lootbox_statistics(interaction)
        elif action == "create":
            await interaction.followup.send(
                "🎲 Lootbox creation requires the full management interface. "
                "Use `/lootbox manage` for the complete creation wizard.",
                ephemeral=True
            )
        elif action == "reset_limits" and user:
            await self.reset_user_limits(interaction, user)
        elif action == "grant_opens" and user and lootbox_name:
            await self.grant_free_opens(interaction, user, lootbox_name)
        else:
            await interaction.followup.send(
                f"❌ Action '{action}' not implemented or missing parameters",
                ephemeral=True
            )

    async def show_lootbox_statistics(self, interaction):
        """Show detailed lootbox system statistics"""
        try:
            # Get guild lootboxes
            lootboxes = []
            if self.lootbox_system:
                lootboxes = await self.lootbox_system.get_guild_lootboxes(interaction.guild_id)
            
            embed = discord.Embed(
                title="🎲 Lootbox System Statistics",
                color=0x00ff00,
                timestamp=datetime.now()
            )
            
            embed.add_field(
                name="📊 System Status",
                value=f"Uptime: {datetime.now() - self.start_time}\n"
                      f"Operations: {self.operation_count}\n"
                      f"Errors: {self.error_count}\n"
                      f"Success Rate: {((self.operation_count - self.error_count) / max(self.operation_count, 1) * 100):.1f}%",
                inline=False
            )
            
            if lootboxes:
                lootbox_info = ""
                for lootbox in lootboxes[:10]:  # Show first 10
                    lootbox_info += f"• {lootbox['name']} - {lootbox['prize_count']} prizes\n"
                
                embed.add_field(
                    name="🎁 Available Lootboxes",
                    value=lootbox_info or "None configured",
                    inline=False
                )
            
            embed.add_field(
                name="⚙️ System Info",
                value=f"Database: {'✅ Connected' if self.lootbox_system else '❌ Disconnected'}\n"
                      f"Cache: {len(getattr(self.lootbox_system, 'cache', {})) if self.lootbox_system else 0} entries\n"
                      f"Cache Cleaning: {'✅ Active' if getattr(self.lootbox_system, 'cache_clean_started', False) else '❌ Inactive'}",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"❌ Stats error: {e}")
            await interaction.followup.send(f"❌ Error retrieving statistics: {e}", ephemeral=True)

    async def reset_user_limits(self, interaction, user):
        """Reset daily limits for a user"""
        try:
            # This would require implementing the reset functionality in the lootbox system
            await interaction.followup.send(
                f"🔄 Daily limits reset for {user.display_name} (feature requires implementation)",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"❌ Reset limits error: {e}")
            await interaction.followup.send(f"❌ Error resetting limits: {e}", ephemeral=True)

    async def grant_free_opens(self, interaction, user, lootbox_name):
        """Grant free lootbox opens to a user"""
        try:
            # This would require implementing the grant functionality in the lootbox system
            await interaction.followup.send(
                f"🎁 Granted free opens of '{lootbox_name}' to {user.display_name} (feature requires implementation)",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"❌ Grant opens error: {e}")
            await interaction.followup.send(f"❌ Error granting opens: {e}", ephemeral=True)

    async def show_system_status(self, interaction):
        """Show comprehensive system status"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            status_embed = discord.Embed(
                title="🎲 Lootbox System Status",
                color=0x00ff00,
                timestamp=datetime.now()
            )
            
            # System health
            uptime = datetime.now() - self.start_time
            status_embed.add_field(
                name="⚡ System Health",
                value=f"Status: 🟢 Online\n"
                      f"Uptime: {uptime}\n"
                      f"Operations: {self.operation_count}\n"
                      f"Errors: {self.error_count}",
                inline=True
            )
            
            # Component status
            components_status = f"🎲 Lootbox System: {'✅' if self.lootbox_system else '❌'}\n"
            components_status += f"💰 Currency Config: {'✅' if self.currency_config else '❌'}\n"
            components_status += f"🗄️ Database: {'✅' if self.lootbox_system else '❌'}\n"
            
            status_embed.add_field(
                name="🔧 Components",
                value=components_status,
                inline=True
            )
            
            # Performance metrics
            if self.operation_count > 0:
                success_rate = ((self.operation_count - self.error_count) / self.operation_count) * 100
                avg_ops_per_hour = self.operation_count / max(uptime.total_seconds() / 3600, 1)
                
                status_embed.add_field(
                    name="📈 Performance",
                    value=f"Success Rate: {success_rate:.1f}%\n"
                          f"Ops/Hour: {avg_ops_per_hour:.1f}\n"
                          f"Next Check: {datetime.now() + timedelta(minutes=5)}",
                    inline=True
                )
            
            status_embed.set_footer(text=f"Lootbox System Workflow v1.0 • Guild: {interaction.guild.name}")
            
            await interaction.followup.send(embed=status_embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"❌ Status display error: {e}")
            await interaction.followup.send(f"❌ Error showing status: {e}", ephemeral=True)

    async def on_ready(self):
        """Bot ready event"""
        logger.info(f"✅ {self.user} connected to Discord")
        logger.info(f"🎯 Monitoring guild: {self.target_guild_id}")
        
        # Sync commands
        try:
            synced = await self.tree.sync()
            logger.info(f"✅ Synced {len(synced)} commands")
        except Exception as e:
            logger.error(f"❌ Command sync error: {e}")
        
        # Send startup notification
        await self.send_startup_notification()
        
        # Start monitoring tasks
        self.loop.create_task(self.monitoring_loop())

    async def send_startup_notification(self):
        """Send startup notification to lifecycle channel"""
        try:
            channel = self.get_channel(self.lifecycle_channel_id)
            if channel:
                embed = discord.Embed(
                    title="🎲 Lootbox System Online",
                    description="Standalone lootbox system workflow is now running",
                    color=0x00ff00,
                    timestamp=datetime.now()
                )
                
                embed.add_field(
                    name="⚡ Status",
                    value="🟢 Online and Ready",
                    inline=True
                )
                
                embed.add_field(
                    name="🎯 Features",
                    value="• Lootbox Opening\n• Prize Management\n• User Statistics\n• Administrative Tools",
                    inline=True
                )
                
                embed.set_footer(text="Lootbox System Workflow v1.0")
                
                await channel.send(embed=embed)
                logger.info("📢 Sent startup notification")
        except Exception as e:
            logger.error(f"❌ Startup notification error: {e}")

    async def monitoring_loop(self):
        """Background monitoring and maintenance"""
        logger.info("🔍 Starting monitoring loop")
        
        while not self.is_closed():
            try:
                await asyncio.sleep(300)  # Check every 5 minutes
                
                # Health check
                if self.lootbox_system and hasattr(self.lootbox_system, 'cache_clean_started') and not self.lootbox_system.cache_clean_started:
                    logger.warning("⚠️ Cache cleaning not started, attempting restart")
                    try:
                        self.lootbox_system.start_cache_cleaning()
                    except Exception as e:
                        logger.error(f"❌ Cache restart error: {e}")
                
                # Log periodic status
                logger.info(f"📊 Operations: {self.operation_count}, Errors: {self.error_count}")
                
            except Exception as e:
                logger.error(f"❌ Monitoring error: {e}")

    async def on_error(self, event, *args, **kwargs):
        """Handle bot errors"""
        self.error_count += 1
        logger.error(f"❌ Bot error in {event}: {args}, {kwargs}")

    async def close(self):
        """Clean shutdown"""
        logger.info("🛑 Shutting down lootbox system...")
        
        try:
            if self.lootbox_system and hasattr(self.lootbox_system, 'cleanup'):
                await self.lootbox_system.cleanup()
        except Exception as e:
            logger.error(f"❌ Cleanup error: {e}")
        
        await super().close()
        logger.info("✅ Lootbox system shutdown complete")

# Signal handlers for graceful shutdown
def signal_handler(signum, frame):
    logger.info(f"🛑 Received signal {signum}, shutting down...")
    if bot:
        asyncio.create_task(bot.close())

# Main execution
if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    # Check for Discord token
    token = os.environ.get('DISCORD_TOKEN')
    if not token:
        logger.error("❌ DISCORD_TOKEN not found in environment variables")
        sys.exit(1)
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create and run bot
    bot = LootboxBot()
    
    try:
        logger.info("🚀 Starting Lootbox System Workflow...")
        bot.run(token)
    except KeyboardInterrupt:
        logger.info("🛑 Keyboard interrupt received")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
    finally:
        logger.info("✅ Lootbox System Workflow stopped")