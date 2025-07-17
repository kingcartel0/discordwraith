"""
Comprehensive AI Artwork Generation System for Lootbox Cards
Ensures every card has AI-generated artwork that fills the entire background
"""

import asyncio
import os
import json
import logging
from typing import Dict, List, Optional, Any
from PIL import Image, ImageDraw, ImageFont
from utils.ai_art_generator import AIArtGenerator
try:
    import aiofiles
except ImportError:
    aiofiles = None

logger = logging.getLogger(__name__)

class ComprehensiveAIArtwork:
    """Generate and manage AI artwork for every lootbox card"""
    
    def __init__(self):
        self.ai_generator = AIArtGenerator()
        self.artwork_base_path = "generated_artwork"
        self.artwork_cache = {}
        self.generation_queue = []
        self.processing_semaphore = asyncio.Semaphore(3)  # Max 3 concurrent generations
        
        # Ensure artwork directory exists
        os.makedirs(self.artwork_base_path, exist_ok=True)
        
        # Discord-themed artwork prompts for different prize types
        self.artwork_prompts = {
            'currency': {
                'base': "digital cryptocurrency coin floating in space with golden glow, dark background with blue accents, futuristic blockchain design, high quality 4K",
                'variants': [
                    "glowing bitcoin coin with electric blue lightning, dark cyber background",
                    "ethereum crystal with purple energy aura, futuristic digital landscape",
                    "golden coin stack with holographic effects, dark space background",
                    "cryptocurrency symbols floating in digital matrix, dark theme"
                ]
            },
            'role': {
                'base': "discord role badge with crown elements, purple and gold theme, dark background with gradient effects, premium design",
                'variants': [
                    "royal crown with purple gems, dark background with golden particles",
                    "premium badge with holographic effects, dark discord theme",
                    "VIP emblem with glowing borders, dark space background",
                    "exclusive role symbol with particle effects, dark gradient"
                ]
            },
            'item': {
                'base': "mysterious gift box with glowing effects, dark background with colorful particles, premium design",
                'variants': [
                    "glowing treasure chest with magical aura, dark fantasy background",
                    "premium gift box with holographic wrap, dark space theme",
                    "mysterious package with energy effects, dark cyber background",
                    "special item with particle effects, dark gradient background"
                ]
            },
            'weapon': {
                'base': "futuristic weapon with energy effects, dark background with blue glow, sci-fi design",
                'variants': [
                    "energy sword with plasma effects, dark space background",
                    "futuristic gun with holographic sights, dark cyber theme",
                    "laser weapon with particle effects, dark gradient background",
                    "sci-fi blade with energy aura, dark technology theme"
                ]
            },
            'skin': {
                'base': "character skin with glowing effects, dark background with colorful accents, premium design",
                'variants': [
                    "glowing character outline with energy effects, dark theme",
                    "premium skin with holographic details, dark space background",
                    "character silhouette with particle effects, dark cyber theme",
                    "exclusive skin with glowing borders, dark gradient"
                ]
            },
            'nothing': {
                'base': "empty space with subtle particle effects, dark background with minimal lighting, mysterious atmosphere",
                'variants': [
                    "void with small glowing particles, dark space background",
                    "empty dark room with subtle lighting effects",
                    "minimal dark background with faint energy traces",
                    "mysterious empty space with soft glow effects"
                ]
            }
        }
        
        # Rarity-based color enhancements
        self.rarity_enhancements = {
            'common': "subtle gray glow, minimal effects",
            'uncommon': "soft green glow, light particle effects",
            'rare': "bright blue glow, moderate particle effects",
            'epic': "purple glow with energy effects, strong particles",
            'legendary': "golden glow with intense effects, dramatic particles",
            'mythic': "rainbow glow with magical effects, epic particles"
        }
    
    def get_artwork_path(self, guild_id: int, lootbox_id: int, prize_id: int) -> str:
        """Get the file path for artwork"""
        return os.path.join(self.artwork_base_path, f"{guild_id}_{lootbox_id}_{prize_id}.png")
    
    def get_fallback_artwork_path(self, prize_name: str) -> str:
        """Get fallback artwork path based on prize name"""
        safe_name = prize_name.lower().replace(' ', '_').replace('/', '_')
        return os.path.join(self.artwork_base_path, f"{safe_name}.png")
    
    async def generate_artwork_for_prize(self, prize_data: Dict[str, Any], guild_id: int, lootbox_id: int) -> Optional[str]:
        """Generate AI artwork for a specific prize"""
        try:
            prize_id = prize_data.get('id', 0)
            prize_name = prize_data.get('name', 'Unknown Prize')
            prize_type = prize_data.get('prize_type', 'item')
            prize_rarity = prize_data.get('rarity', 'common')
            
            # Check if artwork already exists
            artwork_path = self.get_artwork_path(guild_id, lootbox_id, prize_id)
            if os.path.exists(artwork_path):
                logger.info(f"Artwork already exists for prize {prize_name}: {artwork_path}")
                return artwork_path
            
            # Also check fallback path
            fallback_path = self.get_fallback_artwork_path(prize_name)
            if os.path.exists(fallback_path):
                logger.info(f"Fallback artwork exists for prize {prize_name}: {fallback_path}")
                return fallback_path
            
            # Generate prompt based on prize type and rarity
            base_prompt = self.artwork_prompts.get(prize_type, self.artwork_prompts['item'])
            rarity_enhancement = self.rarity_enhancements.get(prize_rarity, "subtle effects")
            
            # Create comprehensive prompt
            prompt = f"{base_prompt['base']}, {rarity_enhancement}, {prize_name} themed, discord color scheme with #36393F background, #5865F2 blue accents, high quality digital art, 2:3 aspect ratio, no text or logos"
            
            logger.info(f"Generating AI artwork for {prize_name} ({prize_type}, {prize_rarity})")
            
            # Generate artwork with semaphore to limit concurrent generations
            async with self.processing_semaphore:
                artwork_data = await self.ai_generator.generate_artwork(prompt)
                
                if artwork_data:
                    # Save artwork
                    if aiofiles:
                        async with aiofiles.open(artwork_path, 'wb') as f:
                            await f.write(artwork_data)
                    else:
                        with open(artwork_path, 'wb') as f:
                            f.write(artwork_data)
                    
                    logger.info(f"Successfully generated and saved artwork: {artwork_path}")
                    return artwork_path
                else:
                    logger.warning(f"Failed to generate artwork for {prize_name}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error generating artwork for prize {prize_data.get('name', 'Unknown')}: {e}")
            return None
    
    async def generate_artwork_for_all_prizes(self, guild_id: int, lootbox_id: int, prizes: List[Dict[str, Any]]) -> Dict[int, str]:
        """Generate artwork for all prizes in a lootbox"""
        artwork_paths = {}
        
        # Create generation tasks
        tasks = []
        for prize in prizes:
            task = self.generate_artwork_for_prize(prize, guild_id, lootbox_id)
            tasks.append((prize.get('id'), task))
        
        # Execute all tasks concurrently
        results = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)
        
        # Process results
        for (prize_id, _), result in zip(tasks, results):
            if isinstance(result, Exception):
                logger.error(f"Error generating artwork for prize {prize_id}: {result}")
            elif result:
                artwork_paths[prize_id] = result
        
        logger.info(f"Generated artwork for {len(artwork_paths)} out of {len(prizes)} prizes")
        return artwork_paths
    
    def load_artwork_for_card(self, prize_data: Dict[str, Any], card_width: int, card_height: int, guild_id: int = 0, lootbox_id: int = 0) -> Optional[Image.Image]:
        """Load and prepare artwork for a card with proper sizing"""
        try:
            prize_id = prize_data.get('id', 0)
            prize_name = prize_data.get('name', 'Unknown Prize')
            
            # Try multiple paths to find artwork
            artwork_paths = [
                self.get_artwork_path(guild_id, lootbox_id, prize_id),
                self.get_fallback_artwork_path(prize_name),
                # Also try existing paths
                f"generated_artwork/872042429472178208/3/prize_{prize_id}.png",
                f"generated_artwork/bitcoin_jackpot.png" if 'bitcoin' in prize_name.lower() else None,
                f"generated_artwork/ethereum_bonus.png" if 'ethereum' in prize_name.lower() else None,
                f"generated_artwork/cartel_coins.png" if 'cartel' in prize_name.lower() else None,
                f"generated_artwork/discord_nitro_boost.png" if 'nitro' in prize_name.lower() else None,
                f"generated_artwork/premium_role.png" if 'role' in prize_name.lower() else None,
                f"generated_artwork/small_coin_bundle.png" if 'small' in prize_name.lower() else None,
            ]
            
            # Remove None values
            artwork_paths = [path for path in artwork_paths if path is not None]
            
            for artwork_path in artwork_paths:
                if os.path.exists(artwork_path):
                    try:
                        # Load artwork
                        artwork = Image.open(artwork_path)
                        
                        # Convert to RGBA if needed
                        if artwork.mode != 'RGBA':
                            artwork = artwork.convert('RGBA')
                        
                        # Calculate proper crop and resize to fill entire card without stretching
                        orig_width, orig_height = artwork.size
                        card_aspect = card_width / card_height
                        art_aspect = orig_width / orig_height
                        
                        if art_aspect > card_aspect:
                            # Artwork is wider - crop sides to fit card height
                            new_height = orig_height
                            new_width = int(orig_height * card_aspect)
                            crop_x = (orig_width - new_width) // 2
                            artwork = artwork.crop((crop_x, 0, crop_x + new_width, orig_height))
                        else:
                            # Artwork is taller - crop top/bottom to fit card width
                            new_width = orig_width
                            new_height = int(orig_width / card_aspect)
                            crop_y = (orig_height - new_height) // 2
                            artwork = artwork.crop((0, crop_y, orig_width, crop_y + new_height))
                        
                        # Resize to exact card dimensions - fills entire card
                        artwork = artwork.resize((card_width, card_height), Image.Resampling.LANCZOS)
                        
                        logger.info(f"Successfully loaded artwork for {prize_name}: {artwork_path}")
                        return artwork
                        
                    except Exception as e:
                        logger.error(f"Error loading artwork from {artwork_path}: {e}")
                        continue
            
            logger.warning(f"No artwork found for prize {prize_name}")
            return None
            
        except Exception as e:
            logger.error(f"Error loading artwork for prize {prize_data.get('name', 'Unknown')}: {e}")
            return None
    
    def create_default_artwork(self, prize_data: Dict[str, Any], card_width: int, card_height: int) -> Image.Image:
        """Create a default artwork background when AI art is not available"""
        try:
            prize_type = prize_data.get('prize_type', 'item')
            prize_rarity = prize_data.get('rarity', 'common')
            
            # Create base image
            artwork = Image.new('RGBA', (card_width, card_height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(artwork)
            
            # Rarity colors
            rarity_colors = {
                'common': (128, 128, 128),
                'uncommon': (30, 255, 0),
                'rare': (0, 112, 255),
                'epic': (163, 53, 238),
                'legendary': (255, 128, 0),
                'mythic': (255, 40, 40)
            }
            
            base_color = rarity_colors.get(prize_rarity, (128, 128, 128))
            
            # Create gradient background
            for y in range(card_height):
                # Top to bottom gradient
                progress = y / card_height
                alpha = int(255 * (0.8 - progress * 0.6))  # Fade from top to bottom
                color = (*base_color, alpha)
                draw.line([(0, y), (card_width, y)], fill=color)
            
            # Add some geometric patterns
            center_x = card_width // 2
            center_y = card_height // 2
            
            # Draw some circles for visual interest
            for i in range(3):
                radius = 20 + i * 15
                alpha = 100 - i * 20
                circle_color = (*base_color, alpha)
                draw.ellipse([center_x - radius, center_y - radius, 
                            center_x + radius, center_y + radius], 
                           outline=circle_color, width=2)
            
            logger.info(f"Created default artwork for {prize_data.get('name', 'Unknown')}")
            return artwork
            
        except Exception as e:
            logger.error(f"Error creating default artwork: {e}")
            # Return a simple solid color background
            return Image.new('RGBA', (card_width, card_height), (40, 40, 40, 200))
    
    async def ensure_artwork_exists(self, guild_id: int, lootbox_id: int, prizes: List[Dict[str, Any]]) -> None:
        """Ensure artwork exists for all prizes, generate if missing"""
        missing_artwork = []
        
        for prize in prizes:
            prize_id = prize.get('id', 0)
            artwork_path = self.get_artwork_path(guild_id, lootbox_id, prize_id)
            fallback_path = self.get_fallback_artwork_path(prize.get('name', 'Unknown'))
            
            if not os.path.exists(artwork_path) and not os.path.exists(fallback_path):
                missing_artwork.append(prize)
        
        if missing_artwork:
            logger.info(f"Generating artwork for {len(missing_artwork)} missing prizes")
            await self.generate_artwork_for_all_prizes(guild_id, lootbox_id, missing_artwork)
        else:
            logger.info("All prizes have artwork available")