#!/usr/bin/env python3
"""
Complete Star Citizen verification system with real RSI profile integration
"""

import discord
import asyncio
import os
import random
import string
from datetime import datetime, timezone
from utils.sc_verifier import StarCitizenVerifier
from utils.guild_config import GuildConfigDatabase

# Discord configuration
GUILD_ID = 872042429472178208
TARGET_CHANNEL_ID = 1383191739010908270
CURRENT_MESSAGE_ID = 1402500504336072854

class CompleteVerificationPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label='🚀 Start Verification',
        style=discord.ButtonStyle.primary,
        custom_id='complete_start_verification_button'
    )
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.send_modal(CompleteRSIHandleModal())
            
        except Exception as e:
            print(f"Error in start_verification: {e}")
            try:
                await interaction.response.send_message("❌ An error occurred. Please try again.", ephemeral=True)
            except:
                try:
                    await interaction.followup.send("❌ An error occurred. Please try again.", ephemeral=True)
                except:
                    pass

class CompleteRSIHandleModal(discord.ui.Modal):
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
            view = CompleteProfileConfirmationView(rsi_handle, verification_code, profile_info)
            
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

class CompleteProfileConfirmationView(discord.ui.View):
    def __init__(self, rsi_handle: str, verification_code: str, profile_info: dict):
        super().__init__(timeout=1800)  # 30 minutes
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.profile_info = profile_info

    @discord.ui.button(
        label='✅ Confirm & Continue',
        style=discord.ButtonStyle.success,
        custom_id='complete_confirm_continue_button'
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
            view = CompleteVerificationConfirmView(self.rsi_handle, self.verification_code, self.profile_info)
            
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
        custom_id='complete_wrong_profile_button'
    )
    async def wrong_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Return to handle input
            await interaction.response.send_modal(CompleteRSIHandleModal())
            
        except Exception as e:
            print(f"Error in wrong_profile: {e}")

