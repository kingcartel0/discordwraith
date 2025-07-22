#!/usr/bin/env python3
"""
Fix Discord Interaction Endpoint Issue
The warning indicates that the Discord application has an interaction endpoint URL set,
which prevents the library from receiving app commands. This needs to be cleared.
"""

import discord
import os
import aiohttp
import asyncio
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")

async def check_and_fix_application_settings():
    """Check Discord application settings and fix interaction endpoint URL"""
    
    if not DISCORD_BOT_TOKEN or not DISCORD_CLIENT_ID:
        logger.error("Missing DISCORD_BOT_TOKEN or DISCORD_CLIENT_ID")
        return
    
    headers = {
        'Authorization': f'Bot {DISCORD_BOT_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            # Get current application info
            logger.info("Checking Discord application settings...")
            
            async with session.get(f'https://discord.com/api/v10/applications/{DISCORD_CLIENT_ID}', headers=headers) as response:
                if response.status == 200:
                    app_data = await response.json()
                    
                    logger.info(f"Application Name: {app_data.get('name', 'Unknown')}")
                    logger.info(f"Application ID: {app_data.get('id', 'Unknown')}")
                    
                    # Check if interaction endpoint URL is set
                    interactions_endpoint_url = app_data.get('interactions_endpoint_url')
                    
                    if interactions_endpoint_url:
                        logger.warning(f"Interaction endpoint URL is set: {interactions_endpoint_url}")
                        logger.info("This is causing the commands not to be received by the bot.")
                        logger.info("Clearing the interaction endpoint URL...")
                        
                        # Clear the interaction endpoint URL
                        patch_data = {
                            'interactions_endpoint_url': None
                        }
                        
                        async with session.patch(f'https://discord.com/api/v10/applications/{DISCORD_CLIENT_ID}', 
                                               headers=headers, json=patch_data) as patch_response:
                            if patch_response.status == 200:
                                logger.info("✅ Successfully cleared interaction endpoint URL!")
                                logger.info("The bot should now receive slash commands properly.")
                                return True
                            else:
                                error_data = await patch_response.json()
                                logger.error(f"Failed to clear interaction endpoint URL: {error_data}")
                                return False
                    else:
                        logger.info("✅ No interaction endpoint URL is set. The issue might be elsewhere.")
                        return True
                else:
                    error_data = await response.json()
                    logger.error(f"Failed to get application info: {error_data}")
                    return False
                    
    except Exception as e:
        logger.error(f"Error checking application settings: {e}")
        return False

async def main():
    """Main function"""
    logger.info("Checking and fixing Discord application interaction endpoint...")
    
    success = await check_and_fix_application_settings()
    
    if success:
        logger.info("✅ Discord application settings checked/fixed successfully!")
        logger.info("Please restart the Discord bot to see the changes take effect.")
    else:
        logger.error("❌ Failed to fix Discord application settings.")
        logger.info("You may need to manually check the Discord Developer Portal:")
        logger.info("1. Go to https://discord.com/developers/applications")
        logger.info(f"2. Select your application (ID: {DISCORD_CLIENT_ID})")
        logger.info("3. Go to General Information")
        logger.info("4. Clear the 'Interactions Endpoint URL' field if it's set")
        logger.info("5. Save the changes")

if __name__ == "__main__":
    asyncio.run(main())