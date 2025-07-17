"""
Enhanced UI for StickyBot with interactive embeds and buttons
"""

import discord
from discord.ext import commands
import asyncio
from typing import Optional
import requests
import re

class StickyMainView(discord.ui.View):
    """Main sticky control panel with enhanced UI"""
    
    def __init__(self, sticky_system, guild_id):
        super().__init__(timeout=300)
        self.sticky_system = sticky_system
        self.guild_id = guild_id
    
    @discord.ui.button(label="📌 Create Sticky", style=discord.ButtonStyle.primary, emoji="📌")
    async def create_sticky(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = StickyCreateModal(self.sticky_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🌤️ Weather", style=discord.ButtonStyle.secondary, emoji="🌤️")
    async def weather_lookup(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = WeatherModal(self.sticky_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="📚 Wikipedia", style=discord.ButtonStyle.secondary, emoji="📚")
    async def wikipedia_search(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = WikipediaModal(self.sticky_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="📝 WikiHow", style=discord.ButtonStyle.secondary, emoji="📝")
    async def wikihow_search(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = WikiHowModal(self.sticky_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="📊 Create Poll", style=discord.ButtonStyle.success, emoji="📊")
    async def create_poll(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = PollModal(self.sticky_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="📋 List Active", style=discord.ButtonStyle.secondary, emoji="📋")
    async def list_active(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        stickies = await self.sticky_system.get_guild_stickies(self.guild_id)
        
        embed = discord.Embed(
            title="📌 Active Sticky Messages",
            description=f"Found {len(stickies)} active sticky messages in this server",
            color=discord.Color.blue()
        )
        
        if stickies:
            for sticky in stickies:
                channel = interaction.guild.get_channel(sticky['channel_id'])
                channel_name = channel.name if channel else "Unknown Channel"
                
                embed.add_field(
                    name=f"#{channel_name}",
                    value=f"**Content:** {sticky['content'][:100]}...\n"
                          f"**Interval:** {sticky['interval']} minutes\n"
                          f"**Status:** {'🟢 Active' if sticky['is_active'] else '🔴 Inactive'}",
                    inline=False
                )
        else:
            embed.add_field(
                name="No Active Stickies",
                value="No sticky messages are currently active in this server.\nClick **📌 Create Sticky** to get started!",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🗑️ Remove Sticky", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def remove_sticky(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = RemoveStickyModal(self.sticky_system, self.guild_id)
        await interaction.response.send_modal(modal)

class StickyCreateModal(discord.ui.Modal):
    """Modal for creating sticky messages"""
    
    def __init__(self, sticky_system, guild_id):
        super().__init__(title="Create Sticky Message")
        self.sticky_system = sticky_system
        self.guild_id = guild_id
    
    channel = discord.ui.TextInput(
        label="Channel",
        placeholder="Type channel name or ID (e.g., #general or 123456789)",
        required=True,
        max_length=100
    )
    
    message = discord.ui.TextInput(
        label="Message Content",
        placeholder="Enter the message you want to keep sticky...",
        required=True,
        style=discord.TextStyle.paragraph,
        max_length=2000
    )
    
    interval = discord.ui.TextInput(
        label="Interval (minutes)",
        placeholder="How often to repost (1-1440 minutes)",
        required=True,
        max_length=4
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Parse channel
        channel_id = None
        channel_input = self.channel.value.strip()
        
        if channel_input.startswith('#'):
            channel_name = channel_input[1:]
            channel = discord.utils.get(interaction.guild.channels, name=channel_name)
            if channel:
                channel_id = channel.id
        elif channel_input.startswith('<#') and channel_input.endswith('>'):
            channel_id = int(channel_input[2:-1])
        else:
            try:
                channel_id = int(channel_input)
            except ValueError:
                pass
        
        if not channel_id:
            embed = discord.Embed(
                title="❌ Invalid Channel",
                description="Please provide a valid channel name or ID.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Parse interval
        try:
            interval_minutes = int(self.interval.value)
            if interval_minutes < 1 or interval_minutes > 1440:
                raise ValueError("Interval must be between 1 and 1440 minutes")
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Interval",
                description="Interval must be a number between 1 and 1440 minutes.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Create sticky message
        success = await self.sticky_system.create_sticky_message(
            channel_id, self.message.value, interval_minutes
        )
        
        if success:
            channel = interaction.guild.get_channel(channel_id)
            embed = discord.Embed(
                title="✅ Sticky Message Created",
                description=f"Sticky message created in {channel.mention if channel else 'the channel'}\n"
                           f"**Interval:** {interval_minutes} minutes\n"
                           f"**Content:** {self.message.value[:200]}...",
                color=discord.Color.green()
            )
        else:
            embed = discord.Embed(
                title="❌ Creation Failed",
                description="Failed to create sticky message. Please try again.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)

class WeatherModal(discord.ui.Modal):
    """Modal for weather lookups"""
    
    def __init__(self, sticky_system, guild_id):
        super().__init__(title="Weather Forecast")
        self.sticky_system = sticky_system
        self.guild_id = guild_id
    
    location = discord.ui.TextInput(
        label="Location",
        placeholder="Enter city name (e.g., New York, London, Tokyo)",
        required=True,
        max_length=100
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            # Simple weather API call (using a free service)
            weather_info = await self.get_weather_info(self.location.value)
            
            embed = discord.Embed(
                title=f"🌤️ Weather for {self.location.value}",
                description=weather_info,
                color=discord.Color.blue()
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Weather Lookup Failed",
                description=f"Could not retrieve weather for {self.location.value}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    async def get_weather_info(self, location):
        """Simple weather info - placeholder for actual API integration"""
        return f"Weather information for {location} would be displayed here.\n" \
               f"This requires a weather API key to function fully."

class WikipediaModal(discord.ui.Modal):
    """Modal for Wikipedia searches"""
    
    def __init__(self, sticky_system, guild_id):
        super().__init__(title="Wikipedia Search")
        self.sticky_system = sticky_system
        self.guild_id = guild_id
    
    query = discord.ui.TextInput(
        label="Search Query",
        placeholder="Enter topic to search on Wikipedia",
        required=True,
        max_length=200
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            wiki_info = await self.get_wikipedia_info(self.query.value)
            
            embed = discord.Embed(
                title=f"📚 Wikipedia: {self.query.value}",
                description=wiki_info[:2000],
                color=discord.Color.blue()
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Wikipedia Search Failed",
                description=f"Could not find information for '{self.query.value}'",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    async def get_wikipedia_info(self, query):
        """Simple Wikipedia API call"""
        try:
            import requests
            url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{query}"
            response = requests.get(url)
            if response.status_code == 200:
                data = response.json()
                return data.get('extract', 'No summary available.')
            else:
                return f"Wikipedia article not found for '{query}'"
        except:
            return f"Wikipedia search temporarily unavailable for '{query}'"

class WikiHowModal(discord.ui.Modal):
    """Modal for WikiHow searches"""
    
    def __init__(self, sticky_system, guild_id):
        super().__init__(title="WikiHow Search")
        self.sticky_system = sticky_system
        self.guild_id = guild_id
    
    query = discord.ui.TextInput(
        label="How-to Query",
        placeholder="Enter what you want to learn (e.g., 'how to code')",
        required=True,
        max_length=200
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            wikihow_info = await self.get_wikihow_info(self.query.value)
            
            embed = discord.Embed(
                title=f"📝 WikiHow: {self.query.value}",
                description=wikihow_info[:2000],
                color=discord.Color.green()
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ WikiHow Search Failed",
                description=f"Could not find how-to information for '{self.query.value}'",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    async def get_wikihow_info(self, query):
        """Simple WikiHow search - placeholder for actual implementation"""
        return f"WikiHow guide for '{query}' would be displayed here.\n" \
               f"This would show step-by-step instructions from WikiHow."

class PollModal(discord.ui.Modal):
    """Modal for creating polls"""
    
    def __init__(self, sticky_system, guild_id):
        super().__init__(title="Create Poll")
        self.sticky_system = sticky_system
        self.guild_id = guild_id
    
    question = discord.ui.TextInput(
        label="Poll Question",
        placeholder="Enter your poll question",
        required=True,
        max_length=200
    )
    
    options = discord.ui.TextInput(
        label="Poll Options",
        placeholder="Enter options separated by commas (e.g., Red, Blue, Green)",
        required=True,
        style=discord.TextStyle.paragraph,
        max_length=500
    )
    
    duration = discord.ui.TextInput(
        label="Duration (minutes)",
        placeholder="How long should the poll run? (1-1440)",
        required=True,
        max_length=4
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            duration_minutes = int(self.duration.value)
            if duration_minutes < 1 or duration_minutes > 1440:
                raise ValueError("Duration must be between 1 and 1440 minutes")
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Duration",
                description="Duration must be a number between 1 and 1440 minutes.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Parse options
        poll_options = [opt.strip() for opt in self.options.value.split(',')]
        if len(poll_options) < 2:
            embed = discord.Embed(
                title="❌ Invalid Options",
                description="Please provide at least 2 options separated by commas.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Create poll embed
        embed = discord.Embed(
            title="📊 Poll",
            description=f"**{self.question.value}**\n\n" +
                       "\n".join([f"{chr(0x1F1E6 + i)} {opt}" for i, opt in enumerate(poll_options[:10])]),
            color=discord.Color.gold()
        )
        embed.set_footer(text=f"Poll runs for {duration_minutes} minutes")
        
        message = await interaction.followup.send(embed=embed)
        
        # Add reactions
        for i in range(len(poll_options[:10])):
            await message.add_reaction(chr(0x1F1E6 + i))

class RemoveStickyModal(discord.ui.Modal):
    """Modal for removing sticky messages"""
    
    def __init__(self, sticky_system, guild_id):
        super().__init__(title="Remove Sticky Message")
        self.sticky_system = sticky_system
        self.guild_id = guild_id
    
    channel = discord.ui.TextInput(
        label="Channel",
        placeholder="Type channel name or ID where sticky should be removed",
        required=True,
        max_length=100
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Parse channel
        channel_id = None
        channel_input = self.channel.value.strip()
        
        if channel_input.startswith('#'):
            channel_name = channel_input[1:]
            channel = discord.utils.get(interaction.guild.channels, name=channel_name)
            if channel:
                channel_id = channel.id
        elif channel_input.startswith('<#') and channel_input.endswith('>'):
            channel_id = int(channel_input[2:-1])
        else:
            try:
                channel_id = int(channel_input)
            except ValueError:
                pass
        
        if not channel_id:
            embed = discord.Embed(
                title="❌ Invalid Channel",
                description="Please provide a valid channel name or ID.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Remove sticky message
        success = await self.sticky_system.remove_sticky_message(channel_id)
        
        if success:
            channel = interaction.guild.get_channel(channel_id)
            embed = discord.Embed(
                title="✅ Sticky Message Removed",
                description=f"Sticky message removed from {channel.mention if channel else 'the channel'}",
                color=discord.Color.green()
            )
        else:
            embed = discord.Embed(
                title="❌ No Sticky Found",
                description="No sticky message found in the specified channel.",
                color=discord.Color.red()
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)

def create_sticky_embed():
    """Creates the main sticky control embed"""
    embed = discord.Embed(
        title="📌 StickyBot Control Panel",
        description="**Persistent Message Management System**\n\n"
                   "Choose an option below to manage sticky messages, get weather updates, "
                   "search Wikipedia/WikiHow, create polls, or view active configurations.",
        color=discord.Color.blue()
    )
    
    embed.add_field(
        name="📌 Create Sticky",
        value="Set up persistent messages that automatically repost",
        inline=True
    )
    
    embed.add_field(
        name="🌤️ Weather",
        value="Get current weather forecasts for any location",
        inline=True
    )
    
    embed.add_field(
        name="📚 Wikipedia",
        value="Search Wikipedia articles for information",
        inline=True
    )
    
    embed.add_field(
        name="📝 WikiHow",
        value="Find step-by-step how-to guides",
        inline=True
    )
    
    embed.add_field(
        name="📊 Create Poll",
        value="Create interactive polls with reactions",
        inline=True
    )
    
    embed.add_field(
        name="📋 Management",
        value="List, view, and remove sticky messages",
        inline=True
    )
    
    embed.set_footer(text="Click the buttons below to get started!")
    
    return embed