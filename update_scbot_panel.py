#!/usr/bin/env python3
"""
Script to update SCBot verification panel with working verification flow from main bot
"""

import discord
import os
import asyncio

async def update_scbot_panel():
    """Update the SCBot verification panel message"""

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
        message_id = 1403124604498608303  # Current SCBot panel message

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

            # Create SCBot-style verification embed with proper markdown
            embed = discord.Embed(color=0x1e40af)
            embed.add_field(
                name="CARTEL",
                value="<:000000:1396940729879756850> **Requirements:**\n\n<:Legatus:1396940729879756850> MUST BE [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1396940729879756850> MUST HAVE A [GAME PACKAGE](https://robertsspaceindustries.com/pledge)\n<:recruit:1396940729879756850> MUST BE VERIFIED VIA https://discord.com/channels/872042429472178208/1383191739010908270\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
                inline=False
            )

            # Create the verification view for the panel
            from utils.sc_verification_views import SCBotVerificationView
            view = SCBotVerificationView()

            # Update message with corrected embed and functional view
            await message.edit(embed=embed, view=view)

            print(f"✅ Successfully updated SCBot verification panel")
            print(f"📝 Removed old view - main bot handles verification now")

        except Exception as e:
            print(f"❌ Error updating verification panel: {e}")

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
    asyncio.run(update_scbot_panel())