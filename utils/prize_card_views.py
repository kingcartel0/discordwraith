"""
Prize Card Visualization Views
Discord interface for generating and displaying prize cards
"""

import discord
from typing import Dict, List, Optional
from .prize_card_generator import PrizeCardGenerator
from .lootbox_system import LootboxSystem
import asyncio

class PrizeCardVisualizationView(discord.ui.View):
    """Main interface for prize card visualization"""
    
    def __init__(self, lootbox_system: LootboxSystem, guild_id: int):
        super().__init__(timeout=300)
        self.lootbox_system = lootbox_system
        self.guild_id = guild_id
        self.card_generator = PrizeCardGenerator()
        
    async def check_bot_manager_permissions(self, interaction: discord.Interaction) -> bool:
        """Check if user has bot manager permissions"""
        # Check if user is server admin
        if interaction.user.guild_permissions.administrator:
            return True
            
        # Check for bot manager role
        bot_manager_role = discord.utils.get(interaction.guild.roles, name="Bot Manager")
        if bot_manager_role and bot_manager_role in interaction.user.roles:
            return True
            
        # Check if user ID is the hardcoded bot manager
        if interaction.user.id == 1361945247331913850:
            return True
            
        try:
            await interaction.response.send_message("Only bot managers can generate prize cards. You need Administrator permission or the Bot Manager role.", ephemeral=True)
        except discord.InteractionResponded:
            await interaction.followup.send("Only bot managers can generate prize cards. You need Administrator permission or the Bot Manager role.", ephemeral=True)
        return False
    
    @discord.ui.button(label="🎴 Generate Single Card", style=discord.ButtonStyle.primary, custom_id="generate_single_card")
    async def generate_single_card(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate a single prize card"""
        if not await self.check_bot_manager_permissions(interaction):
            return
        
        try:
            # Get lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            if not lootboxes:
                await interaction.response.send_message("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            view = LootboxSelectionView(self.lootbox_system, self.guild_id, self.card_generator, mode="single")
            await interaction.response.send_message("🎴 **Select a lootbox to generate a card from:**", view=view, ephemeral=True)
        except discord.InteractionResponded:
            # Fallback to followup if interaction was already responded to
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            view = LootboxSelectionView(self.lootbox_system, self.guild_id, self.card_generator, mode="single")
            await interaction.followup.send("🎴 **Select a lootbox to generate a card from:**", view=view, ephemeral=True)
    
    @discord.ui.button(label="🎰 Generate Card Collection", style=discord.ButtonStyle.secondary, custom_id="generate_collection")
    async def generate_collection(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate a collection of prize cards"""
        if not await self.check_bot_manager_permissions(interaction):
            return
        
        try:
            # Get lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            if not lootboxes:
                await interaction.response.send_message("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            view = LootboxSelectionView(self.lootbox_system, self.guild_id, self.card_generator, mode="collection")
            await interaction.response.send_message("🎰 **Select a lootbox to generate a card collection from:**", view=view, ephemeral=True)
        except discord.InteractionResponded:
            # Fallback to followup if interaction was already responded to
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            view = LootboxSelectionView(self.lootbox_system, self.guild_id, self.card_generator, mode="collection")
            await interaction.followup.send("🎰 **Select a lootbox to generate a card collection from:**", view=view, ephemeral=True)
    
    @discord.ui.button(label="⚡ Generate Rarity Showcase", style=discord.ButtonStyle.success, custom_id="generate_rarity_showcase")
    async def generate_rarity_showcase(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate a showcase of all rarity levels"""
        if not await self.check_bot_manager_permissions(interaction):
            return
        
        try:
            # Get lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            if not lootboxes:
                await interaction.response.send_message("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            view = LootboxSelectionView(self.lootbox_system, self.guild_id, self.card_generator, mode="rarity")
            await interaction.response.send_message("⚡ **Select a lootbox to generate a rarity showcase from:**", view=view, ephemeral=True)
        except discord.InteractionResponded:
            # Fallback to followup if interaction was already responded to
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            view = LootboxSelectionView(self.lootbox_system, self.guild_id, self.card_generator, mode="rarity")
            await interaction.followup.send("⚡ **Select a lootbox to generate a rarity showcase from:**", view=view, ephemeral=True)
    
    @discord.ui.button(label="🎲 Random Prize Cards", style=discord.ButtonStyle.danger, custom_id="generate_random_cards")
    async def generate_random_cards(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate random prize cards"""
        if not await self.check_bot_manager_permissions(interaction):
            return
        
        try:
            # Get lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            if not lootboxes:
                await interaction.response.send_message("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            view = LootboxSelectionView(self.lootbox_system, self.guild_id, self.card_generator, mode="random")
            await interaction.response.send_message("🎲 **Select a lootbox to generate random cards from:**", view=view, ephemeral=True)
        except discord.InteractionResponded:
            # Fallback to followup if interaction was already responded to
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            view = LootboxSelectionView(self.lootbox_system, self.guild_id, self.card_generator, mode="random")
            await interaction.followup.send("🎲 **Select a lootbox to generate random cards from:**", view=view, ephemeral=True)

class LootboxSelectionView(discord.ui.View):
    """View for selecting lootboxes"""
    
    def __init__(self, lootbox_system: LootboxSystem, guild_id: int, card_generator: PrizeCardGenerator, mode: str):
        super().__init__(timeout=300)
        self.lootbox_system = lootbox_system
        self.guild_id = guild_id
        self.card_generator = card_generator
        self.mode = mode
        
        # Add lootbox selection dropdown
        self.add_item(LootboxSelectDropdown(lootbox_system, guild_id, card_generator, mode))

class LootboxSelectDropdown(discord.ui.Select):
    """Dropdown for selecting lootboxes"""
    
    def __init__(self, lootbox_system: LootboxSystem, guild_id: int, card_generator: PrizeCardGenerator, mode: str):
        self.lootbox_system = lootbox_system
        self.guild_id = guild_id
        self.card_generator = card_generator
        self.mode = mode
        
        # We'll populate options in the callback since async is needed
        super().__init__(placeholder="Loading lootboxes...", options=[
            discord.SelectOption(label="Loading...", value="loading")
        ])
        
        # Schedule population of options
        try:
            asyncio.create_task(self.populate_options())
        except RuntimeError:
            # If no event loop is running, we'll populate during the first callback
            pass
    
    async def populate_options(self):
        """Populate dropdown with lootbox options"""
        try:
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            options = []
            for lootbox in lootboxes:
                # Get prize count
                prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
                prize_count = len(prizes) if prizes else 0
                
                options.append(discord.SelectOption(
                    label=lootbox['name'],
                    value=str(lootbox['id']),
                    description=f"{prize_count} prizes • {lootbox['description'][:50]}{'...' if len(lootbox['description']) > 50 else ''}"
                ))
            
            if options:
                self.options = options
                self.placeholder = "Select a lootbox..."
            else:
                self.options = [discord.SelectOption(label="No lootboxes available", value="none")]
                self.placeholder = "No lootboxes found"
                
        except Exception as e:
            print(f"Error populating lootbox options: {e}")
            self.options = [discord.SelectOption(label="Error loading lootboxes", value="error")]
    
    async def callback(self, interaction: discord.Interaction):
        """Handle lootbox selection"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Check if we need to populate options first
            if self.values[0] == "loading":
                # Try to populate options now
                await self.populate_options()
                if self.values[0] == "loading":
                    await interaction.followup.send("❌ Still loading lootboxes, please try again in a moment.", ephemeral=True)
                    return
            
            if self.values[0] in ["none", "error"]:
                await interaction.followup.send("❌ Please try again.", ephemeral=True)
                return
            
            lootbox_id = int(self.values[0])
            
            # Get lootbox info
            lootbox = await self.lootbox_system.get_lootbox(lootbox_id)
            if not lootbox:
                await interaction.followup.send("❌ Lootbox not found.", ephemeral=True)
                return
            
            # Get prizes
            prizes = await self.lootbox_system.get_lootbox_prizes(lootbox_id)
            if not prizes:
                await interaction.followup.send("❌ No prizes found in this lootbox.", ephemeral=True)
                return
            
            # Generate cards based on mode
            if self.mode == "single":
                await self.generate_single_card(interaction, lootbox, prizes)
            elif self.mode == "collection":
                await self.generate_collection(interaction, lootbox, prizes)
            elif self.mode == "rarity":
                await self.generate_rarity_showcase(interaction, lootbox, prizes)
            elif self.mode == "random":
                await self.generate_random_cards(interaction, lootbox, prizes)
                
        except Exception as e:
            print(f"Error in lootbox selection callback: {e}")
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
    
    async def generate_single_card(self, interaction: discord.Interaction, lootbox: Dict, prizes: List[Dict]):
        """Generate a single prize card"""
        import random
        
        # Select random prize
        prize = random.choice(prizes)
        
        # Generate card
        card_image = self.card_generator.create_prize_card(prize)
        
        # Save as bytes
        card_bytes = self.card_generator.save_card_as_bytes(card_image)
        
        # Create embed
        embed = discord.Embed(
            title=f"🎴 Prize Card: {prize['name']}",
            description=f"**Lootbox:** {lootbox['name']}\n**Rarity:** {prize['rarity'].title()}",
            color=discord.Color.from_str(self.card_generator.rarity_colors[prize['rarity']]['primary'])
        )
        
        # Send card
        file = discord.File(card_bytes, filename=f"prize_card_{prize['name'].replace(' ', '_')}.png")
        embed.set_image(url=f"attachment://prize_card_{prize['name'].replace(' ', '_')}.png")
        
        await interaction.followup.send(embed=embed, file=file, ephemeral=True)
    
    async def generate_collection(self, interaction: discord.Interaction, lootbox: Dict, prizes: List[Dict]):
        """Generate a collection of prize cards"""
        # Limit to 9 cards for display
        display_prizes = prizes[:9]
        
        # Generate collection
        collection_image = self.card_generator.create_card_collection(display_prizes)
        
        if not collection_image:
            await interaction.followup.send("❌ Failed to generate collection.", ephemeral=True)
            return
        
        # Save as bytes
        collection_bytes = self.card_generator.save_card_as_bytes(collection_image)
        
        # Create embed
        embed = discord.Embed(
            title=f"🎰 Prize Collection: {lootbox['name']}",
            description=f"**Total Prizes:** {len(prizes)}\n**Showing:** {len(display_prizes)} cards",
            color=discord.Color.gold()
        )
        
        # Send collection
        file = discord.File(collection_bytes, filename=f"prize_collection_{lootbox['name'].replace(' ', '_')}.png")
        embed.set_image(url=f"attachment://prize_collection_{lootbox['name'].replace(' ', '_')}.png")
        
        await interaction.followup.send(embed=embed, file=file, ephemeral=True)
    
    async def generate_rarity_showcase(self, interaction: discord.Interaction, lootbox: Dict, prizes: List[Dict]):
        """Generate a showcase of all rarity levels"""
        # Group prizes by rarity
        rarity_groups = {}
        for prize in prizes:
            rarity = prize['rarity']
            if rarity not in rarity_groups:
                rarity_groups[rarity] = []
            rarity_groups[rarity].append(prize)
        
        # Select one prize from each rarity
        showcase_prizes = []
        rarities = ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']
        
        for rarity in rarities:
            if rarity in rarity_groups:
                import random
                showcase_prizes.append(random.choice(rarity_groups[rarity]))
        
        if not showcase_prizes:
            await interaction.followup.send("❌ No prizes found for showcase.", ephemeral=True)
            return
        
        # Generate showcase
        showcase_image = self.card_generator.create_card_collection(showcase_prizes)
        
        if not showcase_image:
            await interaction.followup.send("❌ Failed to generate showcase.", ephemeral=True)
            return
        
        # Save as bytes
        showcase_bytes = self.card_generator.save_card_as_bytes(showcase_image)
        
        # Create embed
        embed = discord.Embed(
            title=f"⚡ Rarity Showcase: {lootbox['name']}",
            description=f"**Rarities Available:** {', '.join(rarity_groups.keys())}\n**Cards Shown:** {len(showcase_prizes)}",
            color=discord.Color.purple()
        )
        
        # Send showcase
        file = discord.File(showcase_bytes, filename=f"rarity_showcase_{lootbox['name'].replace(' ', '_')}.png")
        embed.set_image(url=f"attachment://rarity_showcase_{lootbox['name'].replace(' ', '_')}.png")
        
        await interaction.followup.send(embed=embed, file=file, ephemeral=True)
    
    async def generate_random_cards(self, interaction: discord.Interaction, lootbox: Dict, prizes: List[Dict]):
        """Generate random prize cards"""
        import random
        
        # Select 6 random prizes
        num_cards = min(6, len(prizes))
        random_prizes = random.sample(prizes, num_cards)
        
        # Generate cards
        cards_image = self.card_generator.create_card_collection(random_prizes)
        
        if not cards_image:
            await interaction.followup.send("❌ Failed to generate random cards.", ephemeral=True)
            return
        
        # Save as bytes
        cards_bytes = self.card_generator.save_card_as_bytes(cards_image)
        
        # Create embed
        embed = discord.Embed(
            title=f"🎲 Random Prize Cards: {lootbox['name']}",
            description=f"**Random Selection:** {num_cards} cards from {len(prizes)} total prizes",
            color=discord.Color.red()
        )
        
        # Send cards
        file = discord.File(cards_bytes, filename=f"random_cards_{lootbox['name'].replace(' ', '_')}.png")
        embed.set_image(url=f"attachment://random_cards_{lootbox['name'].replace(' ', '_')}.png")
        
        await interaction.followup.send(embed=embed, file=file, ephemeral=True)