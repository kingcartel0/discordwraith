#!/usr/bin/env python3
"""
Sync script for actual bot.py slash commands
This script syncs the commands that are actually implemented in bot.py
"""

import asyncio
import discord
from discord.ext import commands
from discord import app_commands
import os
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get Discord token
DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
if not DISCORD_BOT_TOKEN:
    raise ValueError("DISCORD_BOT_TOKEN environment variable is required")

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

class ActualBotCommandSync(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix='!', intents=intents)

    async def setup_hook(self):
        """Called when the bot is starting up"""
        logger.info("🚀 Setting up actual bot commands...")
        await self.register_actual_commands()
        
    async def register_actual_commands(self):
        """Register the exact commands that are in bot.py"""
        
        # Star Citizen Commands
        @self.tree.command(name="verify", description="🚀 Verify your Star Citizen account with RSI handle")
        @app_commands.describe(handle="Your RSI handle/username")
        async def verify_command(interaction: discord.Interaction, handle: str):
            embed = discord.Embed(title="🚀 Star Citizen Verification", description=f"Starting verification for RSI Handle: `{handle}`", color=0x00d4ff)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        @self.tree.command(name="profile", description="👤 View Star Citizen profile information")
        @app_commands.describe(user="User to view profile for (optional)")
        async def profile_command(interaction: discord.Interaction, user: discord.User = None):
            target_user = user or interaction.user
            embed = discord.Embed(title="👤 Star Citizen Profile", description=f"Profile for {target_user.mention}", color=0x00d4ff)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        # Lootbox System
        @self.tree.command(name="lootbox", description="🎁 Advanced lootbox system with AI artwork and 6 rarity tiers")
        @app_commands.describe(
            action="Choose what to do with lootboxes",
            lootbox_name="Specific lootbox to open (optional)",
            amount="Number of boxes to open (1-10)"
        )
        @app_commands.choices(action=[
            app_commands.Choice(name="🎁 Open Lootbox", value="open"),
            app_commands.Choice(name="📋 List Available", value="list"),
            app_commands.Choice(name="📊 View History", value="history"),
            app_commands.Choice(name="⚙️ Admin Panel", value="admin"),
            app_commands.Choice(name="🎨 Prize Gallery", value="gallery")
        ])
        async def lootbox_command(interaction: discord.Interaction, action: app_commands.Choice[str], lootbox_name: str = None, amount: int = 1):
            embed = discord.Embed(title="🎁 Advanced Lootbox System", description=f"Action: {action.name}", color=0x9932cc)
            if lootbox_name:
                embed.add_field(name="Lootbox", value=lootbox_name, inline=True)
            if amount > 1:
                embed.add_field(name="Amount", value=str(amount), inline=True)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        # Casino System
        @self.tree.command(name="casino", description="🎰 Advanced casino with real cryptocurrency and multiple games")
        @app_commands.describe(
            game="Choose a casino game",
            mode="Currency mode for betting"
        )
        @app_commands.choices(
            game=[
                app_commands.Choice(name="🎰 Slots", value="slots"),
                app_commands.Choice(name="🃏 Blackjack", value="blackjack"),
                app_commands.Choice(name="🎲 Dice", value="dice"),
                app_commands.Choice(name="🎯 Roulette", value="roulette"),
                app_commands.Choice(name="💰 Crash", value="crash")
            ],
            mode=[
                app_commands.Choice(name="💰 Fake Currency", value="fake"),
                app_commands.Choice(name="₿ Real Cryptocurrency", value="real")
            ]
        )
        async def casino_command(interaction: discord.Interaction, game: app_commands.Choice[str], mode: app_commands.Choice[str]):
            embed = discord.Embed(title="🎰 Advanced Casino", description=f"Game: {game.name}\nMode: {mode.name}", color=0xff0000)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        # Coinflip System
        @self.tree.command(name="coinflip", description="🪙 Advanced coinflip with player challenges and real crypto")
        @app_commands.describe(
            mode="Currency mode for the coinflip",
            opponent="Challenge another player",
            amount="Amount to bet",
            choice="Your choice (heads/tails)"
        )
        @app_commands.choices(
            mode=[
                app_commands.Choice(name="💰 Fake Currency", value="fake"),
                app_commands.Choice(name="₿ Real Cryptocurrency", value="real")
            ],
            choice=[
                app_commands.Choice(name="🔵 Heads", value="heads"),
                app_commands.Choice(name="🔴 Tails", value="tails")
            ]
        )
        async def coinflip_command(interaction: discord.Interaction, mode: app_commands.Choice[str], opponent: discord.User = None, amount: float = 0, choice: app_commands.Choice[str] = None):
            embed = discord.Embed(title="🪙 Advanced Coinflip", description=f"Mode: {mode.name}", color=0xffd700)
            if opponent:
                embed.add_field(name="Opponent", value=opponent.mention, inline=True)
            if amount > 0:
                embed.add_field(name="Amount", value=str(amount), inline=True)
            if choice:
                embed.add_field(name="Choice", value=choice.name, inline=True)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        # Balance System
        @self.tree.command(name="balance", description="💰 View your cryptocurrency and fake currency balance")
        @app_commands.describe(currency="Currency to check balance for")
        @app_commands.choices(currency=[
            app_commands.Choice(name="💰 Fake Currency", value="fake"),
            app_commands.Choice(name="₿ Bitcoin", value="btc"),
            app_commands.Choice(name="Ξ Ethereum", value="eth")
        ])
        async def balance_command(interaction: discord.Interaction, currency: app_commands.Choice[str] = None):
            curr_name = currency.name if currency else "All Currencies"
            embed = discord.Embed(title="💰 Balance Check", description=f"Checking: {curr_name}", color=0x32cd32)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        # Leaderboard System
        @self.tree.command(name="leaderboard", description="🏆 View server rankings and competitions")
        @app_commands.describe(
            category="Leaderboard category to view",
            timeframe="Time period for rankings"
        )
        @app_commands.choices(
            category=[
                app_commands.Choice(name="🎰 Casino Winnings", value="casino"),
                app_commands.Choice(name="🎁 Lootbox Opens", value="lootbox"),
                app_commands.Choice(name="💰 Total Wealth", value="wealth"),
                app_commands.Choice(name="⭐ Experience Points", value="xp")
            ],
            timeframe=[
                app_commands.Choice(name="📅 Daily", value="daily"),
                app_commands.Choice(name="📅 Weekly", value="weekly"),
                app_commands.Choice(name="📅 Monthly", value="monthly"),
                app_commands.Choice(name="📅 All Time", value="all")
            ]
        )
        async def leaderboard_command(interaction: discord.Interaction, category: app_commands.Choice[str] = None, timeframe: app_commands.Choice[str] = None):
            cat_name = category.name if category else "Total Wealth"
            time_name = timeframe.name if timeframe else "Weekly"
            embed = discord.Embed(title="🏆 Server Rankings", description=f"Category: {cat_name}\nTimeframe: {time_name}", color=0xffd700)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        # Sticky Message System
        @self.tree.command(name="sticky", description="📌 Create a sticky message that reposts automatically")
        @app_commands.describe(message="Message content to make sticky")
        async def sticky_command(interaction: discord.Interaction, message: str):
            embed = discord.Embed(title="📌 Sticky Message", description=f"Created sticky: {message[:50]}...", color=0x0099ff)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        @self.tree.command(name="unsticky", description="🗑️ Remove sticky message from current channel")
        async def unsticky_command(interaction: discord.Interaction):
            embed = discord.Embed(title="🗑️ Unsticky", description="Removed sticky message from this channel", color=0xff6b6b)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        # Ticket System
        @self.tree.command(name="ticket-panel", description="🎫 Create a ticket panel for user support")
        @app_commands.describe(
            title="Panel title",
            description="Panel description",
            require_verification="Require RSI verification"
        )
        async def ticket_panel_command(interaction: discord.Interaction, title: str = "Support Tickets", description: str = "Click to create a support ticket", require_verification: bool = False):
            embed = discord.Embed(title="🎫 Ticket Panel", description=f"Created panel: {title}", color=0x9932cc)
            embed.add_field(name="Description", value=description, inline=False)
            embed.add_field(name="Requires Verification", value=str(require_verification), inline=True)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        # Utility Commands
        @self.tree.command(name="status", description="📊 Check Star Citizen server status")
        async def status_command(interaction: discord.Interaction):
            embed = discord.Embed(title="📊 Star Citizen Status", description="Checking server status...", color=0x00ff00)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        @self.tree.command(name="ping", description="🏓 Check if the bot is responding")
        async def ping_command(interaction: discord.Interaction):
            latency = round(self.latency * 1000)
            embed = discord.Embed(title="🏓 Pong!", description=f"Latency: {latency}ms", color=0x00ff00)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        @self.tree.command(name="help", description="❓ Get help with bot commands and features")
        async def help_command(interaction: discord.Interaction):
            embed = discord.Embed(
                title="🤖 Bot Commands Help",
                description="Here are all available commands:",
                color=0x00ff00
            )
            
            embed.add_field(
                name="🚀 Star Citizen",
                value="`/verify` - Verify RSI account\n`/profile` - View SC profile\n`/status` - Check SC servers",
                inline=False
            )
            
            embed.add_field(
                name="🎰 Gaming",
                value="`/lootbox` - Advanced lootbox system\n`/casino` - Real crypto casino\n`/coinflip` - Challenge players",
                inline=False
            )
            
            embed.add_field(
                name="💰 Economy",
                value="`/balance` - Check balances\n`/leaderboard` - View rankings",
                inline=False
            )
            
            embed.add_field(
                name="🛠️ Utility",
                value="`/sticky` - Sticky messages\n`/ticket-panel` - Support tickets\n`/ping` - Bot latency",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)

        logger.info("✅ All actual bot commands registered successfully")

