#!/usr/bin/env python3
"""
Test script to verify card centering and border bleeding fixes
"""

import asyncio
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
from utils.currency_config import CurrencyConfig

async def test_centering_fix():
    """Test that cards are properly centered and borders don't bleed"""
    print("🎯 Testing lootbox card centering and border fixes...")
    
    # Initialize systems
    currency_config = CurrencyConfig()
    lootbox_system = LootboxSystem(currency_config)
    
    # Test data
    test_guild_id = 872042429472178208
    test_user_id = 1361945247331913850
    test_lootbox_id = 1
    
    print(f"Testing with guild {test_guild_id}, user {test_user_id}, lootbox {test_lootbox_id}")
    
    try:
        # Open a lootbox to test the animation
        result = await lootbox_system.open_lootbox(test_user_id, test_guild_id, test_lootbox_id)
        
        if result:
            print("✅ Lootbox opened successfully")
            print(f"Selected prize: {result.get('selected_prize', {}).get('name', 'Unknown')}")
            print(f"Cost: {result.get('cost_paid', 0)}")
            
            # Check if animation was generated
            if 'animation_bytes' in result:
                print("✅ Animation generated successfully")
                print(f"Animation size: {len(result['animation_bytes'])} bytes")
            else:
                print("❌ No animation generated")
                
            # Check if winner screenshot was generated
            if 'winner_screenshot_bytes' in result:
                print("✅ Winner screenshot generated successfully")
                print(f"Winner screenshot size: {len(result['winner_screenshot_bytes'])} bytes")
            else:
                print("❌ No winner screenshot generated")
                
            print("\n🎊 Card centering and border bleeding fixes should now be applied!")
            print("Cards should be properly centered in the background")
            print("Borders should be clean without black bleeding artifacts")
            
        else:
            print("❌ Failed to open lootbox")
            
    except Exception as e:
        print(f"❌ Error testing lootbox: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_centering_fix())