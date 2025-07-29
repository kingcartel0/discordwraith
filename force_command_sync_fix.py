#!/usr/bin/env python3
"""
Emergency Command Sync Fix - Force sync all commands
"""

import asyncio
import discord
from discord.ext import commands
from discord import app_commands
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmergencySyncBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix='!', intents=intents)

    async def on_ready(self):
        logger.info(f'🤖 Emergency Sync Bot logged in as {self.user}')
        logger.info(f'📊 Bot is in {len(self.guilds)} guilds')
        
        try:
            # First clear the command tree
            self.tree.clear_commands(guild=None)
            logger.info("🧹 Cleared global command tree")
            
            # Add a simple test command
            @app_commands.command(name="emergency_test", description="Emergency test command")
            async def emergency_test(interaction: discord.Interaction):
                await interaction.response.send_message("🚨 Emergency sync working!", ephemeral=True)
            
            # Add the command to tree
            self.tree.add_command(emergency_test)
            logger.info("➕ Added emergency test command")
            
            # Get target guild
            guild_id = 872042429472178208
            guild = self.get_guild(guild_id)
            
            if guild:
                logger.info(f"🎯 Target guild found: {guild.name}")
                
                # Clear guild-specific commands first
                self.tree.clear_commands(guild=guild)
                logger.info(f"🧹 Cleared guild commands for {guild.name}")
                
                # Sync to specific guild first
                await asyncio.sleep(2)
                guild_synced = await self.tree.sync(guild=guild)
                logger.info(f"✅ Guild sync: {len(guild_synced)} commands synced to {guild.name}")
                
                # Then sync globally
                await asyncio.sleep(2)  
                global_synced = await self.tree.sync()
                logger.info(f"✅ Global sync: {len(global_synced)} commands synced globally")
                
                logger.info("🎉 EMERGENCY SYNC COMPLETED!")
                logger.info("Commands should now appear in Discord. Try typing /emergency_test")
                
            else:
                logger.error(f"❌ Guild {guild_id} not found")
                
        except Exception as e:
            logger.error(f"❌ Emergency sync failed: {e}")
            import traceback
            traceback.print_exc()
        
        await asyncio.sleep(5)
        await self.close()

async def main():
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("❌ No Discord token found")
        return
    
    bot = EmergencySyncBot()
    
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Bot start failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())