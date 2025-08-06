#!/usr/bin/env python3
"""
Test script to create a fresh verification button that definitely works
"""

import discord
import asyncio
import os
from datetime import datetime, timezone

class WorkingVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label='🚀 Start Verification (Test)',
        style=discord.ButtonStyle.primary,
        custom_id='test_verification_button'
    )
    async def test_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"Button clicked by {interaction.user.display_name}")
        
        embed = discord.Embed(
            title="✅ Button Working!",
            description="The verification button is working correctly.",
            color=0x00ff00,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(
            name="Next Step",
            value="Now we can implement the full verification flow.",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def test_button():
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("No Discord token found")
        return

    intents = discord.Intents.default()
    intents.message_content = True
    
    client = discord.Client(intents=intents)

    @client.event
    async def on_ready():
        print(f"Connected as {client.user}")
        
        guild = client.get_guild(872042429472178208)
        if not guild:
            print("Guild not found")
            await client.close()
            return

        channel = guild.get_channel(1383191739010908270)
        if not channel:
            print("Channel not found")
            await client.close()
            return

        print(f"Sending test button to {channel.name}")

        embed = discord.Embed(
            title="🧪 Button Test",
            description="Testing if verification button interaction works",
            color=0xffaa00,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(
            name="Instructions",
            value="Click the button below to test if interactions are working",
            inline=False
        )

        view = WorkingVerificationView()
        message = await channel.send(embed=embed, view=view)
        print(f"Test message sent: {message.id}")
        
        # Keep the bot running to handle interactions
        print("Bot is running. Click the test button!")

    @client.event
    async def on_interaction(interaction: discord.Interaction):
        print(f"Interaction received: {interaction.type}")
        if interaction.type == discord.InteractionType.component:
            custom_id = interaction.data.get('custom_id', 'unknown')
            print(f"Button clicked: {custom_id} by {interaction.user.display_name}")

    await client.start(token)

if __name__ == "__main__":
    asyncio.run(test_button())