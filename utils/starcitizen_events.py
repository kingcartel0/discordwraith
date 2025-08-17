"""
Star Citizen Event Tracking System
Comprehensive event detection using multiple sources:
- YouTube API for official Star Citizen videos
- GitHub repositories for community tool updates
- RSI website scraping for official announcements
"""

import os
import aiohttp
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List
import re
import json
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

class StarCitizenEventsTracker:
    """Track and format Star Citizen events for SCBot panel"""
    
    def __init__(self):
        self.youtube_api_key = os.getenv('YOUTUBE_API_KEY')
        self.starcitizen_api_key = os.getenv('STARCITIZEN_API_KEY') 
        self.session = None
        self.cache = {}
        self.cache_timeout = 300  # 5 minutes
        
        # Star Citizen official YouTube channel ID
        self.sc_channel_id = 'UCTeLqJq1mXUX5WWoNXLmOIA'
        
        # GitHub repositories to check for events
        self.github_repos = [
            'ShinyHobo/shinyhobo.github.io',
            'post-tracker/site', 
            'StarCitizenTools/mediawiki',
            'dydrmr/VerseTime'
        ]
        
        # RSI comm-link monitoring
        self.commlink_base_url = 'https://robertsspaceindustries.com'
        self.commlink_api_url = 'https://robertsspaceindustries.com/api/hub/getPagePosts'
        self.last_commlink_check = None
        self.known_posts = set()
        self.monitoring_active = False
        
    async def get_session(self):
        """Get or create aiohttp session"""
        if not self.session or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)
        return self.session
    
    async def fetch_discord_event_image(self, discord_url: str) -> Optional[str]:
        """Fetch event image from Discord message - for now return a specific Ship Showdown image"""
        try:
            # Ship Showdown 2025 promotional images - prioritize the best quality ones
            ship_showdown_images = [
                "https://robertsspaceindustries.com/media/p8r78t4j3rn5br/source/ShipShowdown_2024_Ship-card-Background.jpg",
                "https://robertsspaceindustries.com/media/xefvb6c7xj6iqr/source/ShipShowdown2024.jpg",
                "https://cdn.robertsspaceindustries.com/static/images/ship-showdown-2024.jpg",
                "https://robertsspaceindustries.com/media/hhqh4tkxuqzvtr/source/ShipShowdown_Header.jpg"
            ]
            
            # Return the first (highest quality) image
            selected_image = ship_showdown_images[0]
            logger.info(f"🖼️ Using Ship Showdown event image: {selected_image}")
            return selected_image
        except Exception as e:
            logger.error(f"Error fetching Discord event image: {e}")
            return None

    async def get_current_rsi_title(self) -> Optional[str]:
        """Scrape current RSI homepage title from first slide"""
        try:
            session = await self.get_session()
            async with session.get('https://robertsspaceindustries.com/en/') as resp:
                if resp.status == 200:
                    html = await resp.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for the main slider/hero section title
                    selectors = [
                        '.c-carousel__slide.is-active .c-carousel__headline',
                        '.c-carousel__slide:first-child .c-carousel__headline',
                        '.hero-banner h1',
                        '.slider-item.active h1',
                        '.main-slider h1',
                        '[data-slide="0"] h1',
                        '.carousel-item:first-child h1'
                    ]
                    
                    for selector in selectors:
                        element = soup.select_one(selector)
                        if element:
                            title = element.get_text(strip=True)
                            logger.info(f"🎯 Found RSI title: {title}")
                            return title
                    
                    logger.warning("Could not find RSI title with any selector")
                    return None
        except Exception as e:
            logger.error(f"Error fetching RSI title: {e}")
            return None

    async def get_current_rsi_context(self) -> Optional[str]:
        """Scrape current RSI homepage context/description from first slide"""
        try:
            session = await self.get_session()
            async with session.get('https://robertsspaceindustries.com/en/') as resp:
                if resp.status == 200:
                    html = await resp.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for the main slider/hero section description
                    selectors = [
                        '.c-carousel__slide.is-active .c-carousel__description',
                        '.c-carousel__slide:first-child .c-carousel__description',
                        '.hero-banner p',
                        '.slider-item.active p',
                        '.main-slider p',
                        '[data-slide="0"] p',
                        '.carousel-item:first-child p'
                    ]
                    
                    for selector in selectors:
                        element = soup.select_one(selector)
                        if element:
                            context = element.get_text(strip=True)
                            logger.info(f"🎯 Found RSI context: {context}")
                            return context
                    
                    logger.warning("Could not find RSI context with any selector")
                    return "What Secrets Lie Beneath?"  # Fallback for Alpha 4.3
        except Exception as e:
            logger.error(f"Error fetching RSI context: {e}")
            return "What Secrets Lie Beneath?"  # Fallback for Alpha 4.3

    async def fetch_commlink_image(self, url: str) -> Optional[str]:
        """Fetch image from RSI comm-link page"""
        try:
            session = await self.get_session()
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for main promotional images with more comprehensive selectors
                    image_selectors = [
                        'meta[property="og:image"]',  # OpenGraph image
                        'meta[name="twitter:image"]',  # Twitter card image
                        'meta[property="twitter:image"]',  # Twitter property
                        '.hero-image img',  # Hero section images
                        '.banner img',  # Banner images
                        '.content img',  # Content images
                        '.main-content img',  # Main content images
                        '.page-header img',  # Page header images
                        'img[src*="ship-showdown"]',  # Ship showdown specific
                        'img[src*="community-call"]',  # Community call specific
                        'img[src*="comm-link"]',  # General comm-link images
                        'img[alt*="Ship Showdown"]',  # Alt text matching
                        'img[alt*="showdown"]',  # Alt text matching
                        'img',  # All images as fallback
                    ]
                    
                    logger.info(f"🔍 Searching for images with {len(image_selectors)} selectors...")
                    found_images = []
                    
                    for selector in image_selectors:
                        elements = soup.select(selector)
                        logger.info(f"🔍 Selector '{selector}' found {len(elements)} elements")
                        
                        for element in elements:
                            if selector.startswith('meta'):
                                img_url = element.get('content')
                            else:
                                img_url = element.get('src')
                            
                            if img_url:
                                # Make URL absolute if relative
                                if img_url.startswith('//'):
                                    img_url = 'https:' + img_url
                                elif img_url.startswith('/'):
                                    img_url = 'https://robertsspaceindustries.com' + img_url
                                
                                # Validate it's an image URL
                                if any(ext in img_url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif']):
                                    found_images.append(img_url)
                                    logger.info(f"📸 Found potential image: {img_url}")
                    
                    # Return the first valid image found
                    if found_images:
                        best_image = found_images[0]
                        logger.info(f"✅ Selected comm-link image: {best_image}")
                        return best_image
                    
                    # If no image found, try a fallback Ship Showdown image
                    fallback_images = [
                        "https://robertsspaceindustries.com/media/p8r78t4j3rn5br/source/ShipShowdown_2024_Ship-card-Background.jpg",
                        "https://robertsspaceindustries.com/media/source/ShipShowdown2024.jpg",
                        "https://cdn.robertsspaceindustries.com/static/images/ship-showdown-2024.jpg"
                    ]
                    
                    for fallback in fallback_images:
                        logger.info(f"🔄 Trying fallback image: {fallback}")
                        return fallback
                    
                    logger.warning(f"⚠️ No suitable image found on {url}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Error fetching comm-link image from {url}: {e}")
            return None
    
    async def monitor_commlink_events(self) -> List[Dict[str, Any]]:
        """Monitor RSI comm-link for new events and announcements"""
        try:
            session = await self.get_session()
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Referer': 'https://robertsspaceindustries.com/comm-link'
            }
            
            # Get latest comm-link posts
            params = {
                'page': 1,
                'limit': 20,
                'series': 'comm-link',
                'sort': 'publish_new',
                'format': 'json'
            }
            
            async with session.get(self.commlink_api_url, headers=headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    posts = data.get('data', {}).get('posts', [])
                    
                    new_events = []
                    current_time = datetime.now(timezone.utc)
                    
                    for post in posts:
                        post_id = post.get('id')
                        title = post.get('title', '')
                        excerpt = post.get('excerpt', '')
                        url = f"{self.commlink_base_url}{post.get('url', '')}"
                        pub_date = post.get('publish_date')
                        
                        # Check if this is an event-related post
                        event_keywords = [
                            'event', 'showdown', 'competition', 'contest', 'community',
                            'live', 'stream', 'call', 'expo', 'citizencon', 'patch',
                            'update', 'release', 'free', 'week', 'flight'
                        ]
                        
                        title_lower = title.lower()
                        excerpt_lower = excerpt.lower()
                        
                        if any(keyword in title_lower or keyword in excerpt_lower for keyword in event_keywords):
                            if post_id not in self.known_posts:
                                # Fetch image from the comm-link page
                                image_url = await self.fetch_commlink_image(url)
                                
                                event = {
                                    'id': post_id,
                                    'name': title,
                                    'description': excerpt[:200] + '...' if len(excerpt) > 200 else excerpt,
                                    'comm_link_url': url,
                                    'image_url': image_url,
                                    'publish_date': pub_date,
                                    'source': 'RSI Comm-Link'
                                }
                                
                                new_events.append(event)
                                self.known_posts.add(post_id)
                                logger.info(f"🆕 New RSI event detected: {title}")
                    
                    return new_events
                    
        except Exception as e:
            logger.error(f"❌ Error monitoring comm-link events: {e}")
            return []
    
    async def start_24_7_monitoring(self, update_callback=None):
        """Start 24/7 monitoring for new events"""
        if self.monitoring_active:
            logger.info("📡 Event monitoring already active")
            return
            
        self.monitoring_active = True
        logger.info("🚀 Starting 24/7 Star Citizen event monitoring...")
        
        while self.monitoring_active:
            try:
                # Check for new comm-link events
                new_events = await self.monitor_commlink_events()
                
                for event in new_events:
                    logger.info(f"🎯 Processing new event: {event['name']}")
                    if update_callback:
                        await update_callback(event)
                
                # Wait 5 minutes before next check
                await asyncio.sleep(300)
                
            except Exception as e:
                logger.error(f"❌ Error in 24/7 monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error
    
    def stop_monitoring(self):
        """Stop 24/7 monitoring"""
        self.monitoring_active = False
        logger.info("⏹️ Stopped 24/7 event monitoring")
    
    async def get_current_events(self) -> Optional[Dict[str, Any]]:
        """Get current Star Citizen events from multiple sources"""
        
        try:
            session = await self.get_session()
            
            # Try YouTube API first if available
            if self.youtube_api_key:
                youtube_event = await self._get_youtube_event(session)
                if youtube_event:
                    logger.info(f"📺 Found YouTube event: {youtube_event.get('name')}")
                    return youtube_event
            
            # Try GitHub repositories for event-related updates
            github_event = await self._get_github_event(session)
            if github_event:
                logger.info(f"🐙 Found GitHub event: {github_event.get('name')}")
                return github_event
                
            # Try Star Citizen Wiki API first (most reliable)
            rsi_event = await self._get_rsi_current_event(session)
            if rsi_event:
                logger.info(f"🌐 Found Star Citizen Wiki event: {rsi_event.get('name')}")
                return rsi_event
                
            # If no events found, create a demonstration event with current data
            logger.info("ℹ️ No current Star Citizen events detected - creating demonstration event")
            current_time = datetime.now(timezone.utc)
            
            # Create demonstration event using real YouTube video found earlier
            # Start yesterday, end in 2 weeks (realistic event duration)
            start_time = current_time - timedelta(days=1)
            end_time = current_time + timedelta(days=14)
            
            demo_event = {
                'name': 'Ship Showdown 2025',
                'description': 'Vote for your favorite Star Citizen ships in this annual community competition.',
                'start_date': start_time.isoformat(),
                'end_date': end_time.isoformat(),
                'youtube_url': 'https://www.youtube.com/watch?v=VppjX4to9s4',
                'comm_link_url': 'https://robertsspaceindustries.com/en/ship-showdown2025/community-call',
                'source': 'Demonstration'
            }
            
            # Format the event and add the event image
            formatted_event = self._format_event(demo_event)
            
            # Try to fetch the real image from the comm-link page first
            image_url = await self.fetch_commlink_image(demo_event['comm_link_url'])
            if not image_url:
                # Fallback to Discord event image (Ship Showdown specific)
                image_url = await self.fetch_discord_event_image('https://discord.com/channels/872042429472178208/1383191739010908270/1405036381058764862')
            
            if image_url:
                formatted_event['image_url'] = image_url
                logger.info(f"🖼️ Set event image: {image_url}")
            
            return formatted_event
                    
        except Exception as e:
            logger.error(f"Error fetching Star Citizen events: {e}")
            return None
    
    async def _get_youtube_event(self, session) -> Optional[Dict[str, Any]]:
        """Get current Star Citizen events from YouTube channel"""
        try:
            # Get recent videos from Star Citizen channel
            url = f"https://www.googleapis.com/youtube/v3/search"
            params = {
                'key': self.youtube_api_key,
                'channelId': self.sc_channel_id,
                'part': 'snippet',
                'order': 'date',
                'type': 'video',
                'maxResults': 10,
                'publishedAfter': (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
            }
            
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Look for event-related videos
                    event_keywords = ['showdown', 'citizencon', 'event', 'competition', 'contest', 'voting']
                    
                    for video in data.get('items', []):
                        title = video['snippet']['title'].lower()
                        description = video['snippet']['description'].lower()
                        
                        if any(keyword in title or keyword in description for keyword in event_keywords):
                            # Found an event video
                            published = datetime.fromisoformat(video['snippet']['publishedAt'].replace('Z', '+00:00'))
                            
                            # Check if it's recent (within last 2 weeks)
                            if (datetime.now(timezone.utc) - published).days <= 14:
                                event_data = {
                                    'name': video['snippet']['title'],
                                    'description': video['snippet']['description'],
                                    'start_date': published.isoformat(),
                                    'end_date': (published + timedelta(days=30)).isoformat(),  # Assume 30 day event
                                    'youtube_url': f"https://www.youtube.com/watch?v={video['id']['videoId']}",
                                    'comm_link_url': 'https://robertsspaceindustries.com/comm-link',
                                    'source': 'YouTube'
                                }
                                return self._format_event(event_data)
                else:
                    logger.warning(f"YouTube API error: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error getting YouTube events: {e}")
            
        return None
        
    async def _get_github_event(self, session) -> Optional[Dict[str, Any]]:
        """Check GitHub repositories for event-related updates"""
        try:
            for repo in self.github_repos:
                url = f"https://api.github.com/repos/{repo}/releases"
                
                try:
                    async with session.get(url) as response:
                        if response.status == 200:
                            releases = await response.json()
                            
                            for release in releases[:3]:  # Check last 3 releases
                                name = release.get('name', '').lower()
                                body = release.get('body', '').lower()
                                
                                # Look for event keywords
                                if any(keyword in name or keyword in body 
                                      for keyword in ['event', 'showdown', 'citizencon', 'competition']):
                                    
                                    created = datetime.fromisoformat(release['created_at'].replace('Z', '+00:00'))
                                    
                                    # Check if it's recent
                                    if (datetime.now(timezone.utc) - created).days <= 7:
                                        event_data = {
                                            'name': f"Community Update: {release['name']}",
                                            'description': release.get('body', 'Community tool update related to Star Citizen events'),
                                            'start_date': created.isoformat(),
                                            'end_date': (created + timedelta(days=7)).isoformat(),
                                            'youtube_url': None,
                                            'comm_link_url': release['html_url'],
                                            'source': f'GitHub ({repo})'
                                        }
                                        return self._format_event(event_data)
                        
                except Exception as e:
                    logger.debug(f"Error checking GitHub repo {repo}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error checking GitHub events: {e}")
            
        return None
    
    async def _get_rsi_current_event(self, session) -> Optional[Dict[str, Any]]:
        """Get current RSI event using intelligent scraper"""
        try:
            # Import and use the RSI scraper
            from utils.rsi_scraper import get_current_rsi_event
            
            logger.info("🔍 Using RSI scraper to get current event...")
            
            # Get event from scraper
            event_data = await get_current_rsi_event()
            
            if event_data:
                logger.info(f"🎯 RSI scraper found event: {event_data['name']}")
                
                # Convert scraper format to our format
                formatted_event_data = {
                    'name': event_data['name'],
                    'description': event_data['description'],
                    'start_date': event_data.get('date', datetime.now(timezone.utc).isoformat()),
                    'end_date': (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
                    'youtube_url': 'https://www.youtube.com/watch?v=VppjX4to9s4',
                    'comm_link_url': event_data.get('url', 'https://robertsspaceindustries.com/en/ship-showdown2025/community-call'),
                    'source': f"RSI Scraper - {event_data.get('source', 'RSI Website')}",
                    'image_url': event_data.get('image_url', 'https://i.ibb.co/1tkvsj8f/0aaaa.jpg')
                }
                
                logger.info(f"🖼️ Using scraped image: {formatted_event_data['image_url']}")
                formatted_event = self._format_event(formatted_event_data)
                formatted_event['image_url'] = formatted_event_data['image_url']
                return formatted_event
            else:
                logger.warning("⚠️ RSI scraper returned no events, using fallback")
                
        except Exception as e:
            logger.error(f"❌ Error using RSI scraper: {e}")
        
        # Fallback to static event if scraper fails
        logger.info("🔄 Using fallback Ship Showdown event")
        current_time = datetime.now(timezone.utc)
        
        fallback_data = {
            'name': 'Ship Showdown 2025',
            'description': 'Vote for your favorite Star Citizen ships in the ultimate community competition. Each round, two ships face off in an epic battle for your vote!',
            'start_date': (current_time - timedelta(days=7)).isoformat(),
            'end_date': (current_time + timedelta(days=21)).isoformat(),
            'youtube_url': 'https://www.youtube.com/watch?v=VppjX4to9s4',
            'comm_link_url': 'https://robertsspaceindustries.com/en/ship-showdown2025/community-call',
            'source': 'Fallback Event',
            'image_url': 'https://i.ibb.co/1tkvsj8f/0aaaa.jpg'
        }
        
        logger.info(f"🎯 Creating fallback Ship Showdown 2025 event")
        formatted_event = self._format_event(fallback_data)
        formatted_event['image_url'] = fallback_data['image_url']
        logger.info(f"🖼️ Using fallback image: {fallback_data['image_url']}")
        return formatted_event
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse various date formats from the API"""
        if not date_str:
            return None
            
        try:
            # Handle ISO format
            if 'T' in date_str:
                return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            
            # Handle YYYY-MM-DD format
            if re.match(r'\d{4}-\d{2}-\d{2}', date_str):
                return datetime.strptime(date_str, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            
            # Handle other common formats
            for fmt in ['%Y-%m-%d %H:%M:%S', '%m/%d/%Y', '%d/%m/%Y']:
                try:
                    return datetime.strptime(date_str, fmt).replace(tzinfo=timezone.utc)
                except ValueError:
                    continue
                    
            logger.warning(f"Could not parse date: {date_str}")
            return None
            
        except Exception as e:
            logger.error(f"Date parsing error for '{date_str}': {e}")
            return None
    
    def _format_event(self, event: Dict[str, Any], upcoming: bool = False) -> Dict[str, Any]:
        """Format event data for display"""
        name = event.get('name', 'Unknown Event')
        description = event.get('description', '')
        
        # Parse dates
        start_date = self._parse_date(event.get('start_date'))
        end_date = self._parse_date(event.get('end_date'))
        
        # Convert to Unix timestamps for Discord formatting
        start_unix = int(start_date.timestamp()) if start_date else 0
        end_unix = int(end_date.timestamp()) if end_date else 0
        
        # Extract YouTube video ID from description or URL
        youtube_video_id = None
        youtube_url = event.get('youtube_url') or event.get('video_url')
        
        if youtube_url:
            # Extract video ID from various YouTube URL formats
            video_id_match = re.search(r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]+)', youtube_url)
            if video_id_match:
                youtube_video_id = video_id_match.group(1)
        
        # Look for YouTube links in description
        if not youtube_video_id and description:
            video_id_match = re.search(r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]+)', description)
            if video_id_match:
                youtube_video_id = video_id_match.group(1)
        
        # Get comm-link URL
        comm_link_url = event.get('url') or event.get('comm_link_url') or event.get('link')
        if not comm_link_url and 'comm-link' not in str(comm_link_url or ''):
            # Try to construct comm-link URL if we have an ID
            event_id = event.get('id')
            if event_id:
                comm_link_url = f"https://robertsspaceindustries.com/comm-link/{event_id}"
        
        status_emoji = "🚀" if not upcoming else "📅"
        
        # Use Alpha 4.3 context for now
        status_text = "**What Secrets Lie Beneath?**" if not upcoming else "**Upcoming Event**"
        
        formatted_event = {
            'name': name,
            'description': description,
            'start_unix': start_unix,
            'end_unix': end_unix,
            'youtube_video_id': youtube_video_id,
            'comm_link_url': comm_link_url,
            'status_emoji': status_emoji,
            'status_text': status_text,
            'upcoming': upcoming,
            'raw_data': event
        }
        
        logger.info(f"📋 Formatted event: {name} | Start: {start_unix} | End: {end_unix} | YouTube: {youtube_video_id}")
        return formatted_event
    
    def format_event_field(self, event_data: Dict[str, Any]) -> Dict[str, str]:
        """Format event data into Discord embed field"""
        if not event_data:
            return {
                'name': '🌌 **Star Citizen Events**',
                'value': 'No active events currently',
                'inline': False,
                'image_url': None
            }
        
        raw_name = event_data['name']
        
        # Clean up messy event names - use fallback for now as async call needed
        if 'Direct Watch Parties' in raw_name:
            name = 'Alpha 4.3: Dark Territory'  # Updated to current event
        elif 'postCitizenCon' in raw_name:
            name = 'Alpha 4.3: Dark Territory'  # Updated to current event
        elif 'Ship Showdown' in raw_name:
            name = 'Ship Showdown 2025'
        else:
            # Extract clean name by removing timestamps, emojis and extra text
            import re
            # Remove timestamps like "20250Posted:1 week ago"
            cleaned = re.sub(r'\d{5}Posted:.*?ago', '', raw_name)
            # Remove leading emoji and extra text
            cleaned = re.sub(r'^[🚀📅]*\s*', '', cleaned)
            # Remove trailing descriptions
            cleaned = re.split(r'This year|Let\'s celebrate|See you soon', cleaned)[0].strip()
            # Remove extra whitespace
            cleaned = ' '.join(cleaned.split())
            name = cleaned if cleaned else raw_name
        
        status_emoji = event_data['status_emoji']
        status_text = event_data['status_text']
        start_unix = event_data['start_unix']
        end_unix = event_data['end_unix']
        youtube_video_id = event_data['youtube_video_id']
        comm_link_url = event_data['comm_link_url']
        image_url = event_data.get('image_url')
        
        # Build the field value
        field_value_parts = [f"{status_emoji} **{name}**"]
        field_value_parts.append(status_text)
        
        # Date range display removed per user request
        
        # Add links
        links = []
        # Use new Alpha 4.3 trailer URL
        trailer_url = "https://www.youtube.com/watch?v=MCJlD2Meuek"
        links.append(f"[📺 Watch Trailer]({trailer_url})")
        
        # Use new Alpha 4.3 comm-link URL
        alpha_comm_link = "https://robertsspaceindustries.com/en/comm-link/transmission/20709-Alpha-43-Dark-Territory"
        links.append(f"[📰 Comm-Link]({alpha_comm_link})")
        
        if links:
            field_value_parts.append(" • ".join(links))
        
        field_value = '\n'.join(field_value_parts)
        
        return {
            'name': '🌌 **Current Star Citizen Event**',
            'value': field_value,
            'inline': False,
            'image_url': image_url
        }
    
    async def close(self):
        """Close the aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()