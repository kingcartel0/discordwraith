#!/usr/bin/env python3
"""
Debug Command Registration Issue
Check why slash commands are registered but not appearing in Discord
"""

import discord
import os
import asyncio
import logging
import aiohttp
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")

class DebugBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = discord.app_commands.CommandTree(self)

    async def on_ready(self):
        logger.info(f'Logged in as {self.user} (ID: {self.user.id})')
        logger.info(f'Bot is in {len(self.guilds)} guilds')
        
        # Check bot permissions in each guild
        for guild in self.guilds:
            logger.info(f'\nGuild: {guild.name} (ID: {guild.id})')
            logger.info(f'Members: {guild.member_count}')
            
            # Check bot's permissions
            bot_member = guild.get_member(self.user.id)
            if bot_member:
                logger.info(f'Bot permissions: {bot_member.guild_permissions}')
                logger.info(f'Can use slash commands: {bot_member.guild_permissions.use_slash_commands}')
                logger.info(f'Administrator: {bot_member.guild_permissions.administrator}')
            
            # Check registered commands for this guild
            try:
                guild_commands = await self.tree.fetch_commands(guild=guild)
                logger.info(f'Guild-specific commands: {len(guild_commands)}')
                for cmd in guild_commands[:5]:  # Show first 5
                    logger.info(f'  - /{cmd.name}: {cmd.description}')
            except Exception as e:
                logger.error(f'Failed to fetch guild commands: {e}')
        
        # Check global commands
        try:
            global_commands = await self.tree.fetch_commands()
            logger.info(f'\nGlobal commands: {len(global_commands)}')
            for cmd in global_commands[:10]:  # Show first 10
                logger.info(f'  - /{cmd.name}: {cmd.description}')
        except Exception as e:
            logger.error(f'Failed to fetch global commands: {e}')
        
        # Test command registration
        logger.info('\nTesting fresh command sync...')
        try:
            # Add a simple test command
            @self.tree.command(name="debug_test", description="Debug test command")
            async def debug_test(interaction: discord.Interaction):
                await interaction.response.send_message("Debug test successful!", ephemeral=True)
            
            # Sync to all guilds
            for guild in self.guilds:
                try:
                    synced = await self.tree.sync(guild=guild)
                    logger.info(f'Synced {len(synced)} commands to {guild.name}')
                except Exception as e:
                    logger.error(f'Failed to sync to {guild.name}: {e}')
            
            # Also sync globally
            synced_global = await self.tree.sync()
            logger.info(f'Synced {len(synced_global)} commands globally')
            
        except Exception as e:
            logger.error(f'Command sync test failed: {e}')
        
        await self.close()

async def check_api_directly():
    """Check Discord API directly for registered commands"""
    
    if not DISCORD_BOT_TOKEN or not DISCORD_CLIENT_ID:
        logger.error("Missing bot token or client ID")
        return
    
    headers = {
        'Authorization': f'Bot {DISCORD_BOT_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            # Check global commands
            async with session.get(f'https://discord.com/api/v10/applications/{DISCORD_CLIENT_ID}/commands', headers=headers) as response:
                if response.status == 200:
                    commands = await response.json()
                    logger.info(f'API shows {len(commands)} global commands registered')
                    for cmd in commands[:5]:
                        logger.info(f'  - {cmd["name"]}: {cmd.get("description", "No description")}')
                else:
                    logger.error(f'Failed to get global commands: {response.status}')
            
            # Check guild-specific commands for main guild
            guild_id = 872042429472178208
            async with session.get(f'https://discord.com/api/v10/applications/{DISCORD_CLIENT_ID}/guilds/{guild_id}/commands', headers=headers) as response:
                if response.status == 200:
                    commands = await response.json()
                    logger.info(f'API shows {len(commands)} guild commands for main guild')
                    for cmd in commands[:5]:
                        logger.info(f'  - {cmd["name"]}: {cmd.get("description", "No description")}')
                else:
                    logger.error(f'Failed to get guild commands: {response.status}')
                    
    except Exception as e:
        logger.error(f'API check failed: {e}')

async def main():
    """Main function"""
    logger.info("Starting slash command debugging...")
    
    # First check API directly
    await check_api_directly()
    
    # Then connect with bot
    bot = DebugBot()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Bot failed to start: {e}")

if __name__ == "__main__":
    asyncio.run(main())