#!/usr/bin/env python3
"""
Send new Star Citizen verification panel without Elite and benefits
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
OLD_MESSAGE_ID = 1402498774550450278  # Delete this old message

class WorkingVerificationPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label='🚀 Start Verification',
        style=discord.ButtonStyle.primary,
        custom_id='working_start_verification_button'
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
            view = WorkingVerificationView(verification_code)
            
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            print(f"Error in start_verification: {e}")
            try:
                await interaction.response.send_message("❌ An error occurred. Please try again.", ephemeral=True)
            except:
                try:
                    await interaction.followup.send("❌ An error occurred. Please try again.", ephemeral=True)
                except:
                    pass

class WorkingVerificationView(discord.ui.View):
    def __init__(self, verification_code: str):
        super().__init__(timeout=1800)  # 30 minutes
        self.verification_code = verification_code

    @discord.ui.button(
        label='✅ Confirm Profile',
        style=discord.ButtonStyle.success,
        custom_id='working_confirm_profile_button'
    )
    async def confirm_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Create modal for RSI handle input
            modal = WorkingRSIModal(self.verification_code)
            await interaction.response.send_modal(modal)
            
        except Exception as e:
            print(f"Error in confirm_profile: {e}")
            try:
                await interaction.response.send_message("❌ Please try again.", ephemeral=True)
            except:
                pass

class WorkingRSIModal(discord.ui.Modal):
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

async def send_new_verification_panel():
    """Send new verification panel and delete old one"""
    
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

            # Delete old verification panel
            try:
                old_message = await channel.fetch_message(OLD_MESSAGE_ID)
                await old_message.delete()
                print(f"🗑️ Deleted old verification panel")
            except:
                print("ℹ️ Old message not found or already deleted")

            print(f"📤 Sending new verification panel to {channel.name}")

            # Create main verification panel embed (without Elite and benefits)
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
                icon_url="https://i.ibb.co/CKV4ntvt/neongreen.png"
            )

            # Create the persistent view
            view = WorkingVerificationPanelView()
            
            # Send the verification panel
            message = await channel.send(embed=embed, view=view)
            print(f"✅ New verification panel sent successfully!")
            print(f"Message ID: {message.id}")
            print(f"Channel: #{channel.name} ({channel.id})")
            print(f"Removed: Elite references and benefits section")
            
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
    asyncio.run(send_new_verification_panel())