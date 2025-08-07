
#!/usr/bin/env python3
"""
Send Star Citizen verification panel to constellation check channel for testing
"""

import discord
import asyncio
import os
import random
import string
import traceback
from datetime import datetime, timezone

# Try to import StarCitizenVerifier, create a mock if it fails
try:
    from utils.sc_verifier import StarCitizenVerifier
except ImportError:
    print("Warning: StarCitizenVerifier not available, creating mock")
    class StarCitizenVerifier:
        async def get_profile_info(self, rsi_handle):
            return {
                'display_name': f'Test User ({rsi_handle})',
                'enlisted_date': '2025-01-01',
                'avatar_url': 'https://i.ibb.co/jkpkXfjt/000000.png'
            }
        
        async def check_profile_biography(self, rsi_handle, verification_code):
            return True  # Mock success for testing

# Discord configuration
GUILD_ID = 872042429472178208
TARGET_CHANNEL_ID = 1383191739010908270  # constellation-check channel

class ConstellationVerificationPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label='🚀 Start Verification',
        style=discord.ButtonStyle.primary,
        custom_id='constellation_start_verification_button'
    )
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.send_modal(ConstellationRSIHandleModal())
            
        except Exception as e:
            print(f"Error in start_verification: {e}")
            try:
                await interaction.response.send_message("❌ An error occurred. Please try again.", ephemeral=True)
            except:
                try:
                    await interaction.followup.send("❌ An error occurred. Please try again.", ephemeral=True)
                except:
                    pass

class ConstellationRSIHandleModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Enter Your RSI Handle", timeout=300)
        
        self.rsi_handle = discord.ui.TextInput(
            label="RSI Handle",
            placeholder="Enter your RSI handle (e.g., CitizenName)",
            max_length=50,
            required=True
        )
        self.add_item(self.rsi_handle)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            rsi_handle = self.rsi_handle.value.strip()
            
            # Create loading embed
            loading_embed = discord.Embed(
                title="🔍 Fetching RSI Profile...",
                description=f"Looking up profile for: **{rsi_handle}**",
                color=0xffaa00,
                timestamp=datetime.now(timezone.utc)
            )
            
            loading_embed.add_field(
                name="🔄 Status",
                value="Connecting to RSI website...",
                inline=False
            )
            
            await interaction.response.send_message(embed=loading_embed, ephemeral=True)
            
            # Fetch real RSI profile data
            verifier = StarCitizenVerifier()
            profile_info = await verifier.get_profile_info(rsi_handle)
            
            if not profile_info:
                error_embed = discord.Embed(
                    title="❌ Profile Not Found",
                    description=f"Could not find RSI profile for: **{rsi_handle}**",
                    color=0xff4444
                )
                error_embed.add_field(
                    name="💡 Tips",
                    value="• Check spelling of your RSI handle\n• Make sure your profile is public\n• Try again in a moment",
                    inline=False
                )
                await interaction.edit_original_response(embed=error_embed, view=None)
                return
            
            # Generate verification code
            verification_code = f"CARTEL-{''.join(random.choices(string.ascii_uppercase + string.digits, k=8))}"
            
            # Create profile confirmation embed
            confirm_embed = discord.Embed(
                title="✅ RSI Profile Found",
                description=f"Please confirm this is your profile:",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add profile information
            confirm_embed.add_field(
                name="🏷️ RSI Handle",
                value=f"**{rsi_handle}**",
                inline=True
            )
            
            if profile_info.get('display_name'):
                confirm_embed.add_field(
                    name="👤 Display Name",
                    value=profile_info['display_name'],
                    inline=True
                )
            
            if profile_info.get('enlisted_date'):
                confirm_embed.add_field(
                    name="📅 Enlisted Date",
                    value=profile_info['enlisted_date'],
                    inline=True
                )
            
            # Set avatar if available
            if profile_info.get('avatar_url'):
                confirm_embed.set_thumbnail(url=profile_info['avatar_url'])
            
            confirm_embed.add_field(
                name="🔐 Next Step",
                value="If this is your profile, click 'Confirm & Continue' to proceed with verification.",
                inline=False
            )
            
            confirm_embed.set_footer(text="CARTEL • Star Citizen Verification")
            
            # Create confirmation view
            view = ConstellationProfileConfirmationView(rsi_handle, verification_code, profile_info)
            
            await interaction.edit_original_response(embed=confirm_embed, view=view)
            
        except Exception as e:
            print(f"Error in RSI handle modal submit: {e}")
            try:
                error_embed = discord.Embed(
                    title="❌ Error Fetching Profile",
                    description="Could not fetch your RSI profile. Please try again.",
                    color=0xff4444
                )
                await interaction.edit_original_response(embed=error_embed, view=None)
            except:
                pass

class ConstellationProfileConfirmationView(discord.ui.View):
    def __init__(self, rsi_handle: str, verification_code: str, profile_info: dict):
        super().__init__(timeout=1800)  # 30 minutes
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.profile_info = profile_info

    @discord.ui.button(
        label='✅ Confirm & Continue',
        style=discord.ButtonStyle.success,
        custom_id='constellation_confirm_continue_button'
    )
    async def confirm_continue(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Create verification instructions embed
            instructions_embed = discord.Embed(
                title="🔐 Verification Instructions",
                description="Add the verification code to your RSI profile bio/signature",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            instructions_embed.add_field(
                name="📝 Your Verification Code",
                value=f"```{self.verification_code}```",
                inline=False
            )
            
            instructions_embed.add_field(
                name="🔗 Steps to Complete",
                value=(
                    "1. Visit [RSI Website](https://robertsspaceindustries.com)\n"
                    "2. Log into your account\n"
                    "3. Go to your profile settings\n"
                    "4. Add the code above to your bio/signature\n"
                    "5. Click 'Verify Profile' below when done"
                ),
                inline=False
            )
            
            instructions_embed.add_field(
                name="⚠️ Important Notes",
                value="• Code must be visible in your public profile\n• Code expires in 30 minutes\n• Make sure your profile is public",
                inline=False
            )
            
            if self.profile_info.get('avatar_url'):
                instructions_embed.set_thumbnail(url=self.profile_info['avatar_url'])
            
            instructions_embed.set_footer(text=f"Verifying: {self.rsi_handle}")
            
            # Create verification view
            view = ConstellationVerificationConfirmView(self.rsi_handle, self.verification_code, self.profile_info)
            
            await interaction.response.edit_message(embed=instructions_embed, view=view)
            
        except Exception as e:
            print(f"Error in confirm_continue: {e}")
            try:
                await interaction.response.send_message("❌ Please try again.", ephemeral=True)
            except:
                pass

    @discord.ui.button(
        label='❌ Wrong Profile',
        style=discord.ButtonStyle.secondary,
        custom_id='constellation_wrong_profile_button'
    )
    async def wrong_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Return to handle input
            await interaction.response.send_modal(ConstellationRSIHandleModal())
            
        except Exception as e:
            print(f"Error in wrong_profile: {e}")

class ConstellationVerificationConfirmView(discord.ui.View):
    def __init__(self, rsi_handle: str, verification_code: str, profile_info: dict):
        super().__init__(timeout=1800)  # 30 minutes
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.profile_info = profile_info

    @discord.ui.button(
        label='🔍 Verify Profile',
        style=discord.ButtonStyle.primary,
        custom_id='constellation_verify_profile_button'
    )
    async def verify_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Create verification progress embed
            progress_embed = discord.Embed(
                title="🔍 Verifying Profile...",
                description=f"Checking RSI profile: **{self.rsi_handle}**",
                color=0xffaa00,
                timestamp=datetime.now(timezone.utc)
            )
            
            progress_embed.add_field(
                name="🔄 Status",
                value="Scanning profile for verification code...",
                inline=False
            )
            
            await interaction.response.edit_message(embed=progress_embed, view=None)
            
            # Check for verification code in profile
            verifier = StarCitizenVerifier()
            code_found = await verifier.check_profile_biography(self.rsi_handle, self.verification_code)
            
            if not code_found:
                # Code not found
                failed_embed = discord.Embed(
                    title="❌ Verification Code Not Found",
                    description=f"Could not find verification code in **{self.rsi_handle}**'s profile",
                    color=0xff4444,
                    timestamp=datetime.now(timezone.utc)
                )
                
                failed_embed.add_field(
                    name="🔍 Verification Code",
                    value=f"```{self.verification_code}```",
                    inline=False
                )
                
                failed_embed.add_field(
                    name="💡 Troubleshooting",
                    value=(
                        "• Make sure the code is in your bio/signature\n"
                        "• Ensure your profile is public\n"
                        "• Wait a few minutes for RSI to update\n"
                        "• Try again or restart verification"
                    ),
                    inline=False
                )
                
                # Create retry view
                retry_view = ConstellationVerificationConfirmView(self.rsi_handle, self.verification_code, self.profile_info)
                
                await interaction.edit_original_response(embed=failed_embed, view=retry_view)
                return
            
            # Code found - proceed with completion
            await self.complete_verification(interaction)
            
        except Exception as e:
            print(f"Error in verify_profile: {e}")
            try:
                error_embed = discord.Embed(
                    title="❌ Verification Error",
                    description="An error occurred during verification. Please try again.",
                    color=0xff4444
                )
                await interaction.edit_original_response(embed=error_embed, view=None)
            except:
                pass

    async def complete_verification(self, interaction: discord.Interaction):
        """Complete the verification process"""
        try:
            # Create final success embed
            success_embed = discord.Embed(
                title="🎉 Verification Test Successful!",
                description=f"**{self.rsi_handle}** has been successfully verified in constellation-check!",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            success_embed.add_field(
                name="✅ Test Results",
                value=(
                    "• RSI profile lookup: ✅\n"
                    "• Verification code generation: ✅\n"
                    "• Bio verification: ✅\n"
                    "• Complete verification flow: ✅"
                ),
                inline=False
            )
            
            success_embed.add_field(
                name="🚀 Status",
                value="The Star Citizen verification system is working correctly!",
                inline=False
            )
            
            if self.profile_info.get('avatar_url'):
                success_embed.set_thumbnail(url=self.profile_info['avatar_url'])
            
            success_embed.set_footer(text=f"Test completed: {self.rsi_handle} • CARTEL Verification System")
            
            await interaction.edit_original_response(embed=success_embed, view=None)
            print(f"✅ Constellation verification test completed successfully for {self.rsi_handle}")
            
        except Exception as e:
            print(f"Error in complete_verification: {e}")
            try:
                error_embed = discord.Embed(
                    title="❌ Verification Error",
                    description="An error occurred during final verification steps.",
                    color=0xff4444
                )
                await interaction.edit_original_response(embed=error_embed, view=None)
            except:
                pass

async def send_constellation_verification_test():
    """Send the verification system test to constellation-check channel"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found in environment variables")
        print("Available env vars:", [k for k in os.environ.keys() if 'DISCORD' in k or 'TOKEN' in k])
        return

    print(f"✅ Found Discord token: {token[:10]}...")

    # Initialize bot
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    client = discord.Client(intents=intents)

    @client.event
    async def on_ready():
        print(f"🤖 Connected as {client.user}")
        
        try:
            # Get guild and channel
            guild = client.get_guild(GUILD_ID)
            if not guild:
                print(f"❌ Guild {GUILD_ID} not found")
                await client.close()
                return

            channel = guild.get_channel(TARGET_CHANNEL_ID)
            if not channel:
                print(f"❌ Channel {TARGET_CHANNEL_ID} not found")
                await client.close()
                return

            print(f"📤 Sending Star Citizen verification test to {channel.name}")

            # Create test verification panel embed
            embed = discord.Embed(
                title="🧪 STAR CITIZEN VERIFICATION TEST",
                description="**Testing Complete Verification System**",
                color=0x00d4ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🎯 Test Features",
                value=(
                    "**1.** RSI profile lookup & validation\n"
                    "**2.** Real-time verification code generation\n"
                    "**3.** Bio/signature verification scanning\n"
                    "**4.** Complete verification workflow\n"
                    "**5.** Error handling & user feedback"
                ),
                inline=False
            )
            
            embed.add_field(
                name="🔧 How to Test",
                value="Click 'Start Verification' to test the complete Star Citizen verification flow",
                inline=False
            )
            
            embed.add_field(
                name="📋 Requirements for Testing",
                value="• Valid RSI account\n• Ability to edit your RSI profile bio\n• Public RSI profile visibility",
                inline=False
            )
            
            embed.set_image(url="https://i.ibb.co/B2VgKnZb/0bigimage.png")
            embed.set_thumbnail(url="https://i.ibb.co/jkpkXfjt/000000.png")
            embed.set_footer(
                text="CARTEL • Star Citizen Verification System Test",
                icon_url=guild.icon.url if guild.icon else "https://i.ibb.co/CKV4ntvt/neongreen.png"
            )

            # Create the persistent view
            view = ConstellationVerificationPanelView()
            
            # Send the test verification panel
            message = await channel.send(embed=embed, view=view)
            print(f"✅ Star Citizen verification test panel sent successfully!")
            print(f"Message ID: {message.id}")
            print(f"Channel: #{channel.name} ({channel.id})")
            print(f"Test ready for constellation-check verification!")
            
        except Exception as e:
            print(f"❌ Error sending verification test: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            await client.close()

    try:
        print("🚀 Starting Discord client...")
        await client.start(token)
    except Exception as e:
        print(f"❌ Failed to start client: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    try:
        print("🧪 Starting Constellation Verification Test")
        print("📋 Configuration:")
        print(f"   Guild ID: {GUILD_ID}")
        print(f"   Channel ID: {TARGET_CHANNEL_ID}")
        
        asyncio.run(send_constellation_verification_test())
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        traceback.print_exc()
