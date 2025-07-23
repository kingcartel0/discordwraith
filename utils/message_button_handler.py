"""
Message Button Handler for adding specific buttons to Discord messages
"""
import discord
from discord.ext import commands
import logging

logger = logging.getLogger(__name__)

class MessageButtonView(discord.ui.View):
    """Custom view with Open Ticket button linking to specific Discord message"""
    
    def __init__(self):
        super().__init__(timeout=None)
        # Add Open Ticket link button manually
        ticket_link_button = discord.ui.Button(
            label="Open Ticket", 
            style=discord.ButtonStyle.link, 
            url="https://discord.com/channels/872042429472178208/1361274301654761623/1397016326395924570"
        )
        self.add_item(ticket_link_button)

async def add_button_to_message(bot, channel_id: int, message_id: int):
    """Add Open Ticket button to a specific message"""
    try:
        channel = bot.get_channel(channel_id)
        if not channel:
            logger.error(f"Channel {channel_id} not found")
            return False
            
        message = await channel.fetch_message(message_id)
        if not message:
            logger.error(f"Message {message_id} not found in channel {channel_id}")
            return False
            
        # Create view with button
        view = MessageButtonView()
        
        # Edit the message to add the button
        await message.edit(view=view)
        logger.info(f"Successfully added Open Ticket button to message {message_id}")
        return True
        
    except discord.NotFound:
        logger.error(f"Message {message_id} not found")
        return False
    except discord.Forbidden:
        logger.error(f"No permission to edit message {message_id}")
        return False
    except Exception as e:
        logger.error(f"Error adding button to message: {e}")
        return False