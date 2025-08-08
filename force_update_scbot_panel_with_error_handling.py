
#!/usr/bin/env python3
"""
Force update existing SCBot panel with error handling and UEE Citizen Record display
"""

import discord
import asyncio
import os
import random
import string
from datetime import datetime, timezone
from utils.working_sc_verification import StarCitizenVerifier

# Message details
GUILD_ID = 872042429472178208
CHANNEL_ID = 1383191739010908270
MESSAGE_ID = 1403242987450007573

# Initialize verifier
sc_verifier = StarCitizenVerifier()

class UpdatedSCBotModal(discord.ui.Modal, title="Connect to Star Citizen"):
    def __init__(self):
        super().__init__()

    rsi_handle = discord.ui.TextInput(
        label="Star Citizen Handle",
        placeholder="dreadxvii",
        required=True,
        max_length=50
    )

    async def on_submit(self, interaction: discord.Interaction):
        try:
            handle = self.rsi_handle.value.strip()
            print(f"📝 Modal submitted with handle: {handle} by {interaction.user}")

            # Get profile data first for validation and display
            print(f"🔍 Getting profile data for {handle}...")
            profile_data = await sc_verifier.get_profile_data(handle)
            print(f"✅ Profile data retrieved: {profile_data is not None}")

            # Check if profile exists
            if not profile_data or not profile_data.get('handle'):
                print(f"❌ RSI profile not found for handle: {handle}")
                error_embed = discord.Embed(
                    title=f"<:0warning:1403284666831736842> Profile Not Found",
                    description=f"The Star Citizen profile **{handle}** could not be found or does not exist.",
                    color=0xff0000
                )
                error_embed.add_field(
                    name="Please check:",
                    value="• RSI handle spelling\n• Profile exists and is public\n• Try again with correct handle",
                    inline=False
                )
                await interaction.response.send_message(embed=error_embed, ephemeral=True)
                return

            # Generate SCBot-style verification code
            print(f"🔐 Generating verification code...")
            import hashlib
            unique_string = f"{interaction.user.id}{handle}{random.randint(1000, 9999)}"
            hash_part = hashlib.md5(unique_string.encode()).hexdigest()
            verification_code = f"SCVER-{hash_part}"
            print(f"✅ Generated code: {verification_code}")

            # Get display name and UEE Citizen Record from profile data
            display_name = profile_data.get('display_name', handle)
            citizen_id = profile_data.get('citizen_id', 'N/A')
            
            # Format display name with UEE Citizen Record in Mathematical Monospace
            if citizen_id and citizen_id != 'N/A':
                # Convert regular numbers to Mathematical Monospace
                monospace_id = citizen_id
                for i, digit in enumerate('0123456789'):
                    monospace_digit = '𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿'[i]
                    monospace_id = monospace_id.replace(digit, monospace_digit)
                formatted_display_name = f"{display_name} ({monospace_id})"
            else:
                formatted_display_name = f"{display_name} (𝙽/𝙰)"
            
            print(f"🖼️ Clean display name: {display_name}")
            print(f"🆔 UEE Citizen Record: {citizen_id}")
            print(f"🖼️ Formatted display name: {formatted_display_name}")

            # Organization embed
            org_embed = discord.Embed(color=0x5865F2)
            org_embed.add_field(
                name="CARTEL",
                value="Exploration.",
                inline=False
            )

            # Profile confirmation embed with UEE Citizen Record
            profile_embed = discord.Embed(
                title="🚀 Profile Confirmation",
                description=f"**Display Name:** {formatted_display_name}\n**RSI Handle:** `{profile_data.get('handle', handle)}`",
                color=0x5865F2
            )

            # Set profile thumbnail if available
            if profile_data.get('avatar_url'):
                profile_embed.set_thumbnail(url=profile_data['avatar_url'])
                print(f"✅ Set profile thumbnail: {profile_data['avatar_url']}")

            # Verification instructions embed
            verification_embed = discord.Embed(
                description=f"Add the following text to your Star Citizen bio and click verify:\n\n{verification_code}\n\nNach erfolgreicher Verifizierung kannst du den Text wieder entfernen.",
                color=0x2b2d31
            )

            # Create verify view
            view = UpdatedSCBotVerifyView(handle, verification_code, interaction.user.id, formatted_display_name)

            await interaction.response.send_message(
                embeds=[org_embed, profile_embed, verification_embed],
                view=view,
                ephemeral=True
            )

        except Exception as e:
            print(f"Error in SCBot modal submit: {e}")
            try:
                error_embed = discord.Embed(
                    title=f"<:0warning:1403284666831736842> Verification Error", 
                    description="An error occurred during verification. Please try again.",
                    color=0xff0000
                )
                if not interaction.response.is_done():
                    await interaction.response.send_message(embed=error_embed, ephemeral=True)
                else:
                    await interaction.followup.send(embed=error_embed, ephemeral=True)
            except:
                pass

