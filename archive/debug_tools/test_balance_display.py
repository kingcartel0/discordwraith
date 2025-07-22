#!/usr/bin/env python3
"""Test script to check balance display in winner screenshot"""

import asyncio
import os
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
from utils.fake_currency_system import FakeCurrencySystem

class MockBot:
    def __init__(self):
        self.fake_currency_system = FakeCurrencySystem()
    
    def get_guild(self, guild_id):
        class MockGuild:
            def __init__(self):
                self.icon = None
        return MockGuild()

async def test_balance_display():
    """Test the balance display in winner screenshot"""
    print("=== Testing Balance Display in Winner Screenshot ===\n")
    
    # Test user and guild
    test_user_id = 123456789
    test_guild_id = 872042429472178208
    
    # Initialize systems
    bot = MockBot()
    lootbox_system = LootboxSystem(bot)
    fake_currency = FakeCurrencySystem()
    
    # Set up initial balance
    print("1. Setting up test wallet...")
    initial_balance = 1000.0
    fake_currency.add_balance(test_user_id, test_guild_id, 'currency', initial_balance)
    
    # Check balance
    wallet = fake_currency.get_fake_wallet(test_user_id, test_guild_id)
    current_balance = wallet.get('currency', 0)
    print(f"   Initial balance: {current_balance:.8f} CARTEL Dollars")
    
    # Award a prize to update balance
    print("\n2. Awarding currency prize...")
    test_prize = {
        'id': 1,
        'name': 'Test Currency Prize',
        'description': 'A test currency award',
        'rarity': 'common',
        'prize_type': 'currency',
        'prize_value': {'amount': 100.0, 'currency': 'currency'}
    }
    
    await lootbox_system.award_prize(test_user_id, test_guild_id, test_prize)
    
    # Check updated balance
    wallet = fake_currency.get_fake_wallet(test_user_id, test_guild_id)
    updated_balance = wallet.get('currency', 0)
    print(f"   Updated balance: {updated_balance:.8f} CARTEL Dollars")
    
    # Test winner screenshot generation
    print("\n3. Generating winner screenshot...")
    try:
        lootbox_system.current_guild_id = test_guild_id
        
        screenshot_bytes = await lootbox_system.create_final_screenshot(
            reel_items=[],
            final_offset=0.0,
            final_prize=test_prize,
            guild_id=test_guild_id,
            lootbox_id=1
        )
        
        if screenshot_bytes:
            print(f"   Screenshot generated successfully: {len(screenshot_bytes):,} bytes")
            
            # Save for inspection
            with open("test_balance_display.png", "wb") as f:
                f.write(screenshot_bytes)
            
            print("   Screenshot saved as 'test_balance_display.png'")
            print(f"   Expected balance in screenshot: {updated_balance:.8f} CARTEL Dollars")
            
            return True
        else:
            print("   ❌ Failed to generate screenshot")
            return False
            
    except Exception as e:
        print(f"   ❌ Error generating screenshot: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    asyncio.run(test_balance_display())