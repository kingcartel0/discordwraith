
class ExternalSitesConfig:
    """Configuration manager for external Discord listing sites using OAuth2"""
    
    # OAuth2 client credentials (to be set in environment variables)
    OAUTH_CREDENTIALS = {
        'TOP_GG_CLIENT_ID': 'Top.gg OAuth2 Client ID',
        'TOP_GG_CLIENT_SECRET': 'Top.gg OAuth2 Client Secret',
        'DBL_CLIENT_ID': 'DiscordBots.gg OAuth2 Client ID', 
        'DBL_CLIENT_SECRET': 'DiscordBots.gg OAuth2 Client Secret',
        'DISCORDBOTLIST_CLIENT_ID': 'DiscordBotList OAuth2 Client ID',
        'DISCORDBOTLIST_CLIENT_SECRET': 'DiscordBotList OAuth2 Client Secret'
    }
    
    # Site-specific OAuth2 and scraping information
    SITE_INFO = {
        'top_gg': {
            'name': 'Top.gg',
            'setup_url': 'https://top.gg/bot/923243165090197582',
            'auth_method': 'oauth2',
            'oauth_docs': 'https://docs.top.gg/api/oauth/',
            'instructions': [
                '1. Go to https://top.gg/bot/923243165090197582',
                '2. Click "Edit Bot" (requires bot ownership)',
                '3. Go to "API" section',
                '4. Create OAuth2 application',
                '5. Set redirect URI to: https://starcitizen-draw08467.replit.app/auth/topgg/callback',
                '6. Copy Client ID and Client Secret',
                '7. Set TOP_GG_CLIENT_ID and TOP_GG_CLIENT_SECRET environment variables'
            ]
        },
        'discord_bots_gg': {
            'name': 'Discord Bots',
            'setup_url': 'https://discord.bots.gg/bots/923243165090197582',
            'auth_method': 'oauth2',
            'oauth_docs': 'https://discord.bots.gg/docs/api',
            'instructions': [
                '1. Go to https://discord.bots.gg/bots/923243165090197582',
                '2. Click "Edit Bot" (requires bot ownership)',
                '3. Go to API settings',
                '4. Create OAuth2 application',
                '5. Set redirect URI to: https://starcitizen-draw08467.replit.app/auth/dbl/callback',
                '6. Copy Client ID and Client Secret',
                '7. Set DBL_CLIENT_ID and DBL_CLIENT_SECRET environment variables'
            ]
        },
        'discord_me': {
            'name': 'Discord.me',
            'setup_url': 'https://discord.me/servers',
            'auth_method': 'discord_oauth_scraping',
            'instructions': [
                '1. Go to https://discord.me/servers',
                '2. Click "Login with Discord"',
                '3. Add your Discord server to the listing',
                '4. The bot will automatically sync descriptions using Discord OAuth2',
                '5. No additional setup required - uses Discord login'
            ]
        },
        'discords_com': {
            'name': 'Discords.com',
            'setup_url': 'https://discords.com/servers',
            'auth_method': 'discord_oauth_scraping',
            'instructions': [
                '1. Go to https://discords.com/servers',
                '2. Click "Login with Discord"', 
                '3. Submit your Discord server',
                '4. The bot will automatically sync descriptions using Discord OAuth2',
                '5. No additional setup required - uses Discord login'
            ]
        },
        'disboard_org': {
            'name': 'DISBOARD',
            'setup_url': 'https://disboard.org/',
            'auth_method': 'discord_oauth_scraping',
            'instructions': [
                '1. Go to https://disboard.org/',
                '2. Click "Login with Discord"',
                '3. Add your server to DISBOARD',
                '4. The bot will automatically sync descriptions using Discord OAuth2',
                '5. No additional setup required - uses Discord login'
            ]
        },
        'discordservers_com': {
            'name': 'DiscordServers.com',
            'setup_url': 'https://discordservers.com/',
            'auth_method': 'discord_oauth_scraping',
            'instructions': [
                '1. Go to https://discordservers.com/',
                '2. Click "Login with Discord"',
                '3. Add your server to the listing',
                '4. The bot will automatically sync descriptions using Discord OAuth2',
                '5. No additional setup required - uses Discord login'
            ]
        }
    }
    
    @classmethod
    def get_oauth_sites(cls):
        """Get sites that support OAuth2 API"""
        return {k: v for k, v in cls.SITE_INFO.items() if v['auth_method'] == 'oauth2'}
    
    @classmethod
    def get_scraping_sites(cls):
        """Get sites that require web scraping with Discord OAuth2"""
        return {k: v for k, v in cls.SITE_INFO.items() if v['auth_method'] == 'discord_oauth_scraping'}
    
    @classmethod
    def get_setup_instructions(cls):
        """Get setup instructions for all sites"""
        instructions = {}
        for site_id, site_info in cls.SITE_INFO.items():
            instructions[site_id] = {
                'name': site_info['name'],
                'method': site_info['auth_method'],
                'instructions': site_info['instructions']
            }
        return instructions
    
    @classmethod
    def check_oauth_credentials(cls):
        """Check which OAuth2 credentials are configured"""
        import os
        configured = {}
        
        for cred_name, description in cls.OAUTH_CREDENTIALS.items():
            configured[cred_name] = {
                'configured': bool(os.getenv(cred_name)),
                'description': description
            }
        
        return configured
    
    @classmethod
    def get_missing_credentials(cls):
        """Get list of missing OAuth2 credentials"""
        import os
        missing = []
        
        for cred_name in cls.OAUTH_CREDENTIALS.keys():
            if not os.getenv(cred_name):
                missing.append(cred_name)
        
        return missing

# Usage example
if __name__ == "__main__":
    config = ExternalSitesConfig()
    
    print("=== OAUTH2 SITES ===")
    oauth_sites = config.get_oauth_sites()
    for site_id, site_info in oauth_sites.items():
        print(f"\n{site_info['name']}:")
        for instruction in site_info['instructions']:
            print(f"  {instruction}")
    
    print("\n=== DISCORD OAUTH2 SCRAPING SITES ===")
    scraping_sites = config.get_scraping_sites()
    for site_id, site_info in scraping_sites.items():
        print(f"\n{site_info['name']}:")
        for instruction in site_info['instructions']:
            print(f"  {instruction}")
    
    print("\n=== CREDENTIAL STATUS ===")
    credentials = config.check_oauth_credentials()
    for cred_name, status in credentials.items():
        status_icon = "✅" if status['configured'] else "❌"
        print(f"{status_icon} {cred_name}: {status['description']}")
    
    missing = config.get_missing_credentials()
    if missing:
        print(f"\n❌ Missing credentials: {', '.join(missing)}")
    else:
        print("\n✅ All OAuth2 credentials configured!")
