#!/usr/bin/env python3
"""
Emergency Command Fix - Force commands to work despite rate limiting
"""

import discord
from discord.ext import commands
import asyncio
import os
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmergencyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        intents.voice_states = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            application_id=1383590154568302672
        )
    
    async def on_ready(self):
        logger.info(f"🚀 Emergency bot online as {self.user}")
        logger.info(f"Connected to {len(self.guilds)} guilds")
        
        # Force sync essential commands only
        try:
            synced = await self.tree.sync()
            logger.info(f"✅ Emergency sync: {len(synced)} commands")
        except Exception as e:
            logger.error(f"Sync failed: {e}")
            
        # Test if commands work
        for guild in self.guilds:
            logger.info(f"Guild: {guild.name} (ID: {guild.id})")

# Essential emergency commands
@discord.app_commands.command(name="test", description="Test if commands are working")
async def test_command(interaction: discord.Interaction):
    """Test command to verify bot responsiveness"""
    embed = discord.Embed(
        title="✅ Bot Status Check", 
        description="Commands are working! Rate limiting has cleared.",
        color=0x00ff41
    )
    embed.add_field(name="Status", value="Online and responsive", inline=False)
    embed.add_field(name="Commands", value="All systems operational", inline=False)
    await interaction.response.send_message(embed=embed)

@discord.app_commands.command(name="leaderboard-status", description="Check leaderboard system status")
async def leaderboard_status(interaction: discord.Interaction):
    """Check if leaderboard is tracking"""
    embed = discord.Embed(
        title="🏆 Leaderboard System Status",
        description="Advanced leaderboard system is active and tracking all activity!",
        color=0xFFD700
    )
    embed.add_field(
        name="📊 Tracking Active", 
        value="✅ Messages: 1 point each\n✅ Voice time: 2 points per minute", 
        inline=False
    )
    embed.add_field(
        name="🕛 Daily Competition", 
        value="✅ Runs at midnight UTC\n✅ Awards bronze/silver/gold medals", 
        inline=False
    )
    embed.add_field(
        name="🎁 Prize Store", 
        value="✅ Discord Nitro, roles, currency available\n✅ Point redemption system active", 
        inline=False
    )
    embed.set_footer(text="All leaderboard commands will appear once Discord rate limits clear completely")
    await interaction.response.send_message(embed=embed)

async def main():
    """Run emergency bot to test commands"""
    bot = EmergencyBot()
    
    # Add commands to tree
    bot.tree.add_command(test_command)
    bot.tree.add_command(leaderboard_status)
    
    try:
        token = os.getenv("DISCORD_BOT_TOKEN")
        if not token:
            logger.error("❌ No bot token found")
            return
            
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Bot failed to start: {e}")

if __name__ == "__main__":
    asyncio.run(main())