class UpdatedSCBotVerifyView(discord.ui.View):
    def __init__(self, handle, verification_code, user_id, formatted_display_name):
        super().__init__(timeout=300)
        self.handle = handle
        self.verification_code = verification_code
        self.user_id = user_id
        self.formatted_display_name = formatted_display_name

    @discord.ui.button(label='Yes', style=discord.ButtonStyle.success, custom_id='scbot_verify_yes', emoji='<:0check:1403284094175150092>')
    async def verify_yes(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Perform verification check
            is_verified = await sc_verifier.check_verification(self.handle, self.verification_code)
            
            if is_verified:
                success_embed = discord.Embed(
                    title="✅ Verification Successful",
                    description=f"Welcome to CARTEL, {self.formatted_display_name}!",
                    color=0x00ff00
                )
                await interaction.followup.send(embed=success_embed, ephemeral=True)
            else:
                retry_embed = discord.Embed(
                    title=f"<:0warning:1403284666831736842> Verification Pending",
                    description=f"Please ensure the verification code is added to your RSI profile bio:\n\n`{self.verification_code}`",
                    color=0xffaa00
                )
                await interaction.followup.send(embed=retry_embed, ephemeral=True)
                
        except Exception as e:
            print(f"Error in verification: {e}")
            error_embed = discord.Embed(
                title=f"<:0warning:1403284666831736842> Verification Error",
                description="An error occurred during verification. Please try again.",
                color=0xff0000
            )
            await interaction.followup.send(embed=error_embed, ephemeral=True)

    @discord.ui.button(label='No', style=discord.ButtonStyle.danger, custom_id='scbot_verify_no', emoji='<:0x:1403284159987974205>')
    async def verify_no(self, interaction: discord.Interaction, button: discord.ui.Button):
        cancel_embed = discord.Embed(
            title="❌ Verification Cancelled",
            description="Verification process cancelled. You can try again anytime.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=cancel_embed, ephemeral=True)

class UpdatedSCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label='Connect',
        style=discord.ButtonStyle.primary,
        custom_id='updated_scbot_connect_button',
        emoji='<:0connect:1403284436996460614>'
    )
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(UpdatedSCBotModal())

async def force_update_scbot_panel():
    """Force update the existing SCBot panel with error handling"""
    
    # Get bot token
    bot_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not bot_token:
        print("❌ No Discord token found")
        return
    
    # Configure intents
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    # Initialize bot
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"🤖 Connected as {bot.user}")
        
        try:
            # Get guild
            guild = bot.get_guild(GUILD_ID)
            if not guild:
                print(f"❌ Guild {GUILD_ID} not found")
                await bot.close()
                return
            
            # Get channel
            channel = guild.get_channel(CHANNEL_ID)
            if not channel:
                print(f"❌ Channel {CHANNEL_ID} not found")
                await bot.close()
                return
            
            # Get message
            try:
                message = await channel.fetch_message(MESSAGE_ID)
                print(f"✅ Found message {MESSAGE_ID}")
            except discord.NotFound:
                print(f"❌ Message {MESSAGE_ID} not found")
                await bot.close()
                return
            
            # Create updated SCBot-style verification embed
            embed = discord.Embed(color=0x1e40af)
            embed.add_field(
                name="CARTEL",
                value="Exploration.",
                inline=False
            )
            
            # Update with new verification view that includes error handling
            view = UpdatedSCBotVerificationView()
            await message.edit(embed=embed, view=view)
            
            print(f"✅ Successfully updated SCBot verification panel {MESSAGE_ID}")
            print(f"📝 Added error handling for invalid RSI profiles")
            print(f"📝 Added UEE Citizen Record display in Mathematical Monospace")
            print(f"🔗 Message link: https://discord.com/channels/{GUILD_ID}/{CHANNEL_ID}/{MESSAGE_ID}")
            
        except Exception as e:
            print(f"❌ Error updating message: {e}")
        
        await bot.close()
    
    # Start bot
    try:
        await bot.start(bot_token)
    except Exception as e:
        print(f"❌ Bot connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(force_update_scbot_panel())
