#!/usr/bin/env python3
"""
Discord Discovery and Guild Management System
Automatically enables/disables server discovery and manages guild joining
with configurable time windows for stealth operations.
"""

import discord
from discord.ext import commands, tasks
import asyncio
import logging
import os
import random
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
import json
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DiscoveryManager:
    """Manages Discord bot discovery settings and guild joining behavior"""
    
    def __init__(self, bot_token: str):
        self.bot_token = bot_token
        self.client = None
        
        # Discovery configuration
        self.discovery_config = {
            'enabled': False,
            'join_window_minutes': 5,  # How long to stay discoverable
            'interval_hours': 1,       # How often to enable discovery
            'max_guilds_per_window': 3,  # Max new guilds to join per window
            'stealth_mode': True,      # Extra precautions
        }
        
        # Guild management
        self.joined_guilds = set()
        self.guild_join_times = {}
        self.discovery_windows = []
        
        # Status tracking
        self.last_discovery_enable = None
        self.current_discovery_window = False
        self.guilds_joined_this_window = 0
        
    async def initialize(self):
        """Initialize the Discord client and start monitoring"""
        intents = discord.Intents.default()
        intents.guilds = True
        intents.guild_messages = True
        intents.message_content = False  # Minimal permissions for stealth
        
        self.client = discord.Client(intents=intents)
        
        @self.client.event
        async def on_ready():
            logger.info(f"✅ Discovery Manager connected as {self.client.user}")
            logger.info(f"🎯 Managing {len(self.client.guilds)} guilds")
            
            # Start discovery management tasks
            if not self.discovery_scheduler.is_running():
                self.discovery_scheduler.start()
            if not self.guild_monitor.is_running():
                self.guild_monitor.start()
                
            logger.info("🔧 Discovery management system started")
        
        @self.client.event
        async def on_guild_join(guild):
            """Handle new guild joins during discovery windows"""
            if self.current_discovery_window:
                self.guilds_joined_this_window += 1
                self.joined_guilds.add(guild.id)
                self.guild_join_times[guild.id] = datetime.now(timezone.utc)
                
                logger.info(f"🎯 Joined guild during discovery window: {guild.name} ({guild.id})")
                logger.info(f"📊 Guilds joined this window: {self.guilds_joined_this_window}/{self.discovery_config['max_guilds_per_window']}")
                
                # Check if we should disable discovery early
                if self.guilds_joined_this_window >= self.discovery_config['max_guilds_per_window']:
                    logger.info("🛑 Max guilds reached, disabling discovery early")
                    await self.disable_discovery()
        
        @self.client.event
        async def on_guild_remove(guild):
            """Handle guild removal"""
            if guild.id in self.joined_guilds:
                self.joined_guilds.remove(guild.id)
                if guild.id in self.guild_join_times:
                    del self.guild_join_times[guild.id]
                logger.info(f"🚪 Left guild: {guild.name} ({guild.id})")
        
        # Connect to Discord
        await self.client.start(self.bot_token)
    
    @tasks.loop(minutes=10)
    async def discovery_scheduler(self):
        """Main scheduler for discovery windows"""
        try:
            current_time = datetime.now(timezone.utc)
            
            # Check if it's time for a new discovery window
            if self.should_enable_discovery(current_time):
                await self.enable_discovery_window()
            
            # Check if current window should be closed
            elif self.current_discovery_window and self.should_disable_discovery(current_time):
                await self.disable_discovery()
                
        except Exception as e:
            logger.error(f"Discovery scheduler error: {e}")
    
    @tasks.loop(minutes=1)
    async def guild_monitor(self):
        """Monitor guild activity and manage memberships"""
        try:
            current_time = datetime.now(timezone.utc)
            
            # Clean up old guild join times (older than 24 hours)
            cutoff_time = current_time - timedelta(hours=24)
            old_guilds = [
                guild_id for guild_id, join_time in self.guild_join_times.items()
                if join_time < cutoff_time
            ]
            
            for guild_id in old_guilds:
                if guild_id in self.guild_join_times:
                    del self.guild_join_times[guild_id]
            
            # Optional: Leave guilds after certain time (stealth behavior)
            if self.discovery_config['stealth_mode']:
                await self.manage_stealth_behavior(current_time)
                
        except Exception as e:
            logger.error(f"Guild monitor error: {e}")
    
    def should_enable_discovery(self, current_time: datetime) -> bool:
        """Determine if discovery should be enabled"""
        if self.current_discovery_window:
            return False
            
        # Check if enough time has passed since last enable
        if self.last_discovery_enable:
            time_since_last = current_time - self.last_discovery_enable
            min_interval = timedelta(hours=self.discovery_config['interval_hours'])
            
            if time_since_last < min_interval:
                return False
        
        # Add some randomization for stealth (±15 minutes)
        if self.discovery_config['stealth_mode']:
            random_offset = random.randint(-15, 15)
            if self.last_discovery_enable:
                expected_time = self.last_discovery_enable + timedelta(
                    hours=self.discovery_config['interval_hours'],
                    minutes=random_offset
                )
                return current_time >= expected_time
        
        return True
    
    def should_disable_discovery(self, current_time: datetime) -> bool:
        """Determine if discovery should be disabled"""
        if not self.current_discovery_window or not self.last_discovery_enable:
            return False
            
        window_duration = timedelta(minutes=self.discovery_config['join_window_minutes'])
        return current_time >= (self.last_discovery_enable + window_duration)
    
    async def enable_discovery_window(self):
        """Enable discovery for a limited time window"""
        try:
            current_time = datetime.now(timezone.utc)
            
            logger.info("🎯 ENABLING DISCOVERY WINDOW")
            logger.info(f"⏰ Window duration: {self.discovery_config['join_window_minutes']} minutes")
            logger.info(f"🎯 Max guilds this window: {self.discovery_config['max_guilds_per_window']}")
            
            # Reset window counters
            self.current_discovery_window = True
            self.last_discovery_enable = current_time
            self.guilds_joined_this_window = 0
            
            # Set presence to indicate availability (optional)
            if self.discovery_config['stealth_mode']:
                # Subtle presence
                activity = discord.Activity(
                    type=discord.ActivityType.watching,
                    name="for opportunities"
                )
            else:
                # More obvious presence
                activity = discord.Activity(
                    type=discord.ActivityType.playing,
                    name="Ready to join servers!"
                )
            
            await self.client.change_presence(
                status=discord.Status.online,
                activity=activity
            )
            
            # Log discovery window details
            end_time = current_time + timedelta(minutes=self.discovery_config['join_window_minutes'])
            logger.info(f"📡 Discovery window active until {end_time.strftime('%H:%M:%S UTC')}")
            
        except Exception as e:
            logger.error(f"Error enabling discovery: {e}")
    
    async def disable_discovery(self):
        """Disable discovery and return to stealth mode"""
        try:
            logger.info("🛑 DISABLING DISCOVERY WINDOW")
            logger.info(f"📊 Guilds joined this window: {self.guilds_joined_this_window}")
            
            self.current_discovery_window = False
            
            # Set stealth presence
            activity = discord.Activity(
                type=discord.ActivityType.watching,
                name="aircraft operations"
            )
            
            await self.client.change_presence(
                status=discord.Status.idle,  # Less obvious status
                activity=activity
            )
            
            # Log next discovery window time
            if self.last_discovery_enable:
                next_window = self.last_discovery_enable + timedelta(
                    hours=self.discovery_config['interval_hours']
                )
                logger.info(f"⏳ Next discovery window: {next_window.strftime('%H:%M:%S UTC')}")
            
        except Exception as e:
            logger.error(f"Error disabling discovery: {e}")
    
    async def manage_stealth_behavior(self, current_time: datetime):
        """Implement stealth behaviors for guild management"""
        # Leave guilds that are inactive or suspicious
        for guild in self.client.guilds:
            # Skip our main operational guilds
            if guild.id in [872042429472178208]:  # Main CARTEL guild
                continue
                
            guild_join_time = self.guild_join_times.get(guild.id)
            if not guild_join_time:
                continue  # Don't leave guilds we didn't track joining
                
            # Leave after 4-8 hours (randomized)
            leave_after_hours = random.randint(4, 8)
            if current_time - guild_join_time > timedelta(hours=leave_after_hours):
                try:
                    logger.info(f"🚪 Leaving guild for stealth: {guild.name} ({guild.id})")
                    await guild.leave()
                    
                    if guild.id in self.joined_guilds:
                        self.joined_guilds.remove(guild.id)
                    if guild.id in self.guild_join_times:
                        del self.guild_join_times[guild.id]
                        
                except Exception as e:
                    logger.error(f"Error leaving guild {guild.name}: {e}")
    
    def get_status_report(self) -> Dict:
        """Get current status of discovery management"""
        current_time = datetime.now(timezone.utc)
        
        next_window = None
        if self.last_discovery_enable:
            next_window = self.last_discovery_enable + timedelta(
                hours=self.discovery_config['interval_hours']
            )
        
        return {
            'discovery_active': self.current_discovery_window,
            'guilds_joined_this_window': self.guilds_joined_this_window,
            'total_guilds': len(self.client.guilds) if self.client else 0,
            'last_discovery_enable': self.last_discovery_enable.isoformat() if self.last_discovery_enable else None,
            'next_discovery_window': next_window.isoformat() if next_window else None,
            'stealth_mode': self.discovery_config['stealth_mode'],
            'config': self.discovery_config
        }
    
    async def force_enable_discovery(self, duration_minutes: int = None):
        """Manually enable discovery window"""
        if duration_minutes:
            self.discovery_config['join_window_minutes'] = duration_minutes
        
        await self.enable_discovery_window()
        logger.info(f"🔧 Manually enabled discovery for {self.discovery_config['join_window_minutes']} minutes")
    
    async def force_disable_discovery(self):
        """Manually disable discovery window"""
        await self.disable_discovery()
        logger.info("🔧 Manually disabled discovery")
    
    def update_config(self, new_config: Dict):
        """Update discovery configuration"""
        self.discovery_config.update(new_config)
        logger.info(f"🔧 Updated discovery config: {new_config}")

async def main():
    """Main function to run the Discovery Manager"""
    bot_token = os.getenv('DISCORD_BOT_TOKEN')
    if not bot_token:
        logger.error("❌ DISCORD_BOT_TOKEN environment variable not set")
        return
    
    logger.info("🚀 Starting Discord Discovery Manager")
    
    # Create and initialize discovery manager
    discovery_manager = DiscoveryManager(bot_token)
    
    try:
        await discovery_manager.initialize()
    except KeyboardInterrupt:
        logger.info("🛑 Discovery Manager stopped by user")
    except Exception as e:
        logger.error(f"Discovery Manager error: {e}")
    finally:
        if discovery_manager.client:
            await discovery_manager.client.close()

if __name__ == "__main__":
    # Run the discovery manager
    asyncio.run(main())