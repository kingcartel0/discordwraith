#!/usr/bin/env python3
"""
Script to send SCBot verification panel to constellation check channel
"""

import discord
import os
import asyncio

# Define the SCBot verification view directly
class SCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view
    
    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="🔗", custom_id="sc_connect_button")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"Connect button clicked by {interaction.user}")
        embed = discord.Embed(
            description="Verification system is ready! Use the main bot to complete verification.",
            color=0x5865F2
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def send_verification_panel():
    """Send SCBot verification panel to constellation check channel"""
    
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
        channel = bot.get_channel(channel_id)
        
        if not channel:
            print(f"❌ Channel {channel_id} not found")
            await bot.close()
            return
        
        print(f"📍 Found channel: {channel.name} in {channel.guild.name}")
        
        try:
            # Create SCBot-style verification embed
            embed = discord.Embed(color=0x1e40af)
            embed.add_field(
                name="CARTEL",
                value="Exploration.",
                inline=False
            )
            embed.set_image(url="https://i.ibb.co/RkfkWBd9/correctbanner.jpg")
            
            # Send with persistent verification button
            view = SCBotVerificationView()
            message = await channel.send(embed=embed, view=view)
            
            print(f"✅ Successfully sent SCBot verification panel to {channel.mention}")
            print(f"📝 Message ID: {message.id}")
            
        except Exception as e:
            print(f"❌ Error sending verification panel: {e}")
        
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
    asyncio.run(send_verification_panel())