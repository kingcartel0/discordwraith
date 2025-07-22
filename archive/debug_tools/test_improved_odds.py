#!/usr/bin/env python3
"""
Test script to verify improved lootbox odds are working correctly
"""

import asyncio
import random
from utils.lootbox_system import LootboxSystem
from collections import defaultdict

class MockBot:
    def __init__(self):
        pass

async def test_improved_odds():
    """Test the improved lootbox odds distribution"""
    print("🎲 Testing Improved Lootbox Odds Distribution")
    print("=" * 50)
    
    # Create mock bot and lootbox system
    bot = MockBot()
    lootbox_system = LootboxSystem(bot)
    
    # Test lootbox ID (assuming it exists from previous tests)
    test_lootbox_id = 16
    
    # Test parameters
    test_iterations = 1000
    results = defaultdict(int)
    
    print(f"Running {test_iterations} prize selections...")
    print()
    
    # Run test iterations
    for i in range(test_iterations):
        if i % 100 == 0:
            print(f"Progress: {i}/{test_iterations}")
        
        # Select prize without user-specific modifications
        prize = await lootbox_system.select_prize(test_lootbox_id)
        if prize:
            results[prize['rarity']] += 1
    
    print(f"\nCompleted {test_iterations} iterations")
    print("\n🎯 RESULTS:")
    print("=" * 50)
    
    # Expected vs actual comparison (Updated to new generous odds)
    expected_odds = {
        'common': 40.0,
        'uncommon': 30.0,
        'rare': 18.0,
        'epic': 7.0,
        'legendary': 4.0,
        'mythic': 1.0
    }
    
    print("Rarity".ljust(12) + "Expected %".ljust(12) + "Actual %".ljust(12) + "Count".ljust(8) + "Status")
    print("-" * 60)
    
    for rarity in ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']:
        count = results[rarity]
        actual_percent = (count / test_iterations) * 100
        expected_percent = expected_odds[rarity]
        
        # Calculate variance (within 2% is good)
        variance = abs(actual_percent - expected_percent)
        status = "✓ GOOD" if variance <= 3.0 else "⚠ CHECK"
        
        print(f"{rarity.ljust(12)}{expected_percent:.1f}%".ljust(12) + 
              f"{actual_percent:.1f}%".ljust(12) + 
              f"{count}".ljust(8) + status)
    
    print("\n🔥 LEGENDARY+ SUMMARY:")
    print("=" * 30)
    legendary_count = results['legendary']
    mythic_count = results['mythic']
    high_tier_count = legendary_count + mythic_count
    high_tier_percent = (high_tier_count / test_iterations) * 100
    
    print(f"Legendary: {legendary_count} ({(legendary_count/test_iterations)*100:.1f}%)")
    print(f"Mythic: {mythic_count} ({(mythic_count/test_iterations)*100:.1f}%)")
    print(f"Total High-Tier: {high_tier_count} ({high_tier_percent:.1f}%)")
    print(f"Expected High-Tier: {expected_odds['legendary'] + expected_odds['mythic']:.1f}%")
    
    # Show improvement
    old_legendary_chance = 0.9
    old_mythic_chance = 0.1
    old_high_tier = old_legendary_chance + old_mythic_chance
    new_high_tier = expected_odds['legendary'] + expected_odds['mythic']
    
    print(f"\n📈 IMPROVEMENT:")
    print(f"Old high-tier chance: {old_high_tier}%")
    print(f"New high-tier chance: {new_high_tier}%")
    print(f"Improvement: {new_high_tier - old_high_tier:.1f}% ({((new_high_tier / old_high_tier) - 1) * 100:.0f}% increase)")
    
    print("\n✅ Test completed!")

if __name__ == "__main__":
    asyncio.run(test_improved_odds())