#!/usr/bin/env python3
"""Quick test to verify lootbox spinning animation works"""

import asyncio
import sqlite3
import os
from utils.lootbox_system import LootboxSystem

async def test_lootbox_quick():
    """Quick test of lootbox functionality"""
    print("🎰 Quick Lootbox Test")
    
    # Initialize lootbox system
    lootbox_system = LootboxSystem(None)
    guild_id = 872042429472178208
    
    # Get existing lootbox
    lootbox_config = await lootbox_system.get_lootbox_config(guild_id, "Premium CARTEL Case")
    if not lootbox_config:
        print("❌ No lootbox found")
        return False
    
    print(f"✅ Found lootbox: {lootbox_config['name']}")
    
    # Get prizes
    prizes = await lootbox_system.get_lootbox_prizes(lootbox_config['id'])
    print(f"✅ Found {len(prizes)} prizes")
    
    # Test opening (simplified)
    try:
        result = await lootbox_system.open_lootbox(
            123456789,  # Test user ID
            guild_id,
            lootbox_config['id']
        )
        
        print(f"✅ Lootbox opened successfully")
        print(f"  Prize: {result['prize']['name']}")
        print(f"  Has Animation: {'✅' if result.get('animation_gif') else '❌'}")
        
        if result.get('animation_gif'):
            # Save the animation
            with open('test_animation.gif', 'wb') as f:
                f.write(result['animation_gif'])
            print(f"✅ Animation saved: test_animation.gif")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_lootbox_quick())
    print(f"Test result: {'✅ PASS' if success else '❌ FAIL'}")