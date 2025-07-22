#!/usr/bin/env python3
"""Test lootbox animation upload with enhanced image hosting"""

import asyncio
from utils.image_host import ImageHostManager
from utils.lootbox_system import LootboxSystem
from PIL import Image, ImageDraw
import io

async def test_lootbox_hosting():
    """Test lootbox system with enhanced image hosting"""
    print("=== Testing Lootbox with Enhanced Image Hosting ===\n")
    
    # Create a test GIF animation
    frames = []
    for i in range(5):
        img = Image.new('RGB', (400, 300), color=(i*50, 100, 200))
        draw = ImageDraw.Draw(img)
        draw.text((10, 10), f"Frame {i+1}/5", fill='white')
        frames.append(img)
    
    # Save as GIF
    buffer = io.BytesIO()
    frames[0].save(
        buffer,
        format='GIF',
        save_all=True,
        append_images=frames[1:],
        duration=100,
        loop=0
    )
    gif_bytes = buffer.getvalue()
    
    print(f"Created test GIF animation: {len(gif_bytes)} bytes")
    
    # Test image hosting manager
    host_manager = ImageHostManager()
    
    print("\n1. Testing direct lootbox animation upload...")
    url = await host_manager.upload_lootbox_animation(gif_bytes)
    if url:
        print(f"   ✅ Animation uploaded successfully: {url}")
        print(f"   📊 File size: {len(gif_bytes)} bytes")
        print(f"   🚀 Service used: Bunny.net CDN or Catbox.moe fallback")
    else:
        print("   ❌ Animation upload failed")
    
    print("\n2. Testing configuration...")
    config = host_manager.get_config_status()
    print(f"   • Bunny.net enabled: {config.get('bunny_enabled', False)}")
    print(f"   • Fallback service: {config.get('fallback_host', 'None')}")
    print(f"   • Ready for production: {'✅' if url else '❌'}")
    
    print("\n=== Lootbox Image Hosting Test Complete ===")

if __name__ == "__main__":
    asyncio.run(test_lootbox_hosting())