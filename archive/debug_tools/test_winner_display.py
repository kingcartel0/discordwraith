#!/usr/bin/env python3
"""
Quick test to verify the final winner display shows AI artwork and rarity borders
"""

import asyncio
import json
import os
from pathlib import Path
from utils.lootbox_system import LootboxSystem

# Mock Discord objects for testing
class MockBot:
    def __init__(self):
        self.user = type('User', (), {'id': 872042429472178208})()

class MockGuild:
    def __init__(self):
        self.id = 872042429472178208

class MockUser:
    def __init__(self):
        self.id = 123456789

async def test_winner_display():
    """Test the final winner display with AI artwork and rarity borders"""
    print("=== TESTING WINNER DISPLAY ===\n")
    
    # Initialize systems
    bot = MockBot()
    guild = MockGuild()
    user = MockUser()
    
    lootbox_system = LootboxSystem(bot)
    
    # Get Premium CARTEL Case
    premium_case = await lootbox_system.get_lootbox_config(guild.id, "Premium CARTEL Case")
    if not premium_case:
        print("❌ ERROR: Premium CARTEL Case not found!")
        return
    
    # Get all prizes
    prizes = await lootbox_system.get_lootbox_prizes(premium_case['id'])
    print(f"✅ Found {len(prizes)} prizes in Premium CARTEL Case")
    
    # Test with different rarities
    test_prizes = []
    for prize in prizes:
        if prize['rarity'] not in [p['rarity'] for p in test_prizes]:
            test_prizes.append(prize)
            if len(test_prizes) >= 3:  # Test 3 different rarities
                break
    
    for i, prize in enumerate(test_prizes):
        print(f"\n{i+1}. Testing winner display for: {prize['name']} ({prize['rarity']})")
        
        try:
            # Create final screenshot
            final_screenshot = await lootbox_system.create_final_screenshot(
                prizes[:10], 0.5, prize  # Use first 10 prizes for animation
            )
            
            # Save test screenshot
            screenshot_path = f"test_winner_{i+1}_{prize['rarity']}.png"
            with open(screenshot_path, 'wb') as f:
                f.write(final_screenshot)
            
            print(f"   ✅ Winner display generated: {screenshot_path}")
            
            # Check if AI artwork exists
            artwork_path = Path("generated_artwork") / str(guild.id) / str(premium_case['id']) / f"prize_{prize['id']}.png"
            if artwork_path.exists():
                print(f"   ✅ AI artwork exists: {artwork_path}")
            else:
                print(f"   ⚠️  AI artwork missing: {artwork_path}")
                
        except Exception as e:
            print(f"   ❌ ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n=== WINNER DISPLAY TEST COMPLETE ===")

if __name__ == "__main__":
    asyncio.run(test_winner_display())