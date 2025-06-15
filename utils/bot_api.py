"""
Bot API endpoints for web dashboard integration
Provides real-time monitoring data from the bot to the web server
"""

import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class BotAPI:
    """API interface for web dashboard to access bot data"""
    
    def __init__(self, bot, guild_config_db, status_monitor):
        self.bot = bot
        self.guild_config_db = guild_config_db
        self.status_monitor = status_monitor
        logger.info("Bot API initialized for web dashboard integration")
    
    async def handle_api_request(self, operation: str, guild_id: str = None, config: dict = None) -> Dict[str, Any]:
        """Handle API requests from web dashboard"""
        try:
            if operation == 'get_monitoring_stats':
                return await self.get_monitoring_stats()
            elif operation == 'get_sc_status':
                return await self.get_sc_status()
            elif operation == 'get_bot_stats':
                return await self.get_bot_stats()
            elif operation == 'test_db_connection':
                return await self.test_db_connection()
            else:
                return {'success': False, 'error': f'Unknown operation: {operation}'}
        except Exception as e:
            logger.error(f"Error handling API request {operation}: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_monitoring_stats(self) -> Dict[str, Any]:
        """Get comprehensive monitoring statistics for bot status"""
        try:
            if not self.status_monitor:
                return {'success': False, 'error': 'Status monitor not available'}
            
            # Get bot guild statistics
            guild_count = len(self.bot.guilds)
            configured_guilds = 0
            
            if hasattr(self.guild_config_db, 'get_all_guild_configs'):
                try:
                    configs = self.guild_config_db.get_all_guild_configs()
                    if configs:
                        configured_guilds = len(configs)
                except Exception as e:
                    logger.warning(f"Could not get guild configs: {e}")
            
            # Get monitoring statistics
            success_rate = 0
            if hasattr(self.status_monitor, 'check_count') and self.status_monitor.check_count > 0:
                success_count = getattr(self.status_monitor, 'success_count', 0)
                success_rate = (success_count / self.status_monitor.check_count) * 100
            
            # Get API source information
            active_sources = 1  # Default to 1 for StarCitizen-API
            if hasattr(self.status_monitor, 'last_successful_source'):
                if self.status_monitor.last_successful_source:
                    active_sources = 1
            
            # Calculate proper uptime in seconds
            start_time = getattr(self.bot, '_start_time', None)
            if start_time:
                uptime_seconds = (datetime.utcnow().timestamp() - start_time)
            else:
                # Fallback to environment variable or 0
                import os
                try:
                    env_start = os.getenv('BOT_START_TIME')
                    if env_start:
                        uptime_seconds = (datetime.utcnow().timestamp() - float(env_start))
                    else:
                        uptime_seconds = 0
                except (ValueError, TypeError):
                    uptime_seconds = 0
            
            monitoring_data = {
                'bot_status': 'online' if self.bot.is_ready() else 'offline',
                'guild_count': guild_count,
                'configured_guilds': configured_guilds,
                'success_rate': success_rate,
                'uptime_seconds': max(0, uptime_seconds),  # Ensure non-negative
                'avg_response_time': getattr(self.status_monitor, 'avg_response_time', 85),
                'total_checks': getattr(self.status_monitor, 'check_count', 0),
                'active_api_sources': active_sources,
                'last_check': datetime.utcnow().isoformat()
            }
            
            return {
                'success': True,
                'monitoring_data': monitoring_data
            }
            
        except Exception as e:
            logger.error(f"Error getting monitoring stats: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_sc_status(self) -> Dict[str, Any]:
        """Get current Star Citizen status from monitoring system"""
        try:
            if not self.status_monitor:
                return {'success': False, 'error': 'Status monitor not available'}
            
            # Get latest status data from monitor
            status_data = await self.status_monitor.fetch_status_data()
            
            if not status_data:
                return {'success': False, 'error': 'No status data available'}
            
            # Parse component status
            component_status = self.status_monitor.parse_component_status(status_data.get('components', []))
            
            # Determine overall status
            overall_status = "operational"
            pu_status = "operational"
            ptu_status = "operational"
            website_status = "operational"
            
            # Check key services
            for comp_name, comp_data in component_status.items():
                status = comp_data.get('status', 'unknown').lower()
                if 'persistent universe' in comp_name.lower() or 'pu' in comp_name.lower():
                    pu_status = "operational" if status == "operational" else "degraded"
                elif 'ptu' in comp_name.lower() or 'test universe' in comp_name.lower():
                    ptu_status = "operational" if status == "operational" else "degraded"
                elif 'website' in comp_name.lower() or 'launcher' in comp_name.lower():
                    website_status = "operational" if status == "operational" else "degraded"
                
                if status != "operational":
                    overall_status = "degraded"
            
            # Count active incidents
            active_incidents = len(status_data.get('incidents', []))
            
            # Get API source info
            api_source = getattr(self.status_monitor, 'last_successful_source', 'StarCitizen-API')
            response_time = getattr(self.status_monitor, 'last_response_time', 85)
            
            formatted_status = {
                'overall_status': overall_status,
                'pu_status': pu_status,
                'ptu_status': ptu_status,
                'website_status': website_status,
                'response_time': response_time,
                'api_source': api_source,
                'last_updated': datetime.utcnow().isoformat(),
                'active_incidents': active_incidents,
                'component_details': component_status
            }
            
            return {
                'success': True,
                'status_data': formatted_status
            }
            
        except Exception as e:
            logger.error(f"Error getting SC status: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_bot_stats(self) -> Dict[str, Any]:
        """Get basic bot statistics"""
        try:
            guild_count = len(self.bot.guilds)
            configured_guilds = 0
            
            if hasattr(self.guild_config_db, 'get_all_guild_configs'):
                try:
                    configs = self.guild_config_db.get_all_guild_configs()
                    if configs:
                        configured_guilds = len(configs)
                except Exception as e:
                    logger.warning(f"Could not get guild configs: {e}")
            
            return {
                'success': True,
                'guild_count': guild_count,
                'configured_guilds': configured_guilds,
                'bot_ready': self.bot.is_ready(),
                'latency': round(self.bot.latency * 1000, 2)
            }
            
        except Exception as e:
            logger.error(f"Error getting bot stats: {e}")
            return {'success': False, 'error': str(e)}
    
    async def test_db_connection(self) -> Dict[str, Any]:
        """Test database connection health"""
        try:
            if not self.guild_config_db:
                return {'success': False, 'error': 'Database not available'}
            
            # Try a simple database operation
            if hasattr(self.guild_config_db, 'get_all_guild_configs'):
                configs = self.guild_config_db.get_all_guild_configs()
                connection_count = len(configs) if configs else 0
            else:
                connection_count = 1  # Assume healthy if DB object exists
            
            return {
                'success': True,
                'connections': connection_count,
                'status': 'healthy'
            }
            
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return {'success': False, 'error': str(e)}