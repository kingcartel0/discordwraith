#!/usr/bin/env python3
"""
System Health Monitor - Real-time tracking of all bot systems
Ensures reliability and automatic recovery
"""
import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import psutil
import json

logger = logging.getLogger(__name__)

class SystemHealthMonitor:
    """Monitor and maintain health of all bot systems"""
    
    def __init__(self, bot, guild_config_db):
        self.bot = bot
        self.guild_config_db = guild_config_db
        self.health_data = {}
        self.monitored_tasks = {}
        self.system_status = {}
        self.recovery_attempts = {}
        self.monitoring_active = False
        self.health_check_interval = 30  # Check every 30 seconds
        self.max_recovery_attempts = 3
        self.recovery_cooldown = 300  # 5 minutes between recovery attempts
        
        # System health thresholds
        self.thresholds = {
            'memory_usage_percent': 85,
            'cpu_usage_percent': 80,
            'task_failure_rate': 0.1,  # 10% failure rate threshold
            'last_activity_seconds': 300  # 5 minutes without activity = unhealthy
        }
        
    async def start_monitoring(self):
        """Start comprehensive system health monitoring"""
        if self.monitoring_active:
            logger.info("System health monitoring already active")
            return
            
        self.monitoring_active = True
        logger.info("🔍 Starting comprehensive system health monitoring...")
        
        # Start health check loop
        asyncio.create_task(self._health_check_loop())
        
        # Register all known systems for monitoring
        await self._register_core_systems()
        
        logger.info("✅ System health monitoring active - checking every 30 seconds")
        
    async def _health_check_loop(self):
        """Main health monitoring loop"""
        while self.monitoring_active:
            try:
                await self._perform_health_check()
                await asyncio.sleep(self.health_check_interval)
            except Exception as e:
                logger.error(f"Error in health check loop: {e}")
                await asyncio.sleep(60)  # Longer delay on error
                
    async def _perform_health_check(self):
        """Perform comprehensive health check of all systems"""
        current_time = datetime.now()
        
        # Check system resources
        memory_usage = psutil.virtual_memory().percent
        cpu_usage = psutil.cpu_percent(interval=1)
        
        # Update system metrics
        self.health_data.update({
            'timestamp': current_time.isoformat(),
            'memory_usage_percent': memory_usage,
            'cpu_usage_percent': cpu_usage,
            'active_tasks': len([task for task in self.monitored_tasks.values() if not task.done()]),
            'failed_tasks': len([task for task in self.monitored_tasks.values() if task.done() and task.exception()]),
        })
        
        # Check critical thresholds
        if memory_usage > self.thresholds['memory_usage_percent']:
            await self._handle_high_memory_usage(memory_usage)
            
        if cpu_usage > self.thresholds['cpu_usage_percent']:
            await self._handle_high_cpu_usage(cpu_usage)
            
        # Check individual system health
        await self._check_background_systems()
        
        # Check task health
        await self._check_task_health()
        
        # Log periodic health summary
        if current_time.minute % 5 == 0 and current_time.second < 30:
            await self._log_health_summary()
            
    async def _register_core_systems(self):
        """Register all core systems for monitoring"""
        systems_to_monitor = [
            'server_name_manager',
            'postgresql_city_monitor', 
            'enhanced_lunar_tracker',
            'sc_update_tracker',
            'lootbox_system',
            'leaderboard_system',
            'ticket_system'
        ]
        
        for system_name in systems_to_monitor:
            self.system_status[system_name] = {
                'status': 'unknown',
                'last_check': datetime.now(),
                'last_activity': None,
                'error_count': 0,
                'recovery_attempts': 0
            }
            
    async def register_task(self, task_name: str, task: asyncio.Task, system_name: str = None):
        """Register a task for health monitoring"""
        self.monitored_tasks[task_name] = task
        
        if system_name:
            if system_name not in self.system_status:
                self.system_status[system_name] = {
                    'status': 'active',
                    'last_check': datetime.now(),
                    'last_activity': datetime.now(),
                    'error_count': 0,
                    'recovery_attempts': 0
                }
            self.system_status[system_name]['status'] = 'active'
            self.system_status[system_name]['last_activity'] = datetime.now()
            
        logger.info(f"📝 Registered task '{task_name}' for health monitoring")
        
    async def _check_background_systems(self):
        """Check health of background systems"""
        # Check server name manager
        if hasattr(self.bot, 'server_name_manager'):
            await self._check_server_name_manager()
            
        # Check city monitor
        if hasattr(self.bot, 'postgresql_city_monitor'):
            await self._check_city_monitor()
            
        # Add more system checks as needed
        
    async def _check_server_name_manager(self):
        """Check server name manager health"""
        try:
            server_manager = getattr(self.bot, 'server_name_manager', None)
            if not server_manager:
                self.system_status['server_name_manager']['status'] = 'missing'
                return
                
            # Check if rotation task is running
            if hasattr(server_manager, 'rotation_task'):
                if server_manager.rotation_task.done():
                    await self._attempt_system_recovery('server_name_manager', 'rotation_task_failed')
                else:
                    self.system_status['server_name_manager']['status'] = 'healthy'
                    self.system_status['server_name_manager']['last_activity'] = datetime.now()
            else:
                await self._attempt_system_recovery('server_name_manager', 'no_rotation_task')
                
        except Exception as e:
            logger.error(f"Error checking server name manager: {e}")
            self.system_status['server_name_manager']['status'] = 'error'
            
    async def _check_city_monitor(self):
        """Check city monitor health"""
        try:
            city_monitor = getattr(self.bot, 'postgresql_city_monitor', None)
            if not city_monitor:
                self.system_status['postgresql_city_monitor']['status'] = 'missing'
                return
                
            # Check if monitoring is active
            if hasattr(city_monitor, 'running') and city_monitor.running:
                self.system_status['postgresql_city_monitor']['status'] = 'healthy'
                self.system_status['postgresql_city_monitor']['last_activity'] = datetime.now()
            else:
                await self._attempt_system_recovery('postgresql_city_monitor', 'not_running')
                
        except Exception as e:
            logger.error(f"Error checking city monitor: {e}")
            self.system_status['postgresql_city_monitor']['status'] = 'error'
            
    async def _check_task_health(self):
        """Check health of all monitored tasks"""
        failed_tasks = []
        
        for task_name, task in self.monitored_tasks.items():
            if task.done():
                if task.exception():
                    failed_tasks.append((task_name, task.exception()))
                    logger.error(f"❌ Task '{task_name}' failed: {task.exception()}")
                    
        # Attempt to restart failed tasks
        for task_name, exception in failed_tasks:
            await self._attempt_task_recovery(task_name, exception)
            
    async def _attempt_system_recovery(self, system_name: str, failure_reason: str):
        """Attempt to recover a failed system"""
        current_time = datetime.now()
        
        # Check recovery cooldown
        if system_name in self.recovery_attempts:
            last_attempt = self.recovery_attempts[system_name]
            if current_time - last_attempt < timedelta(seconds=self.recovery_cooldown):
                return  # Still in cooldown
                
        # Check max recovery attempts
        recovery_count = self.system_status[system_name].get('recovery_attempts', 0)
        if recovery_count >= self.max_recovery_attempts:
            logger.error(f"❌ System '{system_name}' exceeded max recovery attempts ({self.max_recovery_attempts})")
            return
            
        logger.info(f"🔧 Attempting recovery for system '{system_name}' (reason: {failure_reason})")
        
        try:
            if system_name == 'server_name_manager':
                await self._recover_server_name_manager()
            elif system_name == 'postgresql_city_monitor':
                await self._recover_city_monitor()
            # Add more recovery procedures as needed
                
            # Update recovery tracking
            self.recovery_attempts[system_name] = current_time
            self.system_status[system_name]['recovery_attempts'] += 1
            self.system_status[system_name]['status'] = 'recovering'
            
            logger.info(f"✅ Recovery initiated for system '{system_name}'")
            
        except Exception as e:
            logger.error(f"❌ Recovery failed for system '{system_name}': {e}")
            self.system_status[system_name]['status'] = 'failed'
            
    async def _recover_server_name_manager(self):
        """Recover server name manager system"""
        try:
            server_manager = getattr(self.bot, 'server_name_manager', None)
            if server_manager:
                await server_manager.start_rotation_system()
                logger.info("✅ Server name manager recovery completed")
        except Exception as e:
            logger.error(f"❌ Server name manager recovery failed: {e}")
            raise
            
    async def _recover_city_monitor(self):
        """Recover city monitor system"""
        try:
            city_monitor = getattr(self.bot, 'postgresql_city_monitor', None)
            if city_monitor:
                await city_monitor.start_monitoring()
                logger.info("✅ City monitor recovery completed")
        except Exception as e:
            logger.error(f"❌ City monitor recovery failed: {e}")
            raise
            
    async def _attempt_task_recovery(self, task_name: str, exception: Exception):
        """Attempt to recover a failed task"""
        logger.info(f"🔧 Attempting to recover failed task: {task_name}")
        
        # Remove failed task from monitoring
        if task_name in self.monitored_tasks:
            del self.monitored_tasks[task_name]
            
        # Task-specific recovery logic would go here
        # For now, just log the failure
        logger.error(f"❌ Task recovery not implemented for: {task_name}")
        
    async def _handle_high_memory_usage(self, usage_percent: float):
        """Handle high memory usage"""
        logger.warning(f"⚠️ High memory usage detected: {usage_percent}%")
        
        # Could implement memory cleanup here
        # For now, just log and alert
        
    async def _handle_high_cpu_usage(self, usage_percent: float):
        """Handle high CPU usage"""
        logger.warning(f"⚠️ High CPU usage detected: {usage_percent}%")
        
        # Could implement CPU throttling here
        # For now, just log and alert
        
    async def _log_health_summary(self):
        """Log periodic health summary"""
        active_systems = len([s for s in self.system_status.values() if s['status'] == 'healthy'])
        total_systems = len(self.system_status)
        active_tasks = len([task for task in self.monitored_tasks.values() if not task.done()])
        
        logger.info(f"🏥 HEALTH SUMMARY: {active_systems}/{total_systems} systems healthy, {active_tasks} tasks active")
        
    async def get_health_report(self) -> Dict[str, Any]:
        """Get comprehensive health report"""
        return {
            'timestamp': datetime.now().isoformat(),
            'monitoring_active': self.monitoring_active,
            'system_metrics': self.health_data,
            'system_status': self.system_status,
            'active_tasks': len([task for task in self.monitored_tasks.values() if not task.done()]),
            'failed_tasks': len([task for task in self.monitored_tasks.values() if task.done() and task.exception()]),
            'total_monitored_tasks': len(self.monitored_tasks)
        }
        
    async def force_system_restart(self, system_name: str):
        """Force restart a specific system"""
        logger.info(f"🔄 Force restarting system: {system_name}")
        
        # Reset recovery tracking
        self.recovery_attempts.pop(system_name, None)
        if system_name in self.system_status:
            self.system_status[system_name]['recovery_attempts'] = 0
            
        # Attempt recovery
        await self._attempt_system_recovery(system_name, 'manual_restart')
        
    async def stop_monitoring(self):
        """Stop health monitoring"""
        self.monitoring_active = False
        logger.info("🛑 System health monitoring stopped")