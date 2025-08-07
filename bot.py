import discord
from discord.ext import commands
from discord import app_commands
import os
import asyncio
import random
import string
from typing import Optional
from dotenv import load_dotenv

# Import all the working systems
from utils.working_sc_verification import WorkingSCVerifier, VerificationDatabase
from utils.lootbox_system import LootboxSystem
from utils.animation_themes import AnimationThemeManager
from utils.lootbox_commands import LootboxCommands
from utils.animation_theme_commands import AnimationThemeCommands

load_dotenv()

# Bot setup with all intents needed
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

# Initialize all systems
sc_verifier = WorkingSCVerifier()
verification_db = VerificationDatabase()
lootbox_system = LootboxSystem(bot)
theme_manager = AnimationThemeManager()
lootbox_commands = LootboxCommands(bot)
theme_commands = AnimationThemeCommands(bot)

@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is in {len(bot.guilds)} guilds')
    
    # Set custom status and DND (red) status
    try:
        activity = discord.CustomActivity(name="discord.gg/cartel")
        await bot.change_presence(
            status=discord.Status.dnd,  # DND = red status
            activity=activity
        )
        print("✅ Set bot status to DND with 'discord.gg/cartel'")
    except Exception as e:
        print(f"❌ Failed to set bot status: {e}")
    
    # Sync commands
    try:
        synced = await bot.tree.sync()
        print(f"✅ Synced {len(synced)} commands")
    except Exception as e:
        print(f"❌ Failed to sync commands: {e}")

# Basic ping command
@bot.tree.command(name="ping", description="Check if the bot is responsive")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong! Bot is working.")

