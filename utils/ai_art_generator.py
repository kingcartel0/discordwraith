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
        
        # Create prize-specific contextual elements that incorporate the prize name
        prize_elements = self._get_prize_visual_elements(prize_name, prize_description, game_theme)
        
        # Game-specific Discord styling
        game_context = ""
        if game_theme:
            game_context = f"with {game_theme.lower()} gaming aesthetic integrated into Discord design, "
        
        # Create detailed Discord-themed wallpaper-style prompt for full-card background
        # EXPLICITLY include the prize name in the thematic description
        prompt = f"""Create a stunning high-resolution abstract digital artwork for the Discord gaming prize "{prize_name}" with {rarity_style}.
        
        PRIZE THEME: Design abstract visual elements that thematically represent "{prize_name}" through {prize_elements} with sophisticated Discord gaming aesthetics.
        
        DISCORD COLOR PALETTE: Authentic Discord theme colors:
        - Primary: Dark grays (#36393F, #2C2F33, #23272A) with subtle Discord texture
        - Accent: Discord blurple (#5865F2, #7289DA) for energy effects  
        - Success: Discord green (#43B581) for positive elements
        - Premium: Discord orange-yellow (#FAA61A, #FEE75C) for premium highlights
        - Create smooth Discord-style gradients that enhance the "{prize_name}" theme
        
        VISUAL COMPOSITION FOR "{prize_name}": 
        - Full-frame background (400x600 pixels, 2:3 aspect ratio) suitable for Discord card overlay
        - Sophisticated Discord ambient lighting with depth and atmospheric effects
        - Premium Discord glow effects and energy patterns representing "{prize_name}"
        - Elegant abstract shapes and flowing energy streams that evoke "{prize_name}"
        - Sophisticated geometric elements that abstractly represent the concept of "{prize_name}"
        
        CRITICAL REQUIREMENTS:
        - ABSOLUTELY NO TEXT, NO WORDS, NO LETTERS, NO LOGOS, NO READABLE CONTENT WHATSOEVER
        - PURELY ABSTRACT VISUAL ARTWORK ONLY - NO WRITTEN CHARACTERS OF ANY KIND
        - NO READABLE SYMBOLS, NO "AI GENERATED" TEXT, NO WATERMARKS OF ANY KIND
        - CLEAN ARTISTIC BACKGROUND FOR DISCORD CARD TEXT OVERLAY
        - Ultra-high detail, professional Discord-themed digital art
        - Premium Discord aesthetic with modern UI gradients
        - Perfect Discord card background with text overlay support
        
        MOOD & THEME FOR "{prize_name}": 
        Valuable Discord gaming reward aesthetic representing "{prize_name}", premium collectible feel, luxurious {rarity.lower()} tier presentation in Discord style.
        
        {game_context}Create beautiful abstract Discord-themed artwork that captures the essence of "{prize_name}" thematically 
        with sophisticated visual elements that work perfectly as a Discord card background while maintaining clear thematic connection to "{prize_name}".
        
        ABSOLUTE REQUIREMENT: ZERO TEXT, ZERO LOGOS, ZERO READABLE CONTENT - ONLY PURE ABSTRACT VISUAL ART REPRESENTING "{prize_name}" IN DISCORD THEME."""
        
        return prompt
    
    def _get_prize_visual_elements(self, prize_name: str, prize_description: str, game_theme: str = None) -> str:
        """Generate contextual visual elements based on prize name and description."""
        
        # Analyze prize name for key elements
        name_lower = prize_name.lower()
        desc_lower = prize_description.lower() if prize_description else ""
        
        # Create base thematic description that incorporates the prize name
        base_theme = f"abstract visual representation of '{prize_name}'"
        
        # Currency-based prizes - NO SYMBOLS OR TEXT
        if any(word in name_lower for word in ['bitcoin', 'btc', 'crypto', 'coin', 'currency']):
            return f"{base_theme} through digital cryptocurrency themes with abstract blockchain patterns, golden hexagonal networks, crypto energy visualizations for '{prize_name}', digital flowing effects, blockchain geometric patterns, cyberpunk financial aesthetics with glowing circuits representing '{prize_name}'"
        
        elif any(word in name_lower for word in ['ethereum', 'eth']):
            return f"{base_theme} through diamond crystal structures, blue-purple energy networks, abstract geometric patterns representing '{prize_name}', decentralized web visualizations, crystal formations with ethereal glow effects themed around '{prize_name}'"
        
        elif any(word in name_lower for word in ['dollars', 'cash', 'money', 'cartel']):
            return f"{base_theme} through luxury wealth themes with golden flowing patterns representing '{prize_name}', cash stream effects, premium wealth visualization for '{prize_name}', luxury financial elements, golden energy streams with elegant flow themed around '{prize_name}'"
        
        # Gaming-specific elements
        elif any(word in name_lower for word in ['weapon', 'sword', 'gun', 'blade', 'axe']):
            return f"{base_theme} through weapon-themed abstract patterns with metallic textures representing '{prize_name}', sharp geometric forms, combat energy effects for '{prize_name}', weapon silhouettes, battle-ready aesthetics in Discord style themed around '{prize_name}'"
        
        elif any(word in name_lower for word in ['armor', 'shield', 'helmet', 'gear']):
            return f"{base_theme} through protective armor themes with defensive patterns representing '{prize_name}', shield-like geometric forms, metallic protective textures for '{prize_name}', guardian energy auras, defensive barriers in Discord aesthetic themed around '{prize_name}'"
        
        elif any(word in name_lower for word in ['skin', 'cosmetic', 'appearance']):
            return f"{base_theme} through cosmetic beauty themes with stylish patterns representing '{prize_name}', fashion-inspired geometric designs, aesthetic enhancement effects for '{prize_name}', style transformation visuals, beauty upgrade elements in Discord style themed around '{prize_name}'"
        
        elif any(word in name_lower for word in ['character', 'hero', 'avatar']):
            return f"{base_theme} through character-themed patterns with heroic energy auras representing '{prize_name}', avatar transformation effects, character power visualizations for '{prize_name}', heroic essence patterns, identity enhancement themes in Discord design themed around '{prize_name}'"
        
        elif any(word in name_lower for word in ['bonus', 'multiplier', 'boost']):
            return f"{base_theme} through power-up enhancement themes with amplification patterns representing '{prize_name}', boost energy effects, multiplier geometric designs for '{prize_name}', acceleration visualizations, enhancement auras in Discord aesthetic themed around '{prize_name}'"
        
        elif any(word in name_lower for word in ['jackpot', 'lottery', 'prize', 'reward']):
            return f"{base_theme} through jackpot celebration themes with winner energy effects representing '{prize_name}', prize celebration patterns, lottery excitement visualizations for '{prize_name}', reward achievement auras, victory celebration elements in Discord style themed around '{prize_name}'"
        
        # Game-specific themes
        elif game_theme:
            game_lower = game_theme.lower()
            if 'overwatch' in game_lower:
                return f"{base_theme} through Overwatch-inspired futuristic themes with hero energy effects representing '{prize_name}', omnic-style geometric patterns, payload mission aesthetics for '{prize_name}', hero ability visualizations in Discord design themed around '{prize_name}'"
            elif 'csgo' in game_lower or 'counter-strike' in game_lower:
                return f"{base_theme} through Counter-Strike tactical themes with bomb defusal patterns representing '{prize_name}', tactical equipment aesthetics, competitive esports energy for '{prize_name}', precision shooting visualizations in Discord style themed around '{prize_name}'"
            elif 'valorant' in game_lower:
                return f"{base_theme} through Valorant tactical shooter themes with agent ability effects representing '{prize_name}', spike defusal patterns, tactical precision aesthetics for '{prize_name}', competitive gaming energy in Discord design themed around '{prize_name}'"
            elif 'fortnite' in game_lower:
                return f"{base_theme} through Fortnite battle royale themes with building construction patterns representing '{prize_name}', storm circle effects, victory royale aesthetics for '{prize_name}', creative building visualizations in Discord style themed around '{prize_name}'"
            elif 'apex' in game_lower:
                return f"{base_theme} through Apex Legends battle royale themes with legend ability effects representing '{prize_name}', ring closing patterns, champion squad aesthetics for '{prize_name}', arena combat visualizations in Discord design themed around '{prize_name}'"
        
        # Rarity-based or general themes
        elif any(word in name_lower for word in ['rare', 'epic', 'legendary', 'mythic', 'special']):
            return f"{base_theme} through premium collectible themes with rare item auras representing '{prize_name}', legendary energy effects, mythical power visualizations for '{prize_name}', special edition patterns, exclusive collector aesthetics in Discord style themed around '{prize_name}'"
        
        elif any(word in name_lower for word in ['mystery', 'unknown', 'surprise']):
            return f"{base_theme} through mysterious themes with unknown energy effects representing '{prize_name}', surprise revelation patterns, mystery box aesthetics for '{prize_name}', hidden treasure visualizations, enigmatic discovery elements in Discord design themed around '{prize_name}'"
        
        # Default contextual elements that always include the prize name
        else:
            return f"{base_theme} through abstract gaming prize themes representing '{prize_name}' with sophisticated reward visualization patterns, premium collectible aesthetics for '{prize_name}', valuable gaming item energy effects, Discord-themed prize celebration elements specifically designed around the concept of '{prize_name}'"
    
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
    
    async def generate_artwork(self, prompt: str, width: int = 400, height: int = 600) -> Optional[Image.Image]:
        """Generate artwork with specified dimensions and return as PIL Image."""
        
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
                # Resize to requested dimensions
                image = image.resize((width, height), Image.Resampling.LANCZOS)
                logger.info(f"AI artwork resized to {width}x{height}")
                return image
            except Exception as e:
                logger.error(f"Failed to convert image data to PIL Image: {e}")
                return None
        
        logger.warning("No AI art generation services available or all failed")
        return None

    async def generate_prize_artwork(self, prize_name: str, prize_description: str, rarity: str, game_theme: str = None) -> Optional[Image.Image]:
        """Generate artwork for a prize and return as PIL Image."""
        
        # Generate the prompt
        prompt = self.generate_prize_artwork_prompt(prize_name, prize_description, rarity, game_theme)
        logger.info(f"Generated AI art prompt: {prompt}")
        
        # Use the main generate_artwork method
        return await self.generate_artwork(prompt, 400, 600)
    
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