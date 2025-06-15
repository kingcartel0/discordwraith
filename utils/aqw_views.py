"""
Discord views for AQW Wiki search results with image navigation
"""

import discord
from discord.ext import commands
from typing import List, Dict, Optional
import asyncio
from utils.aqw_scraper import search_aqw_items, search_aqw_worlds

class ImageNavigationView(discord.ui.View):
    def __init__(self, data: Dict, user_id: int):
        super().__init__(timeout=None)  # Persistent view
        self.data = data
        self.user_id = user_id
        self.current_image = 0
        self.images = data.get('images', [])
        
        # Add the link button with proper URL
        link_button = self.create_link_button()
        self.add_item(link_button)
        
        # Update button states
        self.update_buttons()
    
    def update_buttons(self):
        """Update button states based on current image position"""
        self.previous_button.disabled = self.current_image == 0
        self.next_button.disabled = self.current_image >= len(self.images) - 1
        
        # Update button labels with current position
        total_images = len(self.images)
        if total_images > 0:
            self.previous_button.label = f"◀ Previous ({self.current_image + 1}/{total_images})"
            self.next_button.label = f"Next ({self.current_image + 1}/{total_images}) ▶"
        else:
            self.previous_button.label = "◀ Previous"
            self.next_button.label = "Next ▶"
    
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """Only allow the original user to interact"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "You can't interact with this search result.", 
                ephemeral=True
            )
            return False
        return True
    
    def create_embed(self) -> discord.Embed:
        """Create embed with current image and information"""
        item_type = self.data.get('type', 'item')
        name = self.data.get('name', 'Unknown')
        
        if item_type == 'item':
            category = self.data.get('category', 'Unknown')
            title = f"🗡️ {name} - {category}" if category != 'Unknown' else f"🗡️ {name}"
            embed = discord.Embed(
                title=title,
                url=self.data.get('url', ''),
                color=self.get_rarity_color()
            )
            
            # Add item-specific fields
            embed.add_field(
                name="Category",
                value=self.data.get('category', 'Unknown'),
                inline=True
            )
            
            rarity = self.data.get('rarity', 'Unknown')
            embed.add_field(
                name="Rarity",
                value=rarity,
                inline=True
            )
            
            # Add price information in separate fields
            price = self.data.get('price', 'N/A')
            if price != 'N/A' and price != 'Unknown':
                embed.add_field(
                    name="💰 Price",
                    value=price,
                    inline=True
                )
            
            sellback = self.data.get('sellback', 'N/A')
            if sellback != 'N/A' and sellback != 'Unknown':
                embed.add_field(
                    name="💵 Sellback",
                    value=sellback,
                    inline=True
                )
            
            # Add location/how to get (full width field)
            location = self.data.get('location', 'Unknown')
            if location and location != 'Unknown' and location != 'N/A':
                embed.add_field(
                    name="📍 Location/How to Get",
                    value=location[:300] + "..." if len(location) > 300 else location,
                    inline=False
                )
            
            # Add description (full width field)
            description = self.data.get('description', '')
            if description and description != 'N/A' and description.strip():
                embed.add_field(
                    name="📖 Description",
                    value=description[:400] + "..." if len(description) > 400 else description,
                    inline=False
                )
            
            # Add special notes (full width field)
            special_notes = self.data.get('special_notes', '')
            if special_notes and special_notes != 'N/A' and special_notes.strip():
                embed.add_field(
                    name="⚠️ Special Notes",
                    value=special_notes[:250] + "..." if len(special_notes) > 250 else special_notes,
                    inline=False
                )
            
            # Add stats if available (full width field)
            stats = self.data.get('stats', '')
            if stats and stats != 'N/A' and stats != 'Unknown':
                if isinstance(stats, dict):
                    stats_text = "\n".join([f"**{k}**: {v}" for k, v in stats.items()][:4])
                else:
                    stats_text = str(stats)[:300]
                embed.add_field(
                    name="⚔️ Stats/Requirements",
                    value=stats_text,
                    inline=False
                )
            
            # Show additional info only for Imgur images as requested
            if self.images and any('imgur.com' in img for img in self.images):
                additional_info = self.data.get('additional_info', '')
                if additional_info and additional_info != 'N/A' and additional_info.strip():
                    embed.add_field(
                        name="ℹ️ Additional Information",
                        value=additional_info[:200] + "..." if len(additional_info) > 200 else additional_info,
                        inline=False
                    )
                
        else:  # world
            location_type = self.data.get('type', 'Location')
            title = f"🌍 {name} - {location_type}" if location_type != 'Location' else f"🌍 {name}"
            embed = discord.Embed(
                title=title,
                url=self.data.get('url', ''),
                color=0x3498db
            )
            
            level_range = self.data.get('level_range', 'Unknown')
            if level_range != 'Unknown':
                embed.add_field(
                    name="Level Range",
                    value=level_range,
                    inline=True
                )
            
            # Add NPCs if available
            npcs = self.data.get('npcs', [])
            if npcs:
                npc_text = ", ".join(npcs[:5])
                if len(npcs) > 5:
                    npc_text += f" and {len(npcs) - 5} more..."
                embed.add_field(
                    name="NPCs",
                    value=npc_text,
                    inline=False
                )
            
            # Add monsters if available
            monsters = self.data.get('monsters', [])
            if monsters:
                monster_text = ", ".join(monsters[:5])
                if len(monsters) > 5:
                    monster_text += f" and {len(monsters) - 5} more..."
                embed.add_field(
                    name="Monsters",
                    value=monster_text,
                    inline=False
                )
        
        # Add description
        description = self.data.get('description', '')
        if description:
            embed.description = description[:500] + "..." if len(description) > 500 else description
        
        # Set main image if available with URL validation - display imgur.com as full gallery
        if self.images and self.current_image < len(self.images):
            image_url = self.images[self.current_image]
            if self._is_valid_image_url(image_url):
                # Use imgur.com URLs exactly as they appear without modification
                if 'imgur.com' in image_url:
                    # Display imgur.com images at full size without changing URLs
                    embed.set_image(url=image_url)
                else:
                    # For other images, use the full URL method
                    full_image_url = self._get_full_image_url(image_url)
                    embed.set_image(url=full_image_url)
                
                # Add comprehensive gallery information for multiple images
                if len(self.images) > 1:
                    # Count imgur.com vs wiki images
                    imgur_count = self.data.get('imgur_count', 0)
                    wiki_count = self.data.get('wiki_count', 0)
                    
                    # Create gallery field with image source breakdown
                    gallery_info = f"**Total Images:** {len(self.images)}\n"
                    if imgur_count > 0:
                        gallery_info += f"📸 Imgur.com: {imgur_count}\n"
                    if wiki_count > 0:
                        gallery_info += f"🌐 Wiki Images: {wiki_count}\n"
                    
                    # Show current image source
                    current_image_url = self.images[self.current_image]
                    if 'imgur.com' in current_image_url:
                        gallery_info += f"\n**Current:** Imgur.com Gallery Image"
                    else:
                        gallery_info += f"\n**Current:** Wiki Image"
                    
                    embed.add_field(
                        name="🖼️ Image Gallery",
                        value=gallery_info,
                        inline=False
                    )
                    
                    embed.set_footer(text=f"Image {self.current_image + 1} of {len(self.images)} • Use ◀ ▶ to navigate gallery")
                else:
                    # Single image - show source information
                    if self.images:
                        current_image_url = self.images[0]
                        if 'imgur.com' in current_image_url:
                            embed.set_footer(text="Imgur.com Gallery Image • AQW Wiki")
                        else:
                            embed.set_footer(text="Wiki Image • AQW Wiki")
            else:
                embed.set_footer(text=f"Image {self.current_image + 1} unavailable • AQW Wiki")
        else:
            embed.set_footer(text="No images available • AQW Wiki")
        
        return embed
    
    def _is_valid_image_url(self, url: str) -> bool:
        """Validate image URL for Discord embed compatibility"""
        if not url or not isinstance(url, str):
            return False
        
        # Check if URL is properly formatted
        if not url.startswith(('http://', 'https://')):
            return False
        
        # Check for common image extensions
        valid_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.webp')
        url_lower = url.lower()
        
        # Allow URLs with image extensions or common image hosting patterns
        if (any(url_lower.endswith(ext) for ext in valid_extensions) or
            any(host in url_lower for host in ['imgur.com', 'i.redd.it', 'cdn.discord', 'wikidot.com'])):
            return True
        
        # Additional check for valid URL format
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return bool(parsed.scheme and parsed.netloc)
        except:
            return False
    
    def _get_full_image_url(self, url: str) -> str:
        """Return original URL without any modifications for imgur.com, only modify wikidot URLs"""
        if not url:
            return url
        
        # Only modify Wikidot images to remove thumbnail parameters
        if 'wikidot.com' in url:
            # Remove size parameters like /resized-images/120
            if '/resized-images/' in url:
                url = url.replace('/resized-images/120', '').replace('/resized-images/150', '').replace('/resized-images/200', '')
            # Remove thumbnail parameters
            if '?thumbnail=' in url:
                url = url.split('?thumbnail=')[0]
        
        # For imgur.com URLs, return exactly as they are - no modifications
        return url
    
    def get_rarity_color(self) -> int:
        """Get embed color based on item rarity"""
        rarity = self.data.get('rarity', '').lower()
        
        if 'legend' in rarity:
            return 0xff6b35  # Orange for legendary
        elif 'epic' in rarity:
            return 0x9b59b6  # Purple for epic
        elif 'rare' in rarity:
            return 0x3498db  # Blue for rare
        elif 'uncommon' in rarity:
            return 0x2ecc71  # Green for uncommon
        elif 'common' in rarity:
            return 0x95a5a6  # Gray for common
        else:
            return 0x34495e  # Dark gray for unknown
    
    @discord.ui.button(label="◀ Previous", style=discord.ButtonStyle.secondary, custom_id="aqw_prev")
    async def previous_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to previous image"""
        if self.current_image > 0:
            self.current_image -= 1
            self.update_buttons()
            
            embed = self.create_embed()
            await interaction.response.edit_message(embed=embed, view=self)
        else:
            await interaction.response.defer()
    
    @discord.ui.button(label="Next ▶", style=discord.ButtonStyle.secondary, custom_id="aqw_next")
    async def next_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Navigate to next image"""
        if self.current_image < len(self.images) - 1:
            self.current_image += 1
            self.update_buttons()
            
            embed = self.create_embed()
            await interaction.response.edit_message(embed=embed, view=self)
        else:
            await interaction.response.defer()
    
    def create_link_button(self):
        """Create a link button with proper URL"""
        url = self.data.get('url', 'http://aqwwiki.wikidot.com')
        button = discord.ui.Button(
            label="🔗 Open Wiki Page", 
            style=discord.ButtonStyle.link,
            url=url
        )
        return button
    
    @discord.ui.button(label="🗑️ Close", style=discord.ButtonStyle.danger, custom_id="aqw_close")
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Close the search result"""
        await interaction.response.edit_message(
            content="Search result closed.",
            embed=None,
            view=None
        )
        self.stop()

