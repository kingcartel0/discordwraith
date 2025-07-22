#!/usr/bin/env python3
"""
Force Clear Interaction Endpoint 
Use Discord API to definitively clear any interaction endpoint URL
"""

import asyncio
import aiohttp
import os
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
DISCORD_CLIENT_ID = "923243165090197582"  # From the logs

async def force_clear_endpoint():
    """Force clear interaction endpoint via API"""
    
    if not DISCORD_BOT_TOKEN:
        logger.error("Missing DISCORD_BOT_TOKEN")
        return
    
    headers = {
        'Authorization': f'Bot {DISCORD_BOT_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            # Get current application data
            async with session.get(f'https://discord.com/api/v10/applications/{DISCORD_CLIENT_ID}', headers=headers) as response:
                if response.status == 200:
                    app_data = await response.json()
                    logger.info("Current application data:")
                    logger.info(f"Name: {app_data.get('name')}")
                    logger.info(f"ID: {app_data.get('id')}")
                    
                    endpoint_url = app_data.get('interactions_endpoint_url')
                    if endpoint_url:
                        logger.warning(f"Interaction endpoint URL found: {endpoint_url}")
                        logger.info("Clearing interaction endpoint URL...")
                        
                        # Clear it by setting to empty string and null
                        for clear_value in [None, "", " "]:
                            patch_data = {'interactions_endpoint_url': clear_value}
                            
                            async with session.patch(f'https://discord.com/api/v10/applications/{DISCORD_CLIENT_ID}', 
                                                   headers=headers, json=patch_data) as patch_response:
                                if patch_response.status == 200:
                                    logger.info(f"Successfully cleared with value: {clear_value}")
                                    
                                    # Verify it's cleared
                                    async with session.get(f'https://discord.com/api/v10/applications/{DISCORD_CLIENT_ID}', headers=headers) as verify_response:
                                        if verify_response.status == 200:
                                            verify_data = await verify_response.json()
                                            new_endpoint = verify_data.get('interactions_endpoint_url')
                                            if not new_endpoint:
                                                logger.info("✅ Interaction endpoint URL successfully cleared!")
                                                return True
                                            else:
                                                logger.warning(f"Still shows endpoint: {new_endpoint}")
                                else:
                                    error_data = await patch_response.json()
                                    logger.error(f"Failed to clear (attempt {clear_value}): {error_data}")
                    else:
                        logger.info("No interaction endpoint URL found in application data")
                        
                        # Check for any other webhook or interaction settings
                        logger.info("Checking for other interaction-related fields...")
                        for field in ['webhook_url', 'interactions_endpoint_url', 'webhook']:
                            value = app_data.get(field)
                            if value:
                                logger.info(f"{field}: {value}")
                        
                        # Maybe the issue is with command registration permissions
                        logger.info("Checking bot scope and permissions...")
                        bot_public = app_data.get('bot_public', True)
                        bot_require_code_grant = app_data.get('bot_require_code_grant', False)
                        logger.info(f"Bot public: {bot_public}")
                        logger.info(f"Require code grant: {bot_require_code_grant}")
                        
                        return True
                else:
                    error_data = await response.json()
                    logger.error(f"Failed to get application data: {error_data}")
                    return False
                    
    except Exception as e:
        logger.error(f"Error: {e}")
        return False

async def check_bot_in_guild():
    """Check if bot has proper permissions in the guild"""
    
    headers = {
        'Authorization': f'Bot {DISCORD_BOT_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    guild_id = "872042429472178208"  # Main guild from logs
    
    try:
        async with aiohttp.ClientSession() as session:
            # Get bot member info in guild
            async with session.get(f'https://discord.com/api/v10/guilds/{guild_id}/members/{DISCORD_CLIENT_ID}', headers=headers) as response:
                if response.status == 200:
                    member_data = await response.json()
                    logger.info("Bot member data:")
                    logger.info(f"Roles: {member_data.get('roles', [])}")
                    
                    # Get guild info
                    async with session.get(f'https://discord.com/api/v10/guilds/{guild_id}', headers=headers) as guild_response:
                        if guild_response.status == 200:
                            guild_data = await guild_response.json()
                            logger.info(f"Guild: {guild_data.get('name')}")
                            logger.info(f"Owner ID: {guild_data.get('owner_id')}")
                            
                            # Check if bot is owner or has admin
                            bot_roles = member_data.get('roles', [])
                            
                            # Get role permissions
                            async with session.get(f'https://discord.com/api/v10/guilds/{guild_id}/roles', headers=headers) as roles_response:
                                if roles_response.status == 200:
                                    roles_data = await roles_response.json()
                                    
                                    for role in roles_data:
                                        if role['id'] in bot_roles:
                                            permissions = int(role['permissions'])
                                            admin = (permissions & 0x8) == 0x8  # Administrator permission
                                            logger.info(f"Role {role['name']}: Admin={admin}, Permissions={permissions}")
                else:
                    logger.error(f"Failed to get bot member data: {response.status}")
                    
    except Exception as e:
        logger.error(f"Error checking guild: {e}")

async def main():
    logger.info("Starting interaction endpoint fix...")
    
    # Clear endpoint
    success = await force_clear_endpoint()
    
    # Check guild permissions
    await check_bot_in_guild()
    
    if success:
        logger.info("✅ Process completed. Please restart the Discord bot.")
    else:
        logger.error("❌ Failed to complete the fix.")

if __name__ == "__main__":
    asyncio.run(main())