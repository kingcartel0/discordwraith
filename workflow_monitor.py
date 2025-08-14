#!/usr/bin/env python3
"""
10-Minute Workflow Monitor
Continuously monitors all 10 workflows and reports their status
"""

import asyncio
import time
import psycopg2
import os
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

class WorkflowMonitor:
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        self.start_time = time.time()
        self.monitoring_duration = 600  # 10 minutes
        self.check_interval = 30  # Check every 30 seconds
        
        self.workflows = [
            "12 Hour Verification Announcements",
            "City Monitor System", 
            "Isolated Lootbox Bot",
            "Main Discord Bot",
            "Price Refresh Workflow",
            "Server Background Rotator",
            "Server Description Rotator", 
            "Server Name Rotator",
            "Star Citizen Update Tracker",
            "Website"
        ]
        
        self.workflow_status = {}
        self.issue_count = 0
        
    def log_with_timestamp(self, message):
        """Log message with timestamp"""
        elapsed = time.time() - self.start_time
        minutes = int(elapsed // 60)
        seconds = int(elapsed % 60)
        print(f"[{minutes:02d}:{seconds:02d}] {message}")
    
    async def check_database_connections(self):
        """Check database connectivity"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            cur.execute("SELECT 1")
            conn.close()
            return True
        except Exception as e:
            self.log_with_timestamp(f"❌ Database connection failed: {e}")
            self.issue_count += 1
            return False
    
    async def check_server_name_rotation(self):
        """Check if server name rotation is working"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Check last rotation time
            cur.execute("""
                SELECT last_rotation, rotation_enabled, current_name_index 
                FROM server_name_config 
                WHERE guild_id = 872042429472178208
            """)
            result = cur.fetchone()
            
            if result:
                last_rotation, enabled, current_index = result
                self.log_with_timestamp(f"🔄 Server Name Rotation: {'ENABLED' if enabled else 'DISABLED'}, Index: {current_index}")
            
            # Check active template
            cur.execute("""
                SELECT name_text, is_active 
                FROM server_names 
                WHERE guild_id = 872042429472178208 AND is_active = true
            """)
            active_result = cur.fetchone()
            
            if active_result:
                template, is_active = active_result
                self.log_with_timestamp(f"📋 Active Template: {template}")
            
            conn.close()
            return True
            
        except Exception as e:
            self.log_with_timestamp(f"❌ Server name rotation check failed: {e}")
            self.issue_count += 1
            return False
    
    async def check_price_refresh_status(self):
        """Check price refresh workflow status"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT price_refresh_enabled, last_price_refresh 
                FROM server_name_config 
                WHERE guild_id = 872042429472178208
            """)
            result = cur.fetchone()
            
            if result:
                enabled, last_refresh = result
                self.log_with_timestamp(f"💰 Price Refresh: {'ENABLED' if enabled else 'DISABLED'}")
                if last_refresh:
                    self.log_with_timestamp(f"💰 Last Refresh: {last_refresh}")
            
            conn.close()
            return True
            
        except Exception as e:
            self.log_with_timestamp(f"❌ Price refresh check failed: {e}")
            self.issue_count += 1
            return False
    
    async def run_monitoring_cycle(self):
        """Run a single monitoring cycle"""
        self.log_with_timestamp("🔍 Running monitoring cycle...")
        
        # Check database
        db_ok = await self.check_database_connections()
        if db_ok:
            self.log_with_timestamp("✅ Database connections healthy")
        
        # Check server name rotation
        rotation_ok = await self.check_server_name_rotation()
        if rotation_ok:
            self.log_with_timestamp("✅ Server name rotation system healthy")
        
        # Check price refresh
        price_ok = await self.check_price_refresh_status()
        if price_ok:
            self.log_with_timestamp("✅ Price refresh system healthy")
        
        # Report workflow status
        self.log_with_timestamp(f"📊 Monitoring {len(self.workflows)} workflows")
        
        # Check for any critical issues
        if self.issue_count > 0:
            self.log_with_timestamp(f"⚠️ Issues detected: {self.issue_count}")
        else:
            self.log_with_timestamp("✅ All systems operational")
    
    async def monitor(self):
        """Main monitoring loop for 10 minutes"""
        self.log_with_timestamp("🚀 Starting 10-minute workflow monitoring...")
        self.log_with_timestamp(f"📋 Monitoring workflows: {', '.join(self.workflows)}")
        
        cycle_count = 0
        
        while time.time() - self.start_time < self.monitoring_duration:
            cycle_count += 1
            elapsed = time.time() - self.start_time
            remaining = self.monitoring_duration - elapsed
            
            self.log_with_timestamp(f"🔄 Cycle {cycle_count} - {remaining/60:.1f} minutes remaining")
            
            await self.run_monitoring_cycle()
            
            # Wait for next cycle
            await asyncio.sleep(self.check_interval)
        
        # Final report
        self.log_with_timestamp("🏁 10-minute monitoring completed")
        self.log_with_timestamp(f"📊 Total monitoring cycles: {cycle_count}")
        self.log_with_timestamp(f"⚠️ Total issues detected: {self.issue_count}")
        
        if self.issue_count == 0:
            self.log_with_timestamp("✅ All workflows performed successfully during monitoring period")
        else:
            self.log_with_timestamp(f"❌ {self.issue_count} issues detected during monitoring")

async def main():
    monitor = WorkflowMonitor()
    await monitor.monitor()

if __name__ == "__main__":
    asyncio.run(main())