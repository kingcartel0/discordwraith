#!/usr/bin/env python3
"""
Emergency command sync fix
Forces registration and sync of sticky and ticket commands
"""

import asyncio
import discord
from discord.ext import commands
from discord import app_commands
import os
from dotenv import load_dotenv
import sqlite3
from datetime import datetime, timezone

load_dotenv()

async def main():
    print("🔧 Starting emergency command fix...")
    
    # Create bot instance
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)
    
    @bot.event
    async def on_ready():
        print(f'✅ Connected as {bot.user}')
        
        # Register sticky commands directly
        @bot.tree.command(name="sticky", description="📌 Create a sticky message that reposts automatically")
        @app_commands.describe(message="The message to make sticky")
        @app_commands.default_permissions(manage_messages=True)
        async def sticky_command(interaction: discord.Interaction, message: str):
            """Create a sticky message"""
            try:
                await interaction.response.defer()
                
                # Create SQLite database
                conn = sqlite3.connect('sticky_messages.db')
                cursor = conn.cursor()
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sticky_messages (
                        channel_id INTEGER PRIMARY KEY,
                        guild_id INTEGER NOT NULL,
                        content TEXT NOT NULL,
                        message_id INTEGER,
                        enabled BOOLEAN DEFAULT 1,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Store sticky message
                cursor.execute('''
                    INSERT OR REPLACE INTO sticky_messages (channel_id, guild_id, content, enabled)
                    VALUES (?, ?, ?, 1)
                ''', (interaction.channel.id, interaction.guild.id, message))
                
                conn.commit()
                conn.close()
                
                # Create and send sticky message
                embed = discord.Embed(
                    title="📌 Sticky Message",
                    description=message,
                    color=0x00ff41,
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.set_footer(text=f"Sticky in #{interaction.channel.name} • Will repost automatically")
                
                sticky_msg = await interaction.channel.send(embed=embed)
                
                # Update with message ID
                conn = sqlite3.connect('sticky_messages.db')
                cursor = conn.cursor()
                cursor.execute('UPDATE sticky_messages SET message_id = ? WHERE channel_id = ?', 
                             (sticky_msg.id, interaction.channel.id))
                conn.commit()
                conn.close()
                
                embed = discord.Embed(
                    title="✅ Sticky Message Created",
                    description=f"Successfully created sticky message in {interaction.channel.mention}",
                    color=discord.Color.green()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
            except Exception as e:
                print(f"Error in sticky command: {e}")
                await interaction.followup.send(f"❌ Error: {e}", ephemeral=True)

        @bot.tree.command(name="unsticky", description="📌 Remove sticky message from this channel")
        @app_commands.default_permissions(manage_messages=True)
        async def unsticky_command(interaction: discord.Interaction):
            """Remove sticky message"""
            try:
                await interaction.response.defer()
                
                conn = sqlite3.connect('sticky_messages.db')
                cursor = conn.cursor()
                
                # Get current sticky message
                cursor.execute('SELECT message_id FROM sticky_messages WHERE channel_id = ?', (interaction.channel.id,))
                result = cursor.fetchone()
                
                if result and result[0]:
                    try:
                        msg = await interaction.channel.fetch_message(result[0])
                        await msg.delete()
                    except:
                        pass
                
                # Remove from database
                cursor.execute('DELETE FROM sticky_messages WHERE channel_id = ?', (interaction.channel.id,))
                deleted = cursor.rowcount
                
                conn.commit()
                conn.close()
                
                if deleted > 0:
                    embed = discord.Embed(
                        title="✅ Sticky Message Removed",
                        description=f"Removed sticky message from {interaction.channel.mention}",
                        color=discord.Color.green()
                    )
                else:
                    embed = discord.Embed(
                        title="ℹ️ No Sticky Message",
                        description="No sticky message found in this channel",
                        color=discord.Color.blue()
                    )
                
                await interaction.followup.send(embed=embed, ephemeral=True)
                
            except Exception as e:
                print(f"Error in unsticky command: {e}")
                await interaction.followup.send(f"❌ Error: {e}", ephemeral=True)

        @bot.tree.command(name="ticket-panel", description="🎫 Create a ticket panel (Admin only)")
        @app_commands.describe(channel="Channel to create the panel in")
        @app_commands.default_permissions(administrator=True)
        async def ticket_panel_command(interaction: discord.Interaction, channel: discord.TextChannel):
            """Create ticket panel"""
            try:
                await interaction.response.defer()
                
                embed = discord.Embed(
                    title="🎫 Support Tickets",
                    description="Click the button below to create a support ticket.\n\nOur team will assist you as soon as possible.",
                    color=0x00ff41
                )
                
                embed.add_field(
                    name="📋 Guidelines",
                    value="• Provide detailed information\n• Be respectful\n• One ticket per issue",
                    inline=False
                )
                
                view = discord.ui.View(timeout=None)
                
                @discord.ui.button(label="🎫 Create Ticket", style=discord.ButtonStyle.primary, custom_id="create_ticket")
                async def create_ticket_button(button_interaction: discord.Interaction, button: discord.ui.Button):
                    try:
                        await button_interaction.response.defer(ephemeral=True)
                        
                        # Create ticket channel
                        overwrites = {
                            interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
                            button_interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
                            interaction.guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
                        }
                        
                        ticket_channel = await interaction.guild.create_text_channel(
                            name=f"ticket-{button_interaction.user.name}",
                            overwrites=overwrites,
                            topic=f"Support ticket for {button_interaction.user.display_name}"
                        )
                        
                        ticket_embed = discord.Embed(
                            title=f"🎫 Support Ticket",
                            description=f"Welcome {button_interaction.user.mention}! Please describe your issue.",
                            color=0x00ff41
                        )
                        
                        await ticket_channel.send(embed=ticket_embed)
                        
                        response_embed = discord.Embed(
                            title="✅ Ticket Created",
                            description=f"Your ticket has been created: {ticket_channel.mention}",
                            color=discord.Color.green()
                        )
                        await button_interaction.followup.send(embed=response_embed, ephemeral=True)
                        
                    except Exception as e:
                        print(f"Error creating ticket: {e}")
                        await button_interaction.followup.send(f"❌ Error creating ticket: {e}", ephemeral=True)
                
                view.add_item(create_ticket_button)
                
                await channel.send(embed=embed, view=view)
                
                success_embed = discord.Embed(
                    title="✅ Ticket Panel Created",
                    description=f"Ticket panel created in {channel.mention}",
                    color=discord.Color.green()
                )
                await interaction.followup.send(embed=success_embed, ephemeral=True)
                
            except Exception as e:
                print(f"Error in ticket panel command: {e}")
                await interaction.followup.send(f"❌ Error: {e}", ephemeral=True)

        # Force sync commands
        try:
            print("🔄 Syncing commands...")
            synced = await bot.tree.sync()
            print(f"✅ Successfully synced {len(synced)} commands:")
            for cmd in synced:
                print(f"  - /{cmd.name}: {cmd.description}")
            
            # Test guild-specific sync too
            test_guild_id = 872042429472178208  # CARTEL guild
            try:
                guild_synced = await bot.tree.sync(guild=discord.Object(id=test_guild_id))
                print(f"✅ Guild sync: {len(guild_synced)} commands synced to guild {test_guild_id}")
            except Exception as e:
                print(f"⚠️ Guild sync failed: {e}")
                
        except Exception as e:
            print(f"❌ Sync failed: {e}")
        
        print("🎯 Commands should now be available in Discord!")
        await bot.close()
    
    try:
        await bot.start(os.getenv('DISCORD_BOT_TOKEN'))
    except Exception as e:
        print(f"❌ Bot failed to start: {e}")

if __name__ == "__main__":
    asyncio.run(main())