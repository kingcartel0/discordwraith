#!/usr/bin/env python3
"""
Script to update the existing SCBot verification panel with new CARTEL message and working verification flow
"""

import discord
import os
import asyncio
import sys
sys.path.append('.')
from utils.working_sc_verification import StarCitizenVerifier
from utils.verification_database import VerificationDatabase

# Initialize verification system
sc_verifier = StarCitizenVerifier()
verification_db = VerificationDatabase()

class SCBotModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Star Citizen Verification")
        
    rsi_handle = discord.ui.TextInput(
        label="RSI Handle",
        placeholder="Enter your Star Citizen handle (e.g. JohnDoe123)",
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
                embed = discord.Embed(
                    description="The Star Citizen account could not verified.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Generate verification code
            verification_code = f"SCVER-{interaction.user.id % 10000:04d}"
            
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

# Define the updated SCBot verification view
class SCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view
    
    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="🔗", custom_id="sc_connect_button")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"🔗 Connect button clicked by {interaction.user} ({interaction.user.id})")
        await interaction.response.send_modal(SCBotModal())

async def update_verification_panel():
    """Update the existing SCBot verification panel message with working verification flow"""
    
    # Bot setup
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    intents.members = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"✅ Bot connected as {bot.user}")
        
        # Get the constellation check channel
        channel_id = 1383191739010908270
        message_id = 1403107794302795907
        
        channel = bot.get_channel(channel_id)
        
        if not channel:
            print(f"❌ Channel {channel_id} not found")
            await bot.close()
            return
        
        print(f"📍 Found channel: {channel.name} in {channel.guild.name}")
        
        try:
            # Get the existing message
            message = await channel.fetch_message(message_id)
            print(f"📝 Found existing message: {message.id}")
            
            # Create SCBot-style verification embed
            embed = discord.Embed(color=0x1e40af)
            embed.add_field(
                name="CARTEL",
                value="Exploration.",
                inline=False
            )
            
            # Update with new working verification view
            view = SCBotVerificationView()
            await message.edit(embed=embed, view=view)
            
            print(f"✅ Successfully updated SCBot verification panel")
            print(f"📝 Message ID: {message.id} now has working verification flow")
            
        except Exception as e:
            print(f"❌ Error updating verification panel: {e}")
        
        await bot.close()
    
    # Get token and run
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return
    
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Error running bot: {e}")

if __name__ == "__main__":
    asyncio.run(update_verification_panel())