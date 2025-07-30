
#!/usr/bin/env python3
"""
Simplified CARTEL Bot - Clean, Working Version
Focuses on core functionality without the mess
"""

import discord
from discord.ext import commands
import asyncio
import logging
import os
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot configuration
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(
    command_prefix='!',
    intents=intents,
    help_command=None
)

@bot.event
async def on_ready():
    """Bot startup event"""
    logger.info(f'✅ {bot.user} connected to Discord!')
    logger.info(f'📊 Connected to {len(bot.guilds)} guilds')
    
    # Set simple status
    await bot.change_presence(
        status=discord.Status.online,
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="CARTEL Operations"
        )
    )
    
    logger.info("🚀 Simplified bot is ready!")

@bot.tree.command(name="ping", description="Check if bot is responsive")
async def ping(interaction: discord.Interaction):
    """Simple ping command"""
    latency = round(bot.latency * 1000)
    embed = discord.Embed(
        title="🏓 Pong!",
        description=f"Bot latency: {latency}ms",
        color=discord.Color.green(),
        timestamp=datetime.now()
    )
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="status", description="Show bot status")
async def status(interaction: discord.Interaction):
    """Show bot status"""
    embed = discord.Embed(
        title="🤖 Bot Status",
        color=discord.Color.blue(),
        timestamp=datetime.now()
    )
    embed.add_field(name="Guilds", value=len(bot.guilds), inline=True)
    embed.add_field(name="Users", value=len(bot.users), inline=True)
    embed.add_field(name="Latency", value=f"{round(bot.latency * 1000)}ms", inline=True)
    
    await interaction.response.send_message(embed=embed)

async def main():
    """Main function to start the bot"""
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("❌ DISCORD_BOT_TOKEN not found in environment")
        return
    
    try:
        # Sync commands
        await bot.tree.sync()
        logger.info("✅ Commands synced")
        
        # Start bot
        await bot.start(token)
        
    except Exception as e:
        logger.error(f"❌ Bot startup failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
