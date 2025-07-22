#!/usr/bin/env python3
"""
Test script to verify the purchase DM flow and debug user ID handling
"""

import asyncio
import logging
import os
from dotenv import load_dotenv
import discord
from utils.monetization import MonetizationSystem

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_purchase_dm_flow():
    """Test the purchase DM flow with debug information"""
    
    # Initialize Discord bot
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    intents.members = True
    
    bot = discord.Bot(intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"Bot logged in as {bot.user}")
        
        # Initialize monetization system
        monetization = MonetizationSystem()
        
        # Create a mock entitlement for testing
        class MockEntitlement:
            def __init__(self, user_id):
                self.id = f"test_entitlement_{user_id}"
                self.user_id = user_id
                self.sku_id = monetization.license_sku_id
                self.guild_id = None
        
        # Test with the bot manager's user ID (should NOT receive DM)
        bot_manager_id = 1361945247331913850
        
        # Test with a different user ID (should receive DM)
        test_user_id = input("Enter the user ID that should receive the DM: ").strip()
        if not test_user_id.isdigit():
            logger.error("Invalid user ID provided")
            await bot.close()
            return
            
        test_user_id = int(test_user_id)
        
        logger.info(f"🧪 TESTING DM FLOW:")
        logger.info(f"   Bot Manager ID: {bot_manager_id}")
        logger.info(f"   Test User ID: {test_user_id}")
        logger.info(f"   Expected: DM should go to {test_user_id}, NOT {bot_manager_id}")
        
        # Create mock entitlement for the test user
        mock_entitlement = MockEntitlement(test_user_id)
        
        logger.info(f"\n🔍 CREATING MOCK ENTITLEMENT:")
        logger.info(f"   Entitlement ID: {mock_entitlement.id}")
        logger.info(f"   User ID: {mock_entitlement.user_id}")
        logger.info(f"   SKU ID: {mock_entitlement.sku_id}")
        
        # Process the entitlement
        try:
            await monetization.handle_entitlement_create(mock_entitlement, bot)
            logger.info("✅ Entitlement processing completed")
        except Exception as e:
            logger.error(f"❌ Error processing entitlement: {e}")
            import traceback
            logger.error(traceback.format_exc())
        
        await bot.close()
    
    # Start the bot
    token = os.environ.get('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("DISCORD_BOT_TOKEN not found in environment variables")
        return
    
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"Error starting bot: {e}")

if __name__ == "__main__":
    asyncio.run(test_purchase_dm_flow())