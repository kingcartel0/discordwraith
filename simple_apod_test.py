#!/usr/bin/env python3
"""
Simple test to verify NASA APOD image embedding works in Discord
"""

import asyncio
import discord
import os
import aiohttp
from dotenv import load_dotenv

load_dotenv()

async def test_simple_embed():
    token = os.getenv('DISCORD_TOKEN')
    guild_id = 872042429472178208
    channel_id = 1393904621793312851
    
    intents = discord.Intents.default()
    intents.guilds = True
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        print(f"Connected as {client.user}")
        
        guild = client.get_guild(guild_id)
        channel = guild.get_channel(channel_id)
        
        # Test 1: Simple embed with NASA APOD image
        embed1 = discord.Embed(title="Test 1: NASA APOD Image", color=0x1E3A8A)
        embed1.set_image(url="https://apod.nasa.gov/apod/image/2508/lrg_ngc6205.jpg")
        await channel.send("🧪 **Test 1: Direct NASA APOD Image**", embed=embed1)
        
        await asyncio.sleep(2)
        
        # Test 2: Using smaller version
        embed2 = discord.Embed(title="Test 2: NASA APOD (Smaller)", color=0x1E3A8A)
        embed2.set_image(url="https://apod.nasa.gov/apod/image/2508/lrg_ngc6205_1024.jpg")
        await channel.send("🧪 **Test 2: Smaller NASA APOD Image**", embed=embed2)
        
        await asyncio.sleep(2)
        
        # Test 3: Fetch APOD data and use it
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.nasa.gov/planetary/apod?api_key=DEMO_KEY") as response:
                if response.status == 200:
                    data = await response.json()
                    
                    embed3 = discord.Embed(
                        title="Test 3: Live NASA APOD Data", 
                        color=0x1E3A8A,
                        description=f"**{data.get('title')}**"
                    )
                    
                    # Use hdurl (high resolution) if available
                    image_url = data.get('hdurl') or data.get('url')
                    if image_url:
                        embed3.set_image(url=image_url)
                        embed3.add_field(name="Image URL", value=image_url[:100] + "...", inline=False)
                    
                    await channel.send("🧪 **Test 3: Live APOD Data**", embed=embed3)
        
        print("All tests completed!")
        await client.close()
    
    await client.start(token)

if __name__ == "__main__":
    asyncio.run(test_simple_embed())