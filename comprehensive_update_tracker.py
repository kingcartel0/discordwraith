#!/usr/bin/env python3
"""
Comprehensive Update Tracker for Star Citizen and Lunar Client
Monitors all authentic sources for real updates including pledges, prices, versions, comm-links
"""

import asyncio
import aiohttp
import discord
import hashlib
import logging
import os
import json
import psycopg2
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
import re
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ComprehensiveUpdateTracker:
    def __init__(self):
        self.session = None
        self.db_conn = None
        self.detected_hashes = set()
        self.council_channel_id = 1373451738379583529  # council-decrees channel
        
        # Star Citizen API endpoints
        self.sc_endpoints = {
            'launcher': 'https://robertsspaceindustries.com/api/launcher/v3/games/SC/channels',
            'comm_link': 'https://robertsspaceindustries.com/api/hub/getCommLinks',
            'status': 'https://status.robertsspaceindustries.com/api/v2/status.json',
            'ships': 'https://robertsspaceindustries.com/api/store/getStoreNavigation',
            'pledges': 'https://robertsspaceindustries.com/pledge/ships',
            'uptime': 'https://robertsspaceindustries.com/api/stats/getCommunityStats'
        }
        
        # Lunar Client endpoints
        self.lunar_endpoints = {
            'launcher': 'https://api.lunarclient.com/launcher/launch',
            'store': 'https://api.lunarclient.com/cosmetics/v1/store',
            'versions': 'https://api.lunarclient.com/launcher/versions',
            'updates': 'https://lunarclient.com/changelog',
            'github': 'https://api.github.com/repos/LunarClient/Launcher/releases'
        }
    
    async def create_session(self):
        """Create HTTP session with proper headers"""
        if not self.session:
            self.session = aiohttp.ClientSession(
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Accept': 'application/json, text/html, */*'
                }
            )
    
    async def close_session(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()
            self.session = None
    
    def get_db_connection(self):
        """Get PostgreSQL database connection"""
        if not self.db_conn:
            try:
                self.db_conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            except Exception as e:
                logger.error(f"Database connection failed: {e}")
        return self.db_conn
    
    async def store_update_hash(self, update_hash: str):
        """Store update hash to prevent duplicates"""
        try:
            conn = self.get_db_connection()
            if conn:
                cur = conn.cursor()
                cur.execute("""
                    INSERT INTO update_hashes (hash_value, created_at)
                    VALUES (%s, NOW())
                    ON CONFLICT (hash_value) DO NOTHING
                """, (update_hash,))
                conn.commit()
                cur.close()
        except Exception as e:
            logger.error(f"Error storing hash: {e}")
    
    async def is_new_update(self, content: str, source: str) -> bool:
        """Check if update is new"""
        update_hash = hashlib.md5(f"{source}:{content}".encode()).hexdigest()
        if update_hash in self.detected_hashes:
            return False
        
        try:
            conn = self.get_db_connection()
            if conn:
                cur = conn.cursor()
                cur.execute("SELECT 1 FROM update_hashes WHERE hash_value = %s", (update_hash,))
                exists = cur.fetchone()
                cur.close()
                
                if not exists:
                    await self.store_update_hash(update_hash)
                    self.detected_hashes.add(update_hash)
                    return True
        except Exception as e:
            logger.error(f"Error checking hash: {e}")
        
        return False
    
    async def check_sc_patch_notes(self) -> List[Dict]:
        """Check Star Citizen patch notes for new releases"""
        updates = []
        
        try:
            await self.create_session()
            
            async with self.session.get('https://robertsspaceindustries.com/patch-notes') as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for patch note entries
                    patches = soup.find_all(['div', 'article'], class_=lambda x: x and 'patch' in str(x).lower())
                    
                    for patch in patches[:5]:
                        try:
                            # Find version info
                            version_elem = patch.find(['h1', 'h2', 'h3', 'span'], string=re.compile(r'alpha|beta|live|ptu', re.I))
                            if version_elem:
                                version_text = version_elem.get_text(strip=True)
                                
                                if await self.is_new_update(version_text, 'sc_patch_notes'):
                                    updates.append({
                                        'type': 'Patch Notes',
                                        'title': f'New Patch Notes: {version_text}',
                                        'description': f'Official patch notes released for {version_text}',
                                        'version': version_text,
                                        'url': 'https://robertsspaceindustries.com/patch-notes',
                                        'source': 'RSI Patch Notes'
                                    })
                        except Exception:
                            continue
                            
        except Exception as e:
            logger.error(f"Error checking patch notes: {e}")
        
        return updates
    
    async def check_sc_comm_links(self) -> List[Dict]:
        """Check for new Comm-Link articles"""
        updates = []
        
        try:
            await self.create_session()
            
            # Try multiple approaches for Comm-Links
            urls = [
                'https://robertsspaceindustries.com/comm-link',
                'https://robertsspaceindustries.com/api/hub/getCommLinks?limit=5'
            ]
            
            for url in urls:
                try:
                    async with self.session.get(url) as response:
                        if response.status == 200:
                            if 'api' in url:
                                # JSON API response
                                data = await response.json()
                                articles = data.get('data', [])
                            else:
                                # HTML scraping
                                html = await response.text()
                                soup = BeautifulSoup(html, 'html.parser')
                                articles = []
                                
                                # Look for article elements
                                for article in soup.find_all(['article', 'div'], class_=lambda x: x and 'comm-link' in str(x).lower())[:5]:
                                    title_elem = article.find(['h1', 'h2', 'h3', 'a'])
                                    if title_elem:
                                        title = title_elem.get_text(strip=True)
                                        link = title_elem.get('href', '')
                                        if link and not link.startswith('http'):
                                            link = f"https://robertsspaceindustries.com{link}"
                                        
                                        articles.append({
                                            'title': title,
                                            'url': link,
                                            'excerpt': title
                                        })
                            
                            # Process articles
                            for article in articles[:5]:
                                title = article.get('title', '')
                                if title and len(title) > 5:
                                    if await self.is_new_update(title, 'sc_comm_link'):
                                        updates.append({
                                            'type': 'Comm-Link',
                                            'title': f'New Comm-Link: {title}',
                                            'description': article.get('excerpt', title)[:200],
                                            'url': article.get('url', 'https://robertsspaceindustries.com/comm-link'),
                                            'source': 'RSI Comm-Link'
                                        })
                            break  # Success, don't try other URLs
                            
                except Exception as e:
                    continue  # Try next URL
                    
        except Exception as e:
            logger.error(f"Error checking Comm-Links: {e}")
        
        return updates
    
    async def check_sc_ship_pledges(self) -> List[Dict]:
        """Check for ship pledge changes"""
        updates = []
        
        try:
            await self.create_session()
            
            async with self.session.get(self.sc_endpoints['pledges']) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for ship listings
                    ships = soup.find_all(['div', 'article'], class_=lambda x: x and 'ship' in str(x).lower())
                    
                    for ship in ships[:10]:
                        try:
                            name_elem = ship.find(['h2', 'h3', 'h4', 'span'], class_=lambda x: x and 'name' in str(x).lower())
                            price_elem = ship.find(['span', 'div'], class_=lambda x: x and 'price' in str(x).lower())
                            
                            if name_elem and price_elem:
                                ship_name = name_elem.get_text(strip=True)
                                price_text = price_elem.get_text(strip=True)
                                
                                ship_data = f"{ship_name}:{price_text}"
                                if await self.is_new_update(ship_data, 'sc_ship_pledge'):
                                    updates.append({
                                        'type': 'Ship Pledge Update',
                                        'title': f'Ship Update: {ship_name}',
                                        'description': f'Price: {price_text}',
                                        'ship_name': ship_name,
                                        'price': price_text,
                                        'url': self.sc_endpoints['pledges'],
                                        'source': 'RSI Store'
                                    })
                        except Exception:
                            continue
                            
        except Exception as e:
            logger.error(f"Error checking ship pledges: {e}")
        
        return updates
    
    async def check_lunar_changelog(self) -> List[Dict]:
        """Check Lunar Client changelog for version updates"""
        updates = []
        
        try:
            await self.create_session()
            
            async with self.session.get('https://lunarclient.com/changelog') as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for version entries
                    versions = soup.find_all(['div', 'section', 'article'], class_=lambda x: x and ('version' in str(x).lower() or 'update' in str(x).lower()))
                    
                    for version_block in versions[:5]:
                        try:
                            # Find version number
                            version_elem = version_block.find(['h1', 'h2', 'h3', 'span'], string=re.compile(r'v?\d+\.\d+', re.I))
                            if version_elem:
                                version_text = version_elem.get_text(strip=True)
                                
                                # Find changelog content
                                changelog_elem = version_block.find(['p', 'div', 'ul'])
                                changelog_text = changelog_elem.get_text(strip=True)[:200] if changelog_elem else ''
                                
                                if await self.is_new_update(version_text, 'lunar_changelog'):
                                    updates.append({
                                        'type': 'Version Release',
                                        'title': f'Lunar Client {version_text} Released',
                                        'description': changelog_text or f'New version {version_text} available',
                                        'version': version_text,
                                        'url': 'https://lunarclient.com/changelog',
                                        'source': 'Lunar Changelog'
                                    })
                        except Exception:
                            continue
                            
        except Exception as e:
            logger.error(f"Error checking Lunar changelog: {e}")
        
        return updates
    
    async def check_lunar_store_changes(self) -> List[Dict]:
        """Check Lunar Client store for new items"""
        updates = []
        
        try:
            await self.create_session()
            
            async with self.session.get('https://lunarclient.com/store') as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for store items
                    items = soup.find_all(['div', 'section'], class_=lambda x: x and ('item' in str(x).lower() or 'product' in str(x).lower() or 'cosmetic' in str(x).lower()))
                    
                    for item in items[:10]:
                        try:
                            # Find item name
                            name_elem = item.find(['h1', 'h2', 'h3', 'h4', 'span'], string=re.compile(r'\w+'))
                            price_elem = item.find(['span', 'div'], string=re.compile(r'\$|\d+'))
                            
                            if name_elem:
                                item_name = name_elem.get_text(strip=True)
                                price_text = price_elem.get_text(strip=True) if price_elem else 'Price varies'
                                
                                item_data = f"{item_name}:{price_text}"
                                if await self.is_new_update(item_data, 'lunar_store'):
                                    updates.append({
                                        'type': 'Store Update',
                                        'title': f'New Store Item: {item_name}',
                                        'description': f'Available for {price_text}',
                                        'item_name': item_name,
                                        'price': price_text,
                                        'url': 'https://lunarclient.com/store',
                                        'source': 'Lunar Store'
                                    })
                        except Exception:
                            continue
                            
        except Exception as e:
            logger.error(f"Error checking Lunar store: {e}")
        
        return updates
    
    async def send_update_notification(self, update: Dict, channel):
        """Send formatted update notification"""
        try:
            # Color coding by type
            colors = {
                'Version Update': 0x00ff5e,
                'Comm-Link': 0x1e88e5,
                'Ship Pledge Update': 0xff9500,
                'Store Update': 0x9c27b0,
                'Launcher Update': 0x4caf50
            }
            
            color = colors.get(update.get('type', ''), 0x607d8b)
            
            embed = discord.Embed(
                title=f"🚀 {update['title']}",
                description=update.get('description', ''),
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            if update.get('version'):
                embed.add_field(name="Version", value=update['version'], inline=True)
            
            if update.get('price'):
                embed.add_field(name="Price", value=update['price'], inline=True)
            
            embed.add_field(
                name="Source",
                value=f"[View Details]({update.get('url', '#')})",
                inline=True
            )
            
            embed.set_footer(
                text=f"Update Tracker • {update.get('source', 'Unknown')}",
                icon_url="https://cdn.discordapp.com/attachments/872042429472178211/1328948377810894858/update_icon.png"
            )
            
            await channel.send(embed=embed)
            logger.info(f"Sent update notification: {update['title']}")
            
        except Exception as e:
            logger.error(f"Error sending notification: {e}")
    
    async def monitor_comprehensive_updates(self):
        """Main monitoring loop"""
        logger.info("🚀 Starting Comprehensive Update Monitoring")
        
        intents = discord.Intents.default()
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            guild = client.get_guild(872042429472178208)
            if not guild:
                logger.error("Cannot access guild")
                return
            
            channel = guild.get_channel(self.council_channel_id)
            if not channel:
                logger.error("Cannot access council channel")
                return
            
            while True:
                try:
                    logger.info("🔍 Checking for all updates...")
                    
                    all_updates = []
                    
                    # Star Citizen updates
                    sc_comm_links = await self.check_sc_comm_links()
                    sc_patches = await self.check_sc_patch_notes()
                    sc_ships = await self.check_sc_ship_pledges()
                    
                    all_updates.extend(sc_comm_links)
                    all_updates.extend(sc_patches)
                    all_updates.extend(sc_ships)
                    
                    # Lunar Client updates
                    lunar_changelog = await self.check_lunar_changelog()
                    lunar_store = await self.check_lunar_store_changes()
                    
                    all_updates.extend(lunar_changelog)
                    all_updates.extend(lunar_store)
                    
                    # Send notifications
                    if all_updates:
                        logger.info(f"📢 Found {len(all_updates)} new updates")
                        
                        for update in all_updates:
                            await self.send_update_notification(update, channel)
                            await asyncio.sleep(2)  # Rate limiting
                    else:
                        logger.info("ℹ️ No new updates found")
                    
                except Exception as e:
                    logger.error(f"Error in update monitoring: {e}")
                
                # Wait 10 minutes
                logger.info("⏳ Waiting 10 minutes for next check...")
                await asyncio.sleep(600)
        
        try:
            discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
            if not discord_token:
                logger.error("No Discord token found")
                return
            await client.start(discord_token)
        except Exception as e:
            logger.error(f"Discord connection failed: {e}")
        finally:
            await self.close_session()

async def main():
    tracker = ComprehensiveUpdateTracker()
    await tracker.monitor_comprehensive_updates()

if __name__ == "__main__":
    asyncio.run(main())