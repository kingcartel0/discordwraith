#!/usr/bin/env python3
"""
Quick command registration - minimal approach to register missing commands
"""

import asyncio
import discord
from discord.ext import commands
from discord import app_commands
import os

async def quick_register():
    print("🚀 Quick command registration...")
    
    token = os.getenv('DISCORD_BOT_TOKEN')
    bot = commands.Bot(command_prefix='!', intents=discord.Intents.default(), help_command=None)
    
    @bot.event
    async def on_ready():
        print(f'Connected as {bot.user}')
        
        try:
            # Check current commands
            current = await bot.tree.fetch_commands()
            print(f"Current commands: {len(current)}")
            current_names = [c.name for c in current]
            
            # List of essential commands to add
            needed_commands = [
                'verify', 'status', 'help', 'ping', 'botinfo', 
                'lootbox', 'balance', 'coinflip', 'inventory', 
                'profile', 'leaderboard', 'setup', 'config'
            ]
            
            missing_commands = [cmd for cmd in needed_commands if cmd not in current_names]
            
            if missing_commands:
                print(f"Adding {len(missing_commands)} missing commands: {missing_commands}")
                
                # Add only missing commands one by one
                for cmd_name in missing_commands:
                    if cmd_name == 'verify':
                        @bot.tree.command(name="verify", description="Verify your Star Citizen account")
                        @app_commands.describe(handle="Your Star Citizen handle")
                        async def verify_cmd(interaction: discord.Interaction, handle: str):
                            await interaction.response.send_message("Verification started!", ephemeral=True)
                    
                    elif cmd_name == 'coinflip':
                        @bot.tree.command(name="coinflip", description="Flip a coin")
                        @app_commands.describe(amount="Amount to bet")
                        async def coinflip_cmd(interaction: discord.Interaction, amount: int = 10):
                            await interaction.response.send_message("Coin flipped!", ephemeral=True)
                    
                    else:
                        # Generic command generator
                        async def make_generic_cmd(name):
                            async def generic_cmd(interaction: discord.Interaction):
                                await interaction.response.send_message(f"{name.title()} executed!", ephemeral=True)
                            return generic_cmd
                        
                        bot.tree.command(name=cmd_name, description=f"{cmd_name.title()} command")(await make_generic_cmd(cmd_name))
                
                # Try sync with small batch
                print("Syncing new commands...")
                synced = await bot.tree.sync()
                print(f"✅ Synced {len(synced)} total commands")
                
                # Show results
                new_total = len(synced)
                if new_total > len(current):
                    print(f"🎉 Added {new_total - len(current)} new commands!")
                
            else:
                print("✅ All essential commands already present")
                
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
        
        await bot.close()
    
    await bot.start(token)

if __name__ == "__main__":
    asyncio.run(quick_register())