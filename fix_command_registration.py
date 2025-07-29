#!/usr/bin/env python3
"""
Fix Discord command registration by clearing wrong commands and registering correct ones
"""

import discord
from discord.ext import commands
import os
import asyncio
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")

if not DISCORD_BOT_TOKEN:
    print("❌ DISCORD_BOT_TOKEN not found")
    exit(1)

async def fix_commands():
    """Clear all commands and register the correct ones"""
    
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)
    
    @bot.event
    async def on_ready():
        print(f'✅ Connected as {bot.user}')
        
        try:
            # Clear all existing commands first
            print("🗑️ Clearing all existing commands...")
            bot.tree.clear_commands()
            
            # Define the CORRECT commands
            print("📝 Defining correct commands...")
            
            # Sticky commands
            @bot.tree.command(name="sticky", description="Create a sticky message that reposts automatically")
            async def sticky(interaction: discord.Interaction, message: str):
                await interaction.response.send_message("Sticky command placeholder", ephemeral=True)
            
            @bot.tree.command(name="unsticky", description="Remove sticky message from this channel")
            async def unsticky(interaction: discord.Interaction):
                await interaction.response.send_message("Unsticky command placeholder", ephemeral=True)
            
            @bot.tree.command(name="stickstop", description="Temporarily disable sticky message reposting")
            async def stickstop(interaction: discord.Interaction):
                await interaction.response.send_message("Stickstop command placeholder", ephemeral=True)
            
            @bot.tree.command(name="stickstart", description="Re-enable sticky message reposting")
            async def stickstart(interaction: discord.Interaction):
                await interaction.response.send_message("Stickstart command placeholder", ephemeral=True)
            
            # Ticket commands
            @bot.tree.command(name="ticket-panel", description="Create a ticket panel")
            async def ticket_panel(interaction: discord.Interaction, channel: discord.TextChannel):
                await interaction.response.send_message("Ticket panel command placeholder", ephemeral=True)
            
            @bot.tree.command(name="ticket-config", description="Configure ticket panel settings")
            async def ticket_config(interaction: discord.Interaction):
                await interaction.response.send_message("Ticket config command placeholder", ephemeral=True)
            
            @bot.tree.command(name="ticket-stats", description="View ticket system statistics")
            async def ticket_stats(interaction: discord.Interaction):
                await interaction.response.send_message("Ticket stats command placeholder", ephemeral=True)
            
            # Essential commands
            @bot.tree.command(name="verify", description="Verify your Star Citizen account")
            async def verify(interaction: discord.Interaction, handle: str):
                await interaction.response.send_message("Verify command placeholder", ephemeral=True)
            
            @bot.tree.command(name="status", description="Check bot and server status")
            async def status(interaction: discord.Interaction):
                await interaction.response.send_message("Status command placeholder", ephemeral=True)
            
            @bot.tree.command(name="help", description="Show help information")
            async def help_cmd(interaction: discord.Interaction):
                await interaction.response.send_message("Help command placeholder", ephemeral=True)
            
            @bot.tree.command(name="ping", description="Check bot latency")
            async def ping(interaction: discord.Interaction):
                await interaction.response.send_message("Ping command placeholder", ephemeral=True)
            
            @bot.tree.command(name="botinfo", description="Display bot information")
            async def botinfo(interaction: discord.Interaction):
                await interaction.response.send_message("Botinfo command placeholder", ephemeral=True)
            
            @bot.tree.command(name="lootbox", description="Open a lootbox")
            async def lootbox(interaction: discord.Interaction):
                await interaction.response.send_message("Lootbox command placeholder", ephemeral=True)
            
            @bot.tree.command(name="balance", description="Check your balance")
            async def balance(interaction: discord.Interaction):
                await interaction.response.send_message("Balance command placeholder", ephemeral=True)
            
            @bot.tree.command(name="coinflip", description="Flip a coin")
            async def coinflip(interaction: discord.Interaction, amount: int = None):
                await interaction.response.send_message("Coinflip command placeholder", ephemeral=True)
            
            @bot.tree.command(name="inventory", description="View your inventory")
            async def inventory(interaction: discord.Interaction):
                await interaction.response.send_message("Inventory command placeholder", ephemeral=True)
            
            @bot.tree.command(name="profile", description="View user profile")
            async def profile(interaction: discord.Interaction):
                await interaction.response.send_message("Profile command placeholder", ephemeral=True)
            
            @bot.tree.command(name="leaderboard", description="View leaderboard")
            async def leaderboard(interaction: discord.Interaction):
                await interaction.response.send_message("Leaderboard command placeholder", ephemeral=True)
            
            @bot.tree.command(name="setup", description="Setup bot for this server")
            async def setup(interaction: discord.Interaction):
                await interaction.response.send_message("Setup command placeholder", ephemeral=True)
            
            @bot.tree.command(name="config", description="Configure bot settings")
            async def config(interaction: discord.Interaction):
                await interaction.response.send_message("Config command placeholder", ephemeral=True)
            
            # Sync commands
            print("🔄 Syncing corrected commands to Discord...")
            synced = await bot.tree.sync()
            print(f"✅ Successfully synced {len(synced)} commands!")
            
            print("\n📋 CORRECTED COMMANDS REGISTERED:")
            print("=" * 50)
            
            categories = {
                'Sticky': ['sticky', 'unsticky', 'stickstop', 'stickstart'],
                'Ticket': ['ticket-panel', 'ticket-config', 'ticket-stats'],
                'Essential': ['verify', 'status', 'help', 'ping', 'botinfo', 'lootbox', 'balance', 'coinflip', 'inventory', 'profile', 'leaderboard', 'setup', 'config']
            }
            
            for category, cmds in categories.items():
                print(f"\n🏷️ {category} Commands ({len(cmds)}):")
                for cmd in cmds:
                    print(f"   /{cmd}")
            
            print(f"\n✅ Total: {len(synced)} correct commands now registered")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
        
        await bot.close()

if __name__ == "__main__":
    asyncio.run(fix_commands())