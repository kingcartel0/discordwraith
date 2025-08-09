#!/usr/bin/env python3
"""
Force splash rotation script - directly performs one splash rotation
"""

import asyncio
import aiohttp
import discord
import os
import psycopg2
from datetime import datetime, timezone
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
GUILD_ID = 872042429472178208
LIFECYCLE_CHANNEL_ID = 1328948377810894858

# Splash images (same as in bot.py)
SPLASH_IMAGES = [
    {
        'url': 'https://i.ibb.co/pV54pLW/0crabrawq.jpg',
        'title': 'Crab Raw Background 1',
        'description': 'First crab raw splash background'
    },
    {
        'url': 'https://i.ibb.co/93wY5qMk/0crabrawq2.jpg',
        'title': 'Crab Raw Background 2',
        'description': 'Second crab raw splash background'
    },
    {
        'url': 'https://i.ibb.co/LDK3Wf6w/0crabrawq3.jpg',
        'title': 'Crab Raw Background 3',
        'description': 'Third crab raw splash background'
    },
    {
        'url': 'https://i.ibb.co/ZpDnJCqJ/0crabrawq4.jpg',
        'title': 'Crab Raw Background 4',
        'description': 'Fourth crab raw splash background'
    },
    {
        'url': 'https://i.ibb.co/0RbgX3HX/0crabrawq4.jpg',
        'title': 'Crab Raw Background 5',
        'description': 'Fifth crab raw splash background'
    },
    {
        'url': 'https://i.ibb.co/VYk2LSHJ/0crabrawq5.jpg',
        'title': 'Crab Raw Background 6',
        'description': 'Sixth crab raw splash background'
    },
    {
        'url': 'https://i.ibb.co/PsTjmjwY/0crabrawq6.jpg',
        'title': 'Crab Raw Background 7',
        'description': 'Seventh crab raw splash background'
    },
    {
        'url': 'https://i.ibb.co/kpXPT2J/0crabrawq7.jpg',
        'title': 'Crab Raw Background 8',
        'description': 'Eighth crab raw splash background'
    },
    {
        'url': 'https://i.ibb.co/1fCh003C/0crabrawq8.jpg',
        'title': 'Crab Raw Background 9',
        'description': 'Ninth crab raw splash background'
    },
    {
        'url': 'https://i.ibb.co/MyWZCqL5/0crabrawq9.jpg',
        'title': 'Crab Raw Background 10',
        'description': 'Tenth crab raw splash background'
    },
    {
        'url': 'https://i.ibb.co/KcrN20L3/0crabrawq10.jpg',
        'title': 'Crab Raw Background 11',
        'description': 'Eleventh crab raw splash background'
    }
]

async def download_image(url: str) -> bytes:
    """Download image from URL"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                if response.status == 200:
                    content = await response.read()
                    logger.info(f"✅ Downloaded image: {len(content)} bytes from {url}")
                    return content
                else:
                    logger.error(f"❌ Failed to download image: HTTP {response.status}")
    except Exception as e:
        logger.error(f"❌ Error downloading image: {e}")
    return None

async def get_current_status():
    """Get current splash rotation status from database"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            return None
            
        with psycopg2.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute('''
                    SELECT current_image_index, total_rotations
                    FROM server_splash_rotation
                    WHERE guild_id = %s
                ''', (GUILD_ID,))
                
                result = cursor.fetchone()
                if result:
                    return {
                        'current_index': result[0] or 0,
                        'total_rotations': result[1] or 0
                    }
    except Exception as e:
        logger.error(f"❌ Error getting status: {e}")
    return None

async def update_database(new_index: int, new_total: int):
    """Update database with new rotation status"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            return
            
        with psycopg2.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute('''
                    UPDATE server_splash_rotation
                    SET current_image_index = %s,
                        last_rotation = NOW(),
                        total_rotations = %s
                    WHERE guild_id = %s
                ''', (new_index, new_total, GUILD_ID))
                
                conn.commit()
                logger.info(f"✅ Database updated: index={new_index}, rotations={new_total}")
    except Exception as e:
        logger.error(f"❌ Error updating database: {e}")

async def send_notification(bot, old_title: str, new_title: str):
    """Send notification to lifecycle channel"""
    try:
        channel = bot.get_channel(LIFECYCLE_CHANNEL_ID)
        if not channel:
            logger.warning(f"⚠️ Lifecycle channel {LIFECYCLE_CHANNEL_ID} not found")
            return

        embed = discord.Embed(
            title="🖼️ Server Splash Rotated (Manual)",
            color=0x3498db,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(
            name="Previous Splash",
            value=f"📸 {old_title}",
            inline=False
        )
        
        embed.add_field(
            name="New Splash", 
            value=f"🎨 {new_title}",
            inline=False
        )
        
        embed.set_footer(text="Manual Splash Rotation Trigger")
        
        await channel.send(embed=embed)
        logger.info("✅ Sent notification to lifecycle channel")
        
    except Exception as e:
        logger.error(f"❌ Error sending notification: {e}")

async def force_rotation():
    """Force a splash rotation"""
    # Setup Discord bot
    intents = discord.Intents.default()
    intents.guilds = True
    intents.message_content = True
    
    bot = discord.Client(intents=intents)
    token = os.environ.get('DISCORD_TOKEN') or os.environ.get('DISCORD_BOT_TOKEN')
    
    @bot.event
    async def on_ready():
        try:
            logger.info(f"🤖 Connected as {bot.user}")
            
            # Get guild
            guild = bot.get_guild(GUILD_ID)
            if not guild:
                logger.error(f"❌ Guild {GUILD_ID} not found")
                return
            
            # Get current status
            status = await get_current_status()
            if not status:
                logger.error("❌ Could not get current status")
                return
            
            current_index = status['current_index']
            total_rotations = status['total_rotations']
            
            # Get current and next image
            old_image = SPLASH_IMAGES[current_index]
            next_index = (current_index + 1) % len(SPLASH_IMAGES)
            new_image = SPLASH_IMAGES[next_index]
            
            logger.info(f"🔄 Rotating splash: {old_image['title']} → {new_image['title']}")
            logger.info(f"🌐 Downloading from: {new_image['url']}")
            
            # Download new image
            image_data = await download_image(new_image['url'])
            if not image_data:
                logger.error("❌ Failed to download image")
                return
            
            # Update server splash
            try:
                await guild.edit(splash=image_data, reason="Manual splash rotation")
                logger.info(f"✅ Successfully updated server splash to: {new_image['title']}")
                
                # Update database
                await update_database(next_index, total_rotations + 1)
                
                # Send notification
                await send_notification(bot, old_image['title'], new_image['title'])
                
                logger.info(f"🎉 Splash rotation completed successfully!")
                
            except discord.HTTPException as e:
                logger.error(f"❌ Discord API error: {e}")
            except Exception as e:
                logger.error(f"❌ Error updating splash: {e}")
                
        except Exception as e:
            logger.error(f"❌ Error in rotation: {e}")
        finally:
            await bot.close()
    
    # Start bot
    await bot.start(token)

if __name__ == "__main__":
    asyncio.run(force_rotation())