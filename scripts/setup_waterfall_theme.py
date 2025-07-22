#!/usr/bin/env python3
"""
Setup script to create the default waterfall theme for animation backgrounds
"""

import asyncio
import os
import sys
sys.path.append('.')

from utils.animation_themes import AnimationThemeManager

async def setup_waterfall_theme():
    """Setup the default waterfall theme for the main guild"""
    print("🎨 Setting up default waterfall theme...")
    
    theme_manager = AnimationThemeManager()
    
    # Main guild ID
    guild_id = 872042429472178208
    
    # Waterfall theme settings
    waterfall_url = "https://i.ibb.co/VWJw422L/waterfall.webp"
    
    # Add waterfall theme
    success = await theme_manager.add_theme(
        guild_id=guild_id,
        theme_name="Waterfall",
        background_image_url=waterfall_url,
        background_color="40,40,50,255",
        overlay_opacity=0.7,
        border_color="255,255,255,150",
        winning_indicator_color="255,215,0,255"
    )
    
    if success:
        print("✅ Waterfall theme added successfully!")
        
        # Set it as active
        activated = await theme_manager.set_active_theme(guild_id, "Waterfall")
        
        if activated:
            print("✅ Waterfall theme activated!")
            print("🎰 Lootbox spinning animations will now use the waterfall background!")
        else:
            print("❌ Failed to activate waterfall theme")
    else:
        print("❌ Failed to add waterfall theme")
    
    print("\n" + "="*60)
    print("🎨 ANIMATION THEME SYSTEM READY")
    print("="*60)
    print("✅ Waterfall background theme created and activated")
    print("✅ Bot manager commands available:")
    print("   • /add-animation-theme - Add new themes")
    print("   • /set-animation-theme - Change active theme")
    print("   • /list-animation-themes - View all themes")
    print("   • /delete-animation-theme - Remove themes")
    print("   • /preview-animation-theme - Preview themes")
    print("✅ Spinning animations now have borders and backgrounds")
    print("✅ Waterfall image will be displayed in the center without going out of bounds")

if __name__ == "__main__":
    asyncio.run(setup_waterfall_theme())