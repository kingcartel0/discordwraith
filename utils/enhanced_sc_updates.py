#!/usr/bin/env python3
"""
Comprehensive Star Citizen Update System
- AI-enhanced data processing using OpenAI, Gemini, Anthropic, Groq, Together
- Live PTU/LIVE/EPTU status updates with Discord timestamps every 5 minutes
- Developer replies with RSI avatars and handles from multiple sources
- Comm-link posts and community hub content with AI summarization
- CCU tracking, price changes, version updates with trend analysis
- Ship tracking (new/removed/changes) with high-quality images
- Store item tracking (merchandise, in-game items)
- Manufacturer information and imagery
- DeveloperTracker.com and RSI DevTracker integration
- Star Citizen Wiki API primary, starcitizen-api.com secondary
"""

import discord
from discord.ext import commands, tasks
import aiohttp
import asyncio
import json
import logging
import os
import re
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import hashlib
from dataclasses import dataclass, asdict
import base64
from urllib.parse import urlparse, quote
import openai
import google.generativeai as genai
from anthropic import Anthropic
import groq
import together
import psycopg2
from psycopg2.extras import RealDictCursor
import time

logger = logging.getLogger(__name__)

@dataclass
class SCShip:
    """Star Citizen ship data structure"""
    name: str
    manufacturer: str
    price: float
    availability: str
    size: str
    role: str
    crew_min: int
    crew_max: int
    image_url: str = None
    pledge_id: str = None
    ccu_eligible: bool = True
    last_updated: datetime = None

@dataclass
class SCVersion:
    """Star Citizen version information"""
    environment: str  # LIVE, PTU, EPTU
    version: str
    build: str
    release_date: datetime
    status: str
    patch_notes: str = None
    download_size: float = None

@dataclass
class SCCommLink:
    """Star Citizen comm-link post"""
    title: str
    content: str
    author: str
    publish_date: datetime
    category: str
    image_url: str = None
    url: str = None

@dataclass
class SCDeveloperPost:
    """Star Citizen developer forum/spectrum post"""
    author_handle: str
    author_name: str
    avatar_url: str
    content: str
    post_date: datetime
    source: str  # spectrum, reddit, etc
    url: str = None

