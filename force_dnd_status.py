
#!/usr/bin/env python3
"""
Force Discord bot to DND (red) status immediately
"""
import asyncio
import discord
import os
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def force_dnd_status():
    """Force bot to DND status immediately"""
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("❌ DISCORD_BOT_TOKEN not found")
        return
    
    intents = discord.Intents.default()
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        logger.info(f"✅ Connected as {client.user}")
        
        try:
            # Force DND status with discord.gg/cartel activity
            await client.change_presence(
                status=discord.Status.dnd,
                activity=discord.Activity(
                    type=discord.ActivityType.watching,
                    name="discord.gg/cartel"
                )
            )
            logger.info("🔴 FORCED: Bot status set to DND (red) watching discord.gg/cartel")
            
            # Wait and confirm
            await asyncio.sleep(3)
            logger.info(f"Current status: {client.status}")
            logger.info(f"Current activity: {client.activity}")
            
            # Force again to ensure it sticks
            await client.change_presence(
                status=discord.Status.dnd,
                activity=discord.Activity(
                    type=discord.ActivityType.watching,
                    name="discord.gg/cartel"
                )
            )
            logger.info("🔴 CONFIRMED: DND (red) status enforced")
            
        except Exception as e:
            logger.error(f"❌ Error setting status: {e}")
        
        # Close after confirmation
        await asyncio.sleep(5)
        await client.close()
        logger.info("Status force complete")
    
    await client.start(token)

if __name__ == "__main__":
    asyncio.run(force_dnd_status())
