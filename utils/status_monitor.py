import asyncio
import aiohttp
import json
import logging
import os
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
        # Alternative API using starcitizen-api.com
        self.sc_api_key = os.getenv('STARCITIZEN_API_KEY')
        self.sc_api_base = "https://api.starcitizen-api.com"
        self.sc_live_endpoint = f"{self.sc_api_base}/live"
        self.last_incident_id = None
        self.last_announcement_id = None
        self.last_status_check = {}
        self.session = None
        
    async def start_monitoring(self):
        """Start the status monitoring loop"""
        self.session = aiohttp.ClientSession()
        logger.info("Starting Star Citizen status monitoring (every 1 minute)")
        
        while True:
            try:
                await self.check_status_updates()
            except Exception as e:
                logger.error(f"Error in status monitoring: {e}")
            
            # Wait 1 minute before next check
            await asyncio.sleep(60)
    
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
        # Try original RSI API first
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'en-US,en;q=0.9',
                'Referer': 'https://status.robertsspaceindustries.com/',
                'Origin': 'https://status.robertsspaceindustries.com'
            }
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with self.session.get(self.api_url, headers=headers, timeout=timeout) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.warning(f"Status API returned {response.status}")
        except Exception as e:
            logger.error(f"Error fetching status data from API: {e}")
        
        # Try page scraping as fallback
        try:
            return await self.fetch_status_from_page()
        except Exception as e:
            logger.error(f"Error fetching status from page: {e}")
        
        # If all else fails, return a basic status structure indicating unavailability
        return self.create_fallback_status_data()
    
    async def fetch_sc_api_data(self) -> Optional[Dict]:
        """Fetch status data from StarCitizen API"""
        try:
            headers = {
                'User-Agent': 'Discord Bot - Star Citizen Status Monitor',
                'Accept': 'application/json',
                'Authorization': f'Bearer {self.sc_api_key}' if self.sc_api_key else None
            }
            
            # Remove None values from headers
            headers = {k: v for k, v in headers.items() if v is not None}
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with self.session.get(self.sc_live_endpoint, headers=headers, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    return self.convert_sc_api_to_status_format(data)
                else:
                    logger.warning(f"StarCitizen API returned {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error fetching from StarCitizen API: {e}")
            return None
    
    def convert_sc_api_to_status_format(self, sc_data: Dict) -> Dict:
        """Convert StarCitizen API data to status page format"""
        try:
            # Extract service status from StarCitizen API
            status_data = {
                'page': {
                    'id': 'starcitizen',
                    'name': 'Star Citizen',
                    'url': 'https://status.robertsspaceindustries.com',
                    'time_zone': 'UTC',
                    'updated_at': datetime.now(timezone.utc).isoformat()
                },
                'components': [],
                'incidents': [],
                'scheduled_maintenances': []
            }
            
            # Check if we have live data
            if 'data' in sc_data and isinstance(sc_data['data'], dict):
                live_data = sc_data['data']
                
                # Map common Star Citizen services
                services = [
                    {'key': 'platform', 'name': 'Platform'},
                    {'key': 'persistent-universe', 'name': 'Persistent Universe'},
                    {'key': 'arena-commander', 'name': 'Arena Commander'},
                    {'key': 'star-marine', 'name': 'Star Marine'},
                    {'key': 'electronic-access', 'name': 'Electronic Access'}
                ]
                
                overall_status = 'operational'
                
                for service in services:
                    service_key = service['key']
                    service_name = service['name']
                    
                    # Check service status in live data
                    service_status = 'operational'
                    if service_key in live_data:
                        service_info = live_data[service_key]
                        if isinstance(service_info, dict):
                            if service_info.get('status') == 'down' or service_info.get('online') == False:
                                service_status = 'major_outage'
                                overall_status = 'major'
                            elif service_info.get('status') == 'degraded':
                                service_status = 'degraded_performance'
                                if overall_status == 'operational':
                                    overall_status = 'minor'
                    
                    component = {
                        'id': service_key,
                        'name': service_name,
                        'status': service_status,
                        'created_at': datetime.now(timezone.utc).isoformat(),
                        'updated_at': datetime.now(timezone.utc).isoformat(),
                        'position': len(status_data['components']) + 1,
                        'description': None,
                        'showcase': False,
                        'start_date': None,
                        'group_id': None,
                        'page_id': 'starcitizen',
                        'group': False,
                        'only_show_if_degraded': False
                    }
                    
                    status_data['components'].append(component)
                
                # Set overall page indicator
                status_data['page']['indicator'] = overall_status
            
            return status_data
            
        except Exception as e:
            logger.error(f"Error converting StarCitizen API data: {e}")
            return None
    
    def create_fallback_status_data(self) -> Dict:
        """Create fallback status data when APIs are unavailable"""
        current_time = datetime.now(timezone.utc).isoformat()
        
        # Basic service list for Star Citizen
        services = [
            'Platform',
            'Persistent Universe',
            'Arena Commander',
            'Star Marine',
            'Electronic Access'
        ]
        
        components = []
        for i, service in enumerate(services):
            component = {
                'id': service.lower().replace(' ', '-'),
                'name': service,
                'status': 'unknown',
                'created_at': current_time,
                'updated_at': current_time,
                'position': i + 1,
                'description': None,
                'showcase': False,
                'start_date': None,
                'group_id': None,
                'page_id': 'starcitizen',
                'group': False,
                'only_show_if_degraded': False
            }
            components.append(component)
        
        return {
            'page': {
                'id': 'starcitizen',
                'name': 'Star Citizen',
                'url': 'https://status.robertsspaceindustries.com',
                'time_zone': 'UTC',
                'updated_at': current_time,
                'indicator': 'unknown'
            },
            'components': components,
            'incidents': [],
            'scheduled_maintenances': []
        }
    
    async def fetch_status_from_page(self) -> Optional[Dict]:
        """Fallback method to scrape status from the main page"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
            }
            
            async with self.session.get(self.status_url, headers=headers, timeout=15) as response:
                if response.status == 200:
                    html_content = await response.text()
                    return self.parse_status_from_html(html_content)
                else:
                    logger.warning(f"Status page returned {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error fetching status from page: {e}")
            return None
    
    def parse_status_from_html(self, html_content: str) -> Dict:
        """Parse status information from HTML content"""
        from bs4 import BeautifulSoup
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Create a mock status structure with basic information
            status_data = {
                'components': [],
                'incidents': [],
                'scheduled_maintenances': []
            }
            
            # Look for status indicators in the page
            # This is a basic fallback - we'll create general status
            components = [
                {'name': 'Platform', 'status': 'operational'},
                {'name': 'Persistent Universe', 'status': 'operational'},
                {'name': 'Arena Commander', 'status': 'operational'}
            ]
            
            # Check for any incident indicators in the page
            incident_indicators = soup.find_all(['div', 'span'], class_=lambda x: x and ('incident' in x.lower() or 'outage' in x.lower() or 'degraded' in x.lower()))
            
            if incident_indicators:
                # If we find incident indicators, mark services as potentially degraded
                for component in components:
                    component['status'] = 'degraded_performance'
                
                # Create a general incident entry
                status_data['incidents'] = [{
                    'name': 'Service Issues Detected',
                    'status': 'investigating',
                    'impact': 'minor',
                    'created_at': '',
                    'updated_at': '',
                    'incident_updates': [{'body': 'Issues detected on status page. Check official channels for details.'}]
                }]
            
            status_data['components'] = components
            return status_data
            
        except Exception as e:
            logger.error(f"Error parsing HTML status: {e}")
            # Return basic operational status as fallback
            return {
                'components': [
                    {'name': 'Platform', 'status': 'operational'},
                    {'name': 'Persistent Universe', 'status': 'operational'},
                    {'name': 'Arena Commander', 'status': 'operational'}
                ],
                'incidents': [],
                'scheduled_maintenances': []
            }
    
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
            # Determine overall severity for color
            has_critical = any(change['new_status'] in ['major_outage', 'partial_outage'] for change in changes)
            has_degraded = any(change['new_status'] == 'degraded_performance' for change in changes)
            has_resolved = any(change['new_status'] == 'operational' for change in changes)
            
            if has_critical:
                color = discord.Color.red()
                title_emoji = "🔴"
            elif has_degraded:
                color = discord.Color.orange()
                title_emoji = "⚠️"
            elif has_resolved:
                color = discord.Color.green()
                title_emoji = "✅"
            else:
                color = discord.Color.blue()
                title_emoji = "📊"
            
            embed = discord.Embed(
                title=f"{title_emoji} Star Citizen Status Update",
                description="Service status changes detected",
                color=color,
                url=self.status_url
            )
            
            # Clean status change display
            change_lines = []
            for change in changes:
                component_name = change['name']
                old_status = self.get_status_display(change['old_status'])
                new_status = self.get_status_display(change['new_status'])
                
                # Status arrows with clean formatting
                if change['new_status'] == 'operational':
                    arrow = "➡️ ✅"
                elif change['new_status'] in ['major_outage', 'partial_outage']:
                    arrow = "➡️ 🔴"
                elif change['new_status'] == 'degraded_performance':
                    arrow = "➡️ ⚠️"
                else:
                    arrow = "➡️"
                
                change_lines.append(f"**{component_name}**\n`{old_status}` {arrow} `{new_status}`")
            
            embed.add_field(
                name="Status Changes",
                value="\n\n".join(change_lines),
                inline=False
            )
            
            # Current status overview
            status_overview = []
            all_operational = True
            
            for key, data in current_status.items():
                component_name = data['name']
                is_operational = data.get('is_operational', False)
                is_down = data.get('is_down', False)
                is_degraded = data.get('is_degraded', False)
                
                if not is_operational:
                    all_operational = False
                
                if is_operational:
                    status_overview.append(f"✅ {component_name}")
                elif is_down:
                    status_overview.append(f"🔴 {component_name}")
                elif is_degraded:
                    status_overview.append(f"⚠️ {component_name}")
                else:
                    status_overview.append(f"❓ {component_name}")
            
            if status_overview:
                embed.add_field(
                    name="Current Service Status",
                    value=" • ".join(status_overview),
                    inline=False
                )
            
            # Add summary note
            if all_operational:
                embed.add_field(
                    name="Summary",
                    value="All services are now operational",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Summary", 
                    value="Some services are experiencing issues",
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
    
    async def get_recent_announcements_and_incidents(self, status_data: Dict) -> Optional[str]:
        """Get the most recent announcement and incident information"""
        try:
            recent_updates = []
            
            # Get most recent incident
            incidents = status_data.get('incidents', [])
            if incidents:
                # Sort by created_at timestamp to get most recent
                sorted_incidents = sorted(incidents, 
                    key=lambda x: x.get('created_at', ''), reverse=True)
                
                recent_incident = sorted_incidents[0]
                incident_name = recent_incident.get('name', 'Unknown Incident')
                incident_status = recent_incident.get('status', 'unknown')
                incident_impact = recent_incident.get('impact', 'unknown')
                created_at = recent_incident.get('created_at')
                
                # Format status and impact
                status_display = incident_status.replace('_', ' ').title()
                impact_display = incident_impact.title() if incident_impact != 'unknown' else 'Unspecified'
                
                # Determine emoji based on impact
                impact_emoji = {
                    'critical': '🔴',
                    'major': '🟠', 
                    'minor': '🟡',
                    'none': '🔵'
                }.get(incident_impact.lower(), '⚪')
                
                incident_line = f"{impact_emoji} **Latest Incident:** {incident_name}"
                incident_line += f"\n`{status_display} • {impact_display} Impact`"
                
                # Add timestamp if available
                if created_at:
                    timestamp = self.parse_timestamp(created_at)
                    if timestamp:
                        incident_line += f"\n*<t:{int(timestamp.timestamp())}:R>*"
                
                recent_updates.append(incident_line)
            
            # Get recent announcements from RSS or status page
            announcement_info = await self.fetch_recent_announcement()
            if announcement_info:
                recent_updates.append(announcement_info)
            
            # If we have updates, return them
            if recent_updates:
                return "\n\n".join(recent_updates)
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting recent announcements and incidents: {e}")
            return None
    
    async def fetch_recent_announcement(self) -> Optional[str]:
        """Fetch the most recent announcement from Star Citizen"""
        try:
            announce_url = "https://robertsspaceindustries.com/api/hub/getCommlinkItems"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Referer': 'https://robertsspaceindustries.com/',
                'Origin': 'https://robertsspaceindustries.com'
            }
            
            # Request recent comm-link items
            params = {
                'channel_id': '1',  # General announcements
                'series_id': '',
                'type_id': '',
                'text': '',
                'sort': 'publish_new',
                'page': '1',
                'limit': '1'
            }
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with self.session.get(announce_url, headers=headers, params=params, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data.get('success') and data.get('data', {}).get('html'):
                        # Parse the HTML response to extract announcement info
                        html_content = data['data']['html']
                        
                        # Use BeautifulSoup to parse the HTML
                        from bs4 import BeautifulSoup
                        soup = BeautifulSoup(html_content, 'html.parser')
                        
                        # Find the first article/announcement
                        article = soup.find('div', class_='hub-item')
                        if article:
                            title_elem = article.find('h3') or article.find('h2') or article.find('a')
                            if title_elem:
                                title = title_elem.get_text(strip=True)
                                
                                # Try to find publish date
                                date_elem = article.find('time') or article.find(class_='date')
                                date_text = ""
                                if date_elem:
                                    date_text = date_elem.get_text(strip=True)
                                
                                announcement_line = f"📢 **Latest Announcement:** {title}"
                                if date_text:
                                    announcement_line += f"\n*{date_text}*"
                                
                                return announcement_line
                
        except Exception as e:
            logger.error(f"Error fetching recent announcement: {e}")
        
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
            
            # Determine overall system health for color
            all_operational = all(data.get('is_operational', False) for data in component_status.values())
            has_critical = any(data.get('is_down', False) for data in component_status.values())
            has_degraded = any(data.get('is_degraded', False) for data in component_status.values())
            
            if all_operational:
                color = discord.Color.green()
                title_emoji = "✅"
                health_status = "All Systems Operational"
            elif has_critical:
                color = discord.Color.red()
                title_emoji = "🔴"
                health_status = "System Issues Detected"
            elif has_degraded:
                color = discord.Color.orange()
                title_emoji = "⚠️"
                health_status = "Performance Issues"
            else:
                color = discord.Color.blue()
                title_emoji = "📊"
                health_status = "Mixed Status"
            
            embed = discord.Embed(
                title=f"{title_emoji} Star Citizen Status",
                description=health_status,
                color=color,
                url=self.status_url
            )
            
            # Clean service status display
            if component_status:
                status_blocks = []
                for key, data in component_status.items():
                    component_name = data['name']
                    is_operational = data.get('is_operational', False)
                    is_degraded = data.get('is_degraded', False)
                    is_down = data.get('is_down', False)
                    
                    if is_operational:
                        status_blocks.append(f"✅ **{component_name}**\n`Operational`")
                    elif is_down:
                        status_blocks.append(f"🔴 **{component_name}**\n`Down`")
                    elif is_degraded:
                        status_blocks.append(f"⚠️ **{component_name}**\n`Degraded Performance`")
                    else:
                        status_blocks.append(f"❓ **{component_name}**\n`Status Unknown`")
                
                embed.add_field(
                    name="Service Status",
                    value="\n\n".join(status_blocks),
                    inline=False
                )
            else:
                embed.add_field(
                    name="Service Status",
                    value="⚠️ Unable to retrieve status information",
                    inline=False
                )
            
            # Active incidents section
            incidents = status_data.get('incidents', [])
            active_incidents = [i for i in incidents if i.get('status') not in ['resolved', 'postmortem']]
            
            if active_incidents:
                incident_info = []
                for incident in active_incidents[:2]:  # Show max 2 for clean display
                    name = incident.get('name', 'Unknown Incident')
                    status = incident.get('status', 'unknown')
                    impact = incident.get('impact', 'unknown')
                    
                    # Clean status display
                    status_display = status.replace('_', ' ').title()
                    impact_display = impact.title() if impact != 'unknown' else 'Unspecified'
                    
                    severity_emoji = {
                        'critical': '🔴',
                        'major': '🟠', 
                        'minor': '🟡',
                        'none': '🔵'
                    }.get(impact, '⚪')
                    
                    incident_info.append(f"{severity_emoji} **{name}**\n`{status_display} • {impact_display} Impact`")
                
                embed.add_field(
                    name="Active Incidents",
                    value="\n\n".join(incident_info),
                    inline=False
                )
            
            # Maintenance announcements
            maintenances = status_data.get('scheduled_maintenances', [])
            active_maintenances = [m for m in maintenances if m.get('status') not in ['completed']]
            
            if active_maintenances:
                maintenance_info = []
                for maintenance in active_maintenances[:2]:  # Show max 2 for clean display
                    name = maintenance.get('name', 'Scheduled Maintenance')
                    status = maintenance.get('status', 'unknown')
                    scheduled_for = maintenance.get('scheduled_for')
                    scheduled_until = maintenance.get('scheduled_until')
                    
                    status_display = status.replace('_', ' ').title()
                    
                    maintenance_line = f"🔧 **{name}**\n`{status_display}`"
                    
                    # Add timing information if available
                    if scheduled_for:
                        start_time = self.parse_timestamp(scheduled_for)
                        if start_time:
                            maintenance_line += f"\n*Starts: <t:{int(start_time.timestamp())}:R>*"
                    
                    maintenance_info.append(maintenance_line)
                
                embed.add_field(
                    name="Scheduled Maintenance",
                    value="\n\n".join(maintenance_info),
                    inline=False
                )
            
            # Recent announcements and incidents
            recent_info = await self.get_recent_announcements_and_incidents(status_data)
            if recent_info:
                embed.add_field(
                    name="Recent Updates",
                    value=recent_info,
                    inline=False
                )
            
            # Overall system status summary
            page_status = status_data.get('page', {}).get('indicator', 'unknown')
            if page_status == 'none':
                status_summary = "All systems operational"
            elif page_status == 'minor':
                status_summary = "Minor service disruptions"
            elif page_status == 'major':
                status_summary = "Major service disruptions"
            elif page_status == 'critical':
                status_summary = "Critical system issues"
            else:
                status_summary = "System status unknown"
            
            embed.add_field(
                name="Overall Status",
                value=f"📊 {status_summary.title()}",
                inline=False
            )
            
            embed.set_footer(text="Star Citizen Status Monitor • Updates every minute")
            embed.timestamp = datetime.now(timezone.utc)
            
            # Send to all configured channels
            for guild_data in guilds:
                try:
                    await guild_data['channel'].send(embed=embed)
                    logger.info(f"Sent status summary to {guild_data['guild'].name}")
                except Exception as e:
                    logger.error(f"Failed to send status summary to {guild_data['guild'].name}: {e}")
        
        except Exception as e:
            logger.error(f"Error sending status summary: {e}")
            
            # Send fallback message when API is unavailable
            fallback_embed = discord.Embed(
                title="⚠️ Star Citizen Status",
                description="Unable to retrieve current status information",
                color=discord.Color.orange(),
                url=self.status_url
            )
            
            fallback_embed.add_field(
                name="Status Check Failed",
                value="The Star Citizen status API is currently unavailable.\nPlease check the status page manually for the latest information.",
                inline=False
            )
            
            fallback_embed.add_field(
                name="Direct Link",
                value=f"[View Status Page]({self.status_url})",
                inline=False
            )
            
            fallback_embed.set_footer(text="Star Citizen Status Monitor")
            fallback_embed.timestamp = datetime.now(timezone.utc)
            
            # Send fallback to all configured channels
            for guild_data in guilds:
                try:
                    await guild_data['channel'].send(embed=fallback_embed)
                    logger.info(f"Sent fallback status message to {guild_data['guild'].name}")
                except Exception as e:
                    logger.error(f"Failed to send fallback message to {guild_data['guild'].name}: {e}")