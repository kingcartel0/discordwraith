#!/usr/bin/env python3
"""
Post working Star Citizen verification panel that uses the main bot's persistent views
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

class WorkingVerificationView(discord.ui.View):
    """Working verification view that matches the main bot's system"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="✅ Verify Account", style=discord.ButtonStyle.success, custom_id="verify_account")
    async def verify_account(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle verification button click - this matches the persistent views system"""
        try:
            # This will be handled by the main bot's persistent views system
            await interaction.response.send_modal(VerificationModal())
        except Exception as e:
            print(f"Error in verification: {e}")
            try:
                await interaction.response.send_message("❌ Verification system temporarily unavailable. Please try again later.", ephemeral=True)
            except:
                pass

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
        
        # Generate verification code
        import random
        import string
        verification_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        
        embed = discord.Embed(
            title="🚀 Star Citizen Verification Started",
            description=f"**RSI Handle:** {handle}\n**Verification Code:** `{verification_code}`",
            color=0x00d4ff
        )
        
        embed.add_field(
            name="📋 Next Steps",
            value=(
                f"1. Visit [your RSI profile](https://robertsspaceindustries.com/citizens/{handle})\n"
                f"2. Add this code to your biography: `{verification_code}`\n"
                f"3. Wait for automatic verification (usually within minutes)\n"
                f"4. You'll receive the **Star Citizen** role when verified"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🎯 Organization Check",
            value="• System will check for **CARTEL** organization membership\n• Profile confirmation required\n• Nickname will auto-change to RSI handle",
            inline=False
        )
        
        embed.set_footer(text="CARTEL • Star Citizen Organization")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def post_working_verification_panel():
    """Post the working verification panel"""
    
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
            
            print(f"📤 Posting working verification panel to {channel.name}")
            
            # Create proper CARTEL verification embed
            embed = discord.Embed(
                title="🚀 CARTEL Organization Verification",
                description="Welcome to CARTEL! To access member channels and features, verify your Star Citizen organization membership.",
                color=0x00d4ff
            )
            
            embed.add_field(
                name="📋 Requirements",
                value="• Active **CARTEL** organization member\n• Public RSI profile\n• Valid Star Citizen account",
                inline=False
            )
            
            embed.add_field(
                name="✅ Verification Features",
                value="• **Profile Confirmation** - Verify RSI handle\n• **Nickname Auto-change** - Updates to RSI handle\n• **Organization Detection** - Checks CARTEL membership\n• **Role Assignment** - Automatic Star Citizen role",
                inline=False
            )
            
            embed.add_field(
                name="🔧 How to Verify",
                value="1. Click **Verify Account** below\n2. Enter your RSI handle\n3. Add verification code to RSI bio\n4. System automatically verifies and assigns role",
                inline=False
            )
            
            embed.add_field(
                name="⚙️ Admin Commands",
                value="• `/setorg` - Configure organization name\n• `/setrole` - Set verified role name\n• Use these to customize verification settings",
                inline=False
            )
            
            embed.set_footer(text="CARTEL • Star Citizen Organization • Auto-verification enabled")
            embed.set_thumbnail(url="https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/71240/69ee8c96b4393004bac16ace63b22eef4b2bb15b.jpg")
            
            # Create view with working verification button
            view = WorkingVerificationView()
            
            # Post the panel
            message = await channel.send(embed=embed, view=view)
            
            print(f"✅ Working verification panel posted successfully (Message ID: {message.id})")
            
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
        print(f"❌ Failed to start bot: {e}")

if __name__ == "__main__":
    asyncio.run(post_working_verification_panel())