class SearchResultsView(discord.ui.View):
    def __init__(self, results: List[Dict], search_type: str, query: str, user_id: int):
        super().__init__(timeout=None)  # Persistent view
        self.results = results
        self.search_type = search_type
        self.query = query
        self.user_id = user_id
        
        # Create select menu with results
        if results:
            options = []
            for i, result in enumerate(results[:25]):  # Discord limit of 25 options
                name = result.get('name', 'Unknown')
                category = result.get('category', result.get('type', 'Unknown'))
                
                # Create description based on type
                if result.get('type') == 'world':
                    desc = f"World • Level: {result.get('level_range', 'Unknown')}"
                else:
                    rarity = result.get('rarity', 'Unknown')
                    desc = f"{category} • {rarity}"
                
                options.append(discord.SelectOption(
                    label=name[:100],  # Discord limit
                    description=desc[:100],  # Discord limit
                    value=str(i),
                    emoji="🗡️" if result.get('type') == 'item' else "🌍"
                ))
            
            self.select_menu.options = options
        else:
            self.select_menu.disabled = True
            self.select_menu.placeholder = "No results found"
    
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """Only allow the original user to interact"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "You can't interact with this search result.", 
                ephemeral=True
            )
            return False
        return True
    
    @discord.ui.select(
        placeholder="Select an item or world to view details...",
        min_values=1,
        max_values=1,
        custom_id="aqw_search_select"
    )
    async def select_menu(self, interaction: discord.Interaction, select: discord.ui.Select):
        """Handle selection from the dropdown menu"""
        try:
            index = int(select.values[0])
            selected_result = self.results[index]
            
            # Create detailed view for selected item/world
            view = ImageNavigationView(selected_result, self.user_id)
            embed = view.create_embed()
            
            # Wiki link URL is set in the view's __init__ method
            
            await interaction.response.edit_message(
                embed=embed,
                view=view
            )
            
        except (ValueError, IndexError) as e:
            await interaction.response.send_message(
                "Error selecting result. Please try again.",
                ephemeral=True
            )
    
    @discord.ui.button(label="🔄 New Search", style=discord.ButtonStyle.primary, custom_id="aqw_new_search")
    async def new_search_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Button to start a new search"""
        await interaction.response.send_message(
            f"Use `/aqw-search` to search for items or `/aqw-worlds` to search for worlds!",
            ephemeral=True
        )

