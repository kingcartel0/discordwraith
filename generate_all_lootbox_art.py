
#!/usr/bin/env python3
"""
Generate AI artwork for all existing lootboxes using both Gemini API keys
"""

import asyncio
import os
import sys
import logging
from utils.lootbox_system import LootboxSystem
from utils.ai_art_generator import AIArtGenerator
from utils.comprehensive_ai_artwork import ComprehensiveAIArtwork

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def generate_all_lootbox_artwork():
    """Generate AI artwork for all lootboxes and their prizes"""
    try:
        # Initialize systems
        lootbox_system = LootboxSystem(None)  # No bot instance needed for this script
        ai_artwork = ComprehensiveAIArtwork()
        
        logger.info("🎨 Starting AI artwork generation for all lootboxes...")
        
        # Get all guilds with lootboxes (you'll need to specify guild IDs)
        guild_ids = [872042429472178208]  # Add your guild ID here
        
        total_generated = 0
        total_failed = 0
        
        for guild_id in guild_ids:
            logger.info(f"🏰 Processing guild {guild_id}")
            
            # Get all lootboxes for this guild
            lootboxes = await lootbox_system.get_guild_lootboxes(guild_id)
            
            if not lootboxes:
                logger.warning(f"❌ No lootboxes found for guild {guild_id}")
                continue
            
            logger.info(f"📦 Found {len(lootboxes)} lootboxes in guild {guild_id}")
            
            for lootbox in lootboxes:
                logger.info(f"🎲 Processing lootbox: {lootbox['name']}")
                
                # Get all prizes for this lootbox
                prizes = await lootbox_system.get_lootbox_prizes(lootbox['id'])
                
                if not prizes:
                    logger.warning(f"❌ No prizes found for lootbox {lootbox['name']}")
                    continue
                
                logger.info(f"🏆 Found {len(prizes)} prizes in lootbox {lootbox['name']}")
                
                # Generate artwork for each prize
                for i, prize in enumerate(prizes, 1):
                    try:
                        logger.info(f"🎨 Generating artwork for prize {i}/{len(prizes)}: {prize['name']} ({prize['rarity']})")
                        
                        # Generate AI artwork using comprehensive system
                        artwork_generated = await ai_artwork.generate_artwork_for_prize(
                            guild_id=guild_id,
                            lootbox_id=lootbox['id'],
                            prize=prize,
                            force_regenerate=False  # Set to True if you want to regenerate existing artwork
                        )
                        
                        if artwork_generated:
                            total_generated += 1
                            logger.info(f"✅ Generated artwork for {prize['name']}")
                        else:
                            total_failed += 1
                            logger.warning(f"❌ Failed to generate artwork for {prize['name']}")
                        
                        # Small delay to avoid rate limiting
                        await asyncio.sleep(1)
                        
                    except Exception as e:
                        total_failed += 1
                        logger.error(f"❌ Error generating artwork for {prize['name']}: {e}")
        
        logger.info(f"🎉 Artwork generation completed!")
        logger.info(f"✅ Successfully generated: {total_generated}")
        logger.info(f"❌ Failed to generate: {total_failed}")
        
    except Exception as e:
        logger.error(f"❌ Critical error in artwork generation: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(generate_all_lootbox_artwork())
