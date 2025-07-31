#!/usr/bin/env python3
"""
Status Enforcer - Ensures bot maintains DND status with discord.gg/cartel
"""
import asyncio
import discord
import os
import logging
from discord.ext import tasks

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class StatusEnforcer:
    def __init__(self):
        self.bot_token = os.getenv('BOT_TOKEN')
        self.client = None
        
    async def start_enforcer(self):
        """Start the status enforcer"""
        intents = discord.Intents.default()
        self.client = discord.Client(intents=intents)
        
        @self.client.event
        async def on_ready():
            logger.info(f"✅ Status Enforcer connected as {self.client.user}")
            
            # Start the status enforcement task
            if not self.enforce_status.is_running():
                self.enforce_status.start()
            
        await self.client.start(self.bot_token)
    
    @tasks.loop(minutes=2)
    async def enforce_status(self):
        """Enforce DND status every 2 minutes"""
        try:
            current_status = self.client.status
            current_activity = self.client.activity
            
            # Check if status needs correction
            needs_fix = (
                current_status != discord.Status.dnd or
                not current_activity or
                current_activity.name != "discord.gg/cartel"
            )
            
            if needs_fix:
                await self.client.change_presence(
                    status=discord.Status.dnd,
                    activity=discord.Activity(
                        type=discord.ActivityType.watching,
                        name="discord.gg/cartel"
                    )
                )
                logger.info("🔴 ENFORCED: Bot status corrected to DND (red) watching discord.gg/cartel")
            else:
                logger.info("✅ Status already correct: DND watching discord.gg/cartel")
                
        except Exception as e:
            logger.error(f"❌ Error enforcing status: {e}")

async def main():
    enforcer = StatusEnforcer()
    await enforcer.start_enforcer()

if __name__ == "__main__":
    asyncio.run(main())