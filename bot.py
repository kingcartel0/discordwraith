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

# Import crypto views
from utils.crypto_wallet_views import WalletDashboardView
from utils.crypto_gifting_views import GiftConfirmationView
from utils.crypto_gift_drop_views import GiftDropClaimView

# SCBot verification system
class SCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view

    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="🔗", custom_id="scbot_connect")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"🔗 SCBot Connect button clicked by {interaction.user} ({interaction.user.id})")
        await interaction.response.send_modal(SCBotModal())

class SCBotModal(discord.ui.Modal, title="Connect to Star Citizen"):
    def __init__(self):
        super().__init__()

    rsi_handle = discord.ui.TextInput(
        label="Star Citizen Handle",
        placeholder="Enter your RSI handle",
        required=True,
        max_length=50
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        try:
            handle = self.rsi_handle.value.strip()

            # Create verification instructions embed
            embed = discord.Embed(
                title="🚀 Verification Instructions",
                description=f"To verify your Star Citizen account **{handle}**, please use the main verification system.",
                color=0x5865F2
            )

            embed.add_field(
                name="📋 Next Steps",
                value="• Use `/verify` command in this server\n• Follow the verification prompts\n• Complete RSI profile verification",
                inline=False
            )

            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            print(f"Error in SCBot modal submit: {e}")
            error_embed = discord.Embed(
                title="❌ Error",
                description="Please try again or use the `/verify` command.",
                color=0xff4444
            )
            await interaction.followup.send(embed=error_embed, ephemeral=True)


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

    # Add persistent views for buttons
    bot.add_view(SCBotVerificationView())
    print("✅ Added persistent SCBot verification view")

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

# Remove duplicate - using the one below

# Remove duplicate theme command - using add-animation-theme below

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
                    member = interaction.guild.get_member(interaction.user.id)
                    if verified_role and member and verified_role not in member.roles:
                        try:
                            await member.add_roles(verified_role)
                            embed.add_field(name="Role Added", value=f"You've been given the {verified_role.mention} role!", inline=False)
                        except discord.Forbidden:
                            embed.add_field(name="Note", value="Could not add verified role (insufficient permissions)", inline=False)

                # Disable the button
                for item in self.children:
                    if isinstance(item, discord.ui.Button):
                        item.disabled = True
                        item.label = "Verified ✅"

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
            if isinstance(item, discord.ui.Button):
                item.disabled = True

# SCBot-style verification view with direct button
class SCBotModal(discord.ui.Modal, title="Star Citizen Verification"):
    """Modal for RSI handle input"""

    def __init__(self):
        super().__init__(timeout=300)  # 5 minutes

    rsi_handle = discord.ui.TextInput(
        label="RSI Handle",
        placeholder="Enter your RSI handle (e.g. John_Doe)",
        max_length=50,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        """Handle RSI handle submission"""
        handle = self.rsi_handle.value.strip()

        if not handle:
            embed = discord.Embed(
                title="❌ Invalid Handle",
                description="Please enter a valid RSI handle.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Defer the response since verification may take time
        await interaction.response.defer(ephemeral=True)

        try:
            # Import the verification system
            from utils.working_sc_verification import WorkingSCVerifier

            verifier = WorkingSCVerifier()

            # Validate the RSI handle first
            if not await verifier.validate_rsi_handle(handle):
                embed = discord.Embed(
                    title="❌ Handle Not Found",
                    description=f"RSI handle `{handle}` was not found. Please check the spelling and try again.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                await verifier.close()
                return

            # Get profile data
            profile_data = await verifier.get_profile_data(handle)
            if not profile_data:
                embed = discord.Embed(
                    title="❌ Profile Error",
                    description=f"Could not retrieve profile data for `{handle}`. Please try again later.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                await verifier.close()
                return

            # Generate verification code
            verification_code = "SCVER-" + ''.join(random.choices(string.ascii_lowercase + string.digits, k=32))

            # Store verification attempt
            from utils.working_sc_verification import VerificationDatabase
            db = VerificationDatabase()
            db.store_verification(interaction.user.id, handle, verification_code)

            # First show the verification code step
            code_embed = discord.Embed(
                title="Add the following text to your Star Citizen bio and click verify:",
                description=f"`{verification_code}`\n\nNach erfolgreicher Verifizierung kannst du den Text wieder entfernen.",
                color=0x5865F2
            )

            verify_view = VerificationStepView(handle, verification_code, interaction.user.id)
            await interaction.followup.send(embed=code_embed, view=verify_view, ephemeral=True)

            await verifier.close()

        except Exception as e:
            embed = discord.Embed(
                title="❌ System Error",
                description="Verification system temporarily unavailable. Please try again later.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            print(f"SCBot verification error: {e}")

class VerificationStepView(discord.ui.View):
    def __init__(self, handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=300)  # 5 minutes
        self.handle = handle
        self.verification_code = verification_code
        self.user_id = user_id

    @discord.ui.button(label="Verify", style=discord.ButtonStyle.primary)
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)

        try:
            from utils.working_sc_verification import WorkingSCVerifier

            verifier = WorkingSCVerifier()

            # Check if verification code is in the profile bio
            if await verifier.check_verification_code(self.handle, self.verification_code):
                # Get profile data for confirmation
                profile_data = await verifier.get_profile_data(self.handle)

                # Show profile confirmation like SCBot
                confirm_embed = discord.Embed(
                    title="Do you want to link to this Star Citizen account?",
                    color=0x5865F2
                )

                # Add profile info
                profile_info = f"**Handle name** {self.handle}\n"
                if profile_data and profile_data.get('enlisted'):
                    profile_info += f"**Enlisted** {profile_data['enlisted']}\n"

                confirm_embed.add_field(
                    name="join discord.gg/cartel",
                    value=profile_info,
                    inline=False
                )

                # Add profile confirmation buttons
                confirm_view = ProfileConfirmationView(self.handle, self.verification_code, self.user_id)
                await interaction.followup.send(embed=confirm_embed, view=confirm_view, ephemeral=True)

            else:
                embed = discord.Embed(
                    title="❌ Verification Code Not Found",
                    description=f"The verification code was not found in your RSI profile bio.\n\nMake sure you added:\n`{self.verification_code}`\n\nto your Star Citizen profile bio and try again.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)

            await verifier.close()

        except Exception as e:
            embed = discord.Embed(
                title="❌ Verification Error",
                description="An error occurred during verification. Please try again.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            print(f"Verification error: {e}")

class ProfileConfirmationView(discord.ui.View):
    def __init__(self, handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=300)
        self.handle = handle
        self.verification_code = verification_code
        self.user_id = user_id

    @discord.ui.button(label="Yes", style=discord.ButtonStyle.success)
    async def yes_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)

        try:
            # Complete the verification process
            from utils.working_sc_verification import VerificationDatabase

            db = VerificationDatabase()
            if db.complete_verification(self.user_id, self.handle):
                embed = discord.Embed(
                    title="✅ Verification Complete!",
                    description=f"Successfully verified RSI handle: **{self.handle}**\n\nYou can now remove the verification code from your RSI profile bio.",
                    color=0x00ff00
                )

                # Apply verification role if configured
                guild_id = interaction.guild.id if interaction.guild else None
                if guild_id:
                    verification_role_id = db.get_guild_verification_role(guild_id)
                    if verification_role_id and interaction.guild:
                        role = interaction.guild.get_role(verification_role_id)
                        if role:
                            try:
                                await interaction.user.add_roles(role)
                                embed.add_field(
                                    name="Role Added",
                                    value=f"You have been given the {role.mention} role!",
                                    inline=False
                                )
                            except discord.Forbidden:
                                embed.add_field(
                                    name="Note",
                                    value="Could not automatically assign verification role. Please contact an administrator.",
                                    inline=False
                                )

            else:
                embed = discord.Embed(
                    title="❌ Verification Failed",
                    description="Could not complete verification. Please try again.",
                    color=0xff0000
                )

            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description="An error occurred completing verification.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            print(f"Verification completion error: {e}")

    @discord.ui.button(label="No", style=discord.ButtonStyle.danger)
    async def no_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="Verification Cancelled",
            description="Star Citizen verification has been cancelled.",
            color=0xff9900
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

class SCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view

    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="🔗", custom_id="sc_connect_button")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"🔗 Connect button clicked by {interaction.user} ({interaction.user.id})")
        await interaction.response.send_modal(SCBotModal())

class SCBotModal(discord.ui.Modal, title="Connect to Star Citizen"):
    def __init__(self):
        super().__init__()

    rsi_handle = discord.ui.TextInput(
        label="Star Citizen Handle",
        placeholder="dreadxvii",
        required=True,
        max_length=50
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        try:
            handle = self.rsi_handle.value.strip()
            print(f"📝 Modal submitted with handle: {handle} by {interaction.user}")

            # Validate RSI handle exists
            is_valid = await sc_verifier.validate_rsi_handle(handle)
            print(f"✅ Handle validation result: {is_valid}")
            if not is_valid:
                # SCBot style error message
                embed = discord.Embed(
                    description="The Star Citizen account could not verified.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            # Get profile data for organization info
            profile_data = await sc_verifier.get_profile_data(handle)

            # Generate SCBot-style verification code
            import hashlib
            unique_string = f"{interaction.user.id}{handle}{random.randint(1000, 9999)}"
            hash_part = hashlib.md5(unique_string.encode()).hexdigest()
            verification_code = f"SCVER-{hash_part}"

            # Store verification attempt
            verification_db.store_verification(interaction.user.id, handle, verification_code)

            # Create CARTEL welcome embed
            embed = discord.Embed(
                title="⭐ Welcome to CARTEL!",
                description="Thank you for your interest in joining our Star Citizen organization.",
                color=0x5865F2
            )

            # Add what you need to do section
            embed.add_field(
                name="📋 What You Need to Do:",
                value=(
                    "• [Open a ticket](https://discord.com/channels/872042429472178208/1361274301654761623/1400156863336812585) in this server to request access.\n"
                    "• Read and understand all of our rules before applying.\n"
                    "• Visit our website: [joincartel.org](https://joincartel.org/)\n"
                    "• Review our membership requirements.\n"
                    "• Submit your application through the official channels."
                ),
                inline=False
            )

            # Add contact information
            embed.add_field(
                name="📞 Need Help?",
                value=(
                    "Email: w@joincartel.org\n"
                    "Discord: Use the [ticket system](https://discord.com/channels/872042429472178208/1361274301654761623) for any questions or contact."
                ),
                inline=False
            )

            # Create the verification instructions exactly like SCBot
            verification_embed = discord.Embed(
                description=f"Add the following text to your Star Citizen bio and click verify:\n\n{verification_code}\n\nNach erfolgreicher Verifizierung kannst du den Text wieder entfernen.",
                color=0x2b2d31
            )

            # Create verify button view
            view = SCBotVerifyView(handle, verification_code, interaction.user.id)

            await interaction.followup.send(embeds=[embed, verification_embed], view=view, ephemeral=True)

        except Exception as e:
            print(f"Modal submission error: {e}")
            embed = discord.Embed(
                description="The Star Citizen account could not verified.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class SCBotVerifyView(discord.ui.View):
    def __init__(self, rsi_handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=600)  # 10 minute timeout
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.user_id = user_id

    @discord.ui.button(label="Verify", style=discord.ButtonStyle.primary)
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This verification is not for you.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        print(f"🔍 Verify button clicked by {interaction.user} for handle: {self.rsi_handle}")

        try:
            # Check if verification code is in RSI profile
            code_found = await sc_verifier.check_verification_code(self.rsi_handle, self.verification_code)
            print(f"🔍 Verification code found in profile: {code_found}")

            if code_found:
                # Get RSI profile data for confirmation embed
                profile_data = await sc_verifier.get_profile_data(self.rsi_handle)

                # Create SCBot-style confirmation embed
                embed = discord.Embed(
                    description="Do you want to link to this Star Citizen account?",
                    color=0x2b2d31
                )

                # Add profile info field exactly like SCBot
                profile_info = f"**join discord.gg/cartel**\n\n**Handle name** **Enlisted**\n{self.rsi_handle}     2021-11-14"

                embed.add_field(name="", value=profile_info, inline=False)

                # Set profile image if available
                if profile_data and 'avatar_url' in profile_data:
                    embed.set_thumbnail(url=profile_data['avatar_url'])
                else:
                    # Use a default Star Citizen avatar
                    embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/872042429472178208/1383191739010908270/star_citizen_avatar.png")

                # Create Yes/No view
                view = SCBotConfirmView(self.rsi_handle, self.user_id)

                await interaction.followup.send(embed=embed, view=view, ephemeral=True)

            else:
                # Code not found - SCBot style error
                embed = discord.Embed(
                    description="The Star Citizen account could not verified.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            print(f"SCBot verification error: {e}")
            embed = discord.Embed(
                description="The Star Citizen account could not verified.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

class SCBotConfirmView(discord.ui.View):
    def __init__(self, rsi_handle: str, user_id: int):
        super().__init__(timeout=300)
        self.rsi_handle = rsi_handle
        self.user_id = user_id

    @discord.ui.button(label="Yes", style=discord.ButtonStyle.success)
    async def confirm_yes(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This verification is not for you.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)

        try:
            # Add verified role
            if interaction.guild:
                verified_role = discord.utils.get(interaction.guild.roles, name="Verified")
                if not verified_role:
                    verified_role = discord.utils.get(interaction.guild.roles, name="SC Member")
                if not verified_role:
                    verified_role = discord.utils.get(interaction.guild.roles, name="Star Citizen")

                if verified_role and verified_role not in interaction.user.roles:
                    try:
                        await interaction.user.add_roles(verified_role)
                    except discord.Forbidden:
                        pass

            # Update nickname with RSI handle if possible
            try:
                current_nick = interaction.user.display_name
                if not current_nick.endswith(f"[{self.rsi_handle}]"):
                    new_nick = f"{current_nick} [{self.rsi_handle}]"
                    if len(new_nick) <= 32:  # Discord nickname limit
                        await interaction.user.edit(nick=new_nick)
            except discord.Forbidden:
                pass

            # Success message
            embed = discord.Embed(
                description="✅ **Verification successful!**\n\nYour Star Citizen account has been linked. You can now remove the verification code from your bio.",
                color=0x57F287
            )

            # Disable all buttons
            for item in self.children:
                if isinstance(item, discord.ui.Button):
                    item.disabled = True

            await interaction.followup.send(embed=embed, ephemeral=True)
            await interaction.edit_original_response(view=self)

        except Exception as e:
            print(f"Confirmation error: {e}")
            embed = discord.Embed(
                description="An error occurred during verification.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @discord.ui.button(label="No", style=discord.ButtonStyle.danger)
    async def confirm_no(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This verification is not for you.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)

        # Disable all buttons
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True

        embed = discord.Embed(
            description="Verification cancelled.",
            color=0x2b2d31
        )

        await interaction.followup.send(embed=embed, ephemeral=True)
        await interaction.edit_original_response(view=self)

    async def on_timeout(self):
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True

# Remove old CompleteVerificationView - replaced with SCBot style

# Send SCBot-style verification message command
@bot.tree.command(name="send_verification", description="Send SCBot-style verification message to a channel")
@app_commands.describe(channel_id="Channel ID to send verification message to")
async def send_verification(interaction: discord.Interaction, channel_id: str):
    """Send SCBot-style verification message to specified channel"""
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

        # Create SCBot-style verification embed - simple and clean
        embed = discord.Embed(color=0x1e40af)
        embed.add_field(
            name="CARTEL",
            value="Exploration.",
            inline=False
        )

        # Send with persistent verification button
        view = SCBotVerificationView()
        if hasattr(channel, 'send'):
            await channel.send(embed=embed, view=view)
            channel_name = getattr(channel, 'mention', f"#{getattr(channel, 'name', 'unknown')}")
            await interaction.followup.send(f"✅ SCBot-style verification message sent to {channel_name}", ephemeral=True)
        else:
            await interaction.followup.send("❌ Invalid channel type - cannot send messages.", ephemeral=True)

    except ValueError:
        await interaction.followup.send("❌ Invalid channel ID format.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)

# Lootbox system with all subcommands working
@bot.tree.command(name="lootbox", description="🎁 Advanced lootbox system")
@app_commands.describe(
    action="Choose what to do with lootboxes",
    lootbox_name="Specific lootbox to open (optional)",
    amount="Number of boxes to open (1-10)"
)
@app_commands.choices(action=[
    app_commands.Choice(name="🎁 Open Lootbox", value="open"),
    app_commands.Choice(name="📋 View Available", value="view_available"),
    app_commands.Choice(name="⚙️ Prize Management", value="prize_management"),
    app_commands.Choice(name="📊 View History", value="history"),
    app_commands.Choice(name="🎨 Prize Gallery", value="gallery"),
    app_commands.Choice(name="🎴 Prize Cards", value="cards"),
    app_commands.Choice(name="📬 Prize Delivery", value="delivery")
])
async def lootbox_command(interaction: discord.Interaction, action: app_commands.Choice[str], lootbox_name: str = None, amount: int = 1):
    """Advanced lootbox system with all features working"""
    try:
        if action.value == "open":
            await lootbox_commands.handle_lootbox_open(interaction, lootbox_name, amount)
        elif action.value == "view_available":
            await lootbox_commands.handle_view_available(interaction)
        elif action.value == "prize_management":
            member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
            if not member or not member.guild_permissions.administrator:
                await interaction.response.send_message("❌ Administrator permissions required.", ephemeral=True)
                return
            await lootbox_commands.handle_prize_management(interaction)
        elif action.value == "history":
            await lootbox_commands.handle_view_history(interaction)
        elif action.value == "gallery":
            await lootbox_commands.handle_prize_gallery(interaction)
        elif action.value == "cards":
            await lootbox_commands.handle_prize_cards(interaction)
        elif action.value == "delivery":
            await lootbox_commands.handle_prize_delivery(interaction)
        else:
            await interaction.response.send_message("❌ Invalid action selected.", ephemeral=True)
    except Exception as e:
        print(f"Lootbox command error: {e}")
        if not interaction.response.is_done():
            await interaction.response.send_message("❌ Lootbox system error. Please try again.", ephemeral=True)
        else:
            await interaction.followup.send("❌ Lootbox system error. Please try again.", ephemeral=True)

# Complete SCBot verification command suite
@bot.tree.command(name="setorg", description="Set organization role for verification system")
@app_commands.describe(
    organization="Organization name to set as default",
    role="Role to assign to org members"
)
async def setorg_command(interaction: discord.Interaction, organization: str, role: discord.Role = None):
    """Set organization and role for SCBot verification system"""
    member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
    if not member or not member.guild_permissions.administrator:
        await interaction.response.send_message("❌ Administrator permissions required.", ephemeral=True)
        return

    if not interaction.guild:
        await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
        return

    try:
        # Store organization settings
        verification_db.set_guild_organization(interaction.guild.id, organization, role.id if role else None)

        embed = discord.Embed(
            title="✅ Organization Settings Updated",
            description=f"**Organization:** {organization}\n**Role:** {role.mention if role else 'None'}",
            color=0x00ff00
        )
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        print(f"Setorg error: {e}")
        await interaction.response.send_message("❌ Error updating organization settings.", ephemeral=True)

@bot.tree.command(name="setrole", description="Set verification role for Star Citizen members")
@app_commands.describe(role="Role to assign when users verify")
async def setrole_command(interaction: discord.Interaction, role: discord.Role):
    """Set role for verified Star Citizen members"""
    member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
    if not member or not member.guild_permissions.administrator:
        await interaction.response.send_message("❌ Administrator permissions required.", ephemeral=True)
        return

    if not interaction.guild:
        await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
        return

    try:
        verification_db.set_guild_verification_role(interaction.guild.id, role.id)

        embed = discord.Embed(
            title="✅ Verification Role Set",
            description=f"Verified Star Citizen members will receive {role.mention}",
            color=0x00ff00
        )
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        print(f"Setrole error: {e}")
        await interaction.response.send_message("❌ Error setting verification role.", ephemeral=True)

@bot.tree.command(name="force-nickname", description="Force nickname format for verified users")
@app_commands.describe(
    enabled="Enable/disable forced nicknames",
    format="Nickname format (use {username} and {rsi_handle})"
)
async def force_nickname_command(interaction: discord.Interaction, enabled: bool, format: str = "{username} [{rsi_handle}]"):
    """Configure forced nickname settings"""
    member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
    if not member or not member.guild_permissions.administrator:
        await interaction.response.send_message("❌ Administrator permissions required.", ephemeral=True)
        return

    if not interaction.guild:
        await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
        return

    try:
        verification_db.set_forced_nickname_settings(interaction.guild.id, enabled, format)

        status = "enabled" if enabled else "disabled"
        embed = discord.Embed(
            title=f"✅ Forced Nicknames {status.title()}",
            description=f"**Status:** {status.title()}\n**Format:** `{format}`" if enabled else f"**Status:** {status.title()}",
            color=0x00ff00
        )
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        print(f"Force nickname error: {e}")
        await interaction.response.send_message("❌ Error updating nickname settings.", ephemeral=True)

# Animation theme system
@bot.tree.command(name="add-animation-theme", description="🎨 Add custom animation theme")
@app_commands.describe(
    theme_name="Name of the theme",
    background_image="URL to background image",
    overlay_opacity="Overlay opacity (0.0-1.0)"
)
async def add_animation_theme(interaction: discord.Interaction, theme_name: str, background_image: str, overlay_opacity: float = 0.7):
    """Add custom animation theme"""
    try:
        await theme_commands.add_animation_theme(interaction, theme_name, background_image, overlay_opacity)
    except Exception as e:
        print(f"Add theme error: {e}")
        if not interaction.response.is_done():
            await interaction.response.send_message("❌ Theme system error. Please try again.", ephemeral=True)
        else:
            await interaction.followup.send("❌ Theme system error. Please try again.", ephemeral=True)

# View animation themes command
@bot.tree.command(name="view-animation-theme", description="🎨 View available animation themes")
async def view_animation_theme(interaction: discord.Interaction):
    """View available animation themes"""
    try:
        await theme_commands.view_animation_themes(interaction)
    except Exception as e:
        print(f"View theme error: {e}")
        if not interaction.response.is_done():
            await interaction.response.send_message("❌ Theme system error. Please try again.", ephemeral=True)
        else:
            await interaction.followup.send("❌ Theme system error. Please try again.", ephemeral=True)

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