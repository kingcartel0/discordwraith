#!/usr/bin/env python3
"""
Force Discord Command Registration
"""

import discord
from discord.ext import commands
import asyncio
import logging
import os
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CommandRegistrationBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):
        """Set up the bot with essential commands"""
        logger.info("🚀 Setting up essential commands...")
        
        # Add essential commands
        @self.tree.command(name="test-bot", description="Test if bot is responding")
        async def test_bot(interaction: discord.Interaction):
            embed = discord.Embed(
                title="✅ Bot Status",
                description="Bot is online and responding to commands!",
                color=0x00FF00
            )
            embed.add_field(name="Ping", value=f"{round(self.latency * 1000)}ms", inline=True)
            embed.add_field(name="Guilds", value=len(self.guilds), inline=True)
            await interaction.response.send_message(embed=embed)
        
        @self.tree.command(name="sync-commands", description="Force sync all commands (Admin only)")
        async def sync_commands(interaction: discord.Interaction):
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message("❌ Admin only command", ephemeral=True)
                return
            
            await interaction.response.defer()
            
            try:
                # Clear existing commands first
                self.tree.clear_commands()
                
                # Re-add essential commands
                await self.setup_hook()
                
                # Sync globally
                synced = await self.tree.sync()
                logger.info(f"✅ Synced {len(synced)} commands globally")
                
                # Also sync to current guild
                guild = interaction.guild
                if guild:
                    synced_guild = await self.tree.sync(guild=guild)
                    logger.info(f"✅ Synced {len(synced_guild)} commands to {guild.name}")
                
                embed = discord.Embed(
                    title="✅ Commands Synced",
                    description=f"Successfully synced {len(synced)} global commands",
                    color=0x00FF00
                )
                
                if guild and synced_guild:
                    embed.add_field(
                        name="Guild Sync", 
                        value=f"{len(synced_guild)} commands synced to {guild.name}",
                        inline=False
                    )
                
                await interaction.followup.send(embed=embed)
                
            except Exception as e:
                logger.error(f"❌ Sync error: {e}")
                await interaction.followup.send(f"❌ Sync failed: {str(e)}")

    async def on_ready(self):
        logger.info(f"✅ {self.user} connected to Discord!")
        logger.info(f"📊 Connected to {len(self.guilds)} guilds")
        
        # Force command sync
        try:
            logger.info("🔄 Force syncing commands...")
            synced = await self.tree.sync()
            logger.info(f"✅ Synced {len(synced)} commands")
            
            # List available commands
            commands = [cmd.name for cmd in self.tree.get_commands()]
            logger.info(f"📋 Available commands: {commands}")
            
        except Exception as e:
            logger.error(f"❌ Command sync error: {e}")

async def main():
    """Run the command registration bot"""
    config = Config()
    
    if not config.DISCORD_TOKEN:
        logger.error("❌ DISCORD_TOKEN not found!")
        return
    
    bot = CommandRegistrationBot()
    
    try:
        await bot.start(config.DISCORD_TOKEN)
    except Exception as e:
        logger.error(f"❌ Bot startup error: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())