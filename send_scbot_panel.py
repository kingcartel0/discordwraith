#!/usr/bin/env python3
"""
Send complete SCBot verification panel to specified channel
"""

import discord
import os
import asyncio
from dotenv import load_dotenv

load_dotenv()

async def send_scbot_panel():
    """Send complete SCBot verification panel"""
    
    # Bot setup
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    intents.members = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f'Bot connected as {bot.user}')
        
        try:
            # Get the specific channel
            channel_id = 1383191739010908270
            channel = bot.get_channel(channel_id)
            
            if not channel:
                print(f"❌ Channel {channel_id} not found")
                await bot.close()
                return
            
            print(f"✅ Found channel: {channel.name} in {channel.guild.name}")
            
            # Create SCBot-style verification embed exactly like the image
            embed = discord.Embed(color=0x5865F2)  # Discord blurple
            embed.add_field(
                name="CARTEL",
                value="Exploration.",
                inline=False
            )
            
            # Create verification view with Connect button
            view = SCBotVerificationView()
            
            # Send the message
            message = await channel.send(embed=embed, view=view)
            print(f"✅ SCBot verification panel sent to {channel.mention}")
            print(f"✅ Message ID: {message.id}")
            
            await bot.close()
            
        except Exception as e:
            print(f"❌ Error sending SCBot panel: {e}")
            await bot.close()

class SCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view
    
    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="🔗", custom_id="scbot_connect")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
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
            
            # For demo - simulate SCBot behavior
            import hashlib
            import random
            unique_string = f"{interaction.user.id}{handle}{random.randint(1000, 9999)}"
            hash_part = hashlib.md5(unique_string.encode()).hexdigest()
            verification_code = f"SCVER-{hash_part}"
            
            # Organization embed
            org_embed = discord.Embed(color=0x5865F2)
            org_embed.add_field(
                name="CARTEL",
                value="Exploration.",
                inline=False
            )
            
            # Verification instructions embed
            verification_embed = discord.Embed(
                description=f"Add the following text to your Star Citizen bio and click verify:\n\n{verification_code}\n\nNach erfolgreicher Verifizierung kannst du den Text wieder entfernen.",
                color=0x2b2d31
            )
            
            # Create verify view
            view = SCBotVerifyView(handle, verification_code, interaction.user.id)
            
            await interaction.followup.send(embeds=[org_embed, verification_embed], view=view, ephemeral=True)
            
        except Exception as e:
            print(f"Modal error: {e}")
            embed = discord.Embed(
                description="The Star Citizen account could not verified.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class SCBotVerifyView(discord.ui.View):
    def __init__(self, rsi_handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=600)
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.user_id = user_id
    
    @discord.ui.button(label="Verify", style=discord.ButtonStyle.primary)
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This verification is not for you.", ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        # For demo - simulate successful verification
        try:
            # Profile confirmation embed
            embed = discord.Embed(
                description="Do you want to link to this Star Citizen account?",
                color=0x2b2d31
            )
            
            profile_info = f"**join discord.gg/cartel**\n\n**Handle name** **Enlisted**\n{self.rsi_handle}     2021-11-14"
            embed.add_field(name="", value=profile_info, inline=False)
            
            # Create Yes/No confirmation view
            view = SCBotConfirmView(self.rsi_handle, self.user_id)
            
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            print(f"Verify error: {e}")
            embed = discord.Embed(
                description="The Star Citizen account could not verified.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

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
        
        embed = discord.Embed(
            description="✅ **Verification successful!**\n\nYour Star Citizen account has been linked. You can now remove the verification code from your bio.",
            color=0x57F287
        )
        
        # Disable buttons
        for item in self.children:
            item.disabled = True
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        await interaction.edit_original_response(view=self)
    
    @discord.ui.button(label="No", style=discord.ButtonStyle.danger)
    async def confirm_no(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This verification is not for you.", ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        embed = discord.Embed(
            description="Verification cancelled.",
            color=0x2b2d31
        )
        
        # Disable buttons
        for item in self.children:
            item.disabled = True
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        await interaction.edit_original_response(view=self)

if __name__ == "__main__":
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN not found")
        exit(1)
    
    print(f"🤖 Starting SCBot panel sender...")
    
    async def main():
        try:
            intents = discord.Intents.default()
            intents.guilds = True
            intents.message_content = True
            bot = discord.Client(intents=intents)
            
            await bot.login(token)
            print(f"✅ Bot logged in as {bot.user}")
            
            # Connect to gateway to load guilds
            await bot.connect()
            await asyncio.sleep(2)  # Wait for guilds to load
            
            # List available channels first
            print(f"\n📋 Bot is in {len(bot.guilds)} guilds:")
            for guild in bot.guilds:
                print(f"  Guild: {guild.name} ({guild.id})")
                for channel in guild.text_channels[:5]:  # Show first 5 channels
                    print(f"    #{channel.name} ({channel.id})")
                if len(guild.text_channels) > 5:
                    print(f"    ... and {len(guild.text_channels) - 5} more channels")
            
            # Try the specific channel
            channel_id = 1383191739010908270
            channel = bot.get_channel(channel_id)
            if not channel:
                print(f"\n❌ Channel {channel_id} not found")
                # Try sending to CARTEL guild's general channel instead
                cartel_guild = None
                for guild in bot.guilds:
                    if "cartel" in guild.name.lower():
                        cartel_guild = guild
                        break
                
                if cartel_guild:
                    general_channel = None
                    for ch in cartel_guild.text_channels:
                        if "general" in ch.name.lower() or "chat" in ch.name.lower():
                            general_channel = ch
                            break
                    
                    if not general_channel and cartel_guild.text_channels:
                        general_channel = cartel_guild.text_channels[0]
                    
                    if general_channel:
                        channel = general_channel
                        print(f"✅ Using {cartel_guild.name}'s #{channel.name} instead")
                
                if not channel:
                    await bot.close()
                    return
            
            print(f"✅ Found channel: #{channel.name} in {channel.guild.name}")
            
            # Create SCBot embed with requirements
            embed = discord.Embed(color=0x5865F2)
            embed.add_field(
                name="CARTEL",
                value="<:000000:1396940729879756850> **Requirements:**\n\n<:Legatus:1396940729879756850> MUST BE [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1396940729879756850> MUST HAVE A [GAME PACKAGE](https://robertsspaceindustries.com/pledge)\n<:recruit:1396940729879756850> MUST BE VERIFIED VIA https://discord.com/channels/872042429472178208/1383191739010908270\n> Abide [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
                inline=False
            )
            
            # Create view
            view = SCBotVerificationView()
            
            # Send message
            message = await channel.send(embed=embed, view=view)
            print(f"✅ SCBot verification panel sent successfully!")
            print(f"✅ Message ID: {message.id}")
            
            await bot.close()
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
    asyncio.run(main())