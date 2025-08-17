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
        self.last_rsi_comm_link_url = None
        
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
    
    async def get_session(self):
        """Get or create aiohttp session"""
        if not self.session or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)
        return self.session
    
    async def scrape_rsi_homepage(self) -> Dict[str, Optional[str]]:
        """Scrape RSI homepage for current title, context, and comm-link URL from first slide"""
        try:
            session = await self.get_session()
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            async with session.get('https://robertsspaceindustries.com/en/', headers=headers) as resp:
                if resp.status == 200:
                    html = await resp.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for the main slider/hero section title (first slide)
                    title_selectors = [
                        '.c-carousel__slide.is-active .c-carousel__headline',
                        '.c-carousel__slide:first-child .c-carousel__headline',
                        '.hero-banner h1',
                        '.slider-item.active h1',
                        '.main-slider h1',
                        '[data-slide="0"] h1',
                        '.carousel-item:first-child h1',
                        '.slide:first-child h1',
                        '.banner-title',
                        '.main-title'
                    ]
                    
                    title = None
                    for selector in title_selectors:
                        element = soup.select_one(selector)
                        if element:
                            title = element.get_text(strip=True)
                            logger.info(f"🎯 Found RSI title: {title}")
                            break
                    
                    # Look for context/description
                    context_selectors = [
                        '.c-carousel__slide.is-active .c-carousel__description',
                        '.c-carousel__slide:first-child .c-carousel__description',
                        '.hero-banner p',
                        '.slider-item.active p',
                        '.main-slider p',
                        '[data-slide="0"] p',
                        '.carousel-item:first-child p',
                        '.slide:first-child p',
                        '.banner-description',
                        '.main-description'
                    ]
                    
                    context = None
                    for selector in context_selectors:
                        element = soup.select_one(selector)
                        if element:
                            context = element.get_text(strip=True)
                            logger.info(f"🎯 Found RSI context: {context}")
                            break
                    
                    # Look for comm-link URL from first slide
                    comm_link_selectors = [
                        '.c-carousel__slide.is-active a[href*="comm-link"]',
                        '.c-carousel__slide:first-child a[href*="comm-link"]',
                        '.hero-banner a[href*="comm-link"]',
                        '.slider-item.active a[href*="comm-link"]',
                        '.main-slider a[href*="comm-link"]',
                        '[data-slide="0"] a[href*="comm-link"]',
                        '.carousel-item:first-child a[href*="comm-link"]',
                        '.slide:first-child a[href*="comm-link"]',
                        'a[href*="comm-link"]'  # Fallback to any comm-link
                    ]
                    
                    comm_link_url = None
                    for selector in comm_link_selectors:
                        element = soup.select_one(selector)
                        if element and element.get('href'):
                            href = element.get('href')
                            # Ensure it's a full URL
                            if href.startswith('/'):
                                comm_link_url = f"https://robertsspaceindustries.com{href}"
                            elif href.startswith('http'):
                                comm_link_url = href
                            else:
                                comm_link_url = f"https://robertsspaceindustries.com/{href}"
                            logger.info(f"🎯 Found RSI comm-link URL: {comm_link_url}")
                            break
                    
                    # Fallback values if nothing found
                    if not title:
                        title = "Alpha 4.3: Dark Territory"
                        logger.warning("Using fallback title")
                    
                    if not context:
                        context = "What Secrets Lie Beneath?"
                        logger.warning("Using fallback context")
                    
                    if not comm_link_url:
                        comm_link_url = "https://robertsspaceindustries.com/en/comm-link/transmission/20709-Alpha-43-Dark-Territory"
                        logger.warning("Using fallback comm-link URL")
                    
                    return {
                        'title': title,
                        'context': context,
                        'comm_link_url': comm_link_url
                    }
                    
        except Exception as e:
            logger.error(f"❌ Error scraping RSI homepage: {e}")
            
        # Return fallback values on error
        return {
            'title': "Alpha 4.3: Dark Territory",
            'context': "What Secrets Lie Beneath?",
            'comm_link_url': "https://robertsspaceindustries.com/en/comm-link/transmission/20709-Alpha-43-Dark-Territory"
        }
    
    async def update_scbot_panel(self, title: str, context: str, comm_link_url: str) -> bool:
        """Update the SCBot panel with new information"""
        try:
            channel = self.get_channel(self.scbot_channel_id)
            if not channel:
                logger.error(f"❌ Could not find channel {self.scbot_channel_id}")
                return False
            
            message = await channel.fetch_message(self.scbot_message_id)
            if not message:
                logger.error(f"❌ Could not find message {self.scbot_message_id}")
                return False
            
            # Create updated embed
            embed = discord.Embed(color=0xFFD700, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")
            embed.add_field(
                name="**ORG Requirements:**",
                value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:spectrum:1406373266754375760> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
                inline=False
            )
            
            # Add current event information
            embed.add_field(
                name='🌌 **Current Star Citizen Event**',
                value=f"🚀 **{title}**\n**{context}**\n[📺 Watch Trailer](https://www.youtube.com/watch?v=MCJlD2Meuek) • [📰 Comm-Link]({comm_link_url})",
                inline=False
            )
            
            # Set images - keep large image constant as requested
            embed.set_image(url=self.large_image_url)
            embed.set_thumbnail(url="https://i.ibb.co/wF5tpCgv/0-CIGLOL-1.jpg")
            
            # Create custom view with dynamic comm-link button
            try:
                class DynamicSCBotView(discord.ui.View):
                    def __init__(self, comm_link_url: str):
                        super().__init__(timeout=None)
                        
                        # Add Connect button for verification
                        connect_button = discord.ui.Button(
                            label='Connect', 
                            style=discord.ButtonStyle.primary, 
                            emoji='<:0connect:1403284436996460614>',
                            custom_id='scbot_connect'
                        )
                        self.add_item(connect_button)
                        
                        # Add dynamic Comm Link button
                        link_button = discord.ui.Button(
                            label='Comm Link', 
                            style=discord.ButtonStyle.link, 
                            url=comm_link_url
                        )
                        self.add_item(link_button)
                
                view = DynamicSCBotView(comm_link_url)
                await message.edit(embed=embed, view=view)
            except Exception as e:
                logger.warning(f"Could not create dynamic view: {e}, updating embed only")
                await message.edit(embed=embed)
            
            logger.info(f"✅ Updated SCBot panel: {title} | {context}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error updating SCBot panel: {e}")
            return False
    
    async def check_rsi_updates(self):
        """Check for RSI homepage updates and update panel if needed"""
        logger.info("🔄 Checking for RSI homepage updates...")
        
        # Scrape current RSI data
        rsi_data = await self.scrape_rsi_homepage()
        current_title = rsi_data['title']
        current_context = rsi_data['context']
        current_comm_link_url = rsi_data['comm_link_url']
        
        # Check if anything changed
        title_changed = current_title != self.last_rsi_title
        context_changed = current_context != self.last_rsi_context
        comm_link_changed = current_comm_link_url != self.last_rsi_comm_link_url
        
        if title_changed or context_changed or comm_link_changed:
            logger.info(f"📝 RSI content changed:")
            if title_changed:
                logger.info(f"  Title: '{self.last_rsi_title}' → '{current_title}'")
            if context_changed:
                logger.info(f"  Context: '{self.last_rsi_context}' → '{current_context}'")
            if comm_link_changed:
                logger.info(f"  Comm-Link URL: '{self.last_rsi_comm_link_url}' → '{current_comm_link_url}'")
            
            # Update the panel
            success = await self.update_scbot_panel(current_title, current_context, current_comm_link_url)
            if success:
                self.last_rsi_title = current_title
                self.last_rsi_context = current_context
                self.last_rsi_comm_link_url = current_comm_link_url
                logger.info("✅ SCBot panel updated successfully")
            else:
                logger.error("❌ Failed to update SCBot panel")
        else:
            logger.info("📊 No changes detected in RSI homepage")
    
    async def start_rsi_monitoring(self):
        """Start RSI homepage monitoring loop"""
        await self.wait_until_ready()
        logger.info("🌌 Starting RSI homepage monitoring for SCBot panel...")
        
        # Initial check
        await self.check_rsi_updates()
        
        # Monitor every 30 minutes
        while not self.is_closed():
            try:
                await asyncio.sleep(1800)  # 30 minutes
                await self.check_rsi_updates()
            except Exception as e:
                logger.error(f"❌ Error in RSI monitoring loop: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error

    async def close(self):
        """Cleanup when bot shuts down"""
        if self.session and not self.session.closed:
            await self.session.close()
            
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