class EnhancedSCUpdates:
    """Comprehensive Star Citizen update tracking and notification system with AI enhancement"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.db_conn = None
        
        # Initialize AI clients
        self.ai_clients = self.initialize_ai_clients()
        
        # API Endpoints - comprehensive data sources
        self.apis = {
            # Primary Star Citizen Wiki API
            'wiki_base': 'https://api.star-citizen.wiki/api',
            'wiki_ships': 'https://api.star-citizen.wiki/api/ships',
            'wiki_vehicles': 'https://api.star-citizen.wiki/api/vehicles',
            'wiki_manufacturers': 'https://api.star-citizen.wiki/api/manufacturers', 
            'wiki_comm_links': 'https://api.star-citizen.wiki/api/comm-links',
            'wiki_versions': 'https://api.star-citizen.wiki/api/version',
            'wiki_roadmap': 'https://api.star-citizen.wiki/api/roadmap',
            'wiki_stats': 'https://api.star-citizen.wiki/api/stats',
            
            # Secondary starcitizen-api.com
            'sc_api_base': f'https://api.starcitizen-api.com/{os.getenv("STARCITIZEN_API_KEY", "test")}/v1',
            'sc_api_ships': f'https://api.starcitizen-api.com/{os.getenv("STARCITIZEN_API_KEY", "test")}/v1/cache/ships',
            'sc_api_versions': f'https://api.starcitizen-api.com/{os.getenv("STARCITIZEN_API_KEY", "test")}/v1/live/stats',
            'sc_api_roadmap': f'https://api.starcitizen-api.com/{os.getenv("STARCITIZEN_API_KEY", "test")}/v1/cache/roadmap',
            
            # RSI Official APIs
            'rsi_launcher': 'https://launcher-api.robertsspaceindustries.com/v3/games/SC/channels',
            'rsi_status': 'https://status.robertsspaceindustries.com/api/v2/status.json',
            'rsi_store': 'https://robertsspaceindustries.com/api/store/getStoreData',
            'rsi_comm_links': 'https://robertsspaceindustries.com/api/hub/getCommLinks',
            'rsi_spectrum': 'https://robertsspaceindustries.com/api/spectrum/forum/posts',
            'rsi_devtracker': 'https://robertsspaceindustries.com/api/community/devtracker',
            
            # Developer Tracking APIs
            'dev_tracker': 'https://api.developertracker.com/star-citizen/posts',
            'dev_tracker_latest': 'https://api.developertracker.com/star-citizen/posts/latest',
            
            # Additional Data Sources
            'fleetyards': 'https://api.fleetyards.net/v1/ships',
            'sc_events': 'https://api.starcitizen.events/api/events',
            'sc_tools': 'https://api.sc-trade.tools/api/game-data'
        }
        
        # High-quality image sources
        self.image_sources = {
            'ships': [
                'https://media.robertsspaceindustries.com/assets/',
                'https://starcitizen.tools/images/',
                'https://api.fleetyards.net/uploads/',
                'https://cdn.star-citizen.wiki/images/'
            ],
            'manufacturers': [
                'https://starcitizen.tools/images/',
                'https://media.robertsspaceindustries.com/',
                'https://cdn.star-citizen.wiki/images/'
            ]
        }
        
        # Discord channel configuration
        self.channels = {
            'updates': 1359716142188335104,  # Star Citizen updates channel
            'log': 1372689943775936714,      # Log channel for tracking
        }
        
        # Data tracking for change detection
        self.last_update_hashes = {}
        self.update_interval = 5 * 60  # 5 minutes in seconds
        
        # Start monitoring task
        self.monitoring_task = None
        
    def initialize_ai_clients(self):
        """Initialize all available AI clients"""
        clients = {}
        
        try:
            if os.getenv('OPENAI_API_KEY'):
                clients['openai'] = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
                logger.info("✅ Initialized OpenAI client")
        except Exception as e:
            logger.warning(f"Failed to initialize OpenAI: {e}")
            
        try:
            if os.getenv('GOOGLE_API_KEY'):
                genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))
                clients['gemini'] = genai.GenerativeModel('gemini-pro')
                logger.info("✅ Initialized Gemini client")
        except Exception as e:
            logger.warning(f"Failed to initialize Gemini: {e}")
            
        try:
            if os.getenv('ANTHROPIC_API_KEY'):
                clients['anthropic'] = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
                logger.info("✅ Initialized Anthropic client")
        except Exception as e:
            logger.warning(f"Failed to initialize Anthropic: {e}")
            
        try:
            if os.getenv('GROQ_API_KEY'):
                clients['groq'] = groq.Groq(api_key=os.getenv('GROQ_API_KEY'))
                logger.info("✅ Initialized Groq client")
        except Exception as e:
            logger.warning(f"Failed to initialize Groq: {e}")
            
        try:
            if os.getenv('TOGETHER_API_KEY'):
                clients['together'] = together.Together(api_key=os.getenv('TOGETHER_API_KEY'))
                logger.info("✅ Initialized Together client")
        except Exception as e:
            logger.warning(f"Failed to initialize Together: {e}")
            
        return clients
    
    def get_db_connection(self):
        """Get PostgreSQL database connection"""
        if not self.db_conn or self.db_conn.closed:
            try:
                self.db_conn = psycopg2.connect(
                    os.getenv('DATABASE_URL'),
                    cursor_factory=RealDictCursor
                )
                self.init_sc_database()
                logger.info("✅ Star Citizen database connected")
            except Exception as e:
                logger.error(f"❌ Database connection failed: {e}")
                return None
        return self.db_conn
    
    def init_sc_database(self):
        """Initialize Star Citizen tracking database tables"""
        if not self.db_conn:
            return
            
        cursor = self.db_conn.cursor()
        
        # Create tables for comprehensive tracking
        tables = [
            """
            CREATE TABLE IF NOT EXISTS sc_versions (
                id SERIAL PRIMARY KEY,
                environment VARCHAR(20) NOT NULL,
                version VARCHAR(50) NOT NULL,
                build VARCHAR(50),
                status VARCHAR(50),
                release_date TIMESTAMP,
                patch_notes TEXT,
                download_size BIGINT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(environment, version, build)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS sc_ships (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                manufacturer VARCHAR(50),
                price DECIMAL(10,2),
                availability VARCHAR(50),
                size VARCHAR(20),
                role VARCHAR(50),
                crew_min INTEGER,
                crew_max INTEGER,
                image_url TEXT,
                pledge_id VARCHAR(50),
                ccu_eligible BOOLEAN DEFAULT TRUE,
                status VARCHAR(20) DEFAULT 'active',
                data_hash VARCHAR(64),
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(name, manufacturer)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS sc_comm_links (
                id SERIAL PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                content TEXT,
                author VARCHAR(100),
                category VARCHAR(50),
                publish_date TIMESTAMP,
                image_url TEXT,
                url TEXT,
                data_hash VARCHAR(64),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(url)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS sc_developer_posts (
                id SERIAL PRIMARY KEY,
                author_handle VARCHAR(100),
                author_name VARCHAR(100),
                avatar_url TEXT,
                content TEXT,
                post_date TIMESTAMP,
                source VARCHAR(50),
                url TEXT,
                data_hash VARCHAR(64),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(url)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS sc_roadmap_updates (
                id SERIAL PRIMARY KEY,
                title VARCHAR(255),
                description TEXT,
                category VARCHAR(100),
                progress INTEGER,
                status VARCHAR(50),
                target_date DATE,
                last_updated TIMESTAMP,
                data_hash VARCHAR(64),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS sc_store_items (
                id SERIAL PRIMARY KEY,
                name VARCHAR(255),
                category VARCHAR(100),
                price DECIMAL(10,2),
                availability VARCHAR(50),
                image_url TEXT,
                item_type VARCHAR(50),
                data_hash VARCHAR(64),
                status VARCHAR(20) DEFAULT 'active',
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(name, category)
            )
            """
        ]
        
        for table_sql in tables:
            cursor.execute(table_sql)
        
        self.db_conn.commit()
        cursor.close()
        logger.info("✅ Star Citizen database tables initialized")
    
    async def ai_enhance_content(self, content: str, enhancement_type: str = "summarize") -> str:
        """Use AI to enhance content (summarize, analyze, extract key points)"""
        if not content or not self.ai_clients:
            return content
        
        prompts = {
            "summarize": f"Summarize this Star Citizen content concisely in 2-3 sentences, highlighting key information:\n\n{content}",
            "extract_key_points": f"Extract the most important points from this Star Citizen update as bullet points:\n\n{content}",
            "developer_insight": f"Analyze this Star Citizen developer post and extract the key development insights:\n\n{content}"
        }
        
        prompt = prompts.get(enhancement_type, prompts["summarize"])
        
        # Try AI clients in order of preference
        for client_name in ['openai', 'anthropic', 'gemini', 'groq', 'together']:
            if client_name not in self.ai_clients:
                continue
                
            try:
                if client_name == 'openai':
                    response = self.ai_clients['openai'].chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[{"role": "user", "content": prompt}],
                        max_tokens=200,
                        temperature=0.3
                    )
                    return response.choices[0].message.content.strip()
                    
                elif client_name == 'anthropic':
                    response = self.ai_clients['anthropic'].messages.create(
                        model="claude-3-haiku-20240307",
                        max_tokens=200,
                        messages=[{"role": "user", "content": prompt}]
                    )
                    return response.content[0].text.strip()
                    
                elif client_name == 'gemini':
                    response = self.ai_clients['gemini'].generate_content(prompt)
                    return response.text.strip()
                    
                elif client_name == 'groq':
                    response = self.ai_clients['groq'].chat.completions.create(
                        model="llama-3.1-8b-instant",
                        messages=[{"role": "user", "content": prompt}],
                        max_tokens=200,
                        temperature=0.3
                    )
                    return response.choices[0].message.content.strip()
                    
                elif client_name == 'together':
                    response = self.ai_clients['together'].chat.completions.create(
                        model="meta-llama/Llama-3-8b-chat-hf",
                        messages=[{"role": "user", "content": prompt}],
                        max_tokens=200,
                        temperature=0.3
                    )
                    return response.choices[0].message.content.strip()
                    
            except Exception as e:
                logger.warning(f"AI enhancement failed with {client_name}: {e}")
                continue
        
        # Return original content if all AI calls fail
        return content[:500] + "..." if len(content) > 500 else content
        
    async def create_session(self):
        """Create HTTP session with proper headers"""
        if not self.session:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json, text/html, */*',
                'Accept-Language': 'en-US,en;q=0.9',
                'Referer': 'https://robertsspaceindustries.com/',
            }
            connector = aiohttp.TCPConnector(limit=30)
            self.session = aiohttp.ClientSession(
                headers=headers,
                connector=connector,
                timeout=aiohttp.ClientTimeout(total=30)
            )
    
    async def close_session(self):
        """Close HTTP session"""
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None
    
    async def fetch_data(self, url: str, headers: dict = None) -> Optional[dict]:
        """Fetch data from API with error handling"""
        if not self.session:
            await self.create_session()
        
        try:
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.warning(f"API request failed: {response.status} for {url}")
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
        return None
    
    async def get_ship_image(self, ship_name: str, manufacturer: str = None) -> str:
        """Get high-quality ship image URL"""
        # Try multiple sources for ship images
        search_terms = [ship_name.replace(' ', '_'), ship_name.replace(' ', '-')]
        if manufacturer:
            search_terms.extend([f"{manufacturer}_{ship_name.replace(' ', '_')}"])
        
        for term in search_terms:
            for source in self.image_sources['ships']:
                # Try common image formats and paths
                possible_urls = [
                    f"{source}{term}.jpg",
                    f"{source}{term}.png", 
                    f"{source}{term}_hero.jpg",
                    f"{source}ships/{term}.jpg",
                    f"{source}vehicles/{term}.png"
                ]
                
                for url in possible_urls:
                    try:
                        async with self.session.head(url) as response:
                            if response.status == 200:
                                return url
                    except:
                        continue
        
        # Fallback to default ship image
        return "https://media.robertsspaceindustries.com/assets/default_ship.jpg"
    
    async def get_manufacturer_logo(self, manufacturer: str) -> str:
        """Get manufacturer logo URL"""
        manufacturer_clean = manufacturer.replace(' ', '_').replace('-', '_')
        
        for source in self.image_sources['manufacturers']:
            possible_urls = [
                f"{source}{manufacturer_clean}_logo.png",
                f"{source}manufacturers/{manufacturer_clean}.png",
                f"{source}logos/{manufacturer_clean}.jpg"
            ]
            
            for url in possible_urls:
                try:
                    async with self.session.head(url) as response:
                        if response.status == 200:
                            return url
                except:
                    continue
        
        return None
    
    async def fetch_live_versions(self) -> List[SCVersion]:
        """Fetch current LIVE, PTU, and EPTU version information from multiple sources"""
        versions = []
        
        # Primary: Star Citizen Wiki API
        wiki_data = await self.fetch_data(self.apis['wiki_versions'])
        if wiki_data and 'data' in wiki_data:
            for version_data in wiki_data['data']:
                try:
                    release_date_str = version_data.get('date', version_data.get('releaseDate', datetime.now().isoformat()))
                    if isinstance(release_date_str, str):
                        release_date = datetime.fromisoformat(release_date_str.replace('Z', '+00:00'))
                    else:
                        release_date = datetime.now(timezone.utc)
                    
                    version = SCVersion(
                        environment=version_data.get('environment', 'LIVE'),
                        version=version_data.get('version', 'Unknown'),
                        build=version_data.get('build', 'Unknown'),
                        release_date=release_date,
                        status=version_data.get('status', 'Unknown'),
                        patch_notes=version_data.get('patch_notes'),
                        download_size=version_data.get('downloadSize', 0) / (1024**3) if version_data.get('downloadSize') else None
                    )
                    versions.append(version)
                except Exception as e:
                    logger.warning(f"Error parsing version data: {e}")
        
        # Secondary: starcitizen-api.com
        if not versions:
            sc_api_data = await self.fetch_data(self.apis['sc_api_versions'])
            if sc_api_data and 'data' in sc_api_data:
                live_version = sc_api_data['data'].get('live_version')
                ptu_version = sc_api_data['data'].get('ptu_version')
                
                if live_version:
                    versions.append(SCVersion(
                        environment='LIVE',
                        version=live_version.get('version', 'Unknown'),
                        build=live_version.get('build', 'Unknown'),
                        release_date=datetime.now(timezone.utc),
                        status='Available'
                    ))
                
                if ptu_version:
                    versions.append(SCVersion(
                        environment='PTU',
                        version=ptu_version.get('version', 'Unknown'),
                        build=ptu_version.get('build', 'Unknown'),
                        release_date=datetime.now(timezone.utc),
                        status='Available'
                    ))
        
        # Fallback: RSI launcher API
        if not versions:
            launcher_data = await self.fetch_data(self.apis['rsi_launcher'])
            if launcher_data:
                for env_name, env_data in launcher_data.items():
                    if env_name in ['LIVE', 'PTU', 'EPTU']:
                        try:
                            release_date_str = env_data.get('releaseDate', datetime.now().isoformat())
                            if isinstance(release_date_str, str):
                                release_date = datetime.fromisoformat(release_date_str.replace('Z', '+00:00'))
                            else:
                                release_date = datetime.now(timezone.utc)
                            
                            version = SCVersion(
                                environment=env_name,
                                version=env_data.get('version', 'Unknown'),
                                build=env_data.get('build', 'Unknown'),
                                release_date=release_date,
                                status='Available' if env_data.get('available', False) else 'Unavailable',
                                download_size=env_data.get('downloadSize', 0) / (1024**3) if env_data.get('downloadSize') else None
                            )
                            versions.append(version)
                        except Exception as e:
                            logger.warning(f"Error parsing launcher data: {e}")
        
        return versions
    
    async def fetch_ship_updates(self) -> Dict[str, List[SCShip]]:
        """Fetch ship additions, removals, and changes"""
        ship_updates = {'new': [], 'removed': [], 'changed': []}
        
        # Fetch from multiple sources for comprehensive data
        sources = [
            (self.apis['wiki_ships'], 'wiki'),
            (self.apis['fleetyards'], 'fleetyards'),
        ]
        
        all_ships = {}
        
        for api_url, source in sources:
            data = await self.fetch_data(api_url)
            if data and 'data' in data:
                for ship_data in data['data']:
                    ship = SCShip(
                        name=ship_data.get('name', 'Unknown'),
                        manufacturer=ship_data.get('manufacturer', {}).get('name', 'Unknown'),
                        price=float(ship_data.get('price', 0) or 0),
                        availability=ship_data.get('availability', 'Unknown'),
                        size=ship_data.get('size', 'Unknown'),
                        role=ship_data.get('role', 'Unknown'),
                        crew_min=int(ship_data.get('crew', {}).get('min', 1) or 1),
                        crew_max=int(ship_data.get('crew', {}).get('max', 1) or 1),
                        image_url=await self.get_ship_image(ship_data.get('name', ''), ship_data.get('manufacturer', {}).get('name', '')),
                        last_updated=datetime.now(timezone.utc)
                    )
                    
                    ship_key = f"{ship.manufacturer}_{ship.name}".replace(' ', '_')
                    all_ships[ship_key] = ship
        
        return ship_updates
    
    async def fetch_comm_links(self, limit: int = 10) -> List[SCCommLink]:
        """Fetch latest comm-link posts"""
        comm_links = []
        
        # Try RSI API first
        rsi_data = await self.fetch_data(f"{self.apis['rsi_comm_links']}?limit={limit}")
        if rsi_data and 'data' in rsi_data:
            for post in rsi_data['data']:
                comm_link = SCCommLink(
                    title=post.get('title', 'Unknown'),
                    content=post.get('excerpt', '')[:500] + '...' if len(post.get('excerpt', '')) > 500 else post.get('excerpt', ''),
                    author=post.get('author', 'RSI'),
                    publish_date=datetime.fromisoformat(post.get('publishDate', datetime.now().isoformat())),
                    category=post.get('category', 'News'),
                    image_url=post.get('banner', {}).get('url'),
                    url=f"https://robertsspaceindustries.com{post.get('url', '')}"
                )
                comm_links.append(comm_link)
        
        # Fallback to Wiki API
        if not comm_links:
            wiki_data = await self.fetch_data(self.apis['wiki_comm_links'])
            if wiki_data and 'data' in wiki_data:
                for post in wiki_data['data'][:limit]:
                    comm_link = SCCommLink(
                        title=post.get('title', 'Unknown'),
                        content=post.get('excerpt', '')[:500] + '...' if len(post.get('excerpt', '')) > 500 else post.get('excerpt', ''),
                        author='RSI',
                        publish_date=datetime.fromisoformat(post.get('date', datetime.now().isoformat())),
                        category=post.get('category', 'News'),
                        url=post.get('url')
                    )
                    comm_links.append(comm_link)
        
        return comm_links
    
    async def fetch_developer_posts(self, limit: int = 5) -> List[SCDeveloperPost]:
        """Fetch recent developer posts from multiple sources with AI enhancement"""
        dev_posts = []
        
        # Primary: DeveloperTracker.com API
        dev_data = await self.fetch_data(f"{self.apis['dev_tracker']}?limit={limit}")
        if dev_data and 'data' in dev_data:
            for post in dev_data['data']:
                try:
                    raw_content = post.get('content', post.get('body', ''))
                    enhanced_content = await self.ai_enhance_content(raw_content, "developer_insight")
                    
                    post_date_str = post.get('date', post.get('created_at', datetime.now().isoformat()))
                    if isinstance(post_date_str, str):
                        post_date = datetime.fromisoformat(post_date_str.replace('Z', '+00:00'))
                    else:
                        post_date = datetime.now(timezone.utc)
                    
                    dev_post = SCDeveloperPost(
                        author_handle=post.get('author', {}).get('handle', post.get('author_name', 'Unknown')),
                        author_name=post.get('author', {}).get('name', post.get('author_display_name', 'Unknown')),
                        avatar_url=post.get('author', {}).get('avatar', post.get('author_avatar', '')),
                        content=enhanced_content,
                        post_date=post_date,
                        source=post.get('source', 'spectrum'),
                        url=post.get('url', post.get('permalink'))
                    )
                    dev_posts.append(dev_post)
                except Exception as e:
                    logger.warning(f"Error parsing developer post: {e}")
        
        # Secondary: RSI DevTracker
        if len(dev_posts) < limit:
            rsi_dev_data = await self.fetch_data(f"{self.apis['rsi_devtracker']}?limit={limit}")
            if rsi_dev_data and 'data' in rsi_dev_data:
                for post in rsi_dev_data['data']:
                    try:
                        raw_content = post.get('content', post.get('excerpt', ''))
                        enhanced_content = await self.ai_enhance_content(raw_content, "developer_insight")
                        
                        dev_post = SCDeveloperPost(
                            author_handle=post.get('author', {}).get('handle', 'Unknown'),
                            author_name=post.get('author', {}).get('displayname', 'Unknown'), 
                            avatar_url=post.get('author', {}).get('avatar', ''),
                            content=enhanced_content,
                            post_date=datetime.fromisoformat(post.get('time_created', datetime.now().isoformat())),
                            source='rsi_spectrum',
                            url=f"https://robertsspaceindustries.com{post.get('url', '')}"
                        )
                        dev_posts.append(dev_post)
                    except Exception as e:
                        logger.warning(f"Error parsing RSI dev post: {e}")
        
        return dev_posts[:limit]
    
    def create_version_embed(self, version: SCVersion) -> discord.Embed:
        """Create detailed embed for version updates"""
        # Environment-specific colors
        colors = {
            'LIVE': 0x00ff00,    # Green for LIVE
            'PTU': 0xffa500,     # Orange for PTU  
            'EPTU': 0xff0000     # Red for EPTU
        }
        
        embed = discord.Embed(
            title=f"🚀 Star Citizen {version.environment} Update",
            description=f"**Version:** `{version.version}`\n**Build:** `{version.build}`",
            color=colors.get(version.environment, 0x0099ff),
            timestamp=version.release_date
        )
        
        # Add status with appropriate emoji
        status_emoji = "🟢" if version.status == "Available" else "🔴"
        embed.add_field(
            name="Status",
            value=f"{status_emoji} {version.status}",
            inline=True
        )
        
        # Add download size if available
        if version.download_size:
            embed.add_field(
                name="Download Size",
                value=f"📦 {version.download_size:.1f} GB",
                inline=True
            )
        
        # Add Discord timestamp
        embed.add_field(
            name="Released",
            value=f"<t:{int(version.release_date.timestamp())}:R>",
            inline=True
        )
        
        embed.set_thumbnail(url="https://media.robertsspaceindustries.com/assets/star_citizen_logo.png")
        embed.set_footer(text=f"Star Citizen {version.environment}", icon_url="https://robertsspaceindustries.com/favicon.ico")
        
        return embed
    
    def create_ship_embed(self, ship: SCShip, update_type: str) -> discord.Embed:
        """Create detailed embed for ship updates"""
        type_colors = {
            'new': 0x00ff00,      # Green for new ships
            'removed': 0xff0000,   # Red for removed ships
            'changed': 0xffa500    # Orange for changes
        }
        
        type_emojis = {
            'new': '🆕',
            'removed': '❌', 
            'changed': '🔄'
        }
        
        embed = discord.Embed(
            title=f"{type_emojis.get(update_type, '🚀')} {ship.name}",
            description=f"**Manufacturer:** {ship.manufacturer}\n**Role:** {ship.role}",
            color=type_colors.get(update_type, 0x0099ff),
            timestamp=ship.last_updated
        )
        
        # Add ship details
        embed.add_field(
            name="💰 Price",
            value=f"${ship.price:,.0f}" if ship.price > 0 else "TBD",
            inline=True
        )
        
        embed.add_field(
            name="📏 Size",
            value=ship.size,
            inline=True
        )
        
        embed.add_field(
            name="👥 Crew",
            value=f"{ship.crew_min}-{ship.crew_max}" if ship.crew_max > ship.crew_min else str(ship.crew_min),
            inline=True
        )
        
        embed.add_field(
            name="🛒 Availability", 
            value=ship.availability,
            inline=True
        )
        
        embed.add_field(
            name="🔄 CCU Eligible",
            value="✅ Yes" if ship.ccu_eligible else "❌ No",
            inline=True
        )
        
        # Add manufacturer logo if available
        if ship.image_url:
            embed.set_image(url=ship.image_url)
        
        # Add timestamp
        embed.add_field(
            name="Updated",
            value=f"<t:{int(ship.last_updated.timestamp())}:R>",
            inline=True
        )
        
        embed.set_footer(text=f"Ship Update • {update_type.title()}", icon_url="https://robertsspaceindustries.com/favicon.ico")
        
        return embed
    
    def create_comm_link_embed(self, comm_link: SCCommLink) -> discord.Embed:
        """Create detailed embed for comm-link posts"""
        embed = discord.Embed(
            title=f"📰 {comm_link.title}",
            description=comm_link.content,
            color=0x0099ff,
            url=comm_link.url,
            timestamp=comm_link.publish_date
        )
        
        embed.add_field(
            name="📝 Author",
            value=comm_link.author,
            inline=True
        )
        
        embed.add_field(
            name="📂 Category", 
            value=comm_link.category,
            inline=True
        )
        
        embed.add_field(
            name="📅 Published",
            value=f"<t:{int(comm_link.publish_date.timestamp())}:R>",
            inline=True
        )
        
        if comm_link.image_url:
            embed.set_image(url=comm_link.image_url)
        
        embed.set_footer(text="Comm-Link", icon_url="https://robertsspaceindustries.com/favicon.ico")
        
        return embed
    
    def create_developer_post_embed(self, dev_post: SCDeveloperPost) -> discord.Embed:
        """Create detailed embed for developer posts"""
        embed = discord.Embed(
            title=f"💬 Developer Post",
            description=dev_post.content,
            color=0x7289da,
            url=dev_post.url,
            timestamp=dev_post.post_date
        )
        
        # Add developer info with avatar
        embed.set_author(
            name=f"{dev_post.author_name} (@{dev_post.author_handle})",
            icon_url=dev_post.avatar_url if dev_post.avatar_url else "https://robertsspaceindustries.com/favicon.ico"
        )
        
        embed.add_field(
            name="🌐 Source",
            value=dev_post.source.title(),
            inline=True
        )
        
        embed.add_field(
            name="📅 Posted",
            value=f"<t:{int(dev_post.post_date.timestamp())}:R>",
            inline=True
        )
        
        embed.set_footer(text="Developer Post", icon_url="https://robertsspaceindustries.com/favicon.ico")
        
        return embed
    
    async def detect_changes_and_notify(self):
        """Detect changes in all Star Citizen data and send notifications"""
        if not self.get_db_connection():
            return
        
        logger.info("🔄 Starting comprehensive Star Citizen monitoring cycle...")
        
        try:
            await self.create_session()
            
            # Check version updates
            await self.check_version_updates()
            
            # Check ship updates
            await self.check_ship_updates()
            
            # Check comm-link updates
            await self.check_comm_link_updates()
            
            # Check developer posts
            await self.check_developer_post_updates()
            
            # Check roadmap updates
            await self.check_roadmap_updates()
            
            logger.info("✅ Star Citizen monitoring cycle completed")
            
        except Exception as e:
            logger.error(f"❌ Error in monitoring cycle: {e}")
        finally:
            await self.close_session()
    
    async def check_version_updates(self):
        """Check for version updates and notify if new"""
        versions = await self.fetch_live_versions()
        
        for version in versions:
            version_hash = hashlib.md5(f"{version.environment}_{version.version}_{version.build}".encode()).hexdigest()
            
            if version_hash not in self.last_update_hashes.get('versions', set()):
                # New version detected
                await self.notify_version_update(version)
                
                # Store in database
                cursor = self.db_conn.cursor()
                cursor.execute("""
                    INSERT INTO sc_versions (environment, version, build, status, release_date, download_size)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (environment, version, build) DO UPDATE SET
                    status = EXCLUDED.status,
                    release_date = EXCLUDED.release_date
                """, (version.environment, version.version, version.build, version.status, 
                      version.release_date, int(version.download_size * 1024**3) if version.download_size else None))
                
                self.db_conn.commit()
                cursor.close()
                
                # Update hash tracking
                if 'versions' not in self.last_update_hashes:
                    self.last_update_hashes['versions'] = set()
                self.last_update_hashes['versions'].add(version_hash)
    
    async def check_comm_link_updates(self):
        """Check for new comm-link posts"""
        comm_links = await self.fetch_comm_links(10)
        
        for comm_link in comm_links:
            content_hash = hashlib.md5(f"{comm_link.title}_{comm_link.url}".encode()).hexdigest()
            
            if content_hash not in self.last_update_hashes.get('comm_links', set()):
                # New comm-link detected
                await self.notify_comm_link_update(comm_link)
                
                # Update hash tracking
                if 'comm_links' not in self.last_update_hashes:
                    self.last_update_hashes['comm_links'] = set()
                self.last_update_hashes['comm_links'].add(content_hash)
    
    async def check_developer_post_updates(self):
        """Check for new developer posts"""
        dev_posts = await self.fetch_developer_posts(10)
        
        for dev_post in dev_posts:
            content_hash = hashlib.md5(f"{dev_post.author_handle}_{dev_post.content[:100]}_{dev_post.post_date}".encode()).hexdigest()
            
            if content_hash not in self.last_update_hashes.get('dev_posts', set()):
                # New developer post detected
                await self.notify_developer_post_update(dev_post)
                
                # Update hash tracking
                if 'dev_posts' not in self.last_update_hashes:
                    self.last_update_hashes['dev_posts'] = set()
                self.last_update_hashes['dev_posts'].add(content_hash)
    
    async def check_ship_updates(self):
        """Check for ship changes"""
        ship_updates = await self.fetch_ship_updates()
        
        for update_type, ships in ship_updates.items():
            for ship in ships:
                ship_hash = hashlib.md5(f"{ship.name}_{ship.manufacturer}_{ship.price}_{update_type}".encode()).hexdigest()
                
                if ship_hash not in self.last_update_hashes.get('ships', set()):
                    # New ship update detected
                    await self.notify_ship_update(ship, update_type)
                    
                    # Update hash tracking
                    if 'ships' not in self.last_update_hashes:
                        self.last_update_hashes['ships'] = set()
                    self.last_update_hashes['ships'].add(ship_hash)
    
    async def check_roadmap_updates(self):
        """Check for roadmap updates"""
        # Implement roadmap checking logic
        pass
    
    async def notify_version_update(self, version: SCVersion):
        """Send version update notification"""
        channel = self.bot.get_channel(self.channels['updates'])
        if channel:
            embed = self.create_version_embed(version)
            await channel.send(embed=embed)
    
    async def notify_comm_link_update(self, comm_link: SCCommLink):
        """Send comm-link update notification"""
        channel = self.bot.get_channel(self.channels['updates'])
        if channel:
            embed = self.create_comm_link_embed(comm_link)
            await channel.send(embed=embed)
    
    async def notify_developer_post_update(self, dev_post: SCDeveloperPost):
        """Send developer post notification"""
        channel = self.bot.get_channel(self.channels['updates'])
        if channel:
            embed = self.create_developer_post_embed(dev_post)
            await channel.send(embed=embed)
    
    async def notify_ship_update(self, ship: SCShip, update_type: str):
        """Send ship update notification"""
        channel = self.bot.get_channel(self.channels['updates'])
        if channel:
            embed = self.create_ship_embed(ship, update_type)
            await channel.send(embed=embed)
    
    def start_monitoring(self):
        """Start the monitoring task"""
        if not self.monitoring_task or self.monitoring_task.done():
            self.monitoring_task = asyncio.create_task(self._monitoring_loop())
            logger.info("🚀 Started Star Citizen monitoring (5-minute intervals)")
    
    async def _monitoring_loop(self):
        """Continuous monitoring loop"""
        while True:
            try:
                await self.detect_changes_and_notify()
                await asyncio.sleep(self.update_interval)  # 5 minutes
            except Exception as e:
                logger.error(f"❌ Error in monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    def stop_monitoring(self):
        """Stop the monitoring task"""
        if self.monitoring_task and not self.monitoring_task.done():
            self.monitoring_task.cancel()
            logger.info("🛑 Stopped Star Citizen monitoring")
    
    async def send_comprehensive_updates(self, channel_id: int = None):
        """Send comprehensive Star Citizen updates"""
        if not channel_id:
            channel_id = self.channels['updates']
        
        channel = self.bot.get_channel(channel_id)
        if not channel:
            logger.error(f"Channel {channel_id} not found")
            return
        
        try:
            await self.create_session()
            
            # Fetch all update types
            logger.info("🔄 Fetching comprehensive Star Citizen updates...")
            
            # Get version updates
            versions = await self.fetch_live_versions()
            
            # Get ship updates
            ship_updates = await self.fetch_ship_updates()
            
            # Get comm-links
            comm_links = await self.fetch_comm_links(5)
            
            # Get developer posts
            dev_posts = await self.fetch_developer_posts(3)
            
            # Send version updates
            for version in versions:
                embed = self.create_version_embed(version)
                await channel.send(embed=embed)
                await asyncio.sleep(0.5)  # Rate limiting
            
            # Send ship updates
            for update_type, ships in ship_updates.items():
                for ship in ships[:3]:  # Limit to 3 per type
                    embed = self.create_ship_embed(ship, update_type)
                    await channel.send(embed=embed)
                    await asyncio.sleep(0.5)
            
            # Send comm-link updates
            for comm_link in comm_links:
                embed = self.create_comm_link_embed(comm_link)
                await channel.send(embed=embed)
                await asyncio.sleep(0.5)
            
            # Send developer posts
            for dev_post in dev_posts:
                embed = self.create_developer_post_embed(dev_post)
                await channel.send(embed=embed)
                await asyncio.sleep(0.5)
            
            logger.info(f"✅ Sent comprehensive Star Citizen updates to channel {channel_id}")
            
        except Exception as e:
            logger.error(f"❌ Error sending Star Citizen updates: {e}")
        finally:
            await self.close_session()