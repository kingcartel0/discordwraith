#!/usr/bin/env python3
"""
Deployment Health Monitor
Ensures all critical Discord bot services stay online during deployment
Restarts failed services and logs system health
"""

import asyncio
import os
import subprocess
import psutil
import logging
import time
from datetime import datetime
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DeploymentHealthMonitor:
    def __init__(self):
        self.services = {
            'fix_city_monitor_system.py': {'critical': True, 'restart_count': 0},
            'clean_military_tracker.py': {'critical': True, 'restart_count': 0},
            'comprehensive_real_transponder_tracker.py': {'critical': True, 'restart_count': 0},
            'robust_deployment_tracker.py': {'critical': True, 'restart_count': 0},
            'server_description_rotator.py': {'critical': True, 'restart_count': 0},
            'discord_discovery_manager.py': {'critical': False, 'restart_count': 0},
            'elite_aircraft_tracker.py': {'critical': False, 'restart_count': 0},
            'comprehensive_update_tracker.py': {'critical': False, 'restart_count': 0}
        }
        self.health_log = []
        
    def check_service_running(self, script_name):
        """Check if a Python script is currently running"""
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if proc.info['name'] == 'python3' and script_name in ' '.join(proc.info['cmdline']):
                        return True, proc.info['pid']
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            return False, None
        except Exception as e:
            logger.error(f"Error checking service {script_name}: {e}")
            return False, None
    
    def start_service(self, script_name):
        """Start a Discord bot service"""
        try:
            logger.info(f"🚀 Starting service: {script_name}")
            process = subprocess.Popen(
                ['python3', script_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True
            )
            time.sleep(3)  # Give service time to initialize
            
            if process.poll() is None:  # Still running
                logger.info(f"✅ Service {script_name} started successfully")
                return True
            else:
                stdout, stderr = process.communicate()
                logger.error(f"❌ Service {script_name} failed to start")
                logger.error(f"STDOUT: {stdout.decode()}")
                logger.error(f"STDERR: {stderr.decode()}")
                return False
        except Exception as e:
            logger.error(f"Exception starting {script_name}: {e}")
            return False
    
    def restart_service(self, script_name):
        """Restart a failed service"""
        service_info = self.services[script_name]
        service_info['restart_count'] += 1
        
        logger.warning(f"🔄 Restarting {script_name} (attempt #{service_info['restart_count']})")
        
        # Kill existing process if any
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if proc.info['name'] == 'python3' and script_name in ' '.join(proc.info['cmdline']):
                        proc.terminate()
                        proc.wait(timeout=10)
                        logger.info(f"Terminated existing {script_name} process")
                        break
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            logger.error(f"Error killing existing process for {script_name}: {e}")
        
        # Start new process
        return self.start_service(script_name)
    
    def log_health_status(self, status_data):
        """Log health status to file and memory"""
        timestamp = datetime.now().isoformat()
        log_entry = {
            'timestamp': timestamp,
            'status': status_data
        }
        
        self.health_log.append(log_entry)
        
        # Keep only last 100 entries
        if len(self.health_log) > 100:
            self.health_log = self.health_log[-100:]
        
        # Write to file
        try:
            with open('deployment_health.log', 'a') as f:
                f.write(f"{timestamp}: {json.dumps(status_data)}\n")
        except Exception as e:
            logger.error(f"Error writing health log: {e}")
    
    async def monitor_services(self):
        """Main monitoring loop"""
        logger.info("🔍 Starting deployment health monitoring...")
        
        while True:
            try:
                status_report = {
                    'running_services': 0,
                    'failed_services': 0,
                    'critical_failures': 0,
                    'services': {}
                }
                
                for script_name, service_info in self.services.items():
                    is_running, pid = self.check_service_running(script_name)
                    
                    if is_running:
                        status_report['running_services'] += 1
                        status_report['services'][script_name] = {
                            'status': 'running',
                            'pid': pid,
                            'restart_count': service_info['restart_count']
                        }
                    else:
                        status_report['failed_services'] += 1
                        if service_info['critical']:
                            status_report['critical_failures'] += 1
                        
                        status_report['services'][script_name] = {
                            'status': 'failed',
                            'pid': None,
                            'restart_count': service_info['restart_count']
                        }
                        
                        # Attempt restart if it's critical or has low restart count
                        if service_info['critical'] or service_info['restart_count'] < 3:
                            logger.warning(f"⚠️ Service {script_name} is down, attempting restart...")
                            if self.restart_service(script_name):
                                status_report['services'][script_name]['status'] = 'restarted'
                
                # Log status
                self.log_health_status(status_report)
                
                # Print summary
                logger.info(f"📊 Health Check: {status_report['running_services']} running, "
                           f"{status_report['failed_services']} failed, "
                           f"{status_report['critical_failures']} critical failures")
                
                # Alert on critical failures
                if status_report['critical_failures'] > 0:
                    logger.error(f"🚨 CRITICAL: {status_report['critical_failures']} critical services failed!")
                
                # Wait before next check
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(30)  # Shorter wait on error

async def main():
    """Main entry point"""
    logger.info("🎯 Deployment Health Monitor starting...")
    
    monitor = DeploymentHealthMonitor()
    
    # Initial startup - ensure all services are running
    logger.info("🚀 Performing initial service startup check...")
    for script_name in monitor.services.keys():
        is_running, _ = monitor.check_service_running(script_name)
        if not is_running:
            logger.info(f"Starting {script_name}...")
            monitor.start_service(script_name)
    
    # Start monitoring
    await monitor.monitor_services()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Health monitor stopped by user")
    except Exception as e:
        logger.error(f"💥 Health monitor crashed: {e}")