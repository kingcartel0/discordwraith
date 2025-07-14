#!/usr/bin/env python3

import asyncio
import sys
import os

# Add the current directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.lootbox_system import LootboxSystem

async def test_winner_display():
    """Test the winner display functionality"""
    print("Testing lootbox winner display system...")
    
    # Initialize lootbox system
    lootbox_system = LootboxSystem(None)
    
    # Test guild and lootbox ID
    guild_id = 872042429472178208
    lootbox_id = 16  # Test lootbox
    
    # Get lootbox configuration
    lootbox_config = await lootbox_system.get_lootbox_config_by_id(lootbox_id)
    if not lootbox_config:
        print(f"❌ Test lootbox {lootbox_id} not found!")
        return
    
    print(f"✅ Found lootbox: {lootbox_config['name']}")
    
    # Get prizes for the lootbox
    prizes = await lootbox_system.get_lootbox_prizes(lootbox_id)
    if not prizes:
        print(f"❌ No prizes found for lootbox {lootbox_id}")
        return
    
    print(f"✅ Found {len(prizes)} prizes in lootbox")
    
    # Test prize selection
    selected_prize = await lootbox_system.select_prize(lootbox_id, user_id=123456789, guild_id=guild_id)
    if not selected_prize:
        print("❌ Prize selection failed!")
        return
    
    print(f"✅ Selected prize: {selected_prize['name']} ({selected_prize['rarity']})")
    
    # Test rarity system
    rarity_info = lootbox_system.rarities.get(selected_prize['rarity'])
    if not rarity_info:
        print(f"❌ Rarity info not found for {selected_prize['rarity']}")
        return
    
    print(f"✅ Rarity info: {rarity_info['name']} - {rarity_info['chance']}% chance")
    print(f"✅ Color: {hex(rarity_info['color'])}")
    
    # Test animation generation
    print("Testing animation generation...")
    try:
        animation_frames, winner_gif = await lootbox_system.generate_spinning_animation(
            guild_id, lootbox_config, selected_prize, prizes
        )
        
        if winner_gif:
            print(f"✅ Animation generated successfully - GIF size: {len(winner_gif)/1024/1024:.1f}MB")
        else:
            print("❌ Animation generation failed!")
            return
            
    except Exception as e:
        print(f"❌ Animation generation error: {e}")
        return
    
    print("✅ All lootbox winner display tests passed!")

if __name__ == "__main__":
    asyncio.run(test_winner_display())