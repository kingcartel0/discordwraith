#!/usr/bin/env python3
"""
Star Citizen Tracker Discord Forwarder
Uses Discord.py to send messages directly to the scrolls channel
"""

import sys
import json
import asyncio
import discord
import os
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
GUILD_ID = 872042429472178208
SCROLLS_CHANNEL_ID = 1359716142188335104  # scrolls-of-note channel
SERVER_ICON_URL = "https://cdn.discordapp.com/icons/872042429472178208/a_5f2338cc84ed7c561359493d6b6d1234.gif"
EMBED_COLOR = 0xFF1493  # Bright pink

class SCTrackerBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        
    async def on_ready(self):
        logger.info(f'🚀 SC Tracker Bot logged in as {self.user}')
        
        # Process the webhook data
        try:
            # Read webhook data from stdin
            webhook_data_raw = sys.stdin.read()
            if not webhook_data_raw.strip():
                if len(sys.argv) > 1 and sys.argv[1] == "test":
                    await self.send_test_message()
                else:
                    logger.error("No webhook data received")
                await self.close()
                return
            
            webhook_data = json.loads(webhook_data_raw)
            await self.process_webhook_data(webhook_data)
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ Invalid JSON data: {e}")
        except Exception as e:
            logger.error(f"❌ Error processing webhook: {e}")
        finally:
            await self.close()
    
    async def process_webhook_data(self, webhook_data):
        """Process incoming webhook data and send to Discord channel"""
        try:
            logger.info("🚀 Processing Star Citizen tracker webhook")
            
            # Get the scrolls channel
            channel = self.get_channel(SCROLLS_CHANNEL_ID)
            if not channel:
                logger.error(f"❌ Could not find channel {SCROLLS_CHANNEL_ID}")
                return
            
            # Extract data from webhook
            embeds = webhook_data.get('embeds', [])
            if not embeds:
                logger.warning("No embeds found in webhook data")
                return
            
            original_embed = embeds[0]
            
            # Create modified embed with our customizations
            embed = discord.Embed(
                title=original_embed.get('title', 'Star Citizen Update'),
                description=original_embed.get('description', ''),
                color=EMBED_COLOR,  # Bright pink
                timestamp=datetime.utcnow()
            )
            
            # Set author with our server icon and discord invite link
            embed.set_author(
                name="Star Citizen Tracker - CARTEL",
                icon_url=SERVER_ICON_URL,
                url="https://discord.gg/cartel"
            )
            
            # Add fields if they exist
            if 'fields' in original_embed:
                for field in original_embed['fields']:
                    embed.add_field(
                        name=field.get('name', ''),
                        value=field.get('value', ''),
                        inline=field.get('inline', False)
                    )
            
            # Add image if it exists
            if 'image' in original_embed:
                embed.set_image(url=original_embed['image'].get('url'))
            
            # Add thumbnail if it exists
            if 'thumbnail' in original_embed:
                embed.set_thumbnail(url=original_embed['thumbnail'].get('url'))
            
            # Set footer
            embed.set_footer(
                text="Star Citizen Updates • CARTEL PMC",
                icon_url=SERVER_ICON_URL
            )
            
            # Send the embed
            await channel.send(embed=embed)
            logger.info("✅ Star Citizen tracker update sent to Discord")
            
        except Exception as e:
            logger.error(f"❌ Error processing webhook: {e}")
            raise
    
    async def send_test_message(self):
        """Send a test message to verify the system works"""
        try:
            logger.info("🧪 Sending test message")
            
            # Get the scrolls channel
            channel = self.get_channel(SCROLLS_CHANNEL_ID)
            if not channel:
                logger.error(f"❌ Could not find channel {SCROLLS_CHANNEL_ID}")
                return
            
            # Create test embed
            embed = discord.Embed(
                title="Looking for Questions: Star Citizen Live, August 21 - Ship Showdown Q&A",
                description="Nicou-CIG",
                color=EMBED_COLOR,
                timestamp=datetime.utcnow()
            )
            
            embed.set_author(
                name="Star Citizen Tracker - CARTEL",
                icon_url=SERVER_ICON_URL,
                url="https://discord.gg/cartel"
            )
            
            embed.set_footer(
                text="Star Citizen Updates • CARTEL PMC",
                icon_url=SERVER_ICON_URL
            )
            
            # Send the test embed
            await channel.send("🧪 **Test Message from Star Citizen Tracker**", embed=embed)
            logger.info("✅ Test message sent successfully")
            
        except Exception as e:
            logger.error(f"❌ Error sending test message: {e}")

async def main():
    """Main function"""
    # Get Discord token
    discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN') or os.getenv('MAIN_BOT_TOKEN')
    if not discord_token:
        logger.error("❌ No Discord token found")
        sys.exit(1)
    
    # Create and run bot
    bot = SCTrackerBot()
    try:
        await bot.start(discord_token)
    except Exception as e:
        logger.error(f"❌ Bot error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())