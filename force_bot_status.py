#!/usr/bin/env python3
"""
Force set bot status to DO NOT DISTURB with discord.gg/cartel
"""
import asyncio
import discord
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class StatusForcer:
    def __init__(self):
        self.bot_token = os.getenv('BOT_TOKEN')
        
    async def force_status_change(self):
        """Force change bot status to DND with discord.gg/cartel"""
        # Set up Discord client
        intents = discord.Intents.default()
        intents.guilds = True
        
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Force set status to DO NOT DISTURB with discord.gg/cartel
                await client.change_presence(
                    status=discord.Status.dnd,
                    activity=discord.Activity(
                        type=discord.ActivityType.watching,
                        name="discord.gg/cartel"
                    )
                )
                logger.info("🔴 FORCED bot status to DND (red) watching discord.gg/cartel")
                
                # Wait and confirm the status
                await asyncio.sleep(3)
                logger.info(f"Current status: {client.status}")
                logger.info(f"Current activity: {client.activity}")
                
                # Force it again to ensure it sticks
                await client.change_presence(
                    status=discord.Status.dnd,
                    activity=discord.Activity(
                        type=discord.ActivityType.watching, 
                        name="discord.gg/cartel"
                    )
                )
                logger.info("🔴 CONFIRMED: Bot status should now be DND (red) with discord.gg/cartel")
                
            except Exception as e:
                logger.error(f"❌ Failed to set status: {e}")
            
            # Close after 10 seconds
            await asyncio.sleep(10)
            await client.close()
            
        # Start the client
        await client.start(self.bot_token)

async def main():
    forcer = StatusForcer()
    await forcer.force_status_change()

if __name__ == "__main__":
    asyncio.run(main())