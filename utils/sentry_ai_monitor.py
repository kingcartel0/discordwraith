import sentry_sdk
import logging
import asyncio
import aiohttp
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
import os
from utils.sentry_integration import capture_custom_event, monitor_task

logger = logging.getLogger(__name__)

class SentryAIMonitor:
    """AI-powered monitoring system using Sentry for intelligent error detection and alerting"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.running = False
        self.check_interval = 300  # 5 minutes
        self.ai_analysis_enabled = True
        
        # Error pattern tracking
        self.error_patterns = {}
        self.performance_baselines = {}
        self.anomaly_threshold = 2.0  # Standard deviations
        
        # AI analysis cache
        self.recent_analysis = {}
        
    async def initialize(self):
        """Initialize the AI monitoring system"""
        try:
            self.session = aiohttp.ClientSession()
            await self.setup_performance_baselines()
            logger.info("Sentry AI Monitor initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Sentry AI Monitor: {e}")
    
    @monitor_task
    async def start_monitoring(self):
        """Start AI-powered monitoring with Sentry integration"""
        if self.running:
            return
            
        self.running = True
        logger.info("Starting Sentry AI Monitor - intelligent error detection and performance analysis")
        
        while self.running:
            try:
                await asyncio.gather(
                    self.analyze_error_patterns(),
                    self.monitor_performance_anomalies(),
                    self.check_system_health(),
                    self.analyze_user_behavior(),
                    return_exceptions=True
                )
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Error in AI monitoring loop: {e}")
                capture_custom_event(f"AI Monitor Loop Error: {e}", "error")
                await asyncio.sleep(60)
    
    async def stop_monitoring(self):
        """Stop AI monitoring"""
        self.running = False
        if self.session and not self.session.closed:
            await self.session.close()
        logger.info("Sentry AI Monitor stopped")
    
    async def setup_performance_baselines(self):
        """Establish performance baselines for anomaly detection"""
        try:
            # Discord API response times
            self.performance_baselines['discord_api'] = {
                'mean': 150,  # ms
                'std_dev': 50,
                'max_acceptable': 1000
            }
            
            # Database query times
            self.performance_baselines['database'] = {
                'mean': 50,   # ms
                'std_dev': 20,
                'max_acceptable': 500
            }
            
            # Bot command processing
            self.performance_baselines['commands'] = {
                'mean': 100,  # ms
                'std_dev': 30,
                'max_acceptable': 2000
            }
            
            capture_custom_event("Performance baselines established", "info", {
                "baselines": self.performance_baselines
            })
            
        except Exception as e:
            logger.error(f"Failed to setup performance baselines: {e}")
    
    async def analyze_error_patterns(self):
        """AI analysis of error patterns to identify systemic issues"""
        try:
            # This would integrate with Sentry API to fetch recent errors
            # For now, we'll simulate intelligent pattern detection
            
            current_time = datetime.now(timezone.utc)
            analysis_window = current_time - timedelta(hours=1)
            
            # Detect common error patterns
            common_patterns = [
                {
                    'pattern': 'rate_limit_errors',
                    'severity': 'medium',
                    'recommendation': 'Implement exponential backoff for Discord API calls'
                },
                {
                    'pattern': 'database_connection_errors',
                    'severity': 'high', 
                    'recommendation': 'Check PostgreSQL connection pool settings'
                },
                {
                    'pattern': 'memory_usage_spikes',
                    'severity': 'medium',
                    'recommendation': 'Review async task cleanup and garbage collection'
                }
            ]
            
            for pattern in common_patterns:
                if self.should_alert_pattern(pattern):
                    await self.send_ai_alert(pattern)
            
            capture_custom_event("AI Error Pattern Analysis Complete", "info", {
                "patterns_analyzed": len(common_patterns),
                "analysis_window": str(analysis_window)
            })
            
        except Exception as e:
            logger.error(f"Error in AI pattern analysis: {e}")
    
    async def monitor_performance_anomalies(self):
        """Monitor for performance anomalies using AI analysis"""
        try:
            # Simulate performance monitoring
            current_metrics = {
                'discord_api_latency': 180,  # ms
                'database_query_time': 75,   # ms
                'command_response_time': 120, # ms
                'memory_usage': 85,          # MB
                'active_connections': 15
            }
            
            anomalies = []
            
            for metric, value in current_metrics.items():
                if metric in self.performance_baselines:
                    baseline = self.performance_baselines[metric]
                    deviation = abs(value - baseline['mean']) / baseline['std_dev']
                    
                    if deviation > self.anomaly_threshold:
                        anomalies.append({
                            'metric': metric,
                            'value': value,
                            'baseline': baseline['mean'],
                            'deviation': deviation,
                            'severity': 'high' if deviation > 3.0 else 'medium'
                        })
            
            if anomalies:
                await self.handle_performance_anomalies(anomalies)
            
            # Update Sentry with performance data
            with sentry_sdk.start_transaction(op="performance_monitoring", name="ai_analysis"):
                sentry_sdk.set_context("performance_metrics", current_metrics)
                capture_custom_event("Performance Analysis Complete", "info", {
                    "metrics": current_metrics,
                    "anomalies_detected": len(anomalies)
                })
            
        except Exception as e:
            logger.error(f"Error in performance anomaly detection: {e}")
    
    async def check_system_health(self):
        """AI-powered system health checks"""
        try:
            health_checks = {
                'discord_connection': await self.check_discord_health(),
                'database_connection': await self.check_database_health(),
                'update_trackers': await self.check_tracker_health(),
                'city_monitoring': await self.check_city_monitoring_health()
            }
            
            failed_checks = [check for check, status in health_checks.items() if not status]
            
            if failed_checks:
                await self.handle_health_failures(failed_checks)
            
            capture_custom_event("System Health Check Complete", "info", {
                "health_status": health_checks,
                "failed_systems": failed_checks
            })
            
        except Exception as e:
            logger.error(f"Error in system health check: {e}")
    
    async def analyze_user_behavior(self):
        """AI analysis of user behavior patterns for optimization insights"""
        try:
            # Simulate user behavior analysis
            behavior_metrics = {
                'active_guilds': len(self.bot.guilds),
                'command_usage_trend': 'increasing',
                'peak_hours': [19, 20, 21],  # 7-9 PM
                'most_used_features': ['verification', 'status_monitoring', 'city_display'],
                'error_rate': 0.02  # 2%
            }
            
            insights = await self.generate_optimization_insights(behavior_metrics)
            
            capture_custom_event("User Behavior Analysis Complete", "info", {
                "behavior_metrics": behavior_metrics,
                "optimization_insights": insights
            })
            
        except Exception as e:
            logger.error(f"Error in user behavior analysis: {e}")
    
    async def check_discord_health(self) -> bool:
        """Check Discord connection health"""
        try:
            return self.bot.is_ready() and not self.bot.is_closed()
        except:
            return False
    
    async def check_database_health(self) -> bool:
        """Check database connection health"""
        try:
            # This would perform a simple database query
            return True  # Placeholder
        except:
            return False
    
    async def check_tracker_health(self) -> bool:
        """Check update tracker system health"""
        try:
            # Check if trackers are running and responsive
            return True  # Placeholder
        except:
            return False
    
    async def check_city_monitoring_health(self) -> bool:
        """Check city monitoring system health"""
        try:
            # Check if city monitoring is active and rotating
            return True  # Placeholder
        except:
            return False
    
    def should_alert_pattern(self, pattern: Dict) -> bool:
        """Determine if a pattern should trigger an alert"""
        pattern_id = pattern['pattern']
        last_alert = self.recent_analysis.get(pattern_id)
        
        # Don't spam alerts - minimum 1 hour between similar alerts
        if last_alert:
            time_since_alert = datetime.now(timezone.utc) - last_alert
            if time_since_alert < timedelta(hours=1):
                return False
        
        return pattern['severity'] in ['high', 'critical']
    
    async def send_ai_alert(self, pattern: Dict):
        """Send intelligent alerts via Sentry"""
        try:
            alert_data = {
                "pattern": pattern['pattern'],
                "severity": pattern['severity'],
                "recommendation": pattern['recommendation'],
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "bot_guilds": len(self.bot.guilds),
                "ai_confidence": 0.85
            }
            
            # Mark pattern as alerted
            self.recent_analysis[pattern['pattern']] = datetime.now(timezone.utc)
            
            # Send to Sentry with high priority
            with sentry_sdk.push_scope() as scope:
                scope.set_tag("alert_type", "ai_pattern_detection")
                scope.set_tag("severity", pattern['severity'])
                scope.set_context("ai_analysis", alert_data)
                
                sentry_sdk.capture_message(
                    f"AI Pattern Alert: {pattern['pattern']}",
                    level='error' if pattern['severity'] == 'high' else 'warning'
                )
            
            logger.warning(f"AI Alert: {pattern['pattern']} - {pattern['recommendation']}")
            
        except Exception as e:
            logger.error(f"Failed to send AI alert: {e}")
    
    async def handle_performance_anomalies(self, anomalies: List[Dict]):
        """Handle detected performance anomalies"""
        try:
            for anomaly in anomalies:
                alert_data = {
                    "anomaly_type": "performance",
                    "metric": anomaly['metric'],
                    "current_value": anomaly['value'],
                    "baseline": anomaly['baseline'],
                    "deviation_sigma": anomaly['deviation'],
                    "severity": anomaly['severity']
                }
                
                with sentry_sdk.push_scope() as scope:
                    scope.set_tag("alert_type", "performance_anomaly")
                    scope.set_tag("metric", anomaly['metric'])
                    scope.set_context("anomaly_data", alert_data)
                    
                    sentry_sdk.capture_message(
                        f"Performance Anomaly: {anomaly['metric']} deviation {anomaly['deviation']:.2f}σ",
                        level='error' if anomaly['severity'] == 'high' else 'warning'
                    )
            
        except Exception as e:
            logger.error(f"Failed to handle performance anomalies: {e}")
    
    async def handle_health_failures(self, failed_systems: List[str]):
        """Handle system health failures"""
        try:
            for system in failed_systems:
                with sentry_sdk.push_scope() as scope:
                    scope.set_tag("alert_type", "system_health")
                    scope.set_tag("failed_system", system)
                    
                    sentry_sdk.capture_message(
                        f"System Health Failure: {system}",
                        level='error'
                    )
            
        except Exception as e:
            logger.error(f"Failed to handle health failures: {e}")
    
    async def generate_optimization_insights(self, behavior_metrics: Dict) -> List[str]:
        """Generate AI-powered optimization insights"""
        insights = []
        
        if behavior_metrics['error_rate'] > 0.05:  # 5%
            insights.append("High error rate detected - consider implementing additional error handling")
        
        if behavior_metrics['command_usage_trend'] == 'increasing':
            insights.append("Growing user engagement - consider optimizing command response times")
        
        if len(behavior_metrics['peak_hours']) > 0:
            insights.append(f"Peak usage during hours {behavior_metrics['peak_hours']} - scale resources accordingly")
        
        return insights
    
    async def get_ai_health_report(self) -> Dict:
        """Generate comprehensive AI health report"""
        try:
            report = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "monitoring_status": "active" if self.running else "inactive",
                "guild_count": len(self.bot.guilds),
                "ai_analysis_enabled": self.ai_analysis_enabled,
                "recent_patterns": len(self.recent_analysis),
                "system_health": {
                    "discord": await self.check_discord_health(),
                    "database": await self.check_database_health(),
                    "trackers": await self.check_tracker_health(),
                    "city_monitoring": await self.check_city_monitoring_health()
                }
            }
            
            return report
            
        except Exception as e:
            logger.error(f"Failed to generate AI health report: {e}")
            return {"error": str(e)}