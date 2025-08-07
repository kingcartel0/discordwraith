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
            
            # Create updated embed
            embed = discord.Embed(
                title=f"{city['flag_emoji']} **{city['name']}**",
                description="🌍 Global City Monitor • Live Information Hub",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="📍 Location",
                value=f"{city['name']}, {city['country']}",
                inline=True
            )
            
            embed.add_field(
                name="⏰ Current Time",
                value=f"<t:{int(datetime.now(timezone.utc).timestamp())}:F>",
                inline=True
            )
            
            embed.add_field(
                name="🌐 Status",
                value="✅ Live Monitoring",
                inline=True
            )
            
            embed.set_footer(text="City Monitor System • Rotates every 10 minutes")
            
            # Update the message (NOT create new)
            await message.edit(embed=embed)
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