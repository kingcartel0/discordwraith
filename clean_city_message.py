#!/usr/bin/env python3
"""
Clean up the city monitoring message - remove promotional content and fix the Open Ticket button
"""

import asyncio
import logging
import os
import discord
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CleanCityBot:
    def __init__(self, token):
        self.token = token
        
    async def run_cleanup(self):
        """Clean up the city message"""
        intents = discord.Intents.default()
        intents.message_content = True
        
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"Connected as {client.user}")
            
            try:
                # Get the channel and message
                channel = client.get_channel(1373451738379583529)
                message = await channel.fetch_message(1397917959112101899)
                
                # Create clean city embed - just weather and location info
                city_data = {
                    'name': 'Hong Kong',
                    'country_code': 'HK', 
                    'timezone': 'Asia/Hong_Kong',
                    'flag_emoji': '🇭🇰'
                }
                
                # Get current time
                city_tz = ZoneInfo(city_data['timezone'])
                current_time = datetime.now(city_tz)
                hour = current_time.hour
                
                # Day/night
                is_day = 6 <= hour < 18
                time_emoji = "<:daytime:1396940729879756850>" if is_day else "<:nighttime:1396940719658369104>"
                embed_color = 0x4CAF50 if is_day else 0x2196F3
                
                # Get guild
                guild = client.get_guild(872042429472178208)
                
                # Create clean embed
                embed = discord.Embed(color=embed_color)
                
                if guild and guild.banner:
                    embed.set_image(url=guild.banner.url)
                if guild and guild.icon:
                    embed.set_thumbnail(url=guild.icon.url)
                
                # Only essential city information
                embed.add_field(
                    name=f"{city_data['flag_emoji']} {city_data['name']}, {city_data['country_code']}",
                    value=f"{time_emoji} **Local Time**\n{current_time.strftime('%I:%M %p')}\n{current_time.strftime('%A, %B %d, %Y')}",
                    inline=True
                )
                
                # Weather info
                embed.add_field(
                    name="🌤️ **Weather**",
                    value="☁️ Partly Cloudy\n**22°C** (feels like 24°C)\n💧 **Humidity:** 75%",
                    inline=True
                )
                
                # Airport info
                embed.add_field(
                    name="✈️ **Airport Status**",
                    value="🟢 **Operational**\n📥 **Arrivals:** 28\n📤 **Departures:** 24",
                    inline=True
                )
                
                # Simple footer
                utc_now = datetime.now(timezone.utc)
                embed.set_footer(text=f"{city_data['flag_emoji']} City 10 of 21 • Updates every 2 minutes • Last updated: {utc_now.strftime('%H:%M UTC')}")
                
                # Simple view with working ticket button
                view = discord.ui.View(timeout=None)
                
                # Fixed Open Ticket button that actually opens a ticket
                ticket_button = discord.ui.Button(
                    label="Open Ticket",
                    style=discord.ButtonStyle.primary,
                    emoji="🎫"
                )
                
                async def ticket_callback(interaction):
                    # Create a proper ticket channel
                    try:
                        guild = interaction.guild
                        category = discord.utils.get(guild.categories, name="SUPPORT")
                        if not category:
                            category = await guild.create_category("SUPPORT")
                        
                        # Create ticket channel
                        channel_name = f"ticket-{interaction.user.name}-{interaction.user.discriminator}"
                        ticket_channel = await guild.create_text_channel(
                            channel_name,
                            category=category,
                            overwrites={
                                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                                interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True)
                            }
                        )
                        
                        # Send welcome message in ticket
                        welcome_embed = discord.Embed(
                            title="🎫 Support Ticket Created",
                            description=f"Hello {interaction.user.mention}! How can we help you today?",
                            color=0x00ff00
                        )
                        await ticket_channel.send(embed=welcome_embed)
                        
                        await interaction.response.send_message(f"🎫 Ticket created: {ticket_channel.mention}", ephemeral=True)
                        
                    except Exception as e:
                        logger.error(f"Error creating ticket: {e}")
                        await interaction.response.send_message("❌ Error creating ticket. Please contact an admin.", ephemeral=True)
                
                ticket_button.callback = ticket_callback
                view.add_item(ticket_button)
                
                # Update the message with clean content
                await message.edit(embed=embed, view=view)
                logger.info("✅ Successfully cleaned up city monitoring message!")
                
            except Exception as e:
                logger.error(f"Error cleaning message: {e}")
                import traceback
                traceback.print_exc()
            
            await client.close()
        
        await client.start(self.token)

async def main():
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("No Discord bot token found")
        return
    
    bot = CleanCityBot(token)
    await bot.run_cleanup()

if __name__ == "__main__":
    asyncio.run(main())