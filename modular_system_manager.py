#!/usr/bin/env python3
"""
Modular System Manager - Initialize and manage all bot modules
"""

import asyncio
import logging
import discord
from discord.ext import commands
import os
from datetime import datetime
from dotenv import load_dotenv

# Setup
load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix='!mod_', intents=intents)

class ModularSystemManager:
    """Manages all modular bot systems"""
    
    def __init__(self, bot):
        self.bot = bot
        self.modules = {}
        self.tasks = {}
        
    async def initialize_all_modules(self):
        """Initialize all bot modules"""
        logger.info("🚀 Initializing modular bot systems...")
        
        try:
            # Import modules
            from modules.city_monitor import get_city_monitor
            from modules.price_refresh import get_price_refresh
            from modules.diagnostics import get_diagnostics
            
            # Initialize modules
            self.modules['city_monitor'] = get_city_monitor(self.bot)
            self.modules['price_refresh'] = get_price_refresh(self.bot)
            self.modules['diagnostics'] = get_diagnostics(self.bot)
            
            # Initialize each module
            for name, module in self.modules.items():
                if hasattr(module, 'initialize'):
                    success = await module.initialize()
                    if success:
                        logger.info(f"✅ {name} initialized successfully")
                    else:
                        logger.error(f"❌ {name} initialization failed")
            
            logger.info("✅ All modules initialized")
            
        except Exception as e:
            logger.error(f"❌ Module initialization error: {e}")
    
    async def start_all_modules(self):
        """Start all background tasks"""
        logger.info("▶️ Starting all module background tasks...")
        
        try:
            # Start city monitor
            if 'city_monitor' in self.modules:
                tasks = await self.modules['city_monitor'].start()
                if tasks:
                    self.tasks['city_monitor'] = tasks
                    logger.info("✅ City monitor tasks started")
                    # Keep references to prevent garbage collection
                    for task in tasks:
                        task.add_done_callback(lambda t: logger.error(f"🚨 City monitor task ended: {t.exception()}"))
            
            # Start price refresh with enhanced error handling
            if 'price_refresh' in self.modules:
                try:
                    logger.info("💰 Attempting to start price refresh module...")
                    task = await self.modules['price_refresh'].start()
                    if task:
                        self.tasks['price_refresh'] = task
                        logger.info("✅ Price refresh task started successfully")
                        # Keep reference to prevent garbage collection
                        task.add_done_callback(lambda t: logger.error(f"🚨 Price refresh task ended: {t.exception()}") if t.exception() else logger.info("Price refresh task completed normally"))
                    else:
                        logger.error("❌ Price refresh task not created - module.start() returned None")
                        # Try to manually create the task
                        if hasattr(self.modules['price_refresh'], 'refresh_loop'):
                            logger.info("💰 Manually creating price refresh task...")
                            manual_task = asyncio.create_task(self.modules['price_refresh'].refresh_loop())
                            self.tasks['price_refresh'] = manual_task
                            logger.info("✅ Manual price refresh task created")
                except Exception as e:
                    logger.error(f"❌ Failed to start price refresh: {e}")
                    import traceback
                    logger.error(f"❌ Price refresh error details: {traceback.format_exc()}")
            
            # Configure CARTEL guild for price refresh
            if 'price_refresh' in self.modules:
                await self.modules['price_refresh'].configure_guild(
                    guild_id=872042429472178208,
                    template="🇫🇷 CARTEL • ltc {ltc_price}",
                    enabled=True,
                    interval=180
                )
                logger.info("✅ CARTEL guild configured for price refresh")
            
            logger.info("✅ All background tasks started")
            
        except Exception as e:
            logger.error(f"❌ Task startup error: {e}")
    
    async def run_diagnostics(self):
        """Run system diagnostics"""
        if 'diagnostics' in self.modules:
            report = await self.modules['diagnostics'].generate_diagnostic_report()
            logger.info(f"📋 DIAGNOSTICS:\n{report}")
            return report
        return "Diagnostics module not available"
    
    async def auto_fix(self):
        """Attempt to auto-fix system issues"""
        if 'diagnostics' in self.modules:
            result = await self.modules['diagnostics'].auto_fix_issues()
            logger.info(f"🔧 Auto-fix result: {result}")
            return result
        return {"error": "Diagnostics module not available"}
    
    async def stop_all_modules(self):
        """Stop all modules gracefully"""
        logger.info("🛑 Stopping all modules...")
        
        # Stop tasks
        for name, task_set in self.tasks.items():
            if isinstance(task_set, (list, tuple)):
                for task in task_set:
                    if not task.done():
                        task.cancel()
            else:
                if not task_set.done():
                    task_set.cancel()
        
        # Stop modules
        for name, module in self.modules.items():
            if hasattr(module, 'stop'):
                await module.stop()
                logger.info(f"✅ {name} stopped")
        
        logger.info("✅ All modules stopped")

