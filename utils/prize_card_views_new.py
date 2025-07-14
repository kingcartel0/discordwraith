import discord
import asyncio
from typing import Dict, List
from utils.lootbox_system import LootboxSystem
from utils.prize_card_generator import PrizeCardGenerator

class PrizeCardControlView(discord.ui.View):
    """Main view for prize card generation controls"""
    
    def __init__(self, lootbox_system: LootboxSystem, guild_id: int, card_generator: PrizeCardGenerator):
        super().__init__(timeout=300)
        self.lootbox_system = lootbox_system
        self.guild_id = guild_id
        self.card_generator = card_generator
    
    async def check_bot_manager_permissions(self, interaction: discord.Interaction) -> bool:
        """Check if user has bot manager permissions"""
        # Check if user is bot manager (hardcoded ID)
        if interaction.user.id == 1361945247331913850:
            return True
        
        # Check if user has "Bot Manager" role
        if hasattr(interaction.user, 'roles'):
            for role in interaction.user.roles:
                if role.name == "Bot Manager":
                    return True
        
        # Check if user has administrator permissions
        if interaction.user.guild_permissions.administrator:
            return True
        
        await interaction.response.send_message("❌ You need bot manager permissions to use this command!", ephemeral=True)
        return False
    
    @discord.ui.button(label="🎴 Single Prize Card", style=discord.ButtonStyle.primary, custom_id="generate_single_card")
    async def generate_single_card(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate a single prize card"""
        if not await self.check_bot_manager_permissions(interaction):
            return
        
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Get lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            # Create dropdown with pre-populated options
            view = await self.create_lootbox_selection_view(lootboxes, "single")
            await interaction.followup.send("🎴 **Select a lootbox to generate a single card from:**", view=view, ephemeral=True)
            
        except Exception as e:
            print(f"Error in generate_single_card: {e}")
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
    
    @discord.ui.button(label="✨ AI Art Card", style=discord.ButtonStyle.success, custom_id="generate_ai_card")
    async def generate_ai_card(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate a prize card with AI-generated artwork"""
        if not await self.check_bot_manager_permissions(interaction):
            return
        
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Get lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            # Create dropdown with pre-populated options for AI art
            view = await self.create_lootbox_selection_view(lootboxes, "ai_art")
            await interaction.followup.send("✨ **Select a lootbox to generate an AI art card from:**", view=view, ephemeral=True)
            
        except Exception as e:
            print(f"Error in generate_ai_card: {e}")
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
    
    @discord.ui.button(label="🖼️ Collection Gallery", style=discord.ButtonStyle.secondary, custom_id="generate_collection")
    async def generate_collection(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate a collection of prize cards"""
        if not await self.check_bot_manager_permissions(interaction):
            return
        
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Get lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            # Create dropdown with pre-populated options
            view = await self.create_lootbox_selection_view(lootboxes, "collection")
            await interaction.followup.send("🖼️ **Select a lootbox to generate a collection gallery from:**", view=view, ephemeral=True)
            
        except Exception as e:
            print(f"Error in generate_collection: {e}")
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
    
    @discord.ui.button(label="⚡ Rarity Showcase", style=discord.ButtonStyle.success, custom_id="generate_rarity_showcase")
    async def generate_rarity_showcase(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate a showcase of all rarity levels"""
        if not await self.check_bot_manager_permissions(interaction):
            return
        
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Get lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            # Create dropdown with pre-populated options
            view = await self.create_lootbox_selection_view(lootboxes, "rarity")
            await interaction.followup.send("⚡ **Select a lootbox to generate a rarity showcase from:**", view=view, ephemeral=True)
            
        except Exception as e:
            print(f"Error in generate_rarity_showcase: {e}")
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
    
    @discord.ui.button(label="🎲 Random Prize Cards", style=discord.ButtonStyle.danger, custom_id="generate_random_cards")
    async def generate_random_cards(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate random prize cards"""
        if not await self.check_bot_manager_permissions(interaction):
            return
        
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Get lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            
            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            # Create dropdown with pre-populated options
            view = await self.create_lootbox_selection_view(lootboxes, "random")
            await interaction.followup.send("🎲 **Select a lootbox to generate random cards from:**", view=view, ephemeral=True)
            
        except Exception as e:
            print(f"Error in generate_random_cards: {e}")
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
    
    @discord.ui.button(label="🤖 Batch Generate AI Art", style=discord.ButtonStyle.secondary, custom_id="batch_generate_ai", row=1)
    async def batch_generate_ai(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate AI artwork for all prizes in all lootboxes"""
        if not await self.check_bot_manager_permissions(interaction):
            return
        
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Import here to avoid circular imports
            from utils.ai_art_batch_generator import get_batch_generator
            from utils.ai_art_generator import ai_art_generator
            
            # Check if AI art generation is available
            if not ai_art_generator.is_available():
                await interaction.followup.send("❌ AI art generation is not available! Please configure OpenAI or Gemini API keys.", ephemeral=True)
                return
            
            # Get batch generator
            batch_generator = get_batch_generator(self.lootbox_system)
            
            # Get total prizes count for progress tracking
            lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)
            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found! Create a lootbox first.", ephemeral=True)
                return
            
            total_prizes = 0
            for lootbox in lootboxes:
                prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
                if prizes:
                    total_prizes += len(prizes)
            
            if total_prizes == 0:
                await interaction.followup.send("❌ No prizes found in any lootbox!", ephemeral=True)
                return
            
            # Send initial progress message
            progress_message = await interaction.followup.send(
                f"🤖 **Starting AI artwork generation for {total_prizes} prizes...**\n"
                f"⏱️ This may take several minutes depending on the number of prizes.\n"
                f"📊 Progress: 0/{total_prizes} (0%)",
                ephemeral=True
            )
            
            # Progress callback function
            async def progress_callback(current: int, total: int, prize_name: str):
                progress_percent = (current / total) * 100
                await progress_message.edit(
                    content=f"🤖 **Generating AI artwork for all prizes...**\n"
                           f"🎨 Currently processing: {prize_name}\n"
                           f"📊 Progress: {current}/{total} ({progress_percent:.1f}%)"
                )
            
            # Start batch generation
            result = await batch_generator.generate_artwork_for_all_prizes(
                self.guild_id, 
                progress_callback=progress_callback
            )
            
            if result['success']:
                await progress_message.edit(
                    content=f"✅ **Batch AI artwork generation completed!**\n"
                           f"📊 Generated: {result['generated_count']}/{result['total_prizes']} ({result['success_rate']:.1f}%)\n"
                           f"❌ Failed: {result['failed_count']}\n"
                           f"💾 All generated artwork is now stored and will be used automatically in prize cards!"
                )
            else:
                await progress_message.edit(
                    content=f"❌ **Batch generation failed:** {result['message']}"
                )
            
        except Exception as e:
            print(f"Error in batch_generate_ai: {e}")
            await interaction.followup.send(f"❌ Error during batch generation: {str(e)}", ephemeral=True)
    
    async def create_lootbox_selection_view(self, lootboxes: List[Dict], mode: str) -> discord.ui.View:
        """Create a view with a populated dropdown"""
        view = discord.ui.View(timeout=300)
        
        # Create dropdown options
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
        
        # Create dropdown
        dropdown = LootboxSelectionDropdown(
            self.lootbox_system, 
            self.guild_id, 
            self.card_generator, 
            mode,
            options
        )
        
        view.add_item(dropdown)
        return view

class LootboxSelectionDropdown(discord.ui.Select):
    """Pre-populated dropdown for selecting lootboxes"""
    
    def __init__(self, lootbox_system: LootboxSystem, guild_id: int, card_generator: PrizeCardGenerator, mode: str, options: List[discord.SelectOption]):
        self.lootbox_system = lootbox_system
        self.guild_id = guild_id
        self.card_generator = card_generator
        self.mode = mode
        
        super().__init__(
            placeholder="Select a lootbox...",
            options=options[:25]  # Discord limit
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Handle lootbox selection"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Parse lootbox ID
            try:
                lootbox_id = int(self.values[0])
            except ValueError:
                await interaction.followup.send("❌ Invalid lootbox selected.", ephemeral=True)
                return
            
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
            elif self.mode == "ai_art":
                await self.generate_ai_art_card(interaction, lootbox, prizes)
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
        
        try:
            # Select random prize
            prize = random.choice(prizes)
            
            # Try to use stored AI artwork first
            from utils.ai_art_batch_generator import get_batch_generator
            batch_generator = get_batch_generator(self.lootbox_system)
            
            # Generate card with stored artwork if available
            card_bytes = await self.card_generator.create_card_with_stored_artwork(
                prize['id'],
                prize['name'],
                prize.get('description', ''),
                prize['rarity'],
                self._format_prize_value(prize),
                ai_batch_generator=batch_generator
            )
            
            # Check if AI artwork was used
            stored_artwork = await batch_generator.get_prize_artwork(prize['id'])
            artwork_indicator = "🎨 AI Generated" if stored_artwork else "🎴 Traditional"
            
            # Create embed
            embed = discord.Embed(
                title=f"🎴 Prize Card: {prize['name']}",
                description=f"**Lootbox:** {lootbox['name']}\n**Rarity:** {prize['rarity'].title()}\n**Artwork:** {artwork_indicator}",
                color=discord.Color.from_str(self.card_generator.rarity_colors[prize['rarity']]['primary'])
            )
            
            # Send card
            file = discord.File(card_bytes, filename=f"prize_card_{prize['name'].replace(' ', '_')}.png")
            embed.set_image(url=f"attachment://prize_card_{prize['name'].replace(' ', '_')}.png")
            
            await interaction.followup.send(embed=embed, file=file, ephemeral=True)
            
        except Exception as e:
            print(f"Error generating single card: {e}")
            await interaction.followup.send(f"❌ Error generating card: {str(e)}", ephemeral=True)
    
    def _format_prize_value(self, prize):
        """Format prize value for display"""
        if prize['prize_type'] == 'currency':
            return f"+{prize['amount']} {prize['currency_type']}"
        elif prize['prize_type'] == 'role':
            return f"Role: {prize['role_name']}"
        elif prize['prize_type'] == 'item':
            return f"Item: {prize['item_name']}"
        else:
            return prize.get('description', 'Special Prize')
    
    async def generate_ai_art_card(self, interaction: discord.Interaction, lootbox: Dict, prizes: List[Dict]):
        """Generate a prize card with AI-generated artwork"""
        import random
        from utils.ai_art_generator import ai_art_generator
        
        try:
            # Select random prize
            prize = random.choice(prizes)
            
            # Check if AI art is available
            if not ai_art_generator.is_available():
                await interaction.followup.send("❌ AI art generation is not available. Please configure OpenAI or Gemini API keys.", ephemeral=True)
                return
            
            # Show loading message
            await interaction.followup.send("✨ **Generating AI artwork...** This may take a moment.", ephemeral=True)
            
            # Generate AI-enhanced card
            card_image = await self.card_generator.create_ai_enhanced_card(prize, use_ai_art=True)
            
            # Save as bytes
            card_bytes = self.card_generator.save_card_as_bytes(card_image)
            
            # Create embed
            embed = discord.Embed(
                title=f"✨ AI Art Prize Card: {prize['name']}",
                description=f"**Lootbox:** {lootbox['name']}\n**Rarity:** {prize['rarity'].title()}\n**AI Services:** {', '.join(ai_art_generator.get_available_services())}",
                color=discord.Color.from_str(self.card_generator.rarity_colors[prize['rarity']]['primary'])
            )
            
            # Send card
            file = discord.File(card_bytes, filename=f"ai_art_card_{prize['name'].replace(' ', '_')}.png")
            embed.set_image(url=f"attachment://ai_art_card_{prize['name'].replace(' ', '_')}.png")
            
            await interaction.edit_original_response(content=None, embed=embed, attachments=[file])
            
        except Exception as e:
            print(f"Error generating AI art card: {e}")
            await interaction.followup.send(f"❌ Error generating AI art card: {str(e)}", ephemeral=True)
    
    async def generate_collection(self, interaction: discord.Interaction, lootbox: Dict, prizes: List[Dict]):
        """Generate a collection of prize cards"""
        try:
            # Limit to 9 cards for display
            display_prizes = prizes[:9]
            
            # Generate collection
            collection_image = self.card_generator.create_card_collection(display_prizes)
            
            # Save as bytes
            collection_bytes = self.card_generator.save_card_as_bytes(collection_image)
            
            # Create embed
            embed = discord.Embed(
                title=f"🖼️ Prize Card Collection: {lootbox['name']}",
                description=f"Showing {len(display_prizes)} of {len(prizes)} prizes",
                color=discord.Color.blue()
            )
            
            # Send collection
            file = discord.File(collection_bytes, filename=f"collection_{lootbox['name'].replace(' ', '_')}.png")
            embed.set_image(url=f"attachment://collection_{lootbox['name'].replace(' ', '_')}.png")
            
            await interaction.followup.send(embed=embed, file=file, ephemeral=True)
            
        except Exception as e:
            print(f"Error generating collection: {e}")
            await interaction.followup.send(f"❌ Error generating collection: {str(e)}", ephemeral=True)
    
    async def generate_rarity_showcase(self, interaction: discord.Interaction, lootbox: Dict, prizes: List[Dict]):
        """Generate a showcase of all rarity levels"""
        try:
            # Generate rarity showcase
            showcase_image = self.card_generator.create_rarity_showcase(prizes)
            
            if not showcase_image:
                await interaction.followup.send("❌ No prizes available for rarity showcase.", ephemeral=True)
                return
            
            # Save as bytes
            showcase_bytes = self.card_generator.save_card_as_bytes(showcase_image)
            
            # Create embed
            embed = discord.Embed(
                title=f"🌟 Rarity Showcase: {lootbox['name']}",
                description=f"All rarity levels with sample prizes",
                color=discord.Color.gold()
            )
            
            # Send showcase
            file = discord.File(showcase_bytes, filename=f"rarity_showcase_{lootbox['name'].replace(' ', '_')}.png")
            embed.set_image(url=f"attachment://rarity_showcase_{lootbox['name'].replace(' ', '_')}.png")
            
            await interaction.followup.send(embed=embed, file=file, ephemeral=True)
            
        except Exception as e:
            print(f"Error generating rarity showcase: {e}")
            await interaction.followup.send(f"❌ Error generating rarity showcase: {str(e)}", ephemeral=True)
    
    async def generate_random_cards(self, interaction: discord.Interaction, lootbox: Dict, prizes: List[Dict]):
        """Generate random selection of prize cards"""
        try:
            # Generate random selection
            random_image = self.card_generator.create_random_selection(prizes, count=6)
            
            if not random_image:
                await interaction.followup.send("❌ No prizes available for random selection.", ephemeral=True)
                return
            
            # Save as bytes
            random_bytes = self.card_generator.save_card_as_bytes(random_image)
            
            # Create embed
            embed = discord.Embed(
                title=f"🎲 Random Selection: {lootbox['name']}",
                description=f"Random selection of 6 prizes",
                color=discord.Color.purple()
            )
            
            # Send random selection
            file = discord.File(random_bytes, filename=f"random_selection_{lootbox['name'].replace(' ', '_')}.png")
            embed.set_image(url=f"attachment://random_selection_{lootbox['name'].replace(' ', '_')}.png")
            
            await interaction.followup.send(embed=embed, file=file, ephemeral=True)
            
        except Exception as e:
            print(f"Error generating random cards: {e}")
            await interaction.followup.send(f"❌ Error generating random cards: {str(e)}", ephemeral=True)
            showcase_image = self.card_generator.create_rarity_showcase(prizes)
            
            # Save as bytes
            showcase_bytes = self.card_generator.save_card_as_bytes(showcase_image)
            
            # Create embed
            embed = discord.Embed(
                title=f"⚡ Rarity Showcase: {lootbox['name']}",
                description=f"All rarity levels from {len(prizes)} prizes",
                color=discord.Color.gold()
            )
            
            # Send showcase
            file = discord.File(showcase_bytes, filename=f"rarity_showcase_{lootbox['name'].replace(' ', '_')}.png")
            embed.set_image(url=f"attachment://rarity_showcase_{lootbox['name'].replace(' ', '_')}.png")
            
            await interaction.followup.send(embed=embed, file=file, ephemeral=True)
            
        except Exception as e:
            print(f"Error generating rarity showcase: {e}")
            await interaction.followup.send(f"❌ Error generating rarity showcase: {str(e)}", ephemeral=True)
    
    async def generate_random_cards(self, interaction: discord.Interaction, lootbox: Dict, prizes: List[Dict]):
        """Generate random prize cards"""
        try:
            import random
            
            # Select 3 random prizes
            selected_prizes = random.sample(prizes, min(3, len(prizes)))
            
            # Generate random cards collection
            random_image = self.card_generator.create_random_card_display(selected_prizes)
            
            # Save as bytes
            random_bytes = self.card_generator.save_card_as_bytes(random_image)
            
            # Create embed
            embed = discord.Embed(
                title=f"🎲 Random Prize Cards: {lootbox['name']}",
                description=f"3 random prizes from {len(prizes)} total",
                color=discord.Color.purple()
            )
            
            # Send random cards
            file = discord.File(random_bytes, filename=f"random_cards_{lootbox['name'].replace(' ', '_')}.png")
            embed.set_image(url=f"attachment://random_cards_{lootbox['name'].replace(' ', '_')}.png")
            
            await interaction.followup.send(embed=embed, file=file, ephemeral=True)
            
        except Exception as e:
            print(f"Error generating random cards: {e}")
            await interaction.followup.send(f"❌ Error generating random cards: {str(e)}", ephemeral=True)