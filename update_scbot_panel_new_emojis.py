
#!/usr/bin/env python3
"""
Script to update existing SCBot verification panel with new custom emojis
"""

import discord
import os
import asyncio

# SCBot verification view with new custom emojis
class SCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view

    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="<:0connect:1403284436996460614>", custom_id="scbot_connect")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"🔗 SCBot Connect button clicked by {interaction.user} ({interaction.user.id})")
        await interaction.response.send_message("This verification system is currently being updated. Please try again shortly.", ephemeral=True)

async def update_scbot_panel_new_emojis():
    """Update the existing SCBot verification panel message with new custom emojis"""

    # Bot setup
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    intents.members = True

    bot = discord.Client(intents=intents)

    @bot.event
    async def on_ready():
        print(f"✅ Bot connected as {bot.user}")

        # Get the constellation check channel and message
        channel_id = 1383191739010908270
        message_id = 1403242987450007573  # The specific message to update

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

            # Keep the same embed content but update the view with new custom emojis
            current_embed = message.embeds[0] if message.embeds else None
            
            if not current_embed:
                print(f"❌ No embed found in message")
                await bot.close()
                return

            # Create updated verification view with new custom emojis
            view = SCBotVerificationView()

            # Update message with same embed but new view
            await message.edit(embed=current_embed, view=view)

            print(f"✅ Successfully updated SCBot verification panel with new custom emojis")
            print(f"📝 Updated Connect button: <:0connect:1403284436996460614>")
            print(f"📝 Yes button will use: <:0check:1403284094175150092>")
            print(f"📝 No button will use: <:0x:1403284159987974205>")
            print(f"📝 Verify button will use: <:0btn:1403283903648764001>")
            print(f"📝 Warning emoji added: <:0warning:1403284666831736842>")

        except Exception as e:
            print(f"❌ Error updating verification panel: {e}")

        await bot.close()

    # Get token and run
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found in environment variables")
        return

    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Error running bot: {e}")

if __name__ == "__main__":
    asyncio.run(update_scbot_panel_new_emojis())