def create_search_embed(results: List[Dict], search_type: str, query: str) -> discord.Embed:
    """Create embed showing search results"""
    if not results:
        embed = discord.Embed(
            title=f"🔍 No {search_type} found",
            description=f"No {search_type} found matching '{query}' on AQW Wiki.",
            color=0xe74c3c
        )
        embed.add_field(
            name="Suggestions",
            value="• Try different keywords\n• Check your spelling\n• Try searching for partial names",
            inline=False
        )
        return embed
    
    emoji = "🗡️" if search_type == "items" else "🌍"
    embed = discord.Embed(
        title=f"{emoji} AQW {search_type.title()} Search Results",
        description=f"Found {len(results)} {search_type} matching '{query}'",
        color=0x3498db
    )
    
    # Add preview of first few results
    preview_text = ""
    for i, result in enumerate(results[:5]):
        name = result.get('name', 'Unknown')
        if search_type == "items":
            category = result.get('category', 'Unknown')
            rarity = result.get('rarity', 'Unknown')
            preview_text += f"**{i+1}.** {name} ({category} • {rarity})\n"
        else:
            level_range = result.get('level_range', 'Unknown')
            preview_text += f"**{i+1}.** {name} (Level: {level_range})\n"
    
    if len(results) > 5:
        preview_text += f"*...and {len(results) - 5} more*"
    
    embed.add_field(
        name="Results Preview",
        value=preview_text,
        inline=False
    )
    
    embed.add_field(
        name="Instructions",
        value="Use the dropdown menu below to select a result and view detailed information with images.",
        inline=False
    )
    
    embed.set_footer(text="Data from AQW Wiki • Select from dropdown to view details")
    
    return embed