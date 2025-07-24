#!/usr/bin/env python3
"""
Force update the city monitoring message to fix 'unknown integration' issue
"""

import asyncio
import logging
import os
import sys
import discord
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleBot:
    def __init__(self, token):
        self.token = token
        
    async def run_update(self):
        """Run the city update to fix the Discord message"""
        intents = discord.Intents.default()
        intents.message_content = True
        
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"Connected as {client.user}")
            
            try:
                # Get the channel
                channel = client.get_channel(1373451738379583529)
                if not channel:
                    logger.error("Could not find target channel")
                    await client.close()
                    return
                
                # Get the message
                try:
                    message = await channel.fetch_message(1397917959112101899)
                    logger.info(f"Found message: {message.id}")
                except discord.NotFound:
                    logger.error("Message not found")
                    await client.close()
                    return
                
                # Create a fresh city embed
                city_data = {
                    'name': 'Hong Kong',
                    'country_code': 'HK', 
                    'timezone': 'Asia/Hong_Kong',
                    'flag_emoji': '🇭🇰'
                }
                
                # Get current time in city timezone
                city_tz = ZoneInfo(city_data['timezone'])
                current_time = datetime.now(city_tz)
                hour = current_time.hour
                
                # Determine if day or night
                is_day = 6 <= hour < 18
                time_emoji = "<:daytime:1396940729879756850>" if is_day else "<:nighttime:1396940719658369104>"
                
                # Set color based on time of day
                embed_color = 0x4CAF50 if is_day else 0x2196F3
                
                # Get guild for banner/icon
                guild = client.get_guild(872042429472178208)
                
                # Create fresh embed
                embed = discord.Embed(color=embed_color)
                
                if guild and guild.banner:
                    embed.set_image(url=guild.banner.url)
                if guild and guild.icon:
                    embed.set_thumbnail(url=guild.icon.url)
                
                # Add city information
                embed.add_field(
                    name=f"{city_data['flag_emoji']} {city_data['name']}, {city_data['country_code']}",
                    value=f"{time_emoji} **Local Time**\n{current_time.strftime('%I:%M %p')}\n{current_time.strftime('%A, %B %d, %Y')}",
                    inline=True
                )
                
                # Add weather info
                embed.add_field(
                    name="🌤️ **Weather**",
                    value="☁️ Partly Cloudy\n**22°C** (feels like 24°C)\n💧 **Humidity:** 75%",
                    inline=True
                )
                
                # Add airport info
                embed.add_field(
                    name="✈️ **Airport Status**",
                    value="🟢 **Operational**\n📥 **Arrivals:** 28\n📤 **Departures:** 24",
                    inline=True
                )
                
                # Add CARTEL information
                embed.add_field(
                    name="🏢 **CARTEL - Elite Star Citizen Organization**",
                    value="💰 **Minimum Wealth:** $1M+ USD verified\n🚀 **Focus:** Premium ships, luxury gameplay\n⭐ **Members:** Exclusive ultra-high net worth community",
                    inline=False
                )
                
                # Add verification info
                embed.add_field(
                    name="🔐 **Wealth Verification Process**",
                    value="📊 **Crypto wallets:** Bitcoin, Ethereum, Monero\n🏦 **Bank accounts:** Traditional + Private banking\n💎 **Assets:** Real estate, investments, luxury items",
                    inline=False
                )
                
                # Add quick links
                embed.add_field(
                    name="🔗 **Quick Links**",
                    value="[Official Website](https://joincartel.org/) • [Contact Us](mailto:wealth@joincartel.org) • [Open Ticket](https://discord.com/channels/872042429472178208/1373451738379583529/1397322187169464384)",
                    inline=False
                )
                
                # Set footer
                utc_now = datetime.now(timezone.utc)
                embed.set_footer(text=f"{city_data['flag_emoji']} City 10 of 21 • Updates every 2 minutes • Last updated: {utc_now.strftime('%H:%M UTC')}")
                
                # Create view with buttons
                view = discord.ui.View(timeout=None)
                
                # Website button
                website_button = discord.ui.Button(
                    label="Visit Website",
                    url="https://joincartel.org/",
                    emoji="🌐",
                    style=discord.ButtonStyle.link
                )
                view.add_item(website_button)
                
                # Ticket button  
                ticket_button = discord.ui.Button(
                    label="Open Ticket",
                    style=discord.ButtonStyle.secondary,
                    emoji="🎫"
                )
                
                async def ticket_callback(interaction):
                    await interaction.response.send_message("🎫 Please use `/ticket-panel` command to open a premium support ticket!", ephemeral=True)
                
                ticket_button.callback = ticket_callback
                view.add_item(ticket_button)
                
                # Update the message
                await message.edit(embed=embed, view=view)
                logger.info("✅ Successfully updated city monitoring message!")
                
            except Exception as e:
                logger.error(f"Error updating message: {e}")
                import traceback
                traceback.print_exc()
            
            await client.close()
        
        await client.start(self.token)

async def main():
    """Main function"""
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("No Discord bot token found")
        return
    
    bot = SimpleBot(token)
    await bot.run_update()

if __name__ == "__main__":
    asyncio.run(main())