
#!/usr/bin/env python3
"""
External Sites Configuration
Configuration and setup for external Discord listing sites
"""

import os
from typing import Dict, List

class ExternalSitesConfig:
    """Configuration manager for external Discord listing sites"""
    
    # API token environment variable names
    REQUIRED_TOKENS = {
        'DISCORD_ME_TOKEN': 'Discord.me API token',
        'DISCORDS_COM_TOKEN': 'Discords.com API token', 
        'TOP_GG_TOKEN': 'Top.gg API token',
        'DISBOARD_TOKEN': 'Disboard API token',
        'DISCORD_SERVERS_TOKEN': 'Discord-Servers.com API token'
    }
    
    # Site-specific API documentation
    SITE_DOCS = {
        'discord_me': {
            'name': 'Discord.me',
            'setup_url': 'https://discord.me/servers',
            'api_docs': 'https://discord.me/api/docs',
            'instructions': [
                '1. Go to https://discord.me/servers',
                '2. Add your Discord server to the listing',
                '3. Go to your server settings',
                '4. Generate an API token',
                '5. Set DISCORD_ME_TOKEN environment variable'
            ]
        },
        'discords_com': {
            'name': 'Discords.com',
            'setup_url': 'https://discords.com/servers',
            'api_docs': 'https://discords.com/api',
            'instructions': [
                '1. Go to https://discords.com/servers',
                '2. Submit your Discord server',
                '3. Access your server dashboard',
                '4. Generate API credentials',
                '5. Set DISCORDS_COM_TOKEN environment variable'
            ]
        },
        'top_gg': {
            'name': 'Top.gg',
            'setup_url': 'https://top.gg/servers',
            'api_docs': 'https://docs.top.gg/resources/servers',
            'instructions': [
                '1. Go to https://top.gg/servers',
                '2. Add your Discord server',
                '3. Go to your server settings',
                '4. Generate an API token',
                '5. Set TOP_GG_TOKEN environment variable'
            ]
        },
        'disboard': {
            'name': 'Disboard',
            'setup_url': 'https://disboard.org/servers',
            'api_docs': 'https://disboard.org/api',
            'instructions': [
                '1. Go to https://disboard.org/servers',
                '2. Add your Discord server using !d bump command',
                '3. Access server management',
                '4. Generate API token',
                '5. Set DISBOARD_TOKEN environment variable'
            ]
        },
        'discord_servers': {
            'name': 'Discord-Servers.com',
            'setup_url': 'https://discord-servers.com/servers',
            'api_docs': 'https://discord-servers.com/api',
            'instructions': [
                '1. Go to https://discord-servers.com/servers',
                '2. Submit your Discord server',
                '3. Verify server ownership',
                '4. Generate API key',
                '5. Set DISCORD_SERVERS_TOKEN environment variable'
            ]
        }
    }
    
    @staticmethod
    def check_configuration() -> Dict[str, bool]:
        """Check which API tokens are configured"""
        results = {}
        for token_var, description in ExternalSitesConfig.REQUIRED_TOKENS.items():
            token = os.getenv(token_var)
            results[token_var] = bool(token and token.strip())
        return results
    
    @staticmethod
    def print_setup_instructions():
        """Print setup instructions for all sites"""
        print("🌐 External Discord Listing Sites Setup Instructions")
        print("=" * 60)
        
        configured = ExternalSitesConfig.check_configuration()
        
        for site_key, site_info in ExternalSitesConfig.SITE_DOCS.items():
            token_var = f"{site_key.upper()}_TOKEN"
            is_configured = configured.get(token_var, False)
            status = "✅ Configured" if is_configured else "❌ Not Configured"
            
            print(f"\n📋 {site_info['name']} {status}")
            print(f"Setup URL: {site_info['setup_url']}")
            print(f"API Docs: {site_info['api_docs']}")
            print("Instructions:")
            for instruction in site_info['instructions']:
                print(f"  {instruction}")
                
        print(f"\n🔧 Configuration Status:")
        for token_var, is_configured in configured.items():
            status = "✅" if is_configured else "❌"
            print(f"  {status} {token_var}")
            
        if not all(configured.values()):
            print(f"\n⚠️  To set environment variables in Replit:")
            print(f"  1. Go to the Secrets tab (🔒) in the left sidebar")
            print(f"  2. Add each missing token as a secret")
            print(f"  3. Restart the external site description manager")

if __name__ == "__main__":
    ExternalSitesConfig.print_setup_instructions()
