
#!/usr/bin/env python3
"""
Test AI art generation and animation theme system
"""

import asyncio
import os
import sys
import logging
from utils.lootbox_system import LootboxSystem
from utils.animation_themes import AnimationThemeManager
from utils.ai_art_generator import AIArtGenerator

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_ai_art_and_themes():
    """Test AI art generation and animation themes"""
    try:
        # Initialize systems
        lootbox_system = LootboxSystem(None)
        theme_manager = AnimationThemeManager()
        ai_generator = AIArtGenerator()
        
        guild_id = 872042429472178208  # Your guild ID
        
        logger.info("🎨 Testing AI art generation and animation themes...")
        
        # Test theme system
        logger.info("🎭 Testing animation theme system...")
        
        # Get active theme
        active_theme = await theme_manager.get_active_theme(guild_id)
        logger.info(f"✅ Active theme: {active_theme['name']}")
        
        # Test theme selection for lootbox
        random_theme = await theme_manager.get_random_theme_for_lootbox(guild_id)
        logger.info(f"🎲 Random theme for lootbox: {random_theme['name']}")
        
        # Test AI art generation
        logger.info("🤖 Testing AI art generation...")
        
        # Get lootboxes
        lootboxes = await lootbox_system.get_guild_lootboxes(guild_id)
        
        if not lootboxes:
            logger.error("❌ No lootboxes found!")
            return
        
        logger.info(f"📦 Found {len(lootboxes)} lootboxes")
        
        # Test artwork generation for first lootbox
        first_lootbox = lootboxes[0]
        prizes = await lootbox_system.get_lootbox_prizes(first_lootbox['id'])
        
        if prizes:
            logger.info(f"🏆 Testing artwork for {len(prizes)} prizes in '{first_lootbox['name']}'")
            
            # Generate artwork for first prize as test
            test_prize = prizes[0]
            logger.info(f"🎨 Generating test artwork for: {test_prize['name']}")
            
            artwork_path = await ai_generator.generate_card_art(
                test_prize['name'],
                test_prize['rarity'],
                "fantasy"
            )
            
            if artwork_path:
                logger.info(f"✅ Generated artwork: {artwork_path}")
            else:
                logger.warning("❌ Failed to generate artwork")
        
        # Test animation frame creation with theme
        logger.info("🎬 Testing animation frame creation with themes...")
        
        # Simulate opening a lootbox with theme
        if prizes:
            final_prize = prizes[0]
            
            # Set the theme for animation
            lootbox_system._selected_theme = random_theme
            
            # Test creating a single frame
            test_items = prizes[:5]  # Use first 5 prizes for test
            
            frame_bytes = await lootbox_system.create_reel_frame(
                test_items, 
                0.0,  # offset
                0.5,  # progress
                guild_id,
                first_lootbox['id'],
                final_prize
            )
            
            if frame_bytes:
                logger.info(f"✅ Created animation frame: {len(frame_bytes)} bytes")
                
                # Save test frame
                with open("test_animation_frame.png", "wb") as f:
                    f.write(frame_bytes)
                logger.info("💾 Saved test frame as test_animation_frame.png")
            else:
                logger.warning("❌ Failed to create animation frame")
        
        logger.info("🎉 Testing completed!")
        
    except Exception as e:
        logger.error(f"❌ Error in testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_ai_art_and_themes())
