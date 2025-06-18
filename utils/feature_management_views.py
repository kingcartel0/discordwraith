"""
Discord UI Views for Feature Management System
Provides interactive buttons and dropdowns for managing bot features
"""

import discord
from discord.ext import commands
from typing import Dict, List, Optional
from datetime import datetime
import asyncio

class FeatureManagementView(discord.ui.View):
    def __init__(self, feature_manager, guild_id: str, guild_name: str):
        super().__init__(timeout=300.0)
        self.feature_manager = feature_manager
        self.guild_id = guild_id
        self.guild_name = guild_name

    @discord.ui.button(label="📊 View Features", style=discord.ButtonStyle.primary, emoji="📊")
    async def view_features(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        embed = self.feature_manager.create_features_embed(self.guild_id, self.guild_name)
        
        # Create view with toggle options
        view = FeatureToggleView(self.feature_manager, self.guild_id, self.guild_name)
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=view)

    @discord.ui.button(label="📋 Toggle Features", style=discord.ButtonStyle.secondary, emoji="⚙️")
    async def toggle_features(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        view = FeatureToggleView(self.feature_manager, self.guild_id, self.guild_name)
        embed = discord.Embed(
            title="🔧 Feature Toggle Panel",
            description="Select a feature category to enable or disable",
            color=0x5865F2
        )
        
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=view)

    @discord.ui.button(label="📈 View History", style=discord.ButtonStyle.secondary, emoji="📈")
    async def view_history(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        history = self.feature_manager.get_toggle_history(self.guild_id, 20)
        
        embed = discord.Embed(
            title=f"📈 Feature Toggle History - {self.guild_name}",
            description="Recent feature enable/disable actions",
            color=0x99AAB5
        )
        
        if not history:
            embed.add_field(
                name="No History",
                value="No feature toggles have been recorded yet.",
                inline=False
            )
        else:
            history_text = []
            for entry in history[:10]:  # Show last 10 entries
                category_info = self.feature_manager.feature_categories.get(entry['category'], {})
                icon = category_info.get('icon', '⚙️')
                name = category_info.get('name', entry['category'].title())
                
                action_icon = "✅" if entry['action'] == "enabled" else "❌"
                timestamp = datetime.fromisoformat(entry['modified_at']).strftime("%m/%d %H:%M")
                
                history_text.append(f"{action_icon} {icon} **{name}** {entry['action']} - {timestamp}")
            
            embed.add_field(
                name="Recent Changes",
                value="\n".join(history_text),
                inline=False
            )
        
        # Return to main view
        back_view = FeatureManagementView(self.feature_manager, self.guild_id, self.guild_name)
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=back_view)

class FeatureToggleView(discord.ui.View):
    def __init__(self, feature_manager, guild_id: str, guild_name: str):
        super().__init__(timeout=300.0)
        self.feature_manager = feature_manager
        self.guild_id = guild_id
        self.guild_name = guild_name
        
        # Add feature selection dropdown
        self.add_item(FeatureSelectDropdown(feature_manager, guild_id, guild_name))

    @discord.ui.button(label="🔙 Back", style=discord.ButtonStyle.secondary, emoji="🔙")
    async def back_to_main(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        embed = self.feature_manager.create_features_embed(self.guild_id, self.guild_name)
        view = FeatureManagementView(self.feature_manager, self.guild_id, self.guild_name)
        
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=view)

    @discord.ui.button(label="🔄 Refresh", style=discord.ButtonStyle.primary, emoji="🔄")
    async def refresh_features(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        embed = self.feature_manager.create_features_embed(self.guild_id, self.guild_name)
        
        # Recreate view to update dropdown options
        view = FeatureToggleView(self.feature_manager, self.guild_id, self.guild_name)
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=view)

