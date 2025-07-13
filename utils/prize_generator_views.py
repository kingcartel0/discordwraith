import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import random
import io
from typing import Dict, List, Optional
from .prize_generator import PrizeGenerator

class PrizeGeneratorView(discord.ui.View):
    """Main prize generator interface"""
    
    def __init__(self, prize_generator: PrizeGenerator, lootbox_id: int, user_id: int):
        super().__init__(timeout=300)
        self.prize_generator = prize_generator
        self.lootbox_id = lootbox_id
        self.user_id = user_id
    
    async def check_bot_manager_permissions(self, interaction: discord.Interaction) -> bool:
        """Check if user has bot manager permissions"""
        # Check if user is server admin
        if interaction.user.guild_permissions.administrator:
            return True
            
        # Check for bot manager role
        bot_manager_role = discord.utils.get(interaction.guild.roles, name="Bot Manager")
        if bot_manager_role and bot_manager_role in interaction.user.roles:
            return True
            
        # Check if user is in the bot manager list (hardcoded bot managers)
        if hasattr(self.prize_generator, 'bot') and hasattr(self.prize_generator.bot, 'config'):
            bot_managers = getattr(self.prize_generator.bot.config, 'bot_managers', [])
            if interaction.user.id in bot_managers:
                return True
        
        # Check if user ID is the hardcoded bot manager
        if interaction.user.id == 1361945247331913850:  # Your Discord ID
            return True
            
        await interaction.response.send_message("Only bot managers can generate prizes. You need Administrator permission or the Bot Manager role.", ephemeral=True)
        return False
        
    @discord.ui.button(label="🎮 Generate from Games", style=discord.ButtonStyle.primary, custom_id="generate_game_prizes")
    async def generate_game_prizes(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate prizes from popular games"""
        if not await self.check_bot_manager_permissions(interaction):
            return
            
        view = GameSelectionView(self.prize_generator, self.lootbox_id, self.user_id)
        await interaction.response.send_message("🎮 **Select a game to generate prizes from:**", view=view, ephemeral=True)
    
    @discord.ui.button(label="🎨 Custom Prize Creator", style=discord.ButtonStyle.secondary, custom_id="create_custom_prize")
    async def create_custom_prize(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Create a custom prize with manual input"""
        if not await self.check_bot_manager_permissions(interaction):
            return
            
        modal = CustomPrizeModal(self.prize_generator, self.lootbox_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🎲 Random Prize Generator", style=discord.ButtonStyle.success, custom_id="random_prizes")
    async def random_prizes(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate random prizes from all games"""
        if not await self.check_bot_manager_permissions(interaction):
            return
            
        view = RandomPrizeView(self.prize_generator, self.lootbox_id, self.user_id)
        await interaction.response.send_message("🎲 **Random Prize Generator**", view=view, ephemeral=True)
    
    @discord.ui.button(label="📊 Prize Templates", style=discord.ButtonStyle.secondary, custom_id="view_templates")
    async def view_templates(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View available prize templates"""
        if not await self.check_bot_manager_permissions(interaction):
            return
            
        embed = discord.Embed(
            title="🎮 Available Prize Templates",
            description="Choose from these popular games:",
            color=discord.Color.blue()
        )
        
        games = self.prize_generator.get_all_games()
        for game in games:
            types = self.prize_generator.get_prize_types_for_game(game)
            embed.add_field(
                name=f"🎯 {game.title()}",
                value=f"**Types:** {', '.join(types[:5])}{'...' if len(types) > 5 else ''}",
                inline=True
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

class GameSelectionView(discord.ui.View):
    """Game selection interface"""
    
    def __init__(self, prize_generator: PrizeGenerator, lootbox_id: int, user_id: int):
        super().__init__(timeout=300)
        self.prize_generator = prize_generator
        self.lootbox_id = lootbox_id
        self.user_id = user_id
        
        # Add game selection dropdown
        self.add_item(GameSelectDropdown(prize_generator, lootbox_id, user_id))
    
    async def check_bot_manager_permissions(self, interaction: discord.Interaction) -> bool:
        """Check if user has bot manager permissions"""
        # Check if user is server admin
        if interaction.user.guild_permissions.administrator:
            return True
            
        # Check for bot manager role
        bot_manager_role = discord.utils.get(interaction.guild.roles, name="Bot Manager")
        if bot_manager_role and bot_manager_role in interaction.user.roles:
            return True
            
        # Check if user is in the bot manager list (hardcoded bot managers)
        if hasattr(self.prize_generator, 'bot') and hasattr(self.prize_generator.bot, 'config'):
            bot_managers = getattr(self.prize_generator.bot.config, 'bot_managers', [])
            if interaction.user.id in bot_managers:
                return True
        
        # Check if user ID is the hardcoded bot manager
        if interaction.user.id == 1361945247331913850:  # Your Discord ID
            return True
            
        await interaction.response.send_message("Only bot managers can generate prizes. You need Administrator permission or the Bot Manager role.", ephemeral=True)
        return False

class GameSelectDropdown(discord.ui.Select):
    """Dropdown for selecting games"""
    
    def __init__(self, prize_generator: PrizeGenerator, lootbox_id: int, user_id: int):
        self.prize_generator = prize_generator
        self.lootbox_id = lootbox_id
        self.user_id = user_id
        
        # Create options for each game
        options = []
        game_emojis = {
            'overwatch': '🎯',
            'csgo': '🔫',
            'apex': '🏆',
            'valorant': '⚡',
            'fortnite': '🏗️'
        }
        
        for game in self.prize_generator.get_all_games():
            emoji = game_emojis.get(game, '🎮')
            options.append(discord.SelectOption(
                label=game.title(),
                value=game,
                emoji=emoji,
                description=f"Generate prizes from {game.title()}"
            ))
        
        super().__init__(placeholder="Choose a game...", options=options)
    
    async def callback(self, interaction: discord.Interaction):
        # Check bot manager permissions
        if not await self.view.check_bot_manager_permissions(interaction):
            return
            
        selected_game = self.values[0]
        view = RaritySelectionView(self.prize_generator, self.lootbox_id, self.user_id, selected_game)
        
        embed = discord.Embed(
            title=f"🎮 {selected_game.title()} Prize Generator",
            description="Select the rarity of prizes to generate:",
            color=discord.Color.green()
        )
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

class RaritySelectionView(discord.ui.View):
    """Rarity selection interface"""
    
    def __init__(self, prize_generator: PrizeGenerator, lootbox_id: int, user_id: int, game: str):
        super().__init__(timeout=300)
        self.prize_generator = prize_generator
        self.lootbox_id = lootbox_id
        self.user_id = user_id
        self.game = game
        
    async def check_bot_manager_permissions(self, interaction: discord.Interaction) -> bool:
        """Check if user has bot manager permissions"""
        # Check if user is server admin
        if interaction.user.guild_permissions.administrator:
            return True
            
        # Check for bot manager role
        bot_manager_role = discord.utils.get(interaction.guild.roles, name="Bot Manager")
        if bot_manager_role and bot_manager_role in interaction.user.roles:
            return True
            
        # Check if user is in the bot manager list (hardcoded bot managers)
        if hasattr(self.prize_generator, 'bot') and hasattr(self.prize_generator.bot, 'config'):
            bot_managers = getattr(self.prize_generator.bot.config, 'bot_managers', [])
            if interaction.user.id in bot_managers:
                return True
        
        # Check if user ID is the hardcoded bot manager
        if interaction.user.id == 1361945247331913850:  # Your Discord ID
            return True
            
        await interaction.response.send_message("Only bot managers can generate prizes. You need Administrator permission or the Bot Manager role.", ephemeral=True)
        return False
        
        # Add rarity buttons
        rarities = ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']
        rarity_emojis = {
            'common': '⚪',
            'uncommon': '🟢',
            'rare': '🔵',
            'epic': '🟣',
            'legendary': '🟠',
            'mythic': '🔴'
        }
        
        for rarity in rarities:
            emoji = rarity_emojis.get(rarity, '⚫')
            button = discord.ui.Button(
                label=f"{emoji} {rarity.title()}",
                style=discord.ButtonStyle.secondary,
                custom_id=f"rarity_{rarity}"
            )
            button.callback = self.create_rarity_callback(rarity)
            self.add_item(button)
    
    def create_rarity_callback(self, rarity: str):
        async def callback(interaction: discord.Interaction):
            if not await self.check_bot_manager_permissions(interaction):
                return
            
            await interaction.response.defer(ephemeral=True)
            
            # Generate prizes for this rarity
            prizes = self.prize_generator.prize_templates[self.game][rarity]
            
            embed = discord.Embed(
                title=f"🎮 {self.game.title()} - {rarity.title()} Prizes",
                description=f"Select prizes to add to your lootbox:",
                color=discord.Color.from_str(self.prize_generator.rarity_colors[rarity]['primary'])
            )
            
            view = PrizeSelectionView(self.prize_generator, self.lootbox_id, self.user_id, 
                                    self.game, rarity, prizes)
            
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            
        return callback

class PrizeSelectionView(discord.ui.View):
    """Prize selection interface"""
    
    def __init__(self, prize_generator: PrizeGenerator, lootbox_id: int, user_id: int, 
                 game: str, rarity: str, prizes: List[dict]):
        super().__init__(timeout=300)
        self.prize_generator = prize_generator
        self.lootbox_id = lootbox_id
        self.user_id = user_id
        self.game = game
        self.rarity = rarity
        self.prizes = prizes
        
        # Add prize selection dropdown
        self.add_item(PrizeSelectDropdown(prize_generator, lootbox_id, user_id, game, rarity, prizes))
    
    async def check_bot_manager_permissions(self, interaction: discord.Interaction) -> bool:
        """Check if user has bot manager permissions"""
        # Check if user is server admin
        if interaction.user.guild_permissions.administrator:
            return True
            
        # Check for bot manager role
        bot_manager_role = discord.utils.get(interaction.guild.roles, name="Bot Manager")
        if bot_manager_role and bot_manager_role in interaction.user.roles:
            return True
            
        # Check if user is in the bot manager list (hardcoded bot managers)
        if hasattr(self.prize_generator, 'bot') and hasattr(self.prize_generator.bot, 'config'):
            bot_managers = getattr(self.prize_generator.bot.config, 'bot_managers', [])
            if interaction.user.id in bot_managers:
                return True
        
        # Check if user ID is the hardcoded bot manager
        if interaction.user.id == 1361945247331913850:  # Your Discord ID
            return True
            
        await interaction.response.send_message("Only bot managers can generate prizes. You need Administrator permission or the Bot Manager role.", ephemeral=True)
        return False
    
    @discord.ui.button(label="🎲 Add Random Prize", style=discord.ButtonStyle.success, custom_id="add_random")
    async def add_random_prize(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Add a random prize from this rarity"""
        if not await self.check_bot_manager_permissions(interaction):
            return
            
        await interaction.response.defer(ephemeral=True)
        
        # Select random prize
        prize = random.choice(self.prizes)
        
        # Add to lootbox
        await self.add_prize_to_lootbox(interaction, prize)
    
    @discord.ui.button(label="📦 Add All Prizes", style=discord.ButtonStyle.primary, custom_id="add_all")
    async def add_all_prizes(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Add all prizes from this rarity"""
        if not await self.check_bot_manager_permissions(interaction):
            return
            
        await interaction.response.defer(ephemeral=True)
        
        added_count = 0
        for prize in self.prizes:
            try:
                await self.add_prize_to_lootbox(interaction, prize, show_individual=False)
                added_count += 1
            except Exception as e:
                print(f"Error adding prize {prize['name']}: {e}")
        
        embed = discord.Embed(
            title="✅ Bulk Add Complete",
            description=f"Successfully added {added_count} {self.rarity} prizes from {self.game.title()}!",
            color=discord.Color.green()
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    async def add_prize_to_lootbox(self, interaction: discord.Interaction, prize: dict, show_individual: bool = True):
        """Add a single prize to the lootbox"""
        try:
            # Create prize value dictionary
            prize_value = {
                'type': prize['type'],
                'game': self.game,
                'details': prize.get('details', {})
            }
            
            # Add the prize to the lootbox
            from .lootbox_system import LootboxSystem
            lootbox_system = LootboxSystem(self.prize_generator.bot)
            
            prize_id = await lootbox_system.add_prize(
                lootbox_id=self.lootbox_id,
                name=prize['name'],
                description=prize['description'],
                rarity=self.rarity,
                prize_type=prize['type'],
                prize_value=prize_value,
                custom_image_url=None,
                weight=1.0
            )
            
            if show_individual:
                # Generate preview image
                image_data = await self.prize_generator.generate_prize_image(
                    prize['name'], prize['type'], prize['description'], self.rarity
                )
                
                embed = discord.Embed(
                    title="✅ Prize Added Successfully!",
                    description=f"**{prize['name']}** has been added to your lootbox!",
                    color=discord.Color.from_str(self.prize_generator.rarity_colors[self.rarity]['primary'])
                )
                
                embed.add_field(name="Type", value=prize['type'].replace('_', ' ').title(), inline=True)
                embed.add_field(name="Rarity", value=self.rarity.title(), inline=True)
                embed.add_field(name="Game", value=self.game.title(), inline=True)
                
                # Attach image if generated
                if image_data:
                    file = discord.File(io.BytesIO(image_data), filename=f"prize_{prize_id}.png")
                    embed.set_image(url=f"attachment://prize_{prize_id}.png")
                    await interaction.followup.send(embed=embed, file=file, ephemeral=True)
                else:
                    await interaction.followup.send(embed=embed, ephemeral=True)
                    
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error Adding Prize",
                description=f"Failed to add prize: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class PrizeSelectDropdown(discord.ui.Select):
    """Dropdown for selecting specific prizes"""
    
    def __init__(self, prize_generator: PrizeGenerator, lootbox_id: int, user_id: int, 
                 game: str, rarity: str, prizes: List[dict]):
        self.prize_generator = prize_generator
        self.lootbox_id = lootbox_id
        self.user_id = user_id
        self.game = game
        self.rarity = rarity
        self.prizes = prizes
        
        # Create options for each prize
        options = []
        for i, prize in enumerate(prizes[:25]):  # Discord limit
            options.append(discord.SelectOption(
                label=prize['name'][:100],  # Discord limit
                value=str(i),
                description=prize['description'][:100]  # Discord limit
            ))
        
        super().__init__(placeholder="Select a specific prize...", options=options)
    
    async def callback(self, interaction: discord.Interaction):
        # Get the parent view to check permissions
        parent_view = PrizeSelectionView(self.prize_generator, self.lootbox_id, self.user_id, 
                                        self.game, self.rarity, self.prizes)
        if not await parent_view.check_bot_manager_permissions(interaction):
            return
            
        await interaction.response.defer(ephemeral=True)
        
        # Get selected prize
        prize_index = int(self.values[0])
        prize = self.prizes[prize_index]
        
        # Add to lootbox
        await parent_view.add_prize_to_lootbox(interaction, prize)

class CustomPrizeModal(discord.ui.Modal):
    """Modal for creating custom prizes"""
    
    def __init__(self, prize_generator: PrizeGenerator, lootbox_id: int):
        super().__init__(title="🎨 Create Custom Prize")
        self.prize_generator = prize_generator
        self.lootbox_id = lootbox_id
        
        # Prize name input
        self.prize_name = discord.ui.TextInput(
            label="Prize Name",
            placeholder="Enter the prize name...",
            max_length=100,
            required=True
        )
        self.add_item(self.prize_name)
        
        # Description input
        self.description = discord.ui.TextInput(
            label="Description",
            placeholder="Describe the prize...",
            style=discord.TextStyle.paragraph,
            max_length=500,
            required=True
        )
        self.add_item(self.description)
        
        # Prize type input
        self.prize_type = discord.ui.TextInput(
            label="Prize Type",
            placeholder="e.g., skin, weapon, emote, etc.",
            max_length=50,
            required=True
        )
        self.add_item(self.prize_type)
        
        # Rarity input
        self.rarity = discord.ui.TextInput(
            label="Rarity",
            placeholder="common, uncommon, rare, epic, legendary, mythic",
            max_length=20,
            required=True
        )
        self.add_item(self.rarity)
        
        # Background image URL input
        self.background_url = discord.ui.TextInput(
            label="Background Image URL (Optional)",
            placeholder="https://example.com/image.png",
            max_length=500,
            required=False
        )
        self.add_item(self.background_url)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Validate rarity
        rarity = self.rarity.value.lower()
        if rarity not in ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']:
            await interaction.followup.send(
                "❌ Invalid rarity! Please use: common, uncommon, rare, epic, legendary, or mythic",
                ephemeral=True
            )
            return
        
        try:
            # Create prize value dictionary
            prize_value = {
                'type': self.prize_type.value,
                'custom': True,
                'background_url': self.background_url.value if self.background_url.value else None
            }
            
            # Add the prize to the lootbox
            from .lootbox_system import LootboxSystem
            lootbox_system = LootboxSystem(self.prize_generator.bot)
            
            prize_id = await lootbox_system.add_prize(
                lootbox_id=self.lootbox_id,
                name=self.prize_name.value,
                description=self.description.value,
                rarity=rarity,
                prize_type=self.prize_type.value,
                prize_value=prize_value,
                custom_image_url=self.background_url.value if self.background_url.value else None,
                weight=1.0
            )
            
            # Generate preview image
            image_data = await self.prize_generator.generate_prize_image(
                self.prize_name.value, self.prize_type.value, self.description.value, 
                rarity, self.background_url.value if self.background_url.value else None
            )
            
            embed = discord.Embed(
                title="✅ Custom Prize Created!",
                description=f"**{self.prize_name.value}** has been added to your lootbox!",
                color=discord.Color.from_str(self.prize_generator.rarity_colors[rarity]['primary'])
            )
            
            embed.add_field(name="Type", value=self.prize_type.value.replace('_', ' ').title(), inline=True)
            embed.add_field(name="Rarity", value=rarity.title(), inline=True)
            embed.add_field(name="Custom", value="Yes", inline=True)
            
            # Attach image if generated
            if image_data:
                file = discord.File(io.BytesIO(image_data), filename=f"custom_prize_{prize_id}.png")
                embed.set_image(url=f"attachment://custom_prize_{prize_id}.png")
                await interaction.followup.send(embed=embed, file=file, ephemeral=True)
            else:
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error Creating Prize",
                description=f"Failed to create custom prize: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class RandomPrizeView(discord.ui.View):
    """Random prize generation interface"""
    
    def __init__(self, prize_generator: PrizeGenerator, lootbox_id: int, user_id: int):
        super().__init__(timeout=300)
        self.prize_generator = prize_generator
        self.lootbox_id = lootbox_id
        self.user_id = user_id
    
    async def check_bot_manager_permissions(self, interaction: discord.Interaction) -> bool:
        """Check if user has bot manager permissions"""
        # Check if user is server admin
        if interaction.user.guild_permissions.administrator:
            return True
            
        # Check for bot manager role
        bot_manager_role = discord.utils.get(interaction.guild.roles, name="Bot Manager")
        if bot_manager_role and bot_manager_role in interaction.user.roles:
            return True
            
        # Check if user is in the bot manager list (hardcoded bot managers)
        if hasattr(self.prize_generator, 'bot') and hasattr(self.prize_generator.bot, 'config'):
            bot_managers = getattr(self.prize_generator.bot.config, 'bot_managers', [])
            if interaction.user.id in bot_managers:
                return True
        
        # Check if user ID is the hardcoded bot manager
        if interaction.user.id == 1361945247331913850:  # Your Discord ID
            return True
            
        await interaction.response.send_message("Only bot managers can generate prizes. You need Administrator permission or the Bot Manager role.", ephemeral=True)
        return False
    
    @discord.ui.button(label="🎲 Generate 1 Random Prize", style=discord.ButtonStyle.primary, custom_id="gen_1")
    async def generate_one(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate 1 random prize"""
        if not await self.check_bot_manager_permissions(interaction):
            return
            
        await self.generate_random_prizes(interaction, 1)
    
    @discord.ui.button(label="🎲 Generate 5 Random Prizes", style=discord.ButtonStyle.success, custom_id="gen_5")
    async def generate_five(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate 5 random prizes"""
        if not await self.check_bot_manager_permissions(interaction):
            return
            
        await self.generate_random_prizes(interaction, 5)
    
    @discord.ui.button(label="🎲 Generate 10 Random Prizes", style=discord.ButtonStyle.secondary, custom_id="gen_10")
    async def generate_ten(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate 10 random prizes"""
        if not await self.check_bot_manager_permissions(interaction):
            return
            
        await self.generate_random_prizes(interaction, 10)
    
    async def generate_random_prizes(self, interaction: discord.Interaction, count: int):
        """Generate specified number of random prizes"""
        await interaction.response.defer(ephemeral=True)
        
        rarities = ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']
        games = self.prize_generator.get_all_games()
        
        # Weight rarities for realistic distribution
        rarity_weights = {
            'common': 60,
            'uncommon': 25,
            'rare': 10,
            'epic': 4,
            'legendary': 0.9,
            'mythic': 0.1
        }
        
        added_count = 0
        
        for _ in range(count):
            try:
                # Select random rarity based on weights
                rarity = random.choices(rarities, weights=[rarity_weights[r] for r in rarities])[0]
                
                # Select random game
                game = random.choice(games)
                
                # Get random prize
                prize = self.prize_generator.get_random_prize(game, rarity)
                
                if prize:
                    # Create prize value dictionary
                    prize_value = {
                        'type': prize['type'],
                        'game': game,
                        'details': prize.get('details', {})
                    }
                    
                    # Add the prize to the lootbox
                    from .lootbox_system import LootboxSystem
                    lootbox_system = LootboxSystem(self.prize_generator.bot)
                    
                    await lootbox_system.add_prize(
                        lootbox_id=self.lootbox_id,
                        name=prize['name'],
                        description=prize['description'],
                        rarity=rarity,
                        prize_type=prize['type'],
                        prize_value=prize_value,
                        custom_image_url=None,
                        weight=1.0
                    )
                    
                    added_count += 1
                    
            except Exception as e:
                print(f"Error generating random prize: {e}")
        
        embed = discord.Embed(
            title="🎲 Random Prize Generation Complete!",
            description=f"Successfully generated and added {added_count} random prizes to your lootbox!",
            color=discord.Color.green()
        )
        
        embed.add_field(name="Games Used", value=", ".join(games), inline=False)
        embed.add_field(name="Rarities", value="Distributed based on realistic lootbox odds", inline=False)
        
        await interaction.followup.send(embed=embed, ephemeral=True)