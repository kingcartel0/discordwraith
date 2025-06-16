import aiohttp
import discord
from typing import Dict, Any, Optional
import urllib.parse
import asyncio
import json
import re
import os
from datetime import datetime


class TelegramInfoSystem:
    """Enhanced Telegram profile information lookup system with Bot API integration"""
    
    def __init__(self):
        self.session = None
        self.bot_token = os.environ.get('TELEGRAM_BOT_TOKEN')
        self.api_base = "https://api.telegram.org/bot"
    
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
    
    async def get_telegram_profile_info(self, username: str) -> Dict[str, Any]:
        """
        Get comprehensive Telegram profile information using Bot API and web scraping
        Returns detailed profile information for educational/verification purposes
        """
        try:
            session = await self.get_session()
            
            # Clean username (remove @ if present)
            username = username.lstrip('@').strip()
            
            if not username:
                return {"error": "Please provide a valid Telegram username"}
            
            # Try Bot API first if token is available
            if self.bot_token:
                bot_info = await self._check_telegram_bot_api(session, username)
                if bot_info and bot_info.get("success"):
                    return bot_info
            
            # Fallback to web scraping for public profiles
            web_info = await self._check_telegram_web_enhanced(session, username)
            if web_info:
                return web_info
            
            # Advanced fallback with multiple endpoints
            advanced_info = await self._check_telegram_advanced(session, username)
            if advanced_info:
                return advanced_info
            
            return {
                "found": False,
                "username": username,
                "status": "Profile not found or private",
                "profile_url": f"https://t.me/{username}",
                "lookup_timestamp": datetime.now().isoformat(),
                "data_sources": ["Web scraping", "Public API"],
                "limitations": [
                    "Profile may be private or restricted",
                    "Username may not exist or be deactivated",
                    "Some information requires Bot API access"
                ],
                "suggestions": [
                    "Verify the exact username spelling",
                    "Check if the profile is publicly accessible",
                    "Ensure the username belongs to an active account"
                ]
            }
                
        except Exception as e:
            print(f"Error retrieving Telegram profile: {e}")
            return {"error": f"Unable to retrieve profile information: {str(e)}"}
    
    async def _check_telegram_bot_api(self, session: aiohttp.ClientSession, username: str) -> Optional[Dict]:
        """Check Telegram profile using Bot API (requires bot token)"""
        try:
            if not self.bot_token:
                return None
                
            # Try to get chat info using Bot API
            api_url = f"{self.api_base}{self.bot_token}/getChat"
            
            timeout = aiohttp.ClientTimeout(total=10)
            data = {"chat_id": f"@{username}"}
            
            async with session.post(api_url, json=data, timeout=timeout) as response:
                if response.status == 200:
                    result = await response.json()
                    
                    if result.get("ok") and result.get("result"):
                        chat_data = result["result"]
                        return self._parse_bot_api_data(chat_data, username)
                        
        except Exception as e:
            print(f"Bot API check failed: {e}")
            return None
    
    async def _check_telegram_web_enhanced(self, session: aiohttp.ClientSession, username: str) -> Optional[Dict]:
        """Enhanced web scraping with multiple data extraction methods"""
        try:
            profile_url = f"https://t.me/{username}"
            
            timeout = aiohttp.ClientTimeout(total=15)
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            
            async with session.get(profile_url, headers=headers, timeout=timeout) as response:
                if response.status == 200:
                    html_content = await response.text()
                    profile_data = self._parse_telegram_profile_enhanced(html_content, username)
                    
                    if profile_data:
                        profile_data["profile_url"] = profile_url
                        profile_data["status"] = "Public profile found via web"
                        profile_data["data_source"] = "Enhanced web scraping"
                        profile_data["lookup_timestamp"] = datetime.now().isoformat()
                        return profile_data
                        
        except Exception as e:
            print(f"Enhanced web scraping failed: {e}")
            return None
    
    async def _check_telegram_advanced(self, session: aiohttp.ClientSession, username: str) -> Optional[Dict]:
        """Advanced fallback methods for profile detection"""
        try:
            # Try alternate endpoints
            endpoints = [
                f"https://t.me/s/{username}",  # Channel/group preview
                f"https://telegram.me/{username}",  # Alternative domain
            ]
            
            for endpoint in endpoints:
                try:
                    timeout = aiohttp.ClientTimeout(total=10)
                    async with session.get(endpoint, timeout=timeout) as response:
                        if response.status == 200:
                            html_content = await response.text()
                            
                            # Basic existence check
                            if username.lower() in html_content.lower():
                                return {
                                    "found": True,
                                    "username": username,
                                    "display_name": username.title(),
                                    "description": "Profile detected via advanced search",
                                    "profile_url": f"https://t.me/{username}",
                                    "status": "Profile exists (limited data)",
                                    "data_source": "Advanced detection",
                                    "lookup_timestamp": datetime.now().isoformat(),
                                    "verification_note": "Profile confirmed to exist but detailed information not accessible",
                                    "success": True
                                }
                except:
                    continue
                    
            return None
            
        except Exception as e:
            print(f"Advanced detection failed: {e}")
            return None
    
    def _parse_telegram_profile(self, html_content: str, username: str) -> Optional[Dict]:
        """Parse Telegram profile information from HTML"""
        try:
            profile_info = {
                "found": True,
                "username": username,
                "display_name": "Unknown",
                "description": "No description available",
                "profile_photo": None,
                "verified": False,
                "type": "user"
            }
            
            # Look for page title which contains display name
            if '<title>' in html_content and '</title>' in html_content:
                title_start = html_content.find('<title>') + 7
                title_end = html_content.find('</title>', title_start)
                title = html_content[title_start:title_end].strip()
                
                if title and title != "Telegram":
                    # Remove " (@username)" from title if present
                    if f" (@{username})" in title:
                        title = title.replace(f" (@{username})", "")
                    profile_info["display_name"] = title
            
            # Look for meta description
            if 'property="og:description"' in html_content:
                desc_start = html_content.find('property="og:description" content="')
                if desc_start != -1:
                    desc_start += 35  # Length of 'property="og:description" content="'
                    desc_end = html_content.find('"', desc_start)
                    if desc_end != -1:
                        description = html_content[desc_start:desc_end].strip()
                        if description and description != "":
                            profile_info["description"] = description
            
            # Look for profile image
            if 'property="og:image"' in html_content:
                img_start = html_content.find('property="og:image" content="')
                if img_start != -1:
                    img_start += 29  # Length of 'property="og:image" content="'
                    img_end = html_content.find('"', img_start)
                    if img_end != -1:
                        image_url = html_content[img_start:img_end].strip()
                        if image_url and image_url.startswith('http'):
                            profile_info["profile_photo"] = image_url
            
            # Check if it's a channel or group
            if 'tgme_page_extra' in html_content:
                if 'subscribers' in html_content.lower():
                    profile_info["type"] = "channel"
                elif 'members' in html_content.lower():
                    profile_info["type"] = "group"
            
            # Check for verification badge
            if 'verified' in html_content.lower() or 'tgme_page_verified' in html_content:
                profile_info["verified"] = True
            
            return profile_info
            
        except Exception as e:
            print(f"Error parsing Telegram profile: {e}")
            return None
    
    def create_profile_embed(self, username: str, info: Dict[str, Any]) -> discord.Embed:
        """Create Discord embed with Telegram profile information"""
        
        if "error" in info:
            embed = discord.Embed(
                title="❌ Profile Information Unavailable",
                description=info["error"],
                color=0xff0000
            )
            return embed
        
        # Create profile embed
        embed = discord.Embed(
            title=f"📱 Telegram Profile: @{username}",
            color=0x0088cc  # Telegram blue color
        )
        
        # Add profile photo if available
        if info.get("profile_photo"):
            embed.set_thumbnail(url=info["profile_photo"])
        
        # Add display name
        if info.get("display_name") and info["display_name"] != "Unknown":
            embed.add_field(
                name="👤 Display Name",
                value=info["display_name"],
                inline=True
            )
        
        # Add username
        embed.add_field(
            name="🔗 Username",
            value=f"@{info.get('username', username)}",
            inline=True
        )
        
        # Add profile type
        profile_type = info.get("type", "user").title()
        if info.get("verified"):
            profile_type += " ✅"
        
        embed.add_field(
            name="📋 Type",
            value=profile_type,
            inline=True
        )
        
        # Add description
        if info.get("description") and info["description"] != "No description available":
            embed.add_field(
                name="📝 Description",
                value=info["description"][:1024],  # Discord field limit
                inline=False
            )
        
        # Add status
        embed.add_field(
            name="🔍 Status",
            value=info.get("status", "Profile checked"),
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
                value=f"[View on Telegram]({info['profile_url']})",
                inline=False
            )
        
        embed.set_footer(text="📱 Telegram profile information • Educational purposes only")
        
        return embed
    
    def create_profile_view(self, username: str, info: Dict[str, Any]) -> discord.ui.View:
        """Create Discord view with profile button"""
        view = discord.ui.View(timeout=300)
        
        # Add profile button if URL is available
        if info.get("profile_url"):
            profile_button = discord.ui.Button(
                label=f"Open @{username} Profile",
                emoji="📱",
                style=discord.ButtonStyle.link,
                url=info["profile_url"]
            )
            view.add_item(profile_button)
        
        # Add search button for alternative lookup
        search_button = discord.ui.Button(
            label="Search on Telegram",
            emoji="🔍",
            style=discord.ButtonStyle.link,
            url=f"https://telegram.me/{username}"
        )
        view.add_item(search_button)
        
        return view
    
    async def close(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()


# Global instance
telegram_info_system = TelegramInfoSystem()