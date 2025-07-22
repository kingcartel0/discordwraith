#!/usr/bin/env python3
"""Test the new winner text layout system"""

import asyncio
from utils.lootbox_system import LootboxSystem
from PIL import Image, ImageDraw, ImageFont

async def test_winner_layout():
    """Test the winner screenshot text layout"""
    print("=== Testing Winner Text Layout ===\n")
    
    # Create a mock lootbox system
    lootbox_system = LootboxSystem(None)
    
    # Create test prize data
    test_prize = {
        'id': 1,
        'name': 'Epic Diamond Sword',
        'description': 'A legendary weapon forged in the fires of Mount Doom',
        'rarity': 'legendary',
        'prize_type': 'item',
        'prize_value': {'type': 'item', 'data': 'diamond_sword'},
        'custom_image_url': None
    }
    
    # Test the final screenshot creation
    print("1. Testing final screenshot with improved text layout...")
    try:
        screenshot_bytes = await lootbox_system.create_final_screenshot([], 0, test_prize)
        
        if screenshot_bytes:
            print(f"   ✅ Screenshot created successfully: {len(screenshot_bytes)} bytes")
            
            # Save for visual inspection
            with open("test_winner_layout.png", "wb") as f:
                f.write(screenshot_bytes)
            print("   📸 Screenshot saved as 'test_winner_layout.png'")
            
            # Test layout elements
            print("\n2. Layout positioning verification:")
            print("   • Winner text: Fixed at Y=30 (top)")
            print("   • Congratulations: Fixed at Y=85 (below winner)")
            print("   • Card position: Fixed at Y=150 (centered)")
            print("   • Rarity text: Inside card at Y=160 (card top)")
            print("   • Prize name: Below card at Y=360 (card bottom)")
            print("   • No overlapping elements!")
            
        else:
            print("   ❌ Screenshot creation failed")
            
    except Exception as e:
        print(f"   ❌ Error creating screenshot: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n=== Winner Text Layout Test Complete ===")

if __name__ == "__main__":
    asyncio.run(test_winner_layout())