#!/usr/bin/env python3
"""Test the winner display layout after size adjustments"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.lootbox_system import LootboxSystem

class MockBot:
    def __init__(self):
        self.guilds = []

async def test_winner_display():
    """Test winner display with new sizing"""
    print("Testing winner display layout...")
    
    # Create mock bot
    bot = MockBot()
    
    # Initialize lootbox system
    lootbox = LootboxSystem(bot)
    
    # Create test prize data
    test_prize = {
        'id': 999,
        'name': 'Bitcoin Jackpot',
        'description': 'A massive Bitcoin reward for testing',
        'rarity': 'legendary',
        'prize_type': 'currency',
        'prize_value': {'currency': 'fake_btc', 'amount': 0.001},
        'custom_image_url': None
    }
    
    print(f"Creating winner screenshot for: {test_prize['name']}")
    
    # Create final screenshot
    screenshot_bytes = await lootbox.create_final_screenshot([], 0, test_prize)
    
    # Save to file for inspection
    with open('test_winner_display.png', 'wb') as f:
        f.write(screenshot_bytes)
    
    print(f"Winner screenshot created: {len(screenshot_bytes)} bytes")
    print("Screenshot saved as 'test_winner_display.png'")
    print("✓ Winner display layout test completed")

if __name__ == "__main__":
    asyncio.run(test_winner_display())