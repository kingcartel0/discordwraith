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
from typing import Optional, Dict, List
import json
import base64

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
    
    @discord.app_commands.command(name="ship", description="Browse Star Citizen ships from the pledge store with manufacturer logos and galleries")
    @discord.app_commands.describe(ship_name="Optional: Search for a specific ship by name")
    async def ship_command(self, ctx, ship_name: str = None):
        """Comprehensive ship browser with manufacturer selection and image galleries"""
        await ctx.response.defer()
        
        try:
            if ship_name:
                # Search for specific ship
                ship_data = await self.get_ship_details(ship_name)
                if ship_data:
                    await self.display_ship_details(ctx, ship_data)
                else:
                    await ctx.followup.send(f"❌ Ship '{ship_name}' not found in the database.")
            else:
                # Show manufacturer selection
                await self.show_manufacturer_selection(ctx)
                
        except Exception as e:
            logger.error(f"❌ Error in ship command: {e}")
            await ctx.followup.send(f"❌ Error accessing ship data: {str(e)}")
    
    async def get_starcitizen_api_data(self, endpoint: str) -> Optional[Dict]:
        """Get data from starcitizen-api.com using credentials"""
        try:
            api_key = os.getenv('STARCITIZEN_API_KEY')
            if not api_key:
                logger.warning("⚠️ STARCITIZEN_API_KEY not found")
                return None
            
            session = await self.bot.get_session()
            url = f"https://api.starcitizen-api.com/{api_key}/v1/{endpoint}"
            
            headers = {
                'User-Agent': 'CARTEL-Discord-Bot/1.0',
                'Accept': 'application/json'
            }
            
            async with session.get(url, headers=headers) as resp:
                if resp.status == 200:
                    return await resp.json()
                else:
                    logger.warning(f"⚠️ StarCitizen API returned status {resp.status} for {endpoint}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Error fetching from StarCitizen API: {e}")
            return None
    
    async def get_manufacturers(self) -> List[Dict]:
        """Get all ship manufacturers with logos"""
        # Default manufacturers with logos - fallback if API unavailable
        manufacturers = [
            {"name": "Aegis Dynamics", "code": "AEGS", "logo": "https://starcitizen.tools/images/thumb/1/10/Aegis_logo.svg/100px-Aegis_logo.svg.png"},
            {"name": "Anvil Aerospace", "code": "ANVL", "logo": "https://starcitizen.tools/images/thumb/f/f4/Anvil_logo.svg/100px-Anvil_logo.svg.png"},
            {"name": "ARGO Astronautics", "code": "ARGO", "logo": "https://starcitizen.tools/images/thumb/8/80/ARGO_logo.svg/100px-ARGO_logo.svg.png"},
            {"name": "Banu", "code": "BANU", "logo": "https://starcitizen.tools/images/thumb/a/a6/Banu_logo.svg/100px-Banu_logo.svg.png"},
            {"name": "Consolidated Outland", "code": "CNOU", "logo": "https://starcitizen.tools/images/thumb/f/f8/Consolidated_Outland_logo.svg/100px-Consolidated_Outland_logo.svg.png"},
            {"name": "Crusader Industries", "code": "CRSD", "logo": "https://starcitizen.tools/images/thumb/3/3d/Crusader_logo.svg/100px-Crusader_logo.svg.png"},
            {"name": "Drake Interplanetary", "code": "DRAK", "logo": "https://starcitizen.tools/images/thumb/6/69/Drake_logo.svg/100px-Drake_logo.svg.png"},
            {"name": "Esperia", "code": "ESPR", "logo": "https://starcitizen.tools/images/thumb/e/ea/Esperia_logo.svg/100px-Esperia_logo.svg.png"},
            {"name": "MISC", "code": "MISC", "logo": "https://starcitizen.tools/images/thumb/e/e3/MISC_logo.svg/100px-MISC_logo.svg.png"},
            {"name": "Origin Jumpworks", "code": "ORIG", "logo": "https://starcitizen.tools/images/thumb/b/bd/Origin_logo.svg/100px-Origin_logo.svg.png"},
            {"name": "Roberts Space Industries", "code": "RSI", "logo": "https://starcitizen.tools/images/thumb/c/c7/RSI_logo.svg/100px-RSI_logo.svg.png"},
            {"name": "Vanduul", "code": "VNDL", "logo": "https://starcitizen.tools/images/thumb/c/ca/Vanduul_logo.svg/100px-Vanduul_logo.svg.png"},
            {"name": "Xi'an", "code": "XIAN", "logo": "https://starcitizen.tools/images/thumb/6/6a/Xi%27an_logo.svg/100px-Xi%27an_logo.svg.png"}
        ]
        
        # Try to get fresh data from API
        api_data = await self.get_starcitizen_api_data("manufacturers")
        if api_data and api_data.get('success') and api_data.get('data'):
            try:
                # Update manufacturers with API data if available
                api_manufacturers = api_data['data']
                for manufacturer in manufacturers:
                    for api_mfr in api_manufacturers:
                        if api_mfr.get('code') == manufacturer['code']:
                            manufacturer.update(api_mfr)
                            break
            except Exception as e:
                logger.warning(f"⚠️ Error processing manufacturer API data: {e}")
        
        return manufacturers
    
    async def get_ships_by_manufacturer(self, manufacturer_code: str) -> List[Dict]:
        """Get ships for a specific manufacturer"""
        # Try API first
        api_data = await self.get_starcitizen_api_data(f"ships/manufacturer/{manufacturer_code}")
        if api_data and api_data.get('success') and api_data.get('data'):
            return api_data['data']
        
        # Fallback ship data for popular manufacturers
        fallback_ships = {
            "AEGS": [
                {"name": "Avenger Titan", "size": "Small", "type": "Multi-role", "price": 70, "concept": False},
                {"name": "Gladius", "size": "Small", "type": "Fighter", "price": 90, "concept": False},
                {"name": "Sabre", "size": "Medium", "type": "Stealth Fighter", "price": 170, "concept": False},
                {"name": "Vanguard Warden", "size": "Heavy", "type": "Heavy Fighter", "price": 260, "concept": False}
            ],
            "ANVL": [
                {"name": "Hornet F7C", "size": "Medium", "type": "Fighter", "price": 110, "concept": False},
                {"name": "Hurricane", "size": "Medium", "type": "Heavy Fighter", "price": 195, "concept": False},
                {"name": "Hawk", "size": "Small", "type": "Bounty Hunter", "price": 100, "concept": False}
            ],
            "ORIG": [
                {"name": "300i", "size": "Small", "type": "Touring", "price": 65, "concept": False},
                {"name": "325a", "size": "Small", "type": "Interdiction", "price": 75, "concept": False},
                {"name": "890 Jump", "size": "Capital", "type": "Luxury Yacht", "price": 950, "concept": False}
            ],
            "RSI": [
                {"name": "Aurora MR", "size": "Small", "type": "Starter", "price": 30, "concept": False},
                {"name": "Constellation Andromeda", "size": "Large", "type": "Multi-crew", "price": 240, "concept": False},
                {"name": "Mantis", "size": "Small", "type": "Interdiction", "price": 150, "concept": False}
            ]
        }
        
        return fallback_ships.get(manufacturer_code, [])
    
    async def get_ship_details(self, ship_name: str) -> Optional[Dict]:
        """Get detailed information for a specific ship"""
        # Try API first
        api_data = await self.get_starcitizen_api_data(f"ships/name/{ship_name.replace(' ', '%20')}")
        if api_data and api_data.get('success') and api_data.get('data'):
            return api_data['data']
        
        return None
    
    async def show_manufacturer_selection(self, ctx):
        """Show manufacturer selection dropdown"""
        manufacturers = await self.get_manufacturers()
        
        embed = discord.Embed(
            title="🚀 Star Citizen Ship Pledge Store",
            description="Select a manufacturer to browse their ships, or search for a specific ship using `/ship ship_name:YourShip`",
            color=0x00B4D8,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(
            name="🏭 Available Manufacturers",
            value=f"Browse ships from {len(manufacturers)} different manufacturers including concept ships, variants, and limited editions.",
            inline=False
        )
        
        embed.add_field(
            name="💰 Features",
            value="• Official pledge store prices\n• High-resolution images\n• Ship specifications\n• CCU upgrade paths\n• Concept ship status",
            inline=True
        )
        
        embed.add_field(
            name="🎨 Gallery",
            value="• Manufacturer logos\n• In-game screenshots\n• Concept art\n• Technical drawings\n• Interior layouts",
            inline=True
        )
        
        embed.set_footer(text="CARTEL Ship Database • Powered by starcitizen-api.com", icon_url="https://robertsspaceindustries.com/favicon.ico")
        embed.set_thumbnail(url="https://i.ibb.co/k635DYBT/000bannersc.jpg")
        
        # Create manufacturer selection view
        view = ManufacturerSelectionView(self, manufacturers)
        await ctx.followup.send(embed=embed, view=view)
    
    async def display_ship_details(self, ctx, ship_data: Dict):
        """Display detailed ship information with image gallery"""
        ship_name = ship_data.get('name', 'Unknown Ship')
        manufacturer = ship_data.get('manufacturer', 'Unknown')
        
        embed = discord.Embed(
            title=f"🚀 {ship_name}",
            description=ship_data.get('description', 'No description available'),
            color=0x00B4D8,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Ship specifications
        if ship_data.get('length'):
            embed.add_field(name="📏 Length", value=f"{ship_data['length']}m", inline=True)
        if ship_data.get('beam'):
            embed.add_field(name="📐 Beam", value=f"{ship_data['beam']}m", inline=True)
        if ship_data.get('height'):
            embed.add_field(name="📐 Height", value=f"{ship_data['height']}m", inline=True)
        
        # Pricing and availability
        if ship_data.get('price'):
            embed.add_field(name="💰 Price", value=f"${ship_data['price']}", inline=True)
        
        concept_status = "🎨 Concept" if ship_data.get('concept', False) else "✅ Flight Ready"
        embed.add_field(name="🚀 Status", value=concept_status, inline=True)
        
        if ship_data.get('type'):
            embed.add_field(name="🎯 Type", value=ship_data['type'], inline=True)
        
        # Set thumbnail if available
        if ship_data.get('images') and len(ship_data['images']) > 0:
            embed.set_image(url=ship_data['images'][0])
        
        embed.set_footer(text=f"Manufactured by {manufacturer} • CARTEL Ship Database", icon_url="https://robertsspaceindustries.com/favicon.ico")
        
        # Create image gallery view if multiple images available
        images = ship_data.get('images', [])
        if len(images) > 1:
            view = ShipGalleryView(ship_data, images)
            await ctx.followup.send(embed=embed, view=view)
        else:
            await ctx.followup.send(embed=embed)


class ManufacturerSelectionView(discord.ui.View):
    """View for selecting ship manufacturers"""
    
    def __init__(self, command_handler, manufacturers: List[Dict]):
        super().__init__(timeout=300)
        self.command_handler = command_handler
        self.manufacturers = manufacturers
        
        # Create manufacturer dropdown
        self.manufacturer_select = ManufacturerSelect(command_handler, manufacturers)
        self.add_item(self.manufacturer_select)


class ManufacturerSelect(discord.ui.Select):
    """Dropdown for selecting manufacturers"""
    
    def __init__(self, command_handler, manufacturers: List[Dict]):
        self.command_handler = command_handler
        self.manufacturers = manufacturers
        
        # Create options for dropdown (max 25)
        options = []
        for mfr in manufacturers[:25]:
            options.append(discord.SelectOption(
                label=mfr['name'],
                value=mfr['code'],
                description=f"Browse {mfr['name']} ships",
                emoji="🏭"
            ))
        
        super().__init__(
            placeholder="Select a manufacturer to browse their ships...",
            options=options,
            min_values=1,
            max_values=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        selected_code = self.values[0]
        manufacturer = next((m for m in self.manufacturers if m['code'] == selected_code), None)
        
        if not manufacturer:
            await interaction.followup.send("❌ Manufacturer not found.", ephemeral=True)
            return
        
        # Get ships for this manufacturer
        ships = await self.command_handler.get_ships_by_manufacturer(selected_code)
        
        if not ships:
            await interaction.followup.send(f"❌ No ships found for {manufacturer['name']}.", ephemeral=True)
            return
        
        # Create ship list embed
        embed = discord.Embed(
            title=f"🏭 {manufacturer['name']} Ships",
            description=f"Browse {len(ships)} ships from {manufacturer['name']}",
            color=0x00B4D8,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Add manufacturer logo if available
        if manufacturer.get('logo'):
            embed.set_thumbnail(url=manufacturer['logo'])
        
        # List ships (max 25 fields)
        for i, ship in enumerate(ships[:25]):
            ship_name = ship.get('name', 'Unknown')
            ship_type = ship.get('type', 'Unknown Type')
            ship_price = f"${ship.get('price', 'TBD')}" if ship.get('price') else "Price TBD"
            concept_status = "🎨" if ship.get('concept', False) else "✅"
            
            embed.add_field(
                name=f"{concept_status} {ship_name}",
                value=f"{ship_type} • {ship_price}",
                inline=True
            )
        
        if len(ships) > 25:
            embed.add_field(
                name="📝 Note",
                value=f"Showing first 25 of {len(ships)} ships",
                inline=False
            )
        
        embed.set_footer(text=f"{manufacturer['name']} • CARTEL Ship Database", icon_url="https://robertsspaceindustries.com/favicon.ico")
        
        # Create ship selection view
        view = ShipSelectionView(self.command_handler, ships[:25], manufacturer)
        await interaction.followup.send(embed=embed, view=view)


class ShipSelectionView(discord.ui.View):
    """View for selecting specific ships"""
    
    def __init__(self, command_handler, ships: List[Dict], manufacturer: Dict):
        super().__init__(timeout=300)
        self.command_handler = command_handler
        self.ships = ships
        self.manufacturer = manufacturer
        
        # Create ship dropdown
        self.ship_select = ShipSelect(command_handler, ships, manufacturer)
        self.add_item(self.ship_select)


class ShipSelect(discord.ui.Select):
    """Dropdown for selecting specific ships"""
    
    def __init__(self, command_handler, ships: List[Dict], manufacturer: Dict):
        self.command_handler = command_handler
        self.ships = ships
        self.manufacturer = manufacturer
        
        # Create options for dropdown
        options = []
        for ship in ships[:25]:
            ship_name = ship.get('name', 'Unknown')
            ship_type = ship.get('type', 'Unknown Type')
            ship_price = f"${ship.get('price')}" if ship.get('price') else "TBD"
            concept_emoji = "🎨" if ship.get('concept', False) else "🚀"
            
            options.append(discord.SelectOption(
                label=ship_name,
                value=ship_name,
                description=f"{ship_type} • {ship_price}",
                emoji=concept_emoji
            ))
        
        super().__init__(
            placeholder="Select a ship to view details...",
            options=options,
            min_values=1,
            max_values=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        selected_ship_name = self.values[0]
        ship_data = next((s for s in self.ships if s.get('name') == selected_ship_name), None)
        
        if not ship_data:
            await interaction.followup.send("❌ Ship not found.", ephemeral=True)
            return
        
        # Try to get detailed ship data from API
        detailed_ship = await self.command_handler.get_ship_details(selected_ship_name)
        if detailed_ship:
            ship_data = detailed_ship
        
        # Create detailed ship embed
        await self.display_detailed_ship(interaction, ship_data)
    
    async def display_detailed_ship(self, interaction, ship_data: Dict):
        """Display detailed ship information"""
        ship_name = ship_data.get('name', 'Unknown Ship')
        manufacturer = self.manufacturer['name']
        
        embed = discord.Embed(
            title=f"🚀 {ship_name}",
            description=ship_data.get('description', 'A magnificent vessel from the stars.'),
            color=0x00B4D8,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Ship specifications
        specs_text = ""
        if ship_data.get('length'):
            specs_text += f"📏 **Length:** {ship_data['length']}m\n"
        if ship_data.get('beam'):
            specs_text += f"📐 **Beam:** {ship_data['beam']}m\n"
        if ship_data.get('height'):
            specs_text += f"📐 **Height:** {ship_data['height']}m\n"
        if ship_data.get('mass'):
            specs_text += f"⚖️ **Mass:** {ship_data['mass']:,} kg\n"
        
        if specs_text:
            embed.add_field(name="📊 Specifications", value=specs_text, inline=True)
        
        # Pricing and status
        status_text = ""
        if ship_data.get('price'):
            status_text += f"💰 **Price:** ${ship_data['price']}\n"
        
        concept_status = "🎨 Concept Ship" if ship_data.get('concept', False) else "✅ Flight Ready"
        status_text += f"🚀 **Status:** {concept_status}\n"
        
        if ship_data.get('type'):
            status_text += f"🎯 **Type:** {ship_data['type']}\n"
        
        if ship_data.get('size'):
            status_text += f"📦 **Size:** {ship_data['size']}\n"
        
        embed.add_field(name="🏷️ Details", value=status_text, inline=True)
        
        # Performance specs if available
        performance_text = ""
        if ship_data.get('max_speed'):
            performance_text += f"🏃 **Max Speed:** {ship_data['max_speed']} m/s\n"
        if ship_data.get('crew'):
            performance_text += f"👥 **Crew:** {ship_data['crew']}\n"
        if ship_data.get('cargo'):
            performance_text += f"📦 **Cargo:** {ship_data['cargo']} SCU\n"
        
        if performance_text:
            embed.add_field(name="⚡ Performance", value=performance_text, inline=True)
        
        # Set manufacturer logo as thumbnail
        if self.manufacturer.get('logo'):
            embed.set_thumbnail(url=self.manufacturer['logo'])
        
        # Set main ship image
        ship_images = ship_data.get('images', [])
        if ship_images:
            embed.set_image(url=ship_images[0])
        
        embed.set_footer(text=f"Manufactured by {manufacturer} • CARTEL Ship Database", icon_url="https://robertsspaceindustries.com/favicon.ico")
        
        # Create gallery view if multiple images
        if len(ship_images) > 1:
            view = ShipGalleryView(ship_data, ship_images)
            await interaction.followup.send(embed=embed, view=view)
        else:
            await interaction.followup.send(embed=embed)


class ShipGalleryView(discord.ui.View):
    """View for browsing ship image gallery"""
    
    def __init__(self, ship_data: Dict, images: List[str]):
        super().__init__(timeout=300)
        self.ship_data = ship_data
        self.images = images
        self.current_index = 0
        
        # Update button states
        self.update_buttons()
    
    def update_buttons(self):
        """Update button states based on current position"""
        self.clear_items()
        
        # Previous button
        prev_button = discord.ui.Button(
            label="◀️ Previous",
            style=discord.ButtonStyle.secondary,
            disabled=self.current_index == 0
        )
        prev_button.callback = self.previous_image
        self.add_item(prev_button)
        
        # Image counter
        counter_button = discord.ui.Button(
            label=f"{self.current_index + 1}/{len(self.images)}",
            style=discord.ButtonStyle.secondary,
            disabled=True
        )
        self.add_item(counter_button)
        
        # Next button
        next_button = discord.ui.Button(
            label="Next ▶️",
            style=discord.ButtonStyle.secondary,
            disabled=self.current_index >= len(self.images) - 1
        )
        next_button.callback = self.next_image
        self.add_item(next_button)
        
        # Pledge store button
        if self.ship_data.get('pledge_url'):
            pledge_button = discord.ui.Button(
                label="🛒 View in Pledge Store",
                style=discord.ButtonStyle.link,
                url=self.ship_data['pledge_url']
            )
            self.add_item(pledge_button)
    
    async def previous_image(self, interaction: discord.Interaction):
        """Navigate to previous image"""
        if self.current_index > 0:
            self.current_index -= 1
            await self.update_embed(interaction)
    
    async def next_image(self, interaction: discord.Interaction):
        """Navigate to next image"""
        if self.current_index < len(self.images) - 1:
            self.current_index += 1
            await self.update_embed(interaction)
    
    async def update_embed(self, interaction: discord.Interaction):
        """Update embed with current image"""
        embed = interaction.message.embeds[0].copy()
        embed.set_image(url=self.images[self.current_index])
        
        # Update button states
        self.update_buttons()
        
        await interaction.response.edit_message(embed=embed, view=self)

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