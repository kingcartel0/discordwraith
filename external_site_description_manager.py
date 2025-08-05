
#!/usr/bin/env python3
"""
External Site Description Manager
Automatically updates server descriptions on external Discord listing sites
like discord.me, discords.com, top.gg, etc.
"""

import asyncio
import aiohttp
import logging
import os
import json
from datetime import datetime, timezone
from typing import Dict, List, Optional
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ExternalSiteDescriptionManager:
    """Manages server description updates across external Discord listing sites"""
    
    def __init__(self):
        self.session = None
        self.sites_config = {
            "discord_me": {
                "name": "Discord.me",
                "api_url": "https://discord.me/api/servers/{server_id}",
                "auth_header": "Authorization",
                "auth_token": os.getenv('DISCORD_ME_TOKEN'),
                "description_field": "description",
                "method": "PATCH"
            },
            "discords_com": {
                "name": "Discords.com", 
                "api_url": "https://discords.com/api/servers/{server_id}",
                "auth_header": "Authorization",
                "auth_token": os.getenv('DISCORDS_COM_TOKEN'),
                "description_field": "short_description",
                "method": "PUT"
            },
            "top_gg": {
                "name": "Top.gg",
                "api_url": "https://top.gg/api/servers/{server_id}",
                "auth_header": "Authorization",
                "auth_token": os.getenv('TOP_GG_TOKEN'),
                "description_field": "short_description",
                "method": "POST"
            },
            "disboard": {
                "name": "Disboard",
                "api_url": "https://disboard.org/api/servers/{server_id}",
                "auth_header": "Authorization", 
                "auth_token": os.getenv('DISBOARD_TOKEN'),
                "description_field": "description",
                "method": "PATCH"
            },
            "discord_servers": {
                "name": "Discord-Servers.com",
                "api_url": "https://discord-servers.com/api/server/{server_id}",
                "auth_header": "X-API-Key",
                "auth_token": os.getenv('DISCORD_SERVERS_TOKEN'),
                "description_field": "description", 
                "method": "PUT"
            }
        }
        
        # Server configurations
        self.servers = {
            "872042429472178208": {  # CARTEL guild ID
                "name": "CARTEL",
                "sites": ["discord_me", "discords_com", "top_gg", "disboard", "discord_servers"]
            }
        }
        
        # Current description from your existing rotator
        self.current_description = "Exclusive Community — All new members receive 1 month of Nitro."
        
    async def initialize(self):
        """Initialize the HTTP session"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30)
        )
        logger.info("🌐 External Site Description Manager initialized")
        
    async def close(self):
        """Close the HTTP session"""
        if self.session:
            await self.session.close()
            
    async def get_discord_description(self) -> str:
        """Get current description from Discord server description rotator"""
        try:
            # Read from the description rotator's state or directly query Discord
            import discord
            
            bot_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
            if not bot_token:
                return self.current_description
                
            # Create temporary client to get current description
            intents = discord.Intents.default()
            intents.guilds = True
            
            client = discord.Client(intents=intents)
            
            @client.event
            async def on_ready():
                guild = client.get_guild(872042429472178208)
                if guild and guild.description:
                    self.current_description = guild.description
                    logger.info(f"📝 Retrieved current Discord description: {self.current_description[:50]}...")
                await client.close()
                
            await client.start(bot_token)
            
        except Exception as e:
            logger.error(f"❌ Error getting Discord description: {e}")
            
        return self.current_description
        
    async def update_site_description(self, site_key: str, server_id: str, description: str) -> bool:
        """Update description on a specific external site"""
        try:
            site_config = self.sites_config.get(site_key)
            if not site_config:
                logger.error(f"❌ Unknown site: {site_key}")
                return False
                
            if not site_config['auth_token']:
                logger.warning(f"⚠️ No API token configured for {site_config['name']}")
                return False
                
            # Prepare API request
            url = site_config['api_url'].format(server_id=server_id)
            headers = {
                site_config['auth_header']: f"Bearer {site_config['auth_token']}",
                'Content-Type': 'application/json',
                'User-Agent': 'CARTEL-Bot-Description-Manager/1.0'
            }
            
            # Prepare payload
            payload = {
                site_config['description_field']: description
            }
            
            # Make API request
            method = site_config['method'].upper()
            logger.info(f"🔄 Updating {site_config['name']} description...")
            
            async with self.session.request(method, url, headers=headers, json=payload) as response:
                if response.status in [200, 201, 204]:
                    logger.info(f"✅ Successfully updated {site_config['name']} description")
                    return True
                elif response.status == 401:
                    logger.error(f"❌ Authentication failed for {site_config['name']} - check API token")
                    return False
                elif response.status == 404:
                    logger.error(f"❌ Server not found on {site_config['name']} - may need to add server first")
                    return False
                elif response.status == 429:
                    logger.warning(f"⚠️ Rate limited by {site_config['name']} - will retry later")
                    return False
                else:
                    response_text = await response.text()
                    logger.error(f"❌ Failed to update {site_config['name']}: {response.status} - {response_text}")
                    return False
                    
        except asyncio.TimeoutError:
            logger.error(f"❌ Timeout updating {site_config['name']}")
            return False
        except Exception as e:
            logger.error(f"❌ Error updating {site_config['name']}: {e}")
            return False
            
    async def update_all_sites(self, server_id: str, description: str) -> Dict[str, bool]:
        """Update description on all configured sites for a server"""
        results = {}
        
        server_config = self.servers.get(server_id)
        if not server_config:
            logger.error(f"❌ No configuration found for server {server_id}")
            return results
            
        logger.info(f"🌐 Updating description on {len(server_config['sites'])} external sites...")
        logger.info(f"📝 New description: {description[:100]}...")
        
        # Update all sites concurrently
        tasks = []
        for site_key in server_config['sites']:
            task = self.update_site_description(site_key, server_id, description)
            tasks.append((site_key, task))
            
        # Wait for all updates to complete
        for site_key, task in tasks:
            try:
                result = await task
                results[site_key] = result
                
                # Add small delay between requests to be respectful
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"❌ Failed to update {site_key}: {e}")
                results[site_key] = False
                
        # Log summary
        successful = sum(1 for success in results.values() if success)
        total = len(results)
        logger.info(f"📊 Updated {successful}/{total} external sites successfully")
        
        return results
        
    async def sync_with_discord_rotator(self):
        """Sync description with Discord server description rotator"""
        try:
            # Get current Discord description
            current_description = await self.get_discord_description()
            
            # Update all external sites
            for server_id in self.servers.keys():
                results = await self.update_all_sites(server_id, current_description)
                
                # Log results
                for site_key, success in results.items():
                    site_name = self.sites_config[site_key]['name']
                    status = "✅ Success" if success else "❌ Failed"
                    logger.info(f"  {site_name}: {status}")
                    
        except Exception as e:
            logger.error(f"❌ Error syncing with Discord rotator: {e}")
            
    async def start_continuous_sync(self, interval_minutes: int = 30):
        """Start continuous synchronization with Discord description rotator"""
        logger.info(f"🔄 Starting continuous sync every {interval_minutes} minutes")
        
        while True:
            try:
                await self.sync_with_discord_rotator()
                
                # Wait for next sync
                await asyncio.sleep(interval_minutes * 60)
                
            except KeyboardInterrupt:
                logger.info("🛑 Continuous sync stopped by user")
                break
            except Exception as e:
                logger.error(f"❌ Error in continuous sync: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes before retrying
                
    def add_site(self, site_key: str, name: str, api_url: str, auth_header: str, 
                 description_field: str, method: str = "PATCH"):
        """Add a new external site configuration"""
        self.sites_config[site_key] = {
            "name": name,
            "api_url": api_url,
            "auth_header": auth_header,
            "auth_token": os.getenv(f'{site_key.upper()}_TOKEN'),
            "description_field": description_field,
            "method": method
        }
        logger.info(f"➕ Added site configuration: {name}")
        
    def add_server(self, server_id: str, name: str, sites: List[str]):
        """Add a new server configuration"""
        self.servers[server_id] = {
            "name": name,
            "sites": sites
        }
        logger.info(f"➕ Added server configuration: {name}")

async def main():
    """Main function to run the External Site Description Manager"""
    manager = ExternalSiteDescriptionManager()
    
    try:
        await manager.initialize()
        
        logger.info("🚀 Starting External Site Description Manager")
        logger.info("🌐 Configured for the following sites:")
        
        for site_key, config in manager.sites_config.items():
            token_status = "✅ Configured" if config['auth_token'] else "❌ Missing Token"
            logger.info(f"  {config['name']}: {token_status}")
            
        logger.info("\n📋 To configure API tokens, set these environment variables:")
        for site_key in manager.sites_config.keys():
            token_var = f"{site_key.upper()}_TOKEN"
            logger.info(f"  {token_var}")
            
        # Start continuous synchronization
        await manager.start_continuous_sync(interval_minutes=30)
        
    except KeyboardInterrupt:
        logger.info("🛑 External Site Description Manager stopped by user")
    except Exception as e:
        logger.error(f"❌ Error in External Site Description Manager: {e}")
    finally:
        await manager.close()

if __name__ == "__main__":
    asyncio.run(main())
