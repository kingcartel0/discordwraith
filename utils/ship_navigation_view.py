#!/usr/bin/env python3
"""
Ship Navigation View System
Provides interactive navigation for ship information with image galleries and detailed views
"""

import discord
import asyncio
import logging
from typing import Dict, List, Optional, Any
import asyncpg
import os
import aiohttp
from .enhanced_ship_embed_system import enhanced_ship_embed_system

logger = logging.getLogger(__name__)

class ShipNavigationView(discord.ui.View):
    """Interactive view for navigating ship information with images and details"""
    
    def __init__(self, ships: List[Dict[str, Any]], current_index: int = 0, user_id: int = None):
        super().__init__(timeout=600)  # 10 minute timeout
        self.ships = ships
        self.current_index = current_index
        self.user_id = user_id
        self.current_image_index = 0
        self.ship_images = []
        self.message = None
        
        # Update button states
        self.update_button_states()
    
    def update_button_states(self):
        """Update button states based on current position"""
        # Previous ship button
        prev_button = discord.utils.get(self.children, custom_id="prev_ship")
        if prev_button:
            prev_button.disabled = self.current_index <= 0
        
        # Next ship button  
        next_button = discord.utils.get(self.children, custom_id="next_ship")
        if next_button:
            next_button.disabled = self.current_index >= len(self.ships) - 1
        
        # Image navigation buttons
        prev_image_button = discord.utils.get(self.children, custom_id="prev_image")
        next_image_button = discord.utils.get(self.children, custom_id="next_image")
        
        if prev_image_button and next_image_button:
            prev_image_button.disabled = self.current_image_index <= 0 or len(self.ship_images) <= 1
            next_image_button.disabled = self.current_image_index >= len(self.ship_images) - 1 or len(self.ship_images) <= 1
    
    async def get_ship_images(self, ship_data: Dict[str, Any]) -> List[str]:
        """Get all available images for a ship"""
        images = []
        
        # Add primary image
        if ship_data.get('primary_image_url'):
            images.append(ship_data['primary_image_url'])
        
        # Get additional images from wiki
        wiki_images = await self.fetch_wiki_images(ship_data.get('name', ''))
        images.extend(wiki_images)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_images = []
        for img in images:
            if img and img not in seen:
                seen.add(img)
                unique_images.append(img)
        
        return unique_images[:10]  # Limit to 10 images
    
    async def fetch_wiki_images(self, ship_name: str) -> List[str]:
        """Fetch additional images from Star Citizen wiki"""
        try:
            # Use the same logic from the main bot
            url = "https://starcitizen.tools/api.php"
            params = {
                'action': 'query',
                'format': 'json',
                'titles': ship_name,
                'prop': 'images',
                'imlimit': 10
            }
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url, params=params) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        images = []
                        
                        for page_data in data.get('query', {}).get('pages', {}).values():
                            if 'images' in page_data:
                                for img in page_data['images']:
                                    img_title = img['title']
                                    if any(ext in img_title.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                                        img_url = await self.get_wiki_image_url(img_title)
                                        if img_url:
                                            images.append(img_url)
                        
                        return images
        
        except Exception as e:
            logger.warning(f"Error fetching wiki images for {ship_name}: {e}")
        
        return []
    
    async def get_wiki_image_url(self, image_title: str) -> Optional[str]:
        """Get the actual URL for a wiki image"""
        try:
            url = "https://starcitizen.tools/api.php"
            params = {
                'action': 'query',
                'format': 'json',
                'titles': image_title,
                'prop': 'imageinfo',
                'iiprop': 'url'
            }
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url, params=params) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for page_data in data.get('query', {}).get('pages', {}).values():
                            if page_data.get('imageinfo'):
                                return page_data['imageinfo'][0]['url']
        
        except Exception as e:
            logger.warning(f"Error getting image URL for {image_title}: {e}")
        
        return None
    
    async def update_ship_display(self, interaction: discord.Interaction):
        """Update the display with current ship information"""
        current_ship = self.ships[self.current_index]
        
        # Get images for current ship
        self.ship_images = await self.get_ship_images(current_ship)
        self.current_image_index = 0
        
        # Create enhanced embed
        embed, _ = await enhanced_ship_embed_system.create_detailed_ship_embed(
            current_ship, 
            interaction.user
        )
        
        # Update embed with navigation info
        embed.title = f"🚀 {current_ship.get('name', 'Unknown Ship')} ({self.current_index + 1}/{len(self.ships)})"
        
        # Set current image
        if self.ship_images:
            embed.set_image(url=self.ship_images[self.current_image_index])
            if len(self.ship_images) > 1:
                embed.add_field(
                    name="📸 Images",
                    value=f"Image {self.current_image_index + 1}/{len(self.ship_images)}",
                    inline=True
                )
        
        # Update button states
        self.update_button_states()
        
        try:
            await interaction.response.edit_message(embed=embed, view=self)
        except discord.InteractionResponded:
            await interaction.edit_original_response(embed=embed, view=self)
    
    @discord.ui.button(label="◀️ Previous Ship", style=discord.ButtonStyle.primary, custom_id="prev_ship")
    async def previous_ship(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to previous ship"""
        if self.user_id and interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the original user can navigate.", ephemeral=True)
            return
        
        if self.current_index > 0:
            self.current_index -= 1
            await self.update_ship_display(interaction)
        else:
            await interaction.response.send_message("❌ Already at the first ship.", ephemeral=True)
    
    @discord.ui.button(label="Next Ship ▶️", style=discord.ButtonStyle.primary, custom_id="next_ship")
    async def next_ship(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to next ship"""
        if self.user_id and interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the original user can navigate.", ephemeral=True)
            return
        
        if self.current_index < len(self.ships) - 1:
            self.current_index += 1
            await self.update_ship_display(interaction)
        else:
            await interaction.response.send_message("❌ Already at the last ship.", ephemeral=True)
    
    @discord.ui.button(label="◀️ Previous Image", style=discord.ButtonStyle.secondary, custom_id="prev_image")
    async def previous_image(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to previous image"""
        if self.user_id and interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the original user can navigate.", ephemeral=True)
            return
        
        if self.current_image_index > 0 and len(self.ship_images) > 1:
            self.current_image_index -= 1
            await self.update_ship_display(interaction)
        else:
            await interaction.response.send_message("❌ Already at the first image.", ephemeral=True)
    
    @discord.ui.button(label="Next Image ▶️", style=discord.ButtonStyle.secondary, custom_id="next_image")
    async def next_image(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to next image"""
        if self.user_id and interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the original user can navigate.", ephemeral=True)
            return
        
        if self.current_image_index < len(self.ship_images) - 1 and len(self.ship_images) > 1:
            self.current_image_index += 1
            await self.update_ship_display(interaction)
        else:
            await interaction.response.send_message("❌ Already at the last image.", ephemeral=True)
    
    @discord.ui.button(label="🛒 View Pledge Store", style=discord.ButtonStyle.success, custom_id="view_pledge_store")
    async def view_pledge_store(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View ship in RSI pledge store"""
        current_ship = self.ships[self.current_index]
        ship_name = current_ship.get('name', '')
        
        # Try to find store URL
        store_url = current_ship.get('store_url')
        if not store_url:
            # Generate potential store URL
            ship_slug = ship_name.lower().replace(' ', '-').replace('_', '-')
            store_url = f"https://robertsspaceindustries.com/pledge/ships/{ship_slug}/{ship_slug}"
        
        # Create embed with store information
        embed = discord.Embed(
            title=f"🛒 {ship_name} - Pledge Store",
            description=f"View **{ship_name}** in the RSI Pledge Store",
            color=0x00ff00
        )
        
        if current_ship.get('price_usd'):
            embed.add_field(
                name="💰 Current Price",
                value=f"${current_ship['price_usd']:.0f} USD",
                inline=True
            )
        
        if current_ship.get('availability'):
            embed.add_field(
                name="📅 Availability",
                value=current_ship['availability'],
                inline=True
            )
        
        # Add store button
        view = discord.ui.View()
        store_button = discord.ui.Button(
            label="Open RSI Store",
            style=discord.ButtonStyle.link,
            url=store_url,
            emoji="🛒"
        )
        view.add_item(store_button)
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    @discord.ui.button(label="🔄 Find CCUs", style=discord.ButtonStyle.secondary, custom_id="find_ccus")
    async def find_ccus(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Find CCU options for current ship"""
        await interaction.response.defer(ephemeral=True)
        
        current_ship = self.ships[self.current_index]
        ship_name = current_ship.get('name', '')
        
        # Get CCU information
        ccus = await enhanced_ship_embed_system.find_ship_ccus(ship_name)
        
        embed = discord.Embed(
            title=f"🔄 CCU Options for {ship_name}",
            color=0x5865f2
        )
        
        if ccus:
            ccu_text = []
            for ccu in ccus[:10]:  # Limit to top 10
                cost = ccu.get('ccu_cost', 0)
                source_ship = ccu.get('name', 'Unknown')
                ccu_text.append(f"**{source_ship}** → ${cost:.0f} CCU")
            
            embed.add_field(
                name="💰 Available CCUs (Cheapest First)",
                value="\n".join(ccu_text),
                inline=False
            )
        else:
            embed.add_field(
                name="❌ No CCUs Found",
                value=f"No CCU options found for {ship_name}",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🎨 Paints & Variants", style=discord.ButtonStyle.secondary, custom_id="find_paints")
    async def find_paints(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Find paints and variants for current ship"""
        await interaction.response.defer(ephemeral=True)
        
        current_ship = self.ships[self.current_index]
        ship_name = current_ship.get('name', '')
        
        # Get paint information
        paints = await enhanced_ship_embed_system.find_ship_paints(ship_name)
        
        embed = discord.Embed(
            title=f"🎨 Paints & Variants for {ship_name}",
            color=0xe74c3c
        )
        
        if paints:
            paint_text = []
            for paint in paints[:10]:  # Limit to top 10
                paint_name = paint.get('name', 'Unknown')
                price = paint.get('price_usd')
                if price:
                    paint_text.append(f"**{paint_name}** - ${price:.0f}")
                else:
                    paint_text.append(f"**{paint_name}**")
            
            embed.add_field(
                name="🎨 Available Paints",
                value="\n".join(paint_text),
                inline=False
            )
        else:
            embed.add_field(
                name="❌ No Paints Found",
                value=f"No paint variants found for {ship_name}",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    async def on_timeout(self):
        """Handle view timeout"""
        for item in self.children:
            item.disabled = True
        
        if self.message:
            try:
                await self.message.edit(view=self)
            except:
                pass