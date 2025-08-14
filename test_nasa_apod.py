#!/usr/bin/env python3
"""
Test script to debug NASA APOD image embedding in Discord
"""

import asyncio
import discord
import os
import aiohttp
import logging
import json
from datetime import datetime, timezone
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class APODTester:
    def __init__(self):
        self.discord_token = os.getenv('DISCORD_TOKEN')
        self.guild_id = 872042429472178208  # CARTEL guild
        self.channel_id = 1393904621793312851  # Specific channel for testing
        self.session = None
        
    async def create_session(self):
        """Create HTTP session for API calls"""
        if self.session and not self.session.closed:
            return
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def fetch_nasa_apod(self):
        """Fetch NASA Astronomy Picture of the Day"""
        await self.create_session()
        
        try:
            # NASA APOD API (free, no key required)
            url = "https://api.nasa.gov/planetary/apod?api_key=DEMO_KEY"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"🚀 Fetched NASA APOD: {data.get('title', 'Unknown Title')}")
                    logger.info(f"🔍 Full APOD data: {json.dumps(data, indent=2)}")
                    return data
                else:
                    logger.error(f"❌ NASA APOD request failed: {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Error fetching NASA APOD: {e}")
            return None
    
    async def create_space_embed_debug(self, apod_data):
        """Create a Discord embed with NASA APOD - DEBUG VERSION"""
        embed = discord.Embed(
            title="🚀 NASA APOD Test - Debug Version",
            color=0x1E3A8A,  # Space blue color
            timestamp=datetime.now(timezone.utc)
        )
        
        if apod_data:
            # Add APOD title
            title = apod_data.get('title', 'Unknown Title')
            embed.add_field(
                name=f"🌌 NASA Astronomy Picture of the Day",
                value=f"**{title}**",
                inline=False
            )
            
            # Handle different media types
            media_type = apod_data.get('media_type', 'image')
            logger.info(f"📺 Media type: {media_type}")
            
            if media_type == 'image':
                # Debug: Log all URL related fields
                hdurl = apod_data.get('hdurl')
                url = apod_data.get('url')
                logger.info(f"🔗 HDURL: {hdurl}")
                logger.info(f"🔗 URL: {url}")
                
                # Set the NASA image - try hdurl first (higher quality), then url
                image_url = hdurl or url
                logger.info(f"🎯 Selected image URL: {image_url}")
                
                if image_url:
                    # Ensure URL is properly formatted
                    if not image_url.startswith('http'):
                        image_url = f"https://apod.nasa.gov/apod/{image_url}"
                        logger.info(f"🔧 Modified image URL: {image_url}")
                    
                    embed.set_image(url=image_url)
                    logger.info(f"✅ Set NASA image in embed: {image_url}")
                    
                    # Add URL info to embed for verification
                    embed.add_field(
                        name="🔗 Image URL (Debug)",
                        value=f"[Direct Link]({image_url})",
                        inline=False
                    )
                else:
                    logger.warning("⚠️ No image URL found in APOD data")
                    embed.add_field(
                        name="❌ Debug: No Image URL",
                        value="Neither hdurl nor url found in APOD response",
                        inline=False
                    )
            
            # Add debug info about all available fields
            available_fields = list(apod_data.keys())
            embed.add_field(
                name="🔍 Available APOD Fields",
                value=", ".join(available_fields),
                inline=False
            )
            
            # Add simplified description
            explanation = apod_data.get('explanation', '')
            if explanation:
                truncated_explanation = explanation[:200] + "..." if len(explanation) > 200 else explanation
                embed.add_field(
                    name="📖 Description",
                    value=truncated_explanation,
                    inline=False
                )
            
            # Add date
            date = apod_data.get('date', 'Unknown Date')
            embed.add_field(name="📅 Date", value=date, inline=True)
            
            # Add copyright if available
            copyright_info = apod_data.get('copyright')
            if copyright_info:
                embed.add_field(name="©️ Copyright", value=copyright_info[:50], inline=True)
        else:
            # Fallback if no APOD data
            embed.add_field(
                name="⚠️ NASA APOD Unavailable",
                value="Unable to fetch today's astronomy picture",
                inline=False
            )
        
        embed.set_footer(text="NASA APOD Debug Test")
        
        return embed
    
    async def test_apod_embed(self):
        """Test the APOD embed functionality"""
        if not self.discord_token:
            logger.error("❌ No Discord token found")
            return
        
        logger.info("🚀 Starting NASA APOD Test")
        
        # Create Discord client
        intents = discord.Intents.default()
        intents.guilds = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ APOD Tester connected as {client.user}")
            
            try:
                # Get the guild and channel
                guild = client.get_guild(self.guild_id)
                if not guild:
                    logger.error(f"❌ Guild {self.guild_id} not found")
                    await client.close()
                    return
                
                channel = guild.get_channel(self.channel_id)
                if not channel:
                    logger.error(f"❌ Channel ID {self.channel_id} not found in guild {guild.name}")
                    await client.close()
                    return
                
                # Fetch NASA APOD data
                logger.info("🎯 Fetching NASA APOD data...")
                apod_data = await self.fetch_nasa_apod()
                
                if not apod_data:
                    logger.error("❌ Failed to fetch APOD data")
                    await client.close()
                    return
                
                # Create debug embed
                logger.info("🎯 Creating debug embed...")
                embed = await self.create_space_embed_debug(apod_data)
                
                # Post to channel
                logger.info("🎯 Posting to Discord channel...")
                message = await channel.send(content="🧪 **NASA APOD Image Test**", embed=embed)
                
                logger.info(f"✅ Successfully posted APOD test to #{channel.name} (Message ID: {message.id})")
                
                # Close session and client
                if self.session:
                    await self.session.close()
                await client.close()
                
            except Exception as e:
                logger.error(f"❌ Error in APOD test: {e}")
                if self.session:
                    await self.session.close()
                await client.close()
        
        try:
            await client.start(self.discord_token)
        except Exception as e:
            logger.error(f"❌ Discord connection failed: {e}")

async def main():
    tester = APODTester()
    await tester.test_apod_embed()

if __name__ == "__main__":
    asyncio.run(main())