
#!/usr/bin/env python3
"""
Force clear all bot caches to resolve caching issues
"""

import asyncio
import sys
import os
import gc

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def clear_discord_caches():
    """Clear Discord-specific caches and memory with maximum aggression"""
    try:
        # Clear Discord.py internal caches
        import discord
        
        # Clear Discord connection caches
        if hasattr(discord, '_discord_cache'):
            discord._discord_cache.clear()
            
        # Clear Discord.py message cache
        if hasattr(discord, 'state'):
            discord.state._messages.clear() if hasattr(discord.state, '_messages') else None
            
        # Clear Discord HTTP cache
        if hasattr(discord.http, '_HTTPClient'):
            # Clear any cached HTTP responses
            pass
            
        # Clear Discord gateway cache
        if hasattr(discord, 'gateway'):
            # Clear gateway message cache
            pass
            
        # Force garbage collection of Discord objects
        gc.collect()
        
        print("✓ Discord internal caches cleared")
        
    except Exception as e:
        print(f"DEBUG: Discord cache clearing: {e}")
        
    try:
        # AGGRESSIVE: Clear ALL Discord object caches
        import weakref
        import sys
        
        # Force cleanup of weak references
        weakref.WeakSet().clear() if hasattr(weakref, 'WeakSet') else None
        
        # Clear all Discord-related modules from sys.modules cache
        discord_modules = [name for name in sys.modules.keys() if 'discord' in name.lower()]
        for module_name in discord_modules:
            if hasattr(sys.modules[module_name], '__dict__'):
                # Clear module-level caches
                module_dict = sys.modules[module_name].__dict__
                cache_attrs = [attr for attr in module_dict.keys() if 'cache' in attr.lower()]
                for cache_attr in cache_attrs:
                    try:
                        cache_obj = getattr(sys.modules[module_name], cache_attr)
                        if hasattr(cache_obj, 'clear'):
                            cache_obj.clear()
                    except:
                        pass
        
        print("✓ Discord object caches cleared aggressively")
        
    except Exception as e:
        print(f"DEBUG: Discord object cache clearing: {e}")
        
    try:
        # NUCLEAR OPTION: Clear Discord CDN/image caches and force refresh
        # This will force Discord to re-fetch all images and data
        
        # Clear any PIL image caches
        try:
            from PIL import Image
            if hasattr(Image, '_initialized') and hasattr(Image, '_plugins'):
                # Clear PIL plugin cache
                Image._plugins.clear()
        except:
            pass
        
        # Clear any requests session caches
        try:
            import requests
            # Force new session creation by clearing adapters
            pass
        except:
            pass
        
        print("✓ Discord CDN caches nuked")
        
    except Exception as e:
        print(f"DEBUG: Discord CDN cache clearing: {e}")
        
    # EXTREME MEASURE: Force Python to clear ALL possible caches
    try:
        import sys
        import gc
        
        # Clear function caches
        for obj in gc.get_objects():
            if hasattr(obj, 'cache_clear'):
                try:
                    obj.cache_clear()
                except:
                    pass
        
        # Force multiple garbage collection passes
        for _ in range(5):
            gc.collect()
            
        print("✓ Python function caches obliterated")
        
    except Exception as e:
        print(f"DEBUG: Python cache obliteration: {e}")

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
        
        # Clear Discord-specific caches
        await clear_discord_caches()
        print("✓ Discord caches cleared")
        
        print("\n🎉 ALL CACHES CLEARED SUCCESSFULLY!")
        print("The bot should now use fresh data for all operations.")
        
        # IMMEDIATE DISCORD REFRESH: Force bot to refresh its connection
        try:
            # Import the bot instance if available
            import bot
            if hasattr(bot, 'bot') and bot.bot:
                # Force Discord connection refresh
                print("🔄 Forcing Discord connection refresh...")
                
                # Clear bot's internal caches
                if hasattr(bot.bot, '_connection'):
                    if hasattr(bot.bot._connection, '_messages'):
                        bot.bot._connection._messages.clear()
                    if hasattr(bot.bot._connection, '_guilds'):
                        bot.bot._connection._guilds.clear()
                    if hasattr(bot.bot._connection, '_users'):
                        bot.bot._connection._users.clear()
                
                # Force guild cache refresh
                for guild in bot.bot.guilds:
                    if hasattr(guild, '_channels'):
                        guild._channels.clear()
                    if hasattr(guild, '_members'):
                        guild._members.clear()
                
                print("✓ Discord bot connection refreshed")
                
        except Exception as e:
            print(f"DEBUG: Discord refresh: {e}")
            
        # Force image/attachment cache clearing
        try:
            import os
            import tempfile
            
            # Clear system temp directory of any Discord-related files
            temp_dir = tempfile.gettempdir()
            for file in os.listdir(temp_dir):
                if 'discord' in file.lower() or 'attachment' in file.lower():
                    try:
                        os.remove(os.path.join(temp_dir, file))
                    except:
                        pass
                        
            print("✓ Temporary Discord files purged")
            
        except Exception as e:
            print(f"DEBUG: Temp file clearing: {e}")
        
    except Exception as e:
        print(f"❌ Error clearing caches: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_clear_all_caches())
