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
        
        # Load the custom background template
        try:
            background_path = "./attached_assets/012312312(1)_1755217912993.png"
            if os.path.exists(background_path):
                background_image = Image.open(background_path).convert("RGBA")
                image = background_image.copy()
                width, height = image.size
            else:
                # Fallback to original background if template not found
                width, height = 800, 400
                background_color = (43, 45, 49)
                image = Image.new('RGB', (width, height), background_color)
        except Exception as e:
            logger.error(f"Failed to load background template: {e}")
            # Fallback to original background
            width, height = 800, 400
            background_color = (43, 45, 49)
            image = Image.new('RGB', (width, height), background_color)
        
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
                        
                        # The white-bordered square is approximately 150x150 pixels inside the frame
                        # We want to fill the entire white border area
                        square_size = 150
                        avatar_image = avatar_image.resize((square_size, square_size), Image.Resampling.LANCZOS)
        except Exception as e:
            logger.error(f"Failed to download avatar: {e}")
        
        # Position the avatar to fill the white-bordered square area
        # Based on the template layout, the square is centered horizontally
        if avatar_image:
            square_x = (width - 150) // 2  # Center horizontally
            square_y = 135  # Position to fill the white-bordered area
            image.paste(avatar_image, (square_x, square_y), avatar_image)
        
        # Draw title without emoji - positioned above the avatar
        title_text = "Verification Complete!"
        title_color = (87, 242, 135)  # Success green
        
        # Calculate text position to center it above the avatar
        try:
            bbox = draw.textbbox((0, 0), title_text, font=font_large)
            title_width = bbox[2] - bbox[0]
        except:
            title_width = len(title_text) * 18
        
        title_x = (width - title_width) // 2
        title_y = 60  # Position above the avatar
        draw.text((title_x, title_y), title_text, fill=title_color, font=font_large)
        
        # Draw RSI handle - positioned below the white-bordered square
        handle_text = f"@{rsi_handle}"
        handle_color = (255, 255, 255)
        
        try:
            bbox = draw.textbbox((0, 0), handle_text, font=font_medium)
            handle_width = bbox[2] - bbox[0]
        except:
            handle_width = len(handle_text) * 15
        
        handle_x = (width - handle_width) // 2
        handle_y = 300  # Position below the square but above the profile link
        draw.text((handle_x, handle_y), handle_text, fill=handle_color, font=font_medium)
        
        # Draw display title if available - positioned below the RSI handle
        if display_title:
            title_display_text = display_title
            title_display_color = (255, 215, 0)  # Gold color
            
            try:
                bbox = draw.textbbox((0, 0), title_display_text, font=font_small)
                title_display_width = bbox[2] - bbox[0]
            except:
                title_display_width = len(title_display_text) * 12
            
            title_display_x = (width - title_display_width) // 2
            title_display_y = 330  # Position below the RSI handle but above profile link
            draw.text((title_display_x, title_display_y), title_display_text, fill=title_display_color, font=font_small)
        
        # Add RSI link text - positioned at the bottom below the rank
        link_text = f"View Profile: robertsspaceindustries.com/citizens/{rsi_handle}"
        link_color = (114, 137, 218)  # Discord link blue
        
        try:
            bbox = draw.textbbox((0, 0), link_text, font=font_small)
            link_width = bbox[2] - bbox[0]
        except:
            link_width = len(link_text) * 10
        
        link_x = (width - link_width) // 2
        link_y = height - 50  # Position at bottom with proper spacing from rank text
        draw.text((link_x, link_y), link_text, fill=link_color, font=font_small)
        
        # Convert to BytesIO
        image_buffer = io.BytesIO()
        image.save(image_buffer, format='PNG', quality=95)
        image_buffer.seek(0)
        
        logger.info(f"Generated RSI profile image for {rsi_handle}")
        return image_buffer
        
    except Exception as e:
        logger.error(f"Error generating RSI profile image: {e}")
        return None