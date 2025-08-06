#!/usr/bin/env python3
"""
Channel Configuration Setup
Sets up lifecycle, updates, and log channels for the CARTEL guild
"""

import asyncio
import discord
import os
import psycopg2
import logging
from typing import Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChannelSetup:
    def __init__(self):
        self.discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        self.database_url = os.getenv('DATABASE_URL')
        self.guild_id = 872042429472178208  # CARTEL guild ID
        
        # Channel names to look for or create
        self.channel_configs = {
            'lifecycle': {
                'names': ['lifecycle', '🔄︱lifecycle', 'bot-lifecycle', 'system-lifecycle'],
                'description': '🔄 Bot lifecycle events and system status updates'
            },
            'updates': {
                'names': ['updates', '📢︱updates', 'bot-updates', 'system-updates', 'star-citizen-updates'],
                'description': '📢 Star Citizen and system update notifications'
            },
            'logs': {
                'names': ['logs', '📝︱logs', 'bot-logs', 'system-logs'],
                'description': '📝 Bot activity logs and monitoring data'
            }
        }
    
    async def setup_channels(self):
        """Setup channels for the CARTEL guild"""
        if not self.discord_token:
            logger.error("❌ No Discord token found")
            return False
        
        # Create Discord client
        intents = discord.Intents.default()
        intents.guilds = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Get the guild
                guild = client.get_guild(self.guild_id)
                if not guild:
                    logger.error(f"❌ Guild {self.guild_id} not found")
                    await client.close()
                    return
                
                logger.info(f"🏢 Setting up channels for: {guild.name}")
                
                # Initialize database if needed
                await self.init_database()
                
                # Find or create channels
                channel_ids = {}
                
                for channel_type, config in self.channel_configs.items():
                    logger.info(f"🔍 Looking for {channel_type} channel...")
                    
                    # Try to find existing channel
                    found_channel = None
                    for channel_name in config['names']:
                        for channel in guild.text_channels:
                            if channel.name.lower() == channel_name.lower():
                                found_channel = channel
                                logger.info(f"✅ Found existing {channel_type} channel: #{channel.name}")
                                break
                        if found_channel:
                            break
                    
                    if not found_channel:
                        # Create new channel if not found
                        try:
                            channel_name = config['names'][0]  # Use first name as default
                            found_channel = await guild.create_text_channel(
                                name=channel_name,
                                topic=config['description'],
                                reason=f"Auto-created {channel_type} channel for bot system"
                            )
                            logger.info(f"✅ Created new {channel_type} channel: #{found_channel.name}")
                        except discord.Forbidden:
                            logger.error(f"❌ No permission to create {channel_type} channel")
                            continue
                        except Exception as e:
                            logger.error(f"❌ Error creating {channel_type} channel: {e}")
                            continue
                    
                    if found_channel:
                        channel_ids[f"{channel_type}_channel_id"] = found_channel.id
                
                # Update database with channel configurations
                if channel_ids:
                    await self.update_guild_config(channel_ids)
                    logger.info(f"✅ Updated guild configuration with {len(channel_ids)} channels")
                
                # Display final configuration
                logger.info("📋 Channel Configuration:")
                for channel_type, channel_id in channel_ids.items():
                    channel = guild.get_channel(channel_id)
                    if channel:
                        logger.info(f"   {channel_type}: #{channel.name} (ID: {channel_id})")
                
            except Exception as e:
                logger.error(f"❌ Error setting up channels: {e}")
            finally:
                await client.close()
        
        try:
            await client.start(self.discord_token)
        except Exception as e:
            logger.error(f"❌ Discord connection failed: {e}")
            return False
        
        return True
    
    async def init_database(self):
        """Initialize guild config database table if needed"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Create guild_config table if it doesn't exist
            cur.execute('''
                CREATE TABLE IF NOT EXISTS guild_config (
                    guild_id BIGINT PRIMARY KEY,
                    organization TEXT,
                    verified_role_name TEXT,
                    log_channel_id BIGINT,
                    updates_channel_id BIGINT,
                    lifecycle_channel_id BIGINT,
                    command_prefix TEXT DEFAULT '!',
                    enable_verification BOOLEAN DEFAULT true,
                    enable_monitoring BOOLEAN DEFAULT true,
                    enable_logging BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            conn.close()
            logger.info("✅ Database initialized")
            
        except Exception as e:
            logger.error(f"❌ Database initialization failed: {e}")
    
    async def update_guild_config(self, channel_ids):
        """Update guild configuration with channel IDs"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Check if guild config exists
            cur.execute("SELECT guild_id FROM guild_config WHERE guild_id = %s", (self.guild_id,))
            exists = cur.fetchone()
            
            if exists:
                # Update existing config
                update_fields = []
                values = []
                
                for field, value in channel_ids.items():
                    update_fields.append(f"{field} = %s")
                    values.append(value)
                
                values.append(self.guild_id)
                update_query = f"UPDATE guild_config SET {', '.join(update_fields)}, updated_at = CURRENT_TIMESTAMP WHERE guild_id = %s"
                cur.execute(update_query, values)
                logger.info("✅ Updated existing guild configuration")
            else:
                # Insert new config
                cur.execute('''
                    INSERT INTO guild_config (guild_id, log_channel_id, updates_channel_id, lifecycle_channel_id, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                ''', (
                    self.guild_id,
                    channel_ids.get('logs_channel_id'),
                    channel_ids.get('updates_channel_id'),
                    channel_ids.get('lifecycle_channel_id')
                ))
                logger.info("✅ Created new guild configuration")
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"❌ Error updating guild config: {e}")

async def main():
    """Main entry point"""
    logger.info("🚀 Starting Channel Setup")
    
    setup = ChannelSetup()
    success = await setup.setup_channels()
    
    if success:
        logger.info("✅ Channel setup completed successfully")
    else:
        logger.error("❌ Channel setup failed")

if __name__ == "__main__":
    asyncio.run(main())