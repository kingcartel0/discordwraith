
import asyncio
import aiohttp
import logging
from datetime import datetime, timezone
import os
from typing import Dict, List, Optional
import json

logger = logging.getLogger(__name__)

class ExternalSiteDescriptionManager:
    """Manages server descriptions across Discord listing sites using OAuth2"""
    
    def __init__(self):
        self.discord_token = os.getenv('DISCORD_BOT_TOKEN')
        self.guild_id = 872042429472178208  # CARTEL guild
        
        # OAuth2 credentials for different sites
        self.oauth_configs = {
            'top_gg': {
                'client_id': os.getenv('TOP_GG_CLIENT_ID'),
                'client_secret': os.getenv('TOP_GG_CLIENT_SECRET'),
                'redirect_uri': 'https://starcitizen-draw08467.replit.app/auth/topgg/callback',
                'auth_url': 'https://top.gg/api/oauth2/authorize',
                'token_url': 'https://top.gg/api/oauth2/token',
                'update_url': 'https://top.gg/api/bots/{bot_id}',
                'scopes': ['bot']
            },
            'discord_bots_gg': {
                'client_id': os.getenv('DBL_CLIENT_ID'),
                'client_secret': os.getenv('DBL_CLIENT_SECRET'),
                'redirect_uri': 'https://starcitizen-draw08467.replit.app/auth/dbl/callback',
                'auth_url': 'https://discord.bots.gg/api/oauth2/authorize',
                'token_url': 'https://discord.bots.gg/api/oauth2/token',
                'update_url': 'https://discord.bots.gg/api/v1/bots/{bot_id}',
                'scopes': ['bot']
            }
        }
        
        # Web scraping targets (sites without APIs)
        self.scraping_targets = {
            'discord_me': {
                'login_url': 'https://discord.me/login',
                'server_url': 'https://discord.me/servers/edit/{server_id}',
                'description_field': 'description'
            },
            'discords_com': {
                'login_url': 'https://discords.com/login',
                'server_url': 'https://discords.com/servers/{server_id}/edit',
                'description_field': 'server_description'
            },
            'disboard_org': {
                'login_url': 'https://disboard.org/login',
                'server_url': 'https://disboard.org/server/{server_id}/edit',
                'description_field': 'description'
            }
        }
    
    async def get_current_discord_description(self) -> str:
        """Get current Discord server description"""
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    'Authorization': f'Bot {self.discord_token}',
                    'Content-Type': 'application/json'
                }
                
                async with session.get(
                    f'https://discord.com/api/v10/guilds/{self.guild_id}',
                    headers=headers
                ) as response:
                    if response.status == 200:
                        guild_data = await response.json()
                        return guild_data.get('description', '')
                    else:
                        logger.error(f"Failed to get Discord description: {response.status}")
                        return ""
        except Exception as e:
            logger.error(f"Error getting Discord description: {e}")
            return ""
    
    async def sync_with_external_sites(self, new_description: str):
        """Sync description with external sites using various authentication methods"""
        logger.info(f"🔄 Syncing description to external sites: {new_description[:50]}...")
        
        # Try OAuth2 sites first
        oauth_results = await self._sync_oauth_sites(new_description)
        
        # Try web scraping for sites without APIs
        scraping_results = await self._sync_scraping_sites(new_description)
        
        # Log results
        total_success = sum(oauth_results.values()) + sum(scraping_results.values())
        total_sites = len(oauth_results) + len(scraping_results)
        
        logger.info(f"✅ Successfully synced to {total_success}/{total_sites} external sites")
        
        return {
            'oauth_results': oauth_results,
            'scraping_results': scraping_results,
            'total_success': total_success,
            'total_sites': total_sites
        }
    
    async def _sync_oauth_sites(self, description: str) -> Dict[str, bool]:
        """Sync with sites that support OAuth2"""
        results = {}
        
        for site_name, config in self.oauth_configs.items():
            try:
                # Check if we have stored access token
                access_token = await self._get_stored_token(site_name)
                
                if not access_token:
                    logger.warning(f"No access token for {site_name}, skipping")
                    results[site_name] = False
                    continue
                
                # Update bot description
                success = await self._update_via_oauth(site_name, config, access_token, description)
                results[site_name] = success
                
            except Exception as e:
                logger.error(f"Error syncing with {site_name}: {e}")
                results[site_name] = False
        
        return results
    
    async def _sync_scraping_sites(self, description: str) -> Dict[str, bool]:
        """Sync with sites using web scraping (Discord OAuth2 login)"""
        results = {}
        
        for site_name, config in self.scraping_targets.items():
            try:
                success = await self._update_via_scraping(site_name, config, description)
                results[site_name] = success
                
            except Exception as e:
                logger.error(f"Error scraping {site_name}: {e}")
                results[site_name] = False
        
        return results
    
    async def _get_stored_token(self, site_name: str) -> Optional[str]:
        """Get stored OAuth2 access token for a site"""
        try:
            token_file = f"oauth_tokens/{site_name}_token.json"
            if os.path.exists(token_file):
                with open(token_file, 'r') as f:
                    token_data = json.load(f)
                    
                # Check if token is expired
                if token_data.get('expires_at', 0) > datetime.now().timestamp():
                    return token_data.get('access_token')
                else:
                    logger.info(f"Token for {site_name} expired, need to refresh")
                    return await self._refresh_token(site_name, token_data)
            
            return None
        except Exception as e:
            logger.error(f"Error getting stored token for {site_name}: {e}")
            return None
    
    async def _refresh_token(self, site_name: str, token_data: dict) -> Optional[str]:
        """Refresh OAuth2 token"""
        try:
            config = self.oauth_configs.get(site_name)
            if not config or not token_data.get('refresh_token'):
                return None
            
            async with aiohttp.ClientSession() as session:
                data = {
                    'grant_type': 'refresh_token',
                    'refresh_token': token_data['refresh_token'],
                    'client_id': config['client_id'],
                    'client_secret': config['client_secret']
                }
                
                async with session.post(config['token_url'], data=data) as response:
                    if response.status == 200:
                        new_token_data = await response.json()
                        
                        # Save new token
                        await self._save_token(site_name, new_token_data)
                        return new_token_data.get('access_token')
                    
            return None
        except Exception as e:
            logger.error(f"Error refreshing token for {site_name}: {e}")
            return None
    
    async def _update_via_oauth(self, site_name: str, config: dict, access_token: str, description: str) -> bool:
        """Update bot description via OAuth2 API"""
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    'Authorization': f'Bearer {access_token}',
                    'Content-Type': 'application/json'
                }
                
                # Get bot ID from Discord
                bot_id = await self._get_bot_id()
                if not bot_id:
                    return False
                
                # Update data
                update_data = {
                    'short_description': description[:200],  # Most sites have limits
                    'long_description': description
                }
                
                url = config['update_url'].format(bot_id=bot_id)
                
                async with session.patch(url, headers=headers, json=update_data) as response:
                    if response.status in [200, 204]:
                        logger.info(f"✅ Updated {site_name} description successfully")
                        return True
                    else:
                        logger.error(f"Failed to update {site_name}: {response.status}")
                        return False
                        
        except Exception as e:
            logger.error(f"Error updating {site_name} via OAuth: {e}")
            return False
    
    async def _update_via_scraping(self, site_name: str, config: dict, description: str) -> bool:
        """Update description via web scraping with Discord OAuth2 login"""
        try:
            async with aiohttp.ClientSession() as session:
                # Step 1: Login with Discord OAuth2
                login_success = await self._discord_oauth_login(session, site_name, config)
                if not login_success:
                    return False
                
                # Step 2: Navigate to server edit page
                server_id = str(self.guild_id)
                edit_url = config['server_url'].format(server_id=server_id)
                
                # Step 3: Update description field
                update_data = {
                    config['description_field']: description
                }
                
                async with session.post(edit_url, data=update_data) as response:
                    if response.status in [200, 302]:  # 302 for redirect after successful update
                        logger.info(f"✅ Updated {site_name} description via scraping")
                        return True
                    else:
                        logger.error(f"Failed to update {site_name} via scraping: {response.status}")
                        return False
                        
        except Exception as e:
            logger.error(f"Error updating {site_name} via scraping: {e}")
            return False
    
    async def _discord_oauth_login(self, session: aiohttp.ClientSession, site_name: str, config: dict) -> bool:
        """Login to external site using Discord OAuth2"""
        try:
            # This would need to be implemented for each specific site
            # Most sites have a "Login with Discord" button that redirects to Discord OAuth
            
            # For now, return False as this requires site-specific implementation
            logger.warning(f"Discord OAuth2 login not implemented for {site_name}")
            return False
            
        except Exception as e:
            logger.error(f"Error with Discord OAuth login for {site_name}: {e}")
            return False
    
    async def _get_bot_id(self) -> Optional[str]:
        """Get the bot's Discord ID"""
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    'Authorization': f'Bot {self.discord_token}',
                    'Content-Type': 'application/json'
                }
                
                async with session.get('https://discord.com/api/v10/users/@me', headers=headers) as response:
                    if response.status == 200:
                        bot_data = await response.json()
                        return bot_data.get('id')
                        
            return None
        except Exception as e:
            logger.error(f"Error getting bot ID: {e}")
            return None
    
    async def _save_token(self, site_name: str, token_data: dict):
        """Save OAuth2 token to file"""
        try:
            os.makedirs('oauth_tokens', exist_ok=True)
            token_file = f"oauth_tokens/{site_name}_token.json"
            
            # Add expiration timestamp
            if 'expires_in' in token_data:
                token_data['expires_at'] = datetime.now().timestamp() + token_data['expires_in']
            
            with open(token_file, 'w') as f:
                json.dump(token_data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error saving token for {site_name}: {e}")
    
    def generate_oauth_urls(self) -> Dict[str, str]:
        """Generate OAuth2 authorization URLs for manual setup"""
        urls = {}
        
        for site_name, config in self.oauth_configs.items():
            if config.get('client_id'):
                params = {
                    'client_id': config['client_id'],
                    'redirect_uri': config['redirect_uri'],
                    'response_type': 'code',
                    'scope': ' '.join(config['scopes'])
                }
                
                param_string = '&'.join([f"{k}={v}" for k, v in params.items()])
                urls[site_name] = f"{config['auth_url']}?{param_string}"
        
        return urls

# Usage example
async def main():
    manager = ExternalSiteDescriptionManager()
    
    # Get current Discord description
    current_description = await manager.get_current_discord_description()
    print(f"Current Discord description: {current_description}")
    
    # Sync with external sites
    if current_description:
        results = await manager.sync_with_external_sites(current_description)
        print(f"Sync results: {results}")
    
    # Generate OAuth URLs for setup
    oauth_urls = manager.generate_oauth_urls()
    print("\nOAuth2 Setup URLs:")
    for site, url in oauth_urls.items():
        print(f"{site}: {url}")

if __name__ == "__main__":
    asyncio.run(main())
