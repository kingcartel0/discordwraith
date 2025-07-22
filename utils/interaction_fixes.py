
"""
Comprehensive Button Interaction Timeout Fixes
Systematic enhancements to prevent Discord interaction failures across all view systems
"""

import discord
import logging
from typing import Callable, Any
import asyncio
from functools import wraps
import time

logger = logging.getLogger(__name__)

def safe_button_interaction(func: Callable) -> Callable:
    """Decorator to safely handle button interactions with timeout prevention"""
    @wraps(func)
    async def wrapper(self, interaction: discord.Interaction, button: discord.ui.Button):
        start_time = time.time()
        
        try:
            # Check if interaction is expired before processing
            current_time = time.time()
            interaction_age = current_time - interaction.created_at.timestamp()
            
            if interaction_age > 2.5:  # 2.5 seconds safety margin
                logger.warning(f"Interaction too old ({interaction_age:.1f}s) in {func.__name__}")
                return
            
            # Immediate acknowledgment to prevent timeout
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)
                logger.debug(f"Deferred interaction in {func.__name__} after {time.time() - start_time:.2f}s")
            
            # Call the original function
            return await func(self, interaction, button)
            
        except discord.InteractionResponded:
            logger.debug(f"Interaction already responded in {func.__name__}")
            return
        except discord.NotFound:
            logger.warning(f"Interaction not found (expired) in {func.__name__}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Interaction {interaction.id} not found (404) in {func.__name__}")
            elif e.status == 400 and "10062" in str(e):
                logger.warning(f"Unknown interaction {interaction.id} in {func.__name__}")
            else:
                logger.error(f"HTTP error in {func.__name__}: {e}")
                await safe_send_error_response(interaction, "❌ An error occurred. Please try again.")
        except asyncio.TimeoutError:
            logger.error(f"Timeout in {func.__name__}")
            await safe_send_error_response(interaction, "❌ Request timed out. Please try again.")
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {e}")
            await safe_send_error_response(interaction, "❌ An unexpected error occurred.")
    
    return wrapper

def safe_select_interaction(func: Callable) -> Callable:
    """Decorator to safely handle select menu interactions with timeout prevention"""
    @wraps(func)
    async def wrapper(self, interaction: discord.Interaction, select: discord.ui.Select):
        start_time = time.time()
        
        try:
            # Check if interaction is expired before processing
            current_time = time.time()
            interaction_age = current_time - interaction.created_at.timestamp()
            
            if interaction_age > 2.5:  # 2.5 seconds safety margin
                logger.warning(f"Select interaction too old ({interaction_age:.1f}s) in {func.__name__}")
                return
            
            # Call the original function (select menus typically use edit_message)
            return await func(self, interaction, select)
            
        except discord.InteractionResponded:
            logger.debug(f"Select interaction already responded in {func.__name__}")
            return
        except discord.NotFound:
            logger.warning(f"Select interaction not found (expired) in {func.__name__}")
            return
        except discord.HTTPException as e:
            if e.status == 404:
                logger.warning(f"Select interaction {interaction.id} not found (404) in {func.__name__}")
            elif e.status == 400 and "10062" in str(e):
                logger.warning(f"Unknown select interaction {interaction.id} in {func.__name__}")
            else:
                logger.error(f"HTTP error in select {func.__name__}: {e}")
                await safe_send_error_response(interaction, "❌ An error occurred. Please try again.")
        except Exception as e:
            logger.error(f"Unexpected error in select {func.__name__}: {e}")
            await safe_send_error_response(interaction, "❌ An unexpected error occurred.")
    
    return wrapper

class EnhancedView(discord.ui.View):
    """Enhanced view class with built-in timeout prevention"""
    
    def __init__(self, timeout=None):
        super().__init__(timeout=timeout)
    
    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item):
        """Handle view errors gracefully"""
        logger.error(f"View error in {self.__class__.__name__}: {error}")
        await safe_send_error_response(interaction, "❌ An error occurred. Please try again.")

# Enhanced interaction utilities
async def safe_defer_interaction(interaction: discord.Interaction, ephemeral: bool = True) -> bool:
    """Safely defer an interaction with error handling"""
    try:
        if interaction.response.is_done():
            return False
            
        # Check interaction age
        interaction_age = time.time() - interaction.created_at.timestamp()
        if interaction_age > 2.5:
            logger.warning(f"Interaction too old to defer ({interaction_age:.1f}s)")
            return False
            
        await interaction.response.defer(ephemeral=ephemeral)
        return True
    except discord.InteractionResponded:
        return False
    except discord.NotFound:
        logger.warning("Interaction not found when trying to defer")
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
    except discord.NotFound:
        logger.warning("Interaction expired when trying to send response")
    except discord.InteractionResponded:
        logger.debug("Interaction already responded when trying to send")
    except Exception as e:
        logger.error(f"Error sending response: {e}")

async def safe_edit_response(interaction: discord.Interaction, content: str = None, embed: discord.Embed = None, view: discord.ui.View = None):
    """Safely edit an interaction response"""
    try:
        if interaction.response.is_done():
            await interaction.edit_original_response(content=content, embed=embed, view=view)
        else:
            await interaction.response.edit_message(content=content, embed=embed, view=view)
    except discord.NotFound:
        logger.warning("Interaction expired when trying to edit response")
    except Exception as e:
        logger.error(f"Error editing response: {e}")

async def safe_send_error_response(interaction: discord.Interaction, message: str):
    """Safely send an error response"""
    try:
        if not interaction.response.is_done():
            await interaction.response.send_message(message, ephemeral=True)
        else:
            await interaction.followup.send(message, ephemeral=True)
    except (discord.NotFound, discord.InteractionResponded, discord.HTTPException):
        pass  # Silently fail for error responses
    except Exception:
        pass  # Silently fail for error responses

def quick_defer(func: Callable) -> Callable:
    """Ultra-fast defer decorator for critical interactions"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # Find the interaction parameter
        interaction = None
        for arg in args:
            if isinstance(arg, discord.Interaction):
                interaction = arg
                break
        
        if interaction:
            # Immediate defer without checks for speed
            try:
                if not interaction.response.is_done():
                    await interaction.response.defer(ephemeral=True)
            except Exception:
                pass  # Continue regardless
        
        return await func(*args, **kwargs)
    return wrapper

# Context manager for safe interaction handling
class SafeInteraction:
    def __init__(self, interaction: discord.Interaction):
        self.interaction = interaction
        self.deferred = False
    
    async def __aenter__(self):
        # Auto-defer if not done
        if not self.interaction.response.is_done():
            try:
                await self.interaction.response.defer(ephemeral=True)
                self.deferred = True
            except Exception:
                pass
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # Handle any cleanup if needed
        pass
    
    async def send(self, content: str = None, embed: discord.Embed = None, view: discord.ui.View = None, ephemeral: bool = True):
        """Send a response safely"""
        await safe_send_response(self.interaction, content, embed, view, ephemeral)
    
    async def edit(self, content: str = None, embed: discord.Embed = None, view: discord.ui.View = None):
        """Edit the response safely"""
        await safe_edit_response(self.interaction, content, embed, view)
