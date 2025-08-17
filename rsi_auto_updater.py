"""
RSI Auto Updater - Automatically updates SCBot panel with latest RSI homepage content
"""

import discord
from discord.ext import commands
import asyncio
import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
import aiohttp
from bs4 import BeautifulSoup

# Initialize Sentry monitoring
from utils.sentry_config import init_sentry, capture_workflow_exception, add_breadcrumb
init_sentry("RSI Auto Updater")

# Initialize DataDog monitoring
from utils.datadog_config import init_datadog, track_database_operation
datadog_monitor = init_datadog("RSI Auto Updater")

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RSIAutoUpdater(commands.Bot):
    """Bot to automatically update SCBot panel with RSI homepage data"""
    
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        super().__init__(command_prefix='!', intents=intents)
        
        # Configuration
        self.scbot_channel_id = 1383191739010908270
        self.scbot_message_id = 1405087414753558598
        self.check_interval = 1800  # 30 minutes
        self.session = None
        
        # Keep the large image constant as requested
        self.large_image_url = "https://i.ibb.co/tTzCYvDF/0veni123.jpg"
        
        # Cache for RSI data
        self.last_title = None
        self.last_context = None
        
    async def get_session(self):
        """Get or create aiohttp session"""
        if not self.session or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)
        return self.session
    
    async def scrape_rsi_homepage(self) -> Dict[str, Optional[str]]:
        """Scrape RSI homepage for current title and context"""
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
                    
                    # Fallback values if nothing found
                    if not title:
                        title = "Alpha 4.3: Dark Territory"
                        logger.warning("Using fallback title")
                    
                    if not context:
                        context = "What Secrets Lie Beneath?"
                        logger.warning("Using fallback context")
                    
                    return {
                        'title': title,
                        'context': context
                    }
                    
        except Exception as e:
            logger.error(f"❌ Error scraping RSI homepage: {e}")
            
        # Return fallback values on error
        return {
            'title': "Alpha 4.3: Dark Territory",
            'context': "What Secrets Lie Beneath?"
        }
    
    async def update_scbot_panel(self, title: str, context: str) -> bool:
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
                value=f"🚀 **{title}**\n**{context}**\n[📺 Watch Trailer](https://www.youtube.com/watch?v=MCJlD2Meuek) • [📰 Comm-Link](https://robertsspaceindustries.com/en/comm-link/transmission/20709-Alpha-43-Dark-Territory)",
                inline=False
            )
            
            # Set images - keep large image constant as requested
            embed.set_image(url=self.large_image_url)
            embed.set_thumbnail(url="https://i.ibb.co/wF5tpCgv/0-CIGLOL-1.jpg")
            
            # Create persistent view for verification buttons
            view = discord.ui.View(timeout=None)
            
            # Add verification button
            verification_button = discord.ui.Button(
                style=discord.ButtonStyle.primary,
                label="Verify RSI Profile",
                emoji="🛡️",
                custom_id="verify_rsi_profile"
            )
            view.add_item(verification_button)
            
            # Update the message
            await message.edit(embed=embed, view=view)
            logger.info(f"✅ Updated SCBot panel: {title} | {context}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error updating SCBot panel: {e}")
            return False
    
    async def check_for_updates(self):
        """Check for RSI homepage updates and update panel if needed"""
        logger.info("🔄 Checking for RSI homepage updates...")
        
        # Scrape current RSI data
        rsi_data = await self.scrape_rsi_homepage()
        current_title = rsi_data['title']
        current_context = rsi_data['context']
        
        # Check if anything changed
        title_changed = current_title != self.last_title
        context_changed = current_context != self.last_context
        
        if title_changed or context_changed:
            logger.info(f"📝 RSI content changed:")
            if title_changed:
                logger.info(f"  Title: '{self.last_title}' → '{current_title}'")
            if context_changed:
                logger.info(f"  Context: '{self.last_context}' → '{current_context}'")
            
            # Update the panel
            success = await self.update_scbot_panel(current_title, current_context)
            if success:
                self.last_title = current_title
                self.last_context = current_context
                logger.info("✅ SCBot panel updated successfully")
            else:
                logger.error("❌ Failed to update SCBot panel")
        else:
            logger.info("📊 No changes detected in RSI homepage")
    
    async def auto_update_loop(self):
        """Main auto-update loop"""
        await self.wait_until_ready()
        logger.info(f"🤖 RSI Auto Updater connected as {self.user}")
        
        # Initial update
        await self.check_for_updates()
        
        # Start periodic checks
        while not self.is_closed():
            try:
                await asyncio.sleep(self.check_interval)
                await self.check_for_updates()
            except Exception as e:
                logger.error(f"❌ Error in auto-update loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error
    
    async def on_ready(self):
        """Bot ready event"""
        logger.info(f"🚀 RSI Auto Updater ready: {self.user}")
        
        # Start the auto-update loop
        self.loop.create_task(self.auto_update_loop())
    
    async def close(self):
        """Clean up on shutdown"""
        if self.session and not self.session.closed:
            await self.session.close()
        await super().close()

# Run the bot
if __name__ == "__main__":
    try:
        # Get Discord token
        discord_token = (
            os.getenv('DISCORD_TOKEN') or 
            os.getenv('DISCORD_BOT_TOKEN') or 
            os.getenv('MAIN_BOT_TOKEN')
        )
        
        if not discord_token:
            logger.error("❌ No Discord token found in environment variables")
            exit(1)
        
        # Create and run bot
        bot = RSIAutoUpdater()
        bot.run(discord_token)
        
    except KeyboardInterrupt:
        logger.info("🔄 RSI Auto Updater stopped")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        capture_workflow_exception("RSI Auto Updater", e, {"fatal": True})