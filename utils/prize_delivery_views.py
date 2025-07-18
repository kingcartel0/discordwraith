
import discord
from discord.ext import commands
from utils.prize_delivery_system import PrizeDeliverySystem
from datetime import datetime, timedelta
import json

class PrizeDeliveryManagementView(discord.ui.View):
    """Main prize delivery management interface"""
    
    def __init__(self, prize_delivery_system: PrizeDeliverySystem, guild_id: int):
        super().__init__(timeout=300)
        self.prize_delivery_system = prize_delivery_system
        self.guild_id = guild_id
        
    @discord.ui.button(label="🎫 Manage External Prizes", style=discord.ButtonStyle.primary)
    async def manage_external_prizes(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Manage external prizes (gift cards, codes, etc.)"""
        if not await self.check_permissions(interaction):
            return
            
        view = ExternalPrizeManagementView(self.prize_delivery_system, self.guild_id)
        
        embed = discord.Embed(
            title="🎫 External Prize Management",
            description="Manage gift cards, codes, and external prizes",
            color=discord.Color.blue()
        )
        
        # Get prize statistics
        prizes = await self.prize_delivery_system.get_external_prizes(self.guild_id)
        available_count = len([p for p in prizes if p['status'] == 'available'])
        claimed_count = len([p for p in prizes if p['status'] == 'claimed'])
        
        embed.add_field(
            name="📊 Statistics",
            value=f"Available: {available_count}\nClaimed: {claimed_count}\nTotal: {len(prizes)}",
            inline=True
        )
        
        embed.add_field(
            name="💡 Prize Types",
            value="• Discord Nitro Gifts\n• Steam Gift Cards\n• Amazon Gift Cards\n• Karuta Gems\n• Custom Codes",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        
    @discord.ui.button(label="🎭 Configure Role Prizes", style=discord.ButtonStyle.secondary)
    async def configure_role_prizes(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Configure role prize settings"""
        if not await self.check_permissions(interaction):
            return
            
        view = RolePrizeConfigView(self.prize_delivery_system, self.guild_id)
        
        embed = discord.Embed(
            title="🎭 Role Prize Configuration",
            description="Configure automatic role assignment for lootbox prizes",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="⚙️ Features",
            value="• Automatic role assignment\n• Temporary role duration\n• Role mapping to prizes\n• Permission management",
            inline=True
        )
        
        embed.add_field(
            name="📋 Settings",
            value="• Link roles to prize names\n• Set temporary durations\n• Enable/disable auto-assign\n• Manage role permissions",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        
    @discord.ui.button(label="📊 Delivery Statistics", style=discord.ButtonStyle.secondary)
    async def delivery_statistics(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View delivery statistics"""
        if not await self.check_permissions(interaction):
            return
            
        await self.show_delivery_stats(interaction)
        
    async def show_delivery_stats(self, interaction: discord.Interaction):
        """Show delivery statistics"""
        try:
            import psycopg2
            import os
            
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            # Get delivery statistics
            cursor.execute('''
                SELECT 
                    delivery_type,
                    delivery_status,
                    COUNT(*) as count
                FROM prize_deliveries 
                WHERE guild_id = %s 
                GROUP BY delivery_type, delivery_status
            ''', (self.guild_id,))
            
            stats = cursor.fetchall()
            
            # Get recent deliveries
            cursor.execute('''
                SELECT 
                    user_id,
                    delivery_type,
                    delivery_status,
                    created_at
                FROM prize_deliveries 
                WHERE guild_id = %s 
                ORDER BY created_at DESC 
                LIMIT 10
            ''', (self.guild_id,))
            
            recent = cursor.fetchall()
            conn.close()
            
            embed = discord.Embed(
                title="📊 Prize Delivery Statistics",
                description="Delivery performance and statistics",
                color=discord.Color.blue()
            )
            
            # Format statistics
            stats_text = ""
            for delivery_type, status, count in stats:
                stats_text += f"{delivery_type.title()} {status.title()}: {count}\n"
                
            if stats_text:
                embed.add_field(
                    name="📈 Delivery Stats",
                    value=stats_text,
                    inline=True
                )
            
            # Format recent deliveries
            recent_text = ""
            for user_id, delivery_type, status, created_at in recent[:5]:
                status_emoji = "✅" if status == "delivered" else "❌" if status == "failed" else "⏳"
                recent_text += f"{status_emoji} <@{user_id}> - {delivery_type.title()}\n"
                
            if recent_text:
                embed.add_field(
                    name="🕒 Recent Deliveries",
                    value=recent_text,
                    inline=True
                )
                
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message(f"❌ Error loading statistics: {e}", ephemeral=True)
            
    async def check_permissions(self, interaction: discord.Interaction) -> bool:
        """Check if user has bot manager permissions"""
        # Check if user is administrator
        if interaction.user.guild_permissions.administrator:
            return True
            
        # Check for Bot Manager role
        bot_manager_role = discord.utils.get(interaction.guild.roles, name="Bot Manager")
        if bot_manager_role and bot_manager_role in interaction.user.roles:
            return True
            
        # Check hardcoded bot manager ID
        if interaction.user.id == 1361945247331913850:
            return True
            
        await interaction.response.send_message(
            "❌ You need Administrator permission or the Bot Manager role to use this feature.",
            ephemeral=True
        )
        return False

class ExternalPrizeManagementView(discord.ui.View):
    """External prize management interface"""
    
    def __init__(self, prize_delivery_system: PrizeDeliverySystem, guild_id: int):
        super().__init__(timeout=300)
        self.prize_delivery_system = prize_delivery_system
        self.guild_id = guild_id
        
    @discord.ui.button(label="➕ Add Prize", style=discord.ButtonStyle.success)
    async def add_prize(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Add new external prize"""
        modal = AddExternalPrizeModal(self.prize_delivery_system, self.guild_id)
        await interaction.response.send_modal(modal)
        
    @discord.ui.button(label="📋 View Prizes", style=discord.ButtonStyle.primary)
    async def view_prizes(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View all external prizes"""
        await self.show_prizes(interaction)
        
    @discord.ui.button(label="🗑️ Remove Prize", style=discord.ButtonStyle.danger)
    async def remove_prize(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Remove external prize"""
        prizes = await self.prize_delivery_system.get_external_prizes(self.guild_id, status='available')
        
        if not prizes:
            await interaction.response.send_message("No available prizes to remove.", ephemeral=True)
            return
            
        view = PrizeSelectionView(self.prize_delivery_system, self.guild_id, prizes, "remove")
        await interaction.response.send_message("Select a prize to remove:", view=view, ephemeral=True)
        
    async def show_prizes(self, interaction: discord.Interaction):
        """Show all external prizes"""
        try:
            prizes = await self.prize_delivery_system.get_external_prizes(self.guild_id)
            
            if not prizes:
                await interaction.response.send_message("No external prizes found.", ephemeral=True)
                return
                
            embed = discord.Embed(
                title="🎫 External Prizes",
                description=f"All external prizes for {interaction.guild.name}",
                color=discord.Color.blue()
            )
            
            # Group by status
            available = [p for p in prizes if p['status'] == 'available']
            claimed = [p for p in prizes if p['status'] == 'claimed']
            
            if available:
                available_text = ""
                for prize in available[:10]:  # Limit to 10 for display
                    available_text += f"• **{prize['prize_name']}** ({prize['prize_type']})\n"
                    
                embed.add_field(
                    name=f"✅ Available ({len(available)})",
                    value=available_text,
                    inline=True
                )
                
            if claimed:
                claimed_text = ""
                for prize in claimed[:10]:  # Limit to 10 for display
                    claimed_text += f"• **{prize['prize_name']}** - <@{prize['claimed_by']}>\n"
                    
                embed.add_field(
                    name=f"🔒 Claimed ({len(claimed)})",
                    value=claimed_text,
                    inline=True
                )
                
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message(f"❌ Error loading prizes: {e}", ephemeral=True)

class AddExternalPrizeModal(discord.ui.Modal):
    """Modal for adding external prizes"""
    
    def __init__(self, prize_delivery_system: PrizeDeliverySystem, guild_id: int):
        super().__init__(title="Add External Prize")
        self.prize_delivery_system = prize_delivery_system
        self.guild_id = guild_id
        
        self.prize_type = discord.ui.TextInput(
            label="Prize Type",
            placeholder="nitro_gift, steam_gift, amazon_gift, karuta_gems, custom",
            max_length=50,
            required=True
        )
        
        self.prize_name = discord.ui.TextInput(
            label="Prize Name",
            placeholder="e.g., Discord Nitro 1 Month",
            max_length=100,
            required=True
        )
        
        self.prize_code = discord.ui.TextInput(
            label="Prize Code/Link",
            placeholder="Gift code, link, or redemption instructions",
            max_length=500,
            required=True
        )
        
        self.prize_value = discord.ui.TextInput(
            label="Prize Value ($)",
            placeholder="Monetary value in USD",
            max_length=20,
            required=False
        )
        
        self.notes = discord.ui.TextInput(
            label="Notes/Instructions",
            placeholder="Additional instructions for the user",
            style=discord.TextStyle.paragraph,
            max_length=1000,
            required=False
        )
        
        self.add_item(self.prize_type)
        self.add_item(self.prize_name)
        self.add_item(self.prize_code)
        self.add_item(self.prize_value)
        self.add_item(self.notes)
        
    async def on_submit(self, interaction: discord.Interaction):
        """Handle prize addition"""
        try:
            # Validate prize type
            valid_types = ['nitro_gift', 'steam_gift', 'amazon_gift', 'karuta_gems', 'custom']
            if self.prize_type.value.lower() not in valid_types:
                await interaction.response.send_message(
                    f"❌ Invalid prize type. Must be one of: {', '.join(valid_types)}",
                    ephemeral=True
                )
                return
                
            # Parse value
            try:
                value = float(self.prize_value.value) if self.prize_value.value else 0.0
            except ValueError:
                value = 0.0
                
            # Add prize
            prize_id = await self.prize_delivery_system.add_external_prize(
                prize_type=self.prize_type.value.lower(),
                prize_name=self.prize_name.value,
                prize_code=self.prize_code.value,
                prize_value=value,
                guild_id=self.guild_id,
                added_by=interaction.user.id,
                notes=self.notes.value if self.notes.value else None
            )
            
            if prize_id:
                embed = discord.Embed(
                    title="✅ Prize Added Successfully",
                    description=f"External prize '{self.prize_name.value}' has been added.",
                    color=discord.Color.green()
                )
                
                embed.add_field(name="Type", value=self.prize_type.value.title(), inline=True)
                embed.add_field(name="Name", value=self.prize_name.value, inline=True)
                embed.add_field(name="Value", value=f"${value:.2f}" if value > 0 else "No value", inline=True)
                
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message("❌ Failed to add prize. Please try again.", ephemeral=True)
                
        except Exception as e:
            await interaction.response.send_message(f"❌ Error adding prize: {e}", ephemeral=True)

class RolePrizeConfigView(discord.ui.View):
    """Role prize configuration interface"""
    
    def __init__(self, prize_delivery_system: PrizeDeliverySystem, guild_id: int):
        super().__init__(timeout=300)
        self.prize_delivery_system = prize_delivery_system
        self.guild_id = guild_id
        
    @discord.ui.button(label="⚙️ Configure Role", style=discord.ButtonStyle.primary)
    async def configure_role(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Configure role prize settings"""
        modal = ConfigureRolePrizeModal(self.prize_delivery_system, self.guild_id)
        await interaction.response.send_modal(modal)
        
    @discord.ui.button(label="📋 View Configurations", style=discord.ButtonStyle.secondary)
    async def view_configs(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View all role configurations"""
        await self.show_role_configs(interaction)
        
    async def show_role_configs(self, interaction: discord.Interaction):
        """Show role prize configurations"""
        try:
            import psycopg2
            import os
            
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT prize_name, role_id, duration_hours, auto_assign, created_at
                FROM role_prize_configs 
                WHERE guild_id = %s
                ORDER BY created_at DESC
            ''', (self.guild_id,))
            
            configs = cursor.fetchall()
            conn.close()
            
            if not configs:
                await interaction.response.send_message("No role prize configurations found.", ephemeral=True)
                return
                
            embed = discord.Embed(
                title="🎭 Role Prize Configurations",
                description=f"Role configurations for {interaction.guild.name}",
                color=discord.Color.green()
            )
            
            for prize_name, role_id, duration_hours, auto_assign, created_at in configs:
                duration_text = f"{duration_hours}h" if duration_hours else "Permanent"
                auto_text = "✅" if auto_assign else "❌"
                
                embed.add_field(
                    name=f"🎭 {prize_name}",
                    value=f"Role: <@&{role_id}>\nDuration: {duration_text}\nAuto-assign: {auto_text}",
                    inline=True
                )
                
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message(f"❌ Error loading configurations: {e}", ephemeral=True)

class ConfigureRolePrizeModal(discord.ui.Modal):
    """Modal for configuring role prizes"""
    
    def __init__(self, prize_delivery_system: PrizeDeliverySystem, guild_id: int):
        super().__init__(title="Configure Role Prize")
        self.prize_delivery_system = prize_delivery_system
        self.guild_id = guild_id
        
        self.prize_name = discord.ui.TextInput(
            label="Prize Name",
            placeholder="Exact name of the prize (case-sensitive)",
            max_length=100,
            required=True
        )
        
        self.role_id = discord.ui.TextInput(
            label="Role ID",
            placeholder="Discord role ID (right-click role → Copy ID)",
            max_length=20,
            required=True
        )
        
        self.duration_hours = discord.ui.TextInput(
            label="Duration (hours)",
            placeholder="Leave empty for permanent, or enter number of hours",
            max_length=10,
            required=False
        )
        
        self.auto_assign = discord.ui.TextInput(
            label="Auto-assign (true/false)",
            placeholder="true to auto-assign, false to disable",
            max_length=5,
            required=True
        )
        
        self.add_item(self.prize_name)
        self.add_item(self.role_id)
        self.add_item(self.duration_hours)
        self.add_item(self.auto_assign)
        
    async def on_submit(self, interaction: discord.Interaction):
        """Handle role configuration"""
        try:
            # Validate role ID
            try:
                role_id = int(self.role_id.value)
                role = interaction.guild.get_role(role_id)
                if not role:
                    await interaction.response.send_message("❌ Role not found in this server.", ephemeral=True)
                    return
            except ValueError:
                await interaction.response.send_message("❌ Invalid role ID.", ephemeral=True)
                return
                
            # Parse duration
            duration_hours = None
            if self.duration_hours.value:
                try:
                    duration_hours = int(self.duration_hours.value)
                    if duration_hours <= 0:
                        await interaction.response.send_message("❌ Duration must be positive.", ephemeral=True)
                        return
                except ValueError:
                    await interaction.response.send_message("❌ Invalid duration format.", ephemeral=True)
                    return
                    
            # Parse auto-assign
            auto_assign = self.auto_assign.value.lower() == 'true'
            
            # Configure role prize
            success = await self.prize_delivery_system.configure_role_prize(
                guild_id=self.guild_id,
                prize_name=self.prize_name.value,
                role_id=role_id,
                duration_hours=duration_hours,
                auto_assign=auto_assign,
                created_by=interaction.user.id
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Role Prize Configured",
                    description=f"Prize '{self.prize_name.value}' has been configured.",
                    color=discord.Color.green()
                )
                
                embed.add_field(name="Prize Name", value=self.prize_name.value, inline=True)
                embed.add_field(name="Role", value=f"<@&{role_id}>", inline=True)
                embed.add_field(name="Duration", value=f"{duration_hours}h" if duration_hours else "Permanent", inline=True)
                embed.add_field(name="Auto-assign", value="✅ Enabled" if auto_assign else "❌ Disabled", inline=True)
                
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message("❌ Failed to configure role prize.", ephemeral=True)
                
        except Exception as e:
            await interaction.response.send_message(f"❌ Error configuring role prize: {e}", ephemeral=True)

class PrizeSelectionView(discord.ui.View):
    """View for selecting prizes for operations"""
    
    def __init__(self, prize_delivery_system: PrizeDeliverySystem, guild_id: int, 
                 prizes: list, action: str):
        super().__init__(timeout=300)
        self.prize_delivery_system = prize_delivery_system
        self.guild_id = guild_id
        self.prizes = prizes
        self.action = action
        
        # Add select dropdown
        options = []
        for prize in prizes[:25]:  # Discord limit
            options.append(discord.SelectOption(
                label=f"{prize['prize_name']} ({prize['prize_type']})",
                value=str(prize['id']),
                description=f"Value: ${prize['prize_value']:.2f}" if prize['prize_value'] > 0 else "No value set"
            ))
            
        if options:
            self.prize_select = discord.ui.Select(
                placeholder="Select a prize...",
                options=options,
                custom_id="prize_select"
            )
            self.prize_select.callback = self.prize_selected
            self.add_item(self.prize_select)
            
    async def prize_selected(self, interaction: discord.Interaction):
        """Handle prize selection"""
        try:
            prize_id = int(self.prize_select.values[0])
            
            if self.action == "remove":
                success = await self.prize_delivery_system.remove_external_prize(prize_id, self.guild_id)
                if success:
                    await interaction.response.send_message("✅ Prize removed successfully.", ephemeral=True)
                else:
                    await interaction.response.send_message("❌ Failed to remove prize.", ephemeral=True)
                    
        except Exception as e:
            await interaction.response.send_message(f"❌ Error: {e}", ephemeral=True)

class PrizeConfirmationView(discord.ui.View):
    """View for prize confirmation in DMs"""
    
    def __init__(self, user_id: int, guild_id: int, prize_data: dict, prize_delivery_system):
        super().__init__(timeout=None)  # No timeout for DM confirmations
        self.user_id = user_id
        self.guild_id = guild_id
        self.prize_data = prize_data
        self.prize_delivery_system = prize_delivery_system
        
    @discord.ui.button(label="✅ Confirm I Received My Prize", style=discord.ButtonStyle.success, custom_id="confirm_prize_received")
    async def confirm_prize(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle prize confirmation"""
        try:
            # Verify the user clicking is the correct user
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("❌ This confirmation is not for you.", ephemeral=True)
                return
                
            # Check if this is an external prize that needs screenshot confirmation
            if self.prize_data.get('external_prize') or self.prize_data.get('prize_type') in ['nitro_gift', 'steam_gift', 'amazon_gift', 'karuta_gems']:
                # Show screenshot confirmation modal for external prizes
                modal = ScreenshotConfirmationModal(self.user_id, self.guild_id, self.prize_data, self.prize_delivery_system, self)
                await interaction.response.send_modal(modal)
                return
                
            # Record the confirmation for standard prizes
            success = await self.prize_delivery_system.record_prize_confirmation(
                self.user_id, self.guild_id, self.prize_data
            )
            
            if success:
                # Update the message to show confirmation received
                embed = discord.Embed(
                    title="✅ Prize Confirmation Received!",
                    description="Thank you for confirming you received your prize!",
                    color=discord.Color.green()
                )
                
                embed.add_field(
                    name="🎁 Prize Confirmed",
                    value=f"**{self.prize_data.get('name', 'Unknown Prize')}**",
                    inline=False
                )
                
                embed.add_field(
                    name="📅 Confirmed At",
                    value=f"<t:{int(datetime.now().timestamp())}:F>",
                    inline=True
                )
                
                embed.add_field(
                    name="✅ Status",
                    value="Confirmation sent to bot managers",
                    inline=True
                )
                
                embed.set_footer(text="This helps us track prize delivery success!")
                
                # Disable the button
                button.disabled = True
                button.label = "Confirmed ✅"
                
                await interaction.response.edit_message(embed=embed, view=self)
                
            else:
                await interaction.response.send_message(
                    "❌ Failed to record confirmation. Please try again or contact support.", 
                    ephemeral=True
                )
                
        except Exception as e:
            print(f"❌ Error in prize confirmation: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while confirming your prize. Please contact support.", 
                ephemeral=True
            )

class ScreenshotConfirmationModal(discord.ui.Modal):
    """Modal for confirming external prizes with screenshot proof"""
    
    def __init__(self, user_id: int, guild_id: int, prize_data: dict, prize_delivery_system, parent_view):
        super().__init__(title="🎁 Prize Confirmation with Screenshot")
        self.user_id = user_id
        self.guild_id = guild_id
        self.prize_data = prize_data
        self.prize_delivery_system = prize_delivery_system
        self.parent_view = parent_view
        
        # Screenshot URL input
        self.screenshot_url = discord.ui.TextInput(
            label="Screenshot URL (Optional)",
            placeholder="https://imgur.com/... or https://i.imgur.com/... (Optional)",
            style=discord.TextStyle.short,
            required=False,
            max_length=500
        )
        self.add_item(self.screenshot_url)
        
        # Notes input
        self.notes = discord.ui.TextInput(
            label="Confirmation Notes",
            placeholder="Any additional notes about receiving your prize...",
            style=discord.TextStyle.paragraph,
            required=False,
            max_length=1000
        )
        self.add_item(self.notes)
        
    async def on_submit(self, interaction: discord.Interaction):
        """Handle screenshot confirmation submission"""
        try:
            # Prepare confirmation data
            confirmation_data = {
                'screenshot_url': self.screenshot_url.value.strip() if self.screenshot_url.value else None,
                'notes': self.notes.value.strip() if self.notes.value else None
            }
            
            # Record the confirmation with screenshot/notes
            success = await self.prize_delivery_system.record_prize_confirmation(
                self.user_id, self.guild_id, self.prize_data, confirmation_data
            )
            
            if success:
                # Update the original message to show confirmation received
                embed = discord.Embed(
                    title="✅ Prize Confirmation Received!",
                    description="Thank you for confirming you received your prize!",
                    color=discord.Color.green()
                )
                
                embed.add_field(
                    name="🎁 Prize Confirmed",
                    value=f"**{self.prize_data.get('name', 'Unknown Prize')}**",
                    inline=False
                )
                
                embed.add_field(
                    name="📅 Confirmed At",
                    value=f"<t:{int(datetime.now().timestamp())}:F>",
                    inline=True
                )
                
                embed.add_field(
                    name="✅ Status",
                    value="Confirmation sent to bot managers",
                    inline=True
                )
                
                # Add screenshot info if provided
                if confirmation_data.get('screenshot_url'):
                    embed.add_field(
                        name="📸 Screenshot",
                        value="Screenshot proof submitted",
                        inline=True
                    )
                    embed.set_image(url=confirmation_data['screenshot_url'])
                
                # Add notes if provided
                if confirmation_data.get('notes'):
                    embed.add_field(
                        name="📝 Notes",
                        value=confirmation_data['notes'][:100] + "..." if len(confirmation_data['notes']) > 100 else confirmation_data['notes'],
                        inline=False
                    )
                
                embed.set_footer(text="This helps us track prize delivery success!")
                
                # Disable the confirm button in the parent view
                for item in self.parent_view.children:
                    if isinstance(item, discord.ui.Button):
                        item.disabled = True
                        item.label = "Confirmed ✅"
                
                await interaction.response.edit_message(embed=embed, view=self.parent_view)
                
            else:
                await interaction.response.send_message(
                    "❌ Failed to record confirmation. Please try again or contact support.", 
                    ephemeral=True
                )
                
        except Exception as e:
            print(f"❌ Error in screenshot confirmation: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while confirming your prize. Please contact support.", 
                ephemeral=True
            )
