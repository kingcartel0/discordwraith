
#!/usr/bin/env python3
"""
Definitive DND Status Fix - Overrides all other status systems
"""
import asyncio
import discord
import os
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def definitive_dnd_fix():
    """Definitively set bot to DND status and keep it there"""
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("❌ DISCORD_BOT_TOKEN not found")
        return
    
    intents = discord.Intents.default()
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        logger.info(f"✅ Connected as {client.user}")
        
        # Aggressive status enforcement - cycle through different approaches
        for attempt in range(1, 8):
            try:
                # Method 1: Direct DND with activity
                await client.change_presence(
                    status=discord.Status.dnd,
                    activity=discord.Activity(
                        type=discord.ActivityType.watching,
                        name="discord.gg/cartel"
                    )
                )
                logger.info(f"🔴 Attempt {attempt}: Set DND watching discord.gg/cartel")
                await asyncio.sleep(2)
                
                # Method 2: Clear activity first, then set
                await client.change_presence(status=discord.Status.dnd, activity=None)
                await asyncio.sleep(1)
                await client.change_presence(
                    status=discord.Status.dnd,
                    activity=discord.Activity(
                        type=discord.ActivityType.watching,
                        name="discord.gg/cartel"
                    )
                )
                logger.info(f"🔴 Attempt {attempt}: Clear then set DND")
                await asyncio.sleep(3)
                
            except Exception as e:
                logger.error(f"Attempt {attempt} failed: {e}")
        
        # Final confirmation with extended hold
        for i in range(5):
            await client.change_presence(
                status=discord.Status.dnd,
                activity=discord.Activity(
                    type=discord.ActivityType.watching,
                    name="discord.gg/cartel"
                )
            )
            logger.info(f"🔴 FINAL HOLD {i+1}/5: DND status enforced")
            await asyncio.sleep(3)
        
        logger.info("🔴 DEFINITIVE FIX COMPLETE - Bot should now be DND (red)")
        await asyncio.sleep(10)
        await client.close()
    
    await client.start(token)

if __name__ == "__main__":
    asyncio.run(definitive_dnd_fix())
