import asyncio
import aiohttp
import json
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)

class SCStatusMonitor:
    """Monitor Star Citizen status page for updates"""
    
    def __init__(self, bot, guild_config_db):
        self.bot = bot
        self.guild_config_db = guild_config_db
        self.status_url = "https://status.robertsspaceindustries.com"
        self.api_url = "https://status.robertsspaceindustries.com/api/v2/status.json"
        self.last_incident_id = None
        self.last_announcement_id = None
        self.last_status_check = {}
        self.session = None
        
    async def start_monitoring(self):
        """Start the status monitoring loop"""
        self.session = aiohttp.ClientSession()
        logger.info("Starting Star Citizen status monitoring (every 3 minutes)")
        
        while True:
            try:
                await self.check_status_updates()
            except Exception as e:
                logger.error(f"Error in status monitoring: {e}")
            
            # Wait 3 minutes before next check
            await asyncio.sleep(180)
    
    async def stop_monitoring(self):
        """Stop the monitoring and close session"""
        if self.session:
            await self.session.close()
    
    async def check_status_updates(self):
        """Check for status updates and send to configured channels"""
        try:
            # Get status data from API
            status_data = await self.fetch_status_data()
            if not status_data:
                return
            
            # Get all guilds with configured updates channels
            guilds_with_updates = await self.get_guilds_with_updates_channels()
            
            if not guilds_with_updates:
                return
            
            # Check for new incidents/announcements
            incidents = status_data.get('incidents', [])
            announcements = status_data.get('scheduled_maintenances', [])
            
            # Get current component statuses
            components = status_data.get('components', [])
            component_status = self.parse_component_status(components)
            
            # Check for new incidents
            if incidents:
                latest_incident = incidents[0]
                incident_id = latest_incident.get('id')
                
                if incident_id != self.last_incident_id:
                    self.last_incident_id = incident_id
                    await self.send_incident_update(guilds_with_updates, latest_incident)
            
            # Check for new announcements
            if announcements:
                latest_announcement = announcements[0]
                announcement_id = latest_announcement.get('id')
                
                if announcement_id != self.last_announcement_id:
                    self.last_announcement_id = announcement_id
                    await self.send_announcement_update(guilds_with_updates, latest_announcement)
            
            # Check for status changes
            await self.check_status_changes(guilds_with_updates, component_status)
            
        except Exception as e:
            logger.error(f"Error checking status updates: {e}")
    
    async def fetch_status_data(self) -> Optional[Dict]:
        """Fetch status data from the API"""
        try:
            async with self.session.get(self.api_url, timeout=10) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.warning(f"Status API returned {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error fetching status data: {e}")
            return None
    
    async def get_guilds_with_updates_channels(self) -> List[Dict]:
        """Get all guilds that have configured updates channels"""
        try:
            all_configs = self.guild_config_db.get_all_guild_configs()
            guilds_with_updates = []
            
            for config in all_configs:
                if config.get('updates_channel_id'):
                    guild = self.bot.get_guild(config['guild_id'])
                    if guild:
                        channel = guild.get_channel(config['updates_channel_id'])
                        if channel:
                            guilds_with_updates.append({
                                'guild': guild,
                                'channel': channel,
                                'config': config
                            })
            
            return guilds_with_updates
        except Exception as e:
            logger.error(f"Error getting guilds with updates channels: {e}")
            return []
    
    def parse_component_status(self, components: List[Dict]) -> Dict[str, Dict]:
        """Parse component status information"""
        status_map = {}
        
        # Map of component names we care about - checking exact matches and keywords
        target_components = {
            'platform': ['Platform', 'Website', 'RSI Website', 'Roberts Space Industries'],
            'persistent_universe': ['Persistent Universe', 'PU', 'Live Universe', 'Live Environment'],
            'arena_commander': ['Arena Commander', 'AC', 'Simulation', 'Arena']
        }
        
        for component in components:
            name = component.get('name', '')
            name_lower = name.lower()
            status = component.get('status', 'unknown')
            
            # Determine if operational (operational means fully working)
            is_operational = status == 'operational'
            is_degraded = status in ['degraded_performance', 'partial_outage']
            is_down = status in ['major_outage', 'under_maintenance']
            
            # Check if this component matches our targets
            for key, aliases in target_components.items():
                if any(alias.lower() in name_lower for alias in aliases):
                    status_map[key] = {
                        'name': name,
                        'status': status,
                        'is_operational': is_operational,
                        'is_degraded': is_degraded, 
                        'is_down': is_down,
                        'updated_at': component.get('updated_at'),
                        'description': component.get('description', ''),
                        'status_display': self.get_status_display(status)
                    }
                    break
        
        return status_map
    
    def get_status_display(self, status: str) -> str:
        """Convert status to human readable format"""
        status_map = {
            'operational': 'Operational',
            'degraded_performance': 'Degraded',
            'partial_outage': 'Partial Outage',
            'major_outage': 'Down',
            'under_maintenance': 'Maintenance'
        }
        return status_map.get(status, status.replace('_', ' ').title())
    
    async def check_status_changes(self, guilds: List[Dict], current_status: Dict[str, Dict]):
        """Check for status changes and send updates"""
        if not self.last_status_check:
            self.last_status_check = current_status
            return
        
        changes = []
        for component_key, current_data in current_status.items():
            if component_key in self.last_status_check:
                last_status = self.last_status_check[component_key].get('status')
                current_status_val = current_data.get('status')
                
                if last_status != current_status_val:
                    changes.append({
                        'component': component_key,
                        'name': current_data.get('name'),
                        'old_status': last_status,
                        'new_status': current_status_val,
                        'updated_at': current_data.get('updated_at')
                    })
        
        if changes:
            await self.send_status_change_update(guilds, changes, current_status)
        
        self.last_status_check = current_status
    
    async def send_incident_update(self, guilds: List[Dict], incident: Dict):
        """Send incident update to all configured channels"""
        import discord
        
        try:
            incident_name = incident.get('name', 'Unknown Incident')
            incident_status = incident.get('status', 'investigating')
            incident_impact = incident.get('impact', 'unknown')
            created_at = incident.get('created_at', '')
            updated_at = incident.get('updated_at', '')
            resolved_at = incident.get('resolved_at', '')
            
            # Determine if resolved
            is_resolved = incident_status == 'resolved' or bool(resolved_at)
            
            # Get all updates for comprehensive information
            updates = incident.get('incident_updates', [])
            latest_update = updates[0] if updates else {}
            update_body = latest_update.get('body', 'No details available')
            
            # Parse timestamps
            created_time = self.parse_timestamp(created_at)
            updated_time = self.parse_timestamp(updated_at)
            resolved_time = self.parse_timestamp(resolved_at) if resolved_at else None
            
            # Determine color based on status and severity
            if is_resolved:
                color = discord.Color.green()
            elif incident_impact == 'critical' or incident_impact == 'major':
                color = discord.Color.red()
            elif incident_impact == 'minor':
                color = discord.Color.orange()
            else:
                color_map = {
                    'investigating': discord.Color.orange(),
                    'identified': discord.Color.red(),
                    'monitoring': discord.Color.yellow(),
                    'resolved': discord.Color.green()
                }
                color = color_map.get(incident_status, discord.Color.red())
            
            # Create embed title with severity indicator
            severity_emoji = {
                'critical': '🔴',
                'major': '🟠',
                'minor': '🟡',
                'none': '🔵'
            }.get(incident_impact, '⚪')
            
            title = f"{severity_emoji} Star Citizen Incident"
            if is_resolved:
                title += " [RESOLVED]"
            
            embed = discord.Embed(
                title=title,
                description=f"**{incident_name}**",
                color=color,
                url=f"{self.status_url}/incidents/{incident.get('id', '')}"
            )
            
            # Status and resolution info
            embed.add_field(
                name="Status",
                value=incident_status.replace('_', ' ').title(),
                inline=True
            )
            
            embed.add_field(
                name="Severity",
                value=incident_impact.title() if incident_impact != 'unknown' else 'Not Specified',
                inline=True
            )
            
            embed.add_field(
                name="Resolved",
                value="Yes" if is_resolved else "No",
                inline=True
            )
            
            # Timing information
            if created_time:
                embed.add_field(
                    name="Incident Started",
                    value=f"<t:{int(created_time.timestamp())}:F>",
                    inline=True
                )
            
            if resolved_time:
                embed.add_field(
                    name="Resolved At", 
                    value=f"<t:{int(resolved_time.timestamp())}:F>",
                    inline=True
                )
            elif updated_time and updated_time != created_time:
                embed.add_field(
                    name="Last Update",
                    value=f"<t:{int(updated_time.timestamp())}:R>",
                    inline=True
                )
            
            # Latest update details
            if update_body and len(update_body) > 0:
                # Clean and truncate update body
                clean_update = update_body.strip()
                if len(clean_update) > 800:
                    clean_update = clean_update[:800] + "..."
                
                embed.add_field(
                    name="Latest Update",
                    value=clean_update,
                    inline=False
                )
            
            # Show multiple updates if available
            if len(updates) > 1:
                recent_updates = []
                for i, update in enumerate(updates[1:4]):  # Show up to 3 additional updates
                    update_time = self.parse_timestamp(update.get('created_at', ''))
                    update_text = update.get('body', '')[:200] + "..." if len(update.get('body', '')) > 200 else update.get('body', '')
                    
                    if update_time and update_text:
                        recent_updates.append(f"<t:{int(update_time.timestamp())}:t> - {update_text}")
                
                if recent_updates:
                    embed.add_field(
                        name="Previous Updates",
                        value="\n\n".join(recent_updates),
                        inline=False
                    )
            
            # Add affected components if available
            affected_components = incident.get('components', [])
            if affected_components:
                component_names = [comp.get('name', 'Unknown') for comp in affected_components[:3]]
                embed.add_field(
                    name="Affected Services",
                    value=", ".join(component_names),
                    inline=False
                )
            
            embed.set_footer(text="Star Citizen Status Monitor")
            embed.timestamp = datetime.now(timezone.utc)
            
            # Send to all configured channels
            for guild_data in guilds:
                try:
                    await guild_data['channel'].send(embed=embed)
                    logger.info(f"Sent incident update to {guild_data['guild'].name}")
                except Exception as e:
                    logger.error(f"Failed to send incident update to {guild_data['guild'].name}: {e}")
                    
        except Exception as e:
            logger.error(f"Error creating incident embed: {e}")
    
    async def send_announcement_update(self, guilds: List[Dict], announcement: Dict):
        """Send announcement update to all configured channels"""
        import discord
        
        try:
            name = announcement.get('name', 'Scheduled Maintenance')
            status = announcement.get('status', 'scheduled')
            scheduled_for = announcement.get('scheduled_for', '')
            scheduled_until = announcement.get('scheduled_until', '')
            
            # Get the latest update
            updates = announcement.get('incident_updates', [])
            latest_update = updates[0] if updates else {}
            update_body = latest_update.get('body', 'No details available')
            
            # Parse timestamps
            start_time = self.parse_timestamp(scheduled_for)
            end_time = self.parse_timestamp(scheduled_until)
            
            color = discord.Color.blue()
            if status == 'in_progress':
                color = discord.Color.orange()
            elif status == 'completed':
                color = discord.Color.green()
            
            embed = discord.Embed(
                title="📅 Star Citizen Maintenance",
                description=f"**{name}**",
                color=color,
                url=f"{self.status_url}/incidents/{announcement.get('id', '')}"
            )
            
            embed.add_field(
                name="Status",
                value=status.replace('_', ' ').title(),
                inline=True
            )
            
            if start_time:
                embed.add_field(
                    name="Scheduled Start",
                    value=f"<t:{int(start_time.timestamp())}:F>",
                    inline=True
                )
            
            if end_time:
                embed.add_field(
                    name="Scheduled End",
                    value=f"<t:{int(end_time.timestamp())}:F>",
                    inline=True
                )
            
            if update_body and len(update_body) > 0:
                if len(update_body) > 1000:
                    update_body = update_body[:1000] + "..."
                embed.add_field(
                    name="Details",
                    value=update_body,
                    inline=False
                )
            
            embed.set_footer(text="Star Citizen Status Monitor")
            embed.timestamp = datetime.now(timezone.utc)
            
            # Send to all configured channels
            for guild_data in guilds:
                try:
                    await guild_data['channel'].send(embed=embed)
                    logger.info(f"Sent announcement to {guild_data['guild'].name}")
                except Exception as e:
                    logger.error(f"Failed to send announcement to {guild_data['guild'].name}: {e}")
                    
        except Exception as e:
            logger.error(f"Error creating announcement embed: {e}")
    
    async def send_status_change_update(self, guilds: List[Dict], changes: List[Dict], current_status: Dict):
        """Send status change update to all configured channels"""
        import discord
        
        try:
            embed = discord.Embed(
                title="⚡ Star Citizen Status Update",
                description="Service status has changed",
                color=discord.Color.blue()
            )
            
            for change in changes:
                component_name = change['name']
                old_status = change['old_status']
                new_status = change['new_status']
                
                # Status emojis
                status_emojis = {
                    'operational': '✅',
                    'degraded_performance': '⚠️',
                    'partial_outage': '🟡',
                    'major_outage': '🔴'
                }
                
                old_emoji = status_emojis.get(old_status, '❓')
                new_emoji = status_emojis.get(new_status, '❓')
                
                embed.add_field(
                    name=component_name,
                    value=f"{old_emoji} {old_status.replace('_', ' ').title()} → {new_emoji} {new_status.replace('_', ' ').title()}",
                    inline=False
                )
            
            # Add current status summary
            status_summary = []
            for key, data in current_status.items():
                component_name = data['name']
                status = data['status']
                emoji = {
                    'operational': '✅',
                    'degraded_performance': '⚠️',
                    'partial_outage': '🟡',
                    'major_outage': '🔴'
                }.get(status, '❓')
                
                status_summary.append(f"{emoji} **{component_name}**: {status.replace('_', ' ').title()}")
            
            if status_summary:
                embed.add_field(
                    name="Current Status",
                    value="\n".join(status_summary),
                    inline=False
                )
            
            embed.set_footer(text="Star Citizen Status Monitor")
            embed.timestamp = datetime.now(timezone.utc)
            
            # Send to all configured channels
            for guild_data in guilds:
                try:
                    await guild_data['channel'].send(embed=embed)
                    logger.info(f"Sent status change to {guild_data['guild'].name}")
                except Exception as e:
                    logger.error(f"Failed to send status change to {guild_data['guild'].name}: {e}")
                    
        except Exception as e:
            logger.error(f"Error creating status change embed: {e}")
    
    def parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        """Parse ISO timestamp string to datetime object"""
        if not timestamp_str:
            return None
        
        try:
            # Handle different timestamp formats
            if timestamp_str.endswith('Z'):
                return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            elif '+' in timestamp_str or timestamp_str.endswith('00:00'):
                return datetime.fromisoformat(timestamp_str)
            else:
                # Assume UTC if no timezone info
                return datetime.fromisoformat(timestamp_str).replace(tzinfo=timezone.utc)
        except Exception as e:
            logger.error(f"Error parsing timestamp {timestamp_str}: {e}")
            return None
    
    async def send_status_summary(self, guilds: List[Dict]):
        """Send current status summary to channels"""
        import discord
        
        try:
            status_data = await self.fetch_status_data()
            if not status_data:
                return
            
            components = status_data.get('components', [])
            component_status = self.parse_component_status(components)
            
            embed = discord.Embed(
                title="🌟 Star Citizen Status Summary",
                description="Current service status",
                color=discord.Color.blue(),
                url=self.status_url
            )
            
            status_lines = []
            for key, data in component_status.items():
                component_name = data['name']
                status = data['status']
                is_operational = data.get('is_operational', False)
                is_degraded = data.get('is_degraded', False)
                is_down = data.get('is_down', False)
                
                # Determine emoji and operational status
                if is_operational:
                    emoji = '✅'
                    operational_text = "Operational"
                elif is_down:
                    emoji = '🔴'
                    operational_text = "Down"
                elif is_degraded:
                    emoji = '⚠️'
                    operational_text = "Degraded"
                else:
                    emoji = '❓'
                    operational_text = "Unknown"
                
                status_lines.append(f"{emoji} **{component_name}**: {operational_text}")
            
            if status_lines:
                embed.add_field(
                    name="Current Service Status",
                    value="\n".join(status_lines),
                    inline=False
                )
            else:
                embed.add_field(
                    name="Current Service Status",
                    value="No status information available",
                    inline=False
                )
            
            # Check for active incidents
            incidents = status_data.get('incidents', [])
            if incidents:
                active_incidents = [i for i in incidents if i.get('status') != 'resolved']
                if active_incidents:
                    incident_lines = []
                    for incident in active_incidents[:3]:  # Show max 3
                        name = incident.get('name', 'Unknown')
                        status = incident.get('status', 'unknown')
                        incident_lines.append(f"🚨 **{name}** - {status.title()}")
                    
                    embed.add_field(
                        name="Active Incidents",
                        value="\n".join(incident_lines),
                        inline=False
                    )
            
            embed.set_footer(text="Star Citizen Status Monitor")
            embed.timestamp = datetime.now(timezone.utc)
            
            # Send to all configured channels
            for guild_data in guilds:
                try:
                    await guild_data['channel'].send(embed=embed)
                    logger.info(f"Sent status summary to {guild_data['guild'].name}")
                except Exception as e:
                    logger.error(f"Failed to send status summary to {guild_data['guild'].name}: {e}")
                    
        except Exception as e:
            logger.error(f"Error creating status summary: {e}")