"""
Enhanced Star Citizen Status Monitor with outage images and improved persistence
"""
import asyncio
import aiohttp
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)

class StarCitizenStatusMonitor:
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.status_url = "https://status.robertsspaceindustries.com"
        self.api_url = "https://status.robertsspaceindustries.com/api/v2/status.json"
        self.fallback_api_url = "https://api.starcitizen-api.com/live"
        self.last_status = {}
        self.monitoring_task = None
        self.database_url = os.getenv('DATABASE_URL')
        
    async def start_monitoring(self):
        """Start the status monitoring with proper error handling"""
        try:
            if not self.session:
                timeout = aiohttp.ClientTimeout(total=30)
                self.session = aiohttp.ClientSession(timeout=timeout)
            
            # Start monitoring task
            if not self.monitoring_task or self.monitoring_task.done():
                self.monitoring_task = asyncio.create_task(self._monitor_loop())
                logger.info("Star Citizen status monitoring started")
                
        except Exception as e:
            logger.error(f"Failed to start monitoring: {e}")
    
    async def stop_monitoring(self):
        """Stop monitoring and cleanup"""
        try:
            if self.monitoring_task:
                self.monitoring_task.cancel()
                try:
                    await self.monitoring_task
                except asyncio.CancelledError:
                    pass
            
            if self.session:
                await self.session.close()
                self.session = None
                
            logger.info("Status monitoring stopped")
        except Exception as e:
            logger.error(f"Error stopping monitoring: {e}")
    
    async def _monitor_loop(self):
        """Main monitoring loop with enhanced error handling"""
        logger.info("Starting Star Citizen status monitoring (every 1 minute)")
        
        while True:
            try:
                # Fetch current status
                status_data = await self.fetch_status_data()
                
                if status_data:
                    # Check for changes and send updates
                    await self.check_status_changes(status_data)
                    
                    # Send regular status summary (every 30 minutes)
                    current_time = datetime.now()
                    if current_time.minute % 30 == 0:
                        await self.send_scheduled_updates(status_data)
                
                # Wait 1 minute before next check
                await asyncio.sleep(60)
                
            except asyncio.CancelledError:
                logger.info("Status monitoring cancelled")
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)  # Continue monitoring despite errors
    
    async def fetch_status_data(self) -> Optional[Dict]:
        """Fetch status data with multiple fallbacks and enhanced error handling"""
        try:
            if not self.session:
                timeout = aiohttp.ClientTimeout(total=30)
                self.session = aiohttp.ClientSession(timeout=timeout)
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'en-US,en;q=0.9',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache'
            }
            
            # Try primary RSI API first
            try:
                timeout = aiohttp.ClientTimeout(total=15)
                async with self.session.get(self.api_url, headers=headers, timeout=timeout) as response:
                    if response.status == 200:
                        data = await response.json()
                        if self._validate_status_data(data):
                            return data
                    else:
                        logger.warning(f"RSI API returned {response.status}")
            except Exception as e:
                logger.warning(f"RSI API failed: {e}")
            
            # Try fallback API
            logger.warning("RSI API returned 403 - trying StarCitizen API fallback")
            try:
                timeout = aiohttp.ClientTimeout(total=15)
                async with self.session.get(self.fallback_api_url, headers=headers, timeout=timeout) as response:
                    if response.status == 200:
                        data = await response.json()
                        if self._validate_status_data(data):
                            logger.info(f"Successfully fetched from StarCitizen API endpoint: {self.fallback_api_url}")
                            logger.info("Successfully fetched status from StarCitizen API after 403")
                            return data
            except Exception as e:
                logger.error(f"Fallback API failed: {e}")
            
            logger.error("All status APIs failed")
            return None
            
        except Exception as e:
            logger.error(f"Critical error fetching status data: {e}")
            return None
    
    def _validate_status_data(self, data: Dict) -> bool:
        """Validate status data structure"""
        try:
            if not isinstance(data, dict):
                return False
            
            # Check for required fields
            required_fields = ['page', 'components']
            for field in required_fields:
                if field not in data:
                    return False
            
            components = data.get('components', [])
            if not isinstance(components, list):
                return False
            
            # Validate at least some components exist
            if len(components) == 0:
                logger.warning("No components found in status data")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating status data: {e}")
            return False
    
    async def get_updates_channels(self) -> List[Dict]:
        """Get all configured updates channels with enhanced error handling"""
        try:
            if not self.database_url:
                logger.error("DATABASE_URL not configured")
                return []
            
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT guild_id, updates_channel_id 
                FROM guild_config 
                WHERE updates_channel_id IS NOT NULL
            """)
            
            results = cursor.fetchall()
            cursor.close()
            conn.close()
            
            valid_channels = []
            for row in results:
                try:
                    guild_id = int(row['guild_id'])
                    channel_id = int(row['updates_channel_id'])
                    
                    guild = self.bot.get_guild(guild_id)
                    if not guild:
                        logger.warning(f"Guild {guild_id} not found, skipping updates channel")
                        continue
                    
                    channel = guild.get_channel(channel_id)
                    if not channel:
                        logger.warning(f"Updates channel {channel_id} not found in guild {guild.name}")
                        continue
                    
                    # Check bot permissions
                    if not channel.permissions_for(guild.me).send_messages:
                        logger.warning(f"No send permission in updates channel {channel.name} in {guild.name}")
                        continue
                    
                    valid_channels.append({
                        'guild': guild,
                        'channel': channel,
                        'guild_id': guild_id,
                        'channel_id': channel_id
                    })
                    
                except Exception as e:
                    logger.error(f"Error processing updates channel config: {e}")
                    continue
            
            logger.info(f"Found {len(valid_channels)} valid updates channels")
            return valid_channels
            
        except Exception as e:
            logger.error(f"Error getting updates channels: {e}")
            return []
    
    def parse_component_status(self, components: List[Dict]) -> Dict[str, Dict]:
        """Parse component status with enhanced error handling"""
        try:
            component_status = {}
            
            for component in components:
                if not isinstance(component, dict):
                    continue
                
                comp_id = component.get('id', 'unknown')
                name = component.get('name', 'Unknown Service')
                status = component.get('status', 'unknown')
                
                # Clean up service names
                clean_name = name.replace('Star Citizen - ', '').replace('Roberts Space Industries - ', '')
                
                component_status[comp_id] = {
                    'name': clean_name,
                    'status': status,
                    'original_name': name
                }
            
            return component_status
            
        except Exception as e:
            logger.error(f"Error parsing component status: {e}")
            return {}
    
    async def create_enhanced_status_embed(self, status_data: Dict) -> Optional['discord.Embed']:
        """Create enhanced status embed with outage image and comprehensive incident info"""
        try:
            import discord
            
            if not status_data:
                return None
            
            components = status_data.get('components', [])
            component_status = self.parse_component_status(components)
            
            # Categorize services by status
            operational_services = []
            degraded_services = []
            down_services = []
            maintenance_services = []
            
            for key, data in component_status.items():
                service_name = data['name']
                status = data.get('status', 'unknown')
                
                if status == 'operational':
                    operational_services.append(service_name)
                elif status == 'degraded_performance':
                    degraded_services.append(service_name)
                elif status in ['major_outage', 'partial_outage']:
                    down_services.append(service_name)
                elif status == 'under_maintenance':
                    maintenance_services.append(service_name)
            
            # Determine overall health and appearance
            if down_services:
                color = 0xFF3B30  # Red
                status_indicator = "🔴"
                main_title = "SERVICE OUTAGE"
                description = f"**{len(down_services)}** service{'s' if len(down_services) != 1 else ''} experiencing issues"
            elif degraded_services:
                color = 0xFF9500  # Orange
                status_indicator = "🟡"
                main_title = "DEGRADED PERFORMANCE"
                description = f"**{len(degraded_services)}** service{'s' if len(degraded_services) != 1 else ''} running slowly"
            elif maintenance_services:
                color = 0x007AFF  # Blue
                status_indicator = "🔧"
                main_title = "MAINTENANCE MODE"
                description = f"**{len(maintenance_services)}** service{'s' if len(maintenance_services) != 1 else ''} under maintenance"
            else:
                color = 0x34C759  # Green
                status_indicator = "🟢"
                main_title = "ALL SYSTEMS OPERATIONAL"
                total_services = len(operational_services)
                description = f"All {total_services} services operational"
            
            # Create enhanced embed with Star Citizen branding
            embed = discord.Embed(
                title=f"{status_indicator} Star Citizen Status",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add Star Citizen logo as thumbnail
            embed.set_thumbnail(url="https://robertsspaceindustries.com/rsi/static/images/SC_logo_clear_bg.png")
            
            # Add outage image for service issues
            if down_services or degraded_services:
                embed.set_image(url="https://i.ibb.co/4nBr27ML/BCIch-L0-jpg.webp")
            
            # Compact main status display
            embed.add_field(
                name="🌐 System Status",
                value=f"**{main_title}**\n{description}",
                inline=False
            )
            
            # Compact service breakdown - only show if there are issues
            if down_services or degraded_services or maintenance_services:
                status_lines = []
                
                if down_services:
                    status_lines.append(f"🔴 **Offline:** {', '.join(down_services)}")
                
                if degraded_services:
                    status_lines.append(f"🟡 **Degraded:** {', '.join(degraded_services)}")
                
                if maintenance_services:
                    status_lines.append(f"🔧 **Maintenance:** {', '.join(maintenance_services)}")
                
                if operational_services:
                    status_lines.append(f"🟢 **Online:** {len(operational_services)} services")
                
                embed.add_field(
                    name="📊 Service Details",
                    value="\n".join(status_lines),
                    inline=False
                )
            
            # Latest incidents and announcements
            incidents = status_data.get('incidents', [])
            
            # Show both active and recent resolved incidents (last 24 hours)
            now = datetime.now(timezone.utc)
            recent_cutoff = now - timedelta(hours=24)
            
            # Get latest incidents (active + recent resolved)
            latest_incidents = []
            for incident in incidents[:3]:  # Show up to 3 latest
                created_at = incident.get('created_at')
                resolved_at = incident.get('resolved_at')
                status = incident.get('status', 'investigating')
                
                # Include if active OR resolved within last 24 hours
                is_active = status not in ['resolved', 'postmortem']
                is_recent_resolved = False
                
                if resolved_at:
                    try:
                        resolved_time = self.parse_timestamp(resolved_at)
                        if resolved_time and resolved_time >= recent_cutoff:
                            is_recent_resolved = True
                    except:
                        pass
                
                if is_active or is_recent_resolved:
                    latest_incidents.append(incident)
            
            if latest_incidents:
                incident_list = []
                for incident in latest_incidents:
                    name = incident.get('name', 'Unknown Incident')
                    status = incident.get('status', 'investigating')
                    impact = incident.get('impact', 'minor')
                    created_at = incident.get('created_at')
                    resolved_at = incident.get('resolved_at')
                    
                    # Get latest update for more context
                    incident_updates = incident.get('incident_updates', [])
                    latest_update = incident_updates[0] if incident_updates else {}
                    update_body = latest_update.get('body', '')
                    
                    # Impact emoji and formatting
                    impact_indicators = {
                        'critical': '🔴',
                        'major': '🟠', 
                        'minor': '🟡',
                        'none': '🔵'
                    }
                    impact_emoji = impact_indicators.get(impact.lower(), '⚪')
                    
                    # Status with resolution indicator
                    if status == 'resolved':
                        status_display = f"✅ **RESOLVED**"
                    elif status == 'monitoring':
                        status_display = f"👀 **MONITORING**"
                    elif status == 'identified':
                        status_display = f"🔍 **IDENTIFIED**"
                    elif status == 'investigating':
                        status_display = f"🔎 **INVESTIGATING**"
                    else:
                        status_display = f"📋 **{status.replace('_', ' ').upper()}**"
                    
                    # Time information
                    time_info = ""
                    if created_at:
                        try:
                            timestamp = self.parse_timestamp(created_at)
                            if timestamp:
                                if resolved_at:
                                    resolved_timestamp = self.parse_timestamp(resolved_at)
                                    if resolved_timestamp:
                                        time_info = f"*Resolved <t:{int(resolved_timestamp.timestamp())}:R>*"
                                else:
                                    time_info = f"*Started <t:{int(timestamp.timestamp())}:R>*"
                        except:
                            pass
                    
                    # Compact incident summary with title
                    incident_summary = f"{impact_emoji} **{name}**\n{status_display}"
                    if time_info:
                        incident_summary += f"\n{time_info}"
                    
                    # Add brief description if available and not too long
                    if update_body and len(update_body) <= 150:
                        clean_body = update_body.replace('\n', ' ').strip()
                        if clean_body:
                            incident_summary += f"\n*{clean_body}*"
                    
                    incident_list.append(incident_summary)
                
                embed.add_field(
                    name="📢 Latest Incidents & Updates",
                    value="\n\n".join(incident_list),
                    inline=False
                )
            
            # Scheduled maintenance
            maintenances = status_data.get('scheduled_maintenances', [])
            upcoming_maintenances = [m for m in maintenances if m.get('status') in ['scheduled', 'in_progress']]
            
            if upcoming_maintenances:
                maintenance_list = []
                for maintenance in upcoming_maintenances[:2]:
                    name = maintenance.get('name', 'Scheduled Maintenance')
                    status = maintenance.get('status', 'scheduled')
                    scheduled_for = maintenance.get('scheduled_for')
                    
                    status_indicators = {
                        'scheduled': '📅 **SCHEDULED**',
                        'in_progress': '🔧 **IN PROGRESS**',
                        'verifying': '✅ **VERIFYING**'
                    }
                    status_text = status_indicators.get(status, '📋 **PLANNED**')
                    
                    # Time information
                    time_info = ""
                    if scheduled_for:
                        try:
                            start_time = self.parse_timestamp(scheduled_for)
                            if start_time:
                                time_info = f"\n*<t:{int(start_time.timestamp())}:F>*"
                        except:
                            pass
                    
                    maintenance_list.append(f"{status_text}\n```\n{name}\n```{time_info}")
                
                embed.add_field(
                    name="🔧 Maintenance Schedule",
                    value="\n\n".join(maintenance_list),
                    inline=False
                )
            
            # Add footer with branding and status page link
            embed.set_footer(
                text="Star Citizen Status Monitor • status.robertsspaceindustries.com",
                icon_url="https://robertsspaceindustries.com/favicon.ico"
            )
            
            return embed
            
        except Exception as e:
            logger.error(f"Error creating status embed: {e}")
            return None
    
    def parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        """Parse timestamp with enhanced error handling"""
        try:
            if not timestamp_str:
                return None
            
            # Handle different timestamp formats
            if timestamp_str.endswith('Z'):
                return datetime.fromisoformat(timestamp_str[:-1]).replace(tzinfo=timezone.utc)
            elif '+' in timestamp_str or timestamp_str.count('-') > 2:
                return datetime.fromisoformat(timestamp_str)
            else:
                # Assume UTC if no timezone info
                return datetime.fromisoformat(timestamp_str).replace(tzinfo=timezone.utc)
        except Exception as e:
            logger.error(f"Error parsing timestamp {timestamp_str}: {e}")
            return None
    
    async def check_status_changes(self, current_status: Dict):
        """Check for status changes and send notifications"""
        try:
            # Compare with last known status
            current_hash = str(hash(str(current_status)))
            
            if hasattr(self, 'last_status_hash') and self.last_status_hash != current_hash:
                # Status changed, send updates
                channels = await self.get_updates_channels()
                if channels:
                    embed = await self.create_enhanced_status_embed(current_status)
                    if embed:
                        await self.send_to_channels(channels, embed, "Status Change")
            
            self.last_status_hash = current_hash
            
        except Exception as e:
            logger.error(f"Error checking status changes: {e}")
    
    async def send_scheduled_updates(self, status_data: Dict):
        """Send scheduled status updates"""
        try:
            channels = await self.get_updates_channels()
            if channels:
                embed = await self.create_enhanced_status_embed(status_data)
                if embed:
                    await self.send_to_channels(channels, embed, "Scheduled Update")
                    
        except Exception as e:
            logger.error(f"Error sending scheduled updates: {e}")
    
    async def send_to_channels(self, channels: List[Dict], embed, update_type: str):
        """Send embed to all channels with enhanced error handling"""
        successful_sends = 0
        
        for channel_data in channels:
            try:
                channel = channel_data['channel']
                guild = channel_data['guild']
                
                await channel.send(embed=embed)
                logger.info(f"Sent {update_type} to {guild.name}#{channel.name}")
                successful_sends += 1
                
            except Exception as e:
                logger.error(f"Failed to send {update_type} to {channel_data['guild'].name}: {e}")
                continue
        
        logger.info(f"Successfully sent {update_type} to {successful_sends}/{len(channels)} channels")
    
    async def manual_status_check(self, guild_id: int = None) -> Optional['discord.Embed']:
        """Get current status for manual command requests"""
        try:
            status_data = await self.fetch_status_data()
            if status_data:
                return await self.create_enhanced_status_embed(status_data)
            return None
            
        except Exception as e:
            logger.error(f"Error in manual status check: {e}")
            return None