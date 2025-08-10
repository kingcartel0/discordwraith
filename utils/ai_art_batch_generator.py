"""
AI Art Batch Generator
Automatically generates AI artwork for all existing lootbox prizes and stores them
"""

import asyncio
import os
import json
import logging
from typing import Dict, List, Optional
from PIL import Image
import io
import base64
from .ai_art_generator import AIArtGenerator, get_art_generator
from .lootbox_system import LootboxSystem

logger = logging.getLogger(__name__)

class AIArtBatchGenerator:
    def __init__(self, lootbox_system: LootboxSystem):
        self.lootbox_system = lootbox_system
        self.artwork_cache = {}
        self.artwork_storage_path = "generated_artwork"
        
        # Create storage directory if it doesn't exist
        os.makedirs(self.artwork_storage_path, exist_ok=True)
    
    async def generate_artwork_for_all_prizes(self, guild_id: int, progress_callback=None) -> Dict:
        """Generate AI artwork for all prizes in all lootboxes for a guild"""
        
        art_generator = get_art_generator()
        if not art_generator or not hasattr(art_generator, 'validate_api_keys'):
            logger.warning("AI art generation not available - skipping batch generation")
            return {"success": False, "message": "AI art generation not available"}
        
        api_status = art_generator.validate_api_keys()
        if not api_status.get('any_key_working', False):
            logger.warning("No valid AI art API keys - skipping batch generation")
            return {"success": False, "message": "No valid AI art API keys configured"}
        
        logger.info(f"Starting batch AI artwork generation for guild {guild_id}")
        
        # Get all lootboxes for this guild
        lootboxes = await self.lootbox_system.get_guild_lootboxes(guild_id)
        if not lootboxes:
            return {"success": False, "message": "No lootboxes found"}
        
        total_prizes = 0
        generated_count = 0
        failed_count = 0
        results = {}
        
        # Count total prizes first
        for lootbox in lootboxes:
            prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
            if prizes:
                total_prizes += len(prizes)
        
        logger.info(f"Found {total_prizes} total prizes across {len(lootboxes)} lootboxes")
        
        # Generate artwork for each prize
        for lootbox in lootboxes:
            prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
            if not prizes:
                continue
            
            lootbox_results = []
            logger.info(f"Processing lootbox '{lootbox['name']}' with {len(prizes)} prizes")
            
            for prize in prizes:
                try:
                    # Progress callback
                    if progress_callback:
                        await progress_callback(generated_count + failed_count + 1, total_prizes, prize['name'])
                    
                    # Generate full-card background artwork
                    logger.info(f"Generating artwork for prize: {prize['name']} (rarity: {prize['rarity']})")
                    artwork = await ai_art_generator.generate_prize_artwork(
                        prize['name'], 
                        prize.get('description', ''), 
                        prize['rarity'],
                        game_theme=None  # Can be enhanced later
                    )
                    logger.info(f"AI artwork generation {'successful' if artwork else 'failed'} for {prize['name']}")
                    
                    if artwork:
                        # Save artwork
                        artwork_path = await self.save_artwork(guild_id, lootbox['id'], prize['id'], artwork)
                        
                        # Update prize with artwork path
                        await self.update_prize_artwork(prize['id'], artwork_path)
                        
                        lootbox_results.append({
                            "prize_id": prize['id'],
                            "prize_name": prize['name'],
                            "artwork_path": artwork_path,
                            "status": "success"
                        })
                        
                        generated_count += 1
                        logger.info(f"Generated artwork for prize: {prize['name']}")
                        
                        # Small delay to respect rate limits
                        await asyncio.sleep(1)
                    else:
                        lootbox_results.append({
                            "prize_id": prize['id'],
                            "prize_name": prize['name'],
                            "status": "failed",
                            "error": "AI generation failed"
                        })
                        failed_count += 1
                        logger.warning(f"Failed to generate artwork for prize: {prize['name']}")
                
                except Exception as e:
                    lootbox_results.append({
                        "prize_id": prize['id'],
                        "prize_name": prize['name'],
                        "status": "failed",
                        "error": str(e)
                    })
                    failed_count += 1
                    logger.error(f"Error generating artwork for prize {prize['name']}: {e}")
            
            results[lootbox['name']] = lootbox_results
        
        # Save batch generation report
        report = {
            "guild_id": guild_id,
            "total_prizes": total_prizes,
            "generated_count": generated_count,
            "failed_count": failed_count,
            "success_rate": (generated_count / total_prizes * 100) if total_prizes > 0 else 0,
            "results": results
        }
        
        # Save report to file
        report_path = os.path.join(self.artwork_storage_path, f"batch_report_{guild_id}.json")
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Batch generation complete: {generated_count}/{total_prizes} successful ({report['success_rate']:.1f}%)")
        
        return {
            "success": True,
            "generated_count": generated_count,
            "failed_count": failed_count,
            "total_prizes": total_prizes,
            "success_rate": report['success_rate'],
            "report_path": report_path
        }
    
    async def save_artwork(self, guild_id: int, lootbox_id: int, prize_id: int, artwork: Image.Image) -> str:
        """Save generated artwork to file system"""
        
        # Create directory structure
        guild_dir = os.path.join(self.artwork_storage_path, str(guild_id))
        lootbox_dir = os.path.join(guild_dir, str(lootbox_id))
        os.makedirs(lootbox_dir, exist_ok=True)
        
        # Save artwork
        filename = f"prize_{prize_id}.png"
        filepath = os.path.join(lootbox_dir, filename)
        
        artwork.save(filepath, "PNG")
        
        return filepath
    
    async def update_prize_artwork(self, prize_id: int, artwork_path: str):
        """Update prize record with artwork path"""
        
        # Add artwork_path column if it doesn't exist
        try:
            # Connect to database
            import psycopg2
            import os
            
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            # Check if column exists
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='lootbox_prizes' AND column_name='artwork_path'
            """)
            
            if not cursor.fetchone():
                cursor.execute("ALTER TABLE lootbox_prizes ADD COLUMN artwork_path TEXT")
                logger.info("Added artwork_path column to lootbox_prizes table")
            
            # Update prize with artwork path
            cursor.execute(
                "UPDATE lootbox_prizes SET artwork_path = %s WHERE id = %s",
                (artwork_path, prize_id)
            )
            
            conn.commit()
            cursor.close()
            conn.close()
            
            logger.info(f"Updated prize {prize_id} with artwork path: {artwork_path}")
            
        except Exception as e:
            logger.error(f"Failed to update prize artwork: {e}")
            raise
    
    async def get_prize_artwork(self, prize_id: int) -> Optional[Image.Image]:
        """Get stored artwork for a prize"""
        
        # Get artwork path from database
        result = await self.lootbox_system.execute_query(
            "SELECT artwork_path FROM lootbox_prizes WHERE id = %s",
            (prize_id,)
        )
        
        if not result or not result[0] or not result[0][0]:
            return None
        
        artwork_path = result[0][0]
        
        # Check if file exists
        if not os.path.exists(artwork_path):
            return None
        
        try:
            # Load and return image
            return Image.open(artwork_path)
        except Exception as e:
            logger.error(f"Error loading artwork from {artwork_path}: {e}")
            return None
    
    async def regenerate_failed_artwork(self, guild_id: int) -> Dict:
        """Regenerate artwork for prizes that failed in previous batch"""
        
        # Load previous report
        report_path = os.path.join(self.artwork_storage_path, f"batch_report_{guild_id}.json")
        if not os.path.exists(report_path):
            return {"success": False, "message": "No previous batch report found"}
        
        with open(report_path, 'r') as f:
            report = json.load(f)
        
        # Find failed prizes
        failed_prizes = []
        for lootbox_name, lootbox_results in report['results'].items():
            for result in lootbox_results:
                if result['status'] == 'failed':
                    failed_prizes.append(result['prize_id'])
        
        if not failed_prizes:
            return {"success": True, "message": "No failed prizes to regenerate"}
        
        logger.info(f"Regenerating artwork for {len(failed_prizes)} failed prizes")
        
        # Regenerate artwork for failed prizes
        regenerated_count = 0
        for prize_id in failed_prizes:
            try:
                # Get prize details
                prize_result = await self.lootbox_system.execute_query(
                    "SELECT name, description, rarity FROM lootbox_prizes WHERE id = %s",
                    (prize_id,)
                )
                
                if not prize_result:
                    continue
                
                prize_name, description, rarity = prize_result[0]
                
                # Generate artwork
                artwork = await ai_art_generator.generate_prize_artwork(
                    prize_name, description or '', rarity
                )
                
                if artwork:
                    # Get lootbox_id for this prize
                    lootbox_result = await self.lootbox_system.execute_query(
                        "SELECT lootbox_id FROM lootbox_prizes WHERE id = %s",
                        (prize_id,)
                    )
                    
                    if lootbox_result:
                        lootbox_id = lootbox_result[0][0]
                        
                        # Save artwork
                        artwork_path = await self.save_artwork(guild_id, lootbox_id, prize_id, artwork)
                        await self.update_prize_artwork(prize_id, artwork_path)
                        
                        regenerated_count += 1
                        logger.info(f"Regenerated artwork for prize: {prize_name}")
                
                # Small delay
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Error regenerating artwork for prize {prize_id}: {e}")
        
        return {
            "success": True,
            "regenerated_count": regenerated_count,
            "total_failed": len(failed_prizes)
        }
    
    async def clear_all_artwork(self, guild_id: int):
        """Clear all generated artwork for a guild"""
        
        # Clear from database
        await self.lootbox_system.execute_query(
            "UPDATE lootbox_prizes SET artwork_path = NULL WHERE lootbox_id IN (SELECT id FROM lootboxes WHERE guild_id = %s)",
            (guild_id,)
        )
        
        # Clear from file system
        guild_dir = os.path.join(self.artwork_storage_path, str(guild_id))
        if os.path.exists(guild_dir):
            import shutil
            shutil.rmtree(guild_dir)
        
        logger.info(f"Cleared all artwork for guild {guild_id}")

# Global instance
ai_art_batch_generator = None

def get_batch_generator(lootbox_system: LootboxSystem):
    global ai_art_batch_generator
    if ai_art_batch_generator is None:
        ai_art_batch_generator = AIArtBatchGenerator(lootbox_system)
    return ai_art_batch_generator