# Global manager instance
manager = ModularSystemManager(bot)

async def send_system_notification(event_type: str, details: str = ""):
    """Send system notifications to lifecycle channel"""
    try:
        import psycopg2
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        cur.execute("""
            SELECT lifecycle_channel_id FROM guild_config 
            WHERE guild_id = 872042429472178208
        """)
        result = cur.fetchone()
        conn.close()
        
        if not result or not result[0]:
            return
            
        channel = bot.get_channel(result[0])
        if not channel:
            return
        
        # Create embed based on event type
        if event_type == "startup":
            embed = discord.Embed(
                title="🚀 Modular Bot System Started",
                description="All systems are now online and operational",
                color=0x00ff00,
                timestamp=datetime.utcnow()
            )
            embed.add_field(
                name="📊 System Status",
                value="```yaml\nBot: 🟢 Online\nCity Monitor: 🟢 Active\nPrice Refresh: 🟢 Active\nDiagnostics: 🟢 Running```",
                inline=False
            )
            embed.add_field(
                name="🌐 Connected Servers",
                value=f"**{len(bot.guilds)} guilds**",
                inline=True
            )
            
        elif event_type == "shutdown":
            embed = discord.Embed(
                title="🔴 Modular Bot System Shutdown",
                description="All systems are shutting down",
                color=0xff0000,
                timestamp=datetime.utcnow()
            )
            embed.add_field(
                name="📊 System Status",
                value="```yaml\nBot: 🔴 Offline\nCity Monitor: 🔴 Stopped\nPrice Refresh: 🔴 Stopped\nDiagnostics: 🔴 Stopped```",
                inline=False
            )
        
        if details:
            embed.add_field(name="ℹ️ Details", value=details, inline=False)
        
        embed.set_footer(
            text="🤖 Modular Bot System",
            icon_url=bot.user.avatar.url if bot.user and bot.user.avatar else None
        )
        
        await channel.send(embed=embed)
        logger.info(f"✅ Sent system {event_type} notification to lifecycle channel")
        
    except Exception as e:
        logger.error(f"❌ Failed to send system notification: {e}")

@bot.event
async def on_ready():
    """Bot ready event"""
    logger.info(f"🤖 {bot.user} connected to Discord!")
    logger.info(f"📊 Connected to {len(bot.guilds)} guilds")
    
    # Send startup notification
    await send_system_notification("startup", f"Connected to {len(bot.guilds)} guilds")
    
    # Initialize and start all modules
    await manager.initialize_all_modules()
    await manager.start_all_modules()
    
    # Run initial diagnostics
    await asyncio.sleep(5)  # Wait for systems to stabilize
    await manager.run_diagnostics()

@bot.command(name='diagnostics')
async def diagnostics_command(ctx):
    """Run system diagnostics"""
    if ctx.author.guild_permissions.administrator:
        report = await manager.run_diagnostics()
        
        # Split long reports
        if len(report) > 1900:
            chunks = [report[i:i+1900] for i in range(0, len(report), 1900)]
            for chunk in chunks:
                await ctx.send(f"```\n{chunk}\n```")
        else:
            await ctx.send(f"```\n{report}\n```")
    else:
        await ctx.send("❌ Administrator permissions required")

@bot.command(name='autofix')
async def autofix_command(ctx):
    """Attempt to auto-fix system issues"""
    if ctx.author.guild_permissions.administrator:
        result = await manager.auto_fix()
        
        embed = discord.Embed(
            title="🔧 Auto-Fix Results",
            color=0x00ff00 if result['error_count'] == 0 else 0xffaa00
        )
        
        if result['fixes_applied']:
            embed.add_field(
                name="✅ Fixes Applied",
                value="\n".join([f"• {fix}" for fix in result['fixes_applied']]),
                inline=False
            )
        
        if result['errors']:
            embed.add_field(
                name="❌ Errors",
                value="\n".join([f"• {error}" for error in result['errors']]),
                inline=False
            )
        
        embed.add_field(
            name="📊 Summary",
            value=f"Fixes: {result['success_count']} | Errors: {result['error_count']}",
            inline=False
        )
        
        await ctx.send(embed=embed)
    else:
        await ctx.send("❌ Administrator permissions required")

async def main():
    """Main function"""
    try:
        token = os.getenv('DISCORD_BOT_TOKEN')
        if not token:
            logger.error("❌ DISCORD_BOT_TOKEN not found in environment")
            return
        
        logger.info("🚀 Starting Modular Bot System...")
        await bot.start(token)
        
    except KeyboardInterrupt:
        logger.info("👋 Shutdown requested")
    except Exception as e:
        logger.error(f"❌ Bot error: {e}")
    finally:
        # Send shutdown notification
        await send_system_notification("shutdown", "System shutdown requested")
        await manager.stop_all_modules()
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())