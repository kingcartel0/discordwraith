#!/usr/bin/env python3
"""
Quick script to add giveaway button to existing verification announcement
"""

import asyncio
import discord
from discord import ui
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GiveawayView(ui.View):
    """View for the Recent Giveaways button"""
    
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view
    
    @ui.button(label="🎁 Recent Giveaways", style=discord.ButtonStyle.secondary, custom_id="recent_giveaways")
    async def recent_giveaways_button(self, interaction: discord.Interaction, button: ui.Button):
        """Show recent giveaways when button is clicked"""
        
        # Create giveaway embed
        embed = discord.Embed(
            title="🎁 Recent Giveaways",
            description="Here are our latest community giveaways with proof screenshots!",
            color=0x7289da
        )
        
        # Add giveaway items
        embed.add_field(
            name="🎭 Discord Profile Nameplates",
            value="• 1x Bonsai Nameplate ($4.99)\n• 1x Starfall Tides Nameplate ($4.99)\n• 1x Mini Goku Nameplate ($5.99)",
            inline=False
        )
        
        embed.add_field(
            name="🎮 Gaming",
            value="• 2x Battlefield 6 - Standard Edition (Steam) - $59.99 each\n• 1x The Crew Motorfest - Ultimate Edition (Ubisoft Connect) - $119.99",
            inline=False
        )
        
        embed.add_field(
            name="💎 Discord Nitro",
            value="• 7x Discord Nitro ($9.99 each) - Total: $69.93",
            inline=False
        )
        
        embed.add_field(
            name="💰 Total Value",
            value="**$345.87** in prizes given away!",
            inline=False
        )
        
        embed.add_field(
            name="📅 Giveaway Period",
            value="Since <t:1722470400:D>",
            inline=False
        )
        
        # Add Discord nameplate showcase image
        embed.set_image(url="https://a55d1a42-bb53-4b4c-a3e9-6d553aa5e9e5-00-7x4fn4gc2b9c.kirk.replit.dev/static/discord_nameplates.png")
        embed.set_thumbnail(url="https://assets-global.website-files.com/6257adef93867e50d84d30e2/636e0a6918e57475a843f59f_icon_clyde_black_RGB.svg")  # Discord logo
        
        embed.add_field(
            name="📸 Proof Screenshots",
            value="[Discord Nameplate Giveaway Proof](https://imgur.com/gallery/giveaway-proof-discord-gg-cartel-pKef0PT) • [Gaming Giveaway Proof](https://i.imgur.com/proof2) • [Nitro Giveaway Proof](https://i.imgur.com/proof3)",
            inline=False
        )
        
        embed.set_footer(text="CARTEL • More giveaways coming soon!")
        
        # Send as ephemeral response
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def add_button_to_messages():
    """Add giveaway button to recent verification messages"""
    try:
        # Set up Discord intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True

        bot = discord.Client(intents=intents)

        @bot.event
        async def on_ready():
            logger.info(f"🔗 Button adder connected as {bot.user}")

            guild_id = 872042429472178208
            channel_id = 1373451738379583529

            # Add persistent view for giveaway button
            bot.add_view(GiveawayView())

            guild = bot.get_guild(guild_id)
            if not guild:
                logger.error("Guild not found")
                await bot.close()
                return

            channel = guild.get_channel(channel_id)
            if not channel:
                logger.error("Channel not found")
                await bot.close()
                return

            # Look for verification announcement messages in the last 50 messages
            async for message in channel.history(limit=50):
                if (message.author.id == bot.user.id and 
                    message.embeds and 
                    len(message.embeds) > 0 and
                    "NEXT ROUND OF VERIFICATIONS" in message.embeds[0].title):
                    
                    logger.info(f"Found verification message: {message.id}")
                    
                    # Add the giveaway view to this message
                    view = GiveawayView()
                    try:
                        await message.edit(view=view)
                        logger.info(f"✅ Added giveaway button to message {message.id}")
                        break
                    except discord.HTTPException as e:
                        logger.error(f"Failed to edit message {message.id}: {e}")
            
            await bot.close()

        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")

    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(add_button_to_messages())