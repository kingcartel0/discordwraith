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
        
        # Create prize-specific contextual elements
        prize_elements = self._get_prize_visual_elements(prize_name, prize_description, game_theme)
        
        # Game-specific Discord styling
        game_context = ""
        if game_theme:
            game_context = f"with {game_theme.lower()} gaming aesthetic integrated into Discord design, "
        
        # Create detailed Discord-themed wallpaper-style prompt for full-card background
        prompt = f"""Create a stunning high-resolution abstract digital artwork for a gaming prize card background with {rarity_style}.
        
        VISUAL THEME: Abstract representation of {prize_elements} with sophisticated gaming aesthetics.
        
        COLOR PALETTE: Premium dark theme colors:
        - Primary: Dark grays (#36393F, #2C2F33, #23272A) with subtle texture
        - Accent: Blue-purple (#5865F2, #7289DA) for energy effects  
        - Success: Green (#43B581) for positive elements
        - Warning: Orange-yellow (#FAA61A, #FEE75C) for premium highlights
        - Create smooth gradients that enhance the thematic elements
        
        VISUAL COMPOSITION: 
        - Full-frame background (400x600 pixels, 2:3 aspect ratio) suitable for card overlay
        - Sophisticated ambient lighting with depth and atmospheric effects
        - Premium glow effects and energy patterns
        - Elegant abstract shapes and flowing energy streams
        - Sophisticated geometric elements that represent the prize theme
        
        CRITICAL REQUIREMENTS:
        - ABSOLUTELY NO TEXT, NO WORDS, NO LETTERS, NO LOGOS WHATSOEVER
        - PURELY ABSTRACT VISUAL ARTWORK ONLY
        - NO READABLE CHARACTERS OR SYMBOLS
        - NO "AI GENERATED" TEXT OR WATERMARKS
        - CLEAN ARTISTIC BACKGROUND FOR CARD OVERLAY
        - Ultra-high detail, professional digital art
        - Premium aesthetic with modern UI gradients
        - Perfect for card background with text overlay support
        
        MOOD & THEME: 
        Valuable gaming reward aesthetic, premium collectible feel, luxurious {rarity.lower()} tier presentation.
        
        {game_context}Create beautiful abstract artwork that captures the essence thematically 
        with sophisticated visual elements that work perfectly as a full-card background while maintaining clear thematic connection to the prize concept.
        
        REMEMBER: ZERO TEXT, ZERO LOGOS, ZERO READABLE CONTENT - ONLY PURE ABSTRACT VISUAL ART."""
        
        return prompt
    
    def _get_prize_visual_elements(self, prize_name: str, prize_description: str, game_theme: str = None) -> str:
        """Generate contextual visual elements based on prize name and description."""
        
        # Analyze prize name for key elements
        name_lower = prize_name.lower()
        desc_lower = prize_description.lower() if prize_description else ""
        
        # Currency-based prizes - NO SYMBOLS OR TEXT
        if any(word in name_lower for word in ['bitcoin', 'btc', 'crypto', 'coin', 'currency']):
            return "Digital cryptocurrency themes with abstract blockchain patterns, golden hexagonal networks, crypto energy visualizations, digital flowing effects, blockchain geometric patterns, cyberpunk financial aesthetics with glowing circuits"
        
        elif any(word in name_lower for word in ['ethereum', 'eth']):
            return "Diamond crystal structures, blue-purple energy networks, abstract geometric patterns, decentralized web visualizations, crystal formations with ethereal glow effects"
        
        elif any(word in name_lower for word in ['dollars', 'cash', 'money', 'cartel']):
            return "Luxury wealth themes with golden flowing patterns, cash stream effects, premium wealth visualization, luxury financial elements, golden energy streams with elegant flow"
        
        # Gaming-specific elements
        elif any(word in name_lower for word in ['weapon', 'sword', 'gun', 'blade', 'axe']):
            return "Weapon-themed abstract patterns with metallic textures, sharp geometric forms, combat energy effects, weapon silhouettes, battle-ready aesthetics in Discord style"
        
        elif any(word in name_lower for word in ['armor', 'shield', 'helmet', 'gear']):
            return "Protective armor themes with defensive patterns, shield-like geometric forms, metallic protective textures, guardian energy auras, defensive barriers in Discord aesthetic"
        
        elif any(word in name_lower for word in ['skin', 'cosmetic', 'appearance']):
            return "Cosmetic beauty themes with stylish patterns, fashion-inspired geometric designs, aesthetic enhancement effects, style transformation visuals, beauty upgrade elements in Discord style"
        
        elif any(word in name_lower for word in ['character', 'hero', 'avatar']):
            return "Character-themed patterns with heroic energy auras, avatar transformation effects, character power visualizations, heroic essence patterns, identity enhancement themes in Discord design"
        
        elif any(word in name_lower for word in ['bonus', 'multiplier', 'boost']):
            return "Power-up enhancement themes with amplification patterns, boost energy effects, multiplier geometric designs, acceleration visualizations, enhancement auras in Discord aesthetic"
        
        elif any(word in name_lower for word in ['jackpot', 'lottery', 'prize', 'reward']):
            return "Jackpot celebration themes with winner energy effects, prize celebration patterns, lottery excitement visualizations, reward achievement auras, victory celebration elements in Discord style"
        
        # Game-specific themes
        elif game_theme:
            game_lower = game_theme.lower()
            if 'overwatch' in game_lower:
                return "Overwatch-inspired futuristic themes with hero energy effects, omnic-style geometric patterns, payload mission aesthetics, hero ability visualizations in Discord design"
            elif 'csgo' in game_lower or 'counter-strike' in game_lower:
                return "Counter-Strike tactical themes with bomb defusal patterns, tactical equipment aesthetics, competitive esports energy, precision shooting visualizations in Discord style"
            elif 'valorant' in game_lower:
                return "Valorant tactical shooter themes with agent ability effects, spike defusal patterns, tactical precision aesthetics, competitive gaming energy in Discord design"
            elif 'fortnite' in game_lower:
                return "Fortnite battle royale themes with building construction patterns, storm circle effects, victory royale aesthetics, creative building visualizations in Discord style"
            elif 'apex' in game_lower:
                return "Apex Legends battle royale themes with legend ability effects, ring closing patterns, champion squad aesthetics, arena combat visualizations in Discord design"
        
        # Rarity-based or general themes
        elif any(word in name_lower for word in ['rare', 'epic', 'legendary', 'mythic', 'special']):
            return "Premium collectible themes with rare item auras, legendary energy effects, mythical power visualizations, special edition patterns, exclusive collector aesthetics in Discord style"
        
        elif any(word in name_lower for word in ['mystery', 'unknown', 'surprise']):
            return "Mysterious themes with unknown energy effects, surprise revelation patterns, mystery box aesthetics, hidden treasure visualizations, enigmatic discovery elements in Discord design"
        
        # Default contextual elements
        else:
            return f"Abstract gaming prize themes representing '{prize_name}' with sophisticated reward visualization patterns, premium collectible aesthetics, valuable gaming item energy effects, Discord-themed prize celebration elements"
    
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
        
        # Try Gemini first (no rate limits), then OpenAI as fallback
        image_data = None
        
        # Gemini AI (primary and backup)
        if self.gemini_client or self.gemini_client_backup:
            image_data = self.generate_artwork_gemini(prompt)
        
        # OpenAI DALL-E fallback (has rate limits)
        if not image_data and self.openai_client:
            image_data = await self.generate_artwork_openai(prompt)
        
        if image_data:
            try:
                # Convert bytes to PIL Image
                image = Image.open(io.BytesIO(image_data))
                # Optimize dimensions for lootbox cards (prevent squishing in spinning animation)
                # Use 400x600 for proper card aspect ratio (2:3 ratio)
                image = image.resize((400, 600), Image.Resampling.LANCZOS)
                logger.info(f"AI artwork optimized to 400x600 for lootbox cards")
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
        if self.gemini_client:
            services.append("Gemini AI (Primary)")
        if self.gemini_client_backup:
            services.append("Gemini AI (Backup)")
        if self.openai_client:
            services.append("OpenAI DALL-E")
        return services

# Global instance
ai_art_generator = AIArtGenerator()