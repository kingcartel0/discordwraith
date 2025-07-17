import discord
import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class ScreenshotVerificationModal(discord.ui.Modal):
    def __init__(self, prize_data: dict, user_id: int, guild_id: int, record_confirmation_callback):
        super().__init__(title="Prize Screenshot Verification")
        self.prize_data = prize_data
        self.user_id = user_id
        self.guild_id = guild_id
        self.record_confirmation_callback = record_confirmation_callback
        
        # Add text input for screenshot URL
        self.screenshot_url = discord.ui.TextInput(
            label="Screenshot URL",
            placeholder="Upload your screenshot to imgur.com or similar and paste the URL here",
            style=discord.TextStyle.short,
            required=True,
            max_length=500
        )
        self.add_item(self.screenshot_url)
        
        # Add optional notes field
        self.notes = discord.ui.TextInput(
            label="Additional Notes (Optional)",
            placeholder="Any additional information about your prize...",
            style=discord.TextStyle.paragraph,
            required=False,
            max_length=1000
        )
        self.add_item(self.notes)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle screenshot verification submission"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Validate screenshot URL
            screenshot_url = self.screenshot_url.value.strip()
            if not self._is_valid_image_url(screenshot_url):
                await interaction.followup.send(
                    "❌ Please provide a valid image URL (imgur, discord cdn, etc.)",
                    ephemeral=True
                )
                return
            
            # Record the confirmation with screenshot
            confirmation_data = {
                'screenshot_url': screenshot_url,
                'notes': self.notes.value.strip() if self.notes.value else None,
                'verification_method': 'screenshot',
                'verified_at': datetime.now().isoformat()
            }
            
            # Call the confirmation callback with screenshot data
            confirmed = await self.record_confirmation_callback(
                self.user_id, 
                self.guild_id, 
                self.prize_data,
                confirmation_data
            )
            
            if confirmed:
                embed = discord.Embed(
                    title="✅ Screenshot Verification Complete",
                    description="Thank you for providing proof of your prize! Your confirmation has been recorded.",
                    color=discord.Color.green()
                )
                embed.add_field(
                    name="📸 Screenshot",
                    value=f"[View Screenshot]({screenshot_url})",
                    inline=False
                )
                if self.notes.value:
                    embed.add_field(
                        name="📝 Your Notes",
                        value=self.notes.value[:500] + "..." if len(self.notes.value) > 500 else self.notes.value,
                        inline=False
                    )
                
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.followup.send(
                    "❌ There was an error recording your confirmation. Please contact support.",
                    ephemeral=True
                )
        
        except Exception as e:
            logger.error(f"Error in screenshot verification: {e}")
            await interaction.followup.send(
                "❌ An error occurred while processing your screenshot. Please try again.",
                ephemeral=True
            )
    
    def _is_valid_image_url(self, url: str) -> bool:
        """Validate if URL is a valid image URL"""
        if not url.startswith(('http://', 'https://')):
            return False
        
        # Check for common image hosting domains
        valid_domains = [
            'imgur.com', 'i.imgur.com',
            'cdn.discordapp.com', 'media.discordapp.net',
            'gyazo.com', 'i.gyazo.com',
            'prnt.sc', 'prntscr.com',
            'postimg.cc', 'i.postimg.cc',
            'imgbb.com', 'i.ibb.co'
        ]
        
        # Check if URL contains a valid domain
        for domain in valid_domains:
            if domain in url.lower():
                return True
        
        # Check for common image extensions
        image_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.webp']
        return any(url.lower().endswith(ext) for ext in image_extensions)


class PrizeVerificationView(discord.ui.View):
    def __init__(self, prize_data: dict, user_id: int, guild_id: int, record_confirmation_callback):
        super().__init__(timeout=3600)  # 1 hour timeout
        self.prize_data = prize_data
        self.user_id = user_id
        self.guild_id = guild_id
        self.record_confirmation_callback = record_confirmation_callback
        
        # Determine if screenshot is required
        self.requires_screenshot = self._requires_screenshot_verification(prize_data)
        
        if self.requires_screenshot:
            # Add screenshot verification button
            self.add_item(ScreenshotVerificationButton(
                prize_data, user_id, guild_id, record_confirmation_callback
            ))
        else:
            # Add simple confirmation button
            self.add_item(SimpleConfirmationButton(
                prize_data, user_id, guild_id, record_confirmation_callback
            ))
    
    def _requires_screenshot_verification(self, prize_data: dict) -> bool:
        """Determine if prize requires screenshot verification"""
        # External prizes (gift cards, nitro, etc.) require screenshots
        if prize_data.get('external_prize'):
            return True
        
        # Check prize name for specific items that require screenshots
        prize_name = prize_data.get('name', '').lower()
        screenshot_required_items = [
            'nitro', 'gift card', 'giftcard', 'steam key', 'game code',
            'discord nitro', 'xbox', 'playstation', 'nintendo', 'robux'
        ]
        
        return any(item in prize_name for item in screenshot_required_items)


class ScreenshotVerificationButton(discord.ui.Button):
    def __init__(self, prize_data: dict, user_id: int, guild_id: int, record_confirmation_callback):
        super().__init__(
            style=discord.ButtonStyle.primary,
            label="📸 Verify with Screenshot",
            custom_id="screenshot_verify"
        )
        self.prize_data = prize_data
        self.user_id = user_id
        self.guild_id = guild_id
        self.record_confirmation_callback = record_confirmation_callback
    
    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This button is not for you!", ephemeral=True)
            return
        
        # Show screenshot verification modal
        modal = ScreenshotVerificationModal(
            self.prize_data, self.user_id, self.guild_id, self.record_confirmation_callback
        )
        await interaction.response.send_modal(modal)


class SimpleConfirmationButton(discord.ui.Button):
    def __init__(self, prize_data: dict, user_id: int, guild_id: int, record_confirmation_callback):
        super().__init__(
            style=discord.ButtonStyle.success,
            label="✅ Confirm Prize Received",
            custom_id="simple_confirm"
        )
        self.prize_data = prize_data
        self.user_id = user_id
        self.guild_id = guild_id
        self.record_confirmation_callback = record_confirmation_callback
    
    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This button is not for you!", ephemeral=True)
            return
        
        # Record simple confirmation
        confirmed = await self.record_confirmation_callback(
            self.user_id, self.guild_id, self.prize_data
        )
        
        if confirmed:
            await interaction.response.send_message(
                "✅ Thank you for confirming! We're glad you received your prize.",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                "❌ There was an error recording your confirmation. Please contact support.",
                ephemeral=True
            )