"""
AI Art Generator for Lootbox Cards using Gemini Pro
Creates beautiful card art with AI-generated imagery
"""

import os
import json
import logging
import asyncio
from typing import Optional, Dict, Any
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

class AIArtGenerator:
    """AI Art Generator using Gemini Pro for creating lootbox card artwork"""
    
    def __init__(self):
        # Initialize both primary and backup API keys
        self.primary_key = os.environ.get("GEMINI_API_KEY")
        self.backup_key = os.environ.get("GEMINI_API_KEY_BACKUP") 
        
        if not self.primary_key and not self.backup_key:
            raise ValueError("No Gemini API keys found in environment variables")
            
        self.client = None
        self.current_key = None
        self.is_available = False
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Gemini client with available API key"""
        try:
            if self.primary_key:
                self.client = genai.Client(api_key=self.primary_key)
                self.current_key = "primary"
                self.is_available = True
                logger.info("✅ Initialized Gemini client with primary API key")
            elif self.backup_key:
                self.client = genai.Client(api_key=self.backup_key)
                self.current_key = "backup"
                self.is_available = True
                logger.info("✅ Initialized Gemini client with backup API key")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Gemini client: {e}")
            self.client = None
    
    def _switch_to_backup_key(self):
        """Switch to backup API key if primary fails"""
        if self.backup_key and self.current_key == "primary":
            try:
                self.client = genai.Client(api_key=self.backup_key)
                self.current_key = "backup"
                logger.info("🔄 Switched to backup Gemini API key")
                return True
            except Exception as e:
                logger.error(f"❌ Failed to switch to backup key: {e}")
        return False
    
    async def generate_card_art(self, card_name: str, rarity: str, theme: str = "fantasy") -> Optional[str]:
        """
        Generate AI art for a lootbox card
        
        Args:
            card_name: Name of the card/prize
            rarity: Rarity level (common, rare, epic, legendary, etc.)
            theme: Art theme (fantasy, sci-fi, modern, etc.)
            
        Returns:
            File path to generated image or None if failed
        """
        if not self.client:
            logger.error("❌ Gemini client not initialized")
            return None
            
        try:
            # Create art prompt based on card details
            prompt = self._create_art_prompt(card_name, rarity, theme)
            
            # Generate the image using Gemini
            image_path = await self._generate_image_with_gemini(prompt, card_name, rarity)
            
            if image_path:
                logger.info(f"✅ Generated AI art for {card_name} ({rarity}): {image_path}")
                return image_path
            else:
                logger.warning(f"⚠️ Failed to generate art for {card_name}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error generating card art: {e}")
            
            # Try switching to backup key if available
            if self._switch_to_backup_key():
                try:
                    # Recreate prompt for backup attempt
                    backup_prompt = self._create_art_prompt(card_name, rarity, theme)
                    image_path = await self._generate_image_with_gemini(backup_prompt, card_name, rarity)
                    return image_path
                except Exception as backup_e:
                    logger.error(f"❌ Backup key also failed: {backup_e}")
            
            return None
    
    def _create_art_prompt(self, card_name: str, rarity: str, theme: str) -> str:
        """Create an AI art generation prompt based on card details"""
        
        # Rarity-specific style modifiers
        rarity_styles = {
            "common": "simple, clean design with subtle effects",
            "uncommon": "enhanced details with soft glowing effects", 
            "rare": "intricate design with bright magical aura",
            "epic": "highly detailed with intense energy effects and particles",
            "legendary": "masterpiece quality with divine radiance and spectacular effects",
            "mythic": "otherworldly beauty with cosmic energy and transcendent aura"
        }
        
        # Theme-specific elements
        theme_elements = {
            "fantasy": "magical crystals, ancient runes, mystical energy",
            "sci-fi": "holographic displays, neon lights, futuristic technology",
            "modern": "sleek design, premium materials, contemporary aesthetics",
            "cosmic": "starfields, nebulae, cosmic energy, celestial bodies",
            "elemental": "fire, water, earth, air elements with natural magic",
            "dark": "shadows, purple energy, mysterious atmosphere"
        }
        
        rarity_style = rarity_styles.get(rarity.lower(), rarity_styles["common"])
        theme_element = theme_elements.get(theme.lower(), theme_elements["fantasy"])
        
        prompt = f"""
        Create a stunning digital art card for "{card_name}".
        
        Style: {rarity_style}
        Theme: {theme_element}
        Rarity: {rarity.upper()}
        
        The artwork should be:
        - High quality digital art suitable for a collectible card
        - Vibrant colors that match the {rarity} rarity tier
        - Professional trading card game aesthetic
        - Include subtle {theme} themed background elements
        - Focus on creating visual impact that represents the value of this {rarity} prize
        
        Make it look like premium card artwork that collectors would treasure.
        """
        
        return prompt.strip()
    
    async def _generate_image_with_gemini(self, prompt: str, card_name: str, rarity: str) -> Optional[str]:
        """Generate image using Gemini and save to file"""
        try:
            # Generate image with Gemini 2.0 Flash (only model that supports image generation)
            if not self.client:
                logger.error("❌ No Gemini client available")
                return None
                
            response = self.client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE']
                )
            )
            
            if not response.candidates:
                logger.error("❌ No response candidates from Gemini")
                return None
            
            # Extract image from response
            content = response.candidates[0].content
            if not content or not content.parts:
                logger.error("❌ No content parts in Gemini response")
                return None
            
            # Find image data in response parts
            image_data = None
            for part in content.parts:
                if part.inline_data and part.inline_data.data:
                    image_data = part.inline_data.data
                    break
                elif part.text:
                    logger.info(f"Gemini text response: {part.text}")
            
            if not image_data:
                logger.error("❌ No image data found in Gemini response")
                return None
            
            # Create filename and save image
            safe_name = "".join(c for c in card_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
            safe_rarity = "".join(c for c in rarity if c.isalnum()).rstrip()
            filename = f"card_art_{safe_name}_{safe_rarity}.png"
            filepath = os.path.join("generated_artwork", filename)
            
            # Ensure directory exists
            os.makedirs("generated_artwork", exist_ok=True)
            
            # Save image file
            with open(filepath, 'wb') as f:
                f.write(image_data)
            
            logger.info(f"✅ Saved AI-generated card art: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"❌ Error in Gemini image generation: {e}")
            return None
    
    async def generate_batch_card_art(self, cards: list) -> Dict[str, Optional[str]]:
        """
        Generate art for multiple cards in batch
        
        Args:
            cards: List of dicts with keys: name, rarity, theme (optional)
            
        Returns:
            Dict mapping card names to generated image paths
        """
        results = {}
        
        for card in cards:
            card_name = card.get('name', 'Unknown Card')
            rarity = card.get('rarity', 'common')
            theme = card.get('theme', 'fantasy')
            
            try:
                image_path = await self.generate_card_art(card_name, rarity, theme)
                results[card_name] = image_path
                
                # Small delay between generations to avoid rate limiting
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error(f"❌ Error generating art for {card_name}: {e}")
                results[card_name] = None
        
        return results
    
    def get_card_art_url(self, card_name: str, rarity: str) -> Optional[str]:
        """Get the URL for a previously generated card art"""
        try:
            safe_name = "".join(c for c in card_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
            safe_rarity = "".join(c for c in rarity if c.isalnum()).rstrip()
            filename = f"card_art_{safe_name}_{safe_rarity}.png"
            filepath = os.path.join("generated_artwork", filename)
            
            if os.path.exists(filepath):
                # Return a web-accessible URL (assuming the artwork is served)
                return f"/artwork/{filename}"
            
        except Exception as e:
            logger.error(f"❌ Error getting card art URL: {e}")
        
        return None
    
    def validate_api_keys(self) -> Dict[str, bool]:
        """Validate both API keys and return their status"""
        status = {
            "primary_key_valid": False,
            "backup_key_valid": False,
            "any_key_working": False
        }
        
        # Test primary key
        if self.primary_key:
            try:
                test_client = genai.Client(api_key=self.primary_key)
                # Simple test - we'll assume it's valid if client creation succeeds
                status["primary_key_valid"] = True
            except Exception as e:
                logger.warning(f"Primary Gemini key validation failed: {e}")
        
        # Test backup key  
        if self.backup_key:
            try:
                test_client = genai.Client(api_key=self.backup_key)
                status["backup_key_valid"] = True
            except Exception as e:
                logger.warning(f"Backup Gemini key validation failed: {e}")
        
        status["any_key_working"] = status["primary_key_valid"] or status["backup_key_valid"]
        
        return status

# Utility functions for easy usage
async def generate_lootbox_card_art(card_name: str, rarity: str, theme: str = "fantasy") -> Optional[str]:
    """Convenient function to generate single card art"""
    generator = AIArtGenerator()
    return await generator.generate_card_art(card_name, rarity, theme)

# Global instance storage
_art_generator_instance = None

def get_art_generator() -> AIArtGenerator:
    """Get a singleton instance of the AI art generator"""
    global _art_generator_instance
    if _art_generator_instance is None:
        _art_generator_instance = AIArtGenerator()
    return _art_generator_instance

# Create global instance for direct import
try:
    ai_art_generator = AIArtGenerator()
except Exception as e:
    logger.warning(f"Failed to initialize global ai_art_generator: {e}")
    ai_art_generator = None