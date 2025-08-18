"""
Working Star Citizen Verification System - Built from scratch
Simple, reliable verification using RSI handle validation and profile checking
"""

import discord
import aiohttp
import asyncio
import random
import string
import logging
import re
import psycopg2
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
import os
import time # Import time module

logger = logging.getLogger(__name__)

class WorkingSCVerifier:
    """Simple, working Star Citizen verification system"""

    def __init__(self):
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }

    async def get_session(self):
        """Get or create aiohttp session"""
        if not self.session or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(headers=self.headers, timeout=timeout)
        return self.session

    async def validate_rsi_handle(self, handle: str) -> bool:
        """Check if RSI handle exists by accessing the profile page"""
        try:
            session = await self.get_session()
            url = f"https://robertsspaceindustries.com/citizens/{handle}"

            async with session.get(url) as response:
                if response.status == 200:
                    text = await response.text()
                    # Check if profile exists (not a 404 page)
                    return "Page not found" not in text and "This page does not exist" not in text
                return False
        except Exception as e:
            logger.error(f"Error validating RSI handle {handle}: {e}")
            return False

    async def get_profile_data(self, handle: str) -> Optional[Dict[str, Any]]:
        """Get basic profile data from RSI profile"""
        try:
            session = await self.get_session()
            url = f"https://robertsspaceindustries.com/citizens/{handle}"

            async with session.get(url) as response:
                if response.status != 200:
                    return None

                html = await response.text()

                # Extract basic profile info using simple string parsing
                profile_data = {
                    'handle': handle,
                    'exists': True,
                    'verified': False
                }

                # Check for enlisted date pattern - comprehensive patterns for RSI website
                enlisted_patterns = [
                    # New RSI website patterns
                    r'Enlisted</span>.*?<strong[^>]*class="value"[^>]*>([^<]+)</strong>',
                    r'Enlisted</span>.*?<span[^>]*class="value"[^>]*>([^<]+)</span>',
                    r'<span[^>]*class="label"[^>]*>Enlisted</span>.*?<span[^>]*class="value"[^>]*>([^<]+)</span>',
                    r'<dt[^>]*>Enlisted</dt>\s*<dd[^>]*>([^<]+)</dd>',
                    r'<span[^>]*>Enlisted</span>.*?<span[^>]*>([A-Z][a-z]{2}\s+\d{1,2},\s+\d{4})</span>',
                    r'Enlisted[:\s]*<[^>]*class="value"[^>]*>([^<]+)',
                    # Fallback patterns
                    r'Enlisted\s*([A-Z][a-z]{2}\s+\d{1,2},\s+\d{4})',
                    r'Enlisted[:\s]*([A-Z][a-z]{2}\s+\d{1,2},\s+\d{4})',
                    # More flexible patterns
                    r'enlisted.*?([A-Z][a-z]{2}\s+\d{1,2},\s+\d{4})',
                    r'[Mm]ember\s+since[:\s]*([A-Z][a-z]{2}\s+\d{1,2},\s+\d{4})',
                    r'[Jj]oined[:\s]*([A-Z][a-z]{2}\s+\d{1,2},\s+\d{4})',
                ]
                
                enlisted_match = None
                for pattern in enlisted_patterns:
                    enlisted_match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
                    if enlisted_match:
                        break
                
                if enlisted_match:
                        date_str = re.sub(r'<[^>]+>', '', enlisted_match.group(1)).strip()
                        # Clean up any extra whitespace or newlines
                        date_str = re.sub(r'\s+', ' ', date_str).strip()
                        
                        try:
                            # Parse the date and convert to Unix timestamp for Discord
                            dt = datetime.strptime(date_str, '%b %d, %Y')
                            unix_timestamp = int(dt.timestamp())
                            profile_data['enlisted'] = f"<t:{unix_timestamp}:d>"
                            profile_data['enlisted_raw'] = date_str
                            profile_data['enlisted_unix'] = unix_timestamp
                            profile_data['enlisted_date'] = date_str  # Also set enlisted_date for consistency
                            print(f"✅ Parsed enlisted date: {date_str} → Unix: {unix_timestamp}")
                        except ValueError:
                            # Try alternative date formats
                            try:
                                # Try format like "November 15, 2021"
                                dt = datetime.strptime(date_str, '%B %d, %Y')
                                unix_timestamp = int(dt.timestamp())
                                profile_data['enlisted'] = f"<t:{unix_timestamp}:d>"
                                profile_data['enlisted_raw'] = date_str
                                profile_data['enlisted_unix'] = unix_timestamp
                                profile_data['enlisted_date'] = date_str
                                print(f"✅ Parsed enlisted date (full month): {date_str} → Unix: {unix_timestamp}")
                            except Exception as e:
                                print(f"❌ Date parsing error: {e}")
                                # Fallback to original date string if parsing fails
                                profile_data['enlisted'] = date_str
                                profile_data['enlisted_raw'] = date_str
                                profile_data['enlisted_date'] = date_str
                                # Use Star Citizen announcement date as fallback instead of current time
                                profile_data['enlisted_unix'] = int(datetime(2012, 10, 10).timestamp())
                        except Exception as e:
                            print(f"❌ Date parsing error: {e}")
                            # Fallback to original date string if parsing fails
                            profile_data['enlisted'] = date_str
                            profile_data['enlisted_raw'] = date_str
                            profile_data['enlisted_date'] = date_str
                            # Use Star Citizen announcement date as fallback instead of current time
                            profile_data['enlisted_unix'] = int(datetime(2012, 10, 10).timestamp())
                else:
                        # No enlisted date found, set fallback
                        profile_data['enlisted'] = 'Unknown'
                        profile_data['enlisted_raw'] = 'Unknown'
                        profile_data['enlisted_date'] = 'Unknown'
                        profile_data['enlisted_unix'] = int(datetime(2012, 10, 10).timestamp())

                # Check for display name
                display_match = re.search(r'<div[^>]*class="info"[^>]*>.*?<p[^>]*class="entry"[^>]*>(.*?)</p>', html, re.DOTALL)
                if display_match:
                    # Clean HTML tags from display name
                    raw_display_name = display_match.group(1).strip()
                    # Remove HTML tags like <strong class="value">Tim</strong>
                    clean_display_name = re.sub(r'<[^>]+>', '', raw_display_name)
                    profile_data['display_name'] = clean_display_name.strip()
                else:
                    profile_data['display_name'] = "Unknown" # Default if not found

                # Extract avatar/profile image URL
                avatar_patterns = [
                    r'<div[^>]*class="thumb"[^>]*>.*?<img[^>]*src="([^"]*)"',
                    r'<img[^>]*class="thumb"[^>]*src="([^"]*)"',
                    r'<div[^>]*class="avatar"[^>]*>.*?<img[^>]*src="([^"]*)"',
                    r'class="image"[^>]*>.*?<img[^>]*src="([^"]*)"'
                ]

                for pattern in avatar_patterns:
                    avatar_match = re.search(pattern, html, re.DOTALL | re.IGNORECASE)
                    if avatar_match:
                        avatar_url = avatar_match.group(1)
                        # Make sure it's a full URL
                        if avatar_url.startswith('/'):
                            avatar_url = f"https://robertsspaceindustries.com{avatar_url}"
                        profile_data['avatar_url'] = avatar_url
                        break
                else:
                    profile_data['avatar_url'] = None # Default if not found

                # Extract UEE Citizen Record number - be more specific to avoid false matches
                citizen_patterns = [
                    r'UEE Citizen Record #[:\s]*(\d+)',
                    r'Citizen Record #[:\s]*(\d+)',
                    r'UEE\s+Citizen[^#]*#(\d+)',
                    r'Citizen\s+Record[^#]*#(\d+)',
                    # Only look for specific context patterns, not random numbers
                    r'<span[^>]*class="[^"]*label[^"]*"[^>]*>(?:UEE\s+)?Citizen(?:\s+Record)?</span>.*?#(\d+)',
                    # Removed overly broad pattern that matches any "Record" - this was causing incorrect citizen IDs
                ]
                
                for pattern in citizen_patterns:
                    citizen_match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
                    if citizen_match:
                        profile_data['citizen_id'] = f"#{citizen_match.group(1)}"
                        break
                else:
                    # Set to N/A if no actual citizen record found  
                    profile_data['citizen_id'] = 'N/A'

                # Extract Location - improved patterns for RSI website
                location_patterns = [
                    r'Location</span>.*?<strong[^>]*class="value"[^>]*>([^<]+)</strong>',
                    r'Location</span>.*?<span[^>]*class="value"[^>]*>([^<]+)</span>',
                    r'<span[^>]*class="label"[^>]*>Location</span>.*?<span[^>]*class="value"[^>]*>([^<]+)</span>',
                    r'Location[:\s]*<[^>]*class="value"[^>]*>([^<]+)',
                    r'Location[:\s]*([A-Za-z\s,]+)',
                ]
                
                for pattern in location_patterns:
                    location_match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
                    if location_match:
                        location = re.sub(r'<[^>]+>', '', location_match.group(1)).strip()
                        # Clean up whitespace and newlines
                        location = re.sub(r'\s+', ' ', location).strip()
                        if location and location != "Unknown" and location != "N/A" and len(location) > 2:
                            profile_data['location'] = location
                            break
                else:
                    profile_data['location'] = 'N/A'

                # Extract Language - improved patterns for RSI website
                language_patterns = [
                    r'Language</span>.*?<strong[^>]*class="value"[^>]*>([^<]+)</strong>',
                    r'Language</span>.*?<span[^>]*class="value"[^>]*>([^<]+)</span>',
                    r'<span[^>]*class="label"[^>]*>Language</span>.*?<span[^>]*class="value"[^>]*>([^<]+)</span>',
                    r'Fluency</span>.*?<strong[^>]*class="value"[^>]*>([^<]+)</strong>',
                    r'Fluency</span>.*?<span[^>]*class="value"[^>]*>([^<]+)</span>',
                    r'Language[:\s]*<[^>]*class="value"[^>]*>([^<]+)',
                    r'Language[:\s]*([A-Za-z\s,]+)',
                ]
                
                for pattern in language_patterns:
                    language_match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
                    if language_match:
                        language = re.sub(r'<[^>]+>', '', language_match.group(1)).strip()
                        if language and language != "Unknown" and language != "N/A" and len(language) > 1:
                            profile_data['language'] = language
                            break
                else:
                    profile_data['language'] = 'N/A'

                # Extract Organization data - improved patterns for RSI website
                org_patterns = [
                    r'<a[^>]*href="/orgs/([^"]*)"[^>]*>([^<]+)</a>',
                    r'href="/orgs/([^"]*)"[^>]*>.*?<strong[^>]*class="value"[^>]*>([^<]+)</strong>',
                    r'href="/orgs/([^"]*)"[^>]*>.*?<span[^>]*class="value"[^>]*>([^<]+)</span>',
                    r'<div[^>]*class="[^"]*organization[^"]*"[^>]*>.*?<a[^>]*href="[^"]*orgs/([^"]*)"[^>]*>([^<]+)',
                    r'Organization[:\s]*<[^>]*href="[^"]*orgs/([^"]*)"[^>]*>([^<]+)',
                    r'Member of[:\s]*<[^>]*href="[^"]*orgs/([^"]*)"[^>]*>([^<]+)',
                    r'Primary[^>]*>.*?<a[^>]*href="/orgs/([^"]*)"[^>]*>([^<]+)</a>',
                    r'Affiliation[^>]*>.*?<a[^>]*href="/orgs/([^"]*)"[^>]*>([^<]+)</a>',
                ]
                
                for pattern in org_patterns:
                    org_match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
                    if org_match:
                        org_sid = org_match.group(1).strip()
                        org_name = re.sub(r'<[^>]+>', '', org_match.group(2)).strip()
                        if org_name and len(org_name) > 2:
                            # Try to get the banner from the organization page
                            banner_url = f"https://robertsspaceindustries.com/media/dwkdew3c7s4gbr/logo/{org_sid}.jpg"
                            
                            # Try to extract organization rank as fallback when API is down
                            org_rank = None
                            
                            # First, check page title and meta tags for organization rank (most reliable)
                            title_rank_patterns = [
                                rf'{re.escape(org_sid)}\s*\(([^)]+)\)',  # CARTELPMC (Board Member)
                                rf'{re.escape(org_name)}\s*\|\s*{re.escape(org_sid)}\s*\(([^)]+)\)',  # CARTEL | CARTELPMC (Board Member)
                                r'<title>[^<]*\|\s*([^|<]*)\s*-\s*Roberts Space Industries',  # General title pattern
                                r'<meta[^>]*property="og:title"[^>]*content="[^"]*\(([^)]+)\)[^"]*"',  # Meta tag
                            ]
                            
                            for pattern in title_rank_patterns:
                                title_match = re.search(pattern, html, re.IGNORECASE)
                                if title_match:
                                    potential_rank = title_match.group(1).strip()
                                    print(f"🔍 Found potential rank in title/meta: '{potential_rank}'")
                                    # Validate it's actually a rank, not just organization name
                                    rank_words = ['board member', 'ceo', 'director', 'manager', 'senior', 'junior', 'executive', 'colonel', 'admiral', 'commander', 'captain', 'lieutenant', 'sergeant', 'major', 'general', 'member', 'officer', 'recruit', 'founder', 'president', 'vice president']
                                    if any(rank_word in potential_rank.lower() for rank_word in rank_words):
                                        org_rank = potential_rank
                                        print(f"🎖️ Found organization rank from title: '{org_rank}'")
                                        break
                            
                            # Look for rank patterns in the HTML (fallback for when API fails)
                            # Enhanced patterns to better capture organization ranks
                            rank_patterns = [
                                # Specific organization rank patterns
                                r'<span[^>]*class="[^"]*rank[^"]*"[^>]*>([^<]+)</span>',
                                r'<td[^>]*class="[^"]*rank[^"]*"[^>]*>([^<]+)</td>',
                                r'rank["\'][^>]*>([^<]+)<',
                                r'Rank[:\s]*<[^>]*>([^<]+)<',
                                r'Organization\s*Rank[:\s]*<[^>]*>([^<]+)<',
                                r'Member\s*Rank[:\s]*<[^>]*>([^<]+)<',
                                # Member info table patterns
                                r'<tr[^>]*>.*?[Rr]ank.*?<td[^>]*>([^<]+)</td>',
                                r'<tr[^>]*>.*?<td[^>]*>([^<]*(?:Colonel|Admiral|Commander|Captain|Lieutenant|Sergeant|Major|General|Marshal|Member|Officer|Recruit|Leader|Founder|Deputy|Executive|Director)[^<]*)</td>',
                                # Direct rank values in spans
                                r'<span[^>]*class="[^"]*value[^"]*"[^>]*>(Colonel|Admiral|Commander|Captain|Lieutenant|Sergeant|Major|General|Marshal|Member|Officer|Recruit|Leader|Founder|Deputy|Executive|Director)</span>',
                                r'<strong[^>]*class="[^"]*value[^"]*"[^>]*>(Colonel|Admiral|Commander|Captain|Lieutenant|Sergeant|Major|General|Marshal|Member|Officer|Recruit|Leader|Founder|Deputy|Executive|Director)</strong>',
                                # Common Star Citizen organization ranks - very specific
                                r'\b(Colonel|Admiral|Commander|Captain|Lieutenant|Sergeant|Major|General|Marshal|Wing Commander|Squadron Leader|Flight Lieutenant|Group Captain|Commodore|Rear Admiral|Vice Admiral|Fleet Admiral|High Admiral|Space Marshal|Praetorian|Legatus|Member|Officer|Recruit|Leader|Founder|Deputy|Executive|Director)\b',
                            ]
                            
                            # Search for rank near the organization info with expanded context
                            org_context_start = html.find(f'orgs/{org_sid}')
                            if org_context_start > -1:
                                # Get text around the org link (2000 chars before and after for better context)
                                context_start = max(0, org_context_start - 2000)
                                context_end = min(len(html), org_context_start + 2000)
                                org_context = html[context_start:context_end]
                                
                                # Debug: Print the organization context to see what we're working with
                                print(f"🔍 Organization context snippet: {org_context[500:1500]}")
                                
                                # Try to find rank in various sections of the org context
                                # Look for table rows or data structures containing rank info
                                table_patterns = [
                                    r'<tr[^>]*>.*?<td[^>]*>[^<]*(?:rank|position|role)[^<]*</td>.*?<td[^>]*>([^<]+)</td>.*?</tr>',
                                    r'<div[^>]*class="[^"]*(?:rank|position|role)[^"]*"[^>]*>.*?<span[^>]*>([^<]+)</span>',
                                    r'<dt[^>]*>[^<]*(?:rank|position|role)[^<]*</dt>.*?<dd[^>]*>([^<]+)</dd>',
                                    # Look for organization member listings with rank
                                    r'Member[^<]*</span>.*?<span[^>]*>([^<]+)</span>',
                                    r'Rank[^<]*</span>.*?<span[^>]*>([^<]+)</span>',
                                    # Look for roles section with checkmarks (RSI profile roles)
                                    r'✓[^<]*CEO',
                                    r'✓[^<]*Board Member',
                                    r'✓[^<]*Director',
                                    r'✓[^<]*Executive',
                                    r'class="[^"]*role[^"]*"[^>]*>.*?CEO',
                                    r'class="[^"]*role[^"]*"[^>]*>.*?Board Member',
                                    r'class="[^"]*role[^"]*"[^>]*>.*?Director',
                                ]
                                
                                for table_pattern in table_patterns:
                                    table_matches = re.findall(table_pattern, org_context, re.IGNORECASE | re.DOTALL)
                                    for match in table_matches:
                                        cleaned_match = re.sub(r'<[^>]+>', '', match).strip()
                                        if cleaned_match and len(cleaned_match) > 2:
                                            print(f"🔍 Found table rank match: '{cleaned_match}'")
                                            # Don't allow handles as ranks - exclude the actual RSI handle
                                            if (cleaned_match.lower() != handle.lower() and 
                                                cleaned_match.lower() in ['colonel', 'admiral', 'commander', 'captain', 'lieutenant', 'sergeant', 'major', 'general', 'board member', 'member', 'officer', 'recruit', 'ceo', 'founder', 'president', 'director', 'executive', 'leader', 'deputy', 'chief']):
                                                org_rank = cleaned_match
                                                print(f"🎖️ Confirmed organization rank from table: '{org_rank}'")
                                                break
                                    if org_rank:
                                        break
                                
                                # Try the original patterns first
                                if not org_rank:
                                    for pattern in rank_patterns:
                                        rank_matches = re.findall(pattern, org_context, re.IGNORECASE)
                                        for potential_rank in rank_matches:
                                            cleaned_rank = potential_rank.strip()
                                            print(f"🔍 Testing rank match: '{cleaned_rank}' from pattern")
                                            # Filter out common non-rank words and organization SIDs
                                            excluded_words = {'organization', 'profile', 'citizens', 'cartel', 'cartelpmc', 'primary', 'secondary', 'affiliation', 'joined', 'enlisted', 'view', 'edit', 'home', 'settings', 'account', org_sid.lower() if org_sid else '', org_name.lower() if org_name else ''}
                                            # Allow only actual military/organization ranks
                                            allowed_ranks = {'colonel', 'admiral', 'commander', 'captain', 'lieutenant', 'sergeant', 'major', 'general', 'marshal', 'wing commander', 'squadron leader', 'commodore', 'rear admiral', 'vice admiral', 'fleet admiral', 'high admiral', 'space marshal', 'praetorian', 'legatus', 'recruiter', 'pilot', 'engineer', 'medic', 'scout', 'board member', 'member', 'officer', 'recruit', 'founder', 'leader', 'deputy', 'executive', 'director', 'ceo', 'president', 'vice president', 'cto', 'cfo', 'chief'}
                                            
                                            if (cleaned_rank and 
                                                len(cleaned_rank) > 2 and len(cleaned_rank) < 25 and
                                                cleaned_rank.lower() != handle.lower() and  # Don't allow the handle itself as a rank
                                                cleaned_rank.lower() not in excluded_words and  # Exclude org names/SIDs
                                                cleaned_rank.lower() in allowed_ranks and  # Only allow actual ranks
                                                not any(word in cleaned_rank.lower() for word in ['organization', 'member of', 'primary', 'secondary', 'view profile', 'edit profile', 'cartel'])):
                                                org_rank = cleaned_rank.title()  # Capitalize properly (e.g., "colonel" -> "Colonel")
                                                print(f"🎖️ Found organization rank: '{org_rank}' using pattern: {pattern[:50]}...")
                                                break
                                        if org_rank:
                                            break
                            
                            profile_data['organization'] = {
                                'name': org_name,
                                'sid': org_sid,
                                'banner_url': banner_url,
                                'rank': org_rank
                            }
                            
                            # Use organization rank as display title if it's more specific than generic titles
                            if org_rank and org_rank.lower() not in ['member', 'recruit']:
                                profile_data['display_title'] = org_rank
                                profile_data['title'] = org_rank
                                print(f"✅ Using organization rank as display_title: '{org_rank}'")
                            
                            print(f"🏢 Organization data: {org_name} ({org_sid}) - Rank: {org_rank}")
                            break
                else:
                    profile_data['organization'] = None

                # Extract Rank/Title/Role information - comprehensive patterns for RSI website
                title_patterns = [
                    # RSI citizen profile specific patterns - most specific first
                    r'<span[^>]*class="[^"]*label[^"]*"[^>]*>Title</span>.*?<span[^>]*class="[^"]*value[^"]*"[^>]*>([^<]+)</span>',
                    r'<span[^>]*class="[^"]*label[^"]*"[^>]*>Display Title</span>.*?<span[^>]*class="[^"]*value[^"]*"[^>]*>([^<]+)</span>',
                    r'Title[:\s]*<[^>]*class="[^"]*value[^"]*"[^>]*>([^<]+)',
                    r'Display\s*Title[:\s]*<[^>]*class="[^"]*value[^"]*"[^>]*>([^<]+)',
                    
                    # Organization and role patterns  
                    r'Rank[:\s]*<[^>]*class="[^"]*value[^"]*"[^>]*>([^<]+)',
                    r'Role[:\s]*<[^>]*class="[^"]*value[^"]*"[^>]*>([^<]+)',
                    r'Position[:\s]*<[^>]*class="[^"]*value[^"]*"[^>]*>([^<]+)',
                    r'Occupation[:\s]*<[^>]*class="[^"]*value[^"]*"[^>]*>([^<]+)',
                    
                    # Enhanced RSI profile title patterns - more specific selectors
                    r'<span[^>]*class="[^"]*title[^"]*"[^>]*>([^<]+)</span>',
                    r'<div[^>]*class="[^"]*title[^"]*"[^>]*>([^<]+)</div>', 
                    r'<p[^>]*class="[^"]*title[^"]*"[^>]*>([^<]+)</p>',
                    
                    # Organization rank patterns
                    r'<span[^>]*class="[^"]*rank[^"]*"[^>]*>([^<]+)</span>',
                    r'<div[^>]*class="[^"]*rank[^"]*"[^>]*>([^<]+)</div>',
                    r'Org\s*Rank[:\s]*<[^>]*>([^<]+)',
                    r'Organization\s*Rank[:\s]*<[^>]*>([^<]+)',
                    
                    # Star Citizen specific titles and roles (comprehensive 2025 list from RSI wiki)
                    r'(Scout|Bounty Hunter|Mercenary|Freelancer|Colonel|Rear Admiral|Vice Admiral|Admiral|Grand Admiral|High Admiral|Space Marshal|Wing Commander|Praetorian|Legatus Navium|Advocate|Recruiter|Golden Ticket|Squad Leader|Fleet Admiral|Guardian Angel|Pirate Swarm Victor|Apex Predator|Guide|Original Backer|Veteran Backer|Bug Skipper|High Jacket|No Scents|Big Benny Reliant|Alpha 3\.9 Referral Bonus|Ship Showdown Referral Bonus|Alpha 3\.12 Referral Bonus|Fall Referral Bonus|Red Festival 2025|Coramor 2955|Ship Showdown 2955 Phase 1|Merchant|Explorer|Pilot|Captain|Commander|Lieutenant|Sergeant|Corporal|Private|Citizen|Smuggler|Pirate|Trader|Miner|Engineer|Medic|Security|Fighter|Developer|Gunner|Navigator|Mechanic|Diplomat|Operative|Specialist|Researcher|Salvage|Transport|Courier|Racer|CIG Staff|Forum Moderator|Clearance Level Ultra)',
                    
                    # Broader patterns for catching custom titles - definition lists
                    r'<dt[^>]*>[Tt]itle</dt>\s*<dd[^>]*>([^<]+)</dd>',
                    r'<dt[^>]*>[Rr]ole</dt>\s*<dd[^>]*>([^<]+)</dd>',
                    r'<dt[^>]*>[Pp]osition</dt>\s*<dd[^>]*>([^<]+)</dd>',
                    
                    # Less generic value patterns - be more restrictive to avoid "Profile" matches
                    r'<strong[^>]*class="[^"]*value[^"]*"[^>]*>([A-Za-z][A-Za-z\s]{2,25}[A-Za-z])</strong>',  # More restrictive: must start and end with letter
                    r'<span[^>]*class="[^"]*value[^"]*"[^>]*>([A-Za-z][A-Za-z\s]{2,25}[A-Za-z])</span>',   # More restrictive: must start and end with letter
                ]
                
                for pattern in title_patterns:
                    title_match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
                    if title_match:
                        title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()
                        # Clean up whitespace and newlines
                        title = re.sub(r'\s+', ' ', title).strip()
                        print(f"🔍 Debug: Found potential title match: '{title}' from pattern: {pattern[:50]}...")
                        if title and title != "Unknown" and title != "N/A" and len(title) > 2 and len(title) < 50:
                            # Filter out template variables and common non-title text
                            skip_titles = ['profile', 'select', 'click', 'view', 'edit', 'update', 'save', 'cancel', 'submit', 'loading', 'error', 'home', 'settings', 'account', 'navigation', 'menu']
                            # Also skip template variables like {$title}, {{title}}, etc.
                            if not any(skip in title.lower() for skip in skip_titles) and not re.match(r'^[\{\$\}]+.*[\{\$\}]*$', title):
                                # Only set display_title if we don't already have an organization rank
                                profile_data['title'] = title
                                if not profile_data.get('display_title'):  # Don't override org rank
                                    profile_data['display_title'] = title
                                    print(f"✅ Set display title: '{title}'")
                                else:
                                    print(f"✅ Set title (keeping org rank as display_title): '{title}'")
                                break
                            else:
                                print(f"❌ Skipped potential title '{title}' - contains filtered word or template variable")
                        else:
                            print(f"❌ Skipped potential title '{title}' - length or content validation failed")
                else:
                    # Try to extract from organization context if no direct title found
                    org_title_patterns = [
                        r'Member[:\s]*([A-Za-z\s]+)',
                        r'([A-Za-z\s]*)\s*-\s*Member',
                        r'Affiliation[:\s]*([A-Za-z\s]+)',
                    ]
                    
                    for pattern in org_title_patterns:
                        org_title_match = re.search(pattern, html, re.IGNORECASE)
                        if org_title_match:
                            org_title = org_title_match.group(1).strip()
                            if org_title and len(org_title) > 2 and len(org_title) < 30:
                                profile_data['title'] = org_title
                                profile_data['display_title'] = org_title
                                break
                    else:
                        # No org title found, continue to general badge extraction
                        pass
                
                # Extract Star Citizen badge/title from HTML (most important for display titles)
                badge_patterns = [
                    # New RSI website badge patterns
                    r'<div[^>]*class="[^"]*badge[^"]*"[^>]*>([^<]+)</div>',
                    r'<span[^>]*class="[^"]*badge[^"]*"[^>]*>([^<]+)</span>',
                    r'<p[^>]*class="[^"]*badge[^"]*"[^>]*>([^<]+)</p>',
                    # Title/role patterns that might contain Star Citizen badges
                    r'<div[^>]*class="[^"]*role[^"]*"[^>]*>([^<]+)</div>',
                    r'<span[^>]*class="[^"]*role[^"]*"[^>]*>([^<]+)</span>',
                    # Look for specific Star Citizen badge terms (comprehensive 2025 list)
                    r'(Scout|Bounty Hunter|Mercenary|Freelancer|Colonel|Rear Admiral|Vice Admiral|Admiral|Grand Admiral|High Admiral|Space Marshal|Wing Commander|Praetorian|Legatus Navium|Advocate|Recruiter|Golden Ticket|Squad Leader|Fleet Admiral|Guardian Angel|Pirate Swarm Victor|Apex Predator|Guide|Original Backer|Veteran Backer|Bug Skipper|High Jacket|No Scents|Big Benny Reliant|Developer|Commodore|Captain|Commander|Lieutenant Commander|Lieutenant|Sub Lieutenant|Flight Lieutenant|Squadron Leader|Group Captain|Air Commodore|Air Vice-Marshal|Air Marshal|Air Chief Marshal|Red Festival 2025|Coramor 2955|Ship Showdown 2955|CIG Staff|Forum Moderator|Clearance Level Ultra)',
                ]
                
                badge_found = None
                for pattern in badge_patterns:
                    badge_match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
                    if badge_match:
                        potential_badge = badge_match.group(1).strip()
                        # Clean up any extra whitespace or HTML entities
                        potential_badge = re.sub(r'\s+', ' ', potential_badge).strip()
                        # Skip common UI text that's not a badge
                        if potential_badge.lower() not in ['profile', 'unknown', 'n/a', 'citizen', 'rsi', '']:
                            badge_found = potential_badge
                            print(f"🏷️ Found Star Citizen badge from HTML: {badge_found}")
                            break

                if badge_found:
                    profile_data['badge'] = badge_found
                    profile_data['display_title'] = badge_found
                    profile_data['title'] = badge_found
                else:
                    profile_data['badge'] = None
                    profile_data['title'] = None
                    profile_data['display_title'] = None

                # Try to get API data to enhance the profile with better organization rank info
                try:
                    api_data = await self.get_api_data_with_verification(handle, "")
                    if api_data:
                        print(f"🔗 Merging API data with scraped profile data")
                        # Merge API data - prioritize API organization rank over scraped data
                        if 'organization' in api_data and api_data['organization']:
                            api_org = api_data['organization']
                            org_rank = api_org.get('rank', '')
                            org_sid = api_org.get('sid', '')
                            org_name = api_org.get('name', '')
                            
                            print(f"🔍 API organization data - Name: '{org_name}', SID: '{org_sid}', Rank: '{org_rank}'")
                            
                            # Filter out organization SID being returned as "rank"
                            # The API sometimes incorrectly returns the org SID (like "CARTELPMC") as the user's rank
                            actual_user_rank = None
                            if org_rank and org_rank != org_sid:
                                # Check if it's a valid user rank (not the org SID)
                                # Allow various valid ranks including military ranks and member titles in different languages
                                valid_ranks = [
                                    'Colonel', 'Lieutenant', 'Captain', 'Major', 'Admiral', 'Commander', 'General',
                                    'Sergeant', 'Corporal', 'Private', 'Officer', 'Pilot', 'Navigator', 'Engineer',
                                    'Membre', 'Member', 'Recruit', 'Veteran', 'Leader', 'Deputy', 'Chief',
                                    'CEO', 'Founder', 'President', 'Director', 'Executive', 'Vice President', 'CTO', 'CFO'
                                ]
                                
                                # Valid if it's not all uppercase (org SIDs are usually all caps) OR it's a known valid rank
                                if not org_rank.isupper() or org_rank in valid_ranks or len(org_rank) <= 10:
                                    # Additional check: avoid obvious org SIDs that are all caps and longer than typical ranks
                                    if not (org_rank.isupper() and len(org_rank) > 10):
                                        actual_user_rank = org_rank
                                        print(f"✅ Found valid user rank: '{actual_user_rank}'")
                                    else:
                                        print(f"⚠️ Filtered out '{org_rank}' - appears to be long org SID")
                                else:
                                    print(f"⚠️ Filtered out '{org_rank}' - appears to be org SID, not user rank")
                            else:
                                print(f"⚠️ No valid user rank found in API data (rank same as SID or empty)")
                            
                            # Update or create organization data
                            if profile_data.get('organization'):
                                profile_data['organization']['rank'] = actual_user_rank or 'Member'
                                profile_data['organization']['name'] = org_name
                                profile_data['organization']['sid'] = org_sid
                                print(f"🎖️ Updated organization data from API: {org_name} - User Rank: {actual_user_rank or 'Member'}")
                            else:
                                # Create organization data if it didn't exist
                                profile_data['organization'] = {
                                    'name': org_name,
                                    'sid': org_sid,
                                    'rank': actual_user_rank or 'Member'
                                }
                                print(f"🎖️ Created organization data from API: {org_name} - User Rank: {actual_user_rank or 'Member'}")
                                
                            # Use valid organization rank as display title for nickname
                            if actual_user_rank and actual_user_rank != 'Member':
                                profile_data['display_title'] = actual_user_rank
                                profile_data['title'] = actual_user_rank
                                print(f"✅ Set display_title to organization rank: '{actual_user_rank}'")
                            elif org_sid and not actual_user_rank:
                                # If we didn't get a valid rank from user API, try organization members API
                                print(f"🔍 No valid rank from user API, checking organization members API for '{org_sid}'")
                                org_rank_from_members = await self.get_organization_rank_from_members_api(handle, org_sid)
                                if org_rank_from_members:
                                    profile_data['organization']['rank'] = org_rank_from_members
                                    profile_data['display_title'] = org_rank_from_members
                                    profile_data['title'] = org_rank_from_members
                                    print(f"✅ Set display_title from org members API: '{org_rank_from_members}'")
                        
                        # Handle citizen_id from API with proper formatting
                        if 'citizen_id' in api_data:
                            citizen_id = api_data['citizen_id']
                            if isinstance(citizen_id, str) and citizen_id.lower() == 'n/a':
                                profile_data['citizen_id'] = 'N/A'
                                print(f"🆔 Fixed citizen_id format: 'n/a' → 'N/A'")
                            else:
                                profile_data['citizen_id'] = citizen_id
                                print(f"🆔 Set citizen_id from API: {citizen_id}")
                        
                        # Only use API badge if no organization rank was found
                        if 'badge' in api_data and api_data['badge'] and not profile_data.get('display_title'):
                            profile_data['badge'] = api_data['badge']
                            profile_data['display_title'] = api_data['badge']
                            profile_data['title'] = api_data['badge']
                            print(f"🏷️ Updated badge from API (no org rank): {api_data['badge']}")
                        elif 'badge' in api_data and api_data['badge']:
                            profile_data['badge'] = api_data['badge']
                            print(f"🏷️ Set badge from API: {api_data['badge']}")
                except Exception as e:
                    print(f"⚠️ Failed to get API data for profile enhancement: {e}")

                return profile_data

        except Exception as e:
            logger.error(f"Error getting profile data for {handle}: {e}")
            return None
    
    async def get_organization_rank_from_members_api(self, handle: str, org_sid: str) -> Optional[str]:
        """Get user's rank within organization using the organization members API"""
        try:
            session = await self.get_session()
            api_key = os.getenv('STARCITIZEN_API_KEY')
            
            if not api_key:
                print("⚠️ No API key available for organization members lookup")
                return None
                
            # Use organization members API to find the user's rank
            api_url = f"https://api.starcitizen-api.com/{api_key}/v1/live/organization_members/{org_sid}"
            
            async with session.get(api_url) as response:
                if response.status == 200:
                    api_data = await response.json()
                    if api_data and api_data.get('success') and 'data' in api_data:
                        members = api_data['data']
                        
                        # Find the specific user in the members list
                        for member in members:
                            if member.get('handle', '').lower() == handle.lower():
                                member_rank = member.get('rank', '')
                                if member_rank and member_rank != org_sid:
                                    print(f"🎖️ Found user rank from org members API: '{member_rank}'")
                                    return member_rank
                                break
                        
                        print(f"⚠️ User '{handle}' not found in organization '{org_sid}' members list")
                    else:
                        print(f"⚠️ Organization members API returned error: {api_data}")
                else:
                    print(f"⚠️ Organization members API request failed with status: {response.status}")
        except Exception as e:
            print(f"⚠️ Error fetching organization members: {e}")
            
        return None

    async def get_api_data_with_verification(self, handle: str, verification_code: str) -> Optional[Dict[str, Any]]:
        """Get API data that was fetched during verification process"""
        try:
            # Use the same API endpoint that works during verification
            session = await self.get_session()
            api_url = f"https://api.starcitizen-api.com/v1/live/user/{handle}"
            
            # Add API key authentication using correct format with backup key support
            import os
            api_key = os.getenv('STARCITIZEN_API_KEY')
            backup_api_key = os.getenv('BACKUPSTARKEY')
            headers = {'User-Agent': 'Mozilla/5.0'}
            
            # Try primary key first, then backup
            current_key = api_key if api_key else backup_api_key
            if current_key:
                headers['apikey'] = current_key
                print(f"🔑 Using API key: {'primary' if api_key and current_key == api_key else 'backup'}")
            
            # Try primary API key first
            async with session.get(api_url, headers=headers) as api_response:
                if api_response.status == 200:
                    api_data = await api_response.json()
                    if api_data and api_data.get('success') and 'data' in api_data:
                        data_section = api_data['data']
                        
                        # Extract the same data structure as in check_verification_code
                        result = {}
                        if 'profile' in data_section:
                            profile = data_section['profile']
                            if 'badge' in profile and profile['badge']:
                                result['badge'] = profile['badge']
                                print(f"🏷️ Retrieved API badge: {profile['badge']}")
                            if 'display_name' in profile:
                                result['display_name'] = profile['display_name']
                                
                        if 'organization' in data_section and data_section['organization']:
                            result['organization'] = data_section['organization']
                            print(f"🎖️ Retrieved API organization: {data_section['organization'].get('name', 'Unknown')} - Rank: {data_section['organization'].get('rank', 'Unknown')}")
                        
                        # Handle citizen_id with proper formatting
                        if 'profile' in data_section and 'id' in data_section['profile']:
                            citizen_id = data_section['profile']['id']
                            if isinstance(citizen_id, str) and citizen_id.lower() == 'n/a':
                                result['citizen_id'] = 'N/A'
                            else:
                                result['citizen_id'] = citizen_id
                            
                        return result if result else None
                        
                    else:
                        print(f"⚠️ Primary API returned unsuccessful response: {api_data}")
                        # Try backup key if primary failed and we have a backup
                        if backup_api_key and current_key != backup_api_key:
                            print(f"🔄 Trying backup API key...")
                            headers['apikey'] = backup_api_key
                            async with session.get(api_url, headers=headers) as backup_response:
                                if backup_response.status == 200:
                                    backup_data = await backup_response.json()
                                    if backup_data and backup_data.get('success') and 'data' in backup_data:
                                        data_section = backup_data['data']
                                        result = {}
                                        if 'profile' in data_section:
                                            profile = data_section['profile']
                                            if 'badge' in profile and profile['badge']:
                                                result['badge'] = profile['badge']
                                                print(f"🏷️ Retrieved backup API badge: {profile['badge']}")
                                            if 'display_name' in profile:
                                                result['display_name'] = profile['display_name']
                                                
                                        if 'organization' in data_section and data_section['organization']:
                                            result['organization'] = data_section['organization']
                                            print(f"🎖️ Retrieved backup API organization: {data_section['organization'].get('name', 'Unknown')} - Rank: {data_section['organization'].get('rank', 'Unknown')}")
                                        
                                        if 'profile' in data_section and 'id' in data_section['profile']:
                                            citizen_id = data_section['profile']['id']
                                            if isinstance(citizen_id, str) and citizen_id.lower() == 'n/a':
                                                result['citizen_id'] = 'N/A'
                                            else:
                                                result['citizen_id'] = citizen_id
                                        
                                        print(f"✅ Backup API successful!")
                                        return result if result else None
                                    else:
                                        print(f"⚠️ Backup API also returned unsuccessful response: {backup_data}")
                                else:
                                    print(f"⚠️ Backup API request failed with status: {backup_response.status}")
                        return None
                else:
                    print(f"⚠️ Primary API request failed with status: {api_response.status}")
                    # Try backup key if primary failed and we have a backup
                    if backup_api_key and current_key != backup_api_key:
                        print(f"🔄 Trying backup API key...")
                        headers['apikey'] = backup_api_key
                        async with session.get(api_url, headers=headers) as backup_response:
                            if backup_response.status == 200:
                                backup_data = await backup_response.json()
                                if backup_data and backup_data.get('success') and 'data' in backup_data:
                                    data_section = backup_data['data']
                                    result = {}
                                    if 'profile' in data_section:
                                        profile = data_section['profile']
                                        if 'badge' in profile and profile['badge']:
                                            result['badge'] = profile['badge']
                                            print(f"🏷️ Retrieved backup API badge: {profile['badge']}")
                                        if 'display_name' in profile:
                                            result['display_name'] = profile['display_name']
                                            
                                    if 'organization' in data_section and data_section['organization']:
                                        result['organization'] = data_section['organization']
                                        print(f"🎖️ Retrieved backup API organization: {data_section['organization'].get('name', 'Unknown')} - Rank: {data_section['organization'].get('rank', 'Unknown')}")
                                    
                                    if 'profile' in data_section and 'id' in data_section['profile']:
                                        citizen_id = data_section['profile']['id']
                                        if isinstance(citizen_id, str) and citizen_id.lower() == 'n/a':
                                            result['citizen_id'] = 'N/A'
                                        else:
                                            result['citizen_id'] = citizen_id
                                    
                                    print(f"✅ Backup API successful!")
                                    return result if result else None
                                else:
                                    print(f"⚠️ Backup API also returned unsuccessful response: {backup_data}")
                            else:
                                print(f"⚠️ Backup API request failed with status: {backup_response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error fetching API data for {handle}: {e}")
            print(f"⚠️ Exception getting API data: {e}")
            return None

    async def check_verification_code(self, handle: str, verification_code: str) -> bool:
        """Check if verification code is present in RSI profile bio and fetch API data"""
        try:
            session = await self.get_session()
            
            # First check the HTML for verification code
            url = f"https://robertsspaceindustries.com/citizens/{handle}"
            print(f"🔍 Checking verification code in profile: {url}")
            async with session.get(url) as response:
                if response.status != 200:
                    print(f"❌ Profile request failed with status: {response.status}")
                    return False

                html = await response.text()
                print(f"✅ Retrieved profile HTML ({len(html)} chars)")
                
                # Enhanced code detection - check multiple ways
                code_found = False
                
                # Direct search
                if verification_code in html:
                    code_found = True
                    print(f"✅ Verification code found via direct search")
                
                # Search in bio section specifically
                if not code_found:
                    bio_patterns = [
                        r'<div[^>]*class="[^"]*bio[^"]*"[^>]*>(.*?)</div>',
                        r'<p[^>]*class="[^"]*bio[^"]*"[^>]*>(.*?)</p>',
                        r'<div[^>]*class="[^"]*description[^"]*"[^>]*>(.*?)</div>',
                        r'<section[^>]*class="[^"]*bio[^"]*"[^>]*>(.*?)</section>',
                    ]
                    
                    for pattern in bio_patterns:
                        bio_match = re.search(pattern, html, re.DOTALL | re.IGNORECASE)
                        if bio_match and verification_code in bio_match.group(1):
                            code_found = True
                            print(f"✅ Verification code found in bio section")
                            break
                
                # Search for escaped versions
                if not code_found:
                    escaped_code = verification_code.replace('-', '&#x2d;')
                    if escaped_code in html:
                        code_found = True
                        print(f"✅ Verification code found (escaped version)")
                
                if not code_found:
                    print(f"❌ Verification code '{verification_code}' not found in profile")
                    # Print a snippet around where bio might be for debugging
                    bio_snippet = ""
                    if "bio" in html.lower():
                        start = html.lower().find("bio") - 100
                        end = start + 500
                        bio_snippet = html[max(0, start):end]
                        print(f"📋 Bio area snippet: {bio_snippet[:200]}...")
                    return False
                
                print(f"✅ Verification code '{verification_code}' found in profile!")
            
            # If code found, also fetch API data with proper authentication
            try:
                import os
                api_url = f"https://api.starcitizen-api.com/v1/live/user/{handle}"
                api_key = os.getenv('STARCITIZEN_API_KEY')
                
                headers = {'User-Agent': 'Mozilla/5.0'}
                if api_key:
                    headers['apikey'] = api_key
                
                async with session.get(api_url, headers=headers) as api_response:
                    if api_response.status == 200:
                        api_data = await api_response.json()
                        if api_data and api_data.get('success') and 'data' in api_data:
                            data_section = api_data['data']
                            if 'profile' in data_section and 'badge' in data_section['profile']:
                                badge = data_section['profile']['badge']
                                print(f"✅ API verification successful - Badge: {badge}")
                            else:
                                print(f"⚠️ API successful but no badge found in profile")
                        else:
                            print(f"⚠️ API returned error: {api_data}")
                    else:
                        print(f"⚠️ API request failed with status: {api_response.status}")
            except Exception as api_error:
                print(f"⚠️ API fetch failed: {api_error}")
                
            return True

        except Exception as e:
            logger.error(f"Error checking verification code for {handle}: {e}")
            return False

    async def store_verification(self, user_id: int, handle: str, verification_code: str) -> bool:
        """Store verification attempt in database"""
        try:
            # Connect to database
            db_url = os.getenv('DATABASE_URL')
            conn = psycopg2.connect(db_url)
            cursor = conn.cursor()
            
            # Store verification attempt - handle user_id as int, handle and verification_code as strings
            cursor.execute("""
                INSERT INTO sc_verifications (user_id, rsi_handle, verification_code)
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id)
                DO UPDATE SET 
                    rsi_handle = EXCLUDED.rsi_handle,
                    verification_code = EXCLUDED.verification_code,
                    created_at = NOW(),
                    verified = FALSE,
                    verified_at = NULL
            """, (int(user_id), str(handle), str(verification_code)))

            conn.commit()
            cursor.close()
            conn.close()
            return True

        except Exception as e:
            logger.error(f"Error storing verification: {e}")
            return False

    async def close(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()

class VerificationDatabase:
    """Simple database operations for verification"""

    def __init__(self):
        self.db_url = os.getenv('DATABASE_URL')
        self.conn = None
        self.cursor = None
        self._connect()
        self._create_tables()

    def _connect(self):
        """Establish database connection"""
        try:
            self.conn = psycopg2.connect(self.db_url)
            self.cursor = self.conn.cursor()
        except Exception as e:
            logger.error(f"Error connecting to database: {e}")

    def _create_tables(self):
        """Create necessary database tables if they don't exist"""
        try:
            # Create verification attempts table
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS sc_verifications (
                    user_id BIGINT PRIMARY KEY,
                    rsi_handle TEXT NOT NULL,
                    verification_code TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW(),
                    verified BOOLEAN DEFAULT FALSE,
                    verified_at TIMESTAMP NULL
                )
            ''')

            # Create verified users table
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS guild_config (
                    guild_id BIGINT PRIMARY KEY,
                    organization TEXT,
                    verification_role_id BIGINT,
                    force_nicknames BOOLEAN DEFAULT FALSE,
                    nickname_format TEXT DEFAULT '{username} [{rsi_handle}]',
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW()
                )
            ''')
            self.conn.commit()
        except Exception as e:
            logger.error(f"Error creating tables: {e}")

    def store_verification(self, user_id: int, handle: str, verification_code: str) -> bool:
        """Store verification attempt in database"""
        try:
            # Use fresh connection to avoid cursor closed errors
            conn = psycopg2.connect(self.db_url)
            cursor = conn.cursor()
            
            # Store verification attempt
            cursor.execute("""
                INSERT INTO sc_verifications (user_id, rsi_handle, verification_code)
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id)
                DO UPDATE SET 
                    rsi_handle = EXCLUDED.rsi_handle,
                    verification_code = EXCLUDED.verification_code,
                    created_at = NOW(),
                    verified = FALSE,
                    verified_at = NULL
            """, (user_id, handle, verification_code))

            conn.commit()
            cursor.close()
            conn.close()
            return True

        except Exception as e:
            logger.error(f"Error storing verification: {e}")
            return False

    def complete_verification(self, user_id: int, handle: Optional[str] = None, display_title: Optional[str] = None) -> bool: # Added optional handle and display_title parameters
        """Mark verification as completed and add to verified_users table"""
        try:
            # Use fresh connection to avoid cursor closed errors
            conn = psycopg2.connect(self.db_url)
            cursor = conn.cursor()
            
            # First, get the verification data if handle not provided
            if not handle:
                cursor.execute("SELECT rsi_handle FROM sc_verifications WHERE user_id = %s", (user_id,))
                result = cursor.fetchone()
                if result:
                    handle = result[0]
                else:
                    print(f"❌ No verification found for user {user_id}")
                    return False
            
            # Update sc_verifications table
            if display_title:
                query = "UPDATE sc_verifications SET verified = TRUE, verified_at = NOW(), display_title = %s WHERE user_id = %s"
                params = [display_title, user_id]
            else:
                query = "UPDATE sc_verifications SET verified = TRUE, verified_at = NOW() WHERE user_id = %s"
                params = [user_id]

            if handle:
                query += " AND rsi_handle = %s"
                params.append(handle)

            cursor.execute(query, tuple(params))
            
            # Also insert into verified_users table for compatibility
            cursor.execute("""
                INSERT INTO verified_users (user_id, sc_handle, display_title, verified_at)
                VALUES (%s, %s, %s, NOW())
                ON CONFLICT (user_id) 
                DO UPDATE SET 
                    sc_handle = EXCLUDED.sc_handle,
                    display_title = EXCLUDED.display_title,
                    verified_at = EXCLUDED.verified_at
            """, (user_id, handle, display_title))
            
            conn.commit()
            cursor.close()
            conn.close()
            print(f"✅ Verification completed for user {user_id} with handle {handle}")
            return True

        except Exception as e:
            logger.error(f"Error completing verification: {e}")
            print(f"❌ Error completing verification: {e}")
            return False

    def get_guild_verification_role(self, guild_id: int) -> Optional[int]:
        """Get verification role ID for guild"""
        try:
            # Use fresh connection to avoid cursor closed errors
            conn = psycopg2.connect(self.db_url)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT verification_role_id
                FROM guild_config 
                WHERE guild_id = %s
            """, (guild_id,))
            
            print(f"🔍 Database query for guild {guild_id}: looking for verification_role_id")

            result = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            print(f"🔍 Database query result for guild {guild_id}: {result}")

            if result:
                # Return the verification_role_id
                if result[0]:
                    print(f"✅ Found verification role ID: {result[0]}")
                    return result[0]

            print(f"❌ No verification role found for guild {guild_id}")
            return None

        except Exception as e:
            logger.error(f"Error getting guild verification role: {e}")
            return None

    def get_guild_verification_role_name(self, guild_id: int) -> Optional[str]:
        """Get verification role name for guild (legacy support)"""
        # This method is no longer needed since we only use verification_role_id
        return None

    def is_user_verified(self, user_id: int, guild_id: int = None) -> bool:
        """Check if user is verified"""
        try:
            # Use fresh connection to avoid cursor closed errors
            conn = psycopg2.connect(self.db_url)
            cursor = conn.cursor()
            
            print(f"🔍 Checking verification for user_id={user_id}")
            
            # Check the verified_users table which contains the actual verified users
            # Note: verified_users table is global, not per-guild
            query = """
                SELECT user_id, sc_handle
                FROM verified_users 
                WHERE user_id = %s
            """
            params = (user_id,)
            print(f"🔍 Query: {query} | Params: {params}")
            cursor.execute(query, params)

            result = cursor.fetchone()
            print(f"🔍 Database result: {result}")
            
            cursor.close()
            conn.close()
            
            is_verified = result is not None
            print(f"🔍 Final verification result: {is_verified}")
            return is_verified

        except Exception as e:
            logger.error(f"❌ Error checking if user is verified: {e}")
            print(f"❌ Error checking verification: {e}")
            import traceback
            traceback.print_exc()
            return False

    def get_user_handle(self, user_id: int) -> Optional[str]:
        """Get Star Citizen handle for verified user"""
        try:
            # Use fresh connection to avoid cursor closed errors
            conn = psycopg2.connect(self.db_url)
            cursor = conn.cursor()
            
            print(f"🔍 Getting handle for user_id={user_id}")
            
            # Get handle from verified_users table
            cursor.execute("""
                SELECT sc_handle
                FROM verified_users 
                WHERE user_id = %s
            """, (user_id,))

            result = cursor.fetchone()
            print(f"🔍 Handle query result: {result}")
            
            cursor.close()
            conn.close()
            
            if result:
                return result[0]
            return None

        except Exception as e:
            logger.error(f"❌ Error getting user handle: {e}")
            print(f"❌ Error getting handle: {e}")
            return None

    def get_verification(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get verification data for user"""
        try:
            self.cursor.execute("""
                SELECT rsi_handle, verification_code, created_at, verified, verified_at, display_title
                FROM sc_verifications 
                WHERE user_id = %s
            """, (user_id,))

            result = self.cursor.fetchone()

            if result:
                return {
                    'rsi_handle': result[0],
                    'verification_code': result[1],
                    'created_at': result[2],
                    'verified': result[3],
                    'verified_at': result[4],
                    'display_title': result[5] if len(result) > 5 else None
                }
            return None

        except Exception as e:
            logger.error(f"Error getting verification: {e}")
            return None

    def refresh_user_display_title(self, user_id: int) -> bool:
        """Refresh display title for a verified user by fetching fresh profile data"""
        try:
            # Get current verification
            verification = self.get_verification(user_id)
            if not verification or not verification.get('verified'):
                return False

            rsi_handle = verification.get('rsi_handle')
            if not rsi_handle:
                return False

            # Create verifier instance to get fresh profile data
            import asyncio
            verifier = WorkingSCVerifier()
            
            async def get_fresh_title():
                try:
                    profile_data = await verifier.get_profile_data(rsi_handle)
                    if profile_data and (profile_data.get('display_title') or profile_data.get('title')):
                        return profile_data.get('display_title') or profile_data.get('title')
                finally:
                    await verifier.close()
                return None

            # Run async function
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If event loop is already running, create a new task
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(asyncio.run, get_fresh_title())
                    fresh_title = future.result()
            else:
                fresh_title = asyncio.run(get_fresh_title())

            if fresh_title:
                # Update the display title in database
                self.cursor.execute("""
                    UPDATE sc_verifications 
                    SET display_title = %s 
                    WHERE user_id = %s
                """, (fresh_title, user_id))
                self.conn.commit()
                return True

            return False

        except Exception as e:
            logger.error(f"Error refreshing display title for user {user_id}: {e}")
            return False

    def set_guild_organization(self, guild_id: int, organization: str, role_id: Optional[int] = None) -> bool:
        """Set organization for guild"""
        try:
            # Store guild organization settings
            self.cursor.execute("""
                INSERT INTO guild_config (guild_id, organization, verification_role_id)
                VALUES (%s, %s, %s)
                ON CONFLICT (guild_id)
                DO UPDATE SET 
                    organization = EXCLUDED.organization,
                    verification_role_id = EXCLUDED.verification_role_id,
                    updated_at = NOW()
            """, (guild_id, organization, role_id))

            self.conn.commit()
            return True

        except Exception as e:
            logger.error(f"Error setting guild organization: {e}")
            return False

    def get_guild_organization(self, guild_id: int) -> Optional[Dict[str, Any]]:
        """Get organization settings for guild"""
        try:
            self.cursor.execute("""
                SELECT organization, verification_role_id
                FROM guild_config 
                WHERE guild_id = %s
            """, (guild_id,))

            result = self.cursor.fetchone()

            if result:
                return {
                    'organization': result[0],
                    'verification_role_id': result[1]
                }
            return None

        except Exception as e:
            logger.error(f"Error getting guild organization: {e}")
            return None

    def set_guild_verification_role(self, guild_id: int, role_id: int) -> bool:
        """Set verification role for guild"""
        try:
            # Update verification role
            self.cursor.execute("""
                INSERT INTO guild_config (guild_id, verification_role_id)
                VALUES (%s, %s)
                ON CONFLICT (guild_id)
                DO UPDATE SET 
                    verification_role_id = EXCLUDED.verification_role_id,
                    updated_at = NOW()
            """, (guild_id, role_id))

            self.conn.commit()
            return True

        except Exception as e:
            logger.error(f"Error setting guild verification role: {e}")
            return False

    def set_forced_nickname_settings(self, guild_id: int, enabled: bool, format_string: str) -> bool:
        """Set forced nickname settings for guild"""
        try:
            # Update nickname settings
            self.cursor.execute("""
                INSERT INTO guild_config (guild_id, force_nicknames, nickname_format)
                VALUES (%s, %s, %s)
                ON CONFLICT (guild_id)
                DO UPDATE SET 
                    force_nicknames = EXCLUDED.force_nicknames,
                    nickname_format = EXCLUDED.nickname_format,
                    updated_at = NOW()
            """, (guild_id, enabled, format_string))

            self.conn.commit()
            return True

        except Exception as e:
            logger.error(f"Error setting forced nickname settings: {e}")
            return False

    def get_forced_nickname_settings(self, guild_id: int) -> Optional[Dict[str, Any]]:
        """Get forced nickname settings for guild"""
        try:
            self.cursor.execute("""
                SELECT force_nicknames, nickname_format
                FROM guild_config 
                WHERE guild_id = %s
            """, (guild_id,))

            result = self.cursor.fetchone()

            if result:
                return {
                    'enabled': result[0] if result[0] is not None else False,
                    'format': result[1] if result[1] else '{rsi_handle}'
                }
            return None

        except Exception as e:
            logger.error(f"Error getting forced nickname settings: {e}")
            return None

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()

