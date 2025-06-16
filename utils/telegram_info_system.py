import aiohttp
import discord
from typing import Dict, Any, Optional
import urllib.parse
import asyncio


class TelegramInfoSystem:
    """Telegram profile information lookup system"""
    
    def __init__(self):
        self.session = None
    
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
        Get Telegram profile information using public data sources
        Returns comprehensive profile information for educational/verification purposes
        """
        try:
            session = await self.get_session()
            
            # Clean username (remove @ if present)
            username = username.lstrip('@').strip()
            
            if not username:
                return {"error": "Please provide a valid Telegram username"}
            
            # Check Telegram public profile (t.me/username)
            profile_info = await self._check_telegram_profile(session, username)
            
            if profile_info:
                return profile_info
            else:
                return {
                    "username": username,
                    "status": "Profile not found or private",
                    "profile_url": f"https://t.me/{username}",
                    "note": "Profile may be private or username may not exist",
                    "suggestions": [
                        "Verify the username is correct",
                        "Check if the profile is public",
                        "Ensure the user has a public Telegram profile"
                    ]
                }
                
        except Exception as e:
            print(f"Error retrieving Telegram profile: {e}")
            return {"error": f"Unable to retrieve profile information: {str(e)}"}
    
    async def _check_telegram_profile(self, session: aiohttp.ClientSession, username: str) -> Optional[Dict]:
        """Check public Telegram profile"""
        try:
            # Telegram public profile URL
            profile_url = f"https://t.me/{username}"
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(profile_url, timeout=timeout) as response:
                if response.status == 200:
                    html_content = await response.text()
                    
                    # Parse profile information from HTML
                    profile_data = self._parse_telegram_profile(html_content, username)
                    
                    if profile_data:
                        profile_data["profile_url"] = profile_url
                        profile_data["status"] = "Public profile found"
                        return profile_data
                elif response.status == 404:
                    return None
                else:
                    print(f"Telegram profile check returned status: {response.status}")
                    return None
                    
        except asyncio.TimeoutError:
            print(f"Timeout checking Telegram profile for {username}")
            return None
        except Exception as e:
            print(f"Error checking Telegram profile: {e}")
            return None
    
    def _parse_telegram_profile(self, html_content: str, username: str) -> Optional[Dict]:
        """Parse Telegram profile information from HTML"""
        try:
            profile_info = {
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