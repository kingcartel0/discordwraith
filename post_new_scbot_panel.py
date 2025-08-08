#!/usr/bin/env python3
"""
Script to post a new SCBot verification panel to constellation channel
"""

import discord
import os
import asyncio

# SCBot verification view (same as in bot.py)
class SCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view

    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="🔗", custom_id="scbot_connect")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"🔗 SCBot Connect button clicked by {interaction.user} ({interaction.user.id})")
        await interaction.response.send_message("This verification system is currently being updated. Please try again shortly.", ephemeral=True)

async def post_new_scbot_panel():
    """Post a new SCBot verification panel to constellation channel"""

    # Bot setup
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    intents.members = True

    bot = discord.Client(intents=intents)

    @bot.event
    async def on_ready():
        print(f"✅ Bot connected as {bot.user}")

        # Constellation check channel
        channel_id = 1383191739010908270
        
        channel = bot.get_channel(channel_id)

        if not channel:
            print(f"❌ Channel {channel_id} not found")
            await bot.close()
            return

        print(f"📍 Found channel: {channel.name} in {channel.guild.name}")

        try:
            # Create SCBot-style verification embed with updated markdown
            embed = discord.Embed(color=0x1e40af)
            embed.add_field(
                name="CARTEL",
                value="<:daytime:1396940729879756850> **Requirements:**\n\n<:daytime:1396940729879756850> MUST BE [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:daytime:1396940729879756850> MUST HAVE A [GAME PACKAGE](https://robertsspaceindustries.com/pledge)\n<:daytime:1396940729879756850> MUST BE VERIFIED VIA <#1383191739010908270>\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
                inline=False
            )
            
            # Add big image and thumbnail
            embed.set_image(url="https://media.discordapp.net/attachments/1383191739010908270/1402859062264184932/Screenshot_2025-02-01_at_12.59.17_PM.png?ex=67cf9fce&is=67ce4e4e&hm=c0b6654b09b8d6a38f01b20d85c8d4a02b55e54afe9c38ce49def8c7eeb3e61a&=&format=webp&quality=lossless&width=960&height=540")
            embed.set_thumbnail(url="https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/71240/69ee8c96b4393004bac16ace63b22eef4b2bb15b.jpg")

            # Create the verification view
            view = SCBotVerificationView()

            # Post new panel
            message = await channel.send(embed=embed, view=view)

            print(f"✅ Successfully posted new SCBot verification panel")
            print(f"📝 Message ID: {message.id}")

        except Exception as e:
            print(f"❌ Error posting verification panel: {e}")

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
    asyncio.run(post_new_scbot_panel())