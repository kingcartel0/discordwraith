#!/usr/bin/env python3
"""
RSI Profile Generator - Creates custom verification complete images with RSI profile data
"""

import aiohttp
import asyncio
from PIL import Image, ImageDraw, ImageFont
import io
import os
import logging
from typing import Optional, Dict, Any
import tempfile

logger = logging.getLogger(__name__)

async def generate_rsi_profile_image(profile_data: Dict[str, Any], rsi_handle: str, display_title: Optional[str] = None) -> Optional[io.BytesIO]:
    """
    Generate a verification complete image with RSI profile data and avatar using custom background
    
    Args:
        profile_data: Dictionary containing RSI profile information
        rsi_handle: The RSI handle
        display_title: The user's title/rank
        
    Returns:
        BytesIO object containing the generated image, or None if failed
    """
    try:
        # Try to get avatar URL from profile data
        avatar_url = None
        if profile_data:
            avatar_url = profile_data.get('avatar_url') or profile_data.get('profile_image')
        
        # If no avatar URL, use default RSI placeholder
        if not avatar_url:
            avatar_url = "https://i.ibb.co/60WFJZpv/0rsibrick.png"
        
        # Load the new yellow WELCOME background template
        try:
            background_path = "./assets/verification_background.png"
            logger.info(f"Attempting to load new yellow WELCOME background from: {background_path}")
            
            if os.path.exists(background_path):
                background_image = Image.open(background_path).convert("RGBA")
                image = background_image.copy()
                width, height = image.size
                logger.info(f"Successfully loaded new yellow WELCOME background: {width}x{height}")
            else:
                logger.warning(f"New yellow WELCOME background not found at {background_path}")
                # Fallback to simple background if template not found
                width, height = 790, 540
                image = Image.new('RGB', (width, height), (65, 130, 200))
                logger.info("Using fallback background")
        except Exception as e:
            logger.error(f"Failed to load background template: {e}")
            # Fallback to simple background
            width, height = 790, 540
            image = Image.new('RGB', (width, height), (65, 130, 200))
            logger.info("Using fallback background due to error")
        
        draw = ImageDraw.Draw(image)
        
        # Try to use a better font if available
        try:
            # Try to load a decent font
            font_large = ImageFont.truetype("arial.ttf", 32)
            font_medium = ImageFont.truetype("arial.ttf", 22)
            font_small = ImageFont.truetype("arial.ttf", 16)
        except:
            # Fallback to default font
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()
            font_small = ImageFont.load_default()
        
        # Download and process avatar
        avatar_image = None
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(avatar_url) as response:
                    if response.status == 200:
                        avatar_data = await response.read()
                        avatar_image = Image.open(io.BytesIO(avatar_data)).convert("RGBA")
                        
                        # Using exact measurements for new yellow WELCOME background: 302x304 pixels at offset (863, 460)
                        # The profile picture must completely fill this transparent area
                        square_width = 302  # Exact width of transparent square
                        square_height = 304  # Exact height of transparent square
                        avatar_image = avatar_image.resize((square_width, square_height), Image.Resampling.LANCZOS)
                        logger.info(f"Resized avatar to {square_width}x{square_height} pixels to fill transparent square")
        except Exception as e:
            logger.error(f"Failed to download avatar: {e}")
        
        # Position the avatar to perfectly fill the transparent square area
        # Using exact measurements for new yellow WELCOME background: 302x304 pixels at offset (863, 460)
        square_width = 302  # Define here for logging
        square_height = 304  # Define here for logging
        if avatar_image:
            # Use exact coordinates provided by user for new yellow WELCOME background
            square_x = 863  # Exact X offset
            square_y = 460  # Exact Y offset
            image.paste(avatar_image, (square_x, square_y), avatar_image)
            logger.info(f"Positioned {square_width}x{square_height} avatar at exact coordinates ({square_x}, {square_y}) to fill transparent square")
        
        # No text rendering - clean image with just the avatar
        
        # Convert to BytesIO
        image_buffer = io.BytesIO()
        image.save(image_buffer, format='PNG', quality=95)
        image_buffer.seek(0)
        
        logger.info(f"Generated RSI profile image for {rsi_handle}")
        return image_buffer
        
    except Exception as e:
        logger.error(f"Error generating RSI profile image: {e}")
        return None