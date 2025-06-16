import aiohttp
import discord
from typing import Dict, Any, Optional
import urllib.parse
import asyncio
import json
import re
import os
from datetime import datetime


class KickInfoSystem:
    """Kick.com profile information lookup system"""
    
    def __init__(self):
        self.session = None
        self.base_url = "https://kick.com/api/v1"
        self.public_url = "https://kick.com"
    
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
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                    'Accept': 'application/json, text/html, */*',
                    'Accept-Language': 'en-US,en;q=0.9'
                }
            )
        return self.session
    
    async def get_kick_profile_info(self, username: str) -> Dict[str, Any]:
        """
        Get Kick.com profile information using public API and web scraping
        Returns comprehensive profile information for educational/verification purposes
        """
        try:
            session = await self.get_session()
            
            # Clean username (remove @ if present)
            username = username.lstrip('@').strip().lower()
            
            if not username:
                return {"error": "Please provide a valid Kick username"}
            
            # Try API first, then fallback to web scraping
            profile_info = await self._check_kick_api(session, username)
            
            if not profile_info:
                profile_info = await self._check_kick_profile_web(session, username)
            
            if profile_info:
                return profile_info
            else:
                return {
                    "found": False,
                    "username": username,
                    "status": "Profile not found or private",
                    "profile_url": f"https://kick.com/{username}",
                    "note": "Profile may be private, suspended, or username may not exist",
                    "suggestions": [
                        "Verify the username is correct",
                        "Check if the channel exists on Kick.com",
                        "Ensure the profile is public"
                    ]
                }
                
        except Exception as e:
            print(f"Error retrieving Kick profile: {e}")
            return {"error": f"Unable to retrieve profile information: {str(e)}"}
    
    async def _check_kick_api(self, session: aiohttp.ClientSession, username: str) -> Optional[Dict]:
        """Check Kick profile using public API"""
        try:
            # Kick API endpoint for channel info
            api_url = f"{self.base_url}/channels/{username}"
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(api_url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data and isinstance(data, dict):
                        profile_data = self._parse_kick_api_data(data, username)
                        if profile_data:
                            profile_data["profile_url"] = f"https://kick.com/{username}"
                            profile_data["status"] = "Public profile found via API"
                            return profile_data
                elif response.status == 404:
                    return None
                else:
                    print(f"Kick API returned status: {response.status}")
                    return None
                    
        except asyncio.TimeoutError:
            print(f"Timeout checking Kick API for {username}")
            return None
        except Exception as e:
            print(f"Error checking Kick API: {e}")
            return None
    
    async def _check_kick_profile_web(self, session: aiohttp.ClientSession, username: str) -> Optional[Dict]:
        """Check public Kick profile using web scraping"""
        try:
            # Kick public profile URL
            profile_url = f"https://kick.com/{username}"
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(profile_url, timeout=timeout) as response:
                if response.status == 200:
                    html_content = await response.text()
                    
                    # Parse profile information from HTML
                    profile_data = self._parse_kick_profile_web(html_content, username)
                    
                    if profile_data:
                        profile_data["profile_url"] = profile_url
                        profile_data["status"] = "Public profile found via web"
                        return profile_data
                elif response.status == 404:
                    return None
                else:
                    print(f"Kick profile check returned status: {response.status}")
                    return None
                    
        except asyncio.TimeoutError:
            print(f"Timeout checking Kick profile for {username}")
            return None
        except Exception as e:
            print(f"Error checking Kick profile: {e}")
            return None
    
    def _parse_kick_api_data(self, data: Dict, username: str) -> Optional[Dict]:
        """Parse Kick API response data"""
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
                "category": None,
                "title": None,
                "chatroom_id": None
            }
            
            # Extract basic info
            if 'slug' in data:
                profile_info["username"] = data['slug']
            
            if 'user' in data and isinstance(data['user'], dict):
                user_data = data['user']
                
                profile_info["display_name"] = user_data.get('username', username.title())
                profile_info["verified"] = user_data.get('verified', False)
                
                if user_data.get('profile_pic'):
                    profile_info["profile_photo"] = user_data['profile_pic']
            
            # Extract stream info
            if 'livestream' in data and data['livestream']:
                stream_data = data['livestream']
                profile_info["live"] = True
                profile_info["title"] = stream_data.get('session_title', 'Live Stream')
                
                if 'categories' in stream_data and stream_data['categories']:
                    profile_info["category"] = stream_data['categories'][0].get('name')
            
            # Extract follower count
            if 'followers_count' in data:
                followers = data['followers_count']
                if isinstance(followers, int):
                    if followers >= 1000000:
                        profile_info["followers"] = f"{followers/1000000:.1f}M"
                    elif followers >= 1000:
                        profile_info["followers"] = f"{followers/1000:.1f}K"
                    else:
                        profile_info["followers"] = str(followers)
            
            # Extract description
            if 'user' in data and 'bio' in data['user']:
                bio = data['user']['bio']
                if bio and bio.strip():
                    profile_info["description"] = bio.strip()
            
            # Extract chatroom ID
            if 'chatroom' in data and 'id' in data['chatroom']:
                profile_info["chatroom_id"] = data['chatroom']['id']
            
            return profile_info
            
        except Exception as e:
            print(f"Error parsing Kick API data: {e}")
            return None
    
    def _parse_kick_profile_web(self, html_content: str, username: str) -> Optional[Dict]:
        """Parse Kick profile information from HTML"""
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
                "category": None,
                "title": None
            }
            
            # Look for JSON data in script tags
            script_pattern = r'window\.__NUXT__\s*=\s*({.*?});'
            script_match = re.search(script_pattern, html_content, re.DOTALL)
            
            if script_match:
                try:
                    json_str = script_match.group(1)
                    # Clean up the JSON string
                    json_str = re.sub(r'undefined', 'null', json_str)
                    json_data = json.loads(json_str)
                    
                    # Navigate through the nested structure
                    if isinstance(json_data, dict) and 'data' in json_data:
                        data = json_data['data']
                        
                        # Look for channel data
                        for key, value in data.items():
                            if isinstance(value, dict) and 'slug' in value:
                                if value['slug'].lower() == username.lower():
                                    # Found the channel data
                                    profile_info["username"] = value.get('slug', username)
                                    
                                    if 'user' in value:
                                        user_data = value['user']
                                        profile_info["display_name"] = user_data.get('username', username.title())
                                        profile_info["verified"] = user_data.get('verified', False)
                                        
                                        if user_data.get('profile_pic'):
                                            profile_info["profile_photo"] = user_data['profile_pic']
                                        
                                        if user_data.get('bio'):
                                            profile_info["description"] = user_data['bio']
                                    
                                    # Check if live
                                    if 'livestream' in value and value['livestream']:
                                        profile_info["live"] = True
                                        stream_data = value['livestream']
                                        profile_info["title"] = stream_data.get('session_title', 'Live Stream')
                                        
                                        if 'categories' in stream_data and stream_data['categories']:
                                            profile_info["category"] = stream_data['categories'][0].get('name')
                                    
                                    # Get follower count
                                    if 'followers_count' in value:
                                        followers = value['followers_count']
                                        if isinstance(followers, int):
                                            if followers >= 1000000:
                                                profile_info["followers"] = f"{followers/1000000:.1f}M"
                                            elif followers >= 1000:
                                                profile_info["followers"] = f"{followers/1000:.1f}K"
                                            else:
                                                profile_info["followers"] = str(followers)
                                    
                                    break
                                
                except json.JSONDecodeError:
                    pass
            
            # Fallback: Look for meta tags
            if profile_info["display_name"] == username.title():
                # Look for page title
                title_match = re.search(r'<title[^>]*>([^<]+)</title>', html_content, re.IGNORECASE)
                if title_match:
                    title = title_match.group(1).strip()
                    if ' - Kick' in title:
                        display_name = title.replace(' - Kick', '').strip()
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
            
            # Check for live indicator
            if 'live' in html_content.lower() or 'streaming' in html_content.lower():
                # More specific checks would be needed for accurate live status
                pass
            
            return profile_info
            
        except Exception as e:
            print(f"Error parsing Kick profile: {e}")
            return None
    
    def create_profile_embed(self, username: str, info: Dict[str, Any]) -> discord.Embed:
        """Create Discord embed with Kick profile information"""
        
        if "error" in info:
            embed = discord.Embed(
                title="❌ Profile Information Unavailable",
                description=info["error"],
                color=0xff0000
            )
            return embed
        
        # Create profile embed with Kick green color
        embed = discord.Embed(
            title=f"🎯 Kick Profile: {info.get('display_name', username)}",
            color=0x53fc18  # Kick green color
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
        
        # Add follower count
        if info.get("followers") and info["followers"] != "Unknown":
            embed.add_field(
                name="👥 Followers",
                value=info["followers"],
                inline=True
            )
        
        # Add live status
        if info.get("live"):
            live_text = "🔴 **LIVE**"
            if info.get("category"):
                live_text += f" - {info['category']}"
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
                value=f"[View on Kick]({info['profile_url']})",
                inline=False
            )
        
        embed.set_footer(text="🎯 Kick.com profile information • Educational purposes only")
        
        return embed
    
    def create_profile_view(self, username: str, info: Dict[str, Any]) -> discord.ui.View:
        """Create Discord view with profile button"""
        view = discord.ui.View(timeout=300)
        
        # Add profile button if URL is available
        if info.get("profile_url"):
            profile_button = discord.ui.Button(
                label=f"Open {info.get('display_name', username)} on Kick",
                emoji="🎯",
                style=discord.ButtonStyle.link,
                url=info["profile_url"]
            )
            view.add_item(profile_button)
        
        # Add browse button
        browse_button = discord.ui.Button(
            label="Browse Kick Streams",
            emoji="🔍",
            style=discord.ButtonStyle.link,
            url="https://kick.com/categories"
        )
        view.add_item(browse_button)
        
        return view
    
    async def close(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()


# Global instance
kick_info_system = KickInfoSystem()