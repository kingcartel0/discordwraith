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
    Generate a verification complete image with RSI profile data and avatar
    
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
        
        # Create a simple verification complete image
        width, height = 800, 400
        background_color = (43, 45, 49)  # Discord dark theme color
        
        # Create image
        image = Image.new('RGB', (width, height), background_color)
        draw = ImageDraw.Draw(image)
        
        # Try to use a better font if available
        try:
            # Try to load a decent font
            font_large = ImageFont.truetype("arial.ttf", 36)
            font_medium = ImageFont.truetype("arial.ttf", 24)
            font_small = ImageFont.truetype("arial.ttf", 18)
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
                        
                        # Resize avatar to 120x120
                        avatar_image = avatar_image.resize((120, 120), Image.Resampling.LANCZOS)
                        
                        # Create circular mask
                        mask = Image.new('L', (120, 120), 0)
                        draw_mask = ImageDraw.Draw(mask)
                        draw_mask.ellipse((0, 0, 120, 120), fill=255)
                        
                        # Apply mask to avatar
                        avatar_image.putalpha(mask)
        except Exception as e:
            logger.error(f"Failed to download avatar: {e}")
        
        # Draw background gradient
        for y in range(height):
            alpha = int(255 * (1 - y / height) * 0.1)
            color = (88, 101, 242, alpha)  # Discord blurple with fade
            if alpha > 0:
                overlay = Image.new('RGBA', (width, 1), color)
                image.paste(overlay, (0, y), overlay)
        
        # Draw title
        title_text = "✅ Verification Complete!"
        title_color = (87, 242, 135)  # Success green
        
        # Calculate text position to center it
        try:
            bbox = draw.textbbox((0, 0), title_text, font=font_large)
            title_width = bbox[2] - bbox[0]
        except:
            title_width = len(title_text) * 20  # Fallback estimation
        
        title_x = (width - title_width) // 2
        draw.text((title_x, 40), title_text, fill=title_color, font=font_large)
        
        # Draw RSI handle
        handle_text = f"@{rsi_handle}"
        handle_color = (255, 255, 255)
        
        try:
            bbox = draw.textbbox((0, 0), handle_text, font=font_medium)
            handle_width = bbox[2] - bbox[0]
        except:
            handle_width = len(handle_text) * 15
        
        handle_x = (width - handle_width) // 2
        draw.text((handle_x, 100), handle_text, fill=handle_color, font=font_medium)
        
        # Draw display title if available
        if display_title:
            title_display_text = display_title
            title_display_color = (255, 215, 0)  # Gold color
            
            try:
                bbox = draw.textbbox((0, 0), title_display_text, font=font_small)
                title_display_width = bbox[2] - bbox[0]
            except:
                title_display_width = len(title_display_text) * 12
            
            title_display_x = (width - title_display_width) // 2
            draw.text((title_display_x, 140), title_display_text, fill=title_display_color, font=font_small)
        
        # Draw avatar if available
        if avatar_image:
            avatar_x = (width - 120) // 2
            avatar_y = 200
            image.paste(avatar_image, (avatar_x, avatar_y), avatar_image)
        
        # Add RSI link text
        link_text = f"View Profile: robertsspaceindustries.com/citizens/{rsi_handle}"
        link_color = (114, 137, 218)  # Discord link blue
        
        try:
            bbox = draw.textbbox((0, 0), link_text, font=font_small)
            link_width = bbox[2] - bbox[0]
        except:
            link_width = len(link_text) * 10
        
        link_x = (width - link_width) // 2
        draw.text((link_x, 350), link_text, fill=link_color, font=font_small)
        
        # Convert to BytesIO
        image_buffer = io.BytesIO()
        image.save(image_buffer, format='PNG', quality=95)
        image_buffer.seek(0)
        
        logger.info(f"Generated RSI profile image for {rsi_handle}")
        return image_buffer
        
    except Exception as e:
        logger.error(f"Error generating RSI profile image: {e}")
        return None