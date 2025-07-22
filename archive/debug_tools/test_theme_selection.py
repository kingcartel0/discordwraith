#!/usr/bin/env python3
"""Test script to verify theme selection is working"""

import asyncio
import sys
sys.path.append('.')

from utils.animation_themes_fixed import AnimationThemeManager

async def test_theme_selection():
    print("Testing theme selection...")
    
    # Initialize theme manager
    theme_manager = AnimationThemeManager()
    
    # Test guild ID
    guild_id = 872042429472178208
    
    print(f"Testing theme selection for guild {guild_id}")
    
    # Test multiple selections to see if randomization works
    for i in range(10):
        try:
            theme = await theme_manager.get_random_theme_for_lootbox(guild_id)
            print(f"Selection {i+1}: {theme['name']}")
        except Exception as e:
            print(f"Selection {i+1}: ERROR - {e}")
            import traceback
            traceback.print_exc()
    
    print("Theme selection test complete!")

if __name__ == "__main__":
    asyncio.run(test_theme_selection())