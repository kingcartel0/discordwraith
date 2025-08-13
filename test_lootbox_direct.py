#!/usr/bin/env python3
"""
Direct test of lootbox system to verify functionality
"""
import asyncio
import os
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem

async def test_lootbox_system():
    """Test lootbox system directly"""
    print("🔍 Testing lootbox system directly...")
    
    # Create mock bot object
    class MockBot:
        pass
    
    bot = MockBot()
    lootbox_system = LootboxSystem(bot)
    
    guild_id = 872042429472178208
    lootbox_name = "Noble/Patron Case"
    
    print(f"🎯 Testing lootbox lookup: '{lootbox_name}'")
    
    # Test get_lootbox_config
    config = await lootbox_system.get_lootbox_config(guild_id, lootbox_name)
    print(f"📦 Config result: {config}")
    
    if config:
        lootbox_id = config['id']
        print(f"🆔 Found lootbox ID: {lootbox_id}")
        
        # Test get_lootbox_prizes
        prizes = await lootbox_system.get_lootbox_prizes(lootbox_id)
        print(f"🎁 Prizes found: {len(prizes) if prizes else 0}")
        
        if prizes:
            print("🎯 Prize details:")
            for i, prize in enumerate(prizes[:5]):  # Show first 5
                print(f"  {i+1}. {prize['name']} ({prize['rarity']})")
            
            # Test rarity breakdown
            rarity_counts = {}
            for prize in prizes:
                rarity = prize['rarity']
                rarity_counts[rarity] = rarity_counts.get(rarity, 0) + 1
            
            print(f"📊 Rarity breakdown: {rarity_counts}")
            
            # Test rarity system
            print("🌟 Rarity system:")
            for rarity in ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']:
                if rarity in rarity_counts:
                    rarity_info = lootbox_system.rarities[rarity]
                    emoji = rarity_info.get('emoji', '⭐')
                    count = rarity_counts[rarity]
                    chance = rarity_info['chance']
                    print(f"  {emoji} {rarity_info['name']}: {count} prizes ({chance}% drop rate)")
        else:
            print("❌ No prizes found!")
    else:
        print("❌ Lootbox config not found!")

if __name__ == "__main__":
    asyncio.run(test_lootbox_system())