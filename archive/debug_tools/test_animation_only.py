#!/usr/bin/env python3
"""Test just the animation generation without lootbox opening."""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.lootbox_system import LootboxSystem

async def test_animation_only():
    """Test animation generation only."""
    print("🎯 Testing animation generation with fixed borders and centering...")
    
    # Initialize systems
    lootbox_system = LootboxSystem()
    
    # Test data
    test_guild_id = 872042429472178208
    test_user_id = 1361945247331913850
    test_lootbox_id = 1
    
    try:
        # Get prizes directly from database
        prizes = await lootbox_system.get_lootbox_prizes(test_lootbox_id)
        if not prizes:
            print("❌ No prizes found for lootbox")
            return
            
        print(f"✅ Found {len(prizes)} prizes for animation")
        
        # Select a winning prize (just pick first one for test)
        winning_prize = prizes[0]
        print(f"🎯 Selected winning prize: {winning_prize['name']}")
        
        # Create animation frames
        print("🎬 Generating animation frames...")
        frames = []
        for i in range(50):  # 50 frames for animation
            progress = i / 49.0  # 0 to 1
            frame = await lootbox_system.create_frame(prizes, winning_prize, progress, test_guild_id)
            frames.append(frame)
            
        print(f"✅ Generated {len(frames)} animation frames")
        
        # Create GIF
        print("🎥 Creating animated GIF...")
        gif_bytes = await lootbox_system.create_animated_gif(frames)
        
        if gif_bytes:
            # Save to file for testing
            with open('test_animation_fixed.gif', 'wb') as f:
                f.write(gif_bytes)
            print(f"✅ Animation saved as test_animation_fixed.gif ({len(gif_bytes)} bytes)")
            print("🎯 Check the GIF to verify:")
            print("   - Cards have proper rarity-colored borders")
            print("   - Winning card aligns perfectly with yellow center line")
            print("   - Animation pauses on winning card for 3 seconds")
        else:
            print("❌ Failed to create GIF")
            
    except Exception as e:
        print(f"❌ Error testing animation: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_animation_only())