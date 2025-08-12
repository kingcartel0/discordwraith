#!/usr/bin/env python3
"""
Centralized Error Logging System
Sends all critical errors, bugs, crashes, and issues to a specific Discord channel
"""

import discord
import asyncio
import traceback
import logging
from datetime import datetime, timezone
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()

class CentralizedErrorLogger:
    """Central error logging system for all workflows"""
    
    def __init__(self, bot: discord.Client = None):
        self.bot = bot
        self.error_channel_id = 1404700513026441348  # Target channel ID
        self.guild_id = 872042429472178208  # Guild ID
        self.webhook_url = None  # Optional webhook for standalone logging
        
    async def log_error(self, 
                       error: Exception, 
                       context: str = "Unknown", 
                       workflow: str = "Unknown Workflow",
                       severity: str = "ERROR",
                       additional_info: dict = None):
        """
        Log an error to the Discord channel with full context
        
        Args:
            error: The exception that occurred
            context: Where/what was happening when error occurred
            workflow: Which workflow/system generated the error
            severity: ERROR, WARNING, CRITICAL, CRASH
            additional_info: Optional dict of additional context
        """
        try:
            # Get error details
            error_type = type(error).__name__
            error_message = str(error)
            
            # Get traceback
            tb = traceback.format_exc()
            
            # Truncate very long tracebacks
            if len(tb) > 1500:
                tb = tb[:1500] + "\n... (truncated)"
                
            # Create embed
            embed = discord.Embed(
                title=f"🚨 {severity}: {error_type}",
                description=f"**Workflow:** {workflow}\n**Context:** {context}",
                color=self._get_color_by_severity(severity),
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add error message
            embed.add_field(
                name="Error Message",
                value=f"```\n{error_message[:1000]}\n```",
                inline=False
            )
            
            # Add traceback if available and not too long
            if tb and tb != "NoneType: None\n":
                embed.add_field(
                    name="Traceback",
                    value=f"```python\n{tb[:1000]}\n```",
                    inline=False
                )
            
            # Add additional info
            if additional_info:
                info_text = "\n".join([f"**{k}:** {v}" for k, v in additional_info.items()])
                embed.add_field(
                    name="Additional Context",
                    value=info_text[:1000],
                    inline=False
                )
            
            embed.set_footer(text=f"🔧 System Error Logger • {workflow}")
            
            # Send to channel
            await self._send_to_channel(embed)
            
        except Exception as e:
            # Fallback logging if Discord fails
            print(f"❌ Failed to log error to Discord: {e}")
            print(f"Original error: {error}")
            
    def _get_color_by_severity(self, severity: str) -> int:
        """Get embed color based on severity level"""
        colors = {
            "WARNING": 0xFFA500,  # Orange
            "ERROR": 0xFF4444,    # Red
            "CRITICAL": 0x8B0000, # Dark Red
            "CRASH": 0x000000,    # Black
            "INFO": 0x3498DB      # Blue
        }
        return colors.get(severity.upper(), 0xFF4444)
        
    async def _send_to_channel(self, embed: discord.Embed):
        """Send embed to the error logging channel"""
        try:
            if self.bot:
                # Use bot instance
                channel = self.bot.get_channel(self.error_channel_id)
                if channel:
                    await channel.send(embed=embed)
                else:
                    print(f"❌ Error channel {self.error_channel_id} not found")
            else:
                # Use webhook or create temporary client
                await self._send_via_webhook(embed)
                
        except Exception as e:
            print(f"❌ Failed to send error to Discord channel: {e}")
            
    async def _send_via_webhook(self, embed: discord.Embed):
        """Send via webhook when no bot instance available"""
        try:
            # Create temporary bot client for error logging
            intents = discord.Intents.default()
            temp_bot = discord.Client(intents=intents)
            
            @temp_bot.event
            async def on_ready():
                try:
                    channel = temp_bot.get_channel(self.error_channel_id)
                    if channel:
                        await channel.send(embed=embed)
                    await temp_bot.close()
                except Exception as e:
                    print(f"❌ Webhook error logging failed: {e}")
                    await temp_bot.close()
            
            discord_token = os.getenv('DISCORD_TOKEN')
            if discord_token:
                await temp_bot.start(discord_token)
                
        except Exception as e:
            print(f"❌ Webhook error logging failed: {e}")

    async def log_workflow_start(self, workflow_name: str, additional_info: dict = None):
        """Log when a workflow starts successfully"""
        try:
            embed = discord.Embed(
                title="✅ Workflow Started",
                description=f"**Workflow:** {workflow_name}",
                color=0x00FF00,  # Green
                timestamp=datetime.now(timezone.utc)
            )
            
            if additional_info:
                info_text = "\n".join([f"**{k}:** {v}" for k, v in additional_info.items()])
                embed.add_field(
                    name="Details",
                    value=info_text[:1000],
                    inline=False
                )
            
            embed.set_footer(text=f"🚀 Workflow Monitor • {workflow_name}")
            await self._send_to_channel(embed)
            
        except Exception as e:
            print(f"❌ Failed to log workflow start: {e}")

    async def log_workflow_crash(self, workflow_name: str, error: Exception, context: str = ""):
        """Log when a workflow crashes completely"""
        await self.log_error(
            error=error,
            context=f"Workflow crashed: {context}",
            workflow=workflow_name,
            severity="CRASH",
            additional_info={"Crash Type": "Complete workflow failure"}
        )

# Global error logger instance
global_error_logger = CentralizedErrorLogger()

def setup_error_logger(bot: discord.Client = None):
    """Setup the global error logger with a bot instance"""
    global global_error_logger
    global_error_logger.bot = bot
    return global_error_logger

async def log_error(error: Exception, 
                   context: str = "Unknown", 
                   workflow: str = "Unknown",
                   severity: str = "ERROR",
                   additional_info: dict = None):
    """Convenience function to log errors globally"""
    await global_error_logger.log_error(error, context, workflow, severity, additional_info)

async def log_workflow_start(workflow_name: str, additional_info: dict = None):
    """Convenience function to log workflow starts"""
    await global_error_logger.log_workflow_start(workflow_name, additional_info)

async def log_workflow_crash(workflow_name: str, error: Exception, context: str = ""):
    """Convenience function to log workflow crashes"""
    await global_error_logger.log_workflow_crash(workflow_name, error, context)