class FeatureSelectDropdown(discord.ui.Select):
    def __init__(self, feature_manager, guild_id: str, guild_name: str):
        self.feature_manager = feature_manager
        self.guild_id = guild_id
        self.guild_name = guild_name
        
        # Create options for each feature category
        options = []
        features = feature_manager.get_guild_features(guild_id)
        
        for category, info in features.items():
            status_icon = "✅" if info['enabled'] else "❌"
            description = f"{info['description'][:90]}..." if len(info['description']) > 90 else info['description']
            
            options.append(discord.SelectOption(
                label=f"{status_icon} {info['name']}",
                value=category,
                description=description,
                emoji=info['icon']
            ))
        
        super().__init__(
            placeholder="Select a feature to toggle...",
            min_values=1,
            max_values=1,
            options=options
        )

    async def callback(self, interaction: discord.Interaction):
        # Add interaction state check to prevent timeout
        if not interaction.response.is_done():
            await interaction.response.defer()
        
        selected_category = self.values[0]
        category_info = self.feature_manager.feature_categories[selected_category]
        current_state = self.feature_manager.is_feature_enabled(self.guild_id, selected_category)
        
        # Create confirmation embed
        embed = discord.Embed(
            title=f"{category_info['icon']} {category_info['name']}",
            description=category_info['description'],
            color=0x57F287 if current_state else 0xED4245
        )
        
        # Show affected commands
        commands_text = ", ".join([f"`/{cmd}`" for cmd in category_info['commands'][:10]])
        if len(category_info['commands']) > 10:
            commands_text += f" and {len(category_info['commands']) - 10} more..."
        
        embed.add_field(
            name="Affected Commands",
            value=commands_text,
            inline=False
        )
        
        current_status = "✅ Enabled" if current_state else "❌ Disabled"
        new_action = "Disable" if current_state else "Enable"
        
        embed.add_field(
            name="Current Status",
            value=current_status,
            inline=True
        )
        
        embed.add_field(
            name="Action",
            value=f"Click button to **{new_action.lower()}** this feature",
            inline=True
        )
        
        # Create confirmation view
        view = FeatureConfirmationView(
            self.feature_manager, 
            self.guild_id, 
            self.guild_name,
            selected_category,
            not current_state  # Toggle the state
        )
        
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=view)

class FeatureConfirmationView(discord.ui.View):
    def __init__(self, feature_manager, guild_id: str, guild_name: str, category: str, new_state: bool):
        super().__init__(timeout=60.0)
        self.feature_manager = feature_manager
        self.guild_id = guild_id
        self.guild_name = guild_name
        self.category = category
        self.new_state = new_state
        
        # Set button text and style based on action
        action_text = "Enable" if new_state else "Disable"
        button_style = discord.ButtonStyle.success if new_state else discord.ButtonStyle.danger
        button_emoji = "✅" if new_state else "❌"
        
        self.confirm_button = discord.ui.Button(
            label=f"{action_text} Feature",
            style=button_style,
            emoji=button_emoji
        )
        self.confirm_button.callback = self.confirm_toggle
        self.add_item(self.confirm_button)

    async def confirm_toggle(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # Double-check current state before toggling
        current_state = self.feature_manager.is_feature_enabled(self.guild_id, self.category)
        category_info = self.feature_manager.feature_categories[self.category]
        
        # Check if feature is already in the desired state
        if current_state == self.new_state:
            status_text = "enabled" if self.new_state else "disabled"
            embed = discord.Embed(
                title="ℹ️ No Changes Needed",
                description=f"**{category_info['name']}** is already {status_text}",
                color=0x99AAB5
            )
            embed.add_field(
                name="Current Status",
                value=f"{'✅ Enabled' if current_state else '❌ Disabled'}",
                inline=True
            )
            embed.add_field(
                name="What happens now?",
                value=f"No changes were made. The feature remains {status_text}.",
                inline=False
            )
        else:
            # Perform the toggle
            success, message = self.feature_manager.toggle_feature(
                self.guild_id,
                self.category,
                self.new_state,
                str(interaction.user.id),
                "Manual toggle via management panel"
            )
            
            if success:
                # Success embed
                embed = discord.Embed(
                    title="✅ Feature Updated Successfully",
                    description=f"**{category_info['name']}** has been {'enabled' if self.new_state else 'disabled'}",
                    color=0x57F287 if self.new_state else 0xED4245
                )
                embed.add_field(
                    name="What happens now?",
                    value=f"The affected commands are now {'available' if self.new_state else 'unavailable'} in this server.",
                    inline=False
                )
                
                # Send notification to lifecycle channel
                await self.send_feature_notification(interaction)
                
            else:
                # Error embed
                embed = discord.Embed(
                    title="❌ Feature Update Failed",
                    description=message,
                    color=0xED4245
                )
                embed.add_field(
                    name="What happens now?",
                    value="No changes were made due to the error above. Please try again or contact support.",
                    inline=False
                )
        
        # Return to main view
        view = FeatureManagementView(self.feature_manager, self.guild_id, self.guild_name)
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=view)

    async def send_feature_notification(self, interaction: discord.Interaction):
        """Send notification about feature toggle to appropriate channels"""
        try:
            # Access bot through interaction instead of direct import
            bot_instance = interaction.client
            
            # Check if guild_config_db is available through the bot instance
            if hasattr(bot_instance, 'guild_config_db') and bot_instance.guild_config_db:
                # Get lifecycle/log channel
                log_channel_id = bot_instance.guild_config_db.get_log_channel_id(int(self.guild_id))
                if log_channel_id:
                    log_channel = interaction.guild.get_channel(int(log_channel_id))
                    if log_channel:
                        category_info = self.feature_manager.feature_categories[self.category]
                        
                        embed = discord.Embed(
                            title="🔧 Feature Management Alert",
                            description=f"Bot feature settings have been modified",
                            color=0x5865F2,
                            timestamp=datetime.now()
                        )
                        
                        embed.add_field(
                            name="Feature Changed",
                            value=f"{category_info['icon']} **{category_info['name']}**",
                            inline=True
                        )
                        
                        embed.add_field(
                            name="New Status",
                            value="✅ Enabled" if self.new_state else "❌ Disabled",
                            inline=True
                        )
                        
                        embed.add_field(
                            name="Modified By",
                            value=f"{interaction.user.mention} ({interaction.user.id})",
                            inline=True
                        )
                        
                        commands_text = ", ".join([f"`/{cmd}`" for cmd in category_info['commands'][:5]])
                        if len(category_info['commands']) > 5:
                            commands_text += f" and {len(category_info['commands']) - 5} more..."
                        
                        embed.add_field(
                            name="Affected Commands",
                            value=commands_text,
                            inline=False
                        )
                        
                        embed.set_footer(text=f"Server: {self.guild_name}")
                        
                        await log_channel.send(embed=embed)
        
        except Exception as e:
            print(f"Failed to send feature notification: {e}")

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary, emoji="❌")
    async def cancel_toggle(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        # Return to toggle view
        view = FeatureToggleView(self.feature_manager, self.guild_id, self.guild_name)
        embed = discord.Embed(
            title="🔧 Feature Toggle Panel",
            description="Select a feature category to enable or disable",
            color=0x5865F2
        )
        
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=view)

