#!/usr/bin/env python3
"""
Daily Cat Poster - Posts adorable cat pictures at 7AM and 7PM CST
Uses The Cat API to fetch random cat images with facts and posts to Discord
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

class DailyCatPoster:
    def __init__(self):
        self.discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        self.cat_api_key = os.getenv('CAT_API_KEY')
        self.guild_id = 872042429472178208  # CARTEL guild
        self.channel_id = 1393904621793312851  # Specific channel for cat posts
        self.running = True
        self.session = None
        
        # CST timezone (UTC-6)
        self.cst = timezone(timedelta(hours=-6))
        self.post_times = [7, 19]  # 7AM and 7PM CST
        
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
    
    async def post_cat_to_channel(self, client, immediate_post=False):
        """Post a cat picture to the Discord channel"""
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
            
            # Fetch cat data
            cat_data = await self.fetch_cat_image()
            if not cat_data:
                logger.error("❌ Failed to fetch cat data")
                return False
            
            # Create embed
            embed = await self.create_cat_embed(cat_data)
            
            # Add special message for immediate posts
            content = None
            if immediate_post:
                content = "🎉 **Immediate Cat Post Test** - Daily cat pictures will now be posted at 7AM and 7PM CST!"
            
            # Post to channel
            message = await channel.send(content=content, embed=embed)
            
            post_type = "immediate test" if immediate_post else "scheduled"
            logger.info(f"✅ Successfully posted {post_type} cat picture to #{channel.name} (Message ID: {message.id})")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error posting cat picture: {e}")
            return False
    
    def get_next_post_time(self):
        """Calculate the next scheduled post time (7AM or 7PM CST)"""
        now_cst = datetime.now(self.cst)
        today_posts = []
        
        for hour in self.post_times:
            post_time = now_cst.replace(hour=hour, minute=0, second=0, microsecond=0)
            if post_time > now_cst:
                today_posts.append(post_time)
        
        if today_posts:
            return min(today_posts)
        else:
            # Next post is tomorrow at 7AM
            tomorrow = now_cst + timedelta(days=1)
            return tomorrow.replace(hour=7, minute=0, second=0, microsecond=0)
    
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
            logger.info(f"✅ Daily Cat Poster connected as {client.user}")
            
            # Make immediate test post
            logger.info("🎯 Making immediate test cat post...")
            success = await self.post_cat_to_channel(client, immediate_post=True)
            if success:
                logger.info("✅ Immediate test post successful!")
            else:
                logger.error("❌ Immediate test post failed!")
            
            # Start scheduled posting loop
            await self.posting_loop(client)
        
        try:
            await client.start(self.discord_token)
        except Exception as e:
            logger.error(f"❌ Discord connection failed: {e}")
    
    async def posting_loop(self, client):
        """Main loop that schedules and posts cat pictures"""
        while self.running:
            try:
                # Calculate next post time
                next_post = self.get_next_post_time()
                now_cst = datetime.now(self.cst)
                
                time_until_post = (next_post - now_cst).total_seconds()
                
                logger.info(f"⏰ Next cat post scheduled for: {next_post.strftime('%Y-%m-%d %I:%M %p CST')}")
                logger.info(f"🕐 Time until next post: {int(time_until_post/3600)}h {int((time_until_post%3600)/60)}m")
                
                # Wait until post time
                if time_until_post > 0:
                    await asyncio.sleep(time_until_post)
                
                # Post cat picture
                logger.info("🐱 Time for scheduled cat post!")
                success = await self.post_cat_to_channel(client)
                
                if success:
                    logger.info("✅ Scheduled cat post successful!")
                else:
                    logger.error("❌ Scheduled cat post failed!")
                
                # Wait a bit before calculating next post time
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"❌ Error in posting loop: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error

async def main():
    """Main function to run the Daily Cat Poster"""
    poster = DailyCatPoster()
    await poster.start_posting()

if __name__ == "__main__":
    asyncio.run(main())