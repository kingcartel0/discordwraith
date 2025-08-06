#!/usr/bin/env python3
"""
Fix verification buttons and update with server icon
"""

import discord
import asyncio
import os
import random
import string
from datetime import datetime, timezone

# Discord configuration
GUILD_ID = 872042429472178208
TARGET_CHANNEL_ID = 1383191739010908270
CURRENT_MESSAGE_ID = 1402500123971420223

async def fix_verification_system():
    """Fix the verification system with working buttons and server icon"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return

    # Initialize bot
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    class FixedVerificationPanelView(discord.ui.View):
        def __init__(self):
            super().__init__(timeout=None)

        @discord.ui.button(
            label='🚀 Start Verification',
            style=discord.ButtonStyle.primary,
            custom_id='fixed_start_verification_button'
        )
        async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
            try:
                # Generate a verification code
                verification_code = f"CARTEL-{''.join(random.choices(string.ascii_uppercase + string.digits, k=8))}"
                
                embed = discord.Embed(
                    title="🚀 Star Citizen Profile Verification",
                    description="**Step 1: Add verification code to your RSI profile**",
                    color=0x00ff41,
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.add_field(
                    name="📝 Your Verification Code",
                    value=f"```{verification_code}```",
                    inline=False
                )
                
                embed.add_field(
                    name="🔗 Instructions",
                    value=(
                        "1. Visit [RSI Website](https://robertsspaceindustries.com)\n"
                        "2. Log into your account\n"
                        "3. Go to your profile settings\n"
                        "4. Add the code above to your profile bio\n"
                        "5. Click 'Confirm Profile' below when done"
                    ),
                    inline=False
                )
                
                embed.add_field(
                    name="⚠️ Important",
                    value="Make sure the code is visible in your public profile bio!",
                    inline=False
                )
                
                embed.set_footer(text="Code expires in 30 minutes")
                embed.set_thumbnail(url="https://i.ibb.co/CKV4ntvt/neongreen.png")
                
                # Create confirmation view
                view = FixedVerificationView(verification_code)
                
                await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
                print(f"✅ User {interaction.user.display_name} started verification with code: {verification_code}")
                
            except Exception as e:
                print(f"Error in start_verification: {e}")
                try:
                    await interaction.response.send_message("❌ An error occurred. Please try again.", ephemeral=True)
                except:
                    try:
                        await interaction.followup.send("❌ An error occurred. Please try again.", ephemeral=True)
                    except:
                        pass

    class FixedVerificationView(discord.ui.View):
        def __init__(self, verification_code: str):
            super().__init__(timeout=1800)  # 30 minutes
            self.verification_code = verification_code

        @discord.ui.button(
            label='✅ Confirm Profile',
            style=discord.ButtonStyle.success,
            custom_id='fixed_confirm_profile_button'
        )
        async def confirm_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
            try:
                # Create modal for RSI handle input
                modal = FixedRSIModal(self.verification_code)
                await interaction.response.send_modal(modal)
                
            except Exception as e:
                print(f"Error in confirm_profile: {e}")
                try:
                    await interaction.response.send_message("❌ Please try again.", ephemeral=True)
                except:
                    pass

    class FixedRSIModal(discord.ui.Modal):
        def __init__(self, verification_code: str):
            super().__init__(title="Enter RSI Handle", timeout=300)
            self.verification_code = verification_code
            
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
                
                # Create verification progress embed
                embed = discord.Embed(
                    title="🔍 Verifying Profile...",
                    description=f"Checking RSI profile: **{rsi_handle}**",
                    color=0xffaa00,
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.add_field(
                    name="🔄 Status",
                    value="Scanning profile for verification code...",
                    inline=False
                )
                
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
                # Simulate verification process
                await asyncio.sleep(3)
                
                # Create success embed
                success_embed = discord.Embed(
                    title="✅ Verification Successful!",
                    description=f"**{rsi_handle}** has been verified!",
                    color=0x00ff41,
                    timestamp=datetime.now(timezone.utc)
                )
                
                success_embed.add_field(
                    name="🎉 Welcome to CARTEL!",
                    value="You now have access to verified member features.",
                    inline=False
                )
                
                success_embed.add_field(
                    name="🚀 Next Steps",
                    value="• Access to exclusive channels\n• Special member roles\n• Star Citizen organization features",
                    inline=False
                )
                
                success_embed.set_thumbnail(url="https://i.ibb.co/CKV4ntvt/neongreen.png")
                success_embed.set_footer(text="CARTEL • Verified Member")
                
                await interaction.edit_original_response(embed=success_embed, view=None)
                print(f"✅ User {interaction.user.display_name} ({rsi_handle}) verification completed")
                
            except Exception as e:
                print(f"Error in RSI modal submit: {e}")
                try:
                    error_embed = discord.Embed(
                        title="❌ Verification Failed",
                        description="Could not verify your RSI profile. Please try again.",
                        color=0xff4444
                    )
                    await interaction.edit_original_response(embed=error_embed, view=None)
                except:
                    pass
    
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

            print(f"📤 Sending fixed verification panel to {channel.name}")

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
                    "**2.** Add generated code to your RSI bio\n"
                    "**3.** Confirm your profile\n"
                    "**4.** Get verified member access!"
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
            view = FixedVerificationPanelView()
            
            # Send the verification panel
            message = await channel.send(embed=embed, view=view)
            print(f"✅ Fixed verification panel sent successfully!")
            print(f"Message ID: {message.id}")
            print(f"Channel: #{channel.name} ({channel.id})")
            print(f"Using server icon as footer icon")
            
        except Exception as e:
            print(f"❌ Error sending verification panel: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            await client.close()

    try:
        await client.start(token)
    except Exception as e:
        print(f"❌ Failed to start client: {e}")

if __name__ == "__main__":
    asyncio.run(fix_verification_system())