class QuickToggleView(discord.ui.View):
    """Quick toggle view for specific categories"""
    def __init__(self, feature_manager, guild_id: str, categories: List[str]):
        super().__init__(timeout=180.0)
        self.feature_manager = feature_manager
        self.guild_id = guild_id
        
        # Add quick toggle buttons for specified categories
        for category in categories[:4]:  # Limit to 4 buttons per row
            if category in feature_manager.feature_categories:
                self.add_quick_button(category)
    
    def add_quick_button(self, category: str):
        category_info = self.feature_manager.feature_categories[category]
        is_enabled = self.feature_manager.is_feature_enabled(self.guild_id, category)
        
        button_style = discord.ButtonStyle.success if is_enabled else discord.ButtonStyle.secondary
        button_emoji = "✅" if is_enabled else "❌"
        
        button = discord.ui.Button(
            label=category_info['name'][:20],  # Discord button label limit
            style=button_style,
            emoji=category_info['icon'],
            custom_id=f"quick_toggle_{category}"
        )
        
        async def button_callback(interaction: discord.Interaction):
            await self.quick_toggle(interaction, category)
        
        button.callback = button_callback
        self.add_item(button)
    
    async def quick_toggle(self, interaction: discord.Interaction, category: str):
        await interaction.response.defer()
        
        current_state = self.feature_manager.is_feature_enabled(self.guild_id, category)
        new_state = not current_state
        
        success, message = self.feature_manager.toggle_feature(
            self.guild_id,
            category,
            new_state,
            str(interaction.user.id),
            "Quick toggle"
        )
        
        category_info = self.feature_manager.feature_categories[category]
        
        if success:
            embed = discord.Embed(
                title=f"{category_info['icon']} {category_info['name']}",
                description=f"Feature {'enabled' if new_state else 'disabled'} successfully",
                color=0x57F287 if new_state else 0xED4245
            )
        else:
            embed = discord.Embed(
                title="❌ Toggle Failed",
                description=message,
                color=0xED4245
            )
        
        # Update the view with new states
        new_view = QuickToggleView(self.feature_manager, self.guild_id, 
                                 [cat for cat in self.feature_manager.feature_categories.keys()])
        
        await interaction.followup.edit_message(interaction.message.id, embed=embed, view=new_view)