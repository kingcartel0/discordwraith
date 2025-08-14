#!/usr/bin/env python3
"""
Daily Content Poster - Posts cat pictures and space content at scheduled times
- Cat pictures at 7AM and 7PM CST using The Cat API
- Space content (NASA APOD + facts) at 12PM CST using NASA APOD API
"""

import asyncio
import discord
import os
import aiohttp
import logging
import json
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DailyContentPoster:
    def __init__(self):
        self.discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        self.cat_api_key = os.getenv('CAT_API_KEY')
        self.guild_id = 872042429472178208  # CARTEL guild
        self.channel_id = 1393904621793312851  # Specific channel for cat posts
        self.running = True
        self.session = None
        self.startup_tests_done = False
        
        # CST timezone (UTC-6)
        self.cst = timezone(timedelta(hours=-6))
        self.cat_post_times = [7, 19]  # 7AM and 7PM CST for cats
        self.space_post_times = [12]  # 12PM CST for space content
        
    async def create_session(self):
        """Create HTTP session for API calls"""
        if self.session and not self.session.closed:
            return
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def fetch_cat_image(self):
        """Fetch a random cat image with breed info from The Cat API"""
        await self.create_session()
        
        try:
            headers = {}
            if self.cat_api_key:
                headers['x-api-key'] = self.cat_api_key
            
            # Get a random cat image with breed information
            url = "https://api.thecatapi.com/v1/images/search?include_breeds=1&include_facts=1"
            
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and len(data) > 0:
                        cat_data = data[0]
                        logger.info(f"🐱 Fetched cat image: {cat_data.get('url', 'Unknown URL')}")
                        return cat_data
                    else:
                        logger.warning("❌ No cat data received from API")
                        return None
                else:
                    logger.error(f"❌ Cat API request failed: {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Error fetching cat image: {e}")
            return None
    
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
                    return data
                else:
                    logger.error(f"❌ NASA APOD request failed: {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Error fetching NASA APOD: {e}")
            return None
    
    async def generate_space_fact(self, apod_data):
        """Generate minimal space facts"""
        space_facts = [
            "🌌 Our galaxy has 100+ billion stars",
            "🪐 Saturn's moon Titan has methane lakes", 
            "🌙 Venus days are longer than Venus years",
            "🌟 Neutron stars weigh 6 billion tons per teaspoon",
            "🚀 ISS travels 28,000 km/h around Earth",
            "⭐ Nearest star is 4.24 light-years away",
            "🪨 Mars volcano Olympus Mons is 21km tall",
            "🌊 Europa has twice Earth's water volume"
        ]
        
        import random
        return random.choice(space_facts)
    
    async def create_cat_embed(self, cat_data):
        """Create a Discord embed with cat image and information"""
        embed = discord.Embed(
            title="🐱 Daily Cat Picture!",
            color=0xFF69B4,  # Pink color
            timestamp=datetime.now(timezone.utc)
        )
        
        # Set the cat image
        image_url = cat_data.get('url')
        if image_url:
            embed.set_image(url=image_url)
        
        # Add breed information if available
        breeds = cat_data.get('breeds', [])
        if breeds and len(breeds) > 0:
            breed = breeds[0]
            breed_name = breed.get('name', 'Unknown Breed')
            breed_desc = breed.get('description', 'No description available')
            temperament = breed.get('temperament', 'Unknown')
            origin = breed.get('origin', 'Unknown')
            
            embed.add_field(
                name=f"🏷️ Breed: {breed_name}",
                value=breed_desc[:200] + "..." if len(breed_desc) > 200 else breed_desc,
                inline=False
            )
            
            embed.add_field(name="🌍 Origin", value=origin, inline=True)
            embed.add_field(name="😸 Temperament", value=temperament[:50] + "..." if len(temperament) > 50 else temperament, inline=True)
        else:
            embed.add_field(
                name="🐾 Random Cat",
                value="A beautiful cat to brighten your day!",
                inline=False
            )
        
        # Add image dimensions if available
        width = cat_data.get('width')
        height = cat_data.get('height')
        if width and height:
            embed.add_field(name="📐 Dimensions", value=f"{width}x{height}px", inline=True)
        
        embed.set_footer(text="Powered by The Cat API • Daily at 7AM & 7PM CST")
        
        return embed
    
    async def create_space_embed(self, apod_data, space_fact):
        """Create a Discord embed with NASA APOD and space facts"""
        embed = discord.Embed(
            title="🚀 Daily Space Content!",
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
            
            if media_type == 'image':
                # Try different image URLs in order of preference
                image_url = None
                
                # Try hdurl first (high resolution)
                if apod_data.get('hdurl'):
                    image_url = apod_data.get('hdurl')
                # Fall back to regular url
                elif apod_data.get('url'):
                    image_url = apod_data.get('url')
                
                if image_url:
                    # Ensure URL is properly formatted
                    if not image_url.startswith('http'):
                        image_url = f"https://apod.nasa.gov/apod/{image_url}"
                    
                    # Set the image BEFORE adding other fields
                    embed.set_image(url=image_url)
                    logger.info(f"🖼️ Set NASA image: {image_url}")
                else:
                    logger.warning("⚠️ No image URL found in APOD data")
                    logger.warning(f"🔍 Available APOD keys: {list(apod_data.keys()) if apod_data else 'No data'}")
            elif media_type == 'video':
                # For videos, show thumbnail and add video link
                video_url = apod_data.get('url')
                thumbnail_url = apod_data.get('thumbnail_url')
                if thumbnail_url:
                    embed.set_image(url=thumbnail_url)
                if video_url:
                    embed.add_field(name="🎥 Video", value=f"[Watch Video]({video_url})", inline=True)
            
            # Add simplified description (much shorter)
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
        
        # Add minimal space fact
        embed.add_field(
            name="⭐ Space Fact",
            value=space_fact,
            inline=False
        )
        
        embed.set_footer(text="NASA APOD • Daily at 12PM CST")
        
        return embed
    
    async def post_content_to_channel(self, client, content_type="cat", immediate_post=False):
        """Post content (cat or space) to the Discord channel"""
        try:
            # Get the guild and channel
            guild = client.get_guild(self.guild_id)
            if not guild:
                logger.error(f"❌ Guild {self.guild_id} not found")
                return False
            
            channel = guild.get_channel(self.channel_id)
            if not channel:
                logger.error(f"❌ Channel ID {self.channel_id} not found in guild {guild.name}")
                return False
            
            content = None
            embed = None
            
            if content_type == "cat":
                # Fetch cat data
                cat_data = await self.fetch_cat_image()
                if not cat_data:
                    logger.error("❌ Failed to fetch cat data")
                    return False
                
                # Create cat embed
                embed = await self.create_cat_embed(cat_data)
                
                # Add special message for immediate posts
                if immediate_post:
                    content = "🎉 **Immediate Cat Post Test** - Daily cat pictures will now be posted at 7AM and 7PM CST!"
                    
            elif content_type == "space":
                # Fetch NASA APOD data
                apod_data = await self.fetch_nasa_apod()
                space_fact = await self.generate_space_fact(apod_data)
                
                # Create space embed
                embed = await self.create_space_embed(apod_data, space_fact)
                
                # Add special message for immediate posts
                if immediate_post:
                    content = "🎉 **Immediate Space Post Test** - Daily space content will now be posted at 12PM CST!"
            
            if not embed:
                logger.error(f"❌ Failed to create {content_type} embed")
                return False
            
            # Post to channel
            message = await channel.send(content=content, embed=embed)
            
            post_type = "immediate test" if immediate_post else "scheduled"
            logger.info(f"✅ Successfully posted {post_type} {content_type} content to #{channel.name} (Message ID: {message.id})")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error posting {content_type} content: {e}")
            return False
    
    def get_next_post_time(self):
        """Calculate the next scheduled post time and content type"""
        now_cst = datetime.now(self.cst)
        today_posts = []
        
        # Add cat post times
        for hour in self.cat_post_times:
            post_time = now_cst.replace(hour=hour, minute=0, second=0, microsecond=0)
            if post_time > now_cst:
                today_posts.append((post_time, "cat"))
        
        # Add space post times
        for hour in self.space_post_times:
            post_time = now_cst.replace(hour=hour, minute=0, second=0, microsecond=0)
            if post_time > now_cst:
                today_posts.append((post_time, "space"))
        
        if today_posts:
            # Return the earliest post time and its content type
            return min(today_posts, key=lambda x: x[0])
        else:
            # Next post is tomorrow at 7AM (cat)
            tomorrow = now_cst + timedelta(days=1)
            return (tomorrow.replace(hour=7, minute=0, second=0, microsecond=0), "cat")
    
    async def start_posting(self):
        """Start Discord client and posting loop"""
        if not self.discord_token:
            logger.error("❌ No Discord token found")
            return
            
        if not self.cat_api_key:
            logger.error("❌ No Cat API key found")
            return
        
        logger.info("🚀 Starting Daily Cat Poster")
        
        # Create Discord client
        intents = discord.Intents.default()
        intents.guilds = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Daily Content Poster connected as {client.user}")
            
            # Only make test posts on first startup
            if not self.startup_tests_done:
                logger.info("🎯 Making one-time startup test posts...")
                
                logger.info("🎯 Making test cat post...")
                cat_success = await self.post_content_to_channel(client, "cat", immediate_post=True)
                if cat_success:
                    logger.info("✅ Cat test post successful!")
                
                # Wait a moment before space post
                await asyncio.sleep(5)
                
                logger.info("🎯 Making test space post...")
                space_success = await self.post_content_to_channel(client, "space", immediate_post=True)
                if space_success:
                    logger.info("✅ Space test post successful!")
                
                self.startup_tests_done = True
                logger.info("✅ Startup tests completed - no more test posts will be made")
            else:
                logger.info("⏭️ Skipping test posts - already completed")
            
            # Start scheduled posting loop
            await self.posting_loop(client)
        
        try:
            await client.start(self.discord_token)
        except Exception as e:
            logger.error(f"❌ Discord connection failed: {e}")
    
    async def posting_loop(self, client):
        """Main loop that schedules and posts content (cats and space)"""
        while self.running:
            try:
                # Calculate next post time and content type
                next_post_time, content_type = self.get_next_post_time()
                now_cst = datetime.now(self.cst)
                
                time_until_post = (next_post_time - now_cst).total_seconds()
                
                content_icon = "🐱" if content_type == "cat" else "🚀"
                logger.info(f"⏰ Next {content_type} post scheduled for: {next_post_time.strftime('%Y-%m-%d %I:%M %p CST')}")
                logger.info(f"🕐 Time until next post: {int(time_until_post/3600)}h {int((time_until_post%3600)/60)}m")
                
                # Wait until post time
                if time_until_post > 0:
                    await asyncio.sleep(time_until_post)
                
                # Post content
                logger.info(f"{content_icon} Time for scheduled {content_type} post!")
                success = await self.post_content_to_channel(client, content_type)
                
                if success:
                    logger.info(f"✅ Scheduled {content_type} post successful!")
                else:
                    logger.error(f"❌ Scheduled {content_type} post failed!")
                
                # Wait a bit before calculating next post time
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"❌ Error in posting loop: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error

async def main():
    """Main function to run the Daily Content Poster"""
    poster = DailyContentPoster()
    await poster.start_posting()

if __name__ == "__main__":
    asyncio.run(main())