class SCVerificationView(discord.ui.View):
    """Main verification view with start button"""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="🚀 Start Verification", 
        style=discord.ButtonStyle.primary,
        custom_id="sc_start_verification"
    )
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start verification process"""
        modal = SCVerificationModal()
        await interaction.response.send_modal(modal)

class SCVerificationModal(discord.ui.Modal):
    """Modal for RSI handle input"""

    def __init__(self):
        super().__init__(title="Star Citizen Verification")

        self.rsi_handle = discord.ui.TextInput(
            label="RSI Handle",
            placeholder="Enter your RSI handle (e.g., YourHandle)",
            max_length=50,
            required=True
        )
        self.add_item(self.rsi_handle)

    async def on_submit(self, interaction: discord.Interaction):
        """Handle RSI handle submission"""
        await interaction.response.defer(ephemeral=True)

        handle = self.rsi_handle.value.strip()
        verifier = WorkingSCVerifier()
        db = VerificationDatabase()

        try:
            # Validate handle exists
            if not await verifier.validate_rsi_handle(handle):
                await interaction.followup.send(
                    f"<:0warning:1403284666831736842> RSI handle `{handle}` not found. Please check spelling and try again.",
                    ephemeral=True
                )
                return

            # Get profile data including potential UEE Citizen Record number
            profile_data = await verifier.get_profile_data(handle)

            if not profile_data or not profile_data.get('exists'):
                await interaction.followup.send(
                    f"<:0warning:1403284666831736842> Could not retrieve profile data for `{handle}`. Please try again later.",
                    ephemeral=True
                )
                return

            # Generate verification code
            verification_code = f"CARTEL-{''.join(random.choices(string.digits, k=8))}"

            # Store in database
            if not db.store_verification(interaction.user.id, handle, verification_code):
                await interaction.followup.send(
                    "❌ Database error. Please try again later.",
                    ephemeral=True
                )
                return

            # Prepare display name with UEE Citizen Record number
            display_name = profile_data.get('display_name', 'Unknown')
            citizen_id = profile_data.get('citizen_id', 'N/A')
            
            # Normalize citizen_id format: "n/a" → "N/A"
            if isinstance(citizen_id, str) and citizen_id.lower() == 'n/a':
                citizen_id = 'N/A'

            # Format display name with mathematical monospace for citizen ID
            formatted_display_name = f"{display_name} (`{citizen_id}`)"


            # Create instructions embed
            embed = discord.Embed(
                title="🚀 Star Citizen Verification",
                description=f"**RSI Handle:** `{handle}`\n"
                            f"**Display Name:** {formatted_display_name}\n\n"
                            f"Follow these steps to complete verification:",
                color=discord.Color.from_rgb(255, 0, 0) # Red embed color
            )

            embed.add_field(
                name="📋 Step 1: Add Verification Code",
                value=f"1. Go to [your RSI profile](https://robertsspaceindustries.com/citizens/{handle})\n"
                      f"2. Click 'Edit' on your profile\n"
                      f"3. Add this code to your **Bio/Description**:\n```{verification_code}```\n"
                      f"4. Save your profile",
                inline=False
            )

            embed.add_field(
                name="📋 Step 2: Complete Verification",
                value="Click the button below after adding the code to your profile",
                inline=False
            )

            embed.add_field(
                name="⏰ Important",
                value="• Code expires in 30 minutes\n• Profile changes may take a few minutes to appear",
                inline=False
            )

            embed.set_footer(text="CARTEL • Star Citizen Verification")
            embed.set_thumbnail(url="https://33e3e064-4992-4213-98a8-d6aebd96e858-00-jiddl6zxwpea.worf.replit.dev/images/verification_complete.png")

            view = SCVerificationCompleteView(handle, verification_code, profile_data) # Pass profile_data to the view
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in verification modal: {e}")
            await interaction.followup.send("❌ Verification error. Please try again.", ephemeral=True)
        finally:
            await verifier.close()
            db.close()

class SCVerificationCompleteView(discord.ui.View):
    """View for completing verification"""

    def __init__(self, handle: str, verification_code: str, profile_data: Dict[str, Any]): # Added profile_data parameter
        super().__init__(timeout=1800)  # 30 minutes
        self.handle = handle
        self.verification_code = verification_code
        self.profile_data = profile_data # Store profile_data

    @discord.ui.button(
        label="✅ Complete Verification",
        style=discord.ButtonStyle.success,
        custom_id="sc_complete_verification"
    )
    async def complete_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Complete the verification process"""
        await interaction.response.defer(ephemeral=True)

        verifier = WorkingSCVerifier()
        db = VerificationDatabase()

        try:
            # Check if code is in profile
            if await verifier.check_verification_code(self.handle, self.verification_code):
                # Get display title from the stored profile data with priority for organization rank
                display_title = None
                
                # Priority 1: Organization rank from profile data (this should be the user's rank in their org)
                if 'organization' in self.profile_data and isinstance(self.profile_data['organization'], dict):
                    org_rank = self.profile_data['organization'].get('rank')
                    if org_rank and org_rank.strip() and len(org_rank) > 2:
                        # Ensure we're not using organization SID like "CARTELPMC" as rank
                        if org_rank != self.profile_data['organization'].get('sid') and not org_rank.isupper():
                            display_title = org_rank
                            print(f"🎖️ Using organization rank as display title: '{display_title}'")
                
                # Priority 2: Extracted display_title from profile scraping
                if not display_title:
                    display_title = self.profile_data.get('display_title')
                    if display_title:
                        print(f"🏷️ Using extracted display_title: '{display_title}'")
                
                # Priority 3: Badge from API or profile data
                if not display_title:
                    display_title = self.profile_data.get('badge') or self.profile_data.get('title')
                    if display_title:
                        print(f"🏷️ Using badge/title as display_title: '{display_title}'")
                
                print(f"🔍 Final display_title for nickname: '{display_title}'")
                
                # Mark as verified and store display title
                if db.complete_verification(interaction.user.id, self.handle, display_title):
                    # Get verified role if it exists and set nickname
                    if interaction.guild:
                        # Get the configured verification role for this guild
                        verification_role_id = db.get_guild_verification_role(interaction.guild.id)
                        verified_role = None
                        if verification_role_id:
                            verified_role = interaction.guild.get_role(verification_role_id)
                        
                        if verified_role:
                            try:
                                member = interaction.guild.get_member(interaction.user.id)
                                if member:
                                    await member.add_roles(verified_role)
                                    
                                    # Set nickname with RSI handle and display title
                                    if display_title:
                                        new_nickname = f"{self.handle} | {display_title}"
                                        print(f"🏷️ Setting nickname to: {new_nickname}")
                                    else:
                                        new_nickname = self.handle
                                        print(f"🏷️ Setting nickname to: {new_nickname} (no display title)")
                                    
                                    try:
                                        # Check if bot has permission to manage nicknames
                                        if interaction.guild.me.guild_permissions.manage_nicknames:
                                            await member.edit(nick=new_nickname)
                                            print(f"✅ Successfully set nickname: {new_nickname}")
                                        else:
                                            print(f"❌ Bot lacks 'Manage Nicknames' permission - cannot set nickname")
                                            logger.warning(f"Bot lacks 'Manage Nicknames' permission in guild {interaction.guild.id}")
                                    except Exception as nick_error:
                                        logger.error(f"Failed to set nickname: {nick_error}")
                                        print(f"❌ Nickname setting failed: {nick_error}")
                                        # Nickname setting failed, but verification still succeeded
                                        
                            except Exception as e:
                                logger.error(f"Failed to add role: {e}")
                                # Role assignment failed, but verification still succeeded

                    # Prepare display name with UEE Citizen Record number for the success embed
                    display_name = self.profile_data.get('display_name', 'Unknown')
                    citizen_id = self.profile_data.get('citizen_id', 'N/A')
                    
                    # Normalize citizen_id format: "n/a" → "N/A"
                    if isinstance(citizen_id, str) and citizen_id.lower() == 'n/a':
                        citizen_id = 'N/A'
                        
                    formatted_display_name = f"{display_name} (`{citizen_id}`)" # Using backticks for monospace

                    # Generate custom verification image with RSI profile picture
                    custom_image_path = None
                    rsi_avatar_url = self.profile_data.get('avatar_url')
                    if rsi_avatar_url:
                        try:
                            from utils.verification_image_generator import VerificationImageGenerator
                            generator = VerificationImageGenerator()
                            custom_image_path = await generator.create_verification_image(
                                rsi_avatar_url, interaction.user.id
                            )
                        except Exception as img_error:
                            logger.error(f"Failed to generate custom verification image: {img_error}")

                    # Success embed with custom styling
                    embed = discord.Embed(
                        title="✅ Verification Complete!",
                        description=f"Successfully verified RSI handle: **{formatted_display_name}**",
                        color=0x00ff00
                    )
                    
                    # Add role and nickname information
                    role_info = ""
                    nickname_info = ""
                    
                    # Check if verified role was added
                    if interaction.guild and verified_role:
                        role_info = f"🎖️ **Role Assigned:** {verified_role.mention}\n"
                    
                    # Check if nickname was updated
                    if display_title:
                        nickname_info = f"🏷️ **Nickname Updated:** {self.handle} | {display_title}\n"
                    else:
                        nickname_info = f"🏷️ **Nickname Updated:** {self.handle}\n"

                    # Send lifecycle notification
                    try:
                        lifecycle_channel_id = 1328948377810894858
                        lifecycle_channel = interaction.guild.get_channel(lifecycle_channel_id)
                        if lifecycle_channel:
                            lifecycle_embed = discord.Embed(
                                title="✅ User Verified",
                                description=f"{interaction.user.mention} has completed Star Citizen verification",
                                color=0x00ff00
                            )
                            lifecycle_embed.add_field(
                                name="RSI Handle",
                                value=f"**{self.handle}**",
                                inline=True
                            )
                            lifecycle_embed.add_field(
                                name="User",
                                value=f"{interaction.user.mention}",
                                inline=True
                            )
                            if verified_role:
                                lifecycle_embed.add_field(
                                    name="Role Assigned",
                                    value=verified_role.mention,
                                    inline=True
                                )
                            lifecycle_embed.set_footer(text="CARTEL Verification System")
                            await lifecycle_channel.send(embed=lifecycle_embed)
                            print(f"✅ Sent lifecycle notification for {interaction.user} verification")
                    except Exception as e:
                        print(f"❌ Error sending lifecycle notification: {e}")
                    
                    embed.add_field(
                        name="🎉 Welcome to the Community!",
                        value=f"{role_info}{nickname_info}You now have access to verified member features and exclusive channels.",
                        inline=False
                    )
                    
                    # Use custom image if generated successfully, otherwise use default
                    if custom_image_path and os.path.exists(custom_image_path):
                        # Upload the custom image to Discord
                        file = discord.File(custom_image_path, filename=f"verification_{interaction.user.id}.png")
                        embed.set_image(url=f"attachment://verification_{interaction.user.id}.png")
                        await interaction.followup.send(embed=embed, file=file, ephemeral=True)
                    else:
                        # Fallback to new verification complete image
                        embed.set_image(url="https://33e3e064-4992-4213-98a8-d6aebd96e858-00-jiddl6zxwpea.worf.replit.dev/images/verification_complete.png")
                        await interaction.followup.send(embed=embed, ephemeral=True)
                else:
                    await interaction.followup.send("❌ Database error during verification.", ephemeral=True)
            else:
                await interaction.followup.send(
                    f"<:0warning:1403284666831736842> Verification code not found in your RSI profile.\n"
                    f"Make sure you added `{self.verification_code}` to your bio and saved the changes.",
                    ephemeral=True
                )

        except Exception as e:
            logger.error(f"Error completing verification: {e}")
            await interaction.followup.send("❌ Verification error. Please try again.", ephemeral=True)
        finally:
            await verifier.close()
            db.close()

