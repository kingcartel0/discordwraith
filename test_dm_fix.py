#!/usr/bin/env python3
"""
Test script to simulate a purchase and verify DM sending works
"""
import asyncio
import discord
from utils.monetization import MonetizationSystem

class MockEntitlement:
    def __init__(self, entitlement_id, user_id, sku_id):
        self.id = entitlement_id
        self.user_id = user_id
        self.sku_id = sku_id

async def test_dm_sending():
    """Test the DM sending functionality"""
    print("Testing DM sending fix...")
    
    # Create monetization system
    monetization = MonetizationSystem()
    
    # Create a mock entitlement for testing
    test_entitlement = MockEntitlement(
        entitlement_id=1382884270774947999,  # Test ID
        user_id=1361945247331913850,  # Same user from the logs
        sku_id=1382874687205281895   # Our SKU ID
    )
    
    # Import bot instance
    try:
        from bot import bot
        print(f"Bot instance retrieved: {type(bot)}")
        
        # Test the DM sending with proper bot instance
        await monetization.handle_entitlement_create(test_entitlement, bot)
        print("Test completed successfully")
        
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Run the test
    asyncio.run(test_dm_sending())