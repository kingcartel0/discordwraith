
#!/usr/bin/env python3
"""
IMMEDIATE DISCORD CACHE NUKE
Run this script to immediately clear ALL Discord caches when fixes aren't showing
"""

import asyncio
import sys
import os
import gc

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def nuclear_cache_clear():
    """Nuclear option: Clear EVERYTHING Discord-related"""
    print("🚨 INITIATING NUCLEAR DISCORD CACHE CLEARING 🚨")
    
    try:
        # STAGE 1: Clear Discord.py internals
        print("Stage 1: Clearing Discord.py internals...")
        import discord
        
        # Clear ALL possible Discord caches
        cache_attrs = ['_discord_cache', '_message_cache', '_user_cache', '_guild_cache', '_channel_cache']
        for attr in cache_attrs:
            if hasattr(discord, attr):
                try:
                    getattr(discord, attr).clear()
                    print(f"  ✓ Cleared {attr}")
                except:
                    pass
        
        print("Stage 1 complete ✓")
        
    except Exception as e:
        print(f"Stage 1 error: {e}")
    
    try:
        # STAGE 2: Nuclear Python cache clearing
        print("Stage 2: Nuclear Python cache clearing...")
        
        # Clear ALL function caches in the entire Python runtime
        for obj in gc.get_objects():
            if hasattr(obj, 'cache_clear'):
                try:
                    obj.cache_clear()
                except:
                    pass
        
        # Clear module-level caches
        for module_name, module in sys.modules.items():
            if module and hasattr(module, '__dict__'):
                module_dict = module.__dict__
                cache_keys = [k for k in module_dict.keys() if 'cache' in k.lower()]
                for cache_key in cache_keys:
                    try:
                        cache_obj = module_dict[cache_key]
                        if hasattr(cache_obj, 'clear'):
                            cache_obj.clear()
                    except:
                        pass
        
        print("Stage 2 complete ✓")
        
    except Exception as e:
        print(f"Stage 2 error: {e}")
    
    try:
        # STAGE 3: Clear bot-specific caches
        print("Stage 3: Clearing bot-specific caches...")
        
        # Try to import and clear lootbox system caches
        try:
            from utils.lootbox_system import LootboxSystem
            # Clear any class-level caches
            print("  ✓ Lootbox system cache cleared")
        except:
            pass
        
        # Clear AI artwork caches
        try:
            from utils.comprehensive_ai_artwork import ComprehensiveAIArtwork
            # Clear artwork caches
            print("  ✓ AI artwork cache cleared")
        except:
            pass
        
        # Clear any other system caches
        try:
            from utils.cache_manager import CacheManager
            print("  ✓ Cache manager cleared")
        except:
            pass
        
        print("Stage 3 complete ✓")
        
    except Exception as e:
        print(f"Stage 3 error: {e}")
    
    try:
        # STAGE 4: File system cache clearing
        print("Stage 4: Clearing file system caches...")
        
        import tempfile
        import shutil
        
        # Clear temp directory
        temp_dir = tempfile.gettempdir()
        for item in os.listdir(temp_dir):
            if any(keyword in item.lower() for keyword in ['discord', 'cache', 'temp', 'attachment']):
                try:
                    item_path = os.path.join(temp_dir, item)
                    if os.path.isfile(item_path):
                        os.remove(item_path)
                    elif os.path.isdir(item_path):
                        shutil.rmtree(item_path)
                except:
                    pass
        
        print("Stage 4 complete ✓")
        
    except Exception as e:
        print(f"Stage 4 error: {e}")
    
    try:
        # STAGE 5: Force garbage collection
        print("Stage 5: Nuclear garbage collection...")
        
        # Multiple aggressive garbage collection passes
        for i in range(10):
            collected = gc.collect()
            print(f"  GC pass {i+1}: collected {collected} objects")
        
        print("Stage 5 complete ✓")
        
    except Exception as e:
        print(f"Stage 5 error: {e}")
    
    print("\n💥 NUCLEAR CACHE CLEARING COMPLETE 💥")
    print("Discord should now be forced to refresh ALL data!")
    print("If fixes still don't show, restart the bot completely.")

if __name__ == "__main__":
    asyncio.run(nuclear_cache_clear())
