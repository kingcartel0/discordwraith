#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
from datetime import datetime, timezone
import aiohttp

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CommunityInterestView(discord.ui.View):
    """View with dropdown for community interest"""
    
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(CommunityInterestSelect())

class CommunityInterestSelect(discord.ui.Select):
    """Dropdown for community interest on city embeds"""
    
    def __init__(self):
        options = [
            discord.SelectOption(
                label="🌟 Yes, I'm interested!",
                description="Join our exclusive Star Citizen community",
                value="interested",
                emoji="🌟"
            ),
            discord.SelectOption(
                label="📧 Send me more info",
                description="Get information about our organization",
                value="more_info",
                emoji="📧"
            ),
            discord.SelectOption(
                label="💼 Business partnerships",
                description="Explore business opportunities with CARTEL",
                value="business",
                emoji="💼"
            ),
            discord.SelectOption(
                label="❓ Just browsing",
                description="No immediate interest",
                value="browsing",
                emoji="❓"
            )
        ]
        
        super().__init__(
            placeholder="Are you interested in joining our community?",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="community_interest_select"
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Handle dropdown selection"""
        try:
            selected_value = self.values[0]
            
            if selected_value == "interested":
                embed = discord.Embed(
                    title="🌟 Welcome to CARTEL!",
                    description="Thank you for your interest in joining our Star Citizen organization!",
                    color=0x00ff41
                )
                embed.add_field(
                    name="📋 Next Steps",
                    value="• Visit our website: https://joincartel.org/\n"
                          "• Check our recruitment requirements\n"
                          "• Apply through our official channels",
                    inline=False
                )
                embed.add_field(
                    name="📞 Contact Information",
                    value="Email: wealth@joincartel.org\n"
                          "Discord: Use the ticket system for direct contact",
                    inline=False
                )
                
            elif selected_value == "more_info":
                embed = discord.Embed(
                    title="📧 CARTEL Information Package",
                    description="Learn more about our organization and activities",
                    color=0x3498db
                )
                embed.add_field(
                    name="🎯 What We Do",
                    value="• Elite Star Citizen organization\n"
                          "• Military-grade operations\n"
                          "• Advanced trading networks\n"
                          "• Professional crew management",
                    inline=False
                )
                
            elif selected_value == "business":
                embed = discord.Embed(
                    title="💼 Business Partnership",
                    description="Explore collaboration opportunities with CARTEL",
                    color=0xf39c12
                )
                embed.add_field(
                    name="🤝 Partnership Types",
                    value="• Strategic alliances\n"
                          "• Trade partnerships\n"
                          "• Joint operations\n"
                          "• Resource sharing agreements",
                    inline=False
                )
                
            else:  # browsing
                embed = discord.Embed(
                    title="👋 Thanks for Visiting!",
                    description="Feel free to explore our community anytime",
                    color=0x95a5a6
                )
                embed.add_field(
                    name="🔍 Explore More",
                    value="• Check out our other channels\n"
                          "• Read about our achievements\n"
                          "• See our member roster\n"
                          "• Visit again anytime!",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in community interest callback: {e}")
            await interaction.response.send_message(
                "There was an error processing your selection. Please try again.",
                ephemeral=True
            )

class MainCityMonitor:
    """City monitor that ONLY updates the main embed - no new embeds"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.current_city_index = 18  # Start with Seoul (index 18)
        self.rotation_interval = 600  # 10 minutes
        self.main_message_id = 1402855371550228520
        self.guild_id = 872042429472178208
        self.channel_id = 1373451738379583529
        
        # Cities list (21 cities total)
        self.cities = [
            {'name': 'São Paulo', 'flag_emoji': '🇧🇷', 'country': 'Brazil'},
            {'name': 'New York', 'flag_emoji': '🇺🇸', 'country': 'United States'},
            {'name': 'London', 'flag_emoji': '🇬🇧', 'country': 'United Kingdom'},
            {'name': 'Tokyo', 'flag_emoji': '🇯🇵', 'country': 'Japan'},
            {'name': 'Paris', 'flag_emoji': '🇫🇷', 'country': 'France'},
            {'name': 'Sydney', 'flag_emoji': '🇦🇺', 'country': 'Australia'},
            {'name': 'Berlin', 'flag_emoji': '🇩🇪', 'country': 'Germany'},
            {'name': 'Dubai', 'flag_emoji': '🇦🇪', 'country': 'UAE'},
            {'name': 'Singapore', 'flag_emoji': '🇸🇬', 'country': 'Singapore'},
            {'name': 'Hong Kong', 'flag_emoji': '🇭🇰', 'country': 'Hong Kong'},
            {'name': 'Los Angeles', 'flag_emoji': '🇺🇸', 'country': 'United States'},
            {'name': 'Moscow', 'flag_emoji': '🇷🇺', 'country': 'Russia'},
            {'name': 'Toronto', 'flag_emoji': '🇨🇦', 'country': 'Canada'},
            {'name': 'Mexico City', 'flag_emoji': '🇲🇽', 'country': 'Mexico'},
            {'name': 'Mumbai', 'flag_emoji': '🇮🇳', 'country': 'India'},
            {'name': 'Istanbul', 'flag_emoji': '🇹🇷', 'country': 'Turkey'},
            {'name': 'Bangkok', 'flag_emoji': '🇹🇭', 'country': 'Thailand'},
            {'name': 'Cape Town', 'flag_emoji': '🇿🇦', 'country': 'South Africa'},
            {'name': 'Seoul', 'flag_emoji': '🇰🇷', 'country': 'South Korea'},
            {'name': 'Lagos', 'flag_emoji': '🇳🇬', 'country': 'Nigeria'},
            {'name': 'Buenos Aires', 'flag_emoji': '🇦🇷', 'country': 'Argentina'}
        ]
    
    async def update_main_embed(self):
        """Update ONLY the main city monitor embed"""
        try:
            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                logger.error("Guild not found")
                return
                
            channel = guild.get_channel(self.channel_id)
            if not channel:
                logger.error("Channel not found")
                return
                
            # Fetch the main message
            message = await channel.fetch_message(self.main_message_id)
            
            # Get current city
            city = self.cities[self.current_city_index]
            
            # Create updated embed (original format)
            embed = discord.Embed(
                title=f"{city['flag_emoji']} **{city['name']}**",
                description="Are you interested in joining our Star Citizen community? Select an option below to let us know your level of interest.",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="📍 Current City",
                value=f"{city['name']}, {city['country']}",
                inline=True
            )
            
            embed.add_field(
                name="🌏 Global Network",
                value="21 Cities Worldwide",
                inline=True
            )
            
            embed.add_field(
                name="⏰ Local Time",
                value=f"<t:{int(datetime.now(timezone.utc).timestamp())}:F>",
                inline=True
            )
            
            embed.add_field(
                name="🚀 Organization",
                value="**CARTEL** - Elite Star Citizen Organization",
                inline=False
            )
            
            embed.add_field(
                name="🎯 What We Offer",
                value="• Premium Discord Nitro for new members\n• Elite Star Citizen operations\n• Global community network\n• Professional crew management",
                inline=False
            )
            
            embed.set_footer(text="City Monitor • Rotates every 10 minutes • Select your interest below")
            
            # Create the dropdown view
            view = CommunityInterestView()
            
            # Update the message (NOT create new)
            await message.edit(embed=embed, view=view)
            logger.info(f"✅ Updated main embed to {city['name']}")
            
        except Exception as e:
            logger.error(f"Error updating main embed: {e}")
    
    async def rotate_city(self):
        """Rotate to next city"""
        old_city = self.cities[self.current_city_index]['name']
        self.current_city_index = (self.current_city_index + 1) % len(self.cities)
        new_city = self.cities[self.current_city_index]['name']
        
        logger.info(f"🔄 Rotating: {old_city} → {new_city}")
        await self.update_main_embed()
    
    async def start_monitoring(self):
        """Start the city rotation monitoring"""
        logger.info("🌍 Starting Main City Monitor (update only, no new embeds)")
        
        while True:
            try:
                await self.rotate_city()
                await asyncio.sleep(self.rotation_interval)
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

async def run_main_city_monitor():
    """Run the main city monitor"""
    logger.info("🚀 Starting Main City Monitor...")
    
    try:
        # Set up Discord intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = discord.Client(intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"🌍 Main City Monitor connected as {bot.user}")
            
            # Initialize monitor
            monitor = MainCityMonitor(bot)
            
            # Start monitoring loop
            await monitor.start_monitoring()
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")
            
    except Exception as e:
        logger.error(f"Main city monitor error: {e}")

if __name__ == "__main__":
    asyncio.run(run_main_city_monitor())