#!/usr/bin/env python3
"""
DJI Product Update Tracker
Monitors DJI official website, news, firmware updates, and new product releases
Sends notifications to specified Discord channel
"""

import discord
import asyncio
import aiohttp
import logging
import os
import json
import requests
from datetime import datetime, timezone
from typing import List, Dict, Optional
import hashlib
import time
from bs4 import BeautifulSoup
import trafilatura

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('dji_tracker.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DJIProductTracker:
    """DJI Product and Update Tracker"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.detected_hashes = set()
        
        # DJI Official Sources
        self.dji_sources = {
            'news': 'https://www.dji.com/newsroom',
            'downloads': 'https://www.dji.com/downloads',
            'support': 'https://www.dji.com/support',
            'enterprise': 'https://enterprise.dji.com/news',
            'forum': 'https://forum.dji.com/forum-139-1.html',
            'developer': 'https://developer.dji.com/news/'
        }
        
        # Product categories to monitor
        self.product_categories = [
            'mavic', 'mini', 'air', 'phantom', 'inspire', 'matrice', 'agras',
            'ronin', 'osmo', 'pocket', 'action', 'fpv', 'avata', 'enterprise'
        ]
        
    async def create_session(self):
        """Create aiohttp session if needed"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()

    async def get_dji_news_updates(self) -> List[Dict]:
        """Get latest DJI news and announcements"""
        updates = []
        
        try:
            await self.create_session()
            
            # Check DJI Newsroom
            async with self.session.get(self.dji_sources['news'], timeout=aiohttp.ClientTimeout(total=30)) as response:
                if response.status == 200:
                    content = await response.text()
                    soup = BeautifulSoup(content, 'html.parser')
                    
                    # Find news articles
                    articles = soup.find_all('div', class_=['news-item', 'article-item', 'post-item'])[:5]
                    
                    for article in articles:
                        title_elem = article.find(['h2', 'h3', 'h4', 'a'])
                        if title_elem:
                            title = title_elem.get_text(strip=True)
                            link = title_elem.get('href', '')
                            if link and not link.startswith('http'):
                                link = f"https://www.dji.com{link}"
                            
                            # Check if this is a new update
                            update_hash = hashlib.md5(f"news:{title}".encode()).hexdigest()
                            if update_hash not in self.detected_hashes:
                                self.detected_hashes.add(update_hash)
                                
                                updates.append({
                                    'type': 'News Update',
                                    'title': title,
                                    'url': link,
                                    'source': 'DJI Newsroom',
                                    'timestamp': datetime.now(timezone.utc)
                                })
                                
        except Exception as e:
            logger.warning(f"Error checking DJI news: {e}")
            
        return updates

    async def get_dji_firmware_updates(self) -> List[Dict]:
        """Get latest DJI firmware and software updates"""
        updates = []
        
        try:
            await self.create_session()
            
            # Check DJI Downloads page
            async with self.session.get(self.dji_sources['downloads'], timeout=aiohttp.ClientTimeout(total=30)) as response:
                if response.status == 200:
                    content = await response.text()
                    soup = BeautifulSoup(content, 'html.parser')
                    
                    # Find download items
                    downloads = soup.find_all('div', class_=['download-item', 'software-item', 'firmware-item'])[:10]
                    
                    for download in downloads:
                        title_elem = download.find(['h3', 'h4', 'a', 'span'])
                        if title_elem:
                            title = title_elem.get_text(strip=True)
                            
                            # Look for version information
                            version_elem = download.find(text=lambda x: x and ('v' in x.lower() or 'version' in x.lower()))
                            version = version_elem.strip() if version_elem else ''
                            
                            # Check if this is a firmware/software update
                            if any(keyword in title.lower() for keyword in ['firmware', 'software', 'app', 'assistant', 'pilot']):
                                update_hash = hashlib.md5(f"firmware:{title}:{version}".encode()).hexdigest()
                                if update_hash not in self.detected_hashes:
                                    self.detected_hashes.add(update_hash)
                                    
                                    updates.append({
                                        'type': 'Firmware Update',
                                        'title': title,
                                        'version': version,
                                        'url': self.dji_sources['downloads'],
                                        'source': 'DJI Downloads',
                                        'timestamp': datetime.now(timezone.utc)
                                    })
                                    
        except Exception as e:
            logger.warning(f"Error checking DJI firmware: {e}")
            
        return updates

    async def get_dji_product_releases(self) -> List[Dict]:
        """Get latest DJI product releases and announcements"""
        updates = []
        
        try:
            # Check multiple DJI sources for product announcements
            sources_to_check = [
                ('https://www.dji.com/newsroom', 'DJI Newsroom'),
                ('https://enterprise.dji.com/news', 'DJI Enterprise'),
                ('https://developer.dji.com/news/', 'DJI Developer')
            ]
            
            await self.create_session()
            
            for url, source_name in sources_to_check:
                try:
                    async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                        if response.status == 200:
                            content = await response.text()
                            
                            # Use trafilatura for better content extraction
                            article_text = trafilatura.extract(content) or ""
                            
                            # Look for product keywords
                            for category in self.product_categories:
                                if category.lower() in article_text.lower():
                                    # Extract relevant sentences
                                    sentences = article_text.split('.')
                                    relevant_sentences = [s.strip() for s in sentences if category.lower() in s.lower()]
                                    
                                    if relevant_sentences:
                                        title = f"DJI {category.title()} Update Detected"
                                        content_preview = '. '.join(relevant_sentences[:2])
                                        
                                        update_hash = hashlib.md5(f"product:{category}:{content_preview[:100]}".encode()).hexdigest()
                                        if update_hash not in self.detected_hashes:
                                            self.detected_hashes.add(update_hash)
                                            
                                            updates.append({
                                                'type': 'Product Update',
                                                'title': title,
                                                'content': content_preview,
                                                'url': url,
                                                'source': source_name,
                                                'category': category,
                                                'timestamp': datetime.now(timezone.utc)
                                            })
                                            
                except Exception as e:
                    logger.warning(f"Error checking {source_name}: {e}")
                    
        except Exception as e:
            logger.warning(f"Error checking DJI products: {e}")
            
        return updates

    async def send_dji_notification(self, update: Dict):
        """Send DJI update notification to Discord"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return
                
            channel = guild.get_channel(1359716142188335104)  # User specified channel
            if not channel:
                logger.warning(f"Channel 1359716142188335104 not found")
                return

            # Create embed based on update type
            if update['type'] == 'News Update':
                embed = discord.Embed(
                    title="📰 DJI News Update",
                    description=update['title'],
                    color=0x1e88e5,
                    timestamp=update['timestamp']
                )
                embed.add_field(name="Source", value=update['source'], inline=True)
                if update.get('url'):
                    embed.add_field(name="Link", value=f"[Read More]({update['url']})", inline=True)
                    
            elif update['type'] == 'Firmware Update':
                embed = discord.Embed(
                    title="🔧 DJI Firmware Update",
                    description=update['title'],
                    color=0x4caf50,
                    timestamp=update['timestamp']
                )
                if update.get('version'):
                    embed.add_field(name="Version", value=update['version'], inline=True)
                embed.add_field(name="Source", value=update['source'], inline=True)
                
            elif update['type'] == 'Product Update':
                embed = discord.Embed(
                    title=f"🚁 DJI {update.get('category', 'Product').title()} Update",
                    description=update.get('content', 'New product update detected')[:1000],
                    color=0xff9800,
                    timestamp=update['timestamp']
                )
                embed.add_field(name="📦 Category", value=update.get('category', 'General').title(), inline=True)
                embed.add_field(name="📡 Source", value=update['source'], inline=True)
                if update.get('url'):
                    embed.add_field(name="🔗 Details", value=f"[View More]({update['url']})", inline=True)
            
            embed.set_footer(
                text="DJI Product Tracker • Real-time Updates",
                icon_url="https://cdn.discordapp.com/attachments/872042429472178211/1328948377810894858/dji_icon.png"
            )
            
            await channel.send(embed=embed)
            logger.info(f"Sent DJI notification: {update['type']} - {update['title']}")
            
        except Exception as e:
            logger.error(f"Error sending DJI notification: {e}")

    async def monitor_dji_updates(self):
        """Main monitoring loop for DJI updates"""
        logger.info("Starting DJI product monitoring")
        
        while True:
            try:
                logger.info("Checking for DJI updates...")
                
                # Get all types of updates
                all_updates = []
                
                news_updates = await self.get_dji_news_updates()
                all_updates.extend(news_updates)
                
                try:
                    firmware_updates = await self.get_dji_firmware_updates()
                    if firmware_updates and isinstance(firmware_updates, list):
                        valid_updates = [u for u in firmware_updates if u and isinstance(u, dict) and u.get('title')]
                        all_updates.extend(valid_updates)
                        logger.info(f"Added {len(valid_updates)} valid firmware updates")
                except Exception as e:
                    logger.warning(f"Error getting firmware updates: {e}")
                
                try:
                    product_updates = await self.get_dji_product_releases()
                    if product_updates and isinstance(product_updates, list):
                        valid_updates = [u for u in product_updates if u and isinstance(u, dict) and u.get('title')]
                        all_updates.extend(valid_updates)
                        logger.info(f"Added {len(valid_updates)} valid product updates")
                except Exception as e:
                    logger.warning(f"Error getting product updates: {e}")
                
                # Send notifications for new updates (improved error handling)
                if all_updates:
                    logger.info(f"Found {len(all_updates)} DJI updates to send")
                    for update in all_updates:
                        try:
                            await self.send_dji_notification(update)
                            await asyncio.sleep(2)  # Rate limiting
                        except Exception as e:
                            logger.error(f"Failed to send DJI notification: {e}")
                else:
                    logger.info("No new DJI updates detected")
                
                if all_updates:
                    logger.info(f"Sent {len(all_updates)} DJI update notifications")
                else:
                    logger.info("No new DJI updates detected")
                
            except Exception as e:
                logger.error(f"Error in DJI monitoring cycle: {e}")
            
            # Wait 15 minutes before next check
            await asyncio.sleep(900)

# Discord bot setup
bot = discord.Client(intents=discord.Intents.default())

@bot.event
async def on_ready():
    logger.info(f'{bot.user} has connected to Discord!')
    tracker = DJIProductTracker(bot)
    
    # Start monitoring in background
    asyncio.create_task(tracker.monitor_dji_updates())

if __name__ == "__main__":
    TOKEN = os.getenv('DISCORD_BOT_TOKEN')
    if TOKEN:
        bot.run(TOKEN)
    else:
        logger.error("DISCORD_BOT_TOKEN not found in environment variables")