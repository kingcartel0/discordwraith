"""
Game Artwork Service
Fetches game artwork from multiple sources: SteamGridDB, Steam Web API, and Steam CDN
"""

import aiohttp
import asyncio
import logging
import os
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

class GameArtworkService:
    def __init__(self):
        self.steam_api_key = os.getenv('STEAM_API_KEY')
        self.steamgriddb_api_key = os.getenv('STEAMGRIDDB_API_KEY')
        self.session = None
        
        # Steam App IDs for common games in giveaways
        self.game_app_ids = {
            'battlefield 6': 2807960,  # Updated to correct BF6 App ID
            'battlefield 2042': 1517290,  # Legacy reference
            'the crew motorfest': 2698940,  # Updated to correct TCM App ID
            'crew motorfest': 2698940,
            'discord nitro': None,  # Not a Steam game
        }
    
    async def get_session(self):
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    async def close(self):
        """Close the aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()
    
    async def get_game_artwork(self, game_name: str, app_id: Optional[int] = None) -> Dict[str, Optional[str]]:
        """
        Get game artwork from multiple sources with fallback chain:
        1. SteamGridDB (best quality, community artwork)
        2. Steam Web API (official data)
        3. Steam CDN (direct image URLs)
        
        Returns dict with image URLs for different types
        """
        game_name_lower = game_name.lower()
        
        # Get Steam App ID if not provided
        if app_id is None:
            app_id = self.game_app_ids.get(game_name_lower)
        
        artwork = {
            'header': None,
            'capsule': None,
            'hero': None,
            'icon': None,
            'logo': None
        }
        
        # Try SteamGridDB first (best quality)
        if self.steamgriddb_api_key:
            steamgrid_artwork = await self._get_steamgriddb_artwork(game_name, app_id)
            artwork.update({k: v for k, v in steamgrid_artwork.items() if v})
        
        # Try Steam Web API for missing images
        if app_id and self.steam_api_key:
            steam_api_artwork = await self._get_steam_api_artwork(app_id)
            for key, value in steam_api_artwork.items():
                if artwork[key] is None and value:
                    artwork[key] = value
        
        # Fallback to Steam CDN for missing images
        if app_id:
            steam_cdn_artwork = await self._get_steam_cdn_artwork(app_id)
            for key, value in steam_cdn_artwork.items():
                if artwork[key] is None and value:
                    artwork[key] = value
        
        # Special handling for non-Steam games
        if game_name_lower in ['discord nitro', 'nitro']:
            artwork.update(await self._get_discord_nitro_artwork())
        elif game_name_lower in ['discord nameplate', 'nameplate', 'discord nameplates']:
            artwork.update(await self.get_discord_nameplate_artwork())
        
        # Add fallback images if no artwork found
        if not any(artwork.values()):
            fallback_artwork = await self._get_fallback_artwork(game_name)
            artwork.update(fallback_artwork)
        
        return artwork

    async def _get_fallback_artwork(self, game_name: str) -> Dict[str, Optional[str]]:
        """Get fallback artwork when no other sources work"""
        game_name_lower = game_name.lower()
        
        # Battlefield 6 authentic Steam CDN images
        if 'battlefield 6' in game_name_lower or 'battlefield6' in game_name_lower:
            return {
                'header': 'https://cdn.cloudflare.steamstatic.com/steam/apps/2807960/header.jpg',
                'capsule': 'https://cdn.cloudflare.steamstatic.com/steam/apps/2807960/capsule_616x353.jpg',
                'hero': 'https://cdn.cloudflare.steamstatic.com/steam/apps/2807960/hero_capsule.jpg',
                'icon': 'https://cdn.cloudflare.steamstatic.com/steam/apps/2807960/icon.jpg'
            }
        # Battlefield 2042 fallback (legacy)
        elif 'battlefield' in game_name_lower:
            return {
                'header': 'https://cdn.akamai.steamstatic.com/steam/apps/1517290/header.jpg',
                'capsule': 'https://cdn.akamai.steamstatic.com/steam/apps/1517290/capsule_616x353.jpg',
                'hero': 'https://cdn.akamai.steamstatic.com/steam/apps/1517290/hero_capsule.jpg',
                'icon': 'https://cdn.akamai.steamstatic.com/steam/apps/1517290/icon.jpg'
            }
        
        # The Crew Motorfest authentic SteamGridDB hero images
        elif 'crew' in game_name_lower and 'motorfest' in game_name_lower:
            return {
                'header': 'https://cdn2.steamgriddb.com/hero/700159ef5999cee2f8d6e5f1f102a7fa.jpg',
                'capsule': 'https://cdn.cloudflare.steamstatic.com/steam/apps/2698940/capsule_616x353.jpg',
                'hero': 'https://cdn2.steamgriddb.com/hero/ac89ea93bfec090d618216258e387752.jpg',
                'icon': 'https://cdn2.steamgriddb.com/icon/0a7c563b1e75f1d3555ac12218da520e.png'
            }
        
        # Discord Nitro fallback
        elif 'nitro' in game_name_lower:
            return await self._get_discord_nitro_artwork()
        
        # Discord nameplate fallback
        elif 'nameplate' in game_name_lower:
            return await self.get_discord_nameplate_artwork()
        
        return {}
    
    async def _get_steamgriddb_artwork(self, game_name: str, app_id: Optional[int] = None) -> Dict[str, Optional[str]]:
        """Fetch artwork from SteamGridDB API"""
        artwork = {}
        
        try:
            session = await self.get_session()
            headers = {'Authorization': f'Bearer {self.steamgriddb_api_key}'}
            
            # Search for game first
            search_url = f"https://www.steamgriddb.com/api/v2/search/autocomplete/{game_name}"
            async with session.get(search_url, headers=headers) as response:
                if response.status == 200:
                    search_data = await response.json()
                    if search_data.get('success') and search_data.get('data'):
                        game_id = search_data['data'][0]['id']
                        
                        # Get different types of artwork
                        artwork_types = {
                            'grids': 'header',  # Header images
                            'heroes': 'hero',   # Hero images
                            'logos': 'logo',    # Logo images
                            'icons': 'icon'     # Icon images
                        }
                        
                        for sgdb_type, our_type in artwork_types.items():
                            artwork_url = f"https://www.steamgriddb.com/api/v2/{sgdb_type}/game/{game_id}"
                            async with session.get(artwork_url, headers=headers) as art_response:
                                if art_response.status == 200:
                                    art_data = await art_response.json()
                                    if art_data.get('success') and art_data.get('data'):
                                        # Get the first (most popular) image
                                        artwork[our_type] = art_data['data'][0]['url']
                        
                        logger.info(f"✅ SteamGridDB: Found artwork for {game_name}")
                        
        except Exception as e:
            logger.warning(f"❌ SteamGridDB error for {game_name}: {e}")
        
        return artwork
    
    async def _get_steam_api_artwork(self, app_id: int) -> Dict[str, Optional[str]]:
        """Fetch artwork from Steam Web API"""
        artwork = {}
        
        try:
            session = await self.get_session()
            url = f"http://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/?key={self.steam_api_key}&steamids=0"
            
            # Use Store API instead (more reliable for game data)
            store_url = f"https://store.steampowered.com/api/appdetails?appids={app_id}&filters=basic"
            
            async with session.get(store_url) as response:
                if response.status == 200:
                    data = await response.json()
                    app_data = data.get(str(app_id), {}).get('data', {})
                    
                    if app_data:
                        artwork['header'] = app_data.get('header_image')
                        artwork['capsule'] = app_data.get('capsule_image')
                        
                        logger.info(f"✅ Steam API: Found artwork for app {app_id}")
                        
        except Exception as e:
            logger.warning(f"❌ Steam API error for app {app_id}: {e}")
        
        return artwork
    
    async def _get_steam_cdn_artwork(self, app_id: int) -> Dict[str, Optional[str]]:
        """Fetch artwork from Steam CDN (direct URLs)"""
        base_url = "https://cdn.cloudflare.steamstatic.com/steam/apps"
        
        # Test if images exist
        artwork = {}
        session = await self.get_session()
        
        cdn_images = {
            'header': f"{base_url}/{app_id}/header.jpg",
            'capsule': f"{base_url}/{app_id}/capsule_616x353.jpg",
            'hero': f"{base_url}/{app_id}/hero_capsule.jpg",
            'icon': f"{base_url}/{app_id}/icon.jpg"
        }
        
        # Test each URL to see if image exists
        for img_type, url in cdn_images.items():
            try:
                async with session.head(url) as response:
                    if response.status == 200:
                        artwork[img_type] = url
            except:
                pass
        
        if artwork:
            logger.info(f"✅ Steam CDN: Found artwork for app {app_id}")
        
        return artwork
    
    async def _get_discord_nitro_artwork(self) -> Dict[str, Optional[str]]:
        """Get Discord Nitro artwork from authentic sources"""
        return {
            'header': 'https://images.seeklogo.com/logo-png/48/1/discord-nitro-logo-png_seeklogo-480637.png',
            'icon': 'https://images.seeklogo.com/logo-png/48/1/discord-nitro-logo-png_seeklogo-480637.png',
            'logo': 'https://images.seeklogo.com/logo-png/48/1/discord-nitro-logo-png_seeklogo-480637.png',
            'capsule': 'https://images.seeklogo.com/logo-png/48/1/discord-nitro-logo-png_seeklogo-480637.png'
        }
    
    async def get_battlefield_6_artwork(self) -> Dict[str, str]:
        """Get specific Battlefield 6 artwork"""
        return await self.get_game_artwork('Battlefield 6', 2807960)
    
    async def get_crew_motorfest_artwork(self) -> Dict[str, str]:
        """Get specific The Crew Motorfest artwork"""
        return await self.get_game_artwork('The Crew Motorfest', 2698940)
    
    async def search_game_by_name(self, game_name: str) -> Optional[int]:
        """Search for Steam App ID by game name"""
        try:
            session = await self.get_session()
            
            # Use Steam API to search for games
            search_url = f"https://api.steampowered.com/ISteamApps/GetAppList/v2/"
            async with session.get(search_url) as response:
                if response.status == 200:
                    data = await response.json()
                    apps = data.get('applist', {}).get('apps', [])
                    
                    # Simple name matching
                    game_name_lower = game_name.lower()
                    for app in apps:
                        if game_name_lower in app['name'].lower():
                            return app['appid']
                            
        except Exception as e:
            logger.warning(f"❌ Game search error for {game_name}: {e}")
        
        return None

    async def get_discord_nameplate_artwork(self) -> Dict[str, Optional[str]]:
        """Get Discord nameplate artwork from official brand assets"""
        return {
            'header': 'https://cdn.prod.website-files.com/6257adef93867e50d84d30e2/66e3d718355f9c89eb0fd350_Logo.svg',
            'icon': 'https://cdn.prod.website-files.com/6257adef93867e50d84d30e2/66e3d7f4ef6498ac018f2c55_Symbol.svg',
            'logo': 'https://cdn.prod.website-files.com/6257adef93867e50d84d30e2/66e3d718355f9c89eb0fd350_Logo.svg',
            'capsule': 'https://cdn.prod.website-files.com/6257adef93867e50d84d30e2/66e3d718355f9c89eb0fd350_Logo.svg'
        }

# Global instance
game_artwork_service = GameArtworkService()