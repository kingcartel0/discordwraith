
#!/usr/bin/env python3
"""
Force clear all bot caches to resolve caching issues
"""

import asyncio
import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def force_clear_all_caches():
    """Force clear all caches in the system"""
    try:
        # Import the lootbox system
        from utils.lootbox_system import LootboxSystem
        from utils.cache_manager import CacheManager
        from utils.comprehensive_ai_artwork import ComprehensiveAIArtwork
        
        print("🧹 FORCE CLEARING ALL CACHES...")
        
        # Create a mock bot object for the lootbox system
        class MockBot:
            pass
        
        mock_bot = MockBot()
        
        # Initialize systems
        lootbox_system = LootboxSystem(mock_bot)
        ai_artwork = ComprehensiveAIArtwork()
        
        print("✓ Systems initialized")
        
        # Force cache cleaning
        await lootbox_system.force_cache_clean()
        print("✓ Lootbox system cache cleared")
        
        # Clear AI artwork cache
        if hasattr(ai_artwork, 'artwork_cache'):
            ai_artwork.artwork_cache.clear()
            print("✓ AI artwork cache cleared")
        
        # Clear bot cache
        CacheManager.clear_bot_cache(mock_bot)
        print("✓ Bot cache cleared")
        
        # Clear embed cache
        CacheManager.clear_embed_cache()
        print("✓ Embed cache cleared")
        
        print("\n🎉 ALL CACHES CLEARED SUCCESSFULLY!")
        print("The bot should now use fresh data for all operations.")
        
    except Exception as e:
        print(f"❌ Error clearing caches: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_clear_all_caches())