# Star Citizen verification command
@bot.tree.command(name="verify", description="Verify your Star Citizen account")
@app_commands.describe(rsi_handle="Your RSI handle (username)")
async def verify_sc(interaction: discord.Interaction, rsi_handle: str):
    """Star Citizen verification with working buttons"""
    await interaction.response.defer()
    
    try:
        # Clean up handle
        rsi_handle = rsi_handle.strip()
        
        # Validate RSI handle exists
        is_valid = await sc_verifier.validate_rsi_handle(rsi_handle)
        if not is_valid:
            embed = discord.Embed(
                title="❌ Invalid RSI Handle",
                description=f"The RSI handle `{rsi_handle}` was not found. Please check spelling and try again.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Generate verification code
        verification_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        
        # Store verification attempt
        verification_db.store_verification(interaction.user.id, rsi_handle, verification_code)
        
        # Create verification embed
        embed = discord.Embed(
            title="🚀 Star Citizen Verification",
            description=f"**RSI Handle:** {rsi_handle}\n\n**Step 1:** Add this verification code to your RSI profile bio:\n```{verification_code}```\n\n**Step 2:** Click the button below to complete verification.",
            color=0x00bfff
        )
        embed.add_field(
            name="📍 Where to add the code:",
            value="Go to your [RSI Profile](https://robertsspaceindustries.com/account/settings) → Edit Profile → Add the code to your Bio section",
            inline=False
        )
        
        # Create working verification view
        view = WorkingVerificationView(rsi_handle, verification_code, interaction.user.id)
        
        await interaction.followup.send(embed=embed, view=view)
        
    except Exception as e:
        print(f"Verification error: {e}")
        await interaction.followup.send(f"❌ Verification system error: {str(e)}", ephemeral=True)

# Lootbox command with working system
@bot.tree.command(name="lootbox", description="Open lootboxes and manage prizes")
@app_commands.describe(
    action="What to do with lootboxes",
    lootbox_name="Name of the lootbox (for opening)"
)
@app_commands.choices(action=[
    app_commands.Choice(name="Open", value="open"),
    app_commands.Choice(name="List Available", value="list"),
    app_commands.Choice(name="View History", value="history"),
    app_commands.Choice(name="Manage", value="manage"),
    app_commands.Choice(name="Prize Cards", value="cards"),
    app_commands.Choice(name="Prize Delivery", value="delivery")
])
async def lootbox_cmd(interaction: discord.Interaction, action: str, lootbox_name: Optional[str] = None):
    """Working lootbox system"""
    await lootbox_commands.lootbox(interaction, action, lootbox_name)

# Theme command
@bot.tree.command(name="theme", description="Manage lootbox animation themes")
@app_commands.describe(
    action="Theme action to perform",
    theme_name="Name of the theme",
    background_image="URL to background image (for add)",
    overlay_opacity="Overlay opacity 0.0-1.0 (for add)"
)
@app_commands.choices(action=[
    app_commands.Choice(name="List Themes", value="list"),
    app_commands.Choice(name="Add Theme", value="add"),
    app_commands.Choice(name="Remove Theme", value="remove"),
    app_commands.Choice(name="Set Active", value="set")
])
async def theme_cmd(interaction: discord.Interaction, action: str, theme_name: Optional[str] = None, 
                   background_image: Optional[str] = None, overlay_opacity: Optional[float] = 0.7):
    """Working theme system"""
    if action == "add":
        await theme_commands.add_animation_theme(interaction, theme_name, background_image, overlay_opacity)
    elif action == "remove":
        await theme_commands.remove_animation_theme(interaction, theme_name)
    elif action == "list":
        await theme_commands.list_animation_themes(interaction)
    elif action == "set":
        await theme_commands.set_active_theme(interaction, theme_name)

# Working Verification View with proper error handling
class WorkingVerificationView(discord.ui.View):
    def __init__(self, rsi_handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=600)  # 10 minute timeout
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.user_id = user_id
    
    @discord.ui.button(label="Complete Verification", style=discord.ButtonStyle.green, emoji="✅")
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Only allow the original user to verify
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ This verification is not for you.", ephemeral=True)
            return
        
        await interaction.response.defer()
        
        try:
            # Check if verification code is in RSI profile
            code_found = await sc_verifier.check_verification_code(self.rsi_handle, self.verification_code)
            
            if code_found:
                # Verification successful
                embed = discord.Embed(
                    title="✅ Verification Complete!",
                    description=f"Successfully verified RSI handle: **{self.rsi_handle}**\n\nYou can now remove the verification code from your profile.",
                    color=0x00ff00
                )
                
                # Add verified role if it exists
                if interaction.guild:
                    verified_role = discord.utils.get(interaction.guild.roles, name="Verified")
                    if verified_role and verified_role not in interaction.user.roles:
                        try:
                            await interaction.user.add_roles(verified_role)
                            embed.add_field(name="Role Added", value=f"You've been given the {verified_role.mention} role!", inline=False)
                        except discord.Forbidden:
                            embed.add_field(name="Note", value="Could not add verified role (insufficient permissions)", inline=False)
                
                # Disable the button
                button.disabled = True
                button.label = "Verified ✅"
                
                await interaction.followup.send(embed=embed)
                await interaction.edit_original_response(view=self)
                
            else:
                # Code not found
                embed = discord.Embed(
                    title="❌ Verification Code Not Found",
                    description=f"The verification code `{self.verification_code}` was not found in your RSI profile bio.\n\n**Please ensure:**\n• You added the code to your profile bio\n• You saved your profile changes\n• Wait a few minutes for changes to take effect",
                    color=0xff0000
                )
                embed.add_field(
                    name="Need help?",
                    value="Make sure you're editing the correct profile at: https://robertsspaceindustries.com/account/settings",
                    inline=False
                )
                
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            print(f"Verification button error: {e}")
            await interaction.followup.send(f"❌ Verification error: {str(e)}", ephemeral=True)
    
    async def on_timeout(self):
        # Disable all buttons when timeout
        for item in self.children:
            item.disabled = True

# Send verification message command
@bot.tree.command(name="send_verification", description="Send verification message to a channel")
@app_commands.describe(channel_id="Channel ID to send verification message to")
async def send_verification(interaction: discord.Interaction, channel_id: str):
    """Send verification message to specified channel"""
    # Check permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
        return
    
    await interaction.response.defer()
    
    try:
        channel = bot.get_channel(int(channel_id))
        if not channel:
            await interaction.followup.send("❌ Channel not found.", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🚀 Star Citizen Verification",
            description="Verify your Star Citizen account to gain access to exclusive channels and features.\n\nUse `/verify <your-rsi-handle>` to start the verification process.",
            color=0x00bfff
        )
        embed.add_field(
            name="How it works:",
            value="1. Use the `/verify` command with your RSI handle\n2. Add the verification code to your RSI profile bio\n3. Click the verification button\n4. Get verified and access exclusive content!",
            inline=False
        )
        embed.set_footer(text="CARTEL • Star Citizen Community")
        
        await channel.send(embed=embed)
        await interaction.followup.send(f"✅ Verification message sent to {channel.mention}", ephemeral=True)
        
    except ValueError:
        await interaction.followup.send("❌ Invalid channel ID format.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)

# Run the bot
if __name__ == "__main__":
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN or DISCORD_BOT_TOKEN not found in environment variables")
        exit(1)

    try:
        bot.run(token)
    except Exception as e:
        print(f"❌ Error starting bot: {e}")