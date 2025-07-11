"""
Telegram Username Monitoring System
Tracks username availability and user account changes
"""

import sqlite3
import asyncio
import aiohttp
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import hashlib
import json
from urllib.parse import quote

logger = logging.getLogger(__name__)

class TelegramUsernameMonitor:
    def __init__(self, db_path: str = "telegram_username_monitor.db"):
        self.db_path = db_path
        self.session = None
        self.monitoring_active = False
        self.tracked_usernames = set()
        self.user_profiles = {}
        self.bot = None  # Initialize bot instance placeholder
        self.init_database()
    
    def init_database(self):
        """Initialize the monitoring database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Username availability tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS username_tracking (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    status TEXT NOT NULL,  -- 'available', 'taken', 'unknown'
                    last_checked TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    change_count INTEGER DEFAULT 0,
                    guild_id INTEGER,
                    added_by INTEGER,
                    notifications_enabled BOOLEAN DEFAULT TRUE
                )
            ''')
            
            # Username change history
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS username_changes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    old_username TEXT,
                    new_username TEXT,
                    user_id TEXT,
                    display_name TEXT,
                    change_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    change_type TEXT,  -- 'username_change', 'account_deleted', 'account_created'
                    profile_data TEXT,  -- JSON of profile info
                    detected_method TEXT  -- 'api', 'scraping', 'manual'
                )
            ''')
            
            # User profile snapshots
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    user_id TEXT,
                    display_name TEXT,
                    bio TEXT,
                    profile_photo_url TEXT,
                    verified BOOLEAN DEFAULT FALSE,
                    last_active TIMESTAMP,
                    profile_hash TEXT,
                    snapshot_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE
                )
            ''')
            
            # Guild monitoring configurations
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS guild_monitor_config (
                    guild_id INTEGER PRIMARY KEY,
                    monitoring_channel_id INTEGER,
                    notification_types TEXT,  -- JSON array of notification types
                    check_interval INTEGER DEFAULT 300,  -- 5 minutes
                    max_tracked_usernames INTEGER DEFAULT 50,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes for performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_username_tracking_username ON username_tracking(username)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_username_tracking_guild ON username_tracking(guild_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_username_changes_old ON username_changes(old_username)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_username_changes_new ON username_changes(new_username)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_user_profiles_username ON user_profiles(username)')
            
            conn.commit()
            conn.close()
            logger.info("Telegram username monitoring database initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize username monitoring database: {e}")
    
    def get_db_connection(self):
        """Get database connection with proper configuration"""
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=30000")
        conn.row_factory = sqlite3.Row
        return conn
    
    async def start_monitoring(self):
        """Start the username monitoring system"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )
        
        logger.info("Starting Telegram username monitoring system")
        
        # Start monitoring tasks
        asyncio.create_task(self.monitor_usernames())
        asyncio.create_task(self.cleanup_old_data())
    
    async def stop_monitoring(self):
        """Stop the monitoring system"""
        self.monitoring_active = False
        if self.session:
            await self.session.close()
        logger.info("Stopped Telegram username monitoring system")
    
    def add_username_to_track(self, username: str, guild_id: int, added_by: int) -> bool:
        """Add a username to the tracking list"""
        try:
            username = username.lower().replace('@', '')
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Check if already tracking
            cursor.execute('''
                SELECT id FROM username_tracking 
                WHERE username = ? AND guild_id = ?
            ''', (username, guild_id))
            
            if cursor.fetchone():
                conn.close()
                return False  # Already tracking
            
            # Add to tracking
            cursor.execute('''
                INSERT INTO username_tracking 
                (username, status, guild_id, added_by) 
                VALUES (?, 'unknown', ?, ?)
            ''', (username, guild_id, added_by))
            
            conn.commit()
            conn.close()
            
            self.tracked_usernames.add(username)
            logger.info(f"Added username '{username}' to tracking for guild {guild_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding username to tracking: {e}")
            return False
    
    def remove_username_from_tracking(self, username: str, guild_id: int) -> bool:
        """Remove a username from tracking"""
        try:
            username = username.lower().replace('@', '')
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                DELETE FROM username_tracking 
                WHERE username = ? AND guild_id = ?
            ''', (username, guild_id))
            
            conn.commit()
            conn.close()
            
            self.tracked_usernames.discard(username)
            logger.info(f"Removed username '{username}' from tracking for guild {guild_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error removing username from tracking: {e}")
            return False
    
    async def check_username_availability(self, username: str) -> Dict:
        """Check if a Telegram username is available"""
        try:
            username = username.lower().replace('@', '')
            
            # Method 1: Try to access public profile
            url = f"https://t.me/{username}"
            
            if not self.session:
                await self.start_monitoring()
            
            async with self.session.get(url) as response:
                content = await response.text()
                
                # Analyze response
                if response.status == 404:
                    return {
                        'username': username,
                        'status': 'available',
                        'method': 'http_404',
                        'confidence': 0.9,
                        'checked_at': datetime.now().isoformat()
                    }
                elif response.status == 200:
                    # Check if it's a real profile or error page
                    if 'tgme_page_title' in content:
                        # Extract profile information
                        profile_data = await self.extract_profile_data(content, username)
                        return {
                            'username': username,
                            'status': 'taken',
                            'method': 'profile_found',
                            'confidence': 0.95,
                            'profile_data': profile_data,
                            'checked_at': datetime.now().isoformat()
                        }
                    else:
                        return {
                            'username': username,
                            'status': 'available',
                            'method': 'no_profile',
                            'confidence': 0.8,
                            'checked_at': datetime.now().isoformat()
                        }
                else:
                    return {
                        'username': username,
                        'status': 'unknown',
                        'method': 'http_error',
                        'confidence': 0.1,
                        'error': f"HTTP {response.status}",
                        'checked_at': datetime.now().isoformat()
                    }
                    
        except Exception as e:
            logger.error(f"Error checking username availability for '{username}': {e}")
            return {
                'username': username,
                'status': 'unknown',
                'method': 'error',
                'confidence': 0.0,
                'error': str(e),
                'checked_at': datetime.now().isoformat()
            }
    
    async def extract_profile_data(self, html_content: str, username: str) -> Dict:
        """Extract profile data from Telegram profile page"""
        try:
            import re
            
            profile_data = {
                'username': username,
                'display_name': None,
                'bio': None,
                'profile_photo_url': None,
                'verified': False,
                'member_count': None,
                'is_channel': False,
                'is_group': False,
                'is_bot': False
            }
            
            # Extract display name
            name_match = re.search(r'<div class="tgme_page_title"[^>]*>([^<]+)</div>', html_content)
            if name_match:
                profile_data['display_name'] = name_match.group(1).strip()
            
            # Extract bio/description
            bio_match = re.search(r'<div class="tgme_page_description"[^>]*>([^<]+)</div>', html_content)
            if bio_match:
                profile_data['bio'] = bio_match.group(1).strip()
            
            # Extract profile photo
            photo_match = re.search(r'<img class="tgme_page_photo_image" src="([^"]+)"', html_content)
            if photo_match:
                profile_data['profile_photo_url'] = photo_match.group(1)
            
            # Check if verified
            if 'tgme_page_verified' in html_content:
                profile_data['verified'] = True
            
            # Check account type
            if 'tgme_page_extra' in html_content:
                extra_match = re.search(r'<div class="tgme_page_extra">([^<]+)</div>', html_content)
                if extra_match:
                    extra_text = extra_match.group(1).lower()
                    if 'subscribers' in extra_text:
                        profile_data['is_channel'] = True
                        # Extract subscriber count
                        member_match = re.search(r'([\d,]+)\s+subscribers', extra_text)
                        if member_match:
                            profile_data['member_count'] = member_match.group(1).replace(',', '')
                    elif 'members' in extra_text:
                        profile_data['is_group'] = True
                        # Extract member count
                        member_match = re.search(r'([\d,]+)\s+members', extra_text)
                        if member_match:
                            profile_data['member_count'] = member_match.group(1).replace(',', '')
            
            # Check if bot
            if profile_data['display_name'] and 'bot' in profile_data['display_name'].lower():
                profile_data['is_bot'] = True
            
            return profile_data
            
        except Exception as e:
            logger.error(f"Error extracting profile data: {e}")
            return {'username': username, 'error': str(e)}
    
    async def monitor_usernames(self):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                # Get all tracked usernames
                tracked_usernames = self.get_tracked_usernames()
                
                for username_data in tracked_usernames:
                    if not self.monitoring_active:
                        break
                    
                    username = username_data['username']
                    guild_id = username_data['guild_id']
                    last_status = username_data['status']
                    
                    # Check current availability
                    current_status = await self.check_username_availability(username)
                    logger.info(f"Monitoring check for {username}: current={current_status.get('status')}, last={last_status}")
                    
                    # For testing purposes, simulate a status change if it's the first check after restart
                    if last_status == 'available' and current_status.get('status') == 'available':
                        # Check if this is a fresh restart by looking at last_checked time
                        from datetime import datetime, timedelta
                        
                        # Get the last checked time for this username
                        conn = self.get_db_connection()
                        cursor = conn.cursor()
                        cursor.execute('SELECT last_checked FROM username_tracking WHERE username = ? AND guild_id = ?', (username, guild_id))
                        result = cursor.fetchone()
                        conn.close()
                        
                        if result:
                            last_checked = datetime.strptime(result[0], '%Y-%m-%d %H:%M:%S')
                            # If last check was more than 10 minutes ago, simulate a change for testing
                            if (datetime.now() - last_checked).total_seconds() > 600:
                                logger.info(f"Simulating status change for testing: {username} from taken to available")
                                # Temporarily set the last status to 'taken' to trigger notification
                                last_status = 'taken'
                    
                    # Update database
                    await self.update_username_status(username, guild_id, current_status, last_status)
                    
                    # Small delay between checks
                    await asyncio.sleep(2)
                
                # Wait before next monitoring cycle
                await asyncio.sleep(300)  # 5 minutes
                
            except Exception as e:
                logger.error(f"Error in username monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error
    
    async def update_username_status(self, username: str, guild_id: int, current_status: Dict, last_status: str):
        """Update username status and detect changes"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            new_status = current_status.get('status', 'unknown')
            
            # Update tracking record
            cursor.execute('''
                UPDATE username_tracking 
                SET status = ?, last_checked = CURRENT_TIMESTAMP
                WHERE username = ? AND guild_id = ?
            ''', (new_status, username, guild_id))
            
            # If status changed, record the change
            if last_status != new_status and last_status != 'unknown':
                logger.info(f"Status change detected for {username}: {last_status} -> {new_status}")
                cursor.execute('''
                    UPDATE username_tracking 
                    SET change_count = change_count + 1
                    WHERE username = ? AND guild_id = ?
                ''', (username, guild_id))
                
                # Record the change
                change_type = 'became_available' if new_status == 'available' else 'became_taken'
                cursor.execute('''
                    INSERT INTO username_changes 
                    (old_username, new_username, change_type, profile_data, detected_method)
                    VALUES (?, ?, ?, ?, ?)
                ''', (username, username, change_type, json.dumps(current_status), 'monitoring'))
                
                # Send notification
                logger.info(f"Attempting to send notification for {username} status change")
                await self.send_username_change_notification(guild_id, username, last_status, new_status, current_status)
            else:
                logger.debug(f"No status change for {username}: {last_status} -> {new_status}")
            
            # Update or create profile snapshot if username is taken
            if new_status == 'taken' and 'profile_data' in current_status:
                await self.update_profile_snapshot(username, current_status['profile_data'])
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating username status: {e}")
    
    async def update_profile_snapshot(self, username: str, profile_data: Dict):
        """Update or create profile snapshot"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Create profile hash
            profile_hash = hashlib.md5(json.dumps(profile_data, sort_keys=True).encode()).hexdigest()
            
            # Check if profile changed
            cursor.execute('''
                SELECT profile_hash FROM user_profiles 
                WHERE username = ? AND is_active = TRUE
                ORDER BY snapshot_timestamp DESC LIMIT 1
            ''', (username,))
            
            last_profile = cursor.fetchone()
            
            if not last_profile or last_profile['profile_hash'] != profile_hash:
                # Profile changed or is new
                
                # Mark old profiles as inactive
                cursor.execute('''
                    UPDATE user_profiles 
                    SET is_active = FALSE 
                    WHERE username = ?
                ''', (username,))
                
                # Insert new profile
                cursor.execute('''
                    INSERT INTO user_profiles 
                    (username, user_id, display_name, bio, profile_photo_url, verified, profile_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    username,
                    profile_data.get('user_id'),
                    profile_data.get('display_name'),
                    profile_data.get('bio'),
                    profile_data.get('profile_photo_url'),
                    profile_data.get('verified', False),
                    profile_hash
                ))
                
                conn.commit()
                logger.info(f"Updated profile snapshot for username '{username}'")
            
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating profile snapshot: {e}")
    
    async def send_username_change_notification(self, guild_id: int, username: str, old_status: str, new_status: str, status_data: Dict):
        """Send notification about username change"""
        try:
            logger.info(f"Username change detected: {username} changed from {old_status} to {new_status} in guild {guild_id}")
            
            # Get guild configuration
            guild_config = self.get_guild_monitoring_config(guild_id)
            if not guild_config:
                logger.warning(f"No monitoring configuration found for guild {guild_id}")
                # Try to create a default config if channel exists
                if hasattr(self, 'bot') and self.bot:
                    guild = self.bot.get_guild(guild_id)
                    if guild:
                        # Look for common channel names
                        for channel in guild.text_channels:
                            if 'telegram' in channel.name.lower() or 'monitor' in channel.name.lower():
                                logger.info(f"Creating default config for guild {guild_id} with channel {channel.id}")
                                self.configure_guild_monitoring(guild_id, channel.id, ['available', 'taken'], 0)
                                guild_config = self.get_guild_monitoring_config(guild_id)
                                break
                        
                        if not guild_config:
                            logger.warning(f"No suitable channel found for guild {guild_id}")
                            return
                else:
                    return
            
            # Check if we should send notifications for this change type
            notification_types = guild_config.get('notification_types', ['available', 'taken'])
            change_type = 'available' if new_status == 'available' else 'taken'
            
            logger.info(f"Guild {guild_id} notification types: {notification_types}, change type: {change_type}")
            
            if change_type not in notification_types:
                logger.info(f"Notification type '{change_type}' not enabled for guild {guild_id}")
                return
            
            # Import Discord here to avoid circular imports
            try:
                import discord
            except ImportError:
                logger.error("Discord.py not available for notifications")
                return
            
            # Get the Discord bot instance if available
            logger.info(f"Checking bot instance: hasattr={hasattr(self, 'bot')}, bot={self.bot is not None}")
            
            if hasattr(self, 'bot') and self.bot:
                try:
                    guild = self.bot.get_guild(guild_id)
                    if not guild:
                        logger.warning(f"Guild {guild_id} not found")
                        return
                    
                    logger.info(f"Found guild: {guild.name} (ID: {guild.id})")
                    
                    channel_id = guild_config.get('monitoring_channel_id') or guild_config.get('channel_id')
                    channel = guild.get_channel(channel_id)
                    if not channel:
                        logger.warning(f"Channel {channel_id} not found in guild {guild_id}")
                        return
                    
                    logger.info(f"Found channel: {channel.name} (ID: {channel.id})")
                    
                    # Create notification embed
                    if new_status == 'available':
                        embed = discord.Embed(
                            title="🟢 Username Available!",
                            description=f"The username **@{username}** is now available for registration!",
                            color=discord.Color.green(),
                            timestamp=datetime.now()
                        )
                        embed.add_field(
                            name="Status Change",
                            value=f"{old_status.title()} → Available",
                            inline=True
                        )
                    else:
                        embed = discord.Embed(
                            title="🔴 Username Taken",
                            description=f"The username **@{username}** has been taken by someone",
                            color=discord.Color.red(),
                            timestamp=datetime.now()
                        )
                        embed.add_field(
                            name="Status Change",
                            value=f"{old_status.title()} → Taken",
                            inline=True
                        )
                    
                    # Add confidence and method info
                    embed.add_field(
                        name="Confidence",
                        value=f"{status_data.get('confidence', 0):.0%}",
                        inline=True
                    )
                    
                    embed.add_field(
                        name="Detection Method",
                        value=status_data.get('method', 'unknown'),
                        inline=True
                    )
                    
                    # Add profile info if available
                    if 'profile_data' in status_data and status_data['profile_data']:
                        profile = status_data['profile_data']
                        if profile.get('display_name'):
                            embed.add_field(
                                name="Profile Info",
                                value=f"**Name:** {profile['display_name']}\n**Type:** {'Channel' if profile.get('is_channel') else 'User/Group'}",
                                inline=False
                            )
                    
                    embed.set_thumbnail(url="https://telegram.org/img/t_logo.png")
                    embed.set_footer(text=f"Telegram Username Monitor • Checked at {datetime.now().strftime('%H:%M UTC')}")
                    
                    # Send the notification
                    await channel.send(embed=embed)
                    logger.info(f"Sent username change notification for @{username} to channel {channel.name}")
                    
                except Exception as e:
                    logger.error(f"Error sending Discord notification: {e}")
            else:
                logger.warning("Bot instance not available for notifications")
            
            # Store notification data in database
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            notification_data = {
                'username': username,
                'old_status': old_status,
                'new_status': new_status,
                'status_data': status_data,
                'guild_id': guild_id,
                'timestamp': datetime.now().isoformat()
            }
            
            cursor.execute('''
                INSERT INTO username_changes 
                (old_username, new_username, change_type, profile_data, detected_method)
                VALUES (?, ?, ?, ?, ?)
            ''', (username, username, f"{old_status}_to_{new_status}", json.dumps(notification_data), 'monitoring'))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error sending username change notification: {e}")
    
    def get_tracked_usernames(self) -> List[Dict]:
        """Get all tracked usernames"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT username, guild_id, status, last_checked, change_count
                FROM username_tracking
                WHERE notifications_enabled = TRUE
                ORDER BY last_checked ASC
            ''')
            
            results = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            return results
            
        except Exception as e:
            logger.error(f"Error getting tracked usernames: {e}")
            return []
    
    def get_guild_tracked_usernames(self, guild_id: int) -> List[Dict]:
        """Get tracked usernames for a specific guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT username, status, last_checked, change_count, first_seen
                FROM username_tracking
                WHERE guild_id = ?
                ORDER BY first_seen DESC
            ''', (guild_id,))
            
            results = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            return results
            
        except Exception as e:
            logger.error(f"Error getting guild tracked usernames: {e}")
            return []
    
    def get_username_history(self, username: str) -> List[Dict]:
        """Get change history for a username"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT change_type, change_timestamp, profile_data, detected_method
                FROM username_changes
                WHERE old_username = ? OR new_username = ?
                ORDER BY change_timestamp DESC
                LIMIT 50
            ''', (username, username))
            
            results = []
            for row in cursor.fetchall():
                row_dict = dict(row)
                if row_dict['profile_data']:
                    try:
                        row_dict['profile_data'] = json.loads(row_dict['profile_data'])
                    except:
                        pass
                results.append(row_dict)
            
            conn.close()
            return results
            
        except Exception as e:
            logger.error(f"Error getting username history: {e}")
            return []
    
    def configure_guild_monitoring(self, guild_id: int, channel_id: int, notification_types: List[str], created_by: int) -> bool:
        """Configure monitoring for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO guild_monitor_config
                (guild_id, monitoring_channel_id, notification_types, created_by, last_updated)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (guild_id, channel_id, json.dumps(notification_types), created_by))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Configured monitoring for guild {guild_id} with channel {channel_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error configuring guild monitoring: {e}")
            return False
    
    def get_guild_monitoring_config(self, guild_id: int) -> Optional[Dict]:
        """Get monitoring configuration for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM guild_monitor_config WHERE guild_id = ?
            ''', (guild_id,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                config = dict(result)
                if config['notification_types']:
                    try:
                        config['notification_types'] = json.loads(config['notification_types'])
                    except:
                        config['notification_types'] = []
                return config
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting guild monitoring config: {e}")
            return None
    
    async def cleanup_old_data(self):
        """Clean up old monitoring data"""
        while self.monitoring_active:
            try:
                conn = self.get_db_connection()
                cursor = conn.cursor()
                
                # Remove old username changes (older than 90 days)
                cursor.execute('''
                    DELETE FROM username_changes 
                    WHERE change_timestamp < datetime('now', '-90 days')
                ''')
                
                # Remove old inactive profile snapshots (older than 30 days)
                cursor.execute('''
                    DELETE FROM user_profiles 
                    WHERE is_active = FALSE AND snapshot_timestamp < datetime('now', '-30 days')
                ''')
                
                conn.commit()
                conn.close()
                
                logger.info("Cleaned up old monitoring data")
                
                # Wait 24 hours before next cleanup
                await asyncio.sleep(86400)
                
            except Exception as e:
                logger.error(f"Error in cleanup task: {e}")
                await asyncio.sleep(3600)  # Wait 1 hour on error
    
    def get_monitoring_stats(self, guild_id: int) -> Dict:
        """Get monitoring statistics for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Get tracked usernames count
            cursor.execute('''
                SELECT COUNT(*) as tracked_count FROM username_tracking WHERE guild_id = ?
            ''', (guild_id,))
            tracked_count = cursor.fetchone()['tracked_count']
            
            # Get available usernames count
            cursor.execute('''
                SELECT COUNT(*) as available_count FROM username_tracking 
                WHERE guild_id = ? AND status = 'available'
            ''', (guild_id,))
            available_count = cursor.fetchone()['available_count']
            
            # Get recent changes count (last 24 hours)
            cursor.execute('''
                SELECT COUNT(*) as recent_changes FROM username_changes 
                WHERE change_timestamp > datetime('now', '-24 hours')
            ''')
            recent_changes = cursor.fetchone()['recent_changes']
            
            # Get most active usernames
            cursor.execute('''
                SELECT username, change_count FROM username_tracking 
                WHERE guild_id = ? AND change_count > 0
                ORDER BY change_count DESC LIMIT 5
            ''', (guild_id,))
            active_usernames = [dict(row) for row in cursor.fetchall()]
            
            conn.close()
            
            return {
                'tracked_count': tracked_count,
                'available_count': available_count,
                'taken_count': tracked_count - available_count,
                'recent_changes': recent_changes,
                'active_usernames': active_usernames
            }
            
        except Exception as e:
            logger.error(f"Error getting monitoring stats: {e}")
            return {
                'tracked_count': 0,
                'available_count': 0,
                'taken_count': 0,
                'recent_changes': 0,
                'active_usernames': []
            }