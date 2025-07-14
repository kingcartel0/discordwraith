import discord
import sqlite3
import json
import asyncio
from typing import List, Optional, Dict, Any
from utils.lootbox_system import LootboxSystem

class PrizeManagementView(discord.ui.View):
    """Advanced prize management interface with editing, deletion, and bulk operations"""
    
    def __init__(self, lootbox_system: LootboxSystem, guild_id: int, lootbox_id: int):
        super().__init__(timeout=None)
        self.lootbox_system = lootbox_system
        self.guild_id = guild_id
        self.lootbox_id = lootbox_id
        self.custom_id = f"prize_management_{lootbox_id}"
        
    @discord.ui.button(label="➕ Add Prize", style=discord.ButtonStyle.success, custom_id="add_prize")
    async def add_prize(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Add a new prize to the lootbox"""
        if not await self.check_permissions(interaction):
            return
            
        modal = AddPrizeModal(self.lootbox_system, self.lootbox_id)
        await interaction.response.send_modal(modal)
        
    @discord.ui.button(label="📝 Edit Prize", style=discord.ButtonStyle.primary, custom_id="edit_prize")
    async def edit_prize(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Edit an existing prize"""
        if not await self.check_permissions(interaction):
            return
            
        prizes = await self.lootbox_system.get_lootbox_prizes(self.lootbox_id)
        if not prizes:
            await interaction.response.send_message("No prizes found in this lootbox.", ephemeral=True)
            return
            
        select_view = PrizeSelectionView(self.lootbox_system, self.lootbox_id, "edit")
        await interaction.response.send_message("Select a prize to edit:", view=select_view, ephemeral=True)
        
    @discord.ui.button(label="🗑️ Delete Prize", style=discord.ButtonStyle.danger, custom_id="delete_prize")
    async def delete_prize(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Delete a prize from the lootbox"""
        if not await self.check_permissions(interaction):
            return
            
        prizes = await self.lootbox_system.get_lootbox_prizes(self.lootbox_id)
        if not prizes:
            await interaction.response.send_message("No prizes found in this lootbox.", ephemeral=True)
            return
            
        select_view = PrizeSelectionView(self.lootbox_system, self.lootbox_id, "delete")
        await interaction.response.send_message("Select a prize to delete:", view=select_view, ephemeral=True)
        
    @discord.ui.button(label="📊 View All Prizes", style=discord.ButtonStyle.secondary, custom_id="view_prizes")
    async def view_prizes(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View all prizes in the lootbox"""
        prizes = await self.lootbox_system.get_lootbox_prizes(self.lootbox_id)
        if not prizes:
            await interaction.response.send_message("No prizes found in this lootbox.", ephemeral=True)
            return
            
        embed = await self.create_prize_list_embed(prizes)
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    @discord.ui.button(label="⚙️ Bulk Operations", style=discord.ButtonStyle.secondary, custom_id="bulk_operations")
    async def bulk_operations(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Perform bulk operations on prizes"""
        if not await self.check_permissions(interaction):
            return
            
        bulk_view = BulkOperationsView(self.lootbox_system, self.lootbox_id)
        await interaction.response.send_message("Select a bulk operation:", view=bulk_view, ephemeral=True)
    
    @discord.ui.button(label="🎮 Prize Generator", style=discord.ButtonStyle.primary, custom_id="prize_generator")
    async def prize_generator(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Open the prize generator interface"""
        if not await self.check_permissions(interaction):
            return
            
        from .prize_generator import PrizeGenerator
        from .prize_generator_views import PrizeGeneratorView
        
        prize_generator = PrizeGenerator(self.lootbox_system.bot)
        view = PrizeGeneratorView(prize_generator, self.lootbox_id, interaction.user.id)
        
        embed = discord.Embed(
            title="🎮 Prize Generator",
            description="Generate awesome prizes inspired by popular games like Overwatch, CS:GO, Apex Legends, Valorant, and Fortnite!",
            color=discord.Color.purple()
        )
        
        embed.add_field(
            name="🎯 Game Templates",
            value="Choose from 5 popular games with authentic prize types",
            inline=True
        )
        
        embed.add_field(
            name="🎨 Custom Creator",
            value="Create your own unique prizes with custom images",
            inline=True
        )
        
        embed.add_field(
            name="🎲 Random Generator",
            value="Generate random prizes with realistic rarity distribution",
            inline=True
        )
        
        embed.set_footer(text="Select an option below to start generating prizes!")
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        
    async def check_permissions(self, interaction: discord.Interaction) -> bool:
        """Check if user has permission to manage prizes"""
        # Check if user is server admin
        if interaction.user.guild_permissions.administrator:
            return True
            
        # Check for bot manager role
        bot_manager_role = discord.utils.get(interaction.guild.roles, name="Bot Manager")
        if bot_manager_role and bot_manager_role in interaction.user.roles:
            return True
            
        # Check if user is in the bot manager list (hardcoded bot managers)
        if hasattr(self.lootbox_system, 'bot') and hasattr(self.lootbox_system.bot, 'config'):
            bot_managers = getattr(self.lootbox_system.bot.config, 'bot_managers', [])
            if interaction.user.id in bot_managers:
                return True
        
        # Check if user ID is the hardcoded bot manager
        if interaction.user.id == 1361945247331913850:  # Your Discord ID
            return True
            
        await interaction.response.send_message("You don't have permission to manage prizes. You need Administrator permission or the Bot Manager role.", ephemeral=True)
        return False
        
    async def create_prize_list_embed(self, prizes: List[dict]) -> discord.Embed:
        """Create an embed showing all prizes"""
        embed = discord.Embed(
            title="🎁 Lootbox Prize List",
            description="All configured prizes in this lootbox",
            color=discord.Color.gold()
        )
        
        # Group prizes by rarity
        rarity_groups = {}
        for prize in prizes:
            rarity = prize['rarity']
            if rarity not in rarity_groups:
                rarity_groups[rarity] = []
            rarity_groups[rarity].append(prize)
            
        # Display prizes by rarity
        rarity_order = ['mythic', 'legendary', 'epic', 'rare', 'uncommon', 'common']
        rarity_emojis = {
            'mythic': '🔴',
            'legendary': '🟠',
            'epic': '🟣',
            'rare': '🔵',
            'uncommon': '🟢',
            'common': '⚪'
        }
        
        for rarity in rarity_order:
            if rarity in rarity_groups:
                prizes_in_rarity = rarity_groups[rarity]
                emoji = rarity_emojis[rarity]
                
                prize_list = []
                for prize in prizes_in_rarity:
                    prize_value = prize['prize_value']
                    if prize['prize_type'] == 'currency':
                        value_str = f"{prize_value['amount']} {prize_value['currency']}"
                    elif prize['prize_type'] == 'role':
                        value_str = f"Role: <@&{prize_value['role_id']}>"
                    else:
                        value_str = prize['description']
                        
                    prize_list.append(f"• **{prize['name']}** - {value_str}")
                    
                embed.add_field(
                    name=f"{emoji} {rarity.title()} ({len(prizes_in_rarity)})",
                    value="\n".join(prize_list)[:1024],
                    inline=False
                )
                
        embed.set_footer(text=f"Total prizes: {len(prizes)}")
        return embed

class AddPrizeModal(discord.ui.Modal):
    """Modal for adding new prizes to lootbox"""
    
    def __init__(self, lootbox_system: LootboxSystem, lootbox_id: int):
        super().__init__(title="Add New Prize")
        self.lootbox_system = lootbox_system
        self.lootbox_id = lootbox_id
        
        # Prize basic info
        self.prize_name = discord.ui.TextInput(
            label="Prize Name",
            placeholder="e.g., Large Coin Bonus",
            max_length=100,
            required=True
        )
        
        self.prize_description = discord.ui.TextInput(
            label="Description",
            placeholder="e.g., Bonus fake currency for gambling",
            max_length=500,
            required=True
        )
        
        self.prize_rarity = discord.ui.TextInput(
            label="Rarity",
            placeholder="common, uncommon, rare, epic, legendary, mythic",
            max_length=20,
            required=True
        )
        
        self.prize_type = discord.ui.TextInput(
            label="Prize Type",
            placeholder="currency, role, item, nothing",
            max_length=20,
            required=True
        )
        
        self.prize_value = discord.ui.TextInput(
            label="Prize Value (JSON)",
            placeholder='{"currency": "primary_currency", "amount": 0.001} or {"role_id": 123456789}',
            style=discord.TextStyle.paragraph,
            max_length=1000,
            required=True
        )
        
        self.add_item(self.prize_name)
        self.add_item(self.prize_description)
        self.add_item(self.prize_rarity)
        self.add_item(self.prize_type)
        self.add_item(self.prize_value)
        
    async def on_submit(self, interaction: discord.Interaction):
        """Handle prize addition"""
        try:
            # Validate rarity
            valid_rarities = ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']
            if self.prize_rarity.value.lower() not in valid_rarities:
                await interaction.response.send_message(
                    f"Invalid rarity. Must be one of: {', '.join(valid_rarities)}", 
                    ephemeral=True
                )
                return
                
            # Validate prize type
            valid_types = ['currency', 'role', 'item', 'nothing']
            if self.prize_type.value.lower() not in valid_types:
                await interaction.response.send_message(
                    f"Invalid prize type. Must be one of: {', '.join(valid_types)}", 
                    ephemeral=True
                )
                return
                
            # Parse prize value JSON
            try:
                prize_value = json.loads(self.prize_value.value)
            except json.JSONDecodeError:
                await interaction.response.send_message(
                    "Invalid prize value JSON. Please check your formatting.", 
                    ephemeral=True
                )
                return
                
            # Add prize to database
            prize_id = await self.lootbox_system.add_prize(
                self.lootbox_id,
                self.prize_name.value,
                self.prize_description.value,
                self.prize_rarity.value.lower(),
                self.prize_type.value.lower(),
                prize_value
            )
            
            # Success embed
            embed = discord.Embed(
                title="✅ Prize Added Successfully",
                description=f"Prize '{self.prize_name.value}' has been added to the lootbox.",
                color=discord.Color.green()
            )
            
            embed.add_field(name="Name", value=self.prize_name.value, inline=True)
            embed.add_field(name="Rarity", value=self.prize_rarity.value.title(), inline=True)
            embed.add_field(name="Type", value=self.prize_type.value.title(), inline=True)
            embed.add_field(name="Description", value=self.prize_description.value, inline=False)
            embed.add_field(name="Value", value=f"```json\n{json.dumps(prize_value, indent=2)}```", inline=False)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message(
                f"Error adding prize: {str(e)}", 
                ephemeral=True
            )

class PrizeSelectionView(discord.ui.View):
    """View for selecting prizes for editing or deletion"""
    
    def __init__(self, lootbox_system: LootboxSystem, lootbox_id: int, action: str):
        super().__init__(timeout=300)
        self.lootbox_system = lootbox_system
        self.lootbox_id = lootbox_id
        self.action = action  # "edit" or "delete"
        
        # Add select dropdown
        self.prize_select = discord.ui.Select(
            placeholder="Select a prize...",
            min_values=1,
            max_values=1,
            custom_id=f"prize_select_{action}"
        )
        self.prize_select.callback = self.prize_select_callback
        self.add_item(self.prize_select)
        
        # Load prizes and populate select options
        self.populate_prize_options()
        
    def populate_prize_options(self):
        """Populate the select options with available prizes"""
        conn = sqlite3.connect(self.lootbox_system.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, rarity FROM lootbox_prizes 
            WHERE lootbox_id = ? AND enabled = 1
            ORDER BY rarity, name
        ''', (self.lootbox_id,))
        
        prizes = cursor.fetchall()
        conn.close()
        
        # Create select options
        options = []
        if prizes:
            for prize_id, name, rarity in prizes:
                rarity_emojis = {
                    'common': '⚪',
                    'uncommon': '🟢',
                    'rare': '🔵',
                    'epic': '🟣',
                    'legendary': '🟠',
                    'mythic': '🔴'
                }
                emoji = rarity_emojis.get(rarity, '⚪')
                options.append(discord.SelectOption(
                    label=f"{name} ({rarity})",
                    value=str(prize_id),
                    emoji=emoji,
                    description=f"{self.action.title()} this {rarity} prize"
                ))
        else:
            options.append(discord.SelectOption(
                label="No prizes available",
                value="none",
                description="Add some prizes first"
            ))
        
        # Update the select component
        if hasattr(self, 'prize_select'):
            self.prize_select.options = options[:25]  # Discord limit
        
    async def on_timeout(self):
        """Handle timeout"""
        for item in self.children:
            item.disabled = True
            
    @discord.ui.select(
        placeholder="Select a prize...",
        options=[discord.SelectOption(label="Loading...", value="loading")],
        custom_id="prize_select"
    )
    async def prize_select_callback(self, interaction: discord.Interaction, select: discord.ui.Select):
        """Handle prize selection"""
        if select.values[0] == "loading":
            await interaction.response.send_message("Please wait while prizes are loading...", ephemeral=True)
            return
            
        if select.values[0] == "none":
            await interaction.response.send_message("No prizes available to select!", ephemeral=True)
            return
            
        prize_id = int(select.values[0])
        
        if self.action == "edit":
            modal = EditPrizeModal(self.lootbox_system, prize_id)
            await interaction.response.send_modal(modal)
        elif self.action == "delete":
            await self.confirm_deletion(interaction, prize_id)
            
    async def confirm_deletion(self, interaction: discord.Interaction, prize_id: int):
        """Confirm prize deletion"""
        # Get prize details
        prize = await self.get_prize_details(prize_id)
        if not prize:
            await interaction.response.send_message("Prize not found.", ephemeral=True)
            return
            
        embed = discord.Embed(
            title="⚠️ Confirm Prize Deletion",
            description=f"Are you sure you want to delete this prize?",
            color=discord.Color.red()
        )
        
        embed.add_field(name="Name", value=prize['name'], inline=True)
        embed.add_field(name="Rarity", value=prize['rarity'].title(), inline=True)
        embed.add_field(name="Type", value=prize['prize_type'].title(), inline=True)
        embed.add_field(name="Description", value=prize['description'], inline=False)
        
        confirm_view = ConfirmDeleteView(self.lootbox_system, prize_id)
        await interaction.response.send_message(embed=embed, view=confirm_view, ephemeral=True)
        
    async def get_prize_details(self, prize_id: int) -> Optional[dict]:
        """Get prize details by ID"""
        conn = sqlite3.connect(self.lootbox_system.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM lootbox_prizes WHERE id = ?', (prize_id,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            columns = [desc[0] for desc in cursor.description]
            prize = dict(zip(columns, result))
            prize['prize_value'] = json.loads(prize['prize_value'])
            return prize
        return None

class EditPrizeModal(discord.ui.Modal):
    """Modal for editing existing prizes"""
    
    def __init__(self, lootbox_system: LootboxSystem, prize_id: int):
        super().__init__(title="Edit Prize")
        self.lootbox_system = lootbox_system
        self.prize_id = prize_id
        
        # Load prize data synchronously in init
        self.load_prize_data_sync()
        
    def load_prize_data_sync(self):
        """Load existing prize data into modal synchronously"""
        conn = sqlite3.connect(self.lootbox_system.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM lootbox_prizes WHERE id = ?', (self.prize_id,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            columns = [desc[0] for desc in cursor.description]
            prize = dict(zip(columns, result))
            prize_value = json.loads(prize['prize_value'])
            
            # Create input fields with existing data
            self.prize_name = discord.ui.TextInput(
                label="Prize Name",
                default=prize['name'],
                max_length=100,
                required=True
            )
            
            self.prize_description = discord.ui.TextInput(
                label="Description",
                default=prize['description'],
                max_length=500,
                required=True
            )
            
            self.prize_rarity = discord.ui.TextInput(
                label="Rarity",
                default=prize['rarity'],
                max_length=20,
                required=True
            )
            
            self.prize_type = discord.ui.TextInput(
                label="Prize Type",
                default=prize['prize_type'],
                max_length=20,
                required=True
            )
            
            self.prize_value = discord.ui.TextInput(
                label="Prize Value (JSON)",
                default=json.dumps(prize_value, indent=2),
                style=discord.TextStyle.paragraph,
                max_length=1000,
                required=True
            )
            
            self.add_item(self.prize_name)
            self.add_item(self.prize_description)
            self.add_item(self.prize_rarity)
            self.add_item(self.prize_type)
            self.add_item(self.prize_value)
        
    async def load_prize_data(self):
        """Load existing prize data into modal"""
        conn = sqlite3.connect(self.lootbox_system.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM lootbox_prizes WHERE id = ?', (self.prize_id,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            columns = [desc[0] for desc in cursor.description]
            prize = dict(zip(columns, result))
            prize_value = json.loads(prize['prize_value'])
            
            # Create input fields with existing data
            self.prize_name = discord.ui.TextInput(
                label="Prize Name",
                default=prize['name'],
                max_length=100,
                required=True
            )
            
            self.prize_description = discord.ui.TextInput(
                label="Description",
                default=prize['description'],
                max_length=500,
                required=True
            )
            
            self.prize_rarity = discord.ui.TextInput(
                label="Rarity",
                default=prize['rarity'],
                max_length=20,
                required=True
            )
            
            self.prize_type = discord.ui.TextInput(
                label="Prize Type",
                default=prize['prize_type'],
                max_length=20,
                required=True
            )
            
            self.prize_value = discord.ui.TextInput(
                label="Prize Value (JSON)",
                default=json.dumps(prize_value, indent=2),
                style=discord.TextStyle.paragraph,
                max_length=1000,
                required=True
            )
            
            self.add_item(self.prize_name)
            self.add_item(self.prize_description)
            self.add_item(self.prize_rarity)
            self.add_item(self.prize_type)
            self.add_item(self.prize_value)
            
    async def on_submit(self, interaction: discord.Interaction):
        """Handle prize update"""
        try:
            # Validate inputs (same as AddPrizeModal)
            valid_rarities = ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']
            if self.prize_rarity.value.lower() not in valid_rarities:
                await interaction.response.send_message(
                    f"Invalid rarity. Must be one of: {', '.join(valid_rarities)}", 
                    ephemeral=True
                )
                return
                
            valid_types = ['currency', 'role', 'item', 'nothing']
            if self.prize_type.value.lower() not in valid_types:
                await interaction.response.send_message(
                    f"Invalid prize type. Must be one of: {', '.join(valid_types)}", 
                    ephemeral=True
                )
                return
                
            try:
                prize_value = json.loads(self.prize_value.value)
            except json.JSONDecodeError:
                await interaction.response.send_message(
                    "Invalid prize value JSON. Please check your formatting.", 
                    ephemeral=True
                )
                return
                
            # Update prize in database
            await self.update_prize(prize_value)
            
            # Success embed
            embed = discord.Embed(
                title="✅ Prize Updated Successfully",
                description=f"Prize '{self.prize_name.value}' has been updated.",
                color=discord.Color.green()
            )
            
            embed.add_field(name="Name", value=self.prize_name.value, inline=True)
            embed.add_field(name="Rarity", value=self.prize_rarity.value.title(), inline=True)
            embed.add_field(name="Type", value=self.prize_type.value.title(), inline=True)
            embed.add_field(name="Description", value=self.prize_description.value, inline=False)
            embed.add_field(name="Value", value=f"```json\n{json.dumps(prize_value, indent=2)}```", inline=False)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message(
                f"Error updating prize: {str(e)}", 
                ephemeral=True
            )
            
    async def update_prize(self, prize_value: dict):
        """Update prize in database"""
        conn = sqlite3.connect(self.lootbox_system.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE lootbox_prizes 
            SET name = ?, description = ?, rarity = ?, prize_type = ?, prize_value = ?
            WHERE id = ?
        ''', (
            self.prize_name.value,
            self.prize_description.value,
            self.prize_rarity.value.lower(),
            self.prize_type.value.lower(),
            json.dumps(prize_value),
            self.prize_id
        ))
        
        conn.commit()
        conn.close()

class ConfirmDeleteView(discord.ui.View):
    """View for confirming prize deletion"""
    
    def __init__(self, lootbox_system: LootboxSystem, prize_id: int):
        super().__init__(timeout=60)
        self.lootbox_system = lootbox_system
        self.prize_id = prize_id
        
    @discord.ui.button(label="✅ Confirm Delete", style=discord.ButtonStyle.danger)
    async def confirm_delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm and delete the prize"""
        # Get prize name before deletion
        prize = await self.get_prize_details(self.prize_id)
        prize_name = prize['name'] if prize else "Unknown Prize"
        
        # Delete from database
        conn = sqlite3.connect(self.lootbox_system.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM lootbox_prizes WHERE id = ?', (self.prize_id,))
        conn.commit()
        conn.close()
        
        embed = discord.Embed(
            title="🗑️ Prize Deleted",
            description=f"Prize '{prize_name}' has been permanently deleted.",
            color=discord.Color.red()
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.secondary)
    async def cancel_delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Cancel the deletion"""
        await interaction.response.send_message("Prize deletion cancelled.", ephemeral=True)
        
    async def get_prize_details(self, prize_id: int) -> Optional[dict]:
        """Get prize details by ID"""
        conn = sqlite3.connect(self.lootbox_system.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM lootbox_prizes WHERE id = ?', (prize_id,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            columns = [desc[0] for desc in cursor.description]
            prize = dict(zip(columns, result))
            return prize
        return None

class BulkOperationsView(discord.ui.View):
    """View for bulk operations on prizes"""
    
    def __init__(self, lootbox_system: LootboxSystem, lootbox_id: int):
        super().__init__(timeout=300)
        self.lootbox_system = lootbox_system
        self.lootbox_id = lootbox_id
        
    @discord.ui.button(label="🔄 Rebalance Rarities", style=discord.ButtonStyle.primary)
    async def rebalance_rarities(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Rebalance prize rarities automatically"""
        await interaction.response.defer(ephemeral=True)
        
        prizes = await self.lootbox_system.get_lootbox_prizes(self.lootbox_id)
        if not prizes:
            await interaction.followup.send("No prizes found to rebalance.", ephemeral=True)
            return
            
        # Rebalance based on current distribution
        total_prizes = len(prizes)
        target_distribution = {
            'common': int(total_prizes * 0.6),
            'uncommon': int(total_prizes * 0.25),
            'rare': int(total_prizes * 0.1),
            'epic': int(total_prizes * 0.04),
            'legendary': int(total_prizes * 0.009),
            'mythic': max(1, int(total_prizes * 0.001))
        }
        
        # Update rarities
        updated_count = 0
        conn = sqlite3.connect(self.lootbox_system.db_path)
        cursor = conn.cursor()
        
        for rarity, target_count in target_distribution.items():
            cursor.execute('''
                UPDATE lootbox_prizes 
                SET rarity = ? 
                WHERE id IN (
                    SELECT id FROM lootbox_prizes 
                    WHERE lootbox_id = ? 
                    ORDER BY RANDOM() 
                    LIMIT ?
                )
            ''', (rarity, self.lootbox_id, target_count))
            updated_count += cursor.rowcount
            
        conn.commit()
        conn.close()
        
        embed = discord.Embed(
            title="✅ Rarities Rebalanced",
            description=f"Updated {updated_count} prizes with new rarity distribution.",
            color=discord.Color.green()
        )
        
        for rarity, count in target_distribution.items():
            embed.add_field(
                name=f"{rarity.title()}",
                value=f"{count} prizes",
                inline=True
            )
            
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    @discord.ui.button(label="🗑️ Clear All Prizes", style=discord.ButtonStyle.danger)
    async def clear_all_prizes(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Clear all prizes from the lootbox"""
        embed = discord.Embed(
            title="⚠️ Clear All Prizes",
            description="Are you sure you want to delete ALL prizes from this lootbox?\n\n**This action cannot be undone!**",
            color=discord.Color.red()
        )
        
        confirm_view = ConfirmClearAllView(self.lootbox_system, self.lootbox_id)
        await interaction.response.send_message(embed=embed, view=confirm_view, ephemeral=True)
        
    @discord.ui.button(label="📋 Export Prizes", style=discord.ButtonStyle.secondary)
    async def export_prizes(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Export all prizes to JSON format"""
        await interaction.response.defer(ephemeral=True)
        
        prizes = await self.lootbox_system.get_lootbox_prizes(self.lootbox_id)
        if not prizes:
            await interaction.followup.send("No prizes found to export.", ephemeral=True)
            return
            
        # Create export data
        export_data = {
            "lootbox_id": self.lootbox_id,
            "exported_at": discord.utils.utcnow().isoformat(),
            "total_prizes": len(prizes),
            "prizes": prizes
        }
        
        # Create file
        import io
        json_data = json.dumps(export_data, indent=2)
        file = discord.File(
            io.StringIO(json_data),
            filename=f"lootbox_prizes_{self.lootbox_id}.json"
        )
        
        embed = discord.Embed(
            title="📋 Prizes Exported",
            description=f"Exported {len(prizes)} prizes to JSON format.",
            color=discord.Color.blue()
        )
        
        await interaction.followup.send(embed=embed, file=file, ephemeral=True)

class ConfirmClearAllView(discord.ui.View):
    """View for confirming clearing all prizes"""
    
    def __init__(self, lootbox_system: LootboxSystem, lootbox_id: int):
        super().__init__(timeout=60)
        self.lootbox_system = lootbox_system
        self.lootbox_id = lootbox_id
        
    @discord.ui.button(label="✅ Yes, Clear All", style=discord.ButtonStyle.danger)
    async def confirm_clear(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm and clear all prizes"""
        conn = sqlite3.connect(self.lootbox_system.db_path)
        cursor = conn.cursor()
        
        # Get count before deletion
        cursor.execute('SELECT COUNT(*) FROM lootbox_prizes WHERE lootbox_id = ?', (self.lootbox_id,))
        count = cursor.fetchone()[0]
        
        # Delete all prizes
        cursor.execute('DELETE FROM lootbox_prizes WHERE lootbox_id = ?', (self.lootbox_id,))
        conn.commit()
        conn.close()
        
        embed = discord.Embed(
            title="🗑️ All Prizes Cleared",
            description=f"Successfully deleted {count} prizes from this lootbox.",
            color=discord.Color.red()
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.secondary)
    async def cancel_clear(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Cancel the clearing operation"""
        await interaction.response.send_message("Clear operation cancelled.", ephemeral=True)