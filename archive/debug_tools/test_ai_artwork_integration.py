#!/usr/bin/env python3
"""
Test script to verify AI artwork integration in lootbox animation system
"""

import asyncio
import os
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
from utils.ai_art_generator import ai_art_generator
from PIL import Image
import io
import sqlite3

class MockBot:
    pass

async def test_ai_artwork_integration():
    """Test AI artwork generation and integration with lootbox animation system"""
    
    print("🎨 Testing AI artwork integration with lootbox animation system...")
    
    # Initialize lootbox system
    bot = MockBot()
    lootbox_system = LootboxSystem(bot)
    
    # Test parameters
    guild_id = 872042429472178208
    lootbox_id = 1  # Test lootbox with 312 prizes
    
    # Get lootbox configuration
    lootbox_config = await lootbox_system.get_lootbox_config_by_id(lootbox_id)
    if not lootbox_config:
        print("❌ Test lootbox not found")
        return
    
    print(f"✅ Found lootbox: {lootbox_config['name']}")
    
    # Get prizes
    prizes = await lootbox_system.get_lootbox_prizes(lootbox_id)
    if not prizes:
        print("❌ No prizes found")
        return
    
    print(f"✅ Found {len(prizes)} prizes")
    
    # Test AI artwork generation for a few prizes
    test_prize_count = 3
    print(f"\n🎯 Testing AI artwork generation for {test_prize_count} prizes...")
    
    generated_count = 0
    for i, prize in enumerate(prizes[:test_prize_count]):
        print(f"\n🎨 Generating artwork for prize {i+1}: {prize['name']}")
        
        # Generate AI artwork
        artwork_path = f"generated_artwork/prize_{prize['id']}.png"
        
        # Skip if artwork already exists
        if os.path.exists(artwork_path):
            print(f"  ✅ Artwork already exists: {artwork_path}")
            generated_count += 1
            continue
        
        try:
            # Generate artwork using the AI art generator
            artwork_image = await ai_art_generator.generate_prize_artwork(
                prize['name'],
                prize['description'],
                prize['rarity']
            )
            
            if artwork_image:
                # Save artwork as PNG
                os.makedirs("generated_artwork", exist_ok=True)
                artwork_image.save(artwork_path, 'PNG')
                
                print(f"  ✅ Generated artwork: {artwork_path}")
                generated_count += 1
            else:
                print(f"  ❌ Failed to generate artwork for {prize['name']}")
                
        except Exception as e:
            print(f"  ❌ Error generating artwork: {e}")
    
    print(f"\n📊 Generated {generated_count}/{test_prize_count} AI artworks")
    
    # Test animation frame generation with AI artwork
    print("\n🎬 Testing animation frame generation with AI artwork...")
    
    # Select a prize with AI artwork
    test_prize = None
    for prize in prizes[:test_prize_count]:
        artwork_path = f"generated_artwork/prize_{prize['id']}.png"
        if os.path.exists(artwork_path):
            test_prize = prize
            break
    
    if test_prize:
        print(f"🎯 Testing animation with prize: {test_prize['name']}")
        
        try:
            # Generate animation frames
            frames, final_screenshot = await lootbox_system.generate_spinning_animation(
                guild_id, lootbox_config, test_prize, prizes[:50]  # Use first 50 prizes for testing
            )
            
            if frames:
                print(f"  ✅ Generated {len(frames)} animation frames")
                
                # Save first frame for verification
                test_frame_path = "test_animation_frame.png"
                with open(test_frame_path, 'wb') as f:
                    f.write(frames[0])
                print(f"  ✅ Saved test frame: {test_frame_path}")
                
                # Save final screenshot
                if final_screenshot:
                    screenshot_path = "test_final_screenshot.png"
                    with open(screenshot_path, 'wb') as f:
                        f.write(final_screenshot)
                    print(f"  ✅ Saved final screenshot: {screenshot_path}")
                
                print("  ✅ Animation system working with AI artwork!")
            else:
                print("  ❌ Failed to generate animation frames")
                
        except Exception as e:
            print(f"  ❌ Error generating animation: {e}")
    else:
        print("  ⚠️  No prize with AI artwork found for animation test")
    
    # Test prize card generation with AI artwork
    print("\n🃏 Testing prize card generation with AI artwork...")
    
    if test_prize:
        try:
            # Import prize card generator
            from utils.prize_card_generator import PrizeCardGenerator
            
            card_generator = PrizeCardGenerator()
            
            # Generate prize card
            card_data = await card_generator.create_single_card(
                test_prize, lootbox_config
            )
            
            if card_data:
                card_path = "test_prize_card.png"
                with open(card_path, 'wb') as f:
                    f.write(card_data)
                print(f"  ✅ Generated prize card: {card_path}")
            else:
                print("  ❌ Failed to generate prize card")
                
        except Exception as e:
            print(f"  ❌ Error generating prize card: {e}")
    
    print("\n🎉 AI artwork integration testing completed!")
    print("\nNext steps:")
    print("1. Check generated files for visual quality")
    print("2. Test lootbox opening in Discord to verify animation")
    print("3. Generate more AI artwork using batch generator")

if __name__ == "__main__":
    asyncio.run(test_ai_artwork_integration())