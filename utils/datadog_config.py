"""
DataDog APM and monitoring configuration for Discord bot workflows
"""

import os
import logging
from typing import Optional, Dict, Any
from datadog import initialize, statsd
import datadog

logger = logging.getLogger(__name__)

class DataDogMonitor:
    """DataDog monitoring and metrics collection"""
    
    def __init__(self, workflow_name: str = "Unknown"):
        self.workflow_name = workflow_name
        self.is_initialized = False
        self.setup_datadog()
    
    def setup_datadog(self):
        """Initialize DataDog monitoring"""
        api_key = os.environ.get('DATADOG_API_KEY')
        app_key = os.environ.get('DATADOG_APP_KEY')
        
        if not api_key:
            logger.warning(f"⚠️ DATADOG_API_KEY not found - DataDog monitoring disabled for {self.workflow_name}")
            return False
        
        try:
            # Initialize DataDog
            options = {
                'api_key': api_key,
                'app_key': app_key if app_key else None,
                'host_name': f'replit-{self.workflow_name.lower().replace(" ", "-")}',
            }
            
            initialize(**options)
            
            # Configure StatsD for metrics
            statsd.host = 'localhost'
            statsd.port = 8125
            statsd.namespace = 'discord_bot'
            statsd.constant_tags = [
                f'workflow:{self.workflow_name.lower().replace(" ", "_")}',
                'environment:production',
                'platform:replit'
            ]
            
            self.is_initialized = True
            logger.info(f"✅ DataDog monitoring initialized for {self.workflow_name}")
            
            # Send initialization metric
            self.increment('workflow.started', tags=[f'workflow_name:{self.workflow_name}'])
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize DataDog for {self.workflow_name}: {e}")
            return False
    
    def increment(self, metric_name: str, value: int = 1, tags: Optional[list] = None):
        """Increment a counter metric"""
        if not self.is_initialized:
            return
        
        try:
            all_tags = statsd.constant_tags.copy()
            if tags:
                all_tags.extend(tags)
            statsd.increment(metric_name, value=value, tags=all_tags)
        except Exception as e:
            logger.error(f"DataDog increment error: {e}")
    
    def histogram(self, metric_name: str, value: float, tags: Optional[list] = None):
        """Record a histogram metric"""
        if not self.is_initialized:
            return
        
        try:
            all_tags = statsd.constant_tags.copy()
            if tags:
                all_tags.extend(tags)
            statsd.histogram(metric_name, value, tags=all_tags)
        except Exception as e:
            logger.error(f"DataDog histogram error: {e}")
    
    def gauge(self, metric_name: str, value: float, tags: Optional[list] = None):
        """Set a gauge metric"""
        if not self.is_initialized:
            return
        
        try:
            all_tags = statsd.constant_tags.copy()
            if tags:
                all_tags.extend(tags)
            statsd.gauge(metric_name, value, tags=all_tags)
        except Exception as e:
            logger.error(f"DataDog gauge error: {e}")
    
    def timing(self, metric_name: str, value: float, tags: Optional[list] = None):
        """Record a timing metric"""
        if not self.is_initialized:
            return
        
        try:
            all_tags = statsd.constant_tags.copy()
            if tags:
                all_tags.extend(tags)
            statsd.timing(metric_name, value, tags=all_tags)
        except Exception as e:
            logger.error(f"DataDog timing error: {e}")
    
    def event(self, title: str, text: str, alert_type: str = 'info', tags: Optional[list] = None):
        """Send an event to DataDog"""
        if not self.is_initialized:
            return
        
        try:
            all_tags = statsd.constant_tags.copy()
            if tags:
                all_tags.extend(tags)
            
            datadog.api.Event.create(
                title=title,
                text=text,
                alert_type=alert_type,
                tags=all_tags,
                source_type_name='discord-bot'
            )
        except Exception as e:
            logger.error(f"DataDog event error: {e}")

# Global DataDog instances for each workflow
datadog_monitors = {}

def init_datadog(workflow_name: str) -> DataDogMonitor:
    """Initialize DataDog for a specific workflow"""
    if workflow_name not in datadog_monitors:
        datadog_monitors[workflow_name] = DataDogMonitor(workflow_name)
    return datadog_monitors[workflow_name]

def get_datadog_monitor(workflow_name: str) -> Optional[DataDogMonitor]:
    """Get existing DataDog monitor for workflow"""
    return datadog_monitors.get(workflow_name)

# Decorators for common monitoring patterns
def monitor_discord_command(monitor: DataDogMonitor):
    """Decorator to monitor Discord command execution"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            command_name = func.__name__
            
            try:
                monitor.increment('discord.command.started', tags=[f'command:{command_name}'])
                result = func(*args, **kwargs)
                monitor.increment('discord.command.success', tags=[f'command:{command_name}'])
                return result
            except Exception as e:
                monitor.increment('discord.command.error', tags=[f'command:{command_name}', f'error:{type(e).__name__}'])
                raise
            finally:
                execution_time = (time.time() - start_time) * 1000  # Convert to ms
                monitor.timing('discord.command.duration', execution_time, tags=[f'command:{command_name}'])
        
        return wrapper
    return decorator

def monitor_api_call(monitor: DataDogMonitor, api_name: str):
    """Decorator to monitor API calls"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                monitor.increment('api.call.started', tags=[f'api:{api_name}'])
                result = func(*args, **kwargs)
                monitor.increment('api.call.success', tags=[f'api:{api_name}'])
                return result
            except Exception as e:
                monitor.increment('api.call.error', tags=[f'api:{api_name}', f'error:{type(e).__name__}'])
                raise
            finally:
                execution_time = (time.time() - start_time) * 1000
                monitor.timing('api.call.duration', execution_time, tags=[f'api:{api_name}'])
        
        return wrapper
    return decorator

# Common metrics helpers
def track_guild_count(monitor: DataDogMonitor, count: int):
    """Track Discord guild count"""
    monitor.gauge('discord.guilds.count', count)

def track_crypto_price_update(monitor: DataDogMonitor, symbol: str, price: float):
    """Track cryptocurrency price updates"""
    monitor.gauge('crypto.price', price, tags=[f'symbol:{symbol}'])
    monitor.increment('crypto.price.updated', tags=[f'symbol:{symbol}'])

def track_server_rotation(monitor: DataDogMonitor, rotation_type: str):
    """Track server rotations (name, description, background)"""
    monitor.increment('server.rotation', tags=[f'type:{rotation_type}'])

def track_database_operation(monitor: DataDogMonitor, operation: str, duration_ms: float):
    """Track database operations"""
    monitor.timing('database.operation.duration', duration_ms, tags=[f'operation:{operation}'])
    monitor.increment('database.operation.count', tags=[f'operation:{operation}'])

import time