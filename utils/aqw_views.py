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
            
            # Add location/how to get (full width field) with proper line formatting
            location = self.data.get('location', 'Unknown')
            if location and location != 'Unknown' and location != 'N/A':
                # Format locations properly - each location on its own line
                if '\n' in location:
                    # Already formatted with newlines, just clean up
                    formatted_location = location.strip()
                else:
                    # Single location, keep as is
                    formatted_location = location
                
                # Limit total length but preserve line breaks
                if len(formatted_location) > 300:
                    lines = formatted_location.split('\n')
                    truncated_lines = []
                    total_length = 0
                    
                    for line in lines:
                        if total_length + len(line) + 1 <= 300:  # +1 for newline
                            truncated_lines.append(line)
                            total_length += len(line) + 1
                        else:
                            break
                    
                    formatted_location = '\n'.join(truncated_lines)
                    if len(lines) > len(truncated_lines):
                        formatted_location += '\n...'
                
                embed.add_field(
                    name="📍 Location/How to Get",
                    value=formatted_location,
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
        """Get embed color based on item rarity with enhanced detection"""
        rarity = self.data.get('rarity', '').lower()
        description = self.data.get('description', '').lower()
        name = self.data.get('name', '').lower()
        
        # Combine all text for comprehensive rarity detection
        combined_text = f"{rarity} {description} {name}"
        
        # Enhanced rarity detection with comprehensive color mapping
        combined_text_lower = combined_text.lower()
        
        # Match the enhanced rarity detection from the scraper
        if any(keyword in combined_text_lower for keyword in ['legendary', 'legend', 'artifact', 'mythic']):
            return 0xffd700  # Gold for legendary items
        elif any(keyword in combined_text_lower for keyword in ['doom', 'doomwood', 'sepulchure', 'undead']):
            return 0x8b0000  # Dark red for doom items
        elif any(keyword in combined_text_lower for keyword in ['nulgath', 'archfiend', 'void', 'nation']):
            return 0x4b0082  # Indigo for nulgath items
        elif any(keyword in combined_text_lower for keyword in ['chaos', 'chaorrupted', 'drakath', 'champion']):
            return 0x800080  # Purple for chaos items
        elif any(keyword in combined_text_lower for keyword in ['epic', 'heroic', 'guardian', 'elite']):
            return 0x9b59b6  # Purple for epic
        elif any(keyword in combined_text_lower for keyword in ['rare', 'limited', 'exclusive', 'special edition']):
            return 0x3498db  # Blue for rare
        elif any(keyword in combined_text_lower for keyword in ['seasonal', 'event', 'holiday', 'limited time']):
            return 0xe67e22  # Orange for seasonal/special
        elif any(keyword in combined_text_lower for keyword in ['uncommon', 'enhanced', 'improved']):
            return 0x2ecc71  # Green for uncommon
        elif any(keyword in combined_text_lower for keyword in ['common', 'basic', 'starter', 'default']):
            return 0x95a5a6  # Gray for common
        else:
            return 0x34495e  # Dark gray for unknown rarity
    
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
    def __init__(self, results: List[Dict], search_type: str, query: str, user_id: int, all_results: Dict = None):
        super().__init__(timeout=None)  # Persistent view
        self.results = results or []
        self.search_type = search_type
        self.query = query
        self.user_id = user_id
        self.all_results = all_results or {'items': [], 'worlds': []}
        self.current_page = 0
        self.items_per_page = 25
        
        # Debug logging for initialization
        print(f"DEBUG SearchResultsView: Initializing with {len(self.results)} results")
        print(f"DEBUG SearchResultsView: Results sample: {[r.get('name', 'No name') for r in self.results[:3]]}")
        
        # Validate results data before proceeding
        if not self.results:
            print("DEBUG SearchResultsView: No results provided, adding disabled select menu only")
            self.add_disabled_select_menu()
            return
        
        # Clear any existing components first
        self.clear_items()
        
        # Add select menu first (auto-assigned to available row)
        try:
            print("DEBUG SearchResultsView: About to call update_select_menu")
            self.update_select_menu()
            print("DEBUG SearchResultsView: Successfully completed update_select_menu")
        except Exception as e:
            print(f"DEBUG SearchResultsView ERROR: update_select_menu failed: {e}")
            # Emergency fallback - add disabled select menu
            try:
                self.add_disabled_select_menu()
                print("DEBUG SearchResultsView: Added fallback disabled select menu")
            except Exception as fallback_error:
                print(f"DEBUG SearchResultsView CRITICAL ERROR: Even fallback failed: {fallback_error}")
        
        # Then add navigation buttons (auto-assigned to next available rows)
        self.add_navigation_buttons()
    
    def add_navigation_buttons(self):
        """Add buttons to switch between items and worlds"""
        items_count = len(self.all_results.get('items', []))
        worlds_count = len(self.all_results.get('worlds', []))
        
        # Only add buttons if we have both types or if we have results
        if items_count > 0 or worlds_count > 0:
            if items_count > 0:
                items_button = discord.ui.Button(
                    label=f"Items ({items_count})",
                    style=discord.ButtonStyle.primary if self.search_type == "items" else discord.ButtonStyle.secondary,
                    custom_id="aqw_show_items"
                    # Let Discord auto-assign row
                )
                items_button.callback = self.show_items
                self.add_item(items_button)
            
            if worlds_count > 0:
                worlds_button = discord.ui.Button(
                    label=f"Worlds ({worlds_count})",
                    style=discord.ButtonStyle.primary if self.search_type == "worlds" else discord.ButtonStyle.secondary,
                    custom_id="aqw_show_worlds"
                    # Let Discord auto-assign row
                )
                worlds_button.callback = self.show_worlds
                self.add_item(worlds_button)
            
            # Add page navigation if needed
            total_pages = (len(self.results) + self.items_per_page - 1) // self.items_per_page
            if total_pages > 1:
                if self.current_page > 0:
                    prev_button = discord.ui.Button(
                        label="◀ Previous",
                        style=discord.ButtonStyle.secondary,
                        custom_id="aqw_prev_page"
                        # Let Discord auto-assign row
                    )
                    prev_button.callback = self.previous_page
                    self.add_item(prev_button)
                
                if self.current_page < total_pages - 1:
                    next_button = discord.ui.Button(
                        label="Next ▶",
                        style=discord.ButtonStyle.secondary,
                        custom_id="aqw_next_page"
                        # Let Discord auto-assign row
                    )
                    next_button.callback = self.next_page
                    self.add_item(next_button)
    
    def add_disabled_select_menu(self):
        """Add disabled select menu for no results"""
        select_menu = discord.ui.Select(
            placeholder="No results found",
            options=[discord.SelectOption(
                label="No results available",
                value="no_results",
                description="Search returned no items"
            )],
            disabled=True,
            custom_id="aqw_search_select",
            row=0
        )
        self.add_item(select_menu)
    
    def update_select_menu(self):
        """Update select menu options for current page"""
        start_idx = self.current_page * self.items_per_page
        end_idx = start_idx + self.items_per_page
        page_results = self.results[start_idx:end_idx]
        
        if not page_results:
            self.add_disabled_select_menu()
            return
        
        options = []
        for i, result in enumerate(page_results):
            actual_index = start_idx + i
            name = result.get('name', 'Unknown')
            category = result.get('category', result.get('type', 'Unknown'))
            
            # Create description based on type
            if result.get('type') == 'world':
                desc = f"World • Level: {result.get('level_range', 'Unknown')}"
                emoji = "🌍"
            else:
                rarity = result.get('rarity', 'Unknown')
                desc = f"{category} • {rarity}"
                emoji = "🗡️"
            
            # Ensure we have valid strings and truncate properly
            label = str(name)[:100] if name and str(name).strip() else f"Item {actual_index + 1}"
            description = str(desc)[:100] if desc and str(desc).strip() else f"AQW {category}"
            
            # Validate that we have non-empty strings
            if label and description:
                options.append(discord.SelectOption(
                    label=label,
                    description=description,
                    value=str(actual_index),
                    emoji=emoji
                ))
        
        # Validate options before creating select menu
        valid_options = []
        for opt in options:
            # Check that all required fields exist and are non-empty
            if (opt and hasattr(opt, 'label') and opt.label and 
                hasattr(opt, 'value') and opt.value and 
                hasattr(opt, 'description') and opt.description):
                valid_options.append(opt)
        
        # Only create select menu if we have at least one valid option
        if valid_options and len(valid_options) > 0:
            # Add the actual select menu
            total_pages = (len(self.results) + self.items_per_page - 1) // self.items_per_page
            if total_pages > 1:
                placeholder = f"Select from page {self.current_page + 1}/{total_pages}..."
            else:
                placeholder = "Select an item or world to view details..."
                
            select_menu = discord.ui.Select(
                placeholder=placeholder,
                options=valid_options,
                custom_id="aqw_search_select"
                # Don't specify row - let Discord auto-assign
            )
            select_menu.callback = self.select_menu_callback
            self.add_item(select_menu)
        else:
            # Add disabled menu if no valid options
            self.add_disabled_select_menu()
    
    async def select_menu_callback(self, interaction: discord.Interaction):
        """Handle selection from the dropdown menu"""
        try:
            index = int(interaction.data['values'][0])
            selected_result = self.results[index]
            
            # Create detailed view for selected item/world
            view = ImageNavigationView(selected_result, self.user_id)
            embed = view.create_embed()
            
            await interaction.response.edit_message(
                embed=embed,
                view=view
            )
            
        except (ValueError, IndexError) as e:
            await interaction.response.send_message(
                "Error selecting result. Please try again.",
                ephemeral=True
            )
    
    async def show_items(self, interaction: discord.Interaction):
        """Switch to showing items"""
        if not self.all_results.get('items'):
            await interaction.response.send_message("No items found in search results.", ephemeral=True)
            return
            
        self.search_type = "items"
        self.results = self.all_results['items']
        self.current_page = 0
        
        # Clear and rebuild view
        self.clear_items()
        self.add_navigation_buttons()
        self.update_select_menu()
        
        embed = self.create_comprehensive_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    async def show_worlds(self, interaction: discord.Interaction):
        """Switch to showing worlds"""
        if not self.all_results.get('worlds'):
            await interaction.response.send_message("No worlds found in search results.", ephemeral=True)
            return
            
        self.search_type = "worlds"
        self.results = self.all_results['worlds']
        self.current_page = 0
        
        # Clear and rebuild view
        self.clear_items()
        self.add_navigation_buttons()
        self.update_select_menu()
        
        embed = self.create_comprehensive_embed()
        await interaction.response.edit_message(embed=embed, view=self)
    
    async def previous_page(self, interaction: discord.Interaction):
        """Go to previous page"""
        if self.current_page > 0:
            self.current_page -= 1
            self.clear_items()
            self.add_navigation_buttons()
            self.update_select_menu()
            
            embed = self.create_comprehensive_embed()
            await interaction.response.edit_message(embed=embed, view=self)
    
    async def next_page(self, interaction: discord.Interaction):
        """Go to next page"""
        total_pages = (len(self.results) + self.items_per_page - 1) // self.items_per_page
        if self.current_page < total_pages - 1:
            self.current_page += 1
            self.clear_items()
            self.add_navigation_buttons()
            self.update_select_menu()
            
            embed = self.create_comprehensive_embed()
            await interaction.response.edit_message(embed=embed, view=self)
    
    def create_comprehensive_embed(self) -> discord.Embed:
        """Create enhanced embed showing comprehensive search results"""
        total_items = len(self.all_results.get('items', []))
        total_worlds = len(self.all_results.get('worlds', []))
        current_results = len(self.results)
        
        if current_results == 0:
            embed = discord.Embed(
                title=f"🔍 No {self.search_type} found",
                description=f"No {self.search_type} found for '{self.query}'.",
                color=0xe74c3c
            )
            embed.add_field(
                name="Suggestions",
                value="• Try different keywords\n• Check spelling\n• Try searching for partial names",
                inline=False
            )
            return embed
        
        emoji = "🗡️" if self.search_type == "items" else "🌍"
        embed = discord.Embed(
            title=f"{emoji} AQW {self.search_type.title()} Results",
            description=f"Search: **{self.query}**",
            color=0x3498db
        )
        
        # Add summary of all search results
        summary_parts = []
        if total_items > 0:
            summary_parts.append(f"🗡️ **{total_items}** items")
        if total_worlds > 0:
            summary_parts.append(f"🌍 **{total_worlds}** worlds")
        
        if summary_parts:
            embed.add_field(
                name="📊 Total Found",
                value=" • ".join(summary_parts),
                inline=False
            )
        
        # Show current page results preview
        start_idx = self.current_page * self.items_per_page
        end_idx = start_idx + self.items_per_page
        page_results = self.results[start_idx:end_idx]
        
        preview_text = ""
        for i, result in enumerate(page_results[:8]):  # Show up to 8 in preview
            name = result.get('name', 'Unknown')
            if self.search_type == "items":
                category = result.get('category', 'Unknown')
                rarity = result.get('rarity', 'Unknown')
                preview_text += f"**{i+1}.** {name} ({category} • {rarity})\n"
            else:
                level_range = result.get('level_range', 'Unknown')
                preview_text += f"**{i+1}.** {name} (Level: {level_range})\n"
        
        if len(page_results) > 8:
            preview_text += f"*...and {len(page_results) - 8} more*"
        
        embed.add_field(
            name=f"📋 Showing {self.search_type.title()}",
            value=preview_text or "No results to preview",
            inline=False
        )
        
        # Add pagination info if needed
        total_pages = (current_results + self.items_per_page - 1) // self.items_per_page
        if total_pages > 1:
            embed.add_field(
                name="📄 Page Navigation",
                value=f"Page {self.current_page + 1} of {total_pages} • {len(page_results)} items on this page",
                inline=False
            )
        
        embed.add_field(
            name="💡 How to Use",
            value="• Use dropdown menu to select and view details\n• Use buttons to switch between Items/Worlds\n• Navigate pages with Previous/Next buttons",
            inline=False
        )
        
        embed.set_footer(text="Data from AQW Wiki • Select from dropdown to view full details")
        return embed
    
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