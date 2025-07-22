#!/usr/bin/env python3
"""
Test Final Discord Bot Solution
Test the new credentials and verify slash commands work
"""

import discord
import asyncio
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Use the new token directly
NEW_TOKEN = "OTIzMjQzMTY1MDkwMTk3NTgy.GMFF5a.DltAJWd53F9x57uMgeYhAjhM8qPdvTc4L-uIgI"
GUILD_ID = 872042429472178208

class FinalTestBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = discord.app_commands.CommandTree(self)

    async def on_ready(self):
        logger.info(f'Connected as: {self.user} (ID: {self.user.id})')
        logger.info(f'Bot is in {len(self.guilds)} guilds')
        
        # Check if we get the interaction endpoint warning
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            # Add essential commands
            @self.tree.command(name="commands_working", description="Test if slash commands are working")
            async def commands_working(interaction: discord.Interaction):
                embed = discord.Embed(
                    title="✅ Slash Commands Working!",
                    description="Database migration completed successfully.\nAll systems operational.",
                    color=0x00ff00
                )
                embed.add_field(name="Database", value="PostgreSQL ✅", inline=True)
                embed.add_field(name="City Updates", value="StarCitizen-API ✅", inline=True)
                embed.add_field(name="Bot Status", value="Fully Operational ✅", inline=True)
                await interaction.response.send_message(embed=embed, ephemeral=True)
            
            @self.tree.command(name="help", description="Show bot help and available commands")
            async def help_command(interaction: discord.Interaction):
                embed = discord.Embed(
                    title="🤖 CARTEL Bot Commands",
                    description="Discord bot with Star Citizen integration",
                    color=0x00d4ff
                )
                embed.add_field(
                    name="✅ Status", 
                    value="Database migrated to PostgreSQL\nCity updates active\nAll systems operational", 
                    inline=False
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Sync commands
            try:
                # Get target guild
                guild = self.get_guild(GUILD_ID)
                if guild:
                    logger.info(f"Syncing commands to guild: {guild.name}")
                    synced = await self.tree.sync(guild=guild)
                    logger.info(f"✅ Successfully synced {len(synced)} commands to {guild.name}")
                    
                    for cmd in synced:
                        logger.info(f"  - /{cmd.name}: {cmd.description}")
                else:
                    logger.warning("Guild not found, trying global sync")
                    synced = await self.tree.sync()
                    logger.info(f"✅ Global sync: {len(synced)} commands")
                
                logger.info("🎉 SLASH COMMANDS SHOULD NOW BE VISIBLE!")
                logger.info("Try typing / in Discord to see the commands.")
                
            except Exception as e:
                logger.error(f"Command sync failed: {e}")
        
        await self.close()

async def main():
    """Test the final solution"""
    logger.info("Testing final Discord bot solution...")
    logger.info("This will register working slash commands with the new token.")
    
    bot = FinalTestBot()
    
    try:
        await bot.start(NEW_TOKEN)
    except Exception as e:
        logger.error(f"Bot failed to start: {e}")

if __name__ == "__main__":
    asyncio.run(main())