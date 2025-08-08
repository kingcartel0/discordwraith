
#!/usr/bin/env python3
"""
Send SCBot verification panel to constellation channel
"""

import discord
import os
import asyncio
from dotenv import load_dotenv

load_dotenv()

class SCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view

    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="<:0connect:1403284436996460614>", custom_id="scbot_connect")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Verification system is ready! Please use the main bot verification.", ephemeral=True)

async def send_constellation_panel():
    """Send SCBot panel to constellation channel"""
    
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return
    
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"✅ Connected as {bot.user}")
        
        # Constellation channel
        channel_id = 1383191739010908270
        channel = bot.get_channel(channel_id)
        
        if not channel:
            print(f"❌ Channel {channel_id} not found")
            await bot.close()
            return
        
        print(f"📍 Found channel: {channel.name}")
        
        # Create SCBot-style verification embed
        embed = discord.Embed(color=0x5865F2, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")
        embed.add_field(
            name="**ORG Requirements:**",
            value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:recruit:1396441402719600650> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
            inline=False
        )
        embed.set_image(url="https://i.ibb.co/qL4kYG9V/0bigimage.png")
        embed.set_thumbnail(url="https://i.ibb.co/Lz53FW16/0CIGLOL.jpg")
        
        # Send with verification button
        view = SCBotVerificationView()
        message = await channel.send(embed=embed, view=view)
        
        print(f"✅ SCBot panel sent to constellation channel")
        print(f"📝 Message ID: {message.id}")
        
        await bot.close()
    
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(send_constellation_panel())
