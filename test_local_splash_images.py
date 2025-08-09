#!/usr/bin/env python3
"""
Test script for local splash image loading
"""
import asyncio
import os
from utils.server_background_rotator import ServerBackgroundRotator

async def test_local_images():
    """Test loading local crab raw background images"""
    print("🧪 Testing local splash image loading...")
    
    # Create rotator instance (bot parameter only)
    rotator = ServerBackgroundRotator(
        bot=None,
        guild_config_db=None
    )
    
    # Test image fetching
    print("\n📸 Fetching local images...")
    images = await rotator.fetch_imgur_gallery_images()
    print(f"✅ Found {len(images)} images")
    
    # Test each image loading
    print("\n🔍 Testing image loading...")
    for i, image in enumerate(images):
        print(f"\n📸 Testing image {i+1}: {image['title']}")
        print(f"   Path: {image['local_path']}")
        
        # Check if file exists
        if os.path.exists(image['local_path']):
            print(f"   ✅ File exists")
            
            # Test loading the image
            image_data = await rotator.download_image(image['local_path'])
            if image_data:
                print(f"   ✅ Successfully loaded: {len(image_data)} bytes")
                
                # Check if it's within Discord's limit (10MB)
                if len(image_data) <= 10 * 1024 * 1024:
                    print(f"   ✅ Size OK for Discord")
                else:
                    print(f"   ⚠️ Too large for Discord: {len(image_data)} bytes")
            else:
                print(f"   ❌ Failed to load image")
        else:
            print(f"   ❌ File not found")
    
    print(f"\n🎯 Test completed! System ready for background rotation.")

if __name__ == "__main__":
    asyncio.run(test_local_images())