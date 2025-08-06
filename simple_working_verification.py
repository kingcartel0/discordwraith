#!/usr/bin/env python3
"""
Simple working verification with direct modal response
"""

import discord
import asyncio
import os
from datetime import datetime, timezone

class SimpleVerificationModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Enter Your RSI Handle", timeout=300)
        
        self.rsi_handle = discord.ui.TextInput(
            label="RSI Handle",
            placeholder="Enter your RSI handle (e.g., CitizenName)",
            max_length=50,
            required=True
        )
        self.add_item(self.rsi_handle)

    async def on_submit(self, interaction: discord.Interaction):
        rsi_handle = self.rsi_handle.value.strip()
        
        embed = discord.Embed(
            title="✅ RSI Handle Received",
            description=f"Thank you! We received your RSI handle: **{rsi_handle}**",
            color=0x00ff00,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(
            name="Next Steps",
            value="Your verification request is being processed. A moderator will review it soon.",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

class SimpleVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label='🚀 Start Verification',
        style=discord.ButtonStyle.primary,
        custom_id='simple_verification_button'
    )
    async def simple_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"Simple verification button clicked by {interaction.user.display_name}")
        
        try:
            await interaction.response.send_modal(SimpleVerificationModal())
            print("Modal sent successfully")
        except Exception as e:
            print(f"Error sending modal: {e}")
            embed = discord.Embed(
                title="🔧 Verification System",
                description="Please type your RSI handle (Star Citizen username) here.",
                color=0x00ff00
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

async def deploy_simple_verification():
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("No Discord token found")
        return

    intents = discord.Intents.default()
    intents.message_content = True
    
    client = discord.Client(intents=intents)

    @client.event
    async def on_ready():
        print(f"Simple verification connected as {client.user}")
        
        guild = client.get_guild(872042429472178208)
        channel = guild.get_channel(1383191739010908270)
        
        print(f"Deploying simple verification panel to {channel.name}")

        embed = discord.Embed(
            title="🚀 STAR CITIZEN VERIFICATION",
            description="**Simple Verification System - Test**",
            color=0x00ff41,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(
            name="🎯 Instructions",
            value="Click the button below to start verification",
            inline=False
        )

        view = SimpleVerificationView()
        message = await channel.send(embed=embed, view=view)
        print(f"Simple verification panel deployed: {message.id}")
        
        await client.close()

    @client.event
    async def on_interaction(interaction: discord.Interaction):
        print(f"Simple bot - Interaction: {interaction.type}")
        if interaction.type == discord.InteractionType.component:
            custom_id = interaction.data.get('custom_id', 'unknown')
            print(f"Simple bot - Button: {custom_id} by {interaction.user.display_name}")

    await client.start(token)

if __name__ == "__main__":
    asyncio.run(deploy_simple_verification())