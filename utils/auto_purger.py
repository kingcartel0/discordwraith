"""
AutoPurger functionality - Advanced message deletion system
Automatically deletes messages with advanced filtering and multiple purging modes
"""

import asyncio
import discord
import psycopg2
import os
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union
import json
from enum import Enum

class PurgeMode(Enum):
    SEQUENTIAL = "sequential"
    SEQUENTIAL_RESET = "sequential_reset"
    INTERVAL = "interval"
    INTERVAL_TTL = "interval_ttl"

class FilterType(Enum):
    CONTENT = "content"
    ATTACHMENTS = "attachments"
    EMBEDS = "embeds"
    MENTIONS = "mentions"
    LINKS = "links"
    EMOJIS = "emojis"
    USERS = "users"
    ROLES = "roles"
    BOTS = "bots"
    PINNED = "pinned"
    THREADS = "threads"
    REGEX = "regex"

class AutoPurger:
    def __init__(self, bot):
        self.bot = bot
        self.active_purgers: Dict[int, dict] = {}  # channel_id -> purger_config
        self.purge_tasks: Dict[int, asyncio.Task] = {}  # channel_id -> task
        self.message_queues: Dict[int, List] = {}  # channel_id -> message_queue
        self.init_database()
        
    def init_database(self):
        """Initialize auto purger database"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            # Create purger configurations table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS purger_configs (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    purge_mode VARCHAR(20) NOT NULL,
                    delete_after_seconds INTEGER NOT NULL,
                    minimum_ttl INTEGER DEFAULT 0,
                    reset_window_seconds INTEGER DEFAULT 0,
                    interval_cron TEXT,
                    filters TEXT NOT NULL,
                    filter_logic VARCHAR(10) DEFAULT 'ANY',
                    is_active BOOLEAN DEFAULT TRUE,
                    created_by BIGINT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(channel_id)
                )
            ''')
            
            # Create purge history table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS purge_history (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    message_id BIGINT NOT NULL,
                    author_id BIGINT NOT NULL,
                    content TEXT,
                    purged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    purge_reason TEXT
                )
            ''')
            
            # Create manual purge logs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS manual_purge_logs (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    purged_by BIGINT NOT NULL,
                    messages_deleted INTEGER NOT NULL,
                    purge_criteria TEXT,
                    purged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            conn.close()
            print("✅ Auto purger database initialized successfully")
            
        except Exception as e:
            print(f"❌ Error initializing auto purger database: {e}")
    
    async def load_active_purgers(self):
        """Load active purger configurations from database"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT channel_id, guild_id, purge_mode, delete_after_seconds, 
                       minimum_ttl, reset_window_seconds, interval_cron, 
                       filters, filter_logic
                FROM purger_configs 
                WHERE is_active = TRUE
            ''')
            
            results = cursor.fetchall()
            conn.close()
            
            for row in results:
                channel_id, guild_id, mode, delete_after, min_ttl, reset_window, cron, filters, logic = row
                
                self.active_purgers[channel_id] = {
                    'guild_id': guild_id,
                    'purge_mode': PurgeMode(mode),
                    'delete_after_seconds': delete_after,
                    'minimum_ttl': min_ttl,
                    'reset_window_seconds': reset_window,
                    'interval_cron': cron,
                    'filters': json.loads(filters),
                    'filter_logic': logic
                }
                
                # Initialize message queue
                self.message_queues[channel_id] = []
                
                # Start purging task
                self.purge_tasks[channel_id] = asyncio.create_task(
                    self.run_purger(channel_id)
                )
                
            print(f"✅ Loaded {len(results)} active purger configurations")
            
        except Exception as e:
            print(f"❌ Error loading active purgers: {e}")
    
    async def setup_purger(self, channel_id: int, guild_id: int, 
                          purge_mode: PurgeMode, delete_after_seconds: int,
                          filters: dict, user_id: int, 
                          minimum_ttl: int = 0, reset_window_seconds: int = 0,
                          interval_cron: str = None, filter_logic: str = "ANY") -> bool:
        """Setup auto purger for a channel"""
        try:
            # Stop existing purger if any
            await self.stop_purger(channel_id)
            
            # Save to database
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO purger_configs 
                (guild_id, channel_id, purge_mode, delete_after_seconds, 
                 minimum_ttl, reset_window_seconds, interval_cron, 
                 filters, filter_logic, created_by, is_active)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (channel_id) DO UPDATE SET
                    purge_mode = EXCLUDED.purge_mode,
                    delete_after_seconds = EXCLUDED.delete_after_seconds,
                    minimum_ttl = EXCLUDED.minimum_ttl,
                    reset_window_seconds = EXCLUDED.reset_window_seconds,
                    interval_cron = EXCLUDED.interval_cron,
                    filters = EXCLUDED.filters,
                    filter_logic = EXCLUDED.filter_logic,
                    created_by = EXCLUDED.created_by,
                    is_active = TRUE,
                    created_at = CURRENT_TIMESTAMP
            ''', (guild_id, channel_id, purge_mode.value, delete_after_seconds,
                  minimum_ttl, reset_window_seconds, interval_cron,
                  json.dumps(filters), filter_logic, user_id, True))
            
            conn.commit()
            conn.close()
            
            # Add to active purgers
            self.active_purgers[channel_id] = {
                'guild_id': guild_id,
                'purge_mode': purge_mode,
                'delete_after_seconds': delete_after_seconds,
                'minimum_ttl': minimum_ttl,
                'reset_window_seconds': reset_window_seconds,
                'interval_cron': interval_cron,
                'filters': filters,
                'filter_logic': filter_logic
            }
            
            # Initialize message queue
            self.message_queues[channel_id] = []
            
            # Start purging task
            self.purge_tasks[channel_id] = asyncio.create_task(
                self.run_purger(channel_id)
            )
            
            return True
            
        except Exception as e:
            print(f"❌ Error setting up purger: {e}")
            return False
    
    async def stop_purger(self, channel_id: int) -> bool:
        """Stop auto purger for a channel"""
        try:
            # Cancel purging task
            if channel_id in self.purge_tasks:
                self.purge_tasks[channel_id].cancel()
                del self.purge_tasks[channel_id]
            
            # Remove from active purgers
            if channel_id in self.active_purgers:
                del self.active_purgers[channel_id]
            
            # Clear message queue
            if channel_id in self.message_queues:
                del self.message_queues[channel_id]
            
            # Update database
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE purger_configs 
                SET is_active = FALSE 
                WHERE channel_id = %s
            ''', (channel_id,))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            print(f"❌ Error stopping purger: {e}")
            return False
    
    async def run_purger(self, channel_id: int):
        """Main purging loop for a channel"""
        try:
            while channel_id in self.active_purgers:
                config = self.active_purgers[channel_id]
                mode = config['purge_mode']
                
                if mode == PurgeMode.SEQUENTIAL:
                    await self.run_sequential_purger(channel_id)
                elif mode == PurgeMode.SEQUENTIAL_RESET:
                    await self.run_sequential_reset_purger(channel_id)
                elif mode == PurgeMode.INTERVAL:
                    await self.run_interval_purger(channel_id)
                elif mode == PurgeMode.INTERVAL_TTL:
                    await self.run_interval_ttl_purger(channel_id)
                
                await asyncio.sleep(1)  # Check every second
                
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"❌ Error in purger loop: {e}")
    
    async def run_sequential_purger(self, channel_id: int):
        """Sequential mode: Each message has its own timer"""
        config = self.active_purgers[channel_id]
        message_queue = self.message_queues[channel_id]
        
        current_time = datetime.now()
        messages_to_delete = []
        
        for msg_data in message_queue[:]:
            if (current_time - msg_data['timestamp']).total_seconds() >= config['delete_after_seconds']:
                messages_to_delete.append(msg_data)
        
        for msg_data in messages_to_delete:
            await self.delete_message_safe(msg_data)
            message_queue.remove(msg_data)
    
    async def run_sequential_reset_purger(self, channel_id: int):
        """Sequential with reset: Pauses deletion when new messages arrive"""
        config = self.active_purgers[channel_id]
        message_queue = self.message_queues[channel_id]
        
        # Check if we should pause due to recent activity
        if hasattr(self, 'last_activity') and channel_id in self.last_activity:
            last_activity = self.last_activity[channel_id]
            if (datetime.now() - last_activity).total_seconds() < config['reset_window_seconds']:
                return  # Skip deletion this cycle
        
        # Run normal sequential logic
        await self.run_sequential_purger(channel_id)
    
    async def run_interval_purger(self, channel_id: int):
        """Interval mode: Delete messages at specific intervals"""
        config = self.active_purgers[channel_id]
        
        # Simple interval check (would need proper cron implementation)
        if hasattr(self, 'last_interval_purge'):
            last_purge = self.last_interval_purge.get(channel_id, datetime.now())
            if (datetime.now() - last_purge).total_seconds() < config['delete_after_seconds']:
                return
        
        # Delete all queued messages
        message_queue = self.message_queues[channel_id]
        for msg_data in message_queue[:]:
            await self.delete_message_safe(msg_data)
            message_queue.remove(msg_data)
        
        # Update last purge time
        if not hasattr(self, 'last_interval_purge'):
            self.last_interval_purge = {}
        self.last_interval_purge[channel_id] = datetime.now()
    
    async def run_interval_ttl_purger(self, channel_id: int):
        """Interval with TTL: Messages must exist for minimum time before deletion"""
        config = self.active_purgers[channel_id]
        
        # Check interval
        if hasattr(self, 'last_interval_purge'):
            last_purge = self.last_interval_purge.get(channel_id, datetime.now())
            if (datetime.now() - last_purge).total_seconds() < config['delete_after_seconds']:
                return
        
        # Delete messages that meet TTL requirement
        message_queue = self.message_queues[channel_id]
        current_time = datetime.now()
        
        for msg_data in message_queue[:]:
            if (current_time - msg_data['timestamp']).total_seconds() >= config['minimum_ttl']:
                await self.delete_message_safe(msg_data)
                message_queue.remove(msg_data)
        
        # Update last purge time
        if not hasattr(self, 'last_interval_purge'):
            self.last_interval_purge = {}
        self.last_interval_purge[channel_id] = datetime.now()
    
    def message_matches_filters(self, message: discord.Message, filters: dict, filter_logic: str) -> bool:
        """Check if message matches the configured filters"""
        matches = []
        
        for filter_type, filter_data in filters.items():
            if not filter_data.get('enabled', False):
                continue
                
            match = False
            
            if filter_type == 'content':
                keywords = filter_data.get('keywords', [])
                if keywords:
                    match = any(keyword.lower() in message.content.lower() for keyword in keywords)
            
            elif filter_type == 'attachments':
                match = len(message.attachments) > 0
            
            elif filter_type == 'embeds':
                match = len(message.embeds) > 0
            
            elif filter_type == 'mentions':
                match = len(message.mentions) > 0 or len(message.role_mentions) > 0
            
            elif filter_type == 'links':
                url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
                match = re.search(url_pattern, message.content) is not None
            
            elif filter_type == 'emojis':
                emoji_pattern = r'<:[a-zA-Z0-9_]+:[0-9]+>'
                match = re.search(emoji_pattern, message.content) is not None
            
            elif filter_type == 'users':
                user_ids = filter_data.get('user_ids', [])
                if user_ids:
                    match = message.author.id in user_ids
            
            elif filter_type == 'roles':
                role_ids = filter_data.get('role_ids', [])
                if role_ids and hasattr(message.author, 'roles'):
                    user_role_ids = [role.id for role in message.author.roles]
                    match = any(role_id in user_role_ids for role_id in role_ids)
            
            elif filter_type == 'bots':
                match = message.author.bot
            
            elif filter_type == 'pinned':
                match = message.pinned
            
            elif filter_type == 'threads':
                match = message.thread is not None
            
            elif filter_type == 'regex':
                pattern = filter_data.get('pattern', '')
                if pattern:
                    try:
                        match = re.search(pattern, message.content) is not None
                    except:
                        match = False
            
            matches.append(match)
        
        # Apply filter logic
        if filter_logic == 'ALL':
            return all(matches) if matches else False
        else:  # ANY
            return any(matches) if matches else False
    
    async def on_message(self, message: discord.Message):
        """Handle new messages for auto purging"""
        if message.author.bot and message.author.id == self.bot.user.id:
            return  # Don't track our own messages
            
        channel_id = message.channel.id
        
        # Check if channel has active purger
        if channel_id in self.active_purgers:
            config = self.active_purgers[channel_id]
            
            # Check if message matches filters
            if self.message_matches_filters(message, config['filters'], config['filter_logic']):
                # Add to message queue
                self.message_queues[channel_id].append({
                    'message': message,
                    'timestamp': datetime.now(),
                    'message_id': message.id,
                    'author_id': message.author.id,
                    'content': message.content
                })
                
                # Update last activity for reset mode
                if not hasattr(self, 'last_activity'):
                    self.last_activity = {}
                self.last_activity[channel_id] = datetime.now()
    
    async def delete_message_safe(self, msg_data: dict):
        """Safely delete a message with error handling"""
        try:
            message = msg_data['message']
            
            # Try to delete the message
            await message.delete()
            
            # Log to database
            await self.log_purge_action(
                message.guild.id,
                message.channel.id,
                msg_data['message_id'],
                msg_data['author_id'],
                msg_data['content'],
                "Auto purge"
            )
            
        except discord.NotFound:
            # Message already deleted
            pass
        except discord.Forbidden:
            # No permission to delete
            pass
        except Exception as e:
            print(f"❌ Error deleting message: {e}")
    
    async def manual_purge(self, channel: discord.TextChannel, amount: int, 
                          filters: dict = None, user_id: int = None) -> int:
        """Manually purge messages with optional filters"""
        try:
            deleted_count = 0
            
            # Get messages to delete
            messages_to_delete = []
            
            async for message in channel.history(limit=amount):
                if filters and not self.message_matches_filters(message, filters, "ANY"):
                    continue
                    
                messages_to_delete.append(message)
                
                if len(messages_to_delete) >= amount:
                    break
            
            # Delete messages in batches
            for i in range(0, len(messages_to_delete), 100):
                batch = messages_to_delete[i:i+100]
                
                # Use bulk delete for messages newer than 14 days
                recent_messages = [msg for msg in batch if (datetime.now() - msg.created_at).days < 14]
                old_messages = [msg for msg in batch if (datetime.now() - msg.created_at).days >= 14]
                
                if recent_messages:
                    await channel.delete_messages(recent_messages)
                    deleted_count += len(recent_messages)
                
                # Delete old messages individually
                for msg in old_messages:
                    try:
                        await msg.delete()
                        deleted_count += 1
                    except:
                        pass
            
            # Log manual purge
            await self.log_manual_purge(
                channel.guild.id,
                channel.id,
                user_id or 0,
                deleted_count,
                f"Manual purge of {amount} messages with filters"
            )
            
            return deleted_count
            
        except Exception as e:
            print(f"❌ Error in manual purge: {e}")
            return 0
    
    async def log_purge_action(self, guild_id: int, channel_id: int, 
                             message_id: int, author_id: int, 
                             content: str, reason: str):
        """Log purge action to database"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO purge_history 
                (guild_id, channel_id, message_id, author_id, content, purge_reason)
                VALUES (%s, %s, %s, %s, %s, %s)
            ''', (guild_id, channel_id, message_id, author_id, content[:1000], reason))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"❌ Error logging purge action: {e}")
    
    async def log_manual_purge(self, guild_id: int, channel_id: int, 
                             purged_by: int, messages_deleted: int, 
                             criteria: str):
        """Log manual purge to database"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO manual_purge_logs 
                (guild_id, channel_id, purged_by, messages_deleted, purge_criteria)
                VALUES (%s, %s, %s, %s, %s)
            ''', (guild_id, channel_id, purged_by, messages_deleted, criteria))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"❌ Error logging manual purge: {e}")
    
    async def get_purger_stats(self, channel_id: int) -> dict:
        """Get purger statistics for a channel"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            # Get purge history stats
            cursor.execute('''
                SELECT COUNT(*), MAX(purged_at), MIN(purged_at)
                FROM purge_history 
                WHERE channel_id = %s
            ''', (channel_id,))
            
            history_stats = cursor.fetchone()
            
            # Get manual purge stats
            cursor.execute('''
                SELECT COUNT(*), SUM(messages_deleted), MAX(purged_at)
                FROM manual_purge_logs 
                WHERE channel_id = %s
            ''', (channel_id,))
            
            manual_stats = cursor.fetchone()
            
            conn.close()
            
            return {
                'auto_purged_messages': history_stats[0] if history_stats[0] else 0,
                'last_auto_purge': history_stats[1],
                'first_auto_purge': history_stats[2],
                'manual_purge_sessions': manual_stats[0] if manual_stats[0] else 0,
                'manual_purged_messages': manual_stats[1] if manual_stats[1] else 0,
                'last_manual_purge': manual_stats[2]
            }
            
        except Exception as e:
            print(f"❌ Error getting purger stats: {e}")
            return {}
    
    async def get_guild_purgers(self, guild_id: int) -> List[dict]:
        """Get all purger configurations for a guild"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT channel_id, purge_mode, delete_after_seconds, 
                       is_active, created_at, filters
                FROM purger_configs 
                WHERE guild_id = %s
                ORDER BY created_at DESC
            ''', (guild_id,))
            
            results = cursor.fetchall()
            conn.close()
            
            purgers = []
            for row in results:
                channel_id, mode, delete_after, is_active, created_at, filters = row
                purgers.append({
                    'channel_id': channel_id,
                    'purge_mode': mode,
                    'delete_after_seconds': delete_after,
                    'is_active': is_active,
                    'created_at': created_at,
                    'filter_count': len(json.loads(filters))
                })
            
            return purgers
            
        except Exception as e:
            print(f"❌ Error getting guild purgers: {e}")
            return []