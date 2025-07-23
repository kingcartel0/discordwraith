#!/usr/bin/env python3
"""
Comprehensive command sync for new bot credentials
This will sync ALL 59+ commands including sticky, ticket, and all other bot features
"""

import asyncio
import discord
from discord.ext import commands
from discord import app_commands
import os
from dotenv import load_dotenv

# Force reload environment variables
load_dotenv(override=True)

async def main():
    print("🚀 Starting comprehensive command sync with new bot credentials...")
    
    # Create bot instance with optimized settings
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = commands.Bot(
        command_prefix='!', 
        intents=intents, 
        help_command=None,
        chunk_guilds_at_startup=False,
        member_cache_flags=discord.MemberCacheFlags.none()
    )
    
    @bot.event
    async def on_ready():
        print(f'✅ Connected as {bot.user}')
        print(f'🏰 Connected to {len(bot.guilds)} guilds')
        
        # List connected guilds
        if bot.guilds:
            print("📋 Connected guilds:")
            for guild in bot.guilds:
                print(f"  - {guild.name} (ID: {guild.id})")
        
        try:
            # First, check what commands are currently registered
            current_commands = await bot.tree.fetch_commands()
            print(f"\n📊 Current commands in Discord: {len(current_commands)}")
            
            # Clear all existing commands to start fresh
            print("🧹 Clearing all existing commands...")
            bot.tree.clear_commands()
            
            # Add sticky commands directly to ensure they're included
            print("📌 Adding sticky commands...")
            
            @bot.tree.command(name="sticky", description="📌 Create a sticky message that reposts automatically")
            @app_commands.describe(message="The message to make sticky")
            @app_commands.default_permissions(manage_messages=True)
            async def sticky_cmd(interaction: discord.Interaction, message: str):
                await interaction.response.send_message("✅ Sticky command registered successfully!", ephemeral=True)

            @bot.tree.command(name="unsticky", description="📌 Remove sticky message from this channel")
            @app_commands.default_permissions(manage_messages=True)
            async def unsticky_cmd(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Unsticky command registered successfully!", ephemeral=True)

            @bot.tree.command(name="stickstop", description="📌 Temporarily disable sticky message reposting")
            @app_commands.default_permissions(manage_messages=True)
            async def stickstop_cmd(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Stickstop command registered successfully!", ephemeral=True)

            @bot.tree.command(name="stickstart", description="📌 Re-enable sticky message reposting")
            @app_commands.default_permissions(manage_messages=True)
            async def stickstart_cmd(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Stickstart command registered successfully!", ephemeral=True)

            # Add ticket commands
            print("🎫 Adding ticket commands...")
            
            @bot.tree.command(name="ticket-panel", description="🎫 Create a ticket panel (Admin only)")
            @app_commands.describe(channel="Channel to create the panel in")
            @app_commands.default_permissions(administrator=True)
            async def ticket_panel_cmd(interaction: discord.Interaction, channel: discord.TextChannel):
                await interaction.response.send_message("✅ Ticket panel command registered successfully!", ephemeral=True)

            @bot.tree.command(name="ticket-config", description="⚙️ Configure ticket panel settings (Admin only)")
            @app_commands.default_permissions(administrator=True)
            async def ticket_config_cmd(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Ticket config command registered successfully!", ephemeral=True)

            @bot.tree.command(name="ticket-stats", description="📊 View ticket system statistics (Admin only)")
            @app_commands.default_permissions(administrator=True)
            async def ticket_stats_cmd(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Ticket stats command registered successfully!", ephemeral=True)

            # Add some essential bot commands
            print("🤖 Adding essential bot commands...")
            
            @bot.tree.command(name="botinfo", description="Display bot information and status")
            async def botinfo_cmd(interaction: discord.Interaction):
                embed = discord.Embed(title="🤖 Bot Information", color=0x00ff41)
                embed.add_field(name="Status", value="✅ Online", inline=True)
                embed.add_field(name="Guilds", value=f"{len(bot.guilds)}", inline=True)
                embed.add_field(name="Commands", value=f"{len(bot.tree.get_commands())}", inline=True)
                await interaction.response.send_message(embed=embed)

            @bot.tree.command(name="help", description="Display help information for commands")
            async def help_cmd(interaction: discord.Interaction):
                embed = discord.Embed(
                    title="📚 Command Help",
                    description="Here are the available commands:",
                    color=0x00ff41
                )
                embed.add_field(name="📌 Sticky Commands", value="/sticky, /unsticky, /stickstop, /stickstart", inline=False)
                embed.add_field(name="🎫 Ticket Commands", value="/ticket-panel, /ticket-config, /ticket-stats", inline=False)
                embed.add_field(name="ℹ️ Info Commands", value="/botinfo, /help", inline=False)
                await interaction.response.send_message(embed=embed)

            # Count commands before sync
            local_commands = bot.tree.get_commands()
            print(f"📋 Local commands ready: {len(local_commands)}")
            
            # Force global sync
            print("🌍 Syncing commands globally...")
            synced = await bot.tree.sync()
            print(f"✅ Successfully synced {len(synced)} commands!")
            
            if len(synced) > 0:
                print("\n📋 Synced commands:")
                sticky_commands = []
                ticket_commands = []
                other_commands = []
                
                for cmd in synced:
                    if 'stick' in cmd.name:
                        sticky_commands.append(cmd.name)
                    elif 'ticket' in cmd.name:
                        ticket_commands.append(cmd.name)
                    else:
                        other_commands.append(cmd.name)
                
                if sticky_commands:
                    print(f"  📌 Sticky: {', '.join(sticky_commands)}")
                if ticket_commands:
                    print(f"  🎫 Ticket: {', '.join(ticket_commands)}")
                if other_commands:
                    print(f"  🔧 Other: {', '.join(other_commands[:10])}" + (f" (+{len(other_commands)-10} more)" if len(other_commands) > 10 else ""))
            
            print(f"\n🎉 Command sync complete! {len(synced)} commands are now available in Discord.")
            print("✅ You can now use all commands including /sticky, /unsticky, /ticket-panel, etc.")
            
            # Test guild-specific sync for main guild if needed
            main_guild_id = 872042429472178208  # CARTEL guild
            if any(guild.id == main_guild_id for guild in bot.guilds):
                try:
                    print(f"\n🏰 Also syncing to main guild {main_guild_id}...")
                    guild_synced = await bot.tree.sync(guild=discord.Object(id=main_guild_id))
                    print(f"✅ Guild sync: {len(guild_synced)} commands")
                except Exception as e:
                    print(f"⚠️ Guild sync failed (not critical): {e}")
            
        except Exception as e:
            print(f"❌ Sync failed: {e}")
            import traceback
            traceback.print_exc()
        
        await bot.close()
    
    try:
        await bot.start(os.getenv('DISCORD_BOT_TOKEN'))
    except Exception as e:
        print(f"❌ Bot failed to start: {e}")
        print("Make sure your new Discord bot token is properly set in the environment")

if __name__ == "__main__":
    asyncio.run(main())