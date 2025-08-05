
#!/usr/bin/env python3
"""
Test Discord.me description update specifically
"""

import asyncio
import aiohttp
import logging
from datetime import datetime
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DiscordMeUpdater:
    def __init__(self):
        self.guild_id = 872042429472178208  # CARTEL guild
        self.discord_token = os.getenv('DISCORD_BOT_TOKEN')
        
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
                        description = guild_data.get('description', '')
                        logger.info(f"✅ Current Discord description: {description}")
                        return description
                    else:
                        logger.error(f"❌ Failed to get Discord description: {response.status}")
                        return ""
        except Exception as e:
            logger.error(f"❌ Error getting Discord description: {e}")
            return ""
    
    async def update_discord_me(self, description: str) -> bool:
        """Attempt to update Discord.me description via web scraping"""
        try:
            async with aiohttp.ClientSession() as session:
                # Step 1: Try to access Discord.me servers page
                logger.info("🔍 Accessing Discord.me servers page...")
                
                async with session.get('https://discord.me/servers') as response:
                    if response.status == 200:
                        page_content = await response.text()
                        logger.info("✅ Successfully accessed Discord.me")
                        
                        # Check if we can find login/authentication elements
                        if 'Login with Discord' in page_content or 'discord.com/api/oauth2/authorize' in page_content:
                            logger.info("🔐 Found Discord OAuth2 login option")
                            
                            # For Discord.me, we would need to:
                            # 1. Initiate Discord OAuth2 flow
                            # 2. Get authorization code
                            # 3. Exchange for access token
                            # 4. Use token to authenticate with Discord.me
                            # 5. Find server edit page
                            # 6. Update description
                            
                            # This requires a full OAuth2 flow implementation
                            logger.warning("⚠️ Full OAuth2 implementation needed for Discord.me")
                            logger.info("📝 Manual steps required:")
                            logger.info("   1. Go to https://discord.me/servers")
                            logger.info("   2. Click 'Login with Discord'")
                            logger.info("   3. Find your server listing")
                            logger.info("   4. Edit server description manually")
                            logger.info(f"   5. New description: {description}")
                            
                            return False
                        else:
                            logger.error("❌ No Discord OAuth2 login found on Discord.me")
                            return False
                    else:
                        logger.error(f"❌ Failed to access Discord.me: {response.status}")
                        return False
                        
        except Exception as e:
            logger.error(f"❌ Error updating Discord.me: {e}")
            return False
    
    async def simulate_discord_me_oauth(self) -> str:
        """Generate Discord OAuth2 URL for Discord.me"""
        try:
            # Discord.me typically uses these OAuth2 parameters
            client_id = os.getenv('DISCORD_CLIENT_ID')
            if not client_id:
                logger.error("❌ DISCORD_CLIENT_ID not found in environment")
                return ""
            
            redirect_uri = "https://discord.me/callback"  # Discord.me's callback
            scopes = ["identify", "guilds"]
            
            oauth_url = (
                f"https://discord.com/api/oauth2/authorize?"
                f"client_id={client_id}&"
                f"redirect_uri={redirect_uri}&"
                f"response_type=code&"
                f"scope={'+'.join(scopes)}"
            )
            
            logger.info(f"🔗 Discord.me OAuth2 URL: {oauth_url}")
            return oauth_url
            
        except Exception as e:
            logger.error(f"❌ Error generating OAuth2 URL: {e}")
            return ""

async def main():
    updater = DiscordMeUpdater()
    
    # Get current Discord description
    current_description = await updater.get_current_discord_description()
    
    if current_description:
        logger.info(f"📝 Description to sync: {current_description}")
        
        # Try to update Discord.me
        success = await updater.update_discord_me(current_description)
        
        if not success:
            # Generate OAuth2 URL for manual setup
            oauth_url = await updater.simulate_discord_me_oauth()
            
            logger.info("=" * 60)
            logger.info("🔧 MANUAL DISCORD.ME SETUP REQUIRED")
            logger.info("=" * 60)
            logger.info("Discord.me requires manual OAuth2 authentication.")
            logger.info("Follow these steps:")
            logger.info("")
            logger.info("1. Go to https://discord.me/servers")
            logger.info("2. Click 'Add Server' or 'Login with Discord'")
            logger.info("3. Authorize your Discord account")
            logger.info("4. Find your CARTEL server in the listing")
            logger.info("5. Click 'Edit' on your server")
            logger.info(f"6. Update description to: {current_description}")
            logger.info("")
            logger.info("Discord.me does not provide a public API for automated updates.")
            logger.info("This must be done manually through their web interface.")
    else:
        logger.error("❌ No Discord description found to sync")

if __name__ == "__main__":
    asyncio.run(main())
