"""
Professional Gaming Stage Generator for Lootbox Winner Displays
Creates stunning podium stages with dramatic lighting for card showcases
"""

import os
import io
import aiohttp
from PIL import Image
import json

class StageGenerator:
    """Generate professional gaming stages for winner displays"""
    
    def __init__(self):
        self.stage_cache_path = "generated_artwork/winner_stage.png"
        self.stage_generated = False
        
    async def get_or_create_stage(self) -> Image.Image:
        """Get existing stage or create new one with AI"""
        
        # Check if stage already exists
        if os.path.exists(self.stage_cache_path):
            try:
                stage_img = Image.open(self.stage_cache_path)
                print(f"DEBUG: Using cached winner stage from {self.stage_cache_path}")
                return stage_img
            except Exception as e:
                print(f"DEBUG: Error loading cached stage: {e}")
        
        # Generate new stage with AI
        print("DEBUG: Generating new professional gaming stage with AI...")
        stage_img = await self.generate_gaming_stage()
        
        if stage_img:
            # Cache the stage for future use
            os.makedirs(os.path.dirname(self.stage_cache_path), exist_ok=True)
            stage_img.save(self.stage_cache_path, "PNG")
            print(f"DEBUG: Cached winner stage at {self.stage_cache_path}")
            
        return stage_img
    
    async def generate_gaming_stage(self) -> Image.Image:
        """Generate professional gaming stage with AI"""
        
        # Professional gaming stage prompt
        stage_prompt = """Create a stunning professional esports tournament stage background for showcasing prize cards. 
        
        VISUAL COMPOSITION:
        - Central elevated podium/platform with dramatic spotlighting from above
        - Professional gaming arena atmosphere with neon accent lighting 
        - Dark atmospheric background with subtle blue and purple stage lighting
        - Multiple light sources creating depth and drama
        - Professional esports tournament venue aesthetic
        - Sleek modern stage design with geometric patterns
        
        LIGHTING EFFECTS:
        - Bright white spotlights illuminating center podium area
        - Colorful RGB accent lighting (blue, purple, cyan) around stage edges
        - Dramatic rim lighting and atmospheric fog/haze effects
        - Professional broadcast lighting setup
        - Light rays and beam effects creating excitement
        
        STAGE ELEMENTS:
        - Elevated central platform/podium for card placement
        - Professional tournament backdrop with geometric designs
        - Modern tech-inspired stage architecture
        - Subtle gaming-themed decorative elements
        - High-end production value appearance
        
        COLOR PALETTE:
        - Deep dark background (near black) for contrast
        - Bright white central lighting on podium
        - Cool blue and purple accent lighting
        - Subtle cyan and teal highlights
        - Professional broadcast lighting colors
        
        TECHNICAL REQUIREMENTS:
        - 700x650 pixel dimensions for Discord embeds
        - Central focus area perfectly lit for card overlay
        - Professional tournament broadcast quality
        - High contrast lighting for text readability
        - Cinematic depth and atmosphere
        
        CRITICAL REQUIREMENTS:
        - ABSOLUTELY NO TEXT, NO WORDS, NO LETTERS, NO LOGOS
        - PURELY VISUAL STAGE BACKGROUND ONLY
        - NO READABLE CHARACTERS OR SYMBOLS
        - CLEAN PROFESSIONAL STAGE FOR CARD OVERLAY
        - TOURNAMENT-QUALITY PRODUCTION VALUE
        
        Create a breathtaking esports stage that would be used in major gaming tournaments for prize reveals."""
        
        # Try generating with available AI services (OpenAI + Gemini)
        try:
            # Try OpenAI DALL-E first
            stage_img = await self.generate_with_openai(stage_prompt)
            if stage_img:
                print("DEBUG: Successfully generated gaming stage with OpenAI DALL-E")
                return stage_img
        except Exception as e:
            print(f"DEBUG: OpenAI generation failed: {e}")
        
        try:
            # Try Primary Gemini
            stage_img = await self.generate_with_gemini(stage_prompt, use_backup=False)
            if stage_img:
                print("DEBUG: Successfully generated gaming stage with Primary Gemini")
                return stage_img
        except Exception as e:
            print(f"DEBUG: Primary Gemini generation failed: {e}")
        
        try:
            # Try Backup Gemini
            stage_img = await self.generate_with_gemini(stage_prompt, use_backup=True)
            if stage_img:
                print("DEBUG: Successfully generated gaming stage with Backup Gemini")
                return stage_img
        except Exception as e:
            print(f"DEBUG: Backup Gemini generation failed: {e}")
        
        # Create fallback stage if AI fails
        print("DEBUG: AI generation failed, creating fallback stage")
        return self.create_fallback_stage()
    
    def create_fallback_stage(self) -> Image.Image:
        """Create professional fallback stage if AI generation fails"""
        from PIL import ImageDraw, ImageFilter
        
        # Create base stage image
        stage = Image.new('RGB', (700, 650), (8, 12, 20))  # Very dark background
        draw = ImageDraw.Draw(stage)
        
        # Create central podium area with gradient lighting
        center_x, center_y = 350, 325
        
        # Create multiple light circles for professional lighting effect
        light_layers = [
            (120, (255, 255, 255, 100)),  # Bright center spot
            (180, (200, 220, 255, 60)),   # Cool blue ring
            (240, (150, 180, 255, 30)),   # Outer blue glow
            (300, (100, 140, 200, 15)),   # Atmospheric edge
        ]
        
        for radius, color in light_layers:
            # Create circular gradient for each light layer
            light_overlay = Image.new('RGBA', (700, 650), (0, 0, 0, 0))
            light_draw = ImageDraw.Draw(light_overlay)
            
            # Draw filled circle with color
            left = center_x - radius
            top = center_y - radius
            right = center_x + radius
            bottom = center_y + radius
            
            light_draw.ellipse([left, top, right, bottom], fill=color)
            
            # Apply blur for soft lighting effect
            light_overlay = light_overlay.filter(ImageFilter.GaussianBlur(radius=radius//8))
            
            # Composite onto stage
            stage = Image.alpha_composite(stage.convert('RGBA'), light_overlay).convert('RGB')
        
        # Add subtle geometric stage elements
        # Stage platform outline
        platform_y = center_y + 100
        draw.rectangle([100, platform_y, 600, platform_y + 20], fill=(40, 50, 80))
        draw.rectangle([150, platform_y - 10, 550, platform_y], fill=(60, 70, 100))
        
        # Side accent lighting
        for x in [50, 650]:
            accent_overlay = Image.new('RGBA', (700, 650), (0, 0, 0, 0))
            accent_draw = ImageDraw.Draw(accent_overlay)
            accent_draw.rectangle([x-30, 100, x+30, 550], fill=(100, 150, 255, 40))
            accent_overlay = accent_overlay.filter(ImageFilter.GaussianBlur(radius=20))
            stage = Image.alpha_composite(stage.convert('RGBA'), accent_overlay).convert('RGB')
        
        print("DEBUG: Created professional fallback gaming stage")
        return stage.convert('RGBA')

    async def create_winner_stage_background(self, card_img: Image.Image, prize_name: str) -> Image.Image:
        """Create complete winner display with stage background and card"""
        
        # Get or generate the professional stage
        stage_bg = await self.get_or_create_stage()
        
        if not stage_bg:
            print("DEBUG: Failed to get stage background")
            return None
        
        # Ensure stage is RGBA and correct size
        if stage_bg.mode != 'RGBA':
            stage_bg = stage_bg.convert('RGBA')
        
        if stage_bg.size != (700, 650):
            stage_bg = stage_bg.resize((700, 650), Image.Resampling.LANCZOS)
        
        # Calculate card positioning on stage
        card_width, card_height = 280, 420
        card_x = (700 - card_width) // 2  # Center horizontally
        card_y = 80  # Position with space for text below
        
        # Ensure card is RGBA
        if card_img.mode != 'RGBA':
            card_img = card_img.convert('RGBA')
        
        # Resize card if needed
        if card_img.size != (card_width, card_height):
            card_img = card_img.resize((card_width, card_height), Image.Resampling.LANCZOS)
        
        # Composite card onto stage
        final_img = stage_bg.copy()
        final_img.paste(card_img, (card_x, card_y), card_img)
        
        # Add professional winner text
        from PIL import ImageDraw, ImageFont
        draw = ImageDraw.Draw(final_img)
        
        try:
            # Try to load fonts with much larger sizes for maximum readability
            winner_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVu-Bold.ttf", 140)  # Increased from 120 to 140
            congrats_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVu-Bold.ttf", 84)  # Increased from 72 to 84
        except:
            # Fallback to default fonts with maximum size
            winner_font = ImageFont.load_default()
            congrats_font = ImageFont.load_default()
        
        # Winner text positioning with much larger font
        winner_text = "🏆 WINNER! 🏆"
        winner_bbox = draw.textbbox((0, 0), winner_text, font=winner_font)
        winner_width = winner_bbox[2] - winner_bbox[0]
        winner_x = (700 - winner_width) // 2
        winner_y = 5  # Adjusted for much larger text
        
        # Draw winner text with enhanced golden glow
        for offset in [(4, 4), (3, 3), (2, 2), (1, 1), (0, 0)]:  # More glow layers for bigger text
            color = (255, 215, 0) if offset == (0, 0) else (139, 117, 0)
            draw.text((winner_x + offset[0], winner_y + offset[1]), winner_text, 
                     fill=color, font=winner_font)
        
        # Congratulations text with larger font
        congrats_text = "CONGRATULATIONS!"
        congrats_bbox = draw.textbbox((0, 0), congrats_text, font=congrats_font)
        congrats_width = congrats_bbox[2] - congrats_bbox[0]
        congrats_x = (700 - congrats_width) // 2
        congrats_y = card_y + card_height + 40  # Adjusted spacing for larger text
        
        # Draw congratulations text with enhanced glow
        for offset in [(3, 3), (2, 2), (1, 1), (0, 0)]:  # More glow for bigger text
            color = (255, 255, 255) if offset == (0, 0) else (100, 100, 100)
            draw.text((congrats_x + offset[0], congrats_y + offset[1]), congrats_text, 
                     fill=color, font=congrats_font)
        
        print(f"DEBUG: Created professional winner stage display for {prize_name}")
        return final_img
    
    async def generate_with_openai(self, prompt: str) -> Image.Image:
        """Generate stage using OpenAI DALL-E"""
        import openai
        
        try:
            openai_client = openai.OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
            
            response = openai_client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                n=1,
                size="1024x1024",
                quality="hd"
            )
            
            # Download the generated image
            image_url = response.data[0].url
            async with aiohttp.ClientSession() as session:
                async with session.get(image_url) as resp:
                    if resp.status == 200:
                        image_data = await resp.read()
                        img = Image.open(io.BytesIO(image_data))
                        
                        # Resize to our target dimensions
                        img = img.resize((700, 650), Image.Resampling.LANCZOS)
                        return img.convert('RGBA')
            
        except Exception as e:
            print(f"DEBUG: OpenAI DALL-E error: {e}")
            return None
    
    async def generate_with_gemini(self, prompt: str, use_backup: bool = False) -> Image.Image:
        """Generate stage using Google Gemini"""
        import google.genai as genai
        from google.genai import types
        
        try:
            # Use appropriate API key
            api_key = os.environ.get("GEMINI_API_KEY_BACKUP" if use_backup else "GEMINI_API_KEY")
            if not api_key:
                print(f"DEBUG: {'Backup' if use_backup else 'Primary'} Gemini API key not found")
                return None
            
            client = genai.Client(api_key=api_key)
            
            response = client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE']
                )
            )
            
            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    for part in candidate.content.parts:
                        if part.inline_data and part.inline_data.data:
                            # Load image from inline data
                            img = Image.open(io.BytesIO(part.inline_data.data))
                            
                            # Resize to our target dimensions
                            img = img.resize((700, 650), Image.Resampling.LANCZOS)
                            return img.convert('RGBA')
            
        except Exception as e:
            print(f"DEBUG: {'Backup' if use_backup else 'Primary'} Gemini error: {e}")
            return None