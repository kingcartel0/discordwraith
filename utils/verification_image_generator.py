#!/usr/bin/env python3
"""
Verification Image Generator - Creates custom verification completion images
with user's RSI profile picture overlaid on the verification background
"""

import aiohttp
import asyncio
from PIL import Image, ImageDraw
import io
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class VerificationImageGenerator:
    def __init__(self):
        self.background_path = "assets/verification_background.png"
        self.output_dir = "generated_artwork"
        
        # Create output directory if it doesn't exist
        os.makedirs(self.output_dir, exist_ok=True)
    
    async def create_verification_image(self, rsi_profile_url: str, user_id: int) -> Optional[str]:
        """
        Create a verification completion image by overlaying the RSI profile picture
        on the verification background.
        
        Args:
            rsi_profile_url: URL to the user's RSI profile picture
            user_id: Discord user ID for naming the output file
            
        Returns:
            Path to the generated image file, or None if failed
        """
        try:
            # Download the RSI profile picture
            profile_image = await self._download_image(rsi_profile_url)
            if not profile_image:
                logger.error(f"Failed to download RSI profile image from {rsi_profile_url}")
                return None
            
            # Load the background image
            if not os.path.exists(self.background_path):
                logger.error(f"Background image not found: {self.background_path}")
                return None
            
            background = Image.open(self.background_path).convert("RGBA")
            
            # Calculate the position and size for the profile picture
            # The transparent square appears to be roughly in the center
            bg_width, bg_height = background.size
            
            # Estimate the transparent square dimensions (adjust based on your image)
            square_width = int(bg_width * 0.3)  # Approximately 30% of background width
            square_height = int(bg_height * 0.5)  # Approximately 50% of background height
            
            # Position the profile picture in the center of the transparent square
            # The transparent square appears to be roughly centered horizontally and vertically
            square_x = int((bg_width - square_width) / 2)
            square_y = int((bg_height - square_height) / 2) - int(bg_height * 0.05)  # Slightly higher
            
            # Resize and crop the profile picture to fit the square
            profile_resized = self._prepare_profile_image(profile_image, square_width, square_height)
            
            # Create the final image
            final_image = background.copy()
            final_image.paste(profile_resized, (square_x, square_y), profile_resized)
            
            # Save the final image
            output_filename = f"verification_{user_id}.png"
            output_path = os.path.join(self.output_dir, output_filename)
            final_image.convert("RGB").save(output_path, "PNG", quality=95)
            
            logger.info(f"✅ Generated verification image: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"❌ Error creating verification image: {e}")
            return None
    
    async def _download_image(self, url: str) -> Optional[Image.Image]:
        """Download an image from URL and return as PIL Image"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        image_data = await response.read()
                        return Image.open(io.BytesIO(image_data)).convert("RGBA")
                    else:
                        logger.error(f"Failed to download image: HTTP {response.status}")
                        return None
        except Exception as e:
            logger.error(f"Error downloading image from {url}: {e}")
            return None
    
    def _prepare_profile_image(self, profile_image: Image.Image, target_width: int, target_height: int) -> Image.Image:
        """
        Prepare the profile image to fit perfectly in the transparent square
        """
        # Get original dimensions
        orig_width, orig_height = profile_image.size
        
        # Calculate scaling to fit within the target dimensions while maintaining aspect ratio
        scale_x = target_width / orig_width
        scale_y = target_height / orig_height
        scale = min(scale_x, scale_y)  # Use the smaller scale to ensure it fits
        
        # Calculate new dimensions
        new_width = int(orig_width * scale)
        new_height = int(orig_height * scale)
        
        # Resize the image
        resized_image = profile_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Create a new image with the target dimensions and transparent background
        final_image = Image.new("RGBA", (target_width, target_height), (0, 0, 0, 0))
        
        # Center the resized image
        paste_x = (target_width - new_width) // 2
        paste_y = (target_height - new_height) // 2
        
        final_image.paste(resized_image, (paste_x, paste_y), resized_image)
        
        return final_image

# Global instance
verification_image_generator = VerificationImageGenerator()