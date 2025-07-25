#!/usr/bin/env python3
"""
Diagnostics Module - System health monitoring and troubleshooting
"""

import asyncio
import logging
import os
import psycopg2
from datetime import datetime, timezone
from typing import Dict, List

logger = logging.getLogger(__name__)

class DiagnosticsModule:
    """Centralized diagnostics for all bot modules"""
    
    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.getenv('DATABASE_URL')
    
    async def run_full_diagnostics(self) -> Dict:
        """Run comprehensive system diagnostics"""
        results = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'overall_status': 'unknown',
            'modules': {}
        }
        
        # Check database connectivity
        results['database'] = await self.check_database()
        
        # Check city monitor
        results['modules']['city_monitor'] = await self.check_city_monitor()
        
        # Check price refresh
        results['modules']['price_refresh'] = await self.check_price_refresh()
        
        # Check bot connectivity
        results['bot'] = await self.check_bot_status()
        
        # Determine overall status
        issues = []
        if results['database']['status'] != 'healthy':
            issues.append('database')
        if results['modules']['city_monitor']['status'] not in ['active', 'healthy']:
            issues.append('city_monitor')
        if results['modules']['price_refresh']['status'] not in ['active', 'healthy']:
            issues.append('price_refresh')
        
        results['overall_status'] = 'healthy' if not issues else 'degraded'
        results['issues'] = issues
        
        return results
    
    async def check_database(self) -> Dict:
        """Check database connectivity and health"""
        try:
            conn = psycopg2.connect(self.database_url)
            
            # Test basic connectivity
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.fetchone()
            
            # Check table existence
            tables_to_check = ['city_monitor_status', 'price_refresh_status', 'persistent_views', 'user_rankings']
            existing_tables = []
            
            for table in tables_to_check:
                cur.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_schema = 'public' AND table_name = %s
                    );
                """, (table,))
                
                if cur.fetchone()[0]:
                    existing_tables.append(table)
            
            conn.close()
            
            return {
                'status': 'healthy',
                'existing_tables': existing_tables,
                'missing_tables': [t for t in tables_to_check if t not in existing_tables],
                'connection': 'successful'
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'connection': 'failed',
                'error': str(e)
            }
    
    async def check_city_monitor(self) -> Dict:
        """Check city monitor module status"""
        try:
            from modules.city_monitor import get_city_monitor
            
            city_monitor = get_city_monitor(self.bot)
            diagnostics = await city_monitor.get_diagnostics()
            
            # Additional checks
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Check for recent activity
            cur.execute("""
                SELECT last_rotation, last_update, message_id
                FROM city_monitor_status
                WHERE guild_id = 872042429472178208
            """)
            
            result = cur.fetchone()
            conn.close()
            
            if result:
                last_rotation, last_update, message_id = result
                
                # Check if updates are recent (within 10 minutes)
                if last_update:
                    minutes_since_update = (datetime.now(timezone.utc) - last_update).total_seconds() / 60
                    diagnostics['minutes_since_update'] = minutes_since_update
                    diagnostics['updates_recent'] = minutes_since_update < 10
                
                diagnostics['message_exists'] = bool(message_id)
            
            return diagnostics
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    async def check_price_refresh(self) -> Dict:
        """Check price refresh module status"""
        try:
            from modules.price_refresh import get_price_refresh
            
            price_refresh = get_price_refresh(self.bot)
            diagnostics = await price_refresh.get_diagnostics()
            
            # Additional checks
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Check CARTEL guild specifically
            cur.execute("""
                SELECT enabled, template, last_refresh, current_prices
                FROM price_refresh_status
                WHERE guild_id = 872042429472178208
            """)
            
            result = cur.fetchone()
            conn.close()
            
            if result:
                enabled, template, last_refresh, current_prices = result
                diagnostics['cartel_guild'] = {
                    'enabled': enabled,
                    'template': template,
                    'last_refresh': last_refresh,
                    'has_prices': bool(current_prices)
                }
                
                if last_refresh:
                    minutes_since_refresh = (datetime.now(timezone.utc) - last_refresh).total_seconds() / 60
                    diagnostics['cartel_guild']['minutes_since_refresh'] = minutes_since_refresh
                    diagnostics['cartel_guild']['refresh_recent'] = minutes_since_refresh < 30
            else:
                diagnostics['cartel_guild'] = {'configured': False}
            
            return diagnostics
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    async def check_bot_status(self) -> Dict:
        """Check Discord bot connectivity and status"""
        try:
            bot_status = {
                'connected': self.bot.is_ready(),
                'guild_count': len(self.bot.guilds),
                'latency': round(self.bot.latency * 1000, 2),  # ms
                'user': str(self.bot.user) if self.bot.user else None
            }
            
            # Check CARTEL guild specifically
            cartel_guild = self.bot.get_guild(872042429472178208)
            if cartel_guild:
                bot_status['cartel_guild'] = {
                    'found': True,
                    'name': cartel_guild.name,
                    'member_count': cartel_guild.member_count,
                    'permissions': cartel_guild.me.guild_permissions.value if cartel_guild.me else None
                }
            else:
                bot_status['cartel_guild'] = {'found': False}
            
            return bot_status
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    async def get_recent_errors(self, hours: int = 24) -> List[Dict]:
        """Get recent system errors from logs"""
        # This would typically read from a log database or file
        # For now, return basic structure
        return []
    
    async def generate_diagnostic_report(self) -> str:
        """Generate human-readable diagnostic report"""
        diagnostics = await self.run_full_diagnostics()
        
        report = []
        report.append("🔍 SYSTEM DIAGNOSTICS REPORT")
        report.append("=" * 50)
        report.append(f"Generated: {diagnostics['timestamp']}")
        report.append(f"Overall Status: {diagnostics['overall_status'].upper()}")
        
        if diagnostics['issues']:
            report.append(f"Issues Found: {', '.join(diagnostics['issues'])}")
        
        report.append("")
        
        # Database status
        db = diagnostics['database']
        report.append("📊 DATABASE")
        report.append(f"  Status: {db['status']}")
        if db['status'] == 'healthy':
            report.append(f"  Tables: {len(db['existing_tables'])}/{len(db['existing_tables']) + len(db['missing_tables'])}")
            if db['missing_tables']:
                report.append(f"  Missing: {', '.join(db['missing_tables'])}")
        else:
            report.append(f"  Error: {db.get('error', 'Unknown')}")
        
        report.append("")
        
        # City Monitor
        cm = diagnostics['modules']['city_monitor']
        report.append("🌍 CITY MONITOR")
        report.append(f"  Status: {cm.get('status', 'unknown')}")
        if 'current_city' in cm:
            report.append(f"  Current City: {cm['current_city']}")
        if 'minutes_since_update' in cm:
            report.append(f"  Last Update: {cm['minutes_since_update']:.1f} minutes ago")
        if 'message_exists' in cm:
            report.append(f"  Discord Message: {'exists' if cm['message_exists'] else 'missing'}")
        
        report.append("")
        
        # Price Refresh
        pr = diagnostics['modules']['price_refresh']
        report.append("💰 PRICE REFRESH")
        report.append(f"  Status: {pr.get('status', 'unknown')}")
        if 'enabled_guilds' in pr:
            report.append(f"  Enabled Guilds: {pr['enabled_guilds']}")
        if 'cartel_guild' in pr:
            cg = pr['cartel_guild']
            if cg.get('configured', True):
                report.append(f"  CARTEL Guild: {'enabled' if cg.get('enabled') else 'disabled'}")
                if 'minutes_since_refresh' in cg:
                    report.append(f"  Last Refresh: {cg['minutes_since_refresh']:.1f} minutes ago")
            else:
                report.append("  CARTEL Guild: not configured")
        
        report.append("")
        
        # Bot Status
        bot = diagnostics['bot']
        report.append("🤖 BOT STATUS")
        report.append(f"  Connected: {bot.get('connected', False)}")
        report.append(f"  Guilds: {bot.get('guild_count', 0)}")
        report.append(f"  Latency: {bot.get('latency', 0)}ms")
        if 'cartel_guild' in bot:
            cg = bot['cartel_guild']
            report.append(f"  CARTEL Access: {'yes' if cg.get('found') else 'no'}")
        
        return "\n".join(report)
    
    async def auto_fix_issues(self) -> Dict:
        """Attempt to automatically fix common issues"""
        fixes_applied = []
        errors = []
        
        try:
            # Check and fix database tables
            await self.ensure_database_tables()
            fixes_applied.append("database_tables_verified")
            
            # Initialize modules if needed
            from modules.city_monitor import get_city_monitor
            from modules.price_refresh import get_price_refresh
            
            city_monitor = get_city_monitor(self.bot)
            price_refresh = get_price_refresh(self.bot)
            
            # Initialize if not running
            if not city_monitor.running:
                await city_monitor.initialize()
                await city_monitor.start()
                fixes_applied.append("city_monitor_started")
            
            if not price_refresh.running:
                await price_refresh.initialize()
                # Configure CARTEL guild if not configured
                await price_refresh.configure_guild(
                    872042429472178208,
                    "🇫🇷 CARTEL • ltc {ltc_price}",
                    enabled=True,
                    interval=180
                )
                await price_refresh.start()
                fixes_applied.append("price_refresh_started")
            
        except Exception as e:
            errors.append(str(e))
        
        return {
            'fixes_applied': fixes_applied,
            'errors': errors,
            'success_count': len(fixes_applied),
            'error_count': len(errors)
        }
    
    async def ensure_database_tables(self):
        """Ensure all required database tables exist"""
        conn = psycopg2.connect(self.database_url)
        cur = conn.cursor()
        
        # City monitor table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS city_monitor_status (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                channel_id BIGINT NOT NULL,
                message_id BIGINT,
                current_city_index INTEGER DEFAULT 0,
                last_rotation TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                last_update TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                is_active BOOLEAN DEFAULT true,
                UNIQUE(guild_id, channel_id)
            )
        """)
        
        # Price refresh table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS price_refresh_status (
                guild_id BIGINT PRIMARY KEY,
                enabled BOOLEAN DEFAULT true,
                template TEXT NOT NULL,
                last_refresh TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                refresh_interval INTEGER DEFAULT 180,
                current_prices JSONB DEFAULT '{}'::jsonb
            )
        """)
        
        conn.commit()
        conn.close()

# Global instance
_diagnostics_instance = None

def get_diagnostics(bot):
    """Get or create diagnostics instance"""
    global _diagnostics_instance
    if _diagnostics_instance is None:
        _diagnostics_instance = DiagnosticsModule(bot)
    return _diagnostics_instance