class CompleteVerificationConfirmView(discord.ui.View):
    def __init__(self, rsi_handle: str, verification_code: str, profile_info: dict):
        super().__init__(timeout=1800)  # 30 minutes
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.profile_info = profile_info

    @discord.ui.button(
        label='🔍 Verify Profile',
        style=discord.ButtonStyle.primary,
        custom_id='complete_verify_profile_button'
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
                retry_view = CompleteVerificationConfirmView(self.rsi_handle, self.verification_code, self.profile_info)
                
                await interaction.edit_original_response(embed=failed_embed, view=retry_view)
                return
            
            # Code found - proceed with organization verification and role assignment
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
        """Complete the verification process with organization check and role assignment"""
        try:
            # Get guild configuration
            guild_config = GuildConfigDatabase()
            org_name = guild_config.get_setting(interaction.guild.id, 'star_citizen_org')
            role_name = guild_config.get_setting(interaction.guild.id, 'star_citizen_role')
            
            verification_steps = []
            all_success = True
            
            # Check organization membership if configured
            if org_name:
                org_progress_embed = discord.Embed(
                    title="🏛️ Checking Organization Membership...",
                    description=f"Verifying membership in: **{org_name}**",
                    color=0xffaa00,
                    timestamp=datetime.now(timezone.utc)
                )
                await interaction.edit_original_response(embed=org_progress_embed, view=None)
                
                verifier = StarCitizenVerifier()
                is_member = await verifier.verify_membership(self.rsi_handle, org_name)
                
                if is_member:
                    verification_steps.append(f"✅ Confirmed membership in **{org_name}**")
                else:
                    verification_steps.append(f"❌ Not a member of **{org_name}**")
                    all_success = False
            else:
                verification_steps.append("ℹ️ Organization check skipped (not configured)")
            
            # Assign role if configured and verification successful
            role_assigned = False
            if role_name and all_success:
                try:
                    role = discord.utils.get(interaction.guild.roles, name=role_name)
                    if role:
                        await interaction.user.add_roles(role, reason=f"Star Citizen verification: {self.rsi_handle}")
                        verification_steps.append(f"✅ Assigned role: **{role.name}**")
                        role_assigned = True
                    else:
                        verification_steps.append(f"❌ Role **{role_name}** not found")
                        all_success = False
                except Exception as role_error:
                    verification_steps.append(f"❌ Failed to assign role: {role_error}")
                    all_success = False
            elif role_name:
                verification_steps.append(f"⏸️ Role assignment skipped (verification failed)")
            else:
                verification_steps.append("ℹ️ Role assignment skipped (not configured)")
            
            # Update Discord nickname if successful
            nickname_updated = False
            if all_success and role_assigned:
                try:
                    display_name = self.profile_info.get('display_name', self.rsi_handle)
                    # Use display name if available, otherwise use RSI handle
                    new_nickname = display_name if display_name != self.rsi_handle else self.rsi_handle
                    
                    await interaction.user.edit(nick=new_nickname, reason=f"Star Citizen verification: {self.rsi_handle}")
                    verification_steps.append(f"✅ Updated nickname to: **{new_nickname}**")
                    nickname_updated = True
                except Exception as nick_error:
                    verification_steps.append(f"⚠️ Could not update nickname: {nick_error}")
            
            # Create final result embed
            if all_success:
                final_embed = discord.Embed(
                    title="🎉 Verification Successful!",
                    description=f"**{self.rsi_handle}** has been successfully verified!",
                    color=0x00ff41,
                    timestamp=datetime.now(timezone.utc)
                )
                
                final_embed.add_field(
                    name="📋 Verification Summary",
                    value="\n".join(verification_steps),
                    inline=False
                )
                
                final_embed.add_field(
                    name="🚀 Welcome to CARTEL!",
                    value="You now have access to verified member features and channels.",
                    inline=False
                )
                
                if self.profile_info.get('avatar_url'):
                    final_embed.set_thumbnail(url=self.profile_info['avatar_url'])
                
                final_embed.set_footer(text=f"Verified: {self.rsi_handle} • CARTEL Member")
            else:
                final_embed = discord.Embed(
                    title="⚠️ Verification Issues",
                    description=f"Verification completed with some issues for **{self.rsi_handle}**",
                    color=0xffaa00,
                    timestamp=datetime.now(timezone.utc)
                )
                
                final_embed.add_field(
                    name="📋 Verification Results",
                    value="\n".join(verification_steps),
                    inline=False
                )
                
                final_embed.add_field(
                    name="💬 Next Steps",
                    value="Please contact an administrator for assistance with any failed verification steps.",
                    inline=False
                )
                
                if self.profile_info.get('avatar_url'):
                    final_embed.set_thumbnail(url=self.profile_info['avatar_url'])
                
                final_embed.set_footer(text=f"Verified: {self.rsi_handle}")
            
            await interaction.edit_original_response(embed=final_embed, view=None)
            print(f"✅ Verification completed for {interaction.user.display_name} ({self.rsi_handle})")
            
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

async def send_complete_verification_system():
    """Send the complete verification system with RSI integration"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return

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

            # Get server icon URL
            server_icon_url = guild.icon.url if guild.icon else "https://i.ibb.co/CKV4ntvt/neongreen.png"
            print(f"🖼️ Using server icon: {server_icon_url}")

            # Delete old verification panel
            try:
                old_message = await channel.fetch_message(CURRENT_MESSAGE_ID)
                await old_message.delete()
                print(f"🗑️ Deleted old verification panel")
            except:
                print("ℹ️ Old message not found or already deleted")

            print(f"📤 Sending complete verification system to {channel.name}")

            # Create main verification panel embed with server icon
            embed = discord.Embed(
                title="🚀 STAR CITIZEN VERIFICATION",
                description="**Join CARTEL - Verify Your RSI Profile**",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🎯 Verification Process",
                value=(
                    "**1.** Click 'Start Verification' below\n"
                    "**2.** Enter your RSI handle\n"
                    "**3.** Confirm your profile information\n"
                    "**4.** Add verification code to RSI bio\n"
                    "**5.** Complete verification and get roles!"
                ),
                inline=False
            )
            
            embed.add_field(
                name="📋 Requirements",
                value="• Valid RSI account\n• Access to edit your profile\n• Must be or join CARTEL org",
                inline=False
            )
            
            embed.set_image(url="https://i.ibb.co/5gTFtxtg/0gang.png")
            embed.set_thumbnail(url="https://i.ibb.co/CKV4ntvt/neongreen.png")
            embed.set_footer(
                text="CARTEL • Star Citizen Verification System",
                icon_url=server_icon_url
            )

            # Create the persistent view
            view = CompleteVerificationPanelView()
            
            # Send the verification panel
            message = await channel.send(embed=embed, view=view)
            print(f"✅ Complete verification system sent successfully!")
            print(f"Message ID: {message.id}")
            print(f"Channel: #{channel.name} ({channel.id})")
            print(f"Features: RSI profile fetching, organization verification, role assignment, nickname updates")
            
        except Exception as e:
            print(f"❌ Error sending verification system: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            await client.close()

    try:
        await client.start(token)
    except Exception as e:
        print(f"❌ Failed to start client: {e}")

if __name__ == "__main__":
    asyncio.run(send_complete_verification_system())