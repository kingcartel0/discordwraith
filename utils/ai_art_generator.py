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
        """Generate a detailed Discord-themed prompt for AI art generation based on prize details."""
        
        # Discord-themed rarity-based wallpaper style elements
        rarity_styles = {
            'common': 'Discord dark theme gray (#36393F) with subtle blue (#7289DA) highlights, soft Discord ambient lighting, minimalist Discord UI patterns, calm Discord interface atmosphere',
            'uncommon': 'Discord green (#43B581) with silver accents, Discord success color luminescence, geometric Discord patterns, sophisticated Discord elegance',
            'rare': 'Discord blurple (#5865F2) with gold highlights, Discord brand color sparkle effects, elegant Discord swirling energy patterns, regal Discord atmosphere',
            'epic': 'Discord purple (#7289DA) with platinum accents, intense Discord radiant glow, dynamic Discord flame-like energy, powerful Discord dramatic lighting',
            'legendary': 'Discord orange (#FAA61A) with diamond sparkles, Discord Nitro premium light rays, celestial Discord auras, divine Discord luminescence',
            'mythic': 'Discord gold (#FEE75C) with rainbow prismatic colors, cosmic Discord nebula effects, otherworldly Discord phenomena, transcendent Discord magical energy'
        }
        
        # Get rarity-specific elements
        rarity_style = rarity_styles.get(rarity.lower(), 'Discord neutral balanced tones with soft Discord lighting')
        
        # Include prize name and description for better context
        prize_context = f"representing the '{prize_name}' prize"
        if prize_description:
            prize_context += f" ({prize_description})"
        
        # Game-specific Discord styling
        game_context = ""
        if game_theme:
            game_context = f"with {game_theme} gaming elements in Discord aesthetic, "
        
        # Create detailed Discord-themed wallpaper-style prompt for full-card background
        prompt = f"""Create a stunning high-resolution Discord-themed digital wallpaper artwork {prize_context} with {rarity_style}.
        
        Style: Premium Discord Nitro wallpaper quality, abstract gaming aesthetic, {rarity.lower()} tier luxury Discord design
        Discord Theme: Use Discord's signature dark theme colors, modern Discord UI gradients, Discord's visual language
        Composition: Full-frame background suitable for Discord card overlay, smooth flowing Discord-style gradients
        Lighting: Sophisticated Discord ambient lighting with depth, atmospheric effects, premium Discord glow
        Patterns: Elegant abstract shapes, flowing energy streams, sophisticated geometric elements in Discord style
        Quality: Ultra-high detail, professional digital art, Discord Nitro premium aesthetic
        
        Technical requirements: No text, no logos, no words, pure visual artwork, perfect for Discord card background
        Mood: Valuable Discord gaming reward, premium Discord collectible, luxurious Discord rarity tier
        
        {game_context}Create beautiful abstract Discord-themed artwork that captures the essence of {rarity.lower()} rarity gaming rewards 
        with sophisticated visual elements that work perfectly as a full-card Discord background."""
        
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