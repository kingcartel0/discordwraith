"""
Prize Card Views System - New Implementation
Interactive Discord views for prize card management and display
"""

import discord
import asyncio
import io
from typing import Dict, List, Optional
from .prize_card_generator import PrizeCardGenerator

class PrizeCardControlView(discord.ui.View):
    """Control view for generating and managing prize cards"""
    
    def __init__(self, lootbox_system, guild_id: int, card_generator: PrizeCardGenerator):
        super().__init__(timeout=300)  # 5 minute timeout
        self.lootbox_system = lootbox_system
        self.guild_id = guild_id
        self.card_generator = card_generator
        self.current_lootbox = None
        
        # Add placeholder dropdown that will be updated later
        self.setup_placeholder_select()
        
    def setup_placeholder_select(self):
        """Setup placeholder dropdown that will be populated later"""
        placeholder_option = discord.SelectOption(
            label="Loading lootboxes...",
            value="loading",
            description="Please wait while lootboxes are loaded"
        )
        
        self.lootbox_dropdown = discord.ui.Select(
            placeholder="Loading lootboxes...",
            options=[placeholder_option],
            row=0
        )
        self.lootbox_dropdown.callback = self.lootbox_select_callback
        self.add_item(self.lootbox_dropdown)
        
    async def update_lootbox_options(self):
        """Update the dropdown with actual lootbox options"""
        try:
            # Get lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            if not lootboxes:
                # No lootboxes available
                options = [discord.SelectOption(
                    label="No lootboxes available",
                    value="none",
                    description="Create lootboxes first using /lootbox manage"
                )]
            else:
                # Create options from available lootboxes
                options = []
                for lootbox in lootboxes[:25]:  # Discord limit of 25 options
                    options.append(discord.SelectOption(
                        label=lootbox['name'][:100],  # Discord label limit
                        value=str(lootbox['id']),
                        description=f"Generate cards for {lootbox['name']}"[:100]  # Discord description limit
                    ))
            
            # Update the dropdown options
            self.lootbox_dropdown.options = options
            self.lootbox_dropdown.placeholder = "Choose a lootbox to generate cards for..."
            
        except Exception as e:
            print(f"Error updating lootbox options: {e}")
            # Add error option
            error_option = discord.SelectOption(
                label="Error loading lootboxes",
                value="error", 
                description="Failed to load available lootboxes"
            )
            self.lootbox_dropdown.options = [error_option]
            self.lootbox_dropdown.placeholder = "Error loading lootboxes..."
        
    async def lootbox_select_callback(self, interaction: discord.Interaction):
        """Select which lootbox to generate cards for"""
        try:
            await interaction.response.defer()
            
            select = self.lootbox_dropdown
            selected_value = select.values[0]
            
            if selected_value in ["none", "error"]:
                await interaction.followup.send("❌ No valid lootbox selected!", ephemeral=True)
                return
            
            # Get selected lootbox
            lootbox_id = int(selected_value)
            lootbox = await self.lootbox_system.get_lootbox_by_id(lootbox_id)
            
            if not lootbox:
                await interaction.followup.send("❌ Lootbox not found!", ephemeral=True)
                return
                
            self.current_lootbox = lootbox
            
            # Get prizes for this lootbox
            prizes = await self.lootbox_system.get_lootbox_prizes(lootbox_id)
            
            embed = discord.Embed(
                title=f"🎴 Prize Cards: {lootbox['name']}",
                description=f"Found {len(prizes)} prizes ready for card generation",
                color=discord.Color.blue()
            )
            
            embed.add_field(
                name="Available Actions",
                value="• Generate single prize card\n• Create full collection gallery\n• Show rarity showcase",
                inline=False
            )
            
            await interaction.followup.edit_message(interaction.message.id, embed=embed, view=self)
            
        except Exception as e:
            await interaction.followup.send(f"❌ Error selecting lootbox: {e}", ephemeral=True)
    
    @discord.ui.button(label="🎴 Generate Random Card", style=discord.ButtonStyle.primary, row=1)
    async def generate_random_card(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate a random prize card"""
        try:
            await interaction.response.defer()
            
            if not self.current_lootbox:
                await interaction.followup.send("❌ Please select a lootbox first!", ephemeral=True)
                return
                
            # Get a random prize
            prizes = await self.lootbox_system.get_lootbox_prizes(self.current_lootbox['id'])
            if not prizes:
                await interaction.followup.send("❌ No prizes found in this lootbox!", ephemeral=True)
                return
                
            import random
            prize = random.choice(prizes)
            
            # Generate card
            card_image = await self.generate_prize_card(prize)
            
            if card_image:
                embed = discord.Embed(
                    title=f"🎴 Prize Card: {prize['name']}",
                    description=f"**Rarity:** {prize['rarity'].title()}\n**Type:** {prize['prize_type'].title()}",
                    color=self.get_rarity_color(prize['rarity'])
                )
                
                # Send card as attachment
                card_file = discord.File(card_image, filename=f"prize_card_{prize['id']}.png")
                embed.set_image(url=f"attachment://prize_card_{prize['id']}.png")
                
                await interaction.followup.send(embed=embed, file=card_file)
            else:
                await interaction.followup.send("❌ Failed to generate prize card!", ephemeral=True)
                
        except Exception as e:
            await interaction.followup.send(f"❌ Error generating card: {e}", ephemeral=True)
    
    @discord.ui.button(label="🎨 Full Collection", style=discord.ButtonStyle.secondary, row=1)
    async def generate_collection(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate collection of all prize cards"""
        try:
            await interaction.response.defer()
            
            if not self.current_lootbox:
                await interaction.followup.send("❌ Please select a lootbox first!", ephemeral=True)
                return
                
            prizes = await self.lootbox_system.get_lootbox_prizes(self.current_lootbox['id'])
            if not prizes:
                await interaction.followup.send("❌ No prizes found in this lootbox!", ephemeral=True)
                return
            
            # Limit to first 10 prizes to avoid overwhelming
            limited_prizes = prizes[:10]
            
            embed = discord.Embed(
                title=f"🎨 Prize Collection: {self.current_lootbox['name']}",
                description=f"Showing {len(limited_prizes)} of {len(prizes)} prizes",
                color=discord.Color.purple()
            )
            
            # Generate cards for each prize (simplified for performance)
            for i, prize in enumerate(limited_prizes):
                rarity_emoji = self.get_rarity_emoji(prize['rarity'])
                embed.add_field(
                    name=f"{rarity_emoji} {prize['name']}",
                    value=f"**{prize['rarity'].title()}** • {prize['prize_type'].title()}",
                    inline=True
                )
                
                # Add separator every 3 items
                if (i + 1) % 3 == 0:
                    embed.add_field(name="\u200b", value="\u200b", inline=False)
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            await interaction.followup.send(f"❌ Error generating collection: {e}", ephemeral=True)
    
    async def generate_prize_card(self, prize: dict) -> Optional[io.BytesIO]:
        """Generate a visual prize card for the given prize"""
        try:
            # Get rarity colors
            rarity = prize['rarity'].lower()
            colors = self.card_generator.rarity_colors.get(rarity, self.card_generator.rarity_colors['common'])
            
            # Create card with proper rounded corners to prevent bleeding
            card = self.card_generator.create_gradient_background(
                self.card_generator.card_width,
                self.card_generator.card_height,
                colors['primary'],
                colors['secondary'],
                radius=self.card_generator.corner_radius  # This prevents bleeding
            )
            
            # Convert PIL image to BytesIO for Discord
            output = io.BytesIO()
            if hasattr(card, 'format'):
                card.save(output, format='PNG')
            else:
                # Handle RGBA images
                card.convert('RGB').save(output, format='PNG')
            output.seek(0)
            
            return output
            
        except Exception as e:
            print(f"❌ Error generating prize card: {e}")
            return None
    
    def get_rarity_color(self, rarity: str) -> int:
        """Get Discord color for rarity"""
        colors = {
            'common': 0x9CA3AF,
            'uncommon': 0x10B981,
            'rare': 0x3B82F6,
            'epic': 0x8B5CF6,
            'legendary': 0xF59E0B,
            'mythic': 0xEF4444
        }
        return colors.get(rarity.lower(), 0x9CA3AF)
    
    def get_rarity_emoji(self, rarity: str) -> str:
        """Get emoji for rarity"""
        emojis = {
            'common': '⚪',
            'uncommon': '🟢',
            'rare': '🔵',
            'epic': '🟣',
            'legendary': '🟡',
            'mythic': '🔴'
        }
        return emojis.get(rarity.lower(), '⚪')
    
    async def on_timeout(self):
        """Handle view timeout"""
        # Disable all components
        for item in self.children:
            item.disabled = True