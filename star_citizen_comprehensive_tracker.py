#!/usr/bin/env python3
"""
Comprehensive Star Citizen Update Tracker - Standalone Workflow
- Monitors ALL Star Citizen updates every 5 minutes
- AI-enhanced processing with OpenAI, Gemini, Anthropic, Groq, Together
- Comprehensive data sources: Wiki API, starcitizen-api.com, DeveloperTracker, RSI APIs
- Live PTU/LIVE/EPTU status updates with Discord timestamps
- Developer posts with RSI avatars and handles
- Comm-link posts with AI summarization
- Ship tracking, CCU updates, price changes
- Store item tracking and roadmap updates
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging
import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from utils.comprehensive_sc_monitor import ComprehensiveSCMonitor
import traceback
import aiohttp
from bs4 import BeautifulSoup
from typing import Optional, Dict

load_dotenv()

# Initialize Sentry monitoring
from utils.sentry_config import init_sentry, capture_workflow_exception, add_breadcrumb
init_sentry("Star Citizen Update Tracker")

# Initialize DataDog monitoring
from utils.datadog_config import init_datadog
datadog_monitor = init_datadog("Star Citizen Update Tracker")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class StarCitizenTracker(commands.Bot):
    """Star Citizen Update Tracker Bot"""
    
    def __init__(self):
        # Discord bot intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        super().__init__(
            command_prefix='sc!',
            intents=intents,
            help_command=None
        )
        
        # Initialize comprehensive Star Citizen monitor
        self.sc_monitor = None
        
        # SCBot panel configuration
        self.scbot_channel_id = 1383191739010908270
        self.scbot_message_id = 1405087414753558598
        self.large_image_url = "https://i.ibb.co/tTzCYvDF/0veni123.jpg"
        
        # RSI homepage tracking
        self.session = None
        self.last_rsi_title = None
        self.last_rsi_context = None
        
    async def setup_hook(self):
        """Setup hook called when bot starts"""
        logger.info("🚀 Setting up Star Citizen Update Tracker...")
        
        # Initialize comprehensive SC monitor
        self.sc_monitor = ComprehensiveSCMonitor(self)
        
        # Start comprehensive monitoring
        self.sc_monitor.start_monitoring()
        
        # Start RSI homepage monitoring for SCBot panel
        self.loop.create_task(self.start_rsi_monitoring())
        
        logger.info("✅ Star Citizen Update Tracker setup complete")
    
    async def on_ready(self):
        """Called when bot is ready"""
        logger.info(f"🚀 Star Citizen Tracker connected as {self.user}")
        logger.info(f"📊 Connected to {len(self.guilds)} guilds")
        
        # Set bot status
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="Star Citizen Updates • Every 5 Minutes"
            ),
            status=discord.Status.online
        )
        
        logger.info("✅ Bot status set and monitoring started")
    
    async def on_error(self, event, *args, **kwargs):
        """Handle errors"""
        logger.error(f"❌ Error in {event}: {traceback.format_exc()}")
    
    async def close(self):
        """Cleanup when bot shuts down"""
        if self.sc_monitor:
            self.sc_monitor.stop_monitoring()
            await self.sc_monitor.close_session()
        await super().close()

# Add slash commands for manual testing
class SCCommands(commands.Cog):
    """Star Citizen command functions"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @discord.app_commands.command(name="send_sc_updates", description="Manually trigger Star Citizen updates")
    async def send_sc_updates(self, ctx):
        """Manually send comprehensive Star Citizen updates"""
        await ctx.response.defer()
        
        try:
            logger.info(f"🔄 Manual SC updates triggered by {ctx.author}")
            
            if not self.bot.sc_monitor:
                await ctx.followup.send("❌ Star Citizen monitor not initialized")
                return
            
            # Force immediate comprehensive monitoring cycle
            await self.bot.sc_monitor.comprehensive_monitoring_cycle()
            
            embed = discord.Embed(
                title="✅ Star Citizen Updates Sent",
                description="Comprehensive Star Citizen updates have been sent to the updates channel.\n\n**Note:** Using fallback data when APIs are unavailable.",
                color=0x00ff00,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="📊 Data Sources",
                value="• Star Citizen Wiki API\n• starcitizen-api.com\n• DeveloperTracker.com\n• RSI Official APIs",
                inline=True
            )
            
            embed.add_field(
                name="🤖 AI Enhancement",
                value="• OpenAI GPT-4o\n• Anthropic Claude\n• Google Gemini\n• Groq Llama\n• Together AI",
                inline=True
            )
            
            embed.add_field(
                name="🔄 Monitoring",
                value="• Every 5 minutes\n• Version updates\n• Ship changes\n• Dev posts\n• Comm-links",
                inline=True
            )
            
            embed.set_footer(text="Star Citizen Comprehensive Tracker", icon_url="https://robertsspaceindustries.com/favicon.ico")
            
            await ctx.followup.send(embed=embed)
            
            logger.info("✅ Manual SC updates completed")
            
        except Exception as e:
            logger.error(f"❌ Error in manual SC updates: {e}")
            await ctx.followup.send(f"❌ Error sending updates: {str(e)}")
    
    @discord.app_commands.command(name="sc_status", description="Check Star Citizen tracker status")
    async def sc_status(self, ctx):
        """Check tracker status and statistics"""
        await ctx.response.defer()
        
        try:
            embed = discord.Embed(
                title="📊 Star Citizen Tracker Status",
                color=0x0099ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Check if monitoring is active
            if self.bot.sc_monitor and self.bot.sc_monitor.monitoring_task:
                status = "🟢 Active" if not self.bot.sc_monitor.monitoring_task.done() else "🔴 Stopped"
            else:
                status = "🔴 Not Started"
            
            embed.add_field(
                name="🔄 Monitoring Status",
                value=status,
                inline=True
            )
            
            embed.add_field(
                name="⏱️ Update Interval",
                value="5 minutes",
                inline=True
            )
            
            # Count monitoring sources
            total_sources = len(self.bot.sc_monitor.github_repos) + len(self.bot.sc_monitor.api_endpoints) if self.bot.sc_monitor else 0
            embed.add_field(
                name="📡 Data Sources",
                value=f"{total_sources} sources monitored",
                inline=True
            )
            
            embed.add_field(
                name="🔄 GitHub Repos",
                value=f"{len(self.bot.sc_monitor.github_repos)}/4 monitored" if self.bot.sc_monitor else "❌ Not initialized",
                inline=True
            )
            
            embed.add_field(
                name="📝 Database",
                value="✅ Connected" if self.bot.sc_monitor and self.bot.sc_monitor.get_db_connection() else "❌ Disconnected",
                inline=True
            )
            
            embed.add_field(
                name="📍 Update Channel",
                value=f"<#{self.bot.sc_monitor.updates_channel_id}>",
                inline=True
            )
            
            embed.set_footer(text="Star Citizen Comprehensive Tracker")
            
            await ctx.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"❌ Error checking status: {e}")
            await ctx.followup.send(f"❌ Error checking status: {str(e)}")

