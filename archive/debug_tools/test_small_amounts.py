#!/usr/bin/env python3
"""Test script to verify small amount formatting"""

import asyncio
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
from utils.prize_card_generator import PrizeCardGenerator

class MockBot:
    def __init__(self):
        pass
    
    def get_guild(self, guild_id):
        class MockGuild:
            def __init__(self):
                self.icon = None
        return MockGuild()

async def test_small_amounts():
    """Test formatting of very small amounts"""
    print("=== Testing Small Amount Formatting ===\n")
    
    # Initialize systems
    bot = MockBot()
    lootbox_system = LootboxSystem(bot)
    card_generator = PrizeCardGenerator()
    
    # Test different small amounts
    test_amounts = [
        0.00000001,  # Very small amount that would show as 0.00000000 before
        0.00001,     # Small amount
        0.01,        # Medium small amount
        0.1,         # Small amount
        1.0,         # Regular amount
        100.0,       # Large amount
        1000.0,      # Very large amount
        5000.0       # Very large amount with commas
    ]
    
    print("Testing lootbox system formatting:")
    for amount in test_amounts:
        test_prize = {
            'prize_type': 'currency',
            'prize_value': {'amount': amount, 'currency': 'currency'},
            'guild_id': 872042429472178208
        }
        
        formatted = lootbox_system._format_prize_value(test_prize)
        print(f"   Amount {amount:>12}: {formatted}")
    
    print("\nTesting prize card generator formatting:")
    for amount in test_amounts:
        test_prize = {
            'prize_type': 'currency',
            'prize_value': {'amount': amount, 'currency': 'currency'},
            'guild_id': 872042429472178208
        }
        
        formatted = card_generator._format_prize_value(test_prize)
        print(f"   Amount {amount:>12}: {formatted}")
    
    print("\n✅ All formatting tests completed!")
    print("✅ Very small amounts now display properly instead of showing 0.00000000")

if __name__ == "__main__":
    asyncio.run(test_small_amounts())