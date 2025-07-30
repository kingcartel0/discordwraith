#!/usr/bin/env python3
"""
Post Star Citizen verification panel to specified channel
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

class VerificationView(discord.ui.View):
    """Star Citizen verification panel view"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="✅ Verify Account", style=discord.ButtonStyle.success, custom_id="verify_sc_account")
    async def verify_account(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle verification button click"""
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
            title="🚀 Verification Process Started",
            description=f"Processing verification for RSI Handle: **{handle}**",
            color=0x00d4ff
        )
        
        embed.add_field(
            name="📋 Next Steps",
            value=(
                "1. Visit your RSI profile page\n"
                "2. Add verification code to your biography\n"
                "3. Return here to complete verification\n"
                "4. Wait for admin approval"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🔗 RSI Profile",
            value=f"[Visit Your Profile](https://robertsspaceindustries.com/citizens/{handle})",
            inline=False
        )
        
        embed.set_footer(text="CARTEL • Star Citizen Organization")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def post_verification_panel():
    """Post the Star Citizen verification panel"""
    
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
            
            print(f"📤 Posting verification panel to {channel.name}")
            
            # Create embed
            embed = discord.Embed(
                title="🚀 Star Citizen Verification",
                description="Verify your Star Citizen account to access exclusive CARTEL content and channels.",
                color=0x00d4ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🎯 Requirements",
                value="• Valid Star Citizen account\n• RSI Handle required\n• CARTEL organization membership preferred",
                inline=False
            )
            
            embed.add_field(
                name="✅ Benefits",
                value="• Access to member channels\n• Exclusive ship information\n• CARTEL organization events\n• Premium Discord features",
                inline=False
            )
            
            embed.add_field(
                name="📋 Verification Process",
                value="1. Click 'Verify Account' below\n2. Enter your RSI handle\n3. Add verification code to RSI bio\n4. Wait for admin approval",
                inline=False
            )
            
            embed.set_footer(text="CARTEL • Star Citizen Organization")
            embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/872042429937754112/1396940729879756850/attachment-1.png")
            
            # Create view with verification button
            view = VerificationView()
            
            # Post the panel
            message = await channel.send(embed=embed, view=view)
            
            print(f"✅ Verification panel posted successfully (Message ID: {message.id})")
            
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
    asyncio.run(post_verification_panel())