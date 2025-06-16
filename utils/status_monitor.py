import asyncio
import aiohttp
import json
import logging
import os
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
import re
import discord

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
        self.last_check_time = None
        self.check_count = 0
        self.success_count = 0
        self.error_count = 0
        self.running = False
        self.api_health_task = None
        self.sc_api_monitor_task = None
        self.last_api_status = {}
        self.last_sc_api_check = None
        self.heartbeat_count = 0
        self.last_monitoring_embed_time = 0
        self.last_status_state = None  # Track last meaningful status
        self.status_change_threshold = 300  # Only send updates every 5 minutes minimum
        self.check_count = 0
        self.success_count = 0
        self.monitoring_stats = {
            'rsi_api_attempts': 0,
            'rsi_api_success': 0,
            'sc_api_attempts': 0,
            'sc_api_success': 0,
            'fallback_usage': 0,
            'api_health_checks': 0,
            'heartbeat_sent': 0
        }
        
    async def start_monitoring(self):
        """Start the status monitoring loop"""
        await self.create_session()
        self.running = True
        logger.info("Starting Star Citizen status monitoring (every 30 seconds - high frequency mode)")
        
        # Start API health monitoring task (every 2 minutes)
        self.api_health_task = asyncio.create_task(self.api_health_monitor())
        
        # Start StarCitizen-API monitoring task (every 30 seconds)
        self.sc_api_monitor_task = asyncio.create_task(self.sc_api_outage_monitor())
        
        try:
            while self.running:
                try:
                    self.last_check_time = time.time()
                    self.check_count += 1
                    
                    # Ensure session exists and is open
                    if not self.session or self.session.closed:
                        await self.create_session()
                    
                    await self.check_status_updates()
                    self.success_count += 1
                    
                    logger.info(f"Status monitoring check #{self.check_count} completed successfully")
                    
                except Exception as e:
                    logger.error(f"Error in status monitoring: {e}")
                    self.error_count += 1
                    await self.send_error_to_lifecycle_channels(f"Status monitoring error: {e}")
                    # Recreate session on error with proper cleanup
                    try:
                        await self.close_session()
                        await asyncio.sleep(0.5)  # Wait for proper cleanup
                        await self.create_session()
                    except Exception as session_error:
                        logger.error(f"Error recreating session: {session_error}")
                
                # Wait 30 seconds for high frequency monitoring
                await asyncio.sleep(30)
        finally:
            await self.close_session()
    
    async def create_session(self):
        """Create new aiohttp session with proper connector settings"""
        if self.session and not self.session.closed:
            await self.close_session()
        
        connector = aiohttp.TCPConnector(
            limit=10,
            limit_per_host=3,
            ttl_dns_cache=300,
            use_dns_cache=True,
            enable_cleanup_closed=True,
            force_close=True
        )
        
        timeout = aiohttp.ClientTimeout(total=30, connect=10)
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout
        )
        logger.info("Created new aiohttp session for status monitoring")
    
    async def close_session(self):
        """Properly close aiohttp session and connector"""
        if self.session and not self.session.closed:
            try:
                # Close the session gracefully
                await self.session.close()
                
                # Wait for underlying connections to close
                if hasattr(self.session, '_connector') and self.session._connector:
                    await self.session._connector.close()
                
                # Additional wait to ensure cleanup
                await asyncio.sleep(0.25)
                logger.info("Closed aiohttp session and connector properly")
            except Exception as e:
                logger.error(f"Error closing session: {e}")
            finally:
                self.session = None
    
    async def stop_monitoring(self):
        """Stop the monitoring and close session"""
        self.running = False
        
        # Cancel API health monitoring task
        if self.api_health_task and not self.api_health_task.done():
            self.api_health_task.cancel()
            try:
                await self.api_health_task
            except asyncio.CancelledError:
                pass
        
        # Cancel StarCitizen-API monitoring task
        if self.sc_api_monitor_task and not self.sc_api_monitor_task.done():
            self.sc_api_monitor_task.cancel()
            try:
                await self.sc_api_monitor_task
            except asyncio.CancelledError:
                pass
        
        await self.close_session()
    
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
            
            # Only send status updates when there are meaningful changes
            # Remove regular monitoring embeds and forced updates to reduce spam
            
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
        """Fetch status data with RSI API primary and StarCitizen API fallback on 403"""
        # Track API usage statistics
        self.monitoring_stats['rsi_api_attempts'] += 1
        
        # Ensure session exists and is not closed
        if not self.session or self.session.closed:
            try:
                timeout = aiohttp.ClientTimeout(total=30)
                self.session = aiohttp.ClientSession(timeout=timeout)
                logger.info("Created new aiohttp session for status monitoring")
            except Exception as e:
                logger.error(f"Failed to create aiohttp session: {e}")
                return None
        
        # Try original RSI API first
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'empty',
                'Sec-Fetch-Mode': 'cors',
                'Sec-Fetch-Site': 'same-origin',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache'
            }
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with self.session.get(self.api_url, headers=headers, timeout=timeout) as response:
                if response.status == 200:
                    try:
                        data = await response.json()
                        if data and isinstance(data, dict):
                            self.monitoring_stats['rsi_api_success'] += 1
                            logger.info("Successfully fetched status from RSI API")
                            return data
                        else:
                            logger.warning("RSI API returned empty or invalid data")
                    except Exception as json_error:
                        logger.error(f"Failed to parse RSI API JSON response: {json_error}")
                elif response.status == 403:
                    logger.warning("RSI API returned 403 - trying StarCitizen API fallback")
                    self.monitoring_stats['fallback_usage'] += 1
                    # Immediately try StarCitizen API on 403
                    if self.sc_api_key:
                        sc_data = await self.fetch_sc_api_data()
                        if sc_data:
                            logger.info("Successfully fetched status from StarCitizen API after 403")
                            return sc_data
                    else:
                        logger.error("No StarCitizen API key available for 403 fallback")
                else:
                    logger.warning(f"RSI Status API returned {response.status}")
                    
        except Exception as e:
            logger.error(f"Error fetching RSI status data: {type(e).__name__}: {e}")
        
        # Try StarCitizen API as general fallback if RSI API failed
        if self.sc_api_key:
            try:
                sc_data = await self.fetch_sc_api_data()
                if sc_data:
                    logger.info("Successfully fetched status from StarCitizen API fallback")
                    return sc_data
            except Exception as e:
                logger.error(f"StarCitizen API fallback failed: {e}")
        else:
            logger.warning("No StarCitizen API key available for general fallback")
        
        # Try page scraping as last resort
        try:
            page_data = await self.fetch_status_from_page()
            if page_data:
                logger.info("Successfully scraped status from page")
                return page_data
        except Exception as e:
            logger.error(f"Error scraping status page: {type(e).__name__}: {e}")
        
        # Return basic mock structure if all methods fail to prevent None errors
        logger.error("All status data sources failed - returning basic structure")
        return {
            'status': {'indicator': 'none', 'description': 'Status data unavailable'},
            'components': [],
            'incidents': [],
            'scheduled_maintenances': []
        }
    
    async def fetch_sc_api_data(self) -> Optional[Dict]:
        """Fetch status data from StarCitizen API with proper session management"""
        self.monitoring_stats['sc_api_attempts'] += 1
        
        # Use temporary session for this request to prevent leaks
        connector = aiohttp.TCPConnector(
            limit=5,
            limit_per_host=2,
            ttl_dns_cache=300,
            use_dns_cache=True,
            keepalive_timeout=10,
            enable_cleanup_closed=True
        )
        timeout = aiohttp.ClientTimeout(total=15, connect=5)
        
        async with aiohttp.ClientSession(
            connector=connector,
            timeout=timeout
        ) as temp_session:
            try:
                headers = {
                    'User-Agent': 'Discord Bot - Star Citizen Status Monitor',
                    'Accept': 'application/json'
                }
                
                # Add API key if available
                if self.sc_api_key:
                    headers['Authorization'] = f'Bearer {self.sc_api_key}'
                
                # Try multiple endpoints for better data coverage
                endpoints = [
                    f"{self.sc_api_base}/live",
                    f"{self.sc_api_base}/v1/live",
                    f"{self.sc_api_base}/stats/live"
                ]
                
                for endpoint in endpoints:
                    try:
                        async with temp_session.get(endpoint, headers=headers) as response:
                            if response.status == 200:
                                data = await response.json()
                                if data and 'data' in data:
                                    self.monitoring_stats['sc_api_success'] += 1
                                    logger.info(f"Successfully fetched from StarCitizen API endpoint: {endpoint}")
                                    return self.convert_sc_api_to_status_format(data)
                            else:
                                logger.debug(f"StarCitizen API endpoint {endpoint} returned {response.status}")
                    except Exception as endpoint_error:
                        logger.debug(f"Failed to fetch from {endpoint}: {endpoint_error}")
                        continue
                
                logger.warning("All StarCitizen API endpoints failed")
                return None
                
            except Exception as e:
                logger.error(f"Error fetching from StarCitizen API: {type(e).__name__}: {e}")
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
            
            logger.info(f"Found {len(all_configs)} guild configurations to check for updates channels")
            
            for config in all_configs:
                updates_channel_id = config.get('updates_channel_id')
                guild_id = config.get('guild_id')
                
                if updates_channel_id:
                    guild = self.bot.get_guild(guild_id)
                    if guild:
                        channel = guild.get_channel(updates_channel_id)
                        if channel:
                            guilds_with_updates.append({
                                'guild': guild,
                                'guild_name': guild.name,
                                'guild_id': guild_id,
                                'channel': channel,
                                'updates_channel_id': updates_channel_id,
                                'config': config
                            })
                            logger.info(f"Added guild '{guild.name}' ({guild_id}) with updates channel #{channel.name} ({updates_channel_id})")
                        else:
                            logger.warning(f"Could not find updates channel {updates_channel_id} in guild {guild.name} ({guild_id})")
                    else:
                        logger.warning(f"Could not find guild {guild_id} for updates channel {updates_channel_id}")
                else:
                    logger.debug(f"Guild {guild_id} has no updates_channel_id configured")
            
            logger.info(f"Found {len(guilds_with_updates)} guilds with valid updates channels")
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
        """Check for meaningful operational status changes and send updates only when services go down/up/degraded"""
        if not self.last_status_check:
            self.last_status_check = current_status
            return
        
        meaningful_changes = []
        for component_key, current_data in current_status.items():
            if component_key in self.last_status_check:
                last_status = self.last_status_check[component_key].get('status')
                current_status_val = current_data.get('status')
                
                # Only care about meaningful operational state changes
                if last_status != current_status_val and self.is_meaningful_change(last_status, current_status_val):
                    meaningful_changes.append({
                        'component': component_key,
                        'name': current_data.get('name'),
                        'old_status': last_status,
                        'new_status': current_status_val,
                        'old_display': self.get_status_display(last_status),
                        'new_display': self.get_status_display(current_status_val),
                        'updated_at': current_data.get('updated_at'),
                        'severity': self.get_change_severity(last_status, current_status_val)
                    })
        
        # Only send notifications for meaningful changes
        if meaningful_changes:
            await self.send_meaningful_status_change_update(guilds, meaningful_changes, current_status)
        
        self.last_status_check = current_status
    
    def is_meaningful_change(self, old_status: str, new_status: str) -> bool:
        """Determine if a status change is meaningful enough to notify users"""
        # Define operational health categories
        healthy_states = ['operational']
        degraded_states = ['degraded_performance', 'under_maintenance']
        problem_states = ['partial_outage', 'major_outage']
        
        def get_health_category(status):
            if status in healthy_states:
                return 'healthy'
            elif status in degraded_states:
                return 'degraded'
            elif status in problem_states:
                return 'problem'
            else:
                return 'unknown'
        
        old_category = get_health_category(old_status)
        new_category = get_health_category(new_status)
        
        # Only notify on transitions between different health categories
        return old_category != new_category
    
    def get_change_severity(self, old_status: str, new_status: str) -> str:
        """Get severity level of status change"""
        problem_states = ['partial_outage', 'major_outage']
        
        if new_status in problem_states:
            return 'critical'  # Service going down
        elif old_status in problem_states and new_status == 'operational':
            return 'resolved'  # Service recovering
        elif new_status == 'degraded_performance':
            return 'warning'   # Service degrading
        else:
            return 'info'      # Other changes
    
    async def send_meaningful_status_change_update(self, guilds: List[Dict], changes: List[Dict], current_status: Dict):
        """Send notifications only for meaningful operational status changes"""
        import discord
        
        try:
            # Group changes by severity
            critical_changes = [c for c in changes if c['severity'] == 'critical']
            resolved_changes = [c for c in changes if c['severity'] == 'resolved']
            warning_changes = [c for c in changes if c['severity'] == 'warning']
            
            # Determine overall notification color and title
            if critical_changes:
                color = 0xFF3B30  # Red
                title = "🚨 Star Citizen Service Alert"
                priority = "CRITICAL"
            elif warning_changes:
                color = 0xFF9500  # Orange
                title = "⚠️ Star Citizen Service Update"
                priority = "WARNING"
            elif resolved_changes:
                color = 0x34C759  # Green
                title = "✅ Star Citizen Service Recovered"
                priority = "RESOLVED"
            else:
                color = 0x007AFF  # Blue
                title = "ℹ️ Star Citizen Service Update"
                priority = "INFO"
            
            embed = discord.Embed(
                title=title,
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add changes by priority
            if critical_changes:
                critical_list = []
                for change in critical_changes:
                    critical_list.append(f"🔴 **{change['name']}**: {change['old_display']} → {change['new_display']}")
                embed.add_field(
                    name="🚨 Services Now Offline",
                    value="\n".join(critical_list),
                    inline=False
                )
            
            if warning_changes:
                warning_list = []
                for change in warning_changes:
                    warning_list.append(f"🟡 **{change['name']}**: {change['old_display']} → {change['new_display']}")
                embed.add_field(
                    name="⚠️ Services Now Degraded",
                    value="\n".join(warning_list),
                    inline=False
                )
            
            if resolved_changes:
                resolved_list = []
                for change in resolved_changes:
                    resolved_list.append(f"✅ **{change['name']}**: {change['old_display']} → {change['new_display']}")
                embed.add_field(
                    name="✅ Services Recovered",
                    value="\n".join(resolved_list),
                    inline=False
                )
            
            # Add monitoring info
            embed.add_field(
                name="Monitoring Info",
                value=f"Alert Priority: **{priority}** • Check #{self.check_count}",
                inline=False
            )
            
            embed.set_footer(text="Star Citizen Status Monitor • Operational Change Alert")
            
            # Send to all configured update channels
            sent_count = 0
            for guild_info in guilds:
                try:
                    channel_id = guild_info.get('updates_channel_id')
                    if not channel_id:
                        continue
                        
                    channel = self.bot.get_channel(channel_id)
                    if not channel:
                        logger.warning(f"Could not find updates channel {channel_id} in guild {guild_info.get('guild_name', 'Unknown')}")
                        continue
                        
                    # Check permissions
                    if hasattr(channel, 'permissions_for'):
                        bot_permissions = channel.permissions_for(channel.guild.me)
                        if not bot_permissions.send_messages:
                            logger.warning(f"No permission to send messages in updates channel {channel_id}")
                            continue
                    
                    await channel.send(embed=embed)
                    sent_count += 1
                    logger.info(f"Sent meaningful status change alert to updates channel #{channel.name} in {guild_info.get('guild_name', 'Unknown Guild')}")
                    
                except Exception as e:
                    channel_id = guild_info.get('updates_channel_id', 'Unknown')
                    logger.error(f"Failed to send status change alert to updates channel {channel_id}: {e}")
            
            if sent_count > 0:
                logger.info(f"Meaningful status change alert sent to {sent_count}/{len(guilds)} update channels")
                
        except Exception as e:
            logger.error(f"Error sending meaningful status change update: {e}")
    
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
    
    async def send_forced_status_update(self, guilds: List[Dict], status_data: Dict):
        """Send forced status update to update channels (ignores throttling)"""
        try:
            if not guilds:
                return
            
            # Create comprehensive status embed
            embed = discord.Embed(
                title="🌐 Star Citizen Status Update",
                description="Regular monitoring update",
                color=0x00d4ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Parse component status
            components = status_data.get('components', [])
            component_status = self.parse_component_status(components)
            
            # Categorize services
            operational_services = []
            degraded_services = []
            down_services = []
            maintenance_services = []
            
            for service_name, service_data in component_status.items():
                status = service_data.get('status', 'unknown')
                display_name = service_data.get('name', service_name)
                
                if status == 'operational':
                    operational_services.append(display_name)
                elif status in ['degraded_performance']:
                    degraded_services.append(display_name)
                elif status in ['major_outage', 'partial_outage']:
                    down_services.append(display_name)
                elif status == 'under_maintenance':
                    maintenance_services.append(display_name)
            
            # Overall status summary
            if down_services:
                status_color = 0xFF3B30  # Red
                status_text = f"🔴 **{len(down_services)} service(s) offline**"
            elif degraded_services:
                status_color = 0xFF9500  # Orange
                status_text = f"🟡 **{len(degraded_services)} service(s) degraded**"
            elif maintenance_services:
                status_color = 0x007AFF  # Blue
                status_text = f"🔧 **{len(maintenance_services)} service(s) in maintenance**"
            else:
                status_color = 0x34C759  # Green
                total_services = len(operational_services)
                status_text = f"✅ **All {total_services} services operational**"
            
            embed.color = status_color
            embed.add_field(
                name="System Status",
                value=status_text,
                inline=False
            )
            
            # Service breakdown if there are issues
            if down_services or degraded_services or maintenance_services:
                status_lines = []
                
                if down_services:
                    status_lines.append(f"🔴 **Offline:** {', '.join(down_services)}")
                
                if degraded_services:
                    status_lines.append(f"🟡 **Degraded:** {', '.join(degraded_services)}")
                
                if maintenance_services:
                    status_lines.append(f"🔧 **Maintenance:** {', '.join(maintenance_services)}")
                
                if operational_services:
                    status_lines.append(f"✅ **Operational:** {len(operational_services)} services")
                
                embed.add_field(
                    name="Service Details",
                    value="\n".join(status_lines),
                    inline=False
                )
            
            # Add monitoring info
            embed.add_field(
                name="Monitoring Info",
                value=f"Check #{self.check_count} • Last update: <t:{int(time.time())}:R>",
                inline=False
            )
            
            embed.set_footer(text="Star Citizen Status Monitor • Forced Update")
            
            # Send to all configured update channels
            sent_count = 0
            for guild_info in guilds:
                try:
                    channel_id = guild_info.get('updates_channel_id')
                    if not channel_id:
                        continue
                        
                    channel = self.bot.get_channel(channel_id)
                    if not channel:
                        logger.warning(f"Could not find updates channel {channel_id} in guild {guild_info.get('guild_name', 'Unknown')}")
                        continue
                        
                    # Check permissions
                    if hasattr(channel, 'permissions_for'):
                        bot_permissions = channel.permissions_for(channel.guild.me)
                        if not bot_permissions.send_messages:
                            logger.warning(f"No permission to send messages in updates channel {channel_id}")
                            continue
                    
                    await channel.send(embed=embed)
                    sent_count += 1
                    logger.info(f"Sent forced status update to updates channel #{channel.name} in {guild_info.get('guild_name', 'Unknown Guild')}")
                    
                except Exception as e:
                    channel_id = guild_info.get('updates_channel_id', 'Unknown')
                    logger.error(f"Failed to send forced update to updates channel {channel_id}: {e}")
            
            if sent_count > 0:
                logger.info(f"Forced status update sent to {sent_count}/{len(guilds)} update channels")
                
        except Exception as e:
            logger.error(f"Error sending forced status update: {e}")
    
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
        """Send ZephyrBot-style status summary to channels"""
        import discord
        
        try:
            status_data = await self.fetch_status_data()
            if not status_data:
                logger.warning("No status data available for summary")
                return
            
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
                description = f"**{len(operational_services)}** services running normally"
            
            # Create enhanced embed with Star Citizen branding
            embed = discord.Embed(
                title=f"{status_indicator} Star Citizen Status",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add Star Citizen logo as thumbnail
            embed.set_thumbnail(url="https://robertsspaceindustries.com/rsi/static/images/SC_logo_clear_bg.png")
            
            # Compact main status display
            if down_services or degraded_services or maintenance_services:
                status_summary = f"**{main_title}**\n{description}"
            else:
                # Fix the "0 services running normally" issue
                total_services = len(operational_services)
                status_summary = f"**{main_title}**\nAll {total_services} services operational"
            
            embed.add_field(
                name="🌐 System Status",
                value=status_summary,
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
            
            # Latest incidents and announcements - comprehensive information
            incidents = status_data.get('incidents', [])
            
            # Show both active and recent resolved incidents (last 24 hours)
            from datetime import timedelta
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
                    resolved_time = self.parse_timestamp(resolved_at)
                    if resolved_time and resolved_time >= recent_cutoff:
                        is_recent_resolved = True
                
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
                        timestamp = self.parse_timestamp(created_at)
                        if timestamp:
                            if resolved_at:
                                resolved_timestamp = self.parse_timestamp(resolved_at)
                                if resolved_timestamp:
                                    time_info = f"*Resolved <t:{int(resolved_timestamp.timestamp())}:R>*"
                            else:
                                time_info = f"*Started <t:{int(timestamp.timestamp())}:R>*"
                    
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
            
            # Scheduled maintenance with clean formatting
            maintenances = status_data.get('scheduled_maintenances', [])
            upcoming_maintenances = [m for m in maintenances if m.get('status') in ['scheduled', 'in_progress']]
            
            if upcoming_maintenances:
                maintenance_list = []
                for maintenance in upcoming_maintenances[:2]:
                    name = maintenance.get('name', 'Scheduled Maintenance')
                    status = maintenance.get('status', 'scheduled')
                    scheduled_for = maintenance.get('scheduled_for')
                    scheduled_until = maintenance.get('scheduled_until')
                    
                    status_indicators = {
                        'scheduled': '📅 **SCHEDULED**',
                        'in_progress': '🔧 **IN PROGRESS**',
                        'verifying': '✅ **VERIFYING**'
                    }
                    status_text = status_indicators.get(status, '📋 **PLANNED**')
                    
                    # Time information
                    time_info = ""
                    if scheduled_for:
                        start_time = self.parse_timestamp(scheduled_for)
                        if start_time:
                            time_info = f"\n*<t:{int(start_time.timestamp())}:F>*"
                    
                    maintenance_list.append(f"{status_text}\n```\n{name}\n```{time_info}")
                
                embed.add_field(
                    name="🔧 **MAINTENANCE SCHEDULE**",
                    value="\n\n".join(maintenance_list),
                    inline=False
                )
            
            # Add footer with branding and status page link
            embed.set_footer(
                text="Star Citizen Status Monitor • status.robertsspaceindustries.com",
                icon_url="https://robertsspaceindustries.com/favicon.ico"
            )
            
            # Send to all configured channels
            for guild_data in guilds:
                try:
                    await guild_data['channel'].send(embed=embed)
                    logger.info(f"Sent status summary to {guild_data['guild'].name}")
                except Exception as e:
                    logger.error(f"Failed to send status summary to {guild_data['guild'].name}: {e}")
                    
        except Exception as e:
            logger.error(f"Error creating status summary: {type(e).__name__}: {e}")
    
    async def create_status_embed(self, guild_id: int = None) -> Optional['discord.Embed']:
        """Create ZephyrBot-style status embed for manual requests"""
        try:
            import discord
            
            # Get verified status data
            status_data = await self.fetch_status_data()
            if not status_data:
                logger.warning("No valid status data available for embed")
                return None
            
            components = status_data.get('components', [])
            if not components:
                logger.warning("No components found in status data")
                return None
                
            component_status = self.parse_component_status(components)
            
            # Categorize services for ZephyrBot-style display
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
            
            # Determine overall status and styling
            if down_services:
                color = 0xFF3B30
                status_indicator = "🔴"
                main_title = "SERVICE OUTAGE"
                description = f"**{len(down_services)}** service{'s' if len(down_services) != 1 else ''} experiencing issues"
            elif degraded_services:
                color = 0xFF9500
                status_indicator = "🟡"
                main_title = "DEGRADED PERFORMANCE"
                description = f"**{len(degraded_services)}** service{'s' if len(degraded_services) != 1 else ''} running slowly"
            elif maintenance_services:
                color = 0x007AFF
                status_indicator = "🔧"
                main_title = "MAINTENANCE MODE"
                description = f"**{len(maintenance_services)}** service{'s' if len(maintenance_services) != 1 else ''} under maintenance"
            else:
                color = 0x34C759
                status_indicator = "🟢"
                main_title = "ALL SYSTEMS OPERATIONAL"
                description = f"**{len(operational_services)}** services running normally"
            
            # Create enhanced embed with Star Citizen branding
            embed = discord.Embed(
                title=f"{status_indicator} Star Citizen Status",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add Star Citizen logo as thumbnail
            embed.set_thumbnail(url="https://robertsspaceindustries.com/rsi/static/images/SC_logo_clear_bg.png")
            
            # Compact main status display
            if down_services or degraded_services or maintenance_services:
                status_summary = f"**{main_title}**\n{description}"
            else:
                # Fix the "0 services running normally" issue
                total_services = len(operational_services)
                status_summary = f"**{main_title}**\nAll {total_services} services operational"
            
            embed.add_field(
                name="🌐 System Status",
                value=status_summary,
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
            
            # Add footer and timestamp
            embed.timestamp = datetime.now(timezone.utc)
            footer_text = "Star Citizen Status Monitor"
            if guild_id:
                guild_config = self.guild_config_db.get_guild_config(guild_id)
                if guild_config and guild_config.get('organization'):
                    org_name = guild_config['organization'].upper()
                    footer_text = f"Star Citizen Status • {org_name}"
            
            embed.set_footer(text=footer_text)
            return embed
            
        except Exception as e:
            logger.error(f"Error creating status embed: {type(e).__name__}: {e}")
            return None
    
    async def create_enhanced_status_embed(self, guild_id: int, status_data: Dict) -> Optional['discord.Embed']:
        """Create enhanced status embed with comprehensive Star Citizen data"""
        try:
            import discord
            
            # Parse component status
            components = status_data.get('components', [])
            component_status = self.parse_component_status(components)
            
            # Categorize services
            operational_services = []
            degraded_services = []
            down_services = []
            maintenance_services = []
            
            for service_name, service_data in component_status.items():
                status = service_data.get('status', 'unknown')
                if status == 'operational':
                    operational_services.append(service_name)
                elif status in ['degraded_performance', 'partial_outage']:
                    degraded_services.append(service_name)
                elif status in ['major_outage', 'partial_outage']:
                    down_services.append(service_name)
                elif status == 'under_maintenance':
                    maintenance_services.append(service_name)
            
            # Determine overall health
            if down_services:
                color = 0xFF3B30
                status_indicator = "🔴"
                main_title = "SERVICE OUTAGE"
                description = f"**{len(down_services)}** service{'s' if len(down_services) != 1 else ''} experiencing issues"
            elif degraded_services:
                color = 0xFF9500
                status_indicator = "🟡"
                main_title = "DEGRADED PERFORMANCE"
                description = f"**{len(degraded_services)}** service{'s' if len(degraded_services) != 1 else ''} running slowly"
            elif maintenance_services:
                color = 0x007AFF
                status_indicator = "🔧"
                main_title = "MAINTENANCE MODE"
                description = f"**{len(maintenance_services)}** service{'s' if len(maintenance_services) != 1 else ''} under maintenance"
            else:
                color = 0x34C759
                status_indicator = "🟢"
                main_title = "ALL SYSTEMS OPERATIONAL"
                total_services = len(operational_services)
                description = f"All **{total_services}** services running normally"
            
            embed = discord.Embed(
                title=f"{status_indicator} Star Citizen Status Report",
                description=f"**{main_title}**\n{description}",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add Star Citizen thumbnail
            embed.set_thumbnail(url="https://robertsspaceindustries.com/rsi/static/images/SC_logo_clear_bg.png")
            
            # Service breakdown with detailed status
            if down_services or degraded_services or maintenance_services:
                status_lines = []
                
                if down_services:
                    status_lines.append(f"🔴 **Offline:** {', '.join(down_services[:3])}")
                    if len(down_services) > 3:
                        status_lines.append(f"   *+{len(down_services)-3} more services*")
                
                if degraded_services:
                    status_lines.append(f"🟡 **Degraded:** {', '.join(degraded_services[:3])}")
                    if len(degraded_services) > 3:
                        status_lines.append(f"   *+{len(degraded_services)-3} more services*")
                
                if maintenance_services:
                    status_lines.append(f"🔧 **Maintenance:** {', '.join(maintenance_services[:2])}")
                
                if operational_services:
                    status_lines.append(f"🟢 **Online:** {len(operational_services)} services")
                
                embed.add_field(
                    name="📊 Service Status Overview",
                    value="\n".join(status_lines),
                    inline=False
                )
            
            # Add recent incidents
            incidents = status_data.get('incidents', [])
            if incidents:
                incident_info = []
                for incident in incidents[:2]:
                    name = incident.get('name', 'Unknown Incident')
                    status = incident.get('status', 'investigating')
                    impact = incident.get('impact', 'minor')
                    created_at = incident.get('created_at')
                    
                    impact_emoji = {
                        'critical': '🔴',
                        'major': '🟠', 
                        'minor': '🟡',
                        'none': '🔵'
                    }.get(impact.lower(), '⚪')
                    
                    status_text = status.replace('_', ' ').title()
                    incident_line = f"{impact_emoji} **{name}**\n`{status_text} • {impact.title()} Impact`"
                    
                    if created_at:
                        timestamp = self.parse_timestamp(created_at)
                        if timestamp:
                            incident_line += f"\n*<t:{int(timestamp.timestamp())}:R>*"
                    
                    incident_info.append(incident_line)
                
                embed.add_field(
                    name="📢 Recent Incidents",
                    value="\n\n".join(incident_info),
                    inline=False
                )
            
            # Add maintenance schedule
            maintenances = status_data.get('scheduled_maintenances', [])
            upcoming = [m for m in maintenances if m.get('status') in ['scheduled', 'in_progress']]
            
            if upcoming:
                maintenance_info = []
                for maintenance in upcoming[:2]:
                    name = maintenance.get('name', 'Scheduled Maintenance')
                    status = maintenance.get('status', 'scheduled')
                    scheduled_for = maintenance.get('scheduled_for')
                    
                    status_emoji = '📅' if status == 'scheduled' else '🔧'
                    maintenance_line = f"{status_emoji} **{name}**"
                    
                    if scheduled_for:
                        start_time = self.parse_timestamp(scheduled_for)
                        if start_time:
                            maintenance_line += f"\n*<t:{int(start_time.timestamp())}:F>*"
                    
                    maintenance_info.append(maintenance_line)
                
                embed.add_field(
                    name="🔧 Scheduled Maintenance",
                    value="\n\n".join(maintenance_info),
                    inline=False
                )
            
            embed.set_footer(text="Star Citizen Status Monitor • Real-time data from RSI")
            
            return embed
            
        except Exception as e:
            logger.error(f"Error creating enhanced status embed: {e}")
            return None
    
    async def get_api_status_info(self) -> str:
        """Get current API status information with real-time checks"""
        try:
            api_sources = []
            
            # Check RSI API status with proper headers
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
                timeout = aiohttp.ClientTimeout(total=8)
                async with self.session.get(self.api_url, headers=headers, timeout=timeout) as response:
                    if response.status == 200:
                        data = await response.json()
                        if 'page' in data and 'components' in data:
                            api_sources.append("🟢 **RSI Status API** - Active & Valid")
                        else:
                            api_sources.append("🟡 **RSI Status API** - Connected (Invalid Data)")
                    elif response.status == 403:
                        api_sources.append("🟡 **RSI Status API** - Rate Limited (Using Fallback)")
                    else:
                        api_sources.append(f"🔴 **RSI Status API** - Error ({response.status})")
            except Exception as e:
                api_sources.append("🔴 **RSI Status API** - Connection Failed")
            
            # Check StarCitizen API status
            if self.sc_api_key:
                try:
                    headers = {
                        'Authorization': f'Bearer {self.sc_api_key}',
                        'User-Agent': 'Discord Bot Status Monitor'
                    }
                    timeout = aiohttp.ClientTimeout(total=8)
                    async with self.session.get(self.sc_live_endpoint, headers=headers, timeout=timeout) as response:
                        if response.status == 200:
                            data = await response.json()
                            if 'data' in data:
                                api_sources.append("🟢 **StarCitizen-API** - Active & Authenticated")
                            else:
                                api_sources.append("🟡 **StarCitizen-API** - Connected (No Data)")
                        elif response.status == 401:
                            api_sources.append("🔴 **StarCitizen-API** - Invalid Key")
                        else:
                            api_sources.append(f"🟡 **StarCitizen-API** - Limited ({response.status})")
                except Exception as e:
                    api_sources.append("🔴 **StarCitizen-API** - Connection Failed")
            else:
                api_sources.append("⚪ **StarCitizen-API** - No Key Configured")
            
            # Check web scraping fallback
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
                timeout = aiohttp.ClientTimeout(total=8)
                async with self.session.get(self.status_url, headers=headers, timeout=timeout) as response:
                    if response.status == 200:
                        text = await response.text()
                        if 'status-page' in text or 'statuspage' in text:
                            api_sources.append("🟢 **Web Scraping** - Available")
                        else:
                            api_sources.append("🟡 **Web Scraping** - Limited")
                    else:
                        api_sources.append(f"🔴 **Web Scraping** - Error ({response.status})")
            except Exception as e:
                api_sources.append("🔴 **Web Scraping** - Failed")
            
            # Add data source summary
            active_sources = len([s for s in api_sources if s.startswith("🟢")])
            total_sources = len(api_sources)
            
            api_sources.append(f"\n📊 **Active Sources:** {active_sources}/{total_sources}")
            
            return "\n".join(api_sources)
            
        except Exception as e:
            logger.error(f"Error getting API status: {e}")
            return "❓ **API Status Check Failed**"
    
    async def api_health_monitor(self):
        """Monitor API health every 5 minutes and send lifecycle notifications"""
        logger.info("Starting API health monitoring (every 5 minutes)")
        
        while self.running:
            try:
                await asyncio.sleep(300)  # 5 minutes
                if not self.running:
                    break
                    
                self.heartbeat_count += 1
                self.monitoring_stats['api_health_checks'] += 1
                
                # Perform comprehensive API health check
                api_status = await self.perform_comprehensive_api_check()
                
                # Send heartbeat every 6 checks (30 minutes)
                if self.heartbeat_count % 6 == 0:
                    await self.send_heartbeat_to_lifecycle_channels(api_status)
                
                # Check for status changes and send alerts if needed
                await self.check_api_status_changes(api_status)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in API health monitoring: {e}")
                await self.send_error_to_lifecycle_channels(f"API health monitoring error: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    async def perform_comprehensive_api_check(self) -> Dict:
        """Perform comprehensive API health check and return detailed status"""
        api_status = {
            'timestamp': datetime.utcnow().isoformat(),
            'rsi_api': {'status': 'unknown', 'response_time': None, 'error': None},
            'sc_api': {'status': 'unknown', 'response_time': None, 'error': None},
            'web_scraping': {'status': 'unknown', 'response_time': None, 'error': None},
            'overall_health': 'unknown'
        }
        
        # Check RSI API
        start_time = time.time()
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            timeout = aiohttp.ClientTimeout(total=10)
            async with self.session.get(self.api_url, headers=headers, timeout=timeout) as response:
                response_time = time.time() - start_time
                if response.status == 200:
                    data = await response.json()
                    if 'page' in data and 'components' in data:
                        api_status['rsi_api'] = {'status': 'operational', 'response_time': response_time, 'error': None}
                    else:
                        api_status['rsi_api'] = {'status': 'degraded', 'response_time': response_time, 'error': 'Invalid data format'}
                elif response.status == 403:
                    api_status['rsi_api'] = {'status': 'rate_limited', 'response_time': response_time, 'error': 'Rate limited (403)'}
                else:
                    api_status['rsi_api'] = {'status': 'error', 'response_time': response_time, 'error': f'HTTP {response.status}'}
        except Exception as e:
            response_time = time.time() - start_time
            api_status['rsi_api'] = {'status': 'failed', 'response_time': response_time, 'error': str(e)}
        
        # Check StarCitizen API
        if self.sc_api_key:
            start_time = time.time()
            try:
                headers = {
                    'Authorization': f'Bearer {self.sc_api_key}',
                    'User-Agent': 'Discord Bot Status Monitor'
                }
                timeout = aiohttp.ClientTimeout(total=10)
                async with self.session.get(self.sc_live_endpoint, headers=headers, timeout=timeout) as response:
                    response_time = time.time() - start_time
                    if response.status == 200:
                        data = await response.json()
                        if 'data' in data:
                            api_status['sc_api'] = {'status': 'operational', 'response_time': response_time, 'error': None}
                        else:
                            api_status['sc_api'] = {'status': 'degraded', 'response_time': response_time, 'error': 'No data field'}
                    elif response.status == 401:
                        api_status['sc_api'] = {'status': 'auth_failed', 'response_time': response_time, 'error': 'Invalid API key'}
                    else:
                        api_status['sc_api'] = {'status': 'error', 'response_time': response_time, 'error': f'HTTP {response.status}'}
            except Exception as e:
                response_time = time.time() - start_time
                api_status['sc_api'] = {'status': 'failed', 'response_time': response_time, 'error': str(e)}
        else:
            api_status['sc_api'] = {'status': 'not_configured', 'response_time': None, 'error': 'No API key'}
        
        # Check web scraping fallback
        start_time = time.time()
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            timeout = aiohttp.ClientTimeout(total=10)
            async with self.session.get(self.status_url, headers=headers, timeout=timeout) as response:
                response_time = time.time() - start_time
                if response.status == 200:
                    text = await response.text()
                    if 'status-page' in text or 'statuspage' in text:
                        api_status['web_scraping'] = {'status': 'operational', 'response_time': response_time, 'error': None}
                    else:
                        api_status['web_scraping'] = {'status': 'degraded', 'response_time': response_time, 'error': 'Limited content'}
                else:
                    api_status['web_scraping'] = {'status': 'error', 'response_time': response_time, 'error': f'HTTP {response.status}'}
        except Exception as e:
            response_time = time.time() - start_time
            api_status['web_scraping'] = {'status': 'failed', 'response_time': response_time, 'error': str(e)}
        
        # Determine overall health
        operational_count = sum(1 for source in ['rsi_api', 'sc_api', 'web_scraping'] 
                               if api_status[source]['status'] == 'operational')
        
        if operational_count >= 2:
            api_status['overall_health'] = 'healthy'
        elif operational_count >= 1:
            api_status['overall_health'] = 'degraded'
        else:
            api_status['overall_health'] = 'critical'
        
        return api_status
    
    async def send_heartbeat_to_lifecycle_channels(self, api_status: Dict):
        """Send heartbeat notification to lifecycle channels"""
        try:
            self.monitoring_stats['heartbeat_sent'] += 1
            
            # Get lifecycle channels
            lifecycle_channels = await self.get_all_lifecycle_channels()
            if not lifecycle_channels:
                return
            
            # Create heartbeat embed
            embed = discord.Embed(
                title="💓 Star Citizen API Health Heartbeat",
                color=0x00d4ff,
                timestamp=datetime.utcnow()
            )
            
            # Add overall health status
            health_emoji = {
                'healthy': '🟢',
                'degraded': '🟡', 
                'critical': '🔴'
            }
            embed.add_field(
                name="Overall System Health",
                value=f"{health_emoji.get(api_status['overall_health'], '❓')} **{api_status['overall_health'].title()}**",
                inline=False
            )
            
            # Add detailed API status
            api_details = []
            for api_name, api_info in api_status.items():
                if api_name in ['rsi_api', 'sc_api', 'web_scraping']:
                    status_emoji = {
                        'operational': '🟢',
                        'degraded': '🟡',
                        'rate_limited': '🟡',
                        'error': '🔴',
                        'failed': '🔴',
                        'auth_failed': '🔴',
                        'not_configured': '⚪'
                    }
                    
                    api_display_name = {
                        'rsi_api': 'RSI Status API',
                        'sc_api': 'StarCitizen-API',
                        'web_scraping': 'Web Scraping'
                    }
                    
                    emoji = status_emoji.get(api_info['status'], '❓')
                    status_text = api_info['status'].replace('_', ' ').title()
                    
                    if api_info['response_time']:
                        response_time = f" ({api_info['response_time']:.2f}s)"
                    else:
                        response_time = ""
                    
                    api_details.append(f"{emoji} **{api_display_name[api_name]}**: {status_text}{response_time}")
            
            embed.add_field(
                name="Data Sources Status",
                value="\n".join(api_details),
                inline=False
            )
            
            # Add monitoring statistics
            embed.add_field(
                name="Monitoring Statistics",
                value=f"```yaml\nHealth Checks: {self.monitoring_stats['api_health_checks']}\nHeartbeats Sent: {self.monitoring_stats['heartbeat_sent']}\nUptime Checks: {self.check_count}\nSuccess Rate: {(self.success_count/max(self.check_count, 1)*100):.1f}%```",
                inline=False
            )
            
            embed.set_footer(text="API Health Monitor • Next heartbeat in 30 minutes")
            
            # Send to all lifecycle channels
            sent_count = 0
            for channel_info in lifecycle_channels:
                try:
                    channel = self.bot.get_channel(channel_info['lifecycle_channel_id'])
                    if channel:
                        await channel.send(embed=embed)
                        sent_count += 1
                        logger.info(f"Sent API health heartbeat to lifecycle channel in {channel_info['guild_name']}")
                except Exception as e:
                    logger.error(f"Failed to send heartbeat to lifecycle channel {channel_info['lifecycle_channel_id']}: {e}")
            
            logger.info(f"API health heartbeat sent to {sent_count}/{len(lifecycle_channels)} lifecycle channels")
            
        except Exception as e:
            logger.error(f"Error sending heartbeat to lifecycle channels: {e}")
    
    async def send_error_to_lifecycle_channels(self, error_message: str):
        """Send error notification to lifecycle channels"""
        try:
            # Get lifecycle channels
            lifecycle_channels = await self.get_all_lifecycle_channels()
            if not lifecycle_channels:
                return
            
            # Create error embed
            embed = discord.Embed(
                title="⚠️ Star Citizen Monitoring Error",
                description=f"```{error_message}```",
                color=0xff6b6b,
                timestamp=datetime.utcnow()
            )
            
            embed.add_field(
                name="Error Details",
                value="An error occurred in the Star Citizen status monitoring system. The system will attempt to recover automatically.",
                inline=False
            )
            
            embed.set_footer(text="Error Notification • Monitoring System")
            
            # Send to all lifecycle channels
            sent_count = 0
            for channel_info in lifecycle_channels:
                try:
                    channel = self.bot.get_channel(channel_info['lifecycle_channel_id'])
                    if channel:
                        await channel.send(embed=embed)
                        sent_count += 1
                        logger.info(f"Sent error notification to lifecycle channel in {channel_info['guild_name']}")
                except Exception as e:
                    logger.error(f"Failed to send error to lifecycle channel {channel_info['lifecycle_channel_id']}: {e}")
            
            logger.info(f"Error notification sent to {sent_count}/{len(lifecycle_channels)} lifecycle channels")
            
        except Exception as e:
            logger.error(f"Error sending error notification to lifecycle channels: {e}")
    
    async def check_api_status_changes(self, current_status: Dict):
        """Check for significant API status changes and alert if needed"""
        try:
            # Compare with last known status
            if self.last_api_status:
                changes = []
                
                for api_name in ['rsi_api', 'sc_api', 'web_scraping']:
                    old_status = self.last_api_status.get(api_name, {}).get('status', 'unknown')
                    new_status = current_status.get(api_name, {}).get('status', 'unknown')
                    
                    if old_status != new_status:
                        api_display_name = {
                            'rsi_api': 'RSI Status API',
                            'sc_api': 'StarCitizen-API', 
                            'web_scraping': 'Web Scraping'
                        }
                        changes.append({
                            'api': api_display_name[api_name],
                            'old_status': old_status,
                            'new_status': new_status
                        })
                
                # Send alert if there are significant changes
                if changes:
                    await self.send_status_change_alert(changes, current_status)
            
            # Update last known status
            self.last_api_status = current_status.copy()
            
        except Exception as e:
            logger.error(f"Error checking API status changes: {e}")
    
    async def send_status_change_alert(self, changes: List[Dict], current_status: Dict):
        """Send alert for API status changes to lifecycle channels"""
        try:
            # Get lifecycle channels
            lifecycle_channels = await self.get_all_lifecycle_channels()
            if not lifecycle_channels:
                return
            
            # Determine alert color based on severity
            critical_changes = any(change['new_status'] in ['failed', 'error', 'critical'] for change in changes)
            warning_changes = any(change['new_status'] in ['degraded', 'rate_limited'] for change in changes)
            
            if critical_changes:
                color = 0xff6b6b  # Red
                title = "🚨 Critical API Status Change Alert"
            elif warning_changes:
                color = 0xffa500  # Orange
                title = "⚠️ API Status Change Alert"
            else:
                color = 0x00d4ff  # Blue
                title = "📊 API Status Change Notification"
            
            embed = discord.Embed(
                title=title,
                color=color,
                timestamp=datetime.utcnow()
            )
            
            # Add change details
            change_text = []
            for change in changes:
                old_emoji = {'operational': '🟢', 'degraded': '🟡', 'failed': '🔴', 'error': '🔴'}.get(change['old_status'], '❓')
                new_emoji = {'operational': '🟢', 'degraded': '🟡', 'failed': '🔴', 'error': '🔴'}.get(change['new_status'], '❓')
                
                change_text.append(f"**{change['api']}**: {old_emoji} {change['old_status'].title()} → {new_emoji} {change['new_status'].title()}")
            
            embed.add_field(
                name="Status Changes Detected",
                value="\n".join(change_text),
                inline=False
            )
            
            # Add current overall health
            health_emoji = {'healthy': '🟢', 'degraded': '🟡', 'critical': '🔴'}
            embed.add_field(
                name="Current System Health",
                value=f"{health_emoji.get(current_status['overall_health'], '❓')} **{current_status['overall_health'].title()}**",
                inline=False
            )
            
            embed.set_footer(text="Status Change Alert • API Health Monitor")
            
            # Send to all lifecycle channels
            sent_count = 0
            for channel_info in lifecycle_channels:
                try:
                    channel = self.bot.get_channel(channel_info['lifecycle_channel_id'])
                    if channel:
                        await channel.send(embed=embed)
                        sent_count += 1
                        logger.info(f"Sent status change alert to lifecycle channel in {channel_info['guild_name']}")
                except Exception as e:
                    logger.error(f"Failed to send alert to lifecycle channel {channel_info['lifecycle_channel_id']}: {e}")
            
            logger.info(f"Status change alert sent to {sent_count}/{len(lifecycle_channels)} lifecycle channels")
            
        except Exception as e:
            logger.error(f"Error sending status change alert: {e}")
    
    def get_status_summary(self, status_data: Dict) -> str:
        """Get a summary of current status for comparison"""
        try:
            components = status_data.get('components', [])
            component_status = self.parse_component_status(components)
            
            # Count services by status
            operational = degraded = down = maintenance = 0
            for _, data in component_status.items():
                status = data.get('status', 'unknown')
                if status == 'operational':
                    operational += 1
                elif status == 'degraded_performance':
                    degraded += 1
                elif status in ['major_outage', 'partial_outage']:
                    down += 1
                elif status == 'under_maintenance':
                    maintenance += 1
            
            # Get overall indicator
            page_indicator = status_data.get('page', {}).get('indicator', 'unknown')
            
            return f"{page_indicator}:{operational}:{degraded}:{down}:{maintenance}"
        except:
            return "unknown:0:0:0:0"

    async def get_all_lifecycle_channels(self) -> List[Dict]:
        """Get all configured lifecycle channels across all guilds"""
        try:
            if hasattr(self.guild_config_db, 'get_all_lifecycle_channels'):
                result = self.guild_config_db.get_all_lifecycle_channels()
                if asyncio.iscoroutine(result):
                    return await result
                else:
                    return result
            else:
                logger.warning("Guild config database doesn't have get_all_lifecycle_channels method")
                return []
        except Exception as e:
            logger.error(f"Error getting lifecycle channels: {e}")
            return []
    
    async def send_monitoring_status_embed(self, guilds: List[Dict], status_data: Dict):
        """Send comprehensive monitoring status embed to update channels"""
        try:
            if not guilds:
                return
            
            # Check if status has meaningfully changed
            current_status_summary = self.get_status_summary(status_data)
            if self.last_status_state == current_status_summary:
                logger.debug("No meaningful status change - skipping embed")
                return
            
            # Only send if enough time has passed or there's a real change
            current_time = time.time()
            if current_time - self.last_monitoring_embed_time < self.status_change_threshold:
                if self.last_status_state is not None:
                    logger.debug("Throttling monitoring status embed - no significant change")
                    return
            
            self.last_monitoring_embed_time = current_time
            self.last_status_state = current_status_summary
            
            # Create comprehensive status embed
            embed = discord.Embed(
                title="🛡️ Star Citizen Status Monitor Update",
                color=0x00d4ff,
                timestamp=datetime.utcnow()
            )
            
            # Add overall status - check multiple data sources
            page_status = status_data.get('page', {}).get('status_indicator', 'unknown')
            
            # If page status is unknown, check component statuses to determine overall health
            if page_status == 'unknown':
                components = status_data.get('components', [])
                if components:
                    operational_count = sum(1 for comp in components if comp.get('status') == 'operational')
                    total_count = len(components)
                    
                    if operational_count == total_count:
                        page_status = 'none'  # All operational
                    elif operational_count > total_count * 0.7:
                        page_status = 'minor'  # Most operational
                    else:
                        page_status = 'major'  # Many issues
                else:
                    page_status = 'none'  # Default to operational if no component data
            
            status_emoji = {
                'none': '🟢',
                'minor': '🟡',
                'major': '🔴',
                'critical': '🔴',
                'unknown': '❓'
            }
            
            status_text = page_status.title() if page_status not in ['none', 'unknown'] else ('Operational' if page_status == 'none' else 'Unknown')
            
            embed.add_field(
                name="🌐 Overall Star Citizen Status",
                value=f"{status_emoji.get(page_status, '❓')} **{status_text}**",
                inline=False
            )
            
            # Add component status
            components = status_data.get('components', [])
            if components:
                component_status = self.parse_component_status(components)
                service_groups = {
                    'Platform Services': ['Platform', 'API', 'Launcher'],
                    'Game Services': ['Universe', 'Electronic Access', 'Arena Commander'],
                    'Web Services': ['Website', 'Spectrum', 'Issue Council']
                }
                
                for group_name, keywords in service_groups.items():
                    group_services = []
                    for comp_name, comp_data in component_status.items():
                        if any(keyword.lower() in comp_name.lower() for keyword in keywords):
                            status_text = self.get_status_display(comp_data['status'])
                            group_services.append(f"{status_text} {comp_name}")
                    
                    if group_services:
                        embed.add_field(
                            name=f"🔧 {group_name}",
                            value="\n".join(group_services[:5]),  # Limit to 5 services per group
                            inline=True
                        )
            
            # Add API status information
            api_status = await self.get_api_status_info()
            embed.add_field(
                name="🔌 Data Sources",
                value=api_status,
                inline=False
            )
            
            # Add monitoring statistics
            uptime_percentage = (self.success_count / max(self.check_count, 1)) * 100
            embed.add_field(
                name="📊 Monitoring Stats",
                value=f"```yaml\nChecks: {self.check_count}\nSuccess Rate: {uptime_percentage:.1f}%\nLast Check: {datetime.utcnow().strftime('%H:%M:%S UTC')}```",
                inline=False
            )
            
            embed.set_footer(
                text="🛡️ Powered by RSI Status API • Next check in 2 minutes",
                icon_url="https://i.imgur.com/8qvl9Zy.png"
            )
            
            # Send to all configured update channels
            sent_count = 0
            for guild_info in guilds:
                try:
                    # Check if updates_channel_id exists and is valid
                    if 'updates_channel_id' not in guild_info or not guild_info['updates_channel_id']:
                        logger.warning(f"No updates_channel_id configured for guild {guild_info.get('guild_name', 'Unknown')}")
                        continue
                        
                    channel_id = guild_info['updates_channel_id']
                    channel = self.bot.get_channel(channel_id)
                    
                    if not channel:
                        logger.warning(f"Could not find updates channel {channel_id} in guild {guild_info.get('guild_name', 'Unknown')}")
                        continue
                        
                    # Check if bot has permissions to send messages
                    if hasattr(channel, 'permissions_for'):
                        bot_permissions = channel.permissions_for(channel.guild.me)
                        if not bot_permissions.send_messages:
                            logger.warning(f"No permission to send messages in updates channel {channel_id} ({guild_info.get('guild_name', 'Unknown')})")
                            continue
                    
                    await channel.send(embed=embed)
                    sent_count += 1
                    logger.info(f"Sent monitoring status embed to updates channel #{channel.name} in {guild_info.get('guild_name', 'Unknown Guild')}")
                    
                except Exception as e:
                    channel_id = guild_info.get('updates_channel_id', 'Unknown')
                    logger.error(f"Failed to send monitoring embed to updates channel {channel_id} in {guild_info.get('guild_name', 'Unknown')}: {e}")
            
            # Update last embed time after successful sends
            if sent_count > 0:
                self.last_monitoring_embed_time = current_time
                logger.info(f"Monitoring status embed sent to {sent_count}/{len(guilds)} update channels (throttled for 5 minutes)")
            else:
                logger.info(f"Monitoring status embed sent to {sent_count}/{len(guilds)} update channels")
            
        except Exception as e:
            logger.error(f"Error sending monitoring status embed: {e}")
    
    async def sc_api_outage_monitor(self):
        """Monitor StarCitizen-API.com every 2 minutes for outages"""
        try:
            logger.info("Starting StarCitizen-API outage monitoring (every 2 minutes)")
            
            while self.running:
                try:
                    # Check StarCitizen-API health
                    sc_api_start = time.time()
                    sc_api_data = await self.fetch_sc_api_data()
                    sc_api_response_time = (time.time() - sc_api_start) * 1000
                    
                    current_time = datetime.utcnow()
                    
                    if sc_api_data:
                        # API is working
                        status_msg = f"🟢 StarCitizen-API responding ({sc_api_response_time:.0f}ms)"
                        if self.last_sc_api_check != "operational":
                            # API came back online
                            await self.send_sc_api_status_change("🟢 StarCitizen-API Back Online", 
                                                               f"StarCitizen-API is now responding normally\nResponse time: {sc_api_response_time:.0f}ms")
                        self.last_sc_api_check = "operational"
                        logger.info(f"StarCitizen-API check: OK ({sc_api_response_time:.0f}ms)")
                    else:
                        # API is down
                        status_msg = f"🔴 StarCitizen-API not responding"
                        if self.last_sc_api_check != "down":
                            # API went down
                            await self.send_sc_api_status_change("🔴 StarCitizen-API Outage Detected", 
                                                               "StarCitizen-API is not responding to requests\nFalling back to RSI Status API and web scraping")
                        self.last_sc_api_check = "down"
                        logger.warning("StarCitizen-API check: FAILED - API not responding")
                    
                    # Update monitoring statistics
                    self.monitoring_stats['sc_api_attempts'] += 1
                    if sc_api_data:
                        self.monitoring_stats['sc_api_success'] += 1
                    
                except Exception as e:
                    logger.error(f"Error in StarCitizen-API monitoring: {e}")
                    if self.last_sc_api_check != "error":
                        await self.send_sc_api_status_change("⚠️ StarCitizen-API Monitoring Error", 
                                                           f"Error monitoring StarCitizen-API: {str(e)}")
                        self.last_sc_api_check = "error"
                
                # Wait 2 minutes before next check
                if self.running:
                    await asyncio.sleep(120)  # 2 minutes
                    
        except asyncio.CancelledError:
            logger.info("StarCitizen-API monitoring task cancelled")
        except Exception as e:
            logger.error(f"Fatal error in StarCitizen-API monitoring: {e}")
    
    async def send_sc_api_status_change(self, title: str, description: str):
        """Send StarCitizen-API status change notification to lifecycle channels"""
        try:
            lifecycle_channels = await self.get_all_lifecycle_channels()
            if not lifecycle_channels:
                return
            
            embed = discord.Embed(
                title=title,
                description=description,
                color=0x00d4ff if "Online" in title else 0xff6b6b,
                timestamp=datetime.utcnow()
            )
            
            embed.set_footer(
                text="🛡️ StarCitizen-API Monitor",
                icon_url="https://i.imgur.com/8qvl9Zy.png"
            )
            
            sent_count = 0
            for channel_info in lifecycle_channels:
                try:
                    channel = self.bot.get_channel(channel_info['lifecycle_channel_id'])
                    if channel:
                        await channel.send(embed=embed)
                        sent_count += 1
                except Exception as e:
                    logger.error(f"Failed to send SC API status to lifecycle channel {channel_info['lifecycle_channel_id']}: {e}")
            
            logger.info(f"Sent StarCitizen-API status notification to {sent_count}/{len(lifecycle_channels)} lifecycle channels")
            
        except Exception as e:
            logger.error(f"Error sending StarCitizen-API status notification: {e}")
    
    async def get_system_health_summary(self, status_data: Dict) -> str:
        """Get compact system health summary"""
        try:
            components = status_data.get('components', [])
            component_status = self.parse_component_status(components)
            
            operational = sum(1 for s in component_status.values() if s.get('status') == 'operational')
            degraded = sum(1 for s in component_status.values() if s.get('status') in ['degraded_performance', 'partial_outage'])
            down = sum(1 for s in component_status.values() if s.get('status') in ['major_outage'])
            maintenance = sum(1 for s in component_status.values() if s.get('status') == 'under_maintenance')
            
            total = len(component_status)
            
            # Recent incidents count
            incidents = status_data.get('incidents', [])
            active_incidents = len([i for i in incidents if i.get('status') not in ['resolved', 'postmortem']])
            
            # Upcoming maintenance count
            maintenances = status_data.get('scheduled_maintenances', [])
            upcoming_maintenance = len([m for m in maintenances if m.get('status') in ['scheduled', 'in_progress']])
            
            health_lines = []
            
            if total > 0:
                health_lines.append(f"🟢 **{operational}/{total}** services operational")
            
            if degraded > 0:
                health_lines.append(f"🟡 **{degraded}** degraded")
            
            if down > 0:
                health_lines.append(f"🔴 **{down}** offline")
            
            if maintenance > 0:
                health_lines.append(f"🔧 **{maintenance}** in maintenance")
            
            if active_incidents > 0:
                health_lines.append(f"📢 **{active_incidents}** active incident{'s' if active_incidents != 1 else ''}")
            
            if upcoming_maintenance > 0:
                health_lines.append(f"📅 **{upcoming_maintenance}** scheduled maintenance")
            
            return " • ".join(health_lines) if health_lines else "🟢 All systems operational"
            
        except Exception as e:
            logger.error(f"Error getting system health summary: {e}")
            return "❓ System health unknown"
    
    async def create_comprehensive_status_embed(self, guild_id: int, status_data: Dict) -> Optional['discord.Embed']:
        """Create comprehensive status embed with Platform, PU, Arena Commander details"""
        try:
            import discord
            
            # Parse component status
            components = status_data.get('components', [])
            component_status = self.parse_component_status(components)
            
            # Categorize key Star Citizen services
            platform_services = []
            pu_services = []
            ac_services = []
            general_services = []
            
            operational_count = 0
            degraded_count = 0
            down_count = 0
            maintenance_count = 0
            
            for service_name, service_data in component_status.items():
                status = service_data.get('status', 'unknown')
                service_lower = service_name.lower()
                
                # Count by status
                if status == 'operational':
                    operational_count += 1
                elif status in ['degraded_performance', 'partial_outage']:
                    degraded_count += 1
                elif status in ['major_outage']:
                    down_count += 1
                elif status == 'under_maintenance':
                    maintenance_count += 1
                
                # Categorize by service type
                if any(keyword in service_lower for keyword in ['platform', 'login', 'authentication', 'account']):
                    platform_services.append({'name': service_name, 'status': status})
                elif any(keyword in service_lower for keyword in ['universe', 'pu', 'persistent', 'game server']):
                    pu_services.append({'name': service_name, 'status': status})
                elif any(keyword in service_lower for keyword in ['arena', 'commander', 'ac', 'simulation']):
                    ac_services.append({'name': service_name, 'status': status})
                else:
                    general_services.append({'name': service_name, 'status': status})
            
            # Determine overall health
            total_services = len(component_status)
            if down_count > 0:
                color = 0xFF3B30
                status_indicator = "🔴"
                main_title = "SERVICE OUTAGE"
                description = f"**{down_count}** service{'s' if down_count != 1 else ''} offline"
            elif degraded_count > 0:
                color = 0xFF9500
                status_indicator = "🟡"
                main_title = "PERFORMANCE ISSUES"
                description = f"**{degraded_count}** service{'s' if degraded_count != 1 else ''} degraded"
            elif maintenance_count > 0:
                color = 0x007AFF
                status_indicator = "🔧"
                main_title = "MAINTENANCE ACTIVE"
                description = f"**{maintenance_count}** service{'s' if maintenance_count != 1 else ''} in maintenance"
            else:
                color = 0x34C759
                status_indicator = "🟢"
                main_title = "ALL SYSTEMS OPERATIONAL"
                description = f"All **{operational_count}** services online"
            
            embed = discord.Embed(
                title=f"{status_indicator} Star Citizen Status",
                description=f"**{main_title}**\n{description}",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.set_thumbnail(url="https://robertsspaceindustries.com/rsi/static/images/SC_logo_clear_bg.png")
            
            # Platform Services Status
            if platform_services:
                platform_status = self._format_service_list(platform_services[:3])
                embed.add_field(
                    name="🌐 Platform & Authentication",
                    value=platform_status,
                    inline=True
                )
            
            # Persistent Universe Status
            if pu_services:
                pu_status = self._format_service_list(pu_services[:3])
                embed.add_field(
                    name="🚀 Persistent Universe",
                    value=pu_status,
                    inline=True
                )
            
            # Arena Commander Status
            if ac_services:
                ac_status = self._format_service_list(ac_services[:3])
                embed.add_field(
                    name="⚔️ Arena Commander",
                    value=ac_status,
                    inline=True
                )
            
            # Latest Incident with severity and timeline
            incidents = status_data.get('incidents', [])
            if incidents:
                latest_incident = incidents[0]
                name = latest_incident.get('name', 'Unknown Incident')
                status = latest_incident.get('status', 'investigating')
                impact = latest_incident.get('impact', 'minor')
                created_at = latest_incident.get('created_at')
                
                # Get latest update
                updates = latest_incident.get('incident_updates', [])
                latest_update = updates[0] if updates else {}
                update_time = latest_update.get('created_at')
                update_body = latest_update.get('body', '')
                
                # Format impact severity
                severity_colors = {
                    'critical': '🔴 **CRITICAL**',
                    'major': '🟠 **MAJOR**',
                    'minor': '🟡 **MINOR**',
                    'none': '🔵 **MINIMAL**'
                }
                severity_text = severity_colors.get(impact.lower(), '⚪ **UNKNOWN**')
                
                # Format status
                status_text = status.replace('_', ' ').title()
                
                incident_info = f"{severity_text}\n**{name}**\n`{status_text}`"
                
                # Add timeline
                if created_at:
                    start_time = self.parse_timestamp(created_at)
                    if start_time:
                        incident_info += f"\n*Started: <t:{int(start_time.timestamp())}:R>*"
                
                if update_time and update_time != created_at:
                    last_update_time = self.parse_timestamp(update_time)
                    if last_update_time:
                        incident_info += f"\n*Updated: <t:{int(last_update_time.timestamp())}:R>*"
                
                # Add brief update if available
                if update_body and len(update_body) <= 100:
                    clean_body = update_body.replace('\n', ' ').strip()
                    incident_info += f"\n*{clean_body}*"
                
                embed.add_field(
                    name="📢 Latest Incident",
                    value=incident_info,
                    inline=False
                )
            
            # System Overview
            overview_lines = []
            if operational_count > 0:
                overview_lines.append(f"🟢 **{operational_count}** operational")
            if degraded_count > 0:
                overview_lines.append(f"🟡 **{degraded_count}** degraded")
            if down_count > 0:
                overview_lines.append(f"🔴 **{down_count}** offline")
            if maintenance_count > 0:
                overview_lines.append(f"🔧 **{maintenance_count}** maintenance")
            
            if overview_lines:
                embed.add_field(
                    name="📊 System Overview",
                    value=" • ".join(overview_lines),
                    inline=False
                )
            
            embed.set_footer(text="Star Citizen Status • Real-time monitoring")
            
            return embed
            
        except Exception as e:
            logger.error(f"Error creating comprehensive status embed: {e}")
            return None
    
    def _format_service_list(self, services: List[Dict]) -> str:
        """Format service list with status indicators"""
        status_emojis = {
            'operational': '🟢',
            'degraded_performance': '🟡',
            'partial_outage': '🟡',
            'major_outage': '🔴',
            'under_maintenance': '🔧'
        }
        
        formatted = []
        for service in services:
            name = service['name']
            status = service['status']
            emoji = status_emojis.get(status, '⚪')
            formatted.append(f"{emoji} {name}")
        
        return "\n".join(formatted) if formatted else "No services found"
    
    async def get_api_status_info(self) -> str:
        """Get current API status information for setup messages"""
        try:
            api_info = []
            
            # Check RSI API status
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
                timeout = aiohttp.ClientTimeout(total=10)
                async with self.session.get(self.api_url, headers=headers, timeout=timeout) as response:
                    if response.status == 200:
                        api_info.append("🟢 RSI Status API")
                    elif response.status == 403:
                        api_info.append("🟡 RSI Status API (403)")
                    else:
                        api_info.append(f"🔴 RSI Status API ({response.status})")
            except Exception:
                api_info.append("🔴 RSI Status API (Error)")
            
            # Check StarCitizen API if key available
            if self.sc_api_key:
                try:
                    sc_headers = {
                        'Authorization': f'Bearer {self.sc_api_key}',
                        'User-Agent': 'Discord Bot Status Monitor'
                    }
                    async with self.session.get('https://api.starcitizen-api.com/live', headers=sc_headers, timeout=timeout) as response:
                        if response.status == 200:
                            api_info.append("🟢 StarCitizen-API")
                        else:
                            api_info.append(f"🟡 StarCitizen-API ({response.status})")
                except Exception:
                    api_info.append("🔴 StarCitizen-API (Error)")
            else:
                api_info.append("⚪ StarCitizen-API (No Key)")
            
            return "\n".join(api_info) if api_info else "❓ API Status Unknown"
            
        except Exception as e:
            logger.error(f"Error getting API status info: {e}")
            return "❓ API Status Check Failed"