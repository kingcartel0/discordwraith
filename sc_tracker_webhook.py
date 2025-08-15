#!/usr/bin/env python3
"""
Star Citizen Tracker Webhook Processor
Receives webhook data from TrackerSC.com and forwards to Discord channel
"""

import sys
import json
import asyncio
import aiohttp
import os
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Discord webhook URL for scrolls of note channel
SCROLLS_CHANNEL_WEBHOOK = os.getenv('SCROLLS_WEBHOOK_URL')
GUILD_ID = "872042429472178208"
SERVER_ICON_URL = "https://cdn.discordapp.com/icons/872042429472178208/a_5f2338cc84ed7c561359493d6b6d1234.gif"

# Bright pink color for embed
EMBED_COLOR = 0xFF1493  # Deep pink

async def process_webhook_data(webhook_data):
    """Process incoming webhook data and forward to Discord"""
    try:
        logger.info("🚀 Processing Star Citizen tracker webhook")
        
        # Extract data from webhook
        embeds = webhook_data.get('embeds', [])
        if not embeds:
            logger.warning("No embeds found in webhook data")
            return
        
        original_embed = embeds[0]
        
        # Extract title and URL from original embed
        title = original_embed.get('title', 'Star Citizen Update')
        original_url = original_embed.get('url')  # Use original URL if it exists
        
        # Create modified embed with our customizations
        modified_embed = {
            "title": title,
            "description": original_embed.get('description', ''),
            "color": EMBED_COLOR,  # Bright pink
            "author": {
                "name": "Star Citizen Tracker - CARTEL",
                "icon_url": SERVER_ICON_URL,
                "url": "https://discord.gg/cartel"
            },
            "timestamp": datetime.utcnow().isoformat(),
            "footer": {
                "text": "Star Citizen Updates • CARTEL PMC",
                "icon_url": SERVER_ICON_URL
            }
        }
        
        # Add original URL if it exists
        if original_url:
            modified_embed["url"] = original_url
        
        # Add fields if they exist
        if 'fields' in original_embed:
            modified_embed['fields'] = original_embed['fields']
        
        # Add original image if it exists, otherwise use our banner as large image
        if 'image' in original_embed:
            modified_embed['image'] = original_embed['image']
        else:
            # Use our banner as large image only if no original image exists
            modified_embed['image'] = {
                "url": "https://i.ibb.co/k635DYBT/000bannersc.jpg"
            }
            
        # Add original thumbnail if it exists
        if 'thumbnail' in original_embed:
            modified_embed['thumbnail'] = original_embed['thumbnail']
        
        # Prepare payload for Discord webhook
        discord_payload = {
            "username": "Star Citizen Tracker",
            "avatar_url": SERVER_ICON_URL,
            "embeds": [modified_embed]
        }
        
        # Send to scrolls of note channel via webhook
        if SCROLLS_CHANNEL_WEBHOOK:
            await send_to_discord_webhook(discord_payload)
        else:
            logger.warning("SCROLLS_WEBHOOK_URL not configured")
        
        logger.info("✅ Star Citizen tracker webhook processed successfully")
        
    except Exception as e:
        logger.error(f"❌ Error processing webhook: {e}")
        raise

async def send_to_discord_webhook(payload):
    """Send payload to Discord webhook"""
    try:
        if not SCROLLS_CHANNEL_WEBHOOK:
            logger.error("❌ SCROLLS_CHANNEL_WEBHOOK is None")
            return
            
        async with aiohttp.ClientSession() as session:
            async with session.post(SCROLLS_CHANNEL_WEBHOOK, json=payload) as response:
                if response.status == 204:
                    logger.info("✅ Successfully sent to Discord channel")
                else:
                    logger.error(f"❌ Discord webhook failed: {response.status}")
                    error_text = await response.text()
                    logger.error(f"Error details: {error_text}")
    except Exception as e:
        logger.error(f"❌ Failed to send to Discord webhook: {e}")

async def create_test_post():
    """Create a test post to verify the webhook works"""
    test_embed = {
        "title": "Looking for Questions: Star Citizen Live, August 21 - Ship Showdown Q&A",
        "url": "https://robertsspaceindustries.com/comm-link/transmission/19956-Looking-For-Questions-Star-Citizen-Live-August-21-Ship-Showdown-QA",
        "description": "Nicou-CIG",
        "color": EMBED_COLOR,
        "author": {
            "name": "Star Citizen Tracker - CARTEL",
            "icon_url": SERVER_ICON_URL,
            "url": "https://discord.gg/cartel"
        },
        "image": {
            "url": "https://i.ibb.co/k635DYBT/000bannersc.jpg"  # CARTEL Star Citizen banner (used because no original image)
        },
        "timestamp": datetime.utcnow().isoformat(),
        "footer": {
            "text": "Star Citizen Updates • CARTEL PMC",
            "icon_url": SERVER_ICON_URL
        }
    }
    
    test_payload = {
        "username": "Star Citizen Tracker",
        "avatar_url": SERVER_ICON_URL,
        "embeds": [test_embed]
    }
    
    if SCROLLS_CHANNEL_WEBHOOK:
        await send_to_discord_webhook(test_payload)
        logger.info("✅ Test post sent successfully")
    else:
        logger.error("❌ SCROLLS_WEBHOOK_URL not configured for testing")

async def main():
    """Main function to handle webhook processing"""
    try:
        # Check if we're running in test mode
        if len(sys.argv) > 1 and sys.argv[1] == "test":
            await create_test_post()
            return
        
        # Read webhook data from stdin
        webhook_data_raw = sys.stdin.read()
        if not webhook_data_raw.strip():
            logger.error("No webhook data received")
            return
        
        webhook_data = json.loads(webhook_data_raw)
        await process_webhook_data(webhook_data)
        
    except json.JSONDecodeError as e:
        logger.error(f"❌ Invalid JSON data: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())