#!/usr/bin/env python3
"""
Update SCBot panel with cleaned event text
"""

import discord
import asyncio
import os
from dotenv import load_dotenv
from utils.starcitizen_events import StarCitizenEventsTracker

load_dotenv()

async def update_panel_clean():
    """Update the SCBot panel with cleaned text"""
    
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    client = discord.Client(intents=intents)
    
    sc_events_tracker = StarCitizenEventsTracker()
    
    @client.event
    async def on_ready():
        print(f"✅ Connected as {client.user}")
        
        try:
            channel_id = 1383191739010908270
            message_id = 1405087414753558598
            
            channel = client.get_channel(channel_id)
            message = await channel.fetch_message(message_id)
            
            print(f"✅ Found message in {channel.name}")
            
            # Create updated embed with cleaned text
            embed = discord.Embed(color=0x5865F2, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")
            embed.add_field(
                name="**ORG Requirements:**",
                value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:recruit:1396441402719600650> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
                inline=False
            )
            
            # Add cleaned Star Citizen event with proper formatting
            try:
                current_event = await sc_events_tracker.get_current_events()
                if current_event:
                    event_field = sc_events_tracker.format_event_field(current_event)
                    embed.add_field(
                        name=event_field['name'],
                        value=event_field['value'],
                        inline=event_field.get('inline', False)
                    )
                    if event_field.get('image_url'):
                        embed.set_image(url=event_field['image_url'])
                    else:
                        embed.set_image(url="https://i.ibb.co/rKVpmSzX/000bg-1.jpg")
                else:
                    embed.add_field(
                        name="🌌 **Star Citizen Events**",
                        value="🚀 **Direct Watch Parties 2025**\n**Currently Active**\n[📺 Watch Trailer](https://www.youtube.com/watch?v=VppjX4to9s4) • [📰 Comm-Link](https://robertsspaceindustries.com/en/ship-showdown2025/community-call)",
                        inline=False
                    )
                    embed.set_image(url="https://i.ibb.co/rKVpmSzX/000bg-1.jpg")
            except Exception as e:
                print(f"❌ Error fetching event info: {e}")
                embed.add_field(
                    name="🌌 **Star Citizen Events**", 
                    value="🚀 **Direct Watch Parties 2025**\n**Currently Active**\n[📺 Watch Trailer](https://www.youtube.com/watch?v=VppjX4to9s4) • [📰 Comm-Link](https://robertsspaceindustries.com/en/ship-showdown2025/community-call)",
                    inline=False
                )
                embed.set_image(url="https://i.ibb.co/rKVpmSzX/000bg-1.jpg")
            
            embed.set_thumbnail(url="https://i.ibb.co/Lz53FW16/0CIGLOL.jpg")
            
            youtube_url = "https://www.youtube.com/watch?v=VppjX4to9s4"
            await message.edit(content=youtube_url, embed=embed)
            
            print("✅ SCBot panel updated with cleaned text!")
            print("🧹 Event name cleaned: 'Direct Watch Parties 2025'")
            
        except Exception as e:
            print(f"❌ Error updating panel: {e}")
        
        finally:
            await client.close()
    
    token = os.getenv('DISCORD_BOT_TOKEN') or os.getenv('DISCORD_TOKEN')
    try:
        await client.start(token)
    except Exception as e:
        print(f"❌ Error starting client: {e}")

if __name__ == "__main__":
    asyncio.run(update_panel_clean())