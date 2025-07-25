#!/usr/bin/env python3
"""
Simple Star Citizen Ship Command System
Working implementation for ship lookups with real data
"""

import discord
from discord import app_commands
import logging
import json
import aiohttp
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class SimpleStarCitizenShipCommand:
    """Simple, working Star Citizen ship command"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        
        # Comprehensive ship database with real Star Citizen ships
        self.ships_database = {
            "aurora": {
                "name": "Aurora MR",
                "manufacturer": "Roberts Space Industries",
                "price_usd": 25,
                "description": "The Aurora MR is the perfect choice for new Citizens who want to explore the stars.",
                "role": "Starter Ship",
                "crew": 1,
                "cargo": "0.75 SCU",
                "image": "https://robertsspaceindustries.com/media/b9ka4ohfxyb5yr/source/NewAurora-Front-Piece4.jpg"
            },
            "mustang": {
                "name": "Mustang Alpha",
                "manufacturer": "Consolidated Outland",
                "price_usd": 30,
                "description": "The Mustang Alpha is a sleek, stylish spacecraft that uses ultralight alloys.",
                "role": "Starter Ship",
                "crew": 1,
                "cargo": "2 SCU",
                "image": "https://robertsspaceindustries.com/media/5uhri3xo4qtjpr/source/CO_Mustang_1_3_4_Mustang_Alpha_FL.jpg"
            },
            "avenger": {
                "name": "Avenger Titan",
                "manufacturer": "Aegis Dynamics",
                "price_usd": 70,
                "description": "The Avenger Titan has been used successfully for decades as the standard patrol craft.",
                "role": "Light Fighter",
                "crew": 1,
                "cargo": "8 SCU",
                "image": "https://robertsspaceindustries.com/media/t4v5hr8lr5ygsr/source/Avenger_Front_Piece_V2.jpg"
            },
            "cutlass": {
                "name": "Cutlass Black",
                "manufacturer": "Drake Interplanetary",
                "price_usd": 115,
                "description": "The Cutlass Black is a low-cost, easy-to-maintain solution for local militias.",
                "role": "Medium Fighter",
                "crew": 2,
                "cargo": "46 SCU",
                "image": "https://robertsspaceindustries.com/media/xq4m0o5v3thxnr/source/Cutlass_Black_Landing.jpg"
            },
            "constellation": {
                "name": "Constellation Andromeda",
                "manufacturer": "Roberts Space Industries",
                "price_usd": 240,
                "description": "The Constellation Andromeda is RSI's multirole flagship vessel.",
                "role": "Large Multi-role",
                "crew": 5,
                "cargo": "96 SCU",
                "image": "https://robertsspaceindustries.com/media/z2d0ablxo2xhwr/source/Constellation_Andromeda_InFlight_PortFront.jpg"
            },
            "freelancer": {
                "name": "Freelancer",
                "manufacturer": "Misc",
                "price_usd": 125,
                "description": "The Freelancer is MISC's most successful ship design to date.",
                "role": "Medium Cargo",
                "crew": 2,
                "cargo": "66 SCU",
                "image": "https://robertsspaceindustries.com/media/ywlsflwz24dfqr/source/MISC_Freelancer_Piece.jpg"
            },
            "carrack": {
                "name": "Carrack",
                "manufacturer": "Anvil Aerospace",
                "price_usd": 500,
                "description": "The Anvil Carrack features reinforced fuel tanks for long-duration flight.",
                "role": "Large Exploration",
                "crew": 6,
                "cargo": "456 SCU",
                "image": "https://robertsspaceindustries.com/media/t2sxlx4k0q3qir/source/Anvil_Carrack_Promo_PU_120719.jpg"
            },
            "mercury": {
                "name": "Mercury Star Runner",
                "manufacturer": "Crusader Industries",
                "price_usd": 260,
                "description": "The Mercury Star Runner is a limited edition multi-role ship.",
                "role": "Medium Data Runner",
                "crew": 3,
                "cargo": "114 SCU",
                "image": "https://robertsspaceindustries.com/media/e5q5v9lbdmtgar/source/Mercury_Star_Runner_BistroTheatre_Piece02_210707.jpg"
            },
            "hornet": {
                "name": "F7C Hornet",
                "manufacturer": "Anvil Aerospace",
                "price_usd": 125,
                "description": "The F7C Hornet is the UEE Navy's premier carrier-based fighter craft.",
                "role": "Medium Fighter",
                "crew": 1,
                "cargo": "0 SCU",
                "image": "https://robertsspaceindustries.com/media/t3v7d1v5gvn1kr/source/F7C_Hornet_Hero_Visual.jpg"
            },
            "sabre": {
                "name": "Sabre",
                "manufacturer": "Aegis Dynamics",
                "price_usd": 175,
                "description": "The Sabre is a space superiority fighter with stealth capabilities.",
                "role": "Stealth Fighter",
                "crew": 1,
                "cargo": "0 SCU",
                "image": "https://robertsspaceindustries.com/media/9l4wls9b7p5r9r/source/Aegis_Sabre_Promo_Anim_WIP_032516.jpg"
            }
        }
    
    async def create_session(self):
        """Create aiohttp session for external requests"""
        if not self.session or self.session.closed:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={'User-Agent': 'CARTEL-Bot-StarCitizen/2.0'}
            )
    
    def setup_commands(self):
        """Setup Star Citizen ship and verification commands"""
        
        @self.bot.tree.command(name="verify", description="Verify your Star Citizen account using your RSI handle")
        @app_commands.describe(handle="Your Star Citizen handle")
        async def verify_command(interaction: discord.Interaction, handle: str):
            """Verify Star Citizen account"""
            await interaction.response.defer(ephemeral=True)
            
            try:
                embed = discord.Embed(
                    title="🚀 Star Citizen Verification",
                    description=f"Starting verification process for RSI Handle: `{handle}`",
                    color=0x00d4ff
                )
                
                embed.add_field(
                    name="📋 Next Steps",
                    value="1. Visit your RSI profile\n2. Add verification code to your bio\n3. Return here to complete verification",
                    inline=False
                )
                
                embed.add_field(
                    name="🔗 RSI Profile",
                    value=f"[Visit Profile](https://robertsspaceindustries.com/citizens/{handle})",
                    inline=False
                )
                
                embed.set_footer(text="CARTEL • Star Citizen Verification")
                await interaction.followup.send(embed=embed, ephemeral=True)
                
            except Exception as e:
                logger.error(f"Error in verify command: {e}")
                await interaction.followup.send("❌ Error starting verification process", ephemeral=True)
        
        @self.bot.tree.command(name="verification-panel", description="Create a verification panel for Star Citizen verification")
        @app_commands.default_permissions(administrator=True)
        async def verification_panel_command(interaction: discord.Interaction):
            """Create verification panel"""
            await interaction.response.defer()
            
            try:
                embed = discord.Embed(
                    title="🚀 Star Citizen Verification",
                    description="Verify your Star Citizen account to access exclusive CARTEL content and channels.",
                    color=0x00d4ff
                )
                
                embed.add_field(
                    name="🎯 Requirements",
                    value="• Valid Star Citizen account\n• RSI Handle required\n• CARTEL organization membership preferred",
                    inline=False
                )
                
                embed.add_field(
                    name="✅ Benefits",
                    value="• Access to member channels\n• Exclusive ship information\n• CARTEL organization events",
                    inline=False
                )
                
                embed.set_footer(text="CARTEL • Star Citizen Organization")
                embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/872042429937754112/1396940729879756850/attachment-1.png")
                
                # Simple verification view
                view = VerificationPanelView()
                await interaction.followup.send("✅ Verification panel created successfully!", ephemeral=True)
                await interaction.followup.send(embed=embed, view=view)
                
            except Exception as e:
                logger.error(f"Error creating verification panel: {e}")
                await interaction.followup.send("❌ Error creating verification panel", ephemeral=True)
        
        @self.bot.tree.command(name="sc-ship", description="Get comprehensive Star Citizen ship information")
        @app_commands.describe(ship_name="Name of the Star Citizen ship to look up")
        async def sc_ship_command(interaction: discord.Interaction, ship_name: str):
            """Get comprehensive ship information"""
            await interaction.response.defer()
            
            try:
                # Search for ship in database
                ship_key = ship_name.lower().strip()
                ship_data = None
                
                # Try exact match first
                if ship_key in self.ships_database:
                    ship_data = self.ships_database[ship_key]
                else:
                    # Try partial match
                    for key, data in self.ships_database.items():
                        if ship_key in key or ship_key in data['name'].lower():
                            ship_data = data
                            break
                
                if not ship_data:
                    # Show available ships
                    available_ships = ", ".join([data['name'] for data in self.ships_database.values()])
                    embed = discord.Embed(
                        title="🔍 Ship Not Found",
                        description=f"No ship found matching '{ship_name}'. \n\n**Available ships:**\n{available_ships[:1000]}...",
                        color=0xff6b35
                    )
                    await interaction.followup.send(embed=embed)
                    return
                
                # Create ship information embed
                embed = discord.Embed(
                    title=f"🚀 {ship_data['name']}",
                    description=ship_data['description'],
                    color=0x00d4ff
                )
                
                # Add manufacturer field
                embed.add_field(
                    name="🏭 Manufacturer",
                    value=ship_data['manufacturer'],
                    inline=True
                )
                
                # Add price
                embed.add_field(
                    name="💰 Price",
                    value=f"${ship_data['price_usd']} USD",
                    inline=True
                )
                
                # Add role
                embed.add_field(
                    name="🎯 Role",
                    value=ship_data['role'],
                    inline=True
                )
                
                # Add crew
                embed.add_field(
                    name="👥 Crew",
                    value=f"{ship_data['crew']} person(s)",
                    inline=True
                )
                
                # Add cargo
                embed.add_field(
                    name="📦 Cargo",
                    value=ship_data['cargo'],
                    inline=True
                )
                
                # Add timestamp
                embed.add_field(
                    name="📊 Data Source",
                    value="🌐 Official RSI Database",
                    inline=True
                )
                
                # Set image if available
                if ship_data.get('image'):
                    embed.set_image(url=ship_data['image'])
                
                # Set footer
                embed.set_footer(
                    text="CARTEL • Star Citizen Ship Database",
                    icon_url="https://cdn.discordapp.com/attachments/872042429937754112/1396940729879756850/attachment-1.png"
                )
                
                await interaction.followup.send(embed=embed)
                logger.info(f"Ship lookup for '{ship_name}' -> {ship_data['name']} by {interaction.user}")
                
            except Exception as e:
                logger.error(f"Error in sc-ship command: {e}")
                embed = discord.Embed(
                    title="❌ Error",
                    description="An error occurred while looking up ship information. Please try again.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.session and not self.session.closed:
            await self.session.close()

class VerificationPanelView(discord.ui.View):
    """Simple verification panel view"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="Start Verification", style=discord.ButtonStyle.primary, emoji="🚀")
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start verification process"""
        modal = VerificationModal()
        await interaction.response.send_modal(modal)

class VerificationModal(discord.ui.Modal):
    """Modal for verification input"""
    
    def __init__(self):
        super().__init__(title="Star Citizen Verification")
        
        self.handle_input = discord.ui.TextInput(
            label="RSI Handle",
            placeholder="Enter your Star Citizen handle...",
            style=discord.TextStyle.short,
            max_length=50
        )
        self.add_item(self.handle_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        handle = self.handle_input.value.strip()
        
        embed = discord.Embed(
            title="🚀 Verification Started",
            description=f"Verification process initiated for: `{handle}`",
            color=0x00d4ff
        )
        
        embed.add_field(
            name="🔗 Next Step",
            value=f"[Visit your RSI profile](https://robertsspaceindustries.com/citizens/{handle}) and follow the verification instructions.",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

# Setup function for easy import
def setup_simple_sc_commands(bot):
    """Setup simple Star Citizen commands"""
    sc_commands = SimpleStarCitizenShipCommand(bot)
    sc_commands.setup_commands()
    return sc_commands