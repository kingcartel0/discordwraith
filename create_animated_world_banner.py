
#!/usr/bin/env python3
"""
Create Animated World Banner - Generate GIF with fading yellow dots
"""

import asyncio
import os
from utils.world_banner_animator import get_animated_world_banner

async def main():
    """Create and upload animated world banner"""
    print("🎬 Starting animated world banner creation...")
    
    try:
        animated_banner_url = await get_animated_world_banner()
        
        if animated_banner_url:
            print(f"✅ Animated world banner created successfully!")
            print(f"🔗 URL: {animated_banner_url}")
            print("\n📝 To use this in the city monitor:")
            print(f"Replace the embed.set_image() URL with: {animated_banner_url}")
        else:
            print("❌ Failed to create animated world banner")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
