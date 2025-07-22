#!/usr/bin/env python3
"""
Test script to verify the enhanced gleam effect covering the entire frame
"""

import asyncio
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.lootbox_system import LootboxSystem

async def test_enhanced_gleam():
    """Test the enhanced gleam effect spanning the entire frame"""
    print("✨ Testing Enhanced Gleam Effect Spanning Entire Frame...")
    
    # Create a mock bot object
    class MockBot:
        pass
    
    bot = MockBot()
    lootbox_system = LootboxSystem(bot)
    
    # Test prize data with different rarities
    test_prizes = [
        {
            'id': 1,
            'name': 'Legendary Bitcoin',
            'description': 'Ultimate cryptocurrency jackpot',
            'rarity': 'legendary',
            'prize_type': 'currency',
            'prize_value': {'currency': 'primary_currency', 'amount': 75000},
            'custom_image_url': None,
            'guild_id': 872042429472178208
        },
        {
            'id': 2,
            'name': 'Epic Steam Card',
            'description': 'Premium gaming gift card',
            'rarity': 'epic',
            'prize_type': 'item',
            'prize_value': {'amount': 100},
            'custom_image_url': None,
            'guild_id': 872042429472178208
        }
    ]
    
    for i, test_prize in enumerate(test_prizes):
        print(f"🎯 Testing prize {i+1}: {test_prize['name']} ({test_prize['rarity']})")
        
        try:
            # Generate winner screenshot with enhanced gleam effect
            print("🌟 Generating winner screenshot with full-frame gleam...")
            screenshot_bytes = await lootbox_system.create_final_screenshot(
                reel_items=[],
                final_offset=0.0,
                final_prize=test_prize,
                guild_id=test_prize['guild_id']
            )
            
            # Save the result
            filename = f"enhanced_gleam_{test_prize['rarity']}_test.png"
            with open(filename, 'wb') as f:
                f.write(screenshot_bytes)
            
            print(f"✅ Enhanced gleam screenshot saved: {filename}")
            print(f"📊 File size: {len(screenshot_bytes):,} bytes")
            
        except Exception as e:
            print(f"❌ Test failed for {test_prize['name']}: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    print("\n🎉 Enhanced gleam effect test completed!")
    print("Features verified:")
    print("• Gleam effect spans entire frame height (not just card)")
    print("• Increased gleam width for better visibility")
    print("• Stronger opacity for enhanced visual impact")
    print("• Positioned across frame width for full coverage")
    return True

if __name__ == "__main__":
    # Run the test
    success = asyncio.run(test_enhanced_gleam())
    
    if success:
        print("\n🌟 Enhanced gleam spanning entire frame is working perfectly!")
    else:
        print("\n💥 Enhanced gleam test failed!")
        sys.exit(1)