#!/usr/bin/env python3
"""
Post the existing Star Citizen verification panel (same as bot command) to specified channel
"""

import asyncio
import discord
import os
from datetime import datetime, timezone

# Configure intents
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

# Bot configuration
GUILD_ID = 872042429472178208
CHANNEL_ID = 1383191739010908270  # Target channel for verification panel

class VerificationPanelView(discord.ui.View):
    """The exact same verification view used in the Discord bot"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="🚀 Start Verification", style=discord.ButtonStyle.success, custom_id="start_verification_btn")
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle start verification button click"""
        await interaction.response.send_modal(VerificationModal())

class VerificationModal(discord.ui.Modal):
    """Modal for RSI handle input"""
    
    def __init__(self):
        super().__init__(title="Star Citizen Verification")
        
        self.rsi_handle = discord.ui.TextInput(
            label="RSI Handle",
            placeholder="Enter your RSI handle (e.g. YourHandle)",
            required=True,
            max_length=50
        )
        self.add_item(self.rsi_handle)
    
    async def on_submit(self, interaction: discord.Interaction):
        handle = self.rsi_handle.value.strip()
        
        embed = discord.Embed(
            title="🚀 Star Citizen Verification",
            description=f"Starting verification process for RSI Handle: `{handle}`",
            color=0x00d4ff
        )
        
        embed.add_field(
            name="📋 Next Steps",
            value="1. Visit your RSI profile\n2. Add verification code to your bio\n3. Return here to complete verification",
            inline=False
        )
        
        embed.add_field(
            name="🔗 RSI Profile",
            value=f"[Visit Profile](https://robertsspaceindustries.com/citizens/{handle})",
            inline=False
        )
        
        embed.set_footer(text="CARTEL • Star Citizen Verification")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def post_existing_verification_panel():
    """Post the existing verification panel (same as Discord bot command)"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return
    
    # Initialize bot
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"🤖 Connected as {bot.user}")
        
        try:
            # Get guild and channel
            guild = bot.get_guild(GUILD_ID)
            if not guild:
                print(f"❌ Guild {GUILD_ID} not found")
                await bot.close()
                return
            
            channel = guild.get_channel(CHANNEL_ID)
            if not channel:
                print(f"❌ Channel {CHANNEL_ID} not found")
                await bot.close()
                return
            
            print(f"📤 Posting existing verification panel to {channel.name}")
            
            # Create embed (same as utils/sc_commands.py)
            embed = discord.Embed(
                title="🚀 CARTEL Organization Verification",
                description="Welcome to CARTEL! To gain access to member channels, you must verify your Star Citizen organization membership.",
                color=0x00d4ff
            )
            
            embed.add_field(
                name="📋 Requirements",
                value="• Active CARTEL organization member\n• Public RSI profile\n• Valid Star Citizen account",
                inline=False
            )
            
            embed.add_field(
                name="🔧 How to Verify",
                value="1. Click the 'Start Verification' button below\n2. Follow the instructions to add code to your RSI profile\n3. Complete the verification process\n4. Receive your verified member role automatically",
                inline=False
            )
            
            embed.add_field(
                name="❓ Need Help?",
                value="Contact a staff member if you encounter any issues during verification.",
                inline=False
            )
            
            embed.set_footer(text="CARTEL • Star Citizen Organization")
            embed.set_thumbnail(url="https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/71240/69ee8c96b4393004bac16ace63b22eef4b2bb15b.jpg")
            
            # Create view with verification button (same as bot)
            view = VerificationPanelView()
            
            # Post the panel
            message = await channel.send(embed=embed, view=view)
            
            print(f"✅ Existing verification panel posted successfully (Message ID: {message.id})")
            
        except discord.Forbidden:
            print("❌ No permission to send message to this channel")
        except discord.HTTPException as e:
            print(f"❌ Discord HTTP error: {e}")
        except Exception as e:
            print(f"❌ Error posting panel: {e}")
        finally:
            await bot.close()
    
    # Start bot
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Bot connection error: {e}")

if __name__ == "__main__":
    asyncio.run(post_existing_verification_panel())