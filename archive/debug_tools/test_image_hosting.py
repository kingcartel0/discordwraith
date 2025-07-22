#!/usr/bin/env python3
"""Test script to verify image hosting services are working"""

import asyncio
import os
from utils.image_host import ImageHostManager
from PIL import Image, ImageDraw
import io

async def test_image_hosting():
    """Test all available image hosting services"""
    print("=== Testing Image Hosting Services ===\n")
    
    # Create a simple test image
    test_image = Image.new('RGB', (400, 300), color='red')
    draw = ImageDraw.Draw(test_image)
    draw.text((10, 10), "Test Image for Lootbox System", fill='white')
    
    # Convert to bytes
    buffer = io.BytesIO()
    test_image.save(buffer, format='PNG')
    test_bytes = buffer.getvalue()
    
    print(f"Created test image: {len(test_bytes)} bytes")
    
    # Initialize image host manager
    host_manager = ImageHostManager()
    
    # Test Bunny.net CDN
    print("\n1. Testing Bunny.net CDN...")
    if host_manager.enabled:
        url = await host_manager.upload_to_bunny(test_bytes, "test_bunny.png")
        if url:
            print(f"   ✅ Bunny.net: {url}")
        else:
            print("   ❌ Bunny.net: Failed")
    else:
        print("   ⚠️  Bunny.net: Not configured")
    
    # Test Imgur
    print("\n2. Testing Imgur...")
    if host_manager.imgur_client_id:
        url = await host_manager.upload_to_imgur(test_bytes, "test_imgur.png")
        if url:
            print(f"   ✅ Imgur: {url}")
        else:
            print("   ❌ Imgur: Failed")
    else:
        print("   ⚠️  Imgur: No Client ID configured")
    
    # Test Catbox.moe
    print("\n3. Testing Catbox.moe (Free)...")
    url = await host_manager.upload_to_catbox(test_bytes, "test_catbox.png")
    if url:
        print(f"   ✅ Catbox.moe: {url}")
    else:
        print("   ❌ Catbox.moe: Failed")
    
    # Test main upload function
    print("\n4. Testing main upload function...")
    url = await host_manager.upload_image(test_bytes, "test_main.png")
    if url:
        print(f"   ✅ Main upload: {url}")
    else:
        print("   ❌ Main upload: Failed")
    
    # Show configuration
    print("\n=== Configuration Status ===")
    config = host_manager.get_config_status()
    for key, value in config.items():
        status = "✅" if value else "❌"
        print(f"{status} {key}: {value}")
    
    print("\n=== Test Complete ===")

if __name__ == "__main__":
    asyncio.run(test_image_hosting())