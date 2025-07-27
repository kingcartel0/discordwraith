#!/usr/bin/env python3
"""
Clean DJI Product Tracker with proper data parsing and formatting
"""

import asyncio
import aiohttp
import discord
import hashlib
import logging
import os
import json
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from typing import List, Dict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CleanDJITracker:
    def __init__(self):
        self.session = None
        self.detected_hashes = set()
        self.channel_id = 1359716142188335104  # DJI updates channel
        
    async def create_session(self):
        """Create HTTP session"""
        if not self.session:
            self.session = aiohttp.ClientSession(
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )
    
    async def close_session(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()
            self.session = None
    
    async def get_clean_dji_updates(self) -> List[Dict]:
        """Get properly formatted DJI updates"""
        updates = []
        
        try:
            await self.create_session()
            
            # Check DJI Newsroom with better parsing
            async with self.session.get('https://www.dji.com/newsroom', timeout=aiohttp.ClientTimeout(total=20)) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Find actual news articles with better selectors
                    articles = []
                    
                    # Try multiple selector patterns
                    selectors = [
                        'article',
                        '.news-item',
                        '.article-item', 
                        '[data-testid*="news"]',
                        '.post-item',
                        'div[class*="news"]'
                    ]
                    
                    for selector in selectors:
                        found = soup.select(selector)
                        if found:
                            articles = found[:5]
                            break
                    
                    # Parse articles properly
                    for article in articles:
                        try:
                            # Extract title
                            title_elem = article.find(['h1', 'h2', 'h3', 'h4'])
                            if not title_elem:
                                title_elem = article.find('a')
                            
                            if title_elem:
                                title = title_elem.get_text(strip=True)
                                
                                # Skip if title is too short or generic
                                if len(title) < 10 or 'load more' in title.lower():
                                    continue
                                
                                # Extract link
                                link = None
                                link_elem = article.find('a', href=True)
                                if link_elem:
                                    link = link_elem.get('href')
                                    if link and not link.startswith('http'):
                                        link = f"https://www.dji.com{link}"
                                
                                # Extract date if available
                                date_elem = article.find(['time', 'span'], class_=lambda x: x and ('date' in x or 'time' in x))
                                date_str = date_elem.get_text(strip=True) if date_elem else "Recent"
                                
                                # Create hash for deduplication
                                update_hash = hashlib.md5(f"dji_news:{title}".encode()).hexdigest()
                                
                                if update_hash not in self.detected_hashes:
                                    self.detected_hashes.add(update_hash)
                                    
                                    # Check if it's a significant update
                                    keywords = ['matrice', 'enterprise', 'firmware', 'software', 'drone', 'phantom', 'mavic', 'inspire']
                                    if any(keyword in title.lower() for keyword in keywords):
                                        updates.append({
                                            'title': title,
                                            'date': date_str,
                                            'url': link or 'https://www.dji.com/newsroom',
                                            'type': 'DJI News',
                                            'hash': update_hash
                                        })
                        except Exception as e:
                            continue
                    
        except Exception as e:
            logger.error(f"Error fetching DJI updates: {e}")
        
        return updates
    
    async def send_clean_notification(self, update: Dict, channel):
        """Send properly formatted Discord notification"""
        try:
            embed = discord.Embed(
                title=f"🚁 DJI Product Update",
                description=f"**{update['title']}**",
                color=0x1e88e5,  # DJI blue
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="📅 Date",
                value=update['date'],
                inline=True
            )
            
            embed.add_field(
                name="🔗 Source",
                value=f"[View Details]({update['url']})",
                inline=True
            )
            
            embed.add_field(
                name="📋 Type",
                value=update['type'],
                inline=True
            )
            
            embed.set_footer(
                text="DJI Product Tracker • Clean Updates",
                icon_url="https://upload.wikimedia.org/wikipedia/commons/1/19/DJI_logo.svg"
            )
            
            await channel.send(embed=embed)
            logger.info(f"✅ Sent clean DJI notification: {update['title']}")
            
        except Exception as e:
            logger.error(f"Error sending DJI notification: {e}")
    
    async def monitor_dji_clean(self):
        """Main monitoring loop with clean output"""
        logger.info("🚁 Starting Clean DJI Product Monitoring")
        
        intents = discord.Intents.default()
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            while True:
                try:
                    logger.info("🔍 Checking for DJI updates...")
                    
                    guild = client.get_guild(872042429472178208)
                    if not guild:
                        logger.error("Cannot access guild")
                        await asyncio.sleep(900)
                        continue
                    
                    channel = guild.get_channel(self.channel_id)
                    if not channel:
                        logger.error("Cannot access DJI channel")
                        await asyncio.sleep(900)
                        continue
                    
                    # Get clean updates
                    updates = await self.get_clean_dji_updates()
                    
                    if updates:
                        logger.info(f"📢 Found {len(updates)} clean DJI updates")
                        
                        for update in updates:
                            await self.send_clean_notification(update, channel)
                            await asyncio.sleep(3)  # Rate limiting
                            
                    else:
                        logger.info("ℹ️ No new DJI updates detected")
                    
                except Exception as e:
                    logger.error(f"Error in DJI monitoring: {e}")
                
                # Wait 15 minutes
                logger.info("⏳ Waiting 15 minutes for next check...")
                await asyncio.sleep(900)
        
        try:
            await client.start(os.getenv('DISCORD_BOT_TOKEN'))
        except Exception as e:
            logger.error(f"Discord connection failed: {e}")
        finally:
            await self.close_session()

async def main():
    tracker = CleanDJITracker()
    await tracker.monitor_dji_clean()

if __name__ == "__main__":
    asyncio.run(main())