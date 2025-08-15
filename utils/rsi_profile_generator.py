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
            logger.info(f"Attempting to load background from: {background_path}")
            
            if os.path.exists(background_path):
                background_image = Image.open(background_path).convert("RGBA")
                image = background_image.copy()
                width, height = image.size
                logger.info(f"Successfully loaded background template: {width}x{height}")
            else:
                logger.warning(f"Background template not found at {background_path}")
                # Fallback to original background if template not found
                width, height = 800, 400
                background_color = (43, 45, 49)
                image = Image.new('RGB', (width, height), background_color)
                logger.info("Using fallback background")
        except Exception as e:
            logger.error(f"Failed to load background template: {e}")
            # Fallback to original background
            width, height = 800, 400
            background_color = (43, 45, 49)
            image = Image.new('RGB', (width, height), background_color)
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
                        
                        # Using exact measurements provided: 300x300 pixels at offset (240, 105)
                        # The profile picture must completely fill this transparent area
                        square_width = 300  # Exact width of transparent square
                        square_height = 300  # Exact height of transparent square
                        avatar_image = avatar_image.resize((square_width, square_height), Image.Resampling.LANCZOS)
                        logger.info(f"Resized avatar to {square_width}x{square_height} pixels to fill transparent square")
        except Exception as e:
            logger.error(f"Failed to download avatar: {e}")
        
        # Position the avatar to perfectly fill the transparent square area
        # Using exact measurements: 300x300 pixels at offset (240, 105)
        square_width = 300  # Define here for logging
        square_height = 300  # Define here for logging
        if avatar_image:
            # Use exact coordinates provided by user
            square_x = 240  # Exact X offset
            square_y = 105  # Exact Y offset
            image.paste(avatar_image, (square_x, square_y), avatar_image)
            logger.info(f"Positioned {square_width}x{square_height} avatar at exact coordinates ({square_x}, {square_y}) to fill transparent square")
        
        # Draw title without emoji - positioned above the avatar
        title_text = "Verification Complete!"
        title_color = (87, 242, 135)  # Success green
        
        # Use larger font for the title text
        try:
            title_font = ImageFont.truetype("arial.ttf", size=36)  # Increased from default font_large
            bbox = draw.textbbox((0, 0), title_text, font=title_font)
            title_width = bbox[2] - bbox[0]
        except:
            title_font = font_large
            title_width = len(title_text) * 28  # Adjusted multiplier for larger text
        
        title_x = (width - title_width) // 2
        title_y = 50  # Position above the avatar in the blue header area
        draw.text((title_x, title_y), title_text, fill=title_color, font=title_font)
        
        # Draw RSI handle - positioned below the avatar square
        handle_text = f"@{rsi_handle}"
        handle_color = (255, 255, 255)
        
        # Use larger font for the handle text
        try:
            handle_font = ImageFont.truetype("arial.ttf", size=32)  # Increased font size
            bbox = draw.textbbox((0, 0), handle_text, font=handle_font)
            handle_width = bbox[2] - bbox[0]
        except:
            handle_font = font_large
            handle_width = len(handle_text) * 24  # Adjusted multiplier for larger text
        
        handle_x = (width - handle_width) // 2
        handle_y = 415  # Position below the avatar square
        draw.text((handle_x, handle_y), handle_text, fill=handle_color, font=handle_font)
        
        # Draw display title (org rank) if available - positioned directly below the RSI handle
        display_y_offset = 0
        if display_title:
            title_display_text = display_title
            title_display_color = (255, 215, 0)  # Gold color for org rank
            
            # Use a much larger font for the Colonel/rank text to make it more prominent and readable
            try:
                # Create a much larger font specifically for the rank/title - increased from 28 to 42
                rank_font = ImageFont.truetype("arial.ttf", size=42)
                bbox = draw.textbbox((0, 0), title_display_text, font=rank_font)
                title_display_width = bbox[2] - bbox[0]
            except:
                rank_font = font_large
                title_display_width = len(title_display_text) * 32  # Adjusted multiplier for larger text
            
            # Better centering calculation for the rank text
            title_display_x = (width - title_display_width) // 2
            title_display_y = handle_y + 45  # Increased spacing for larger text
            draw.text((title_display_x, title_display_y), title_display_text, fill=title_display_color, font=rank_font)
            display_y_offset = 55  # Increased offset for larger text
        
        # Add RSI link text - positioned at the bottom below the rank
        link_text = f"View Profile: robertsspaceindustries.com/citizens/{rsi_handle}"
        link_color = (114, 137, 218)  # Discord link blue
        
        try:
            bbox = draw.textbbox((0, 0), link_text, font=font_medium)
            link_width = bbox[2] - bbox[0]
        except:
            link_width = len(link_text) * 12
        
        link_x = (width - link_width) // 2
        # Position within card boundaries: card bottom is at Y=488 (39 + 449)
        # Current spacing puts link too low, so position closer to rank text
        card_bottom = 39 + 449  # Y offset + height = 488
        link_y = handle_y + 20 + display_y_offset  # Much tighter spacing to fit within card
        
        # Ensure link doesn't go beyond card boundary
        if link_y > card_bottom - 25:  # Leave 25px margin from card bottom
            link_y = card_bottom - 25
            
        draw.text((link_x, link_y), link_text, fill=link_color, font=font_medium)
        
        # Convert to BytesIO
        image_buffer = io.BytesIO()
        image.save(image_buffer, format='PNG', quality=95)
        image_buffer.seek(0)
        
        logger.info(f"Generated RSI profile image for {rsi_handle}")
        return image_buffer
        
    except Exception as e:
        logger.error(f"Error generating RSI profile image: {e}")
        return None