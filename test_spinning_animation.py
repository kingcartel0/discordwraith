#!/usr/bin/env python3
"""Test script to verify spinning animation system is working correctly"""

import asyncio
import sqlite3
import os
import sys
from PIL import Image
import io

# Add the parent directory to path so we can import utils
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.lootbox_system import LootboxSystem
from utils.ai_art_generator import AIArtGenerator

async def test_spinning_animation():
    """Test the complete spinning animation system"""
    print("🎰 Testing Spinning Animation System")
    print("=" * 50)
    
    # Initialize systems
    lootbox_system = LootboxSystem(None)
    ai_art_generator = AIArtGenerator()
    
    # Test guild ID
    guild_id = 872042429472178208
    
    # Get test lootbox
    print("\n1. Getting test lootbox...")
    try:
        # Try different lootbox names
        lootbox_names = ["Test Lootbox", "Premium CARTEL Case", "Quick Test Box"]
        lootbox_config = None
        
        for name in lootbox_names:
            lootbox_config = await lootbox_system.get_lootbox_config(guild_id, name)
            if lootbox_config:
                break
        
        if not lootbox_config:
            print("❌ No test lootbox found! Please create one with /lootbox manage")
            return False
        
        print(f"✅ Found lootbox: {lootbox_config['name']}")
        
        # Get prizes
        prizes = await lootbox_system.get_lootbox_prizes(lootbox_config['id'])
        print(f"✅ Found {len(prizes)} prizes")
        
        if len(prizes) == 0:
            print("❌ No prizes found! Please add some prizes first")
            return False
        
    except Exception as e:
        print(f"❌ Error getting lootbox: {e}")
        return False
    
    # Test AI artwork generation for first prize
    print("\n2. Testing AI artwork generation...")
    test_prize = prizes[0]
    artwork_path = f"generated_artwork/prize_{test_prize['id']}.png"
    
    if not os.path.exists(artwork_path):
        print(f"⚠️  No AI artwork found for prize {test_prize['name']}, generating...")
        try:
            artwork = await ai_art_generator.generate_prize_artwork(
                test_prize['name'],
                test_prize['description'],
                test_prize['rarity']
            )
            if artwork:
                os.makedirs("generated_artwork", exist_ok=True)
                artwork.save(artwork_path, 'PNG')
                print(f"✅ Generated AI artwork: {artwork_path}")
            else:
                print("❌ Failed to generate AI artwork")
                return False
        except Exception as e:
            print(f"❌ Error generating AI artwork: {e}")
            return False
    else:
        print(f"✅ AI artwork already exists: {artwork_path}")
    
    # Test spinning animation generation
    print("\n3. Testing spinning animation generation...")
    try:
        frames, animated_gif = await lootbox_system.generate_spinning_animation(
            guild_id, lootbox_config, test_prize, prizes[:20]
        )
        
        if not frames:
            print("❌ No animation frames generated")
            return False
        
        print(f"✅ Generated {len(frames)} animation frames")
        
        if not animated_gif:
            print("❌ No animated GIF generated")
            return False
        
        gif_size = len(animated_gif)
        print(f"✅ Generated animated GIF: {gif_size/1024/1024:.1f}MB")
        
        # Save test files
        test_frame_path = "test_spinning_frame.png"
        with open(test_frame_path, 'wb') as f:
            f.write(frames[0])
        print(f"✅ Saved test frame: {test_frame_path}")
        
        test_gif_path = "test_spinning_animation.gif"
        with open(test_gif_path, 'wb') as f:
            f.write(animated_gif)
        print(f"✅ Saved test GIF: {test_gif_path}")
        
    except Exception as e:
        print(f"❌ Error generating spinning animation: {e}")
        return False
    
    # Test AI artwork cropping
    print("\n4. Testing AI artwork cropping...")
    try:
        # Load the AI artwork
        artwork = Image.open(artwork_path)
        print(f"✅ Loaded AI artwork: {artwork.size}")
        
        # Test cropping for different card sizes
        card_sizes = [
            (280, 420),  # Winner card size
            (180, 200),  # Animation reel size
            (400, 600),  # Full card size
        ]
        
        for i, (width, height) in enumerate(card_sizes):
            cropped = lootbox_system.crop_artwork_for_card(artwork, width, height)
            crop_path = f"test_cropped_{width}x{height}.png"
            cropped.save(crop_path)
            print(f"✅ Cropped artwork for {width}x{height}: {crop_path}")
        
    except Exception as e:
        print(f"❌ Error testing artwork cropping: {e}")
        return False
    
    # Test complete lootbox opening
    print("\n5. Testing complete lootbox opening...")
    try:
        result = await lootbox_system.open_lootbox(
            123456789,  # Test user ID
            guild_id,
            lootbox_config['id']
        )
        
        if not result:
            print("❌ Lootbox opening failed")
            return False
        
        print(f"✅ Lootbox opened successfully")
        print(f"  Prize: {result['prize']['name']}")
        print(f"  Rarity: {result['prize']['rarity']}")
        print(f"  Animation GIF: {'✅' if result.get('animation_gif') else '❌'}")
        
        if result.get('animation_gif'):
            gif_size = len(result['animation_gif'])
            print(f"  GIF Size: {gif_size/1024/1024:.1f}MB")
            
            # Save the opening result GIF
            result_gif_path = "test_lootbox_opening.gif"
            with open(result_gif_path, 'wb') as f:
                f.write(result['animation_gif'])
            print(f"✅ Saved opening result GIF: {result_gif_path}")
        
    except Exception as e:
        print(f"❌ Error testing lootbox opening: {e}")
        return False
    
    print("\n🎉 All tests passed!")
    print("=" * 50)
    print("✅ Spinning animation system is working correctly")
    print("✅ AI artwork cropping is working correctly")
    print("✅ Animated GIF generation is working correctly")
    print("✅ Complete lootbox opening workflow is working correctly")
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_spinning_animation())
    sys.exit(0 if success else 1)