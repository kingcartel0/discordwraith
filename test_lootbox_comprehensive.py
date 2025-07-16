#!/usr/bin/env python3
"""
Comprehensive test to verify all lootbox functionality
"""

import asyncio
import sqlite3
import json
import os
from PIL import Image, ImageDraw
import io

class MockBot:
    def __init__(self):
        self.user_id = 123456789
        self.guilds = []

class MockGuild:
    def __init__(self):
        self.id = 872042429472178208
        self.name = "Test Guild"
        self.banner = None

class MockUser:
    def __init__(self):
        self.id = 123456789
        self.mention = "<@123456789>"
        self.guild = MockGuild()

async def test_lootbox_system():
    """Test the entire lootbox system"""
    print("=== COMPREHENSIVE LOOTBOX SYSTEM TEST ===\n")
    
    # Import required modules
    from utils.lootbox_system import LootboxSystem
    from utils.currency_config import CurrencyConfig
    
    # Create mock bot
    mock_bot = MockBot()
    
    # Initialize systems
    currency_config = CurrencyConfig()
    lootbox_system = LootboxSystem(mock_bot)
    
    # Test 1: Get Premium CARTEL Case
    print("1. Testing lootbox retrieval...")
    lootbox_config = await lootbox_system.get_lootbox_config(872042429472178208, "Premium CARTEL Case")
    if lootbox_config:
        print(f"✅ Found lootbox: {lootbox_config['name']}")
        print(f"   ID: {lootbox_config['id']}")
        print(f"   Cost: {lootbox_config['cost_amount']} {lootbox_config['cost_currency']}")
        print(f"   Daily limit: {lootbox_config['max_daily_opens']}")
    else:
        print("❌ Premium CARTEL Case not found")
        return False
    
    # Test 2: Get all prizes
    print("\n2. Testing prize retrieval...")
    prizes = await lootbox_system.get_lootbox_prizes(lootbox_config['id'])
    print(f"✅ Found {len(prizes)} prizes")
    
    # Check for AI artwork
    ai_artwork_count = 0
    for prize in prizes:
        ai_artwork_paths = [
            f"generated_artwork/872042429472178208/3/prize_{prize['id']}.png",
            f"generated_artwork/prize_{prize['id']}.png"
        ]
        
        has_artwork = False
        for path in ai_artwork_paths:
            if os.path.exists(path):
                has_artwork = True
                ai_artwork_count += 1
                break
        
        status = "✅" if has_artwork else "❌"
        print(f"   {status} {prize['name']} ({prize['rarity']}) - Artwork: {has_artwork}")
    
    print(f"\n   Total prizes with AI artwork: {ai_artwork_count}/{len(prizes)}")
    
    # Test 3: Test prize selection
    print("\n3. Testing prize selection...")
    test_prize = await lootbox_system.select_prize(lootbox_config['id'])
    if test_prize:
        print(f"✅ Selected prize: {test_prize['name']} ({test_prize['rarity']})")
        print(f"   Prize ID: {test_prize['id']}")
        print(f"   Prize type: {test_prize['prize_type']}")
        print(f"   Description: {test_prize['description']}")
    else:
        print("❌ Failed to select prize")
        return False
    
    # Test 4: Test AI artwork loading in prize card
    print("\n4. Testing prize card generation...")
    try:
        from utils.prize_card_generator import PrizeCardGenerator
        
        card_generator = PrizeCardGenerator()
        card = card_generator.create_prize_card(test_prize)
        
        # Save test card
        test_card_path = f"test_card_{test_prize['id']}.png"
        card.save(test_card_path)
        print(f"✅ Generated prize card: {test_card_path}")
        print(f"   Card dimensions: {card.size}")
        print(f"   Card mode: {card.mode}")
    except Exception as e:
        print(f"❌ Error generating prize card: {e}")
        return False
    
    # Test 5: Test animation frame generation
    print("\n5. Testing animation frame generation...")
    try:
        # Create mock reel items
        reel_items = prizes[:10]  # Use first 10 prizes
        
        # Test single frame generation
        frame = await lootbox_system.create_reel_frame(reel_items, 0.0, 0.5)
        if frame:
            # Save test frame
            frame_image = Image.open(io.BytesIO(frame))
            frame_path = f"test_frame.png"
            frame_image.save(frame_path)
            print(f"✅ Generated animation frame: {frame_path}")
            print(f"   Frame dimensions: {frame_image.size}")
            print(f"   Frame mode: {frame_image.mode}")
        else:
            print("❌ Failed to generate animation frame")
            return False
    except Exception as e:
        print(f"❌ Error generating animation frame: {e}")
        return False
    
    # Test 6: Test final screenshot generation
    print("\n6. Testing final screenshot generation...")
    try:
        # Set guild ID for banner loading
        lootbox_system.current_guild_id = 872042429472178208
        
        # Generate final screenshot
        reel_items = [test_prize] * 5  # Mock reel items
        final_screenshot = await lootbox_system.create_final_screenshot(reel_items, 0.0, test_prize)
        
        if final_screenshot:
            # Save test screenshot
            screenshot_image = Image.open(io.BytesIO(final_screenshot))
            screenshot_path = f"test_screenshot_{test_prize['id']}.png"
            screenshot_image.save(screenshot_path)
            print(f"✅ Generated final screenshot: {screenshot_path}")
            print(f"   Screenshot dimensions: {screenshot_image.size}")
            print(f"   Screenshot mode: {screenshot_image.mode}")
        else:
            print("❌ Failed to generate final screenshot")
            return False
    except Exception as e:
        print(f"❌ Error generating final screenshot: {e}")
        return False
    
    # Test 7: Test complete animation system
    print("\n7. Testing complete animation system...")
    try:
        # Generate spinning animation
        frames, final_screenshot = await lootbox_system.generate_spinning_animation(
            872042429472178208, lootbox_config, test_prize, prizes[:20]
        )
        
        if frames and final_screenshot:
            print(f"✅ Generated {len(frames)} animation frames")
            print(f"   Final screenshot size: {len(final_screenshot)} bytes")
            
            # Save first and last frames for comparison
            if len(frames) > 0:
                first_frame = Image.open(io.BytesIO(frames[0]))
                first_frame.save(f"test_first_frame.png")
                print(f"   First frame saved: test_first_frame.png")
            
            if len(frames) > 1:
                last_frame = Image.open(io.BytesIO(frames[-1]))
                last_frame.save(f"test_last_frame.png")
                print(f"   Last frame saved: test_last_frame.png")
        else:
            print("❌ Failed to generate animation frames")
            return False
    except Exception as e:
        print(f"❌ Error generating animation: {e}")
        return False
    
    print("\n=== ALL TESTS COMPLETED SUCCESSFULLY ===")
    print("\n🎉 Premium CARTEL Case lootbox system is fully functional!")
    print(f"   - {len(prizes)} prizes configured")
    print(f"   - {ai_artwork_count} AI artworks loaded")
    print("   - Prize selection working")
    print("   - Card generation working")
    print("   - Animation system working")
    print("   - Final screenshot working")
    
    return True

if __name__ == "__main__":
    asyncio.run(test_lootbox_system())