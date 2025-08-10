
#!/usr/bin/env python3
"""
Discord Channel Command Crawler
Scans specified channels for animation theme commands and extracts them
"""

import discord
from discord.ext import commands
import re
import json
import asyncio
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class ChannelCommandCrawler:
    def __init__(self, bot):
        self.bot = bot
        self.animation_theme_manager = None
        
    async def scan_channels_for_animation_commands(self, guild_id: int, channel_ids: List[int]) -> List[Dict]:
        """Scan specified channels for animation theme commands"""
        found_commands = []
        
        guild = self.bot.get_guild(guild_id)
        if not guild:
            logger.error(f"❌ Guild {guild_id} not found")
            return found_commands
        
        for channel_id in channel_ids:
            channel = guild.get_channel(channel_id)
            if not channel:
                logger.warning(f"⚠️ Channel {channel_id} not found")
                continue
                
            logger.info(f"🔍 Scanning channel: {channel.name}")
            
            try:
                async for message in channel.history(limit=None):
                    # Look for animation theme commands in message content
                    if message.content:
                        commands = self.extract_animation_commands(message.content)
                        for cmd in commands:
                            cmd['message_id'] = message.id
                            cmd['channel_id'] = channel_id
                            cmd['channel_name'] = channel.name
                            cmd['timestamp'] = message.created_at.isoformat()
                            cmd['author'] = str(message.author)
                            found_commands.append(cmd)
                    
                    # Look for commands in embeds
                    if message.embeds:
                        for embed in message.embeds:
                            embed_commands = self.extract_commands_from_embed(embed)
                            for cmd in embed_commands:
                                cmd['message_id'] = message.id
                                cmd['channel_id'] = channel_id
                                cmd['channel_name'] = channel.name
                                cmd['timestamp'] = message.created_at.isoformat()
                                cmd['author'] = str(message.author)
                                cmd['source'] = 'embed'
                                found_commands.append(cmd)
                                
            except Exception as e:
                logger.error(f"❌ Error scanning channel {channel.name}: {e}")
                
        logger.info(f"✅ Found {len(found_commands)} animation theme commands")
        return found_commands
    
    def extract_animation_commands(self, content: str) -> List[Dict]:
        """Extract animation theme commands from message content"""
        commands = []
        
        # Pattern for add-animation-theme commands
        add_pattern = r'/add-animation-theme\s+theme_name:\s*([^\s]+)\s+background_image:\s*([^\s]+)(?:\s+overlay_opacity:\s*([0-9.]+))?(?:\s+background_color:\s*([^\s]+))?'
        
        matches = re.finditer(add_pattern, content, re.IGNORECASE)
        for match in matches:
            theme_name = match.group(1).strip('"\'')
            background_image = match.group(2).strip('"\'')
            overlay_opacity = float(match.group(3)) if match.group(3) else 0.7
            background_color = match.group(4).strip('"\'') if match.group(4) else "40,40,50,255"
            
            commands.append({
                'command_type': 'add_animation_theme',
                'theme_name': theme_name,
                'background_image': background_image,
                'overlay_opacity': overlay_opacity,
                'background_color': background_color,
                'raw_command': match.group(0)
            })
        
        # Pattern for set-animation-theme commands
        set_pattern = r'/set-animation-theme\s+theme_name:\s*([^\s]+)'
        
        matches = re.finditer(set_pattern, content, re.IGNORECASE)
        for match in matches:
            theme_name = match.group(1).strip('"\'')
            
            commands.append({
                'command_type': 'set_animation_theme',
                'theme_name': theme_name,
                'raw_command': match.group(0)
            })
        
        return commands
    
    def extract_commands_from_embed(self, embed: discord.Embed) -> List[Dict]:
        """Extract animation theme commands from Discord embeds"""
        commands = []
        
        # Check embed title and description for commands
        text_content = ""
        if embed.title:
            text_content += embed.title + " "
        if embed.description:
            text_content += embed.description + " "
        
        # Check embed fields
        for field in embed.fields:
            if field.name:
                text_content += field.name + " "
            if field.value:
                text_content += field.value + " "
        
        if text_content:
            return self.extract_animation_commands(text_content)
        
        return commands
    
    async def apply_found_commands(self, commands: List[Dict], guild_id: int) -> Dict:
        """Apply the found animation theme commands"""
        if not self.animation_theme_manager:
            from .animation_themes import AnimationThemeManager
            self.animation_theme_manager = AnimationThemeManager()
        
        results = {
            'added_themes': 0,
            'set_themes': 0,
            'errors': [],
            'processed_commands': []
        }
        
        for cmd in commands:
            try:
                if cmd['command_type'] == 'add_animation_theme':
                    success = await self.animation_theme_manager.add_theme(
                        guild_id=guild_id,
                        theme_name=cmd['theme_name'],
                        background_image_url=cmd['background_image'],
                        background_color=cmd['background_color'],
                        overlay_opacity=cmd['overlay_opacity']
                    )
                    
                    if success:
                        results['added_themes'] += 1
                        results['processed_commands'].append({
                            'type': 'add',
                            'theme_name': cmd['theme_name'],
                            'status': 'success'
                        })
                    else:
                        results['errors'].append(f"Failed to add theme: {cmd['theme_name']}")
                        
                elif cmd['command_type'] == 'set_animation_theme':
                    success = await self.animation_theme_manager.set_active_theme(
                        guild_id=guild_id,
                        theme_name=cmd['theme_name']
                    )
                    
                    if success:
                        results['set_themes'] += 1
                        results['processed_commands'].append({
                            'type': 'set',
                            'theme_name': cmd['theme_name'],
                            'status': 'success'
                        })
                    else:
                        results['errors'].append(f"Failed to set theme: {cmd['theme_name']}")
                        
            except Exception as e:
                results['errors'].append(f"Error processing {cmd['command_type']}: {str(e)}")
        
        return results

