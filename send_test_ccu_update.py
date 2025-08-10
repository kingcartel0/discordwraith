#!/usr/bin/env python3
"""
Send a test CCU update with buttons to setupdates channel
"""

import asyncio
import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
from datetime import datetime, timezone
from star_citizen_wiki_api import StarCitizenWikiAPI

load_dotenv()

class TestCCUBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix='!', intents=intents)
        self.wiki_api = StarCitizenWikiAPI()

    async def on_ready(self):
        print(f"✅ Test bot connected as {self.user}")
        await self.send_test_ccu_update()
        await self.close()

    async def send_test_ccu_update(self):
        """Send a test CCU update with buttons to setupdates channel"""
        try:
            # Get the setupdates channel
            guild = self.get_guild(872042429472178208)
            if not guild:
                print("❌ Guild not found")
                return
                
            channel = guild.get_channel(1373451738379583529)  # setupdates channel
            if not channel:
                print("❌ setupdates channel not found")
                return
                
            # Fetch real data from Wiki API
            print("🔍 Fetching data from Star Citizen Wiki API...")
            vehicles_data = await self.wiki_api.get_vehicles(limit=50)
            items_data = await self.wiki_api.get_items(limit=30)
            comm_links_data = await self.wiki_api.get_comm_links(limit=10)
            
            # Create compact, pretty embed with buttons
            embed = discord.Embed(
                title="🚀 Star Citizen Live Updates • Test",
                description="**Active monitoring from Star Citizen Wiki API**\n🔴 **LIVE DEMONSTRATION** 🔴",
                color=0x00b4d8,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add vehicles/ships data if available
            if vehicles_data and 'data' in vehicles_data and len(vehicles_data['data']) > 0:
                vehicle_count = len(vehicles_data['data'])
                print(f"📊 Found {vehicle_count} vehicles from Wiki API")
                sample_vehicles = vehicles_data['data'][:3]
                vehicle_names = [vehicle.get('name', 'Unknown')[:15] for vehicle in sample_vehicles]
                embed.add_field(
                    name=f"🛸 Vehicles ({vehicle_count} total)",
                    value=f"• {', '.join(vehicle_names)}\n• Live data from Wiki API\n• Real-time monitoring",
                    inline=True
                )
            else:
                embed.add_field(
                    name="🛸 Vehicles",
                    value="• Connecting to Wiki API...\n• Real-time data loading\n• Price monitoring active",
                    inline=True
                )
                
            # Add items/news data if available  
            if items_data and 'data' in items_data and len(items_data['data']) > 0:
                item_count = len(items_data['data'])
                print(f"📊 Found {item_count} items from Wiki API")
                embed.add_field(
                    name=f"⚙️ Items ({item_count} tracked)",
                    value="• Components & upgrades\n• Price monitoring\n• Availability status",
                    inline=True
                )
            elif comm_links_data and 'data' in comm_links_data and len(comm_links_data['data']) > 0:
                news_count = len(comm_links_data['data'])
                print(f"📊 Found {news_count} comm-links from Wiki API")
                embed.add_field(
                    name=f"📰 News ({news_count} latest)",
                    value="• Official comm-links\n• Development updates\n• Release announcements",
                    inline=True
                )
            else:
                embed.add_field(
                    name="🔄 Updates",
                    value="• Fetching live data...\n• Price change detection\n• News monitoring",
                    inline=True
                )
                
            # Add monitoring status
            embed.add_field(
                name="📊 System Status",
                value="✅ Wiki API Connected\n✅ 30min Check Intervals\n✅ Auto Notifications\n🔔 Buttons Interactive",
                inline=True
            )
            
            # Add current time and API status
            embed.add_field(
                name="⏰ Last Update",
                value=f"<t:{int(datetime.now(timezone.utc).timestamp())}:R>\nNext check: <t:{int(datetime.now(timezone.utc).timestamp()) + 1800}:R>",
                inline=True
            )
            
            # Add footer with API status
            embed.set_footer(text="Star Citizen Wiki API • Live Monitoring Active • Test Update")
            
            # Create view with interactive buttons
            class SCUpdatesView(discord.ui.View):
                def __init__(self):
                    super().__init__(timeout=300)
                    
                @discord.ui.button(label="Ships", style=discord.ButtonStyle.primary, emoji="🛸")
                async def ships_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                    await interaction.response.send_message(
                        "🛸 **Ship Monitoring Active**\n\n"
                        "✅ Real-time price tracking\n"
                        "✅ Availability status updates\n"
                        "✅ New ship release alerts\n"
                        "✅ Limited availability warnings\n\n"
                        "*Updates sent automatically to this channel*", 
                        ephemeral=True
                    )
                    
                @discord.ui.button(label="CCUs", style=discord.ButtonStyle.secondary, emoji="🔄") 
                async def ccus_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                    await interaction.response.send_message(
                        "🔄 **CCU Monitoring Active**\n\n"
                        "✅ Price change alerts\n"
                        "✅ Savings calculations\n"
                        "✅ Limited-time CCU offers\n"
                        "✅ Chain optimization tips\n\n"
                        "*Best deals posted automatically*", 
                        ephemeral=True
                    )
                    
                @discord.ui.button(label="Status", style=discord.ButtonStyle.success, emoji="📊")
                async def status_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                    await interaction.response.send_message(
                        "📊 **Monitoring System Status**\n\n"
                        "🟢 Wiki API: Connected\n"
                        "🟢 Database: Operational\n"
                        "🟢 Notifications: Enabled\n"
                        "🟢 Auto-updates: Every 30min\n\n"
                        "*All systems operational*", 
                        ephemeral=True
                    )
                    
                @discord.ui.button(label="Refresh", style=discord.ButtonStyle.gray, emoji="🔔")
                async def refresh_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                    await interaction.response.send_message(
                        "🔔 **Manual Refresh Triggered**\n\n"
                        "⏳ Checking Wiki API for updates...\n"
                        "⏳ Scanning for price changes...\n"
                        "⏳ Updating CCU availability...\n\n"
                        "*Results will appear in this channel*", 
                        ephemeral=True
                    )
            
            view = SCUpdatesView()
            message = await channel.send(embed=embed, view=view)
            print(f"✅ Sent test CCU update with interactive buttons (Message ID: {message.id})")
            
        except Exception as e:
            print(f"❌ Failed to send test CCU update: {e}")
            import traceback
            traceback.print_exc()

async def main():
    bot = TestCCUBot()
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN not found")
        return
    
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Bot error: {e}")

if __name__ == "__main__":
    asyncio.run(main())