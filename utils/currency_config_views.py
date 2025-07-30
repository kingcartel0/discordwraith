"""
Currency Configuration Management Views
Provides Discord UI for managing bot-wide currency settings
"""

import discord
from discord.ui import View, Button, Modal, TextInput, Select
from typing import Optional
from .currency_config import get_currency_config

class CurrencyConfigView(View):
    """Main currency configuration view"""
    
    def __init__(self, user_id: int, guild_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.guild_id = guild_id
    
    @discord.ui.button(label="💰 Configure Currency", style=discord.ButtonStyle.primary, row=0)
    async def currency_button(self, interaction: discord.Interaction, button: Button):
        """Configure currency settings"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the command user can interact with this!", ephemeral=True)
            return
        
        modal = CurrencyConfigModal(self.user_id, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="⚙️ Display Settings", style=discord.ButtonStyle.secondary, row=1)
    async def display_settings_button(self, interaction: discord.Interaction, button: Button):
        """Configure display settings"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the command user can interact with this!", ephemeral=True)
            return
        
        modal = DisplaySettingsModal()
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🎨 Theme Settings", style=discord.ButtonStyle.secondary, row=1)
    async def theme_settings_button(self, interaction: discord.Interaction, button: Button):
        """Configure theme settings"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the command user can interact with this!", ephemeral=True)
            return
        
        modal = ThemeSettingsModal()
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🔄 Reset to Defaults", style=discord.ButtonStyle.danger, row=2)
    async def reset_button(self, interaction: discord.Interaction, button: Button):
        """Reset all currency configuration to defaults"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the command user can interact with this!", ephemeral=True)
            return
        
        # Reset configuration
        get_currency_config().reset_to_defaults()
        
        # Send success message
        embed = discord.Embed(
            title="🔄 Currency Configuration Reset",
            description="All currency settings have been reset to default values.",
            color=0x00ff00
        )
        
        embed.add_field(
            name="📦 Default Settings",
            value=f"Currency: {get_currency_config().get_currency_name(self.guild_id)} ({get_currency_config().get_currency_symbol()})\n"
                  f"Precision: {get_currency_config().get_currency_precision()} decimals\n"
                  f"Theme: {get_currency_config().get_currency_theme()}",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="📋 Current Settings", style=discord.ButtonStyle.success, row=2)
    async def current_settings_button(self, interaction: discord.Interaction, button: Button):
        """Show current currency configuration"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Only the command user can interact with this!", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="📋 Current Currency Configuration",
            description="All current currency settings:",
            color=0x00ff00
        )
        
        # Single currency system
        embed.add_field(
            name="💰 Currency",
            value=f"**Name:** {get_currency_config().get_currency_name(self.guild_id)}\n"
                  f"**Symbol:** {get_currency_config().get_currency_symbol()}\n"
                  f"**Emoji:** {get_currency_config().get_currency_emoji()}",
            inline=True
        )
        
        # Display settings
        embed.add_field(
            name="⚙️ Display Settings",
            value=f"**Precision:** {get_currency_config().get_currency_precision()} decimals\n"
                  f"**Emoji:** {get_currency_config().get_currency_emoji()}\n"
                  f"**Show Icons:** {get_currency_config().should_show_currency_icons()}",
            inline=True
        )
        
        # Theme
        embed.add_field(
            name="🎨 Theme",
            value=f"**Theme:** {get_currency_config().get_currency_theme()}",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

class CurrencyConfigModal(Modal):
    """Modal for configuring currency settings"""
    
    def __init__(self, user_id: int, guild_id: int):
        super().__init__(title="💰 Currency Configuration")
        self.user_id = user_id
        self.guild_id = guild_id
        
        self.name_input = TextInput(
            label="Currency Name",
            placeholder="Enter currency name (e.g., CARTEL Dollars)",
            default=get_currency_config().get_currency_name(self.guild_id),
            max_length=50
        )
        
        self.symbol_input = TextInput(
            label="Currency Symbol",
            placeholder="Enter currency symbol (e.g., ₿)",
            default=currency_config.get_currency_symbol(),
            max_length=5
        )
        
        self.emoji_input = TextInput(
            label="Currency Emoji",
            placeholder="Enter emoji or custom emoji (e.g., 💰 or <:cartel:123>)",
            default=currency_config.get_currency_emoji(),
            max_length=50,
            required=False
        )
        
        self.theme_input = TextInput(
            label="Currency Theme",
            placeholder="Enter theme name (e.g., CARTEL)",
            default=currency_config.get_currency_theme(),
            max_length=30
        )
        
        self.add_item(self.name_input)
        self.add_item(self.symbol_input)
        self.add_item(self.emoji_input)
        self.add_item(self.theme_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle currency configuration submission"""
        try:
            # Update configuration
            currency_config.set_config('currency_name', self.name_input.value, 'Currency display name')
            currency_config.set_config('currency_symbol', self.symbol_input.value, 'Currency symbol')
            currency_config.set_config('currency_theme', self.theme_input.value, 'Currency theme name')
            
            # Set emoji (custom or default)
            if self.emoji_input.value.strip():
                if self.emoji_input.value.startswith('<:') or self.emoji_input.value.startswith('<a:'):
                    # Custom server emoji
                    currency_config.set_config('custom_currency_emoji', self.emoji_input.value, 'Custom server emoji')
                else:
                    # Regular emoji
                    currency_config.set_config('currency_emoji', self.emoji_input.value, 'Currency emoji')
                    currency_config.set_config('custom_currency_emoji', '', 'Custom server emoji')
            
            # Send success message
            embed = discord.Embed(
                title="💰 Currency Configuration Updated",
                description="Currency settings have been saved successfully!",
                color=0x00ff00
            )
            
            embed.add_field(
                name="📦 Updated Settings",
                value=f"**Name:** {self.name_input.value}\n"
                      f"**Symbol:** {self.symbol_input.value}\n"
                      f"**Emoji:** {self.emoji_input.value if self.emoji_input.value else '💰'}\n"
                      f"**Theme:** {self.theme_input.value}",
                inline=False
            )
            
            embed.add_field(
                name="✅ Changes Applied",
                value="All bot features will now use the new currency configuration:\n"
                      "• Lootbox system\n"
                      "• Casino and gambling\n"
                      "• Daily bonuses\n"
                      "• Gift drops\n"
                      "• Transaction history",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message(f"❌ Error updating currency: {str(e)}", ephemeral=True)

class PrimaryCurrencyModal(Modal):
    """Modal for configuring primary currency"""
    
    def __init__(self):
        super().__init__(title="💰 Primary Currency Settings")
        
        self.name_input = TextInput(
            label="Currency Name",
            placeholder="Enter primary currency name (e.g., CARTEL Dollars)",
            default=currency_config.get_currency_name(),
            max_length=50
        )
        
        self.symbol_input = TextInput(
            label="Currency Symbol",
            placeholder="Enter currency symbol (e.g., ₿)",
            default=currency_config.get_currency_symbol(),
            max_length=5
        )
        
        self.code_input = TextInput(
            label="Database Code",
            placeholder="Enter database code (e.g., primary_currency)",
            default='currency',
            max_length=20
        )
        
        self.add_item(self.name_input)
        self.add_item(self.symbol_input)
        self.add_item(self.code_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle primary currency configuration submission"""
        try:
            # Update configuration (unified currency system)
            currency_config.set_config('currency_name', self.name_input.value, 'Currency display name')
            currency_config.set_config('currency_symbol', self.symbol_input.value, 'Currency symbol')
            currency_config.set_config('currency_code', self.code_input.value, 'Currency database code')
            
            # Send success message
            embed = discord.Embed(
                title="💰 Primary Currency Updated",
                description="Primary currency settings have been saved successfully!",
                color=0x00ff00
            )
            
            embed.add_field(
                name="📦 Updated Settings",
                value=f"**Name:** {self.name_input.value}\n"
                      f"**Symbol:** {self.symbol_input.value}\n"
                      f"**Code:** {self.code_input.value}",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message(f"❌ Error updating primary currency: {str(e)}", ephemeral=True)

class SecondaryCurrencyModal(Modal):
    """Modal for configuring secondary currency"""
    
    def __init__(self):
        super().__init__(title="🌟 Secondary Currency Settings")
        
        self.name_input = TextInput(
            label="Currency Name",
            placeholder="Enter secondary currency name (e.g., CARTEL Ethereum)",
            default=currency_config.get_currency_name(),
            max_length=50
        )
        
        self.symbol_input = TextInput(
            label="Currency Symbol",
            placeholder="Enter currency symbol (e.g., Ξ)",
            default=currency_config.get_currency_symbol(),
            max_length=5
        )
        
        self.code_input = TextInput(
            label="Database Code",
            placeholder="Enter database code (e.g., secondary_currency)",
            default='currency',
            max_length=20
        )
        
        self.add_item(self.name_input)
        self.add_item(self.symbol_input)
        self.add_item(self.code_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle secondary currency configuration submission"""
        try:
            # Update configuration (unified currency system)
            currency_config.set_config('currency_name', self.name_input.value, 'Currency display name')
            currency_config.set_config('currency_symbol', self.symbol_input.value, 'Currency symbol')
            currency_config.set_config('currency_code', self.code_input.value, 'Currency database code')
            
            # Send success message
            embed = discord.Embed(
                title="🌟 Secondary Currency Updated",
                description="Secondary currency settings have been saved successfully!",
                color=0x00ff00
            )
            
            embed.add_field(
                name="📦 Updated Settings",
                value=f"**Name:** {self.name_input.value}\n"
                      f"**Symbol:** {self.symbol_input.value}\n"
                      f"**Code:** {self.code_input.value}",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message(f"❌ Error updating secondary currency: {str(e)}", ephemeral=True)

class DisplaySettingsModal(Modal):
    """Modal for configuring display settings"""
    
    def __init__(self):
        super().__init__(title="⚙️ Display Settings")
        
        self.precision_input = TextInput(
            label="Decimal Precision",
            placeholder="Enter number of decimal places (e.g., 8)",
            default=str(currency_config.get_currency_precision()),
            max_length=2
        )
        
        self.emoji_input = TextInput(
            label="Currency Emoji",
            placeholder="Enter currency emoji (e.g., 💰)",
            default=currency_config.get_currency_emoji(),
            max_length=10
        )
        
        self.show_icons_input = TextInput(
            label="Show Currency Icons",
            placeholder="Enter 'true' or 'false'",
            default=str(currency_config.should_show_currency_icons()).lower(),
            max_length=5
        )
        
        self.add_item(self.precision_input)
        self.add_item(self.emoji_input)
        self.add_item(self.show_icons_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle display settings submission"""
        try:
            # Validate precision
            precision = int(self.precision_input.value)
            if precision < 0 or precision > 18:
                await interaction.response.send_message("❌ Precision must be between 0 and 18", ephemeral=True)
                return
            
            # Validate show_icons
            show_icons = self.show_icons_input.value.lower()
            if show_icons not in ['true', 'false']:
                await interaction.response.send_message("❌ Show icons must be 'true' or 'false'", ephemeral=True)
                return
            
            # Update configuration
            currency_config.set_config('currency_precision', str(precision), 'Number of decimal places to show')
            currency_config.set_config('currency_emoji', self.emoji_input.value, 'Default currency emoji for embeds')
            currency_config.set_config('show_currency_icons', show_icons, 'Whether to show currency icons in displays')
            
            # Send success message
            embed = discord.Embed(
                title="⚙️ Display Settings Updated",
                description="Display settings have been saved successfully!",
                color=0x00ff00
            )
            
            embed.add_field(
                name="📦 Updated Settings",
                value=f"**Precision:** {precision} decimals\n"
                      f"**Emoji:** {self.emoji_input.value}\n"
                      f"**Show Icons:** {show_icons}",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except ValueError:
            await interaction.response.send_message("❌ Invalid precision value. Please enter a number.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Error updating display settings: {str(e)}", ephemeral=True)

class ThemeSettingsModal(Modal):
    """Modal for configuring theme settings"""
    
    def __init__(self):
        super().__init__(title="🎨 Theme Settings")
        
        self.theme_input = TextInput(
            label="Currency Theme",
            placeholder="Enter theme name (e.g., CARTEL, Casino, Gaming)",
            default=currency_config.get_currency_theme(),
            max_length=30
        )
        
        self.add_item(self.theme_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle theme settings submission"""
        try:
            # Update configuration
            currency_config.set_config('currency_theme', self.theme_input.value, 'Currency theme name')
            
            # Send success message
            embed = discord.Embed(
                title="🎨 Theme Settings Updated",
                description="Theme settings have been saved successfully!",
                color=0x00ff00
            )
            
            embed.add_field(
                name="📦 Updated Settings",
                value=f"**Theme:** {self.theme_input.value}",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message(f"❌ Error updating theme settings: {str(e)}", ephemeral=True)