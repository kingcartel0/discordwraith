#!/usr/bin/env python3
"""
Test script to verify Premium CARTEL Case fixes
"""

import os
import asyncio
import psycopg2
from utils.lootbox_system import LootboxSystem
from utils.prize_card_generator import PrizeCardGenerator
from PIL import Image
import io

class MockBot:
    pass

async def test_premium_cartel_case():
    """Test the Premium CARTEL Case functionality"""
    
    # Initialize lootbox system
    bot = MockBot()
    lootbox_system = LootboxSystem(bot)
    
    # Get Premium CARTEL Case
    premium_case = await lootbox_system.get_lootbox_config(872042429472178208, "Premium CARTEL Case")
    
    if not premium_case:
        print("❌ Premium CARTEL Case not found")
        return False
        
    print(f"✅ Found Premium CARTEL Case: {premium_case['name']}")
    print(f"   Cost: {premium_case['cost_amount']} {premium_case['cost_currency']}")
    print(f"   Daily limit: {premium_case['max_daily_opens']}")
    
    # Get prizes
    prizes = await lootbox_system.get_lootbox_prizes(premium_case['id'])
    print(f"✅ Found {len(prizes)} prizes in Premium CARTEL Case")
    
    # Check AI artwork for each prize
    artwork_count = 0
    for prize in prizes:
        artwork_paths = [
            f"generated_artwork/872042429472178208/3/prize_{prize['id']}.png",
            f"generated_artwork/prize_{prize['id']}.png",
            prize.get('artwork_path', '')
        ]
        
        for artwork_path in artwork_paths:
            if artwork_path and os.path.exists(artwork_path):
                artwork_count += 1
                print(f"   ✅ {prize['name']} ({prize['rarity']}) - Has AI artwork: {artwork_path}")
                break
        else:
            print(f"   ❌ {prize['name']} ({prize['rarity']}) - No AI artwork found")
    
    print(f"✅ {artwork_count}/{len(prizes)} prizes have AI artwork")
    
    # Test prize card generation
    card_generator = PrizeCardGenerator()
    
    # Test with a prize that has AI artwork
    test_prize = prizes[0]  # First prize
    print(f"\n=== Testing prize card generation for {test_prize['name']} ===")
    
    try:
        card_image = card_generator.create_prize_card(test_prize, "Discord")
        
        if card_image:
            # Save test card
            test_card_path = f"test_card_{test_prize['id']}.png"
            card_image.save(test_card_path)
            print(f"✅ Generated prize card: {test_card_path}")
            
            # Check image dimensions
            print(f"   Card dimensions: {card_image.size}")
            print(f"   Card mode: {card_image.mode}")
            
        else:
            print("❌ Failed to generate prize card")
            return False
            
    except Exception as e:
        print(f"❌ Error generating prize card: {e}")
        return False
    
    # Test winner screenshot generation
    print(f"\n=== Testing winner display generation ===")
    
    try:
        # Create a mock winner screenshot using the correct method
        reel_items = [test_prize] * 5  # Mock reel items
        final_offset = 0.0
        winner_screenshot = await lootbox_system.create_final_screenshot(
            reel_items, final_offset, test_prize
        )
        
        if winner_screenshot:
            # Save test winner screenshot
            winner_image = Image.open(io.BytesIO(winner_screenshot))
            winner_path = f"test_winner_{test_prize['id']}.png"
            winner_image.save(winner_path)
            print(f"✅ Generated winner screenshot: {winner_path}")
            print(f"   Screenshot dimensions: {winner_image.size}")
            print(f"   Screenshot mode: {winner_image.mode}")
        else:
            print("❌ Failed to generate winner screenshot")
            return False
            
    except Exception as e:
        print(f"❌ Error generating winner screenshot: {e}")
        return False
    
    print("\n=== ALL TESTS PASSED ===")
    return True

if __name__ == "__main__":
    success = asyncio.run(test_premium_cartel_case())
    if success:
        print("\n🎉 Premium CARTEL Case is working correctly!")
    else:
        print("\n💥 Premium CARTEL Case has issues!")