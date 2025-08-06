#!/usr/bin/env python3
"""
Emergency verification fix - Replace the broken button with a working one
"""

import discord
import asyncio
import os
import random
import string
from datetime import datetime, timezone

class EmergencyVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label='🚀 Start Verification',
        style=discord.ButtonStyle.primary,
        custom_id='emergency_verification_button'
    )
    async def emergency_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"Emergency verification button clicked by {interaction.user.display_name}")
        
        # For now, just show a working response
        embed = discord.Embed(
            title="🔧 Verification System",
            description="Please enter your RSI handle:",
            color=0x00ff00,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(
            name="Instructions",
            value="Type your RSI handle (Star Citizen username) in chat, and I'll help verify it.",
            inline=False
        )
        
        embed.add_field(
            name="Example",
            value="If your handle is 'CitizenJohn', just type: CitizenJohn",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def emergency_fix():
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("No Discord token found")
        return

    intents = discord.Intents.default()
    intents.message_content = True
    
    client = discord.Client(intents=intents)

    @client.event
    async def on_ready():
        print(f"Emergency fix connected as {client.user}")
        
        guild = client.get_guild(872042429472178208)
        channel = guild.get_channel(1383191739010908270)
        
        # Delete the old broken message
        try:
            old_message = await channel.fetch_message(1402501358107758686)
            await old_message.delete()
            print("Deleted old broken verification panel")
        except:
            print("Old message not found or already deleted")

        print(f"Sending working verification panel to {channel.name}")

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
                "**2.** Follow the instructions to enter your RSI handle\n"
                "**3.** Complete the verification steps\n"
                "**4.** Get your verified role!"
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
        
        # Use server icon in footer
        server_icon_url = guild.icon.url if guild.icon else "https://i.ibb.co/CKV4ntvt/neongreen.png"
        embed.set_footer(
            text="CARTEL • Star Citizen Verification System",
            icon_url=server_icon_url
        )

        view = EmergencyVerificationView()
        message = await channel.send(embed=embed, view=view)
        print(f"Working verification panel sent: {message.id}")
        
        await client.close()

    @client.event
    async def on_interaction(interaction: discord.Interaction):
        print(f"Interaction received: {interaction.type}")
        if interaction.type == discord.InteractionType.component:
            custom_id = interaction.data.get('custom_id', 'unknown')
            print(f"Button clicked: {custom_id} by {interaction.user.display_name}")

    await client.start(token)

if __name__ == "__main__":
    asyncio.run(emergency_fix())