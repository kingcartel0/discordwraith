import os
import asyncio
import aiohttp
import requests
from PIL import Image
import io
import base64
from typing import Optional, Dict, Any
import logging

# OpenAI integration
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# Gemini integration
try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

logger = logging.getLogger(__name__)

class AIArtGenerator:
    def __init__(self):
        self.openai_client = None
        self.gemini_client = None
        self.gemini_client_backup = None
        
        # Initialize OpenAI if available
        if OPENAI_AVAILABLE and os.environ.get("OPENAI_API_KEY"):
            try:
                self.openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
                logger.info("OpenAI DALL-E initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI: {e}")
        
        # Initialize primary Gemini client
        if GEMINI_AVAILABLE and os.environ.get("GEMINI_API_KEY"):
            try:
                self.gemini_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
                logger.info("Primary Gemini AI initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize primary Gemini: {e}")
        
        # Initialize backup Gemini client (non-blocking)
        if GEMINI_AVAILABLE and os.environ.get("GEMINI_API_KEY_BACKUP"):
            try:
                self.gemini_client_backup = genai.Client(api_key=os.environ.get("GEMINI_API_KEY_BACKUP"))
                logger.info("Backup Gemini AI initialized successfully")
            except Exception as e:
                logger.warning(f"Backup Gemini initialization failed (non-critical): {e}")
                self.gemini_client_backup = None
    
    def generate_prize_artwork_prompt(self, prize_name: str, prize_description: str, rarity: str, game_theme: str = None) -> str:
        """Generate a detailed prompt for AI art generation based on prize details."""
        
        # Rarity-based wallpaper style elements
        rarity_styles = {
            'common': 'subtle earth tones with gentle gradients, soft ambient lighting, minimalist abstract patterns, calm serene atmosphere',
            'uncommon': 'cool blues and teals with silver accents, soft luminescent effects, geometric crystalline patterns, sophisticated elegance',
            'rare': 'deep purples and royal blues with gold highlights, moderate sparkle effects, elegant swirling energy patterns, regal atmosphere',
            'epic': 'brilliant oranges and crimson reds with platinum accents, intense radiant glow, dynamic flame-like energy, powerful dramatic lighting',
            'legendary': 'radiant golds and bright yellows with diamond sparkles, majestic light rays, celestial auras, divine luminescence',
            'mythic': 'ethereal rainbow prismatic colors, cosmic nebula effects, otherworldly phenomena, transcendent magical energy'
        }
        
        # Get rarity-specific elements
        rarity_style = rarity_styles.get(rarity.lower(), 'neutral balanced tones with soft lighting')
        
        # Create detailed wallpaper-style prompt for full-card background
        prompt = f"""Create a stunning high-resolution digital wallpaper artwork with {rarity_style}.
        
        Style: Premium wallpaper quality, abstract gaming aesthetic, {rarity.lower()} tier luxury design
        Composition: Full-frame background suitable for card overlay, smooth flowing gradients
        Lighting: Sophisticated ambient lighting with depth, atmospheric effects, premium glow
        Patterns: Elegant abstract shapes, flowing energy streams, sophisticated geometric elements
        Quality: Ultra-high detail, professional digital art, Discord Nitro premium aesthetic
        
        Technical requirements: No text, no logos, no words, pure visual artwork, perfect for card background
        Mood: Valuable gaming reward, premium collectible, luxurious rarity tier
        
        Create beautiful abstract artwork that captures the essence of {rarity.lower()} rarity gaming rewards 
        with sophisticated visual elements that work perfectly as a full-card background."""
        
        return prompt
    
    async def generate_artwork_openai(self, prompt: str, size: str = "1024x1024") -> Optional[bytes]:
        """Generate artwork using OpenAI DALL-E."""
        if not self.openai_client:
            return None
            
        try:
            response = self.openai_client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size=size,
                quality="standard",
                n=1,
            )
            
            # Download the generated image
            image_url = response.data[0].url
            async with aiohttp.ClientSession() as session:
                async with session.get(image_url) as resp:
                    if resp.status == 200:
                        image_data = await resp.read()
                        logger.info(f"Successfully generated artwork with OpenAI DALL-E")
                        return image_data
                        
        except Exception as e:
            logger.error(f"OpenAI artwork generation failed: {e}")
            return None
    
    def generate_artwork_gemini(self, prompt: str) -> Optional[bytes]:
        """Generate artwork using Gemini AI with backup failover."""
        # Try primary Gemini client first
        if self.gemini_client:
            try:
                response = self.gemini_client.models.generate_content(
                    model="gemini-2.0-flash-exp",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_modalities=['TEXT', 'IMAGE']
                    )
                )
                
                if response.candidates and response.candidates[0].content:
                    content = response.candidates[0].content
                    for part in content.parts:
                        if part.inline_data and part.inline_data.data:
                            logger.info("Successfully generated artwork with primary Gemini AI")
                            return part.inline_data.data
                            
            except Exception as e:
                logger.error(f"Primary Gemini client failed: {e}")
        
        # Try backup Gemini client if primary failed and backup is available
        if self.gemini_client_backup:
            try:
                response = self.gemini_client_backup.models.generate_content(
                    model="gemini-2.0-flash-exp",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_modalities=['TEXT', 'IMAGE']
                    )
                )
                
                if response.candidates and response.candidates[0].content:
                    content = response.candidates[0].content
                    for part in content.parts:
                        if part.inline_data and part.inline_data.data:
                            logger.info("Successfully generated artwork with backup Gemini AI")
                            return part.inline_data.data
                            
            except Exception as e:
                logger.error(f"Backup Gemini client failed: {e}")
        
        logger.error("All Gemini clients failed")
        return None
    
    async def generate_prize_artwork(self, prize_name: str, prize_description: str, rarity: str, game_theme: str = None) -> Optional[Image.Image]:
        """Generate artwork for a prize and return as PIL Image."""
        
        # Generate the prompt
        prompt = self.generate_prize_artwork_prompt(prize_name, prize_description, rarity, game_theme)
        logger.info(f"Generated AI art prompt: {prompt}")
        
        # Try OpenAI first, then Gemini (with backup) as fallback
        image_data = None
        
        if self.openai_client:
            image_data = await self.generate_artwork_openai(prompt)
        
        if not image_data and (self.gemini_client or self.gemini_client_backup):
            image_data = self.generate_artwork_gemini(prompt)
        
        if image_data:
            try:
                # Convert bytes to PIL Image
                image = Image.open(io.BytesIO(image_data))
                return image
            except Exception as e:
                logger.error(f"Failed to convert image data to PIL Image: {e}")
                return None
        
        logger.warning("No AI art generation services available or all failed")
        return None
    
    def is_available(self) -> bool:
        """Check if any AI art generation service is available."""
        return self.openai_client is not None or self.gemini_client is not None or self.gemini_client_backup is not None
    
    def get_available_services(self) -> list:
        """Get list of available AI art generation services."""
        services = []
        if self.openai_client:
            services.append("OpenAI DALL-E")
        if self.gemini_client:
            services.append("Gemini AI (Primary)")
        if self.gemini_client_backup:
            services.append("Gemini AI (Backup)")
        return services

# Global instance
ai_art_generator = AIArtGenerator()