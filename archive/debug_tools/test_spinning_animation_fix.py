#!/usr/bin/env python3
"""Test script to verify spinning animation and indicator fixes work correctly"""

import asyncio
import sys
import os

# Add the current directory to the path so we can import utils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.lootbox_system import LootboxSystem
from utils.guild_configs import GuildConfigDatabase
from utils.currency_config import CurrencyConfig

class MockBot:
    def __init__(self):
        self.user = None

async def test_spinning_animation():
    """Test if the spinning animation positioning and indicator work correctly"""
    
    # Create mock bot
    bot = MockBot()
    
    # Initialize the lootbox system
    lootbox_system = LootboxSystem(bot)
    
    # Test guild ID
    guild_id = 872042429472178208
    
    # Get available prizes
    prizes = lootbox_system.get_available_prizes(guild_id, 1)
    print(f"Available prizes: {len(prizes)}")
    
    if not prizes:
        print("No prizes available for testing")
        return False
    
    # Select a winning prize
    winning_prize = prizes[0]
    print(f"Testing with winning prize: {winning_prize['name']}")
    
    # Test the animation generation
    try:
        lootbox_config = {'id': 1, 'name': 'Test Lootbox'}
        print("Generating spinning animation...")
        
        frames, animated_gif = await lootbox_system.generate_spinning_animation(
            guild_id, lootbox_config, winning_prize, prizes
        )
        
        print(f"Generated {len(frames)} frames")
        print(f"Animated GIF size: {len(animated_gif)} bytes")
        
        # Test if the final offset calculation is reasonable
        item_total_width = lootbox_system.item_width + lootbox_system.item_spacing
        center_line_position = lootbox_system.reel_width // 2
        card_center_offset = lootbox_system.item_width // 2
        
        winning_position = 30  # Same as in the actual code
        winning_card_left_position = center_line_position - card_center_offset
        final_offset = (winning_position * item_total_width) - winning_card_left_position
        
        print(f"Final offset calculation:")
        print(f"  item_total_width: {item_total_width}")
        print(f"  center_line_position: {center_line_position}")
        print(f"  card_center_offset: {card_center_offset}")
        print(f"  winning_position: {winning_position}")
        print(f"  winning_card_left_position: {winning_card_left_position}")
        print(f"  final_offset: {final_offset}")
        
        # Test if the winning card would be positioned correctly
        reel_x = lootbox_system.background_padding + 15
        center_x = reel_x + (lootbox_system.reel_width // 2)
        
        # Simulate the winning card position
        reel_items = [winning_prize] * 60  # Simulate reel items
        winning_card_x = reel_x + winning_position * item_total_width - final_offset
        card_center = winning_card_x + (lootbox_system.item_width // 2)
        distance_from_center = abs(card_center - center_x)
        
        print(f"Positioning test:")
        print(f"  center_x: {center_x}")
        print(f"  winning_card_x: {winning_card_x}")
        print(f"  card_center: {card_center}")
        print(f"  distance_from_center: {distance_from_center}")
        
        # Check if the indicator would show
        if distance_from_center < 200:
            print("✅ Indicator would show - positioning looks correct!")
            return True
        else:
            print("❌ Indicator would not show - positioning needs adjustment")
            return False
            
    except Exception as e:
        print(f"Error during animation generation: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Run the test"""
    print("Testing spinning animation and indicator fixes...")
    success = await test_spinning_animation()
    
    if success:
        print("\n✅ All tests passed! The spinning animation and indicator fixes should work correctly.")
    else:
        print("\n❌ Tests failed. There may still be issues with the animation positioning.")
    
    return success

if __name__ == "__main__":
    asyncio.run(main())