def setup_sc_verification_commands(bot):
    """Setup Star Citizen verification commands"""

    @bot.tree.command(name="sc-verify", description="🚀 Verify your Star Citizen account")
    async def sc_verify(interaction: discord.Interaction):
        """Start Star Citizen verification"""
        embed = discord.Embed(
            title="🚀 Star Citizen Verification",
            description="Verify your RSI handle to get access to verified member features.",
            color=0x00d4ff
        )
        embed.add_field(
            name="📋 How it works",
            value="1. Click 'Start Verification'\n2. Enter your RSI handle\n3. Add verification code to your RSI profile\n4. Complete verification",
            inline=False
        )
        embed.set_thumbnail(url="https://33e3e064-4992-4213-98a8-d6aebd96e858-00-jiddl6zxwpea.worf.replit.dev/images/verification_complete.png")

        view = SCVerificationView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @bot.tree.command(name="sc-status", description="📊 Check your verification status")
    async def sc_status(interaction: discord.Interaction):
        """Check verification status"""
        db = VerificationDatabase()
        verification = db.get_verification(interaction.user.id)

        if verification:
            # Fetch profile data again to get the latest display name and citizen ID
            verifier = WorkingSCVerifier()
            profile_data = await verifier.get_profile_data(verification['rsi_handle'])
            verifier.close() # Close the session immediately after use

            if profile_data:
                display_name = profile_data.get('display_name', 'Unknown')
                citizen_id = profile_data.get('citizen_id', 'N/A')
                
                # Normalize citizen_id format: "n/a" → "N/A"
                if isinstance(citizen_id, str) and citizen_id.lower() == 'n/a':
                    citizen_id = 'N/A'
                    
                formatted_display_name = f"{display_name} (`{citizen_id}`)" # Using backticks for monospace
            else:
                formatted_display_name = verification['rsi_handle'] # Fallback to handle if profile data fails

            embed = discord.Embed(
                title="📊 Verification Status",
                color=0x00ff00 if verification['verified'] else 0xffaa00
            )
            embed.add_field(name="RSI Handle", value=formatted_display_name, inline=True)
            embed.add_field(name="Status", value="✅ Verified" if verification['verified'] else "⏳ Pending", inline=True)

            if verification['verified']:
                embed.add_field(name="Verified At", value=verification['verified_at'].strftime('%Y-%m-%d %H:%M UTC'), inline=False)
        else:
            embed = discord.Embed(
                title="📊 Verification Status",
                description="❌ Not verified. Use `/sc-verify` to start verification.",
                color=0xff4444
            )

        db.close()
        await interaction.response.send_message(embed=embed, ephemeral=True)

    return True