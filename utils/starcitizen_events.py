"""
Star Citizen Event Tracking System
Uses starcitizen-api.com to fetch current events and display them in the SCBot panel
"""

import os
import aiohttp
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any
import re

logger = logging.getLogger(__name__)

class StarCitizenEventsTracker:
    """Track and format Star Citizen events for SCBot panel"""
    
    def __init__(self):
        self.api_key = os.getenv('STARCITIZEN_API_KEY')
        self.session = None
        self.cache = {}
        self.cache_timeout = 300  # 5 minutes
        
    async def get_session(self):
        """Get or create aiohttp session"""
        if not self.session or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)
        return self.session
    
    async def get_current_events(self) -> Optional[Dict[str, Any]]:
        """Get current Star Citizen events from API"""
        if not self.api_key:
            logger.warning("STARCITIZEN_API_KEY not found")
            return None
            
        try:
            session = await self.get_session()
            # Use the starcitizen-api.com events endpoint
            url = f"https://api.starcitizen-api.com/{self.api_key}/v1/live/events"
            
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('success') and data.get('data'):
                        events = data['data']
                        logger.info(f"✅ Fetched {len(events)} Star Citizen events")
                        
                        # Find the current active event
                        current_time = datetime.now(timezone.utc)
                        for event in events:
                            start_date = self._parse_date(event.get('start_date'))
                            end_date = self._parse_date(event.get('end_date'))
                            
                            if start_date and end_date:
                                if start_date <= current_time <= end_date:
                                    logger.info(f"📅 Found active event: {event.get('name', 'Unknown')}")
                                    return self._format_event(event)
                        
                        # If no active event, return the most recent upcoming event
                        future_events = []
                        for event in events:
                            start_date = self._parse_date(event.get('start_date'))
                            if start_date and start_date > current_time:
                                future_events.append((start_date, event))
                        
                        if future_events:
                            future_events.sort(key=lambda x: x[0])  # Sort by start date
                            next_event = future_events[0][1]
                            logger.info(f"📅 Found upcoming event: {next_event.get('name', 'Unknown')}")
                            return self._format_event(next_event, upcoming=True)
                        
                        logger.info("ℹ️ No current or upcoming events found")
                        return None
                else:
                    logger.error(f"API error: {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error fetching Star Citizen events: {e}")
            return None
    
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
        status_text = "**Currently Active**" if not upcoming else "**Upcoming Event**"
        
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
                'inline': False
            }
        
        name = event_data['name']
        status_emoji = event_data['status_emoji']
        status_text = event_data['status_text']
        start_unix = event_data['start_unix']
        end_unix = event_data['end_unix']
        youtube_video_id = event_data['youtube_video_id']
        comm_link_url = event_data['comm_link_url']
        
        # Build the field value
        field_value_parts = [f"{status_emoji} **{name}**"]
        field_value_parts.append(status_text)
        
        if start_unix and end_unix:
            field_value_parts.append(f"**Start:** <t:{start_unix}:F>")
            field_value_parts.append(f"**End:** <t:{end_unix}:F>")
        
        # Add links
        links = []
        if youtube_video_id:
            youtube_embed_url = f"https://www.youtube.com/watch?v={youtube_video_id}"
            links.append(f"[📺 Watch Trailer]({youtube_embed_url})")
        
        if comm_link_url:
            links.append(f"[📰 Comm-Link]({comm_link_url})")
        
        if links:
            field_value_parts.append(" • ".join(links))
        
        field_value = '\n'.join(field_value_parts)
        
        return {
            'name': '🌌 **Current Star Citizen Event**',
            'value': field_value,
            'inline': False
        }
    
    async def close(self):
        """Close the aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()