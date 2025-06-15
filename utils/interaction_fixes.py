"""
Comprehensive Button Interaction Timeout Fixes
Systematic enhancements to prevent Discord interaction failures across all view systems
"""

import discord
import logging
from typing import Callable, Any
import asyncio
from functools import wraps

logger = logging.getLogger(__name__)

def safe_button_interaction(func: Callable) -> Callable:
    """Decorator to safely handle button interactions with timeout prevention"""
    @wraps(func)
    async def wrapper(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Check if interaction is expired before processing
            if hasattr(interaction, 'is_expired') and interaction.is_expired():
                logger.warning(f"Interaction expired for {func.__name__} from {interaction.user}")
                return
            
            # Immediate acknowledgment to prevent timeout
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)
            
            # Call the original function
            return await func(self, interaction, button)
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded in {func.__name__}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired) in {func.__name__}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Interaction {interaction.id} not found (404) in {func.__name__}")
            else:
                logger.error(f"HTTP error in {func.__name__}: {e}")
                try:
                    if not interaction.response.is_done():
                        await interaction.response.send_message("❌ An error occurred. Please try again.", ephemeral=True)
                    else:
                        await interaction.followup.send("❌ An error occurred. Please try again.", ephemeral=True)
                except Exception:
                    pass
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ An error occurred. Please try again.", ephemeral=True)
                else:
                    await interaction.followup.send("❌ An error occurred. Please try again.", ephemeral=True)
            except Exception:
                pass
    
    return wrapper

def safe_select_interaction(func: Callable) -> Callable:
    """Decorator to safely handle select menu interactions with timeout prevention"""
    @wraps(func)
    async def wrapper(self, interaction: discord.Interaction, select: discord.ui.Select):
        try:
            # Check if interaction is expired before processing
            if hasattr(interaction, 'is_expired') and interaction.is_expired():
                logger.warning(f"Interaction expired for {func.__name__} from {interaction.user}")
                return
            
            # Call the original function (select menus typically use edit_message)
            return await func(self, interaction, select)
            
        except discord.InteractionResponded:
            logger.warning(f"Interaction already responded in {func.__name__}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired) in {func.__name__}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Interaction {interaction.id} not found (404) in {func.__name__}")
            else:
                logger.error(f"HTTP error in {func.__name__}: {e}")
                try:
                    await interaction.response.send_message("❌ An error occurred. Please try again.", ephemeral=True)
                except Exception:
                    pass
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {e}")
            try:
                await interaction.response.send_message("❌ An error occurred. Please try again.", ephemeral=True)
            except Exception:
                pass
    
    return wrapper

class EnhancedView(discord.ui.View):
    """Enhanced view class with built-in timeout prevention"""
    
    def __init__(self, timeout=None):
        super().__init__(timeout=timeout)
    
    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item):
        """Handle view errors gracefully"""
        logger.error(f"View error in {self.__class__.__name__}: {error}")
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred. Please try again.", ephemeral=True)
            else:
                await interaction.followup.send("❌ An error occurred. Please try again.", ephemeral=True)
        except Exception:
            pass

# Common interaction patterns
async def safe_defer_interaction(interaction: discord.Interaction, ephemeral: bool = True):
    """Safely defer an interaction with error handling"""
    try:
        if not interaction.response.is_done():
            await interaction.response.defer(ephemeral=ephemeral)
            return True
        return False
    except discord.InteractionResponded:
        return False
    except Exception as e:
        logger.error(f"Error deferring interaction: {e}")
        return False

async def safe_send_response(interaction: discord.Interaction, content: str = None, embed: discord.Embed = None, view: discord.ui.View = None, ephemeral: bool = True):
    """Safely send a response with fallback to followup"""
    try:
        if not interaction.response.is_done():
            await interaction.response.send_message(content=content, embed=embed, view=view, ephemeral=ephemeral)
        else:
            await interaction.followup.send(content=content, embed=embed, view=view, ephemeral=ephemeral)
    except Exception as e:
        logger.error(f"Error sending response: {e}")

async def safe_edit_response(interaction: discord.Interaction, content: str = None, embed: discord.Embed = None, view: discord.ui.View = None):
    """Safely edit an interaction response"""
    try:
        if interaction.response.is_done():
            await interaction.edit_original_response(content=content, embed=embed, view=view)
        else:
            await interaction.response.edit_message(content=content, embed=embed, view=view)
    except Exception as e:
        logger.error(f"Error editing response: {e}")