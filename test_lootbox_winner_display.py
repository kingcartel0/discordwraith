#!/usr/bin/env python3
"""
Test the winner display functionality
"""
import os
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
import asyncio
import io
from PIL import Image

async def main():
    # Create lootbox system
    lootbox_system = LootboxSystem(None)
    
    # Set guild ID
    lootbox_system.current_guild_id = 872042429472178208
    
    # Test prize data
    test_prize = {
        'id': 121,
        'name': 'VIP Access Role',
        'description': 'Exclusive VIP Discord Role',
        'rarity': 'epic',
        'prize_type': 'role',
        'prize_value': {'role_name': 'VIP Member'}
    }
    
    try:
        print("Testing final screenshot generation...")
        
        # Test the final screenshot method
        final_screenshot = await lootbox_system.create_final_screenshot(
            reel_items=[],
            final_offset=0.0,
            final_prize=test_prize
        )
        
        if final_screenshot:
            print(f"✓ Final screenshot generated successfully! Size: {len(final_screenshot)} bytes")
            
            # Test if it's a valid image
            try:
                img = Image.open(io.BytesIO(final_screenshot))
                print(f"✓ Valid image! Size: {img.size}, Mode: {img.mode}")
            except Exception as img_error:
                print(f"✗ Invalid image data: {img_error}")
        else:
            print("✗ No final screenshot data returned")
            
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())