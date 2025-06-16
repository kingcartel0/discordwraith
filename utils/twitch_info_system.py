import aiohttp
import discord
from typing import Dict, Any, Optional
import urllib.parse
import asyncio
import json
import re
import os
from datetime import datetime


class TwitchInfoSystem:
    """Twitch profile information lookup system"""
    
    def __init__(self):
        self.session = None
        self.base_url = "https://api.twitch.tv/helix"
        self.public_url = "https://twitch.tv"
        self.client_id = os.environ.get('TWITCH_CLIENT_ID')
        self.client_secret = os.environ.get('TWITCH_CLIENT_SECRET')
        self.access_token = None
    
    async def get_session(self):
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            connector = aiohttp.TCPConnector(
                limit=50,
                limit_per_host=10,
                ttl_dns_cache=300,
                use_dns_cache=True,
                force_close=True,
                enable_cleanup_closed=True
            )
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
            )
        return self.session
    
    async def get_twitch_profile_info(self, username: str) -> Dict[str, Any]:
        """
        Get comprehensive Twitch profile information using official API and web scraping
        Returns detailed profile information for educational/verification purposes
        """
        try:
            session = await self.get_session()
            
            # Clean username (remove @ if present)
            username = username.lstrip('@').strip().lower()
            
            if not username:
                return {"error": "Please provide a valid Twitch username"}
            
            # Try official Twitch API first if credentials are available
            if self.client_id and self.client_secret:
                api_info = await self._check_twitch_api(session, username)
                if api_info and api_info.get("success"):
                    return api_info
            
            # Fallback to web scraping for public profiles
            profile_info = await self._check_twitch_profile(session, username)
            
            if profile_info:
                return profile_info
            else:
                return {
                    "found": False,
                    "username": username,
                    "status": "Profile not found or private",
                    "profile_url": f"https://twitch.tv/{username}",
                    "lookup_timestamp": datetime.now().isoformat(),
                    "data_sources": ["Twitch API", "Web scraping"],
                    "note": "Profile may be private, suspended, or username may not exist",
                    "suggestions": [
                        "Verify the exact username spelling",
                        "Check if the channel exists on Twitch",
                        "Ensure the profile is publicly accessible"
                    ]
                }
                
        except Exception as e:
            print(f"Error retrieving Twitch profile: {e}")
            return {"error": f"Unable to retrieve profile information: {str(e)}"}
    
    async def _get_access_token(self, session: aiohttp.ClientSession) -> Optional[str]:
        """Get OAuth access token for Twitch API"""
        try:
            if not self.client_id or not self.client_secret:
                return None
                
            if self.access_token:
                return self.access_token
                
            # Request app access token
            token_url = "https://id.twitch.tv/oauth2/token"
            data = {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "grant_type": "client_credentials"
            }
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with session.post(token_url, data=data, timeout=timeout) as response:
                if response.status == 200:
                    token_data = await response.json()
                    self.access_token = token_data.get("access_token")
                    return self.access_token
                    
        except Exception as e:
            print(f"Failed to get Twitch access token: {e}")
            return None
    
    async def _check_twitch_api(self, session: aiohttp.ClientSession, username: str) -> Optional[Dict]:
        """Check Twitch profile using official API"""
        try:
            access_token = await self._get_access_token(session)
            if not access_token:
                return None
                
            # Get user information
            headers = {
                "Client-ID": self.client_id,
                "Authorization": f"Bearer {access_token}"
            }
            
            api_url = f"{self.base_url}/users?login={username}"
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with session.get(api_url, headers=headers, timeout=timeout) as response:
                if response.status == 200:
                    user_data = await response.json()
                    
                    if user_data.get("data"):
                        user_info = user_data["data"][0]
                        
                        # Get additional stream info if live
                        stream_info = await self._get_stream_info(session, user_info["id"], headers)
                        
                        # Get follower count
                        follower_count = await self._get_follower_count(session, user_info["id"], headers)
                        
                        return self._parse_api_data(user_info, stream_info, follower_count, username)
                        
        except Exception as e:
            print(f"Twitch API check failed: {e}")
            return None
    
    async def _get_stream_info(self, session: aiohttp.ClientSession, user_id: str, headers: Dict) -> Optional[Dict]:
        """Get current stream information"""
        try:
            stream_url = f"{self.base_url}/streams?user_id={user_id}"
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with session.get(stream_url, headers=headers, timeout=timeout) as response:
                if response.status == 200:
                    stream_data = await response.json()
                    return stream_data["data"][0] if stream_data.get("data") else None
                    
        except Exception as e:
            print(f"Failed to get stream info: {e}")
            return None
    
    async def _get_follower_count(self, session: aiohttp.ClientSession, user_id: str, headers: Dict) -> Optional[int]:
        """Get follower count for the user"""
        try:
            # Note: Twitch deprecated the followers endpoint for most use cases
            # This would require additional permissions or different approach
            return None
            
        except Exception as e:
            print(f"Failed to get follower count: {e}")
            return None
    
    def _parse_api_data(self, user_info: Dict, stream_info: Optional[Dict], follower_count: Optional[int], username: str) -> Dict[str, Any]:
        """Parse Twitch API response data"""
        try:
            profile_data = {
                "found": True,
                "username": username,
                "display_name": user_info.get("display_name", username.title()),
                "description": user_info.get("description", "No description available"),
                "profile_photo": user_info.get("profile_image_url"),
                "verified": user_info.get("broadcaster_type") in ["partner", "affiliate"],
                "account_type": user_info.get("broadcaster_type", "user").title(),
                "user_id": user_info.get("id"),
                "created_at": user_info.get("created_at"),
                "view_count": user_info.get("view_count", 0),
                "data_source": "Twitch API",
                "success": True,
                "status": "Authentic profile data retrieved",
                "lookup_timestamp": datetime.now().isoformat()
            }
            
            # Add follower count if available
            if follower_count is not None:
                if follower_count >= 1000000:
                    profile_data["followers"] = f"{follower_count/1000000:.1f}M"
                elif follower_count >= 1000:
                    profile_data["followers"] = f"{follower_count/1000:.1f}K"
                else:
                    profile_data["followers"] = str(follower_count)
            
            # Add stream information if live
            if stream_info:
                profile_data.update({
                    "live": True,
                    "stream_title": stream_info.get("title"),
                    "game_name": stream_info.get("game_name"),
                    "viewer_count": stream_info.get("viewer_count", 0),
                    "stream_language": stream_info.get("language"),
                    "stream_started": stream_info.get("started_at"),
                    "thumbnail_url": stream_info.get("thumbnail_url")
                })
            else:
                profile_data["live"] = False
            
            return profile_data
            
        except Exception as e:
            print(f"Error parsing API data: {e}")
            return {"error": f"Failed to parse API response: {str(e)}"}

    async def _check_twitch_profile(self, session: aiohttp.ClientSession, username: str) -> Optional[Dict]:
        """Check public Twitch profile using web scraping"""
        try:
            # Twitch public profile URL
            profile_url = f"https://twitch.tv/{username}"
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(profile_url, timeout=timeout) as response:
                if response.status == 200:
                    html_content = await response.text()
                    
                    # Parse profile information from HTML
                    profile_data = self._parse_twitch_profile(html_content, username)
                    
                    if profile_data:
                        profile_data["profile_url"] = profile_url
                        profile_data["status"] = "Public profile found"
                        return profile_data
                elif response.status == 404:
                    return None
                else:
                    print(f"Twitch profile check returned status: {response.status}")
                    return None
                    
        except asyncio.TimeoutError:
            print(f"Timeout checking Twitch profile for {username}")
            return None
        except Exception as e:
            print(f"Error checking Twitch profile: {e}")
            return None
    
    def _parse_twitch_profile(self, html_content: str, username: str) -> Optional[Dict]:
        """Parse Twitch profile information from HTML"""
        try:
            profile_info = {
                "found": True,
                "username": username,
                "display_name": username.title(),
                "description": "No description available",
                "profile_photo": None,
                "verified": False,
                "live": False,
                "followers": "Unknown",
                "game": None,
                "title": None
            }
            
            # Look for JSON data in script tags
            script_pattern = r'<script[^>]*>window\.__INITIAL_STATE__\s*=\s*({.*?});'
            script_match = re.search(script_pattern, html_content, re.DOTALL)
            
            if script_match:
                try:
                    json_data = json.loads(script_match.group(1))
                    
                    # Extract channel data
                    if 'users' in json_data and 'byID' in json_data['users']:
                        users = json_data['users']['byID']
                        for user_id, user_data in users.items():
                            if user_data.get('login', '').lower() == username.lower():
                                profile_info["display_name"] = user_data.get('displayName', username.title())
                                profile_info["description"] = user_data.get('description', 'No description available')
                                profile_info["verified"] = user_data.get('isPartner', False) or user_data.get('isAffiliate', False)
                                
                                if user_data.get('profileImageURL'):
                                    profile_info["profile_photo"] = user_data['profileImageURL']
                                
                                # Check if live
                                if 'streams' in json_data and 'byID' in json_data['streams']:
                                    for stream_id, stream_data in json_data['streams']['byID'].items():
                                        if stream_data.get('user', {}).get('login', '').lower() == username.lower():
                                            profile_info["live"] = True
                                            profile_info["game"] = stream_data.get('game', {}).get('displayName')
                                            profile_info["title"] = stream_data.get('title')
                                            break
                                break
                                
                except json.JSONDecodeError:
                    pass
            
            # Fallback: Look for meta tags
            if profile_info["display_name"] == username.title():
                # Look for page title
                title_match = re.search(r'<title[^>]*>([^<]+)</title>', html_content, re.IGNORECASE)
                if title_match:
                    title = title_match.group(1).strip()
                    if ' - Twitch' in title:
                        display_name = title.replace(' - Twitch', '').strip()
                        if display_name and display_name != username:
                            profile_info["display_name"] = display_name
            
            # Look for meta description
            desc_match = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\']([^"\']*)["\']', html_content, re.IGNORECASE)
            if desc_match and profile_info["description"] == "No description available":
                description = desc_match.group(1).strip()
                if description and description != "":
                    profile_info["description"] = description
            
            # Look for og:image
            img_match = re.search(r'<meta[^>]*property=["\']og:image["\'][^>]*content=["\']([^"\']*)["\']', html_content, re.IGNORECASE)
            if img_match and not profile_info["profile_photo"]:
                image_url = img_match.group(1).strip()
                if image_url and image_url.startswith('http'):
                    profile_info["profile_photo"] = image_url
            
            # Check for partner badge
            if 'partner' in html_content.lower() or 'verified' in html_content.lower():
                profile_info["verified"] = True
            
            return profile_info
            
        except Exception as e:
            print(f"Error parsing Twitch profile: {e}")
            return None
    
    def create_profile_embed(self, username: str, info: Dict[str, Any]) -> discord.Embed:
        """Create Discord embed with Twitch profile information"""
        
        if "error" in info:
            embed = discord.Embed(
                title="❌ Profile Information Unavailable",
                description=info["error"],
                color=0xff0000
            )
            return embed
        
        # Create profile embed with Twitch purple color
        embed = discord.Embed(
            title=f"🎮 Twitch Profile: {info.get('display_name', username)}",
            color=0x9146ff  # Twitch purple color
        )
        
        # Add profile photo if available
        if info.get("profile_photo"):
            embed.set_thumbnail(url=info["profile_photo"])
        
        # Add username
        embed.add_field(
            name="👤 Username",
            value=f"@{info.get('username', username)}",
            inline=True
        )
        
        # Add display name if different
        if info.get("display_name") and info["display_name"].lower() != username.lower():
            embed.add_field(
                name="✨ Display Name",
                value=info["display_name"],
                inline=True
            )
        
        # Add verification status
        verification = "✅ Verified" if info.get("verified") else "❌ Not Verified"
        embed.add_field(
            name="🔰 Status",
            value=verification,
            inline=True
        )
        
        # Add live status
        if info.get("live"):
            live_text = "🔴 **LIVE**"
            if info.get("game"):
                live_text += f" - Playing {info['game']}"
            embed.add_field(
                name="📺 Stream Status",
                value=live_text,
                inline=False
            )
            
            if info.get("title"):
                embed.add_field(
                    name="📝 Stream Title",
                    value=info["title"][:1024],  # Discord field limit
                    inline=False
                )
        else:
            embed.add_field(
                name="📺 Stream Status",
                value="⚫ Offline",
                inline=False
            )
        
        # Add description
        if info.get("description") and info["description"] != "No description available":
            embed.add_field(
                name="📄 Description",
                value=info["description"][:1024],  # Discord field limit
                inline=False
            )
        
        # Add suggestions if profile not found
        if "suggestions" in info and info["suggestions"]:
            suggestions_text = "\n".join([f"• {suggestion}" for suggestion in info["suggestions"]])
            embed.add_field(
                name="💡 Suggestions",
                value=suggestions_text,
                inline=False
            )
        
        # Add profile URL
        if info.get("profile_url"):
            embed.add_field(
                name="🌐 Profile Link",
                value=f"[View on Twitch]({info['profile_url']})",
                inline=False
            )
        
        embed.set_footer(text="🎮 Twitch profile information • Educational purposes only")
        
        return embed
    
    def create_profile_view(self, username: str, info: Dict[str, Any]) -> discord.ui.View:
        """Create Discord view with profile button"""
        view = discord.ui.View(timeout=300)
        
        # Add profile button if URL is available
        if info.get("profile_url"):
            profile_button = discord.ui.Button(
                label=f"Open {info.get('display_name', username)} on Twitch",
                emoji="🎮",
                style=discord.ButtonStyle.link,
                url=info["profile_url"]
            )
            view.add_item(profile_button)
        
        # Add directory search button
        search_button = discord.ui.Button(
            label="Search Twitch Directory",
            emoji="🔍",
            style=discord.ButtonStyle.link,
            url=f"https://twitch.tv/directory/game"
        )
        view.add_item(search_button)
        
        return view
    
    async def close(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()


# Global instance
twitch_info_system = TwitchInfoSystem()