#!/usr/bin/env python3
"""
Test script to verify purchase notification system functionality
"""

import asyncio
import os
import sys
import discord
from discord.ext import commands
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add utils to path
sys.path.append('utils')

from monetization import monetization_system

class MockEntitlement:
    """Mock entitlement for testing"""
    def __init__(self):
        self.id = "test_entitlement_123456789"
        self.user_id = 272659147974148096  # Bot owner ID for testing
        self.sku_id = "test_sku_cartel_license"
        self.guild_id = 872042429472178208  # Test guild with lifecycle channel

async def test_purchase_notification():
    """Test the complete purchase notification flow"""
    
    # Create bot instance
    intents = discord.Intents.default()
    intents.message_content = True
    intents.members = True
    
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"Test bot connected as {bot.user}")
        
        try:
            # Create mock entitlement
            mock_entitlement = MockEntitlement()
            
            print(f"Testing purchase notification for:")
            print(f"- Entitlement ID: {mock_entitlement.id}")
            print(f"- User ID: {mock_entitlement.user_id}")
            print(f"- SKU ID: {mock_entitlement.sku_id}")
            print(f"- Guild ID: {mock_entitlement.guild_id}")
            
            # Test the purchase notification system
            await monetization_system.handle_entitlement_create(mock_entitlement, bot)
            
            print("Purchase notification test completed successfully!")
            
        except Exception as e:
            print(f"Error during test: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            await bot.close()
    
    # Connect to Discord
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("ERROR: DISCORD_BOT_TOKEN not found in environment")
        return
    
    try:
        await bot.start(token)
    except Exception as e:
        print(f"Failed to connect bot: {e}")

if __name__ == "__main__":
    asyncio.run(test_purchase_notification())