"""
Pilmoji Integration for Emoji Support in Lootbox System
Handles emoji rendering in images for complete emoji-free interface
"""

import os
import logging
from PIL import Image, ImageDraw, ImageFont
try:
    from pilmoji import Pilmoji
    PILMOJI_AVAILABLE = True
except (ImportError, AttributeError):
    PILMOJI_AVAILABLE = False
    Pilmoji = None

logger = logging.getLogger(__name__)

class PilmojiIntegration:
    """Handle emoji rendering using Pilmoji for image generation"""
    
    def __init__(self):
        self.default_font_path = self._get_default_font()
        self.emoji_cache = {}
        
    def _get_default_font(self):
        """Get default font path for emoji rendering"""
        font_paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Arial.ttf",
            "/Windows/Fonts/arial.ttf",
            "fonts/DejaVuSans.ttf",
            "DejaVuSans.ttf"
        ]
        
        for font_path in font_paths:
            if os.path.exists(font_path):
                return font_path
        
        return None
    
    def render_text_with_emoji(self, image: Image.Image, text: str, position: tuple, 
                              font_size: int = 16, color: tuple = (255, 255, 255, 255)):
        """
        Render text with emoji support on an image
        
        Args:
            image: PIL Image object to draw on
            text: Text containing emojis to render
            position: (x, y) position to draw text
            font_size: Size of the font
            color: Color tuple (r, g, b, a)
        """
        try:
            # Load font
            if self.default_font_path:
                font = ImageFont.truetype(self.default_font_path, font_size)
            else:
                font = ImageFont.load_default()
            
            # For emoji-free interface, always use clean text
            clean_text = self._remove_emojis(text)
            
            # Use regular text rendering (no emoji support as per user request)
            draw = ImageDraw.Draw(image)
            draw.text(position, clean_text, fill=color, font=font)
                
        except Exception as e:
            logger.error(f"Error rendering text: {e}")
            # Fallback to regular text rendering without emojis
            draw = ImageDraw.Draw(image)
            clean_text = self._remove_emojis(text)
            draw.text(position, clean_text, fill=color, font=font)
    
    def _remove_emojis(self, text: str) -> str:
        """Remove emojis from text for fallback rendering"""
        import re
        # Remove emoji characters
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # emoticons
            "\U0001F300-\U0001F5FF"  # symbols & pictographs
            "\U0001F680-\U0001F6FF"  # transport & map symbols
            "\U0001F1E0-\U0001F1FF"  # flags (iOS)
            "\U00002500-\U00002BEF"  # chinese char
            "\U00002702-\U000027B0"
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "\U0001f926-\U0001f937"
            "\U00010000-\U0010ffff"
            "\u2640-\u2642" 
            "\u2600-\u2B55"
            "\u200d"
            "\u23cf"
            "\u23e9"
            "\u231a"
            "\ufe0f"  # dingbats
            "\u3030"
            "]+",
            flags=re.UNICODE
        )
        return emoji_pattern.sub(r'', text)
    
    def create_emoji_free_text_image(self, text: str, font_size: int = 16, 
                                   color: tuple = (255, 255, 255, 255),
                                   background_color: tuple = (0, 0, 0, 0)) -> Image.Image:
        """
        Create an image with text but no emojis (completely emoji-free interface)
        
        Args:
            text: Text to render (emojis will be removed)
            font_size: Size of the font
            color: Text color
            background_color: Background color
            
        Returns:
            PIL Image with emoji-free text rendered
        """
        try:
            # Remove ALL emojis from text for completely emoji-free interface
            clean_text = self._remove_emojis(text)
            
            # Load font
            if self.default_font_path:
                font = ImageFont.truetype(self.default_font_path, font_size)
            else:
                font = ImageFont.load_default()
            
            # Calculate text size
            temp_img = Image.new('RGBA', (1, 1), background_color)
            temp_draw = ImageDraw.Draw(temp_img)
            bbox = temp_draw.textbbox((0, 0), clean_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Create image with proper size
            img = Image.new('RGBA', (text_width + 20, text_height + 20), background_color)
            draw = ImageDraw.Draw(img)
            
            # Draw emoji-free text
            draw.text((10, 10), clean_text, fill=color, font=font)
            
            return img
            
        except Exception as e:
            logger.error(f"Error creating emoji-free text image: {e}")
            # Return minimal fallback image
            return Image.new('RGBA', (100, 30), background_color)
    
    def get_clean_text(self, text: str) -> str:
        """Get text with emojis removed"""
        return self._remove_emojis(text)
    
    def has_emojis(self, text: str) -> bool:
        """Check if text contains emojis"""
        return len(text) != len(self._remove_emojis(text))