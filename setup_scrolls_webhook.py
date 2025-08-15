#!/usr/bin/env python3
"""
Setup webhook for the scrolls of note channel
"""

import discord
import os
import asyncio
import logging

logger = logging.getLogger(__name__)

SCROLLS_CHANNEL_ID = 1359716142188335104
SERVER_ICON_URL = "https://cdn.discordapp.com/icons/872042429472178208/a_5f2338cc84ed7c561359493d6b6d1234.gif"

async def create_scrolls_webhook():
    """Create or get webhook for scrolls channel"""
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN') or os.getenv('MAIN_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return None
    
    # Create bot client
    intents = discord.Intents.default()
    intents.message_content = True
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        print(f"🚀 Connected as {client.user}")
        
        try:
            # Get the scrolls channel
            channel = client.get_channel(SCROLLS_CHANNEL_ID)
            if not channel:
                print(f"❌ Could not find channel {SCROLLS_CHANNEL_ID}")
                await client.close()
                return
            
            print(f"✅ Found channel: {channel.name}")
            
            # Check if webhook already exists
            existing_webhooks = await channel.webhooks()
            sc_webhook = None
            
            for webhook in existing_webhooks:
                if webhook.name == "Star Citizen Tracker":
                    sc_webhook = webhook
                    print(f"✅ Found existing webhook: {webhook.url}")
                    break
            
            # Create webhook if it doesn't exist
            if not sc_webhook:
                try:
                    sc_webhook = await channel.create_webhook(
                        name="Star Citizen Tracker",
                        avatar=None,  # Use default
                        reason="Star Citizen tracker updates webhook"
                    )
                    print(f"✅ Created new webhook: {sc_webhook.url}")
                except discord.Forbidden:
                    print("❌ No permission to create webhook")
                    await client.close()
                    return
                except Exception as e:
                    print(f"❌ Error creating webhook: {e}")
                    await client.close()
                    return
            
            # Print the webhook URL
            print(f"\n🔗 Webhook URL: {sc_webhook.url}")
            print(f"\n📝 Add this to your environment variables:")
            print(f"SCROLLS_WEBHOOK_URL={sc_webhook.url}")
            
        except Exception as e:
            print(f"❌ Error: {e}")
        finally:
            await client.close()
    
    # Start the client
    try:
        await client.start(token)
    except Exception as e:
        print(f"❌ Failed to start client: {e}")

if __name__ == "__main__":
    asyncio.run(create_scrolls_webhook())