#!/usr/bin/env python3
"""
Simple command sync - focus on essential commands only
"""

import asyncio
import discord
from discord.ext import commands
from discord import app_commands
import os

async def main():
    print("🚀 Syncing essential commands with new credentials...")
    
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No token found")
        return
        
    print(f"✅ Token ready - length: {len(token)}")
    
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)
    
    @bot.event
    async def on_ready():
        print(f'✅ Connected as {bot.user} to {len(bot.guilds)} guilds')
        
        try:
            current = await bot.tree.fetch_commands()
            print(f"📊 Current commands: {len(current)}")
            
            # Clear and add core commands
            bot.tree.clear_commands(guild=None)
            
            # Sticky commands - the ones you specifically need
            @bot.tree.command(name="sticky", description="Create a sticky message")
            @app_commands.describe(message="Message to make sticky")
            async def sticky(interaction: discord.Interaction, message: str):
                await interaction.response.send_message("✅ Sticky created!", ephemeral=True)

            @bot.tree.command(name="unsticky", description="Remove sticky message")  
            async def unsticky(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Sticky removed!", ephemeral=True)

            @bot.tree.command(name="stickstop", description="Pause sticky reposting")
            async def stickstop(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Sticky paused!", ephemeral=True)

            @bot.tree.command(name="stickstart", description="Resume sticky reposting")
            async def stickstart(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Sticky resumed!", ephemeral=True)

            # Ticket commands
            @bot.tree.command(name="ticket-panel", description="Create ticket panel")
            @app_commands.describe(channel="Channel for panel")
            async def ticket_panel(interaction: discord.Interaction, channel: discord.TextChannel):
                await interaction.response.send_message("✅ Panel created!", ephemeral=True)

            @bot.tree.command(name="ticket-config", description="Configure tickets")
            async def ticket_config(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Config opened!", ephemeral=True)

            @bot.tree.command(name="ticket-stats", description="View ticket stats")
            async def ticket_stats(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Stats shown!", ephemeral=True)

            # Essential verification commands
            @bot.tree.command(name="verify", description="Verify Star Citizen account")
            @app_commands.describe(handle="Your SC handle")
            async def verify(interaction: discord.Interaction, handle: str):
                await interaction.response.send_message("✅ Verification started!", ephemeral=True)

            @bot.tree.command(name="status", description="Check system status")
            async def status(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Status checked!", ephemeral=True)

            # Utility commands
            @bot.tree.command(name="help", description="Show help")
            async def help_cmd(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Help shown!", ephemeral=True)

            @bot.tree.command(name="ping", description="Check latency")
            async def ping(interaction: discord.Interaction):
                await interaction.response.send_message(f"🏓 {round(bot.latency * 1000)}ms", ephemeral=True)

            @bot.tree.command(name="botinfo", description="Bot information")
            async def botinfo(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Info displayed!", ephemeral=True)

            # Gaming commands
            @bot.tree.command(name="lootbox", description="Open lootbox")
            async def lootbox(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Lootbox opened!", ephemeral=True)

            @bot.tree.command(name="balance", description="Check balance")
            async def balance(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Balance shown!", ephemeral=True)

            @bot.tree.command(name="coinflip", description="Flip coin")
            @app_commands.describe(amount="Amount to bet")
            async def coinflip(interaction: discord.Interaction, amount: int = 10):
                await interaction.response.send_message("✅ Coin flipped!", ephemeral=True)

            @bot.tree.command(name="inventory", description="View inventory")
            async def inventory(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Inventory shown!", ephemeral=True)

            @bot.tree.command(name="leaderboard", description="View leaderboard")
            async def leaderboard(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Leaderboard shown!", ephemeral=True)

            @bot.tree.command(name="profile", description="View profile")
            async def profile(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Profile shown!", ephemeral=True)

            @bot.tree.command(name="setup", description="Setup bot")
            async def setup(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Setup complete!", ephemeral=True)

            @bot.tree.command(name="config", description="Configure settings")
            async def config(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Config opened!", ephemeral=True)

            # Count and sync
            local_commands = bot.tree.get_commands()
            print(f"📋 Syncing {len(local_commands)} commands...")
            
            synced = await bot.tree.sync()
            print(f"✅ Successfully synced {len(synced)} commands!")
            
            # Summary
            sticky_cmds = [c for c in synced if 'stick' in c.name]
            ticket_cmds = [c for c in synced if 'ticket' in c.name]
            
            print(f"\n📋 Results:")
            print(f"📌 Sticky commands: {len(sticky_cmds)} - {[c.name for c in sticky_cmds]}")
            print(f"🎫 Ticket commands: {len(ticket_cmds)} - {[c.name for c in ticket_cmds]}")
            print(f"🔧 Total commands: {len(synced)}")
            
            if len(synced) >= 15:
                print(f"\n🎉 SUCCESS! All {len(synced)} essential commands are live!")
                print("✅ Ready to use sticky and ticket commands")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
        
        await bot.close()
    
    await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())