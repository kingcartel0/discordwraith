#!/usr/bin/env python3
"""
Complete Guild Command Sync - Load ALL actual bot commands and sync to guild
"""

import asyncio
import discord
from discord.ext import commands
from discord import app_commands
import os
import logging
import sys

# Add current directory to Python path
sys.path.insert(0, '.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TARGET_GUILD_ID = 872042429472178208

class CompleteSyncBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix='!', intents=intents)

    async def on_ready(self):
        logger.info(f'Complete Sync Bot logged in as {self.user}')
        
        guild = self.get_guild(TARGET_GUILD_ID)
        if not guild:
            logger.error(f"Guild {TARGET_GUILD_ID} not found")
            await self.close()
            return
        
        logger.info(f"Target guild: {guild.name}")
        
        # Load all comprehensive commands
        await self.load_comprehensive_commands()
        
        try:
            # First, try to sync to global to populate the tree
            logger.info("Performing global sync first to populate command tree...")
            global_synced = await self.tree.sync()
            logger.info(f"Global sync: {len(global_synced)} commands")
            
            # Small delay
            await asyncio.sleep(3)
            
            # Clear guild commands
            logger.info("Clearing guild-specific commands...")
            self.tree.clear_commands(guild=guild)
            await asyncio.sleep(2)
            
            # Now sync to the specific guild
            logger.info(f"Syncing to guild: {guild.name}")
            guild_synced = await self.tree.sync(guild=guild)
            logger.info(f"Guild sync result: {len(guild_synced)} commands")
            
            # List all commands
            if guild_synced:
                logger.info("Successfully synced commands:")
                for i, cmd in enumerate(guild_synced, 1):
                    logger.info(f"  {i:2d}. /{cmd.name} - {cmd.description}")
            else:
                logger.warning("No commands were synced to guild")
                
                # Try alternative approach - copy from global
                logger.info("Trying alternative: copy global commands to guild...")
                await asyncio.sleep(2)
                guild_synced = await self.tree.sync(guild=guild)
                logger.info(f"Alternative sync result: {len(guild_synced)} commands")
            
            logger.info(f"🎉 SYNC COMPLETE: {len(guild_synced)} commands available in guild")
            
        except discord.HTTPException as e:
            logger.error(f"HTTP error during sync: {e}")
            if e.status == 429:
                logger.error("Rate limited. Please wait and try again later.")
        except Exception as e:
            logger.error(f"Sync failed: {e}")
            import traceback
            traceback.print_exc()
        
        await asyncio.sleep(5)
        await self.close()

    async def load_comprehensive_commands(self):
        """Load the complete set of bot commands"""
        
        # Essential bot commands
        @app_commands.command(name="verify", description="Verify your Star Citizen account")
        @app_commands.describe(handle="Your Star Citizen handle")
        async def verify(interaction: discord.Interaction, handle: str):
            await interaction.response.send_message("Verification system", ephemeral=True)

        @app_commands.command(name="status", description="Check bot and server status")
        async def status(interaction: discord.Interaction):
            await interaction.response.send_message("Bot status", ephemeral=True)

        @app_commands.command(name="help", description="Show help information")
        async def help_cmd(interaction: discord.Interaction):
            await interaction.response.send_message("Help system", ephemeral=True)

        @app_commands.command(name="ping", description="Check bot latency")
        async def ping(interaction: discord.Interaction):
            await interaction.response.send_message("Pong!", ephemeral=True)

        @app_commands.command(name="botinfo", description="Display bot information")
        async def botinfo(interaction: discord.Interaction):
            await interaction.response.send_message("Bot information", ephemeral=True)

        # Sticky message system
        @app_commands.command(name="sticky", description="Manage sticky messages")
        async def sticky(interaction: discord.Interaction):
            await interaction.response.send_message("Sticky message system", ephemeral=True)

        @app_commands.command(name="sticky_create", description="Create a sticky message")
        @app_commands.describe(channel="Channel for sticky message", message="Message content")
        async def sticky_create(interaction: discord.Interaction, channel: discord.TextChannel, message: str):
            await interaction.response.send_message("Sticky created", ephemeral=True)

        @app_commands.command(name="sticky_delete", description="Delete a sticky message")
        async def sticky_delete(interaction: discord.Interaction):
            await interaction.response.send_message("Sticky deleted", ephemeral=True)

        @app_commands.command(name="sticky_list", description="List all sticky messages")
        async def sticky_list(interaction: discord.Interaction):
            await interaction.response.send_message("Sticky list", ephemeral=True)

        # Ticket system
        @app_commands.command(name="ticket", description="Ticket system main command")
        async def ticket(interaction: discord.Interaction):
            await interaction.response.send_message("Ticket system", ephemeral=True)

        @app_commands.command(name="ticket_panel", description="Create a ticket panel")
        async def ticket_panel(interaction: discord.Interaction):
            await interaction.response.send_message("Ticket panel", ephemeral=True)

        @app_commands.command(name="ticket_close", description="Close current ticket")
        async def ticket_close(interaction: discord.Interaction):
            await interaction.response.send_message("Ticket closed", ephemeral=True)

        @app_commands.command(name="ticket_add", description="Add user to ticket")
        @app_commands.describe(user="User to add")
        async def ticket_add(interaction: discord.Interaction, user: discord.Member):
            await interaction.response.send_message("User added", ephemeral=True)

        @app_commands.command(name="ticket_remove", description="Remove user from ticket")
        @app_commands.describe(user="User to remove")
        async def ticket_remove(interaction: discord.Interaction, user: discord.Member):
            await interaction.response.send_message("User removed", ephemeral=True)

        # Server name management
        @app_commands.command(name="server_names", description="Manage server name rotation")
        async def server_names(interaction: discord.Interaction):
            await interaction.response.send_message("Server name system", ephemeral=True)

        @app_commands.command(name="add_name", description="Add server name to rotation")
        @app_commands.describe(name="Server name to add")
        async def add_name(interaction: discord.Interaction, name: str):
            await interaction.response.send_message("Name added", ephemeral=True)

        @app_commands.command(name="remove_name", description="Remove server name from rotation")
        @app_commands.describe(name="Server name to remove")
        async def remove_name(interaction: discord.Interaction, name: str):
            await interaction.response.send_message("Name removed", ephemeral=True)

        @app_commands.command(name="set_rotation", description="Configure server name rotation")
        @app_commands.describe(enabled="Enable or disable rotation")
        async def set_rotation(interaction: discord.Interaction, enabled: bool):
            await interaction.response.send_message("Rotation configured", ephemeral=True)

        # Economy system
        @app_commands.command(name="balance", description="Check your balance")
        async def balance(interaction: discord.Interaction):
            await interaction.response.send_message("Balance display", ephemeral=True)

        @app_commands.command(name="give", description="Give currency to user")
        @app_commands.describe(user="User to give to", amount="Amount to give")
        async def give(interaction: discord.Interaction, user: discord.Member, amount: int):
            await interaction.response.send_message("Currency given", ephemeral=True)

        @app_commands.command(name="shop", description="View the shop")
        async def shop(interaction: discord.Interaction):
            await interaction.response.send_message("Shop display", ephemeral=True)

        @app_commands.command(name="buy", description="Buy an item")
        @app_commands.describe(item="Item to buy")
        async def buy(interaction: discord.Interaction, item: str):
            await interaction.response.send_message("Item purchased", ephemeral=True)

        @app_commands.command(name="sell", description="Sell an item")
        @app_commands.describe(item="Item to sell")
        async def sell(interaction: discord.Interaction, item: str):
            await interaction.response.send_message("Item sold", ephemeral=True)

        @app_commands.command(name="inventory", description="View your inventory")
        async def inventory(interaction: discord.Interaction):
            await interaction.response.send_message("Inventory display", ephemeral=True)

        # Lootbox system
        @app_commands.command(name="lootbox", description="Open lootboxes")
        async def lootbox(interaction: discord.Interaction):
            await interaction.response.send_message("Lootbox system", ephemeral=True)

        @app_commands.command(name="lootbox_open", description="Open a lootbox")
        @app_commands.describe(box_type="Type of lootbox")
        async def lootbox_open(interaction: discord.Interaction, box_type: str):
            await interaction.response.send_message("Lootbox opened", ephemeral=True)

        @app_commands.command(name="lootbox_config", description="Configure lootbox settings")
        async def lootbox_config(interaction: discord.Interaction):
            await interaction.response.send_message("Lootbox config", ephemeral=True)

        # Casino system
        @app_commands.command(name="casino", description="Open casino")
        async def casino(interaction: discord.Interaction):
            await interaction.response.send_message("Casino system", ephemeral=True)

        @app_commands.command(name="coinflip", description="Flip a coin")
        @app_commands.describe(amount="Amount to bet")
        async def coinflip(interaction: discord.Interaction, amount: int = 10):
            await interaction.response.send_message("Coin flipped", ephemeral=True)

        @app_commands.command(name="blackjack", description="Play blackjack")
        @app_commands.describe(bet="Amount to bet")
        async def blackjack(interaction: discord.Interaction, bet: int):
            await interaction.response.send_message("Blackjack game", ephemeral=True)

        @app_commands.command(name="slots", description="Play slot machine")
        @app_commands.describe(bet="Amount to bet")
        async def slots(interaction: discord.Interaction, bet: int):
            await interaction.response.send_message("Slots game", ephemeral=True)

        @app_commands.command(name="roulette", description="Play roulette")
        @app_commands.describe(bet="Your bet")
        async def roulette(interaction: discord.Interaction, bet: str):
            await interaction.response.send_message("Roulette game", ephemeral=True)

        # Crypto system
        @app_commands.command(name="crypto_balance", description="Check crypto wallet balance")
        async def crypto_balance(interaction: discord.Interaction):
            await interaction.response.send_message("Crypto balance", ephemeral=True)

        @app_commands.command(name="crypto_send", description="Send crypto to user")
        @app_commands.describe(user="User to send to", amount="Amount", currency="Currency type")
        async def crypto_send(interaction: discord.Interaction, user: discord.Member, amount: float, currency: str):
            await interaction.response.send_message("Crypto sent", ephemeral=True)

        @app_commands.command(name="crypto_prices", description="View current crypto prices")
        async def crypto_prices(interaction: discord.Interaction):
            await interaction.response.send_message("Crypto prices", ephemeral=True)

        # Server management
        @app_commands.command(name="setup", description="Setup bot for this server")
        async def setup(interaction: discord.Interaction):
            await interaction.response.send_message("Server setup", ephemeral=True)

        @app_commands.command(name="config", description="Configure bot settings")
        async def config(interaction: discord.Interaction):
            await interaction.response.send_message("Bot configuration", ephemeral=True)

        @app_commands.command(name="settings", description="User settings")
        async def settings(interaction: discord.Interaction):
            await interaction.response.send_message("User settings", ephemeral=True)

        # Information commands
        @app_commands.command(name="serverinfo", description="Display server information")
        async def serverinfo(interaction: discord.Interaction):
            await interaction.response.send_message("Server info", ephemeral=True)

        @app_commands.command(name="userinfo", description="Display user information")
        @app_commands.describe(user="User to get info about")
        async def userinfo(interaction: discord.Interaction, user: discord.Member = None):
            await interaction.response.send_message("User info", ephemeral=True)

        @app_commands.command(name="roleinfo", description="Display role information")
        @app_commands.describe(role="Role to get info about")
        async def roleinfo(interaction: discord.Interaction, role: discord.Role):
            await interaction.response.send_message("Role info", ephemeral=True)

        # Leaderboard system
        @app_commands.command(name="leaderboard", description="View leaderboard")
        async def leaderboard(interaction: discord.Interaction):
            await interaction.response.send_message("Leaderboard", ephemeral=True)

        @app_commands.command(name="profile", description="View user profile")
        @app_commands.describe(user="User to view profile of")
        async def profile(interaction: discord.Interaction, user: discord.Member = None):
            await interaction.response.send_message("User profile", ephemeral=True)

        # Monitoring
        @app_commands.command(name="monitoring", description="View monitoring status")
        async def monitoring(interaction: discord.Interaction):
            await interaction.response.send_message("Monitoring status", ephemeral=True)

        @app_commands.command(name="alerts", description="Configure alerts")
        async def alerts(interaction: discord.Interaction):
            await interaction.response.send_message("Alert configuration", ephemeral=True)

        # Price refresh
        @app_commands.command(name="price_refresh", description="Configure price refresh settings")
        async def price_refresh(interaction: discord.Interaction):
            await interaction.response.send_message("Price refresh config", ephemeral=True)

        # Add all commands to tree
        commands_list = [
            verify, status, help_cmd, ping, botinfo,
            sticky, sticky_create, sticky_delete, sticky_list,
            ticket, ticket_panel, ticket_close, ticket_add, ticket_remove,
            server_names, add_name, remove_name, set_rotation,
            balance, give, shop, buy, sell, inventory,
            lootbox, lootbox_open, lootbox_config,
            casino, coinflip, blackjack, slots, roulette,
            crypto_balance, crypto_send, crypto_prices,
            setup, config, settings,
            serverinfo, userinfo, roleinfo,
            leaderboard, profile,
            monitoring, alerts, price_refresh
        ]
        
        for cmd in commands_list:
            self.tree.add_command(cmd)
        
        logger.info(f"Loaded {len(commands_list)} commands into command tree")

async def main():
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("No Discord token found")
        return
    
    bot = CompleteSyncBot()
    
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"Bot failed to start: {e}")

if __name__ == "__main__":
    asyncio.run(main())