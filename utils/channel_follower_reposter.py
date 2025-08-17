"""
Channel Follower Reposter System
Monitors channels that receive followed channel posts and reposts them with custom branding
"""

import asyncio
import aiohttp
import json
import logging
import os
from datetime import datetime, timezone
from typing import Optional, Dict, List, Any
import discord
from discord.ext import commands
import psycopg2

logger = logging.getLogger(__name__)

class ChannelFollowerReposter:
    """Monitors followed channel posts and reposts them with custom branding"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.database_url = os.environ.get('DATABASE_URL')
        self.monitored_channels = {}  # channel_id: config
        self.processed_messages = set()  # Track processed message IDs
        
        # Initialize database
        self.init_database()
        
        logger.info("✅ Channel Follower Reposter initialized")
    
    def init_database(self):
        """Initialize database tables for channel following"""
        if not self.database_url:
            logger.warning("⚠️ No database URL found")
            return
            
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Create channel monitoring table
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS channel_monitoring (
                            id SERIAL PRIMARY KEY,
                            guild_id BIGINT NOT NULL,
                            source_channel_id BIGINT NOT NULL,
                            target_channel_id BIGINT NOT NULL,
                            webhook_url TEXT,
                            webhook_name TEXT DEFAULT 'CARTEL News',
                            webhook_avatar_url TEXT,
                            custom_branding JSONB DEFAULT '{}',
                            enabled BOOLEAN DEFAULT TRUE,
                            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                            updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                            UNIQUE(source_channel_id, target_channel_id)
                        )
                    ''')
                    
                    # Create processed messages table to prevent duplicates
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS processed_reposts (
                            message_id BIGINT PRIMARY KEY,
                            source_channel_id BIGINT NOT NULL,
                            target_channel_id BIGINT NOT NULL,
                            original_message_id BIGINT NOT NULL,
                            repost_message_id BIGINT,
                            processed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                        )
                    ''')
                    
            logger.info("✅ Channel monitoring database initialized")
        except Exception as e:
            logger.error(f"❌ Error initializing database: {e}")
    
    def load_monitoring_configs(self):
        """Load monitoring configurations from database"""
        if not self.database_url:
            return
            
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT source_channel_id, target_channel_id, webhook_url, 
                               webhook_name, webhook_avatar_url, custom_branding, enabled
                        FROM channel_monitoring 
                        WHERE enabled = TRUE
                    ''')
                    
                    for row in cursor.fetchall():
                        source_id, target_id, webhook_url, webhook_name, webhook_avatar, branding, enabled = row
                        
                        self.monitored_channels[source_id] = {
                            'target_channel_id': target_id,
                            'webhook_url': webhook_url,
                            'webhook_name': webhook_name or 'CARTEL News',
                            'webhook_avatar_url': webhook_avatar,
                            'custom_branding': branding or {},
                            'enabled': enabled
                        }
                        
            logger.info(f"📺 Loaded {len(self.monitored_channels)} channel monitoring configs")
            
            # Load recent processed messages to prevent duplicates on restart
            self.load_processed_messages()
            
        except Exception as e:
            logger.error(f"❌ Error loading monitoring configs: {e}")
    
    def load_processed_messages(self):
        """Load recent processed messages from database to prevent duplicates on restart"""
        if not self.database_url:
            return
            
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Load messages processed in the last 24 hours
                    cursor.execute('''
                        SELECT message_id FROM processed_reposts 
                        WHERE processed_at > NOW() - INTERVAL '24 hours'
                        ORDER BY processed_at DESC
                    ''')
                    
                    processed_count = 0
                    for (message_id,) in cursor.fetchall():
                        self.processed_messages.add(message_id)
                        processed_count += 1
                        
            logger.info(f"🔄 Loaded {processed_count} recent processed messages to prevent duplicates")
            
        except Exception as e:
            logger.error(f"❌ Error loading processed messages: {e}")
    
    async def add_channel_monitoring(self, guild_id: int, source_channel_id: int, target_channel_id: int, 
                                   webhook_url: str = None, webhook_name: str = "CARTEL News", 
                                   webhook_avatar_url: str = None, custom_branding: Dict = None):
        """Add a new channel monitoring configuration"""
        if not self.database_url:
            raise Exception("Database not configured")
        
        if custom_branding is None:
            custom_branding = {
                'footer_text': 'CARTEL • Official News',
                'color': 0xF4C430,  # Gold
                'add_cartel_prefix': True
            }
        
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        INSERT INTO channel_monitoring 
                        (guild_id, source_channel_id, target_channel_id, webhook_url, 
                         webhook_name, webhook_avatar_url, custom_branding)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (source_channel_id, target_channel_id) 
                        DO UPDATE SET
                            webhook_url = EXCLUDED.webhook_url,
                            webhook_name = EXCLUDED.webhook_name,
                            webhook_avatar_url = EXCLUDED.webhook_avatar_url,
                            custom_branding = EXCLUDED.custom_branding,
                            updated_at = NOW()
                    ''', (guild_id, source_channel_id, target_channel_id, webhook_url, 
                          webhook_name, webhook_avatar_url, json.dumps(custom_branding)))
            
            # Update in-memory config
            self.monitored_channels[source_channel_id] = {
                'target_channel_id': target_channel_id,
                'webhook_url': webhook_url,
                'webhook_name': webhook_name,
                'webhook_avatar_url': webhook_avatar_url,
                'custom_branding': custom_branding,
                'enabled': True
            }
            
            logger.info(f"✅ Added channel monitoring: {source_channel_id} → {target_channel_id}")
            
        except Exception as e:
            logger.error(f"❌ Error adding channel monitoring: {e}")
            raise
    
    async def create_webhook_if_needed(self, target_channel_id: int, webhook_name: str = "CARTEL News",
                                     webhook_avatar_url: str = None) -> Optional[str]:
        """Create a webhook for the target channel if it doesn't exist"""
        try:
            target_channel = self.bot.get_channel(target_channel_id)
            if not target_channel:
                raise Exception(f"Target channel {target_channel_id} not found")
            
            # Check if we already have a webhook for this channel
            webhooks = await target_channel.webhooks()
            existing_webhook = None
            
            for webhook in webhooks:
                if webhook.name == webhook_name:
                    existing_webhook = webhook
                    break
            
            if existing_webhook:
                logger.info(f"📎 Using existing webhook: {existing_webhook.name}")
                return existing_webhook.url
            
            # Create new webhook
            avatar_data = None
            if webhook_avatar_url:
                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(webhook_avatar_url) as resp:
                            if resp.status == 200:
                                avatar_data = await resp.read()
                except Exception as e:
                    logger.warning(f"⚠️ Could not fetch webhook avatar: {e}")
            
            new_webhook = await target_channel.create_webhook(
                name=webhook_name,
                avatar=avatar_data,
                reason="CARTEL Channel Follower Reposter"
            )
            
            logger.info(f"✅ Created new webhook: {new_webhook.name}")
            return new_webhook.url
            
        except Exception as e:
            logger.error(f"❌ Error creating webhook: {e}")
            raise
    
    def is_followed_channel_message(self, message: discord.Message) -> bool:
        """Check if a message is from a followed channel (has the followed channel embed style)"""
        # Check for the distinctive followed channel message pattern
        if message.embeds:
            embed = message.embeds[0]
            # Followed channel messages typically have a footer with the original server name
            if embed.footer and embed.footer.text:
                return True
            # Also check for the crosspost flag
            if hasattr(message, 'flags') and message.flags.crossposted:
                return True
        
        # Check if the message has the crosspost flag
        if hasattr(message, 'flags') and message.flags.crossposted:
            return True
            
        # Check if message is from a news channel
        if hasattr(message.channel, 'type') and message.channel.type == discord.ChannelType.news:
            return True
            
        return False
    
    async def repost_with_branding(self, original_message: discord.Message, config: Dict):
        """Repost a message with custom CARTEL branding"""
        try:
            webhook_url = config.get('webhook_url')
            if not webhook_url:
                logger.warning("⚠️ No webhook URL configured for reposting")
                return
            
            # Get custom branding settings
            branding = config.get('custom_branding', {})
            webhook_name = config.get('webhook_name', 'CARTEL News')
            webhook_avatar = config.get('webhook_avatar_url')
            
            # Process the original content
            content = original_message.content or ""
            
            # Add CARTEL prefix if enabled
            if branding.get('add_cartel_prefix', True):
                if content and not content.startswith("🏛️ **CARTEL**"):
                    content = f"🏛️ **CARTEL** • {content}"
                elif not content:
                    content = "🏛️ **CARTEL** • News Update"
            
            # Build embeds with CARTEL branding
            embeds_data = []
            
            if original_message.embeds:
                for embed in original_message.embeds:
                    embed_dict = embed.to_dict()
                    
                    # Apply text replacements
                    text_replacements = branding.get('text_replacements', {})
                    if text_replacements:
                        # Replace text in all string fields
                        embed_dict = self.apply_text_replacements(embed_dict, text_replacements)
                    
                    # Apply custom color (bright pink for Star Citizen content)
                    embed_dict['color'] = branding.get('color', 0xFF1493)  # Bright pink
                    
                    # Replace author field to remove TrackerSC.com branding
                    if 'author' in embed_dict:
                        # Keep original name but remove only TrackerSC.com references
                        original_name = embed_dict['author'].get('name', '')
                        cleaned_name = original_name.replace(' - TrackerSC.com', '').replace('TrackerSC.com', '').strip()
                        # Remove any trailing " - " that might be left
                        if cleaned_name.endswith(' -'):
                            cleaned_name = cleaned_name[:-2].strip()
                        
                        embed_dict['author'] = {
                            'name': cleaned_name,
                            'icon_url': 'https://i.ibb.co/JRVWXxcR/0a10a1000.jpg'
                        }
                        # Remove original URL if it exists
                        if 'url' in embed_dict['author']:
                            del embed_dict['author']['url']
                    
                    # Handle images: use banner as large image only if no original image exists
                    if not embed_dict.get('image'):
                        # No original image, use our banner as large image
                        embed_dict['image'] = {
                            'url': 'https://i.ibb.co/k635DYBT/000bannersc.jpg'
                        }
                    
                    # Preserve original thumbnail for CCU game reposts (always keep if it exists)
                    
                    # Preserve original URL for clickable titles (especially Star Citizen links)
                    # This ensures links to RSI website are maintained
                    
                    # Update footer with CARTEL branding
                    footer_text = branding.get('footer_text', 'CARTEL • Star Citizen News')
                    embed_dict['footer'] = {
                        'text': footer_text,
                        'icon_url': 'https://cdn.discordapp.com/icons/872042429472178208/a_5f2338cc84ed7c561359493d6b6d1234.gif'
                    }
                    
                    # Add timestamp
                    embed_dict['timestamp'] = datetime.now(timezone.utc).isoformat()
                    
                    embeds_data.append(embed_dict)
            else:
                # Create a new embed if none exists
                description_text = original_message.content or "News Update"
                
                # Apply text replacements to description
                text_replacements = branding.get('text_replacements', {})
                if text_replacements:
                    for old_text, new_text in text_replacements.items():
                        description_text = description_text.replace(old_text, new_text)
                
                embed_dict = {
                    'description': description_text,
                    'color': branding.get('color', 0xFF00FF),
                    'footer': {
                        'text': branding.get('footer_text', 'CARTEL • Official News'),
                        'icon_url': 'https://i.ibb.co/JRVWXxcR/0a10a1000.jpg'
                    },
                    'timestamp': datetime.now(timezone.utc).isoformat()
                }
                embeds_data.append(embed_dict)
            
            # Prepare webhook payload
            webhook_data = {
                'content': content[:2000],  # Discord limit
                'embeds': embeds_data[:10],  # Discord limit
                'username': webhook_name,
                'avatar_url': webhook_avatar or 'https://i.ibb.co/JRVWXxcR/0a10a1000.jpg'
            }
            
            # Send via webhook
            async with aiohttp.ClientSession() as session:
                async with session.post(webhook_url, json=webhook_data) as resp:
                    if resp.status in [200, 204]:
                        logger.info(f"✅ Successfully reposted message from {original_message.channel.name}")
                        
                        # Record the repost
                        await self.record_repost(original_message, config)
                        
                    else:
                        error_text = await resp.text()
                        logger.error(f"❌ Webhook failed ({resp.status}): {error_text}")
                        
        except Exception as e:
            logger.error(f"❌ Error reposting message: {e}")
    
    def apply_text_replacements(self, embed_dict: dict, text_replacements: dict) -> dict:
        """Apply text replacements to all string fields in embed"""
        if isinstance(embed_dict, dict):
            for key, value in embed_dict.items():
                if isinstance(value, str):
                    # Apply all text replacements
                    for old_text, new_text in text_replacements.items():
                        value = value.replace(old_text, new_text)
                    embed_dict[key] = value
                elif isinstance(value, (dict, list)):
                    embed_dict[key] = self.apply_text_replacements(value, text_replacements)
        elif isinstance(embed_dict, list):
            return [self.apply_text_replacements(item, text_replacements) for item in embed_dict]
        return embed_dict
    
    async def record_repost(self, original_message: discord.Message, config: Dict):
        """Record a successful repost to prevent duplicates"""
        if not self.database_url:
            return
            
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        INSERT INTO processed_reposts 
                        (message_id, source_channel_id, target_channel_id, original_message_id)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (message_id) DO NOTHING
                    ''', (original_message.id, original_message.channel.id, 
                          config['target_channel_id'], original_message.id))
                    
            # Add to in-memory cache
            self.processed_messages.add(original_message.id)
            
        except Exception as e:
            logger.error(f"❌ Error recording repost: {e}")
    
    async def is_message_already_processed(self, message_id: int) -> bool:
        """Check if a message has already been processed"""
        if not self.database_url:
            return False
            
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT 1 FROM processed_reposts 
                        WHERE message_id = %s
                        LIMIT 1
                    ''', (message_id,))
                    
                    return cursor.fetchone() is not None
                    
        except Exception as e:
            logger.error(f"❌ Error checking processed messages: {e}")
            return False
    
    async def handle_message(self, message: discord.Message):
        """Handle new messages and check if they should be reposted"""
        # Skip if message is from a bot (except specific followed channel bots)
        if message.author.bot and not self.is_followed_channel_message(message):
            return
        
        # Skip if we've already processed this message
        if message.id in self.processed_messages:
            logger.debug(f"🔄 Skipping already processed message {message.id}")
            return
            
        # Check if this channel is monitored
        channel_id = message.channel.id
        if channel_id not in self.monitored_channels:
            return
            
        config = self.monitored_channels[channel_id]
        if not config.get('enabled', True):
            return
        
        # Check database to ensure we haven't processed this message before
        if await self.is_message_already_processed(message.id):
            logger.debug(f"🔄 Message {message.id} already processed (found in database)")
            self.processed_messages.add(message.id)  # Add to memory cache
            return
        
        # Check if this appears to be a followed channel message
        if self.is_followed_channel_message(message) or message.channel.type == discord.ChannelType.news:
            logger.info(f"📨 Detected followed channel message in #{message.channel.name}")
            await self.repost_with_branding(message, config)
        else:
            logger.debug(f"📝 Regular message in monitored channel #{message.channel.name} - not reposting")
    
    async def get_monitoring_status(self, guild_id: int) -> List[Dict]:
        """Get monitoring status for a guild"""
        if not self.database_url:
            return []
            
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT source_channel_id, target_channel_id, webhook_name, 
                               custom_branding, enabled, created_at
                        FROM channel_monitoring 
                        WHERE guild_id = %s
                        ORDER BY created_at DESC
                    ''', (guild_id,))
                    
                    result = []
                    for row in cursor.fetchall():
                        source_id, target_id, webhook_name, branding, enabled, created_at = row
                        
                        # Get channel names
                        source_channel = self.bot.get_channel(source_id)
                        target_channel = self.bot.get_channel(target_id)
                        
                        result.append({
                            'source_channel_id': source_id,
                            'target_channel_id': target_id,
                            'source_channel_name': source_channel.name if source_channel else f"ID:{source_id}",
                            'target_channel_name': target_channel.name if target_channel else f"ID:{target_id}",
                            'webhook_name': webhook_name,
                            'branding': branding or {},
                            'enabled': enabled,
                            'created_at': created_at
                        })
                    
                    return result
                    
        except Exception as e:
            logger.error(f"❌ Error getting monitoring status: {e}")
            return []
    
    async def remove_monitoring(self, source_channel_id: int, target_channel_id: int):
        """Remove monitoring for a channel pair"""
        if not self.database_url:
            raise Exception("Database not configured")
            
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        DELETE FROM channel_monitoring 
                        WHERE source_channel_id = %s AND target_channel_id = %s
                    ''', (source_channel_id, target_channel_id))
                    
                    if cursor.rowcount > 0:
                        # Remove from in-memory cache
                        if source_channel_id in self.monitored_channels:
                            del self.monitored_channels[source_channel_id]
                        
                        logger.info(f"✅ Removed monitoring: {source_channel_id} → {target_channel_id}")
                        return True
                    else:
                        return False
                        
        except Exception as e:
            logger.error(f"❌ Error removing monitoring: {e}")
            raise