async def main():
    """Main sync function"""
    bot = ActualBotCommandSync()
    
    try:
        logger.info("🚀 Starting actual bot command sync...")
        await bot.start(DISCORD_BOT_TOKEN)
    except KeyboardInterrupt:
        logger.info("🛑 Sync interrupted by user")
    except Exception as e:
        logger.error(f"❌ Sync error: {e}")
    finally:
        if not bot.is_closed():
            await bot.close()

@bot.event
async def on_ready():
    """Called when bot is ready"""
    logger.info(f"🤖 Connected as {bot.user}")
    logger.info(f"📊 Guilds: {len(bot.guilds)}")
    
    # Count commands
    commands = bot.tree.get_commands()
    logger.info(f"🎯 Commands ready: {len(commands)}")
    
    # Sync commands
    logger.info("🔄 Syncing actual bot commands...")
    try:
        synced = await bot.tree.sync()
        logger.info(f"✅ Successfully synced {len(synced)} commands globally!")
        
        # List synced commands
        logger.info("📋 Actually synced commands:")
        for i, cmd in enumerate(synced, 1):
            logger.info(f"  {i}. /{cmd.name} - {cmd.description}")
        
        logger.info("🎉 ALL ACTUAL BOT COMMANDS NOW AVAILABLE IN DISCORD!")
        
    except Exception as e:
        logger.error(f"❌ Failed to sync commands: {e}")
    
    # Close bot after sync
    await bot.close()

if __name__ == "__main__":
    # Fix the bot reference issue
    bot = ActualBotCommandSync()
    asyncio.run(main())