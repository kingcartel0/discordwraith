import asyncio
import logging
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Tuple
import os
import discord
from discord.ext import commands

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DetectionAnalytics:
    def __init__(self):
        self.detection_stats = {
            'total_api_calls': 0,
            'total_detections': 0,
            'total_notifications_sent': 0,
            'api_performance': {},
            'hourly_stats': {},
            'detection_rate': 0.0,
            'notification_rate': 0.0,
            'start_time': datetime.now(timezone.utc).isoformat()
        }
        
        # Track per-API performance
        self.api_sources = [
            'OpenSky Network',
            'ADS-B Exchange',
            'FlightRadar24',
            'Aviation Stack',
            'Base Activity Monitor'
        ]
        
        self.api_performance = {}
        for source in self.api_sources:
            self.api_performance[source] = {
                'calls': 0,
                'successful_calls': 0,
                'detections': 0,
                'rate_limited': 0,
                'errors': 0,
                'last_successful': None
            }
        
        # Detection tracking
        self.recent_detections = []
        self.notifications_sent = []
        
        # Initialize Discord bot for monitoring
        intents = discord.Intents.default()
        intents.message_content = True
        self.bot = commands.Bot(command_prefix='!', intents=intents)
        
        # Channels to monitor
        self.visitor_channel_id = 1373451738379583529
        self.custom_channel_id = 1393904621793312851
        self.council_channel_id = 1328948377810894858
        
        # Start monitoring
        self.bot.event(self.on_ready)
        self.bot.event(self.on_message)

    async def on_ready(self):
        """Bot ready event"""
        logger.info(f"Detection Analytics Monitor connected as {self.bot.user}")
        await self.send_analytics_startup()
        
        # Start analytics task
        self.bot.loop.create_task(self.analytics_loop())

    async def on_message(self, message):
        """Monitor messages in target channels for military notifications"""
        if message.author.bot and message.channel.id in [self.visitor_channel_id, self.custom_channel_id]:
            if any(keyword in message.content.lower() for keyword in ['military', 'aircraft', 'f-16', 'a-10', 'kc-135', 'detection']):
                self.log_notification_sent(message)

    def log_api_call(self, source: str, success: bool = True, detections: int = 0, rate_limited: bool = False, error: bool = False):
        """Log API call statistics"""
        if source in self.api_performance:
            stats = self.api_performance[source]
            stats['calls'] += 1
            
            if success:
                stats['successful_calls'] += 1
                stats['last_successful'] = datetime.now(timezone.utc).isoformat()
            
            if detections > 0:
                stats['detections'] += detections
                self.detection_stats['total_detections'] += detections
            
            if rate_limited:
                stats['rate_limited'] += 1
            
            if error:
                stats['errors'] += 1
            
            self.detection_stats['total_api_calls'] += 1
            
            # Update rates
            self.update_detection_rates()

    def log_detection(self, aircraft_data: Dict):
        """Log a military aircraft detection"""
        detection_entry = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'aircraft': aircraft_data,
            'source': aircraft_data.get('source', 'Unknown'),
            'callsign': aircraft_data.get('callsign', 'UNKNOWN'),
            'aircraft_type': aircraft_data.get('aircraft_type', 'Military Aircraft'),
            'coordinates': {
                'lat': aircraft_data.get('latitude'),
                'lon': aircraft_data.get('longitude')
            }
        }
        
        self.recent_detections.append(detection_entry)
        
        # Keep only last 100 detections
        if len(self.recent_detections) > 100:
            self.recent_detections = self.recent_detections[-100:]

    def log_notification_sent(self, message):
        """Log when a notification is sent to Discord"""
        notification_entry = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'channel_id': message.channel.id,
            'channel_name': message.channel.name,
            'message_id': message.id,
            'content_preview': message.content[:100] if message.content else 'Embed only'
        }
        
        self.notifications_sent.append(notification_entry)
        self.detection_stats['total_notifications_sent'] += 1
        
        # Keep only last 100 notifications
        if len(self.notifications_sent) > 100:
            self.notifications_sent = self.notifications_sent[-100:]
        
        logger.info(f"📤 Notification logged: {message.channel.name} - {notification_entry['content_preview']}")

    def update_detection_rates(self):
        """Update detection and notification rates"""
        if self.detection_stats['total_api_calls'] > 0:
            self.detection_stats['detection_rate'] = (
                self.detection_stats['total_detections'] / self.detection_stats['total_api_calls']
            ) * 100
        
        if self.detection_stats['total_detections'] > 0:
            self.detection_stats['notification_rate'] = (
                self.detection_stats['total_notifications_sent'] / self.detection_stats['total_detections']
            ) * 100

    async def generate_analytics_report(self) -> discord.Embed:
        """Generate comprehensive analytics report"""
        embed = discord.Embed(
            title="🔍 Military Detection Analytics Report",
            description="Real-time monitoring of detection vs notification rates",
            color=0x00ff00,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Overall statistics
        embed.add_field(
            name="📊 Overall Performance",
            value=f"**API Calls**: {self.detection_stats['total_api_calls']}\n"
                  f"**Total Detections**: {self.detection_stats['total_detections']}\n"
                  f"**Notifications Sent**: {self.detection_stats['total_notifications_sent']}\n"
                  f"**Detection Rate**: {self.detection_stats['detection_rate']:.2f}%\n"
                  f"**Notification Rate**: {self.detection_stats['notification_rate']:.2f}%",
            inline=False
        )
        
        # API Source Performance
        api_performance_text = ""
        for source, stats in self.api_performance.items():
            success_rate = (stats['successful_calls'] / stats['calls'] * 100) if stats['calls'] > 0 else 0
            api_performance_text += f"**{source}**\n"
            api_performance_text += f"├ Calls: {stats['calls']} (Success: {success_rate:.1f}%)\n"
            api_performance_text += f"├ Detections: {stats['detections']}\n"
            api_performance_text += f"└ Rate Limited: {stats['rate_limited']}\n\n"
        
        embed.add_field(
            name="🛰️ API Source Performance",
            value=api_performance_text[:1024],
            inline=False
        )
        
        # Recent activity
        recent_detections_count = len([d for d in self.recent_detections 
                                     if datetime.fromisoformat(d['timestamp']) > datetime.now(timezone.utc) - timedelta(hours=1)])
        recent_notifications_count = len([n for n in self.notifications_sent 
                                        if datetime.fromisoformat(n['timestamp']) > datetime.now(timezone.utc) - timedelta(hours=1)])
        
        embed.add_field(
            name="⏱️ Last Hour Activity",
            value=f"**Detections**: {recent_detections_count}\n"
                  f"**Notifications**: {recent_notifications_count}\n"
                  f"**Conversion Rate**: {(recent_notifications_count/recent_detections_count*100) if recent_detections_count > 0 else 0:.1f}%",
            inline=True
        )
        
        # Latest detection info
        if self.recent_detections:
            latest = self.recent_detections[-1]
            embed.add_field(
                name="✈️ Latest Detection",
                value=f"**Aircraft**: {latest['aircraft_type']}\n"
                      f"**Callsign**: {latest['callsign']}\n"
                      f"**Source**: {latest['source']}\n"
                      f"**Time**: {datetime.fromisoformat(latest['timestamp']).strftime('%H:%M:%S UTC')}",
                inline=True
            )
        
        embed.set_footer(text="🎯 Enhanced Military Tracker v4.0 - Detection Analytics")
        return embed

    async def send_analytics_startup(self):
        """Send analytics system startup notification"""
        guild = self.bot.get_guild(872042429472178208)
        if guild:
            council_channel = guild.get_channel(self.council_channel_id)
            if council_channel:
                embed = discord.Embed(
                    title="🔍 Detection Analytics System Started",
                    description="Now monitoring military detection rates and notification performance",
                    color=0x00ff00,
                    timestamp=datetime.now(timezone.utc)
                )
                embed.add_field(
                    name="📈 Monitoring Capabilities",
                    value="• Real-time detection vs notification tracking\n"
                          "• Per-API source performance analysis\n"
                          "• Hourly and daily trend analysis\n"
                          "• Rate limiting and error monitoring\n"
                          "• Cross-reference validation system",
                    inline=False
                )
                embed.add_field(
                    name="📊 Tracked Channels",
                    value=f"• Visitor Notice: <#{self.visitor_channel_id}>\n"
                          f"• Outer Hall: <#{self.custom_channel_id}>\n"
                          f"• Council Decrees: <#{self.council_channel_id}>",
                    inline=False
                )
                
                await council_channel.send(embed=embed)
                logger.info("✅ Analytics startup notification sent")

    async def analytics_loop(self):
        """Main analytics monitoring loop"""
        while True:
            try:
                await asyncio.sleep(900)  # Every 15 minutes
                
                # Send periodic analytics report
                guild = self.bot.get_guild(872042429472178208)
                if guild:
                    council_channel = guild.get_channel(self.council_channel_id)
                    if council_channel:
                        report = await self.generate_analytics_report()
                        await council_channel.send(embed=report)
                        logger.info("📊 Periodic analytics report sent")
                
            except Exception as e:
                logger.error(f"Error in analytics loop: {e}")
                await asyncio.sleep(60)

    def get_summary_stats(self) -> Dict:
        """Get current summary statistics"""
        return {
            'total_api_calls': self.detection_stats['total_api_calls'],
            'total_detections': self.detection_stats['total_detections'],
            'total_notifications': self.detection_stats['total_notifications_sent'],
            'detection_rate': self.detection_stats['detection_rate'],
            'notification_rate': self.detection_stats['notification_rate'],
            'api_performance': self.api_performance,
            'recent_detections_count': len(self.recent_detections),
            'recent_notifications_count': len(self.notifications_sent)
        }

async def main():
    """Main function to run detection analytics"""
    analytics = DetectionAnalytics()
    
    try:
        await analytics.bot.start(os.getenv('DISCORD_TOKEN'))
    except KeyboardInterrupt:
        logger.info("Detection Analytics shutting down...")
    except Exception as e:
        logger.error(f"Detection Analytics error: {e}")
    finally:
        await analytics.bot.close()

if __name__ == "__main__":
    asyncio.run(main())