class ChannelCrawlerCommands:
    def __init__(self, bot):
        self.bot = bot
        self.crawler = ChannelCommandCrawler(bot)
    
    async def crawl_channel(self, interaction: discord.Interaction, channel_url: str = None, command_name: str = None):
        """Crawl channel for animation theme commands - compatibility method"""
        await self.crawl_and_apply_themes(interaction)
    
    async def crawl_and_apply_themes(self, interaction: discord.Interaction):
        """Crawl specified channels and apply found animation theme commands"""
        
        # Check permissions
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ You need administrator permissions to use this command!", 
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # The channels you specified
        channel_ids = [
            1383282110638592081,
            1395004335360049232,
            1395066027833954365,
            1395721069452853248
        ]
        
        guild_id = interaction.guild_id
        
        # Scan channels for commands
        await interaction.followup.send("🔍 Scanning channels for animation theme commands...")
        
        found_commands = await self.crawler.scan_channels_for_animation_commands(guild_id, channel_ids)
        
        if not found_commands:
            await interaction.followup.send("❌ No animation theme commands found in the specified channels.")
            return
        
        # Show what was found
        embed = discord.Embed(
            title="🔍 Found Animation Theme Commands",
            description=f"Found {len(found_commands)} animation theme commands",
            color=0x00ff00
        )
        
        add_commands = [cmd for cmd in found_commands if cmd['command_type'] == 'add_animation_theme']
        set_commands = [cmd for cmd in found_commands if cmd['command_type'] == 'set_animation_theme']
        
        if add_commands:
            theme_names = [cmd['theme_name'] for cmd in add_commands[:10]]  # Show first 10
            embed.add_field(
                name=f"📝 Add Theme Commands ({len(add_commands)})",
                value="\n".join(f"• {name}" for name in theme_names) + 
                      (f"\n... and {len(add_commands) - 10} more" if len(add_commands) > 10 else ""),
                inline=False
            )
        
        if set_commands:
            theme_names = [cmd['theme_name'] for cmd in set_commands[:10]]  # Show first 10
            embed.add_field(
                name=f"🎯 Set Theme Commands ({len(set_commands)})",
                value="\n".join(f"• {name}" for name in theme_names) + 
                      (f"\n... and {len(set_commands) - 10} more" if len(set_commands) > 10 else ""),
                inline=False
            )
        
        await interaction.followup.send(embed=embed)
        
        # Apply the commands
        await interaction.followup.send("⚙️ Applying found animation theme commands...")
        
        results = await self.crawler.apply_found_commands(found_commands, guild_id)
        
        # Show results
        result_embed = discord.Embed(
            title="✅ Animation Theme Commands Applied",
            color=0x00ff00
        )
        
        result_embed.add_field(
            name="📊 Results",
            value=f"• Added themes: {results['added_themes']}\n• Set themes: {results['set_themes']}\n• Errors: {len(results['errors'])}",
            inline=False
        )
        
        if results['errors']:
            error_text = "\n".join(results['errors'][:5])  # Show first 5 errors
            if len(results['errors']) > 5:
                error_text += f"\n... and {len(results['errors']) - 5} more errors"
            
            result_embed.add_field(
                name="❌ Errors",
                value=error_text,
                inline=False
            )
        
        await interaction.followup.send(embed=result_embed)
        
        # Save commands to file for reference
        try:
            with open('crawled_animation_commands.json', 'w') as f:
                json.dump(found_commands, f, indent=2, default=str)
            
            await interaction.followup.send(
                "💾 All found commands have been saved to `crawled_animation_commands.json` for reference.",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error saving commands: {e}")
