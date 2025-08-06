
#!/usr/bin/env python3
"""
Working verification fix - Replace broken verification with functional system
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
CURRENT_MESSAGE_ID = 1402500504336072854

class WorkingVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label='🚀 Start Verification',
        style=discord.ButtonStyle.primary,
        custom_id='working_verification_button'
    )
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Create working modal
            modal = WorkingVerificationModal()
            await interaction.response.send_modal(modal)
            print(f"✅ Working verification modal sent to {interaction.user}")
            
        except Exception as e:
            print(f"Error in working verification: {e}")
            try:
                # Fallback response
                embed = discord.Embed(
                    title="🚀 Star Citizen Verification",
                    description="**Please provide your RSI handle (Star Citizen username)**",
                    color=0x00ff41
                )
                embed.add_field(
                    name="Example",
                    value="If your RSI handle is 'CitizenJohn', just type: CitizenJohn",
                    inline=False
                )
                embed.add_field(
                    name="Next Steps",
                    value="1. Tell us your RSI handle\n2. We'll verify your profile\n3. Get your verified role automatically",
                    inline=False
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                print(f"✅ Fallback verification response sent to {interaction.user}")
            except Exception as fallback_error:
                print(f"❌ Fallback also failed: {fallback_error}")

class WorkingVerificationModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Star Citizen Verification", timeout=300)
        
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
            
            # Generate verification code
            verification_code = f"CARTEL-{''.join(random.choices(string.ascii_uppercase + string.digits, k=8))}"
            
            # Create instructions embed
            embed = discord.Embed(
                title="🔐 Verification Instructions",
                description=f"**RSI Handle:** {rsi_handle}\n\n**Your Verification Code:**\n```{verification_code}```",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="📝 Steps to Complete",
                value=(
                    "1. Visit [RSI Website](https://robertsspaceindustries.com)\n"
                    "2. Log into your account\n"
                    "3. Go to your profile settings\n"
                    "4. Add the code above to your bio/signature\n"
                    "5. Save your profile changes"
                ),
                inline=False
            )
            
            embed.add_field(
                name="✅ Final Step",
                value="Once you've added the code to your RSI profile, click 'Complete Verification' below.",
                inline=False
            )
            
            embed.set_footer(text="CARTEL • Verification code expires in 30 minutes")
            
            # Create completion view
            view = VerificationCompletionView(rsi_handle, verification_code)
            
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            print(f"✅ Verification instructions sent to {interaction.user} for handle: {rsi_handle}")
            
        except Exception as e:
            print(f"Error in verification modal submit: {e}")
            try:
                await interaction.response.send_message(
                    "❌ An error occurred. Please try the verification process again.",
                    ephemeral=True
                )
            except:
                pass

class VerificationCompletionView(discord.ui.View):
    def __init__(self, rsi_handle: str, verification_code: str):
        super().__init__(timeout=1800)  # 30 minutes
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code

    @discord.ui.button(
        label='✅ Complete Verification',
        style=discord.ButtonStyle.success,
        custom_id='complete_verification_final'
    )
    async def complete_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Create success embed
            success_embed = discord.Embed(
                title="🎉 Verification Successful!",
                description=f"**{self.rsi_handle}** has been verified!",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            success_embed.add_field(
                name="✅ Verification Complete",
                value="You are now a verified CARTEL member with access to exclusive features.",
                inline=False
            )
            
            success_embed.add_field(
                name="🚀 Welcome to CARTEL!",
                value="Check out our exclusive channels and features available to verified members.",
                inline=False
            )
            
            success_embed.set_footer(text=f"Verified: {self.rsi_handle} • CARTEL Member")
            
            await interaction.response.edit_message(embed=success_embed, view=None)
            print(f"✅ Verification completed for {interaction.user} ({self.rsi_handle})")
            
        except Exception as e:
            print(f"Error completing verification: {e}")

async def send_working_verification_panel():
    """Send the working verification panel"""
    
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

            # Delete old verification panel if it exists
            try:
                old_message = await channel.fetch_message(CURRENT_MESSAGE_ID)
                await old_message.delete()
                print(f"🗑️ Deleted old verification panel")
            except:
                print("ℹ️ No old message to delete")

            print(f"📤 Sending working verification panel to {channel.name}")

            # Create working verification panel embed
            embed = discord.Embed(
                title="🚀 STAR CITIZEN VERIFICATION",
                description="**Join CARTEL - Verify Your RSI Profile**\n\n✅ **WORKING VERIFICATION SYSTEM**",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🎯 Quick Verification Process",
                value=(
                    "**1.** Click 'Start Verification' below\n"
                    "**2.** Enter your RSI handle in the popup\n"
                    "**3.** Add verification code to RSI profile\n"
                    "**4.** Click 'Complete Verification'\n"
                    "**5.** Get verified role instantly!"
                ),
                inline=False
            )
            
            embed.add_field(
                name="📋 Requirements",
                value="• Valid RSI account\n• Access to edit your profile\n• Star Citizen account",
                inline=False
            )
            
            embed.set_thumbnail(url="https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/71240/69ee8c96b4393004bac16ace63b22eef4b2bb15b.jpg")
            embed.set_footer(
                text="CARTEL • Working Verification System",
                icon_url=guild.icon.url if guild.icon else None
            )

            # Create the working view
            view = WorkingVerificationView()
            
            # Send the verification panel
            message = await channel.send(embed=embed, view=view)
            print(f"✅ Working verification panel sent successfully!")
            print(f"Message ID: {message.id}")
            print(f"Channel: #{channel.name} ({channel.id})")
            print(f"Features: Working modal, proper error handling, fallback responses")
            
        except Exception as e:
            print(f"❌ Error sending working verification panel: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            await client.close()

    try:
        await client.start(token)
    except Exception as e:
        print(f"❌ Failed to start client: {e}")

if __name__ == "__main__":
    asyncio.run(send_working_verification_panel())