async def main():
    """Main function to run the tracker"""
    logger.info("🚀 Starting Star Citizen Comprehensive Tracker...")
    
    # Check for required environment variables
    bot_token = os.getenv('DISCORD_BOT_TOKEN') or os.getenv('DISCORD_TOKEN')
    if not bot_token:
        logger.error("❌ Bot token not configured")
        return
    
    logger.info(f"✅ Using bot token (length: {len(bot_token)})")
    
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        logger.error("❌ DATABASE_URL not found in environment variables")
        return
    
    # Check for AI API keys
    ai_keys = {
        'OpenAI': os.getenv('OPENAI_API_KEY'),
        'Gemini': os.getenv('GOOGLE_API_KEY'),
        'Anthropic': os.getenv('ANTHROPIC_API_KEY'),
        'Groq': os.getenv('GROQ_API_KEY'),
        'Together': os.getenv('TOGETHER_API_KEY')
    }
    
    available_ai = [name for name, key in ai_keys.items() if key]
    logger.info(f"🤖 Available AI clients: {', '.join(available_ai)}")
    
    # Create and start bot
    bot = StarCitizenTracker()
    
    # Add commands
    await bot.add_cog(SCCommands(bot))
    
    try:
        # Start the bot
        await bot.start(bot_token)
    except KeyboardInterrupt:
        logger.info("👋 Shutting down Star Citizen Tracker...")
        await bot.close()
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        await bot.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Star Citizen Tracker shutdown complete")
    except Exception as e:
        logger.error(f"❌ Fatal startup error: {e}")