"""
StickyBot functionality - Persistent messages system
Keeps important messages visible by reposting them automatically
"""

import asyncio
import discord
import psycopg2
import os
from datetime import datetime, timedelta
from typing import Dict, Optional, List
import json

class StickyMessage:
    def __init__(self, bot):
        self.bot = bot
        self.active_stickies: Dict[int, dict] = {}  # channel_id -> sticky_data
        self.message_counts: Dict[int, int] = {}  # channel_id -> message_count
        self.last_sticky_times: Dict[int, datetime] = {}  # channel_id -> last_post_time
        self.sticky_tasks: Dict[int, asyncio.Task] = {}  # channel_id -> task
        self.init_database()
        
    def init_database(self):
        """Initialize sticky messages database"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            # Create sticky messages table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sticky_messages (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    message_content TEXT NOT NULL,
                    embed_data TEXT,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_by BIGINT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_message_id BIGINT,
                    post_interval INTEGER DEFAULT 15,
                    message_threshold INTEGER DEFAULT 5,
                    is_webhook BOOLEAN DEFAULT FALSE,
                    webhook_name TEXT,
                    webhook_avatar TEXT,
                    UNIQUE(channel_id)
                )
            ''')
            
            # Create message tracking table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sticky_message_tracking (
                    id SERIAL PRIMARY KEY,
                    channel_id BIGINT NOT NULL,
                    message_count INTEGER DEFAULT 0,
                    last_post_time TIMESTAMP,
                    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            conn.close()
            print("✅ Sticky messages database initialized successfully")
            
        except Exception as e:
            print(f"❌ Error initializing sticky messages database: {e}")
    
    async def load_active_stickies(self):
        """Load active sticky messages from database on startup"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT channel_id, guild_id, message_content, embed_data, 
                       post_interval, message_threshold, is_webhook, 
                       webhook_name, webhook_avatar, last_message_id
                FROM sticky_messages 
                WHERE is_active = TRUE
            ''')
            
            results = cursor.fetchall()
            conn.close()
            
            for row in results:
                channel_id, guild_id, content, embed_data, interval, threshold, is_webhook, webhook_name, webhook_avatar, last_msg_id = row
                
                # Load sticky data
                self.active_stickies[channel_id] = {
                    'guild_id': guild_id,
                    'content': content,
                    'embed_data': json.loads(embed_data) if embed_data else None,
                    'interval': interval,
                    'threshold': threshold,
                    'is_webhook': is_webhook,
                    'webhook_name': webhook_name,
                    'webhook_avatar': webhook_avatar,
                    'last_message_id': last_msg_id
                }
                
                # Start monitoring task
                self.sticky_tasks[channel_id] = asyncio.create_task(
                    self.monitor_channel(channel_id)
                )
                
            print(f"✅ Loaded {len(results)} active sticky messages")
            
        except Exception as e:
            print(f"❌ Error loading active stickies: {e}")
    
    async def create_sticky_message(self, channel_id: int, guild_id: int, content: str, 
                                  user_id: int, embed_data: dict = None, 
                                  is_webhook: bool = False, webhook_name: str = None,
                                  webhook_avatar: str = None) -> bool:
        """Create a new sticky message"""
        try:
            # Stop existing sticky if any
            await self.stop_sticky_message(channel_id)
            
            # Save to database
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO sticky_messages 
                (guild_id, channel_id, message_content, embed_data, created_by, 
                 is_webhook, webhook_name, webhook_avatar, is_active)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (channel_id) DO UPDATE SET
                    message_content = EXCLUDED.message_content,
                    embed_data = EXCLUDED.embed_data,
                    created_by = EXCLUDED.created_by,
                    is_webhook = EXCLUDED.is_webhook,
                    webhook_name = EXCLUDED.webhook_name,
                    webhook_avatar = EXCLUDED.webhook_avatar,
                    is_active = TRUE,
                    created_at = CURRENT_TIMESTAMP
            ''', (guild_id, channel_id, content, 
                  json.dumps(embed_data) if embed_data else None,
                  user_id, is_webhook, webhook_name, webhook_avatar, True))
            
            conn.commit()
            conn.close()
            
            # Add to active stickies
            self.active_stickies[channel_id] = {
                'guild_id': guild_id,
                'content': content,
                'embed_data': embed_data,
                'interval': 15,  # Default 15 seconds
                'threshold': 5,  # Default 5 messages
                'is_webhook': is_webhook,
                'webhook_name': webhook_name,
                'webhook_avatar': webhook_avatar,
                'last_message_id': None
            }
            
            # Reset tracking
            self.message_counts[channel_id] = 0
            self.last_sticky_times[channel_id] = datetime.now()
            
            # Start monitoring task
            self.sticky_tasks[channel_id] = asyncio.create_task(
                self.monitor_channel(channel_id)
            )
            
            # Post immediately
            await self.post_sticky_message(channel_id)
            
            return True
            
        except Exception as e:
            print(f"❌ Error creating sticky message: {e}")
            return False
    
    async def stop_sticky_message(self, channel_id: int) -> bool:
        """Stop sticky message in a channel"""
        try:
            # Cancel monitoring task
            if channel_id in self.sticky_tasks:
                self.sticky_tasks[channel_id].cancel()
                del self.sticky_tasks[channel_id]
            
            # Remove from active stickies
            if channel_id in self.active_stickies:
                del self.active_stickies[channel_id]
            
            # Clean up tracking
            if channel_id in self.message_counts:
                del self.message_counts[channel_id]
            if channel_id in self.last_sticky_times:
                del self.last_sticky_times[channel_id]
            
            # Update database
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE sticky_messages 
                SET is_active = FALSE 
                WHERE channel_id = %s
            ''', (channel_id,))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            print(f"❌ Error stopping sticky message: {e}")
            return False
    
    async def restart_sticky_message(self, channel_id: int) -> bool:
        """Restart a previously stopped sticky message"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            # Get sticky data
            cursor.execute('''
                SELECT guild_id, message_content, embed_data, 
                       post_interval, message_threshold, is_webhook, 
                       webhook_name, webhook_avatar
                FROM sticky_messages 
                WHERE channel_id = %s
            ''', (channel_id,))
            
            result = cursor.fetchone()
            if not result:
                return False
            
            guild_id, content, embed_data, interval, threshold, is_webhook, webhook_name, webhook_avatar = result
            
            # Update as active
            cursor.execute('''
                UPDATE sticky_messages 
                SET is_active = TRUE 
                WHERE channel_id = %s
            ''', (channel_id,))
            
            conn.commit()
            conn.close()
            
            # Add to active stickies
            self.active_stickies[channel_id] = {
                'guild_id': guild_id,
                'content': content,
                'embed_data': json.loads(embed_data) if embed_data else None,
                'interval': interval,
                'threshold': threshold,
                'is_webhook': is_webhook,
                'webhook_name': webhook_name,
                'webhook_avatar': webhook_avatar,
                'last_message_id': None
            }
            
            # Reset tracking
            self.message_counts[channel_id] = 0
            self.last_sticky_times[channel_id] = datetime.now()
            
            # Start monitoring task
            self.sticky_tasks[channel_id] = asyncio.create_task(
                self.monitor_channel(channel_id)
            )
            
            # Post immediately
            await self.post_sticky_message(channel_id)
            
            return True
            
        except Exception as e:
            print(f"❌ Error restarting sticky message: {e}")
            return False
    
    async def monitor_channel(self, channel_id: int):
        """Monitor channel for message activity and repost sticky as needed"""
        try:
            while channel_id in self.active_stickies:
                await asyncio.sleep(1)  # Check every second
                
                sticky_data = self.active_stickies.get(channel_id)
                if not sticky_data:
                    break
                
                current_time = datetime.now()
                last_post = self.last_sticky_times.get(channel_id, current_time)
                message_count = self.message_counts.get(channel_id, 0)
                
                # Check if we should repost
                time_elapsed = (current_time - last_post).total_seconds()
                should_post = False
                
                # Time-based repost (every 15 seconds by default)
                if time_elapsed >= sticky_data['interval']:
                    should_post = True
                
                # Message count-based repost (every 5 messages by default)
                if message_count >= sticky_data['threshold']:
                    should_post = True
                
                if should_post:
                    await self.post_sticky_message(channel_id)
                    
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"❌ Error in channel monitor: {e}")
    
    async def post_sticky_message(self, channel_id: int):
        """Post/repost the sticky message"""
        try:
            sticky_data = self.active_stickies.get(channel_id)
            if not sticky_data:
                return
            
            channel = self.bot.get_channel(channel_id)
            if not channel:
                return
            
            # Delete previous sticky message if exists
            if sticky_data.get('last_message_id'):
                try:
                    old_message = await channel.fetch_message(sticky_data['last_message_id'])
                    await old_message.delete()
                except:
                    pass
            
            # Create new sticky message
            if sticky_data['is_webhook'] and sticky_data['webhook_name']:
                # Use webhook for custom name/avatar
                webhooks = await channel.webhooks()
                webhook = None
                
                for wh in webhooks:
                    if wh.name == "StickyBot":
                        webhook = wh
                        break
                
                if not webhook:
                    webhook = await channel.create_webhook(name="StickyBot")
                
                if sticky_data['embed_data']:
                    embed = discord.Embed.from_dict(sticky_data['embed_data'])
                    message = await webhook.send(
                        content=sticky_data['content'],
                        embed=embed,
                        username=sticky_data['webhook_name'],
                        avatar_url=sticky_data['webhook_avatar'],
                        wait=True
                    )
                else:
                    message = await webhook.send(
                        content=sticky_data['content'],
                        username=sticky_data['webhook_name'],
                        avatar_url=sticky_data['webhook_avatar'],
                        wait=True
                    )
            else:
                # Regular bot message
                if sticky_data['embed_data']:
                    embed = discord.Embed.from_dict(sticky_data['embed_data'])
                    message = await channel.send(content=sticky_data['content'], embed=embed)
                else:
                    message = await channel.send(content=sticky_data['content'])
            
            # Update tracking
            sticky_data['last_message_id'] = message.id
            self.message_counts[channel_id] = 0
            self.last_sticky_times[channel_id] = datetime.now()
            
            # Update database
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE sticky_messages 
                SET last_message_id = %s
                WHERE channel_id = %s
            ''', (message.id, channel_id))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"❌ Error posting sticky message: {e}")
    
    async def on_message(self, message: discord.Message):
        """Handle new messages for sticky tracking"""
        if message.author.bot:
            return
            
        channel_id = message.channel.id
        
        # Check if channel has active sticky
        if channel_id in self.active_stickies:
            # Increment message count
            self.message_counts[channel_id] = self.message_counts.get(channel_id, 0) + 1
    
    async def get_channel_sticky_info(self, channel_id: int) -> Optional[dict]:
        """Get sticky message information for a channel"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT message_content, embed_data, is_active, created_at, 
                       post_interval, message_threshold, created_by
                FROM sticky_messages 
                WHERE channel_id = %s
            ''', (channel_id,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                content, embed_data, is_active, created_at, interval, threshold, created_by = result
                return {
                    'content': content,
                    'embed_data': json.loads(embed_data) if embed_data else None,
                    'is_active': is_active,
                    'created_at': created_at,
                    'interval': interval,
                    'threshold': threshold,
                    'created_by': created_by
                }
            
            return None
            
        except Exception as e:
            print(f"❌ Error getting sticky info: {e}")
            return None
    
    async def get_guild_stickies(self, guild_id: int) -> List[dict]:
        """Get all sticky messages for a guild"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT channel_id, message_content, is_active, created_at, 
                       post_interval, message_threshold
                FROM sticky_messages 
                WHERE guild_id = %s
                ORDER BY created_at DESC
            ''', (guild_id,))
            
            results = cursor.fetchall()
            conn.close()
            
            stickies = []
            for row in results:
                channel_id, content, is_active, created_at, interval, threshold = row
                stickies.append({
                    'channel_id': channel_id,
                    'content': content[:100] + "..." if len(content) > 100 else content,
                    'is_active': is_active,
                    'created_at': created_at,
                    'interval': interval,
                    'threshold': threshold
                })
            
            return stickies
            
        except Exception as e:
            print(f"❌ Error getting guild stickies: {e}")
            return []