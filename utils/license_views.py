import discord
from discord.ext import commands
import logging
from utils.licensing import licensing_system

logger = logging.getLogger(__name__)

class LicenseActivationModal(discord.ui.Modal, title="Activate Bot License"):
    """Modal for license activation"""
    
    def __init__(self):
        super().__init__()
        
    serial_code = discord.ui.TextInput(
        label="License Serial Code",
        placeholder="Enter your CARTEL-XXXXXXXXXXXXXXX license code",
        required=True,
        max_length=22,
        min_length=22
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # Check if user has admin permissions
        if not (interaction.user.guild_permissions.administrator or interaction.user == interaction.guild.owner):
            embed = discord.Embed(
                title="❌ Permission Denied",
                description="Only server administrators or the server owner can activate licenses.",
                color=discord.Color.red()
            )
            embed.add_field(
                name="Contact",
                value="Ask a server administrator to activate the license for this server.",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        serial_code = self.serial_code.value.upper().strip()
        
        # Validate format
        if not serial_code.startswith("CARTEL-") or len(serial_code) != 22:
            embed = discord.Embed(
                title="❌ Invalid License Format",
                description="License code must be in format: CARTEL-XXXXXXXXXXXXXXX (22 characters total)",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Activate license
        result = licensing_system.activate_license(serial_code, interaction.guild.id)
        
        if result['success']:
            embed = discord.Embed(
                title="✅ License Activated Successfully",
                description=result['message'],
                color=discord.Color.green()
            )
            embed.set_thumbnail(url="https://i.ibb.co/6R0z1zr3/1-D63-D985-C434-4772-A544-ADDCE3259920-jpg-Picsart-Background-Remover.png")
            embed.add_field(
                name="Serial Code",
                value=f"`{result['serial_code']}`",
                inline=False
            )
            embed.add_field(
                name="Server",
                value=f"{interaction.guild.name}",
                inline=True
            )
            embed.add_field(
                name="Activated By",
                value=f"{interaction.user.mention}",
                inline=True
            )
            embed.set_footer(text="All bot features are now available on this server")
            
        else:
            if result['error_type'] == 'invalid_code':
                color = discord.Color.red()
                title = "❌ Invalid License Code"
            elif result['error_type'] == 'already_activated':
                color = discord.Color.orange()
                title = "⚠️ License Already Used"
            elif result['error_type'] == 'guild_already_licensed':
                color = discord.Color.yellow()
                title = "ℹ️ Server Already Licensed"
            else:
                color = discord.Color.red()
                title = "❌ Error"
            
            embed = discord.Embed(
                title=title,
                description=result['message'],
                color=color
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)

class LicensePromptView(discord.ui.View):
    """View with button to activate license"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(
        label="Activate License",
        style=discord.ButtonStyle.primary,
        emoji="🔑",
        custom_id="activate_license_button"
    )
    async def activate_license(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = LicenseActivationModal()
        await interaction.response.send_modal(modal)

class LicenseInfoView(discord.ui.View):
    """View for license information display"""
    
    def __init__(self, guild_id: int):
        super().__init__(timeout=300)
        self.guild_id = guild_id
    
    @discord.ui.button(
        label="Check License Status",
        style=discord.ButtonStyle.secondary,
        emoji="📋"
    )
    async def check_status(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        license_info = licensing_system.get_guild_license_info(self.guild_id)
        
        if license_info:
            embed = discord.Embed(
                title="✅ Active License",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Serial Code",
                value=f"`{license_info['serial_code']}`",
                inline=False
            )
            embed.add_field(
                name="Activated On",
                value=f"<t:{int(license_info['activated_at'].timestamp())}:F>",
                inline=True
            )
        else:
            embed = discord.Embed(
                title="❌ No Active License",
                description="This server does not have an active license.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)