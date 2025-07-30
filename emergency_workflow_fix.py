
#!/usr/bin/env python3
"""
Emergency fix for workflow failures - addresses the main issues causing problems
"""

import discord
from discord.ext import commands
import asyncio
import logging
import os
import psycopg2
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmergencyBot:
    def __init__(self):
        self.token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        self.database_url = os.getenv('DATABASE_URL')
        
        # Create bot with minimal intents to avoid issues
        intents = discord.Intents.default()
        intents.message_content = True
        
        self.bot = commands.Bot(
            command_prefix='!',
            intents=intents,
            help_command=None
        )
        
        self.setup_events()
        self.setup_commands()
    
    def setup_events(self):
        @self.bot.event
        async def on_ready():
            logger.info(f"✅ Emergency bot connected as {self.bot.user}")
            logger.info(f"🎯 Bot is in {len(self.bot.guilds)} guilds")
            
            # Set simple status
            await self.bot.change_presence(
                status=discord.Status.online,
                activity=discord.Activity(
                    type=discord.ActivityType.watching,
                    name="Emergency Recovery Mode"
                )
            )
            
            # Fix database issues
            await self.fix_database_issues()
            
            # Register minimal commands
            await self.register_emergency_commands()
            
            logger.info("🚀 Emergency recovery system ready")
    
    def setup_commands(self):
        @self.bot.tree.command(name="emergency-status", description="Check emergency system status")
        async def emergency_status(interaction: discord.Interaction):
            embed = discord.Embed(
                title="🚨 Emergency Recovery Status",
                description="Emergency systems are active",
                color=0xff9900
            )
            embed.add_field(name="Status", value="✅ Online", inline=True)
            embed.add_field(name="Database", value="🔧 Fixing", inline=True)
            embed.add_field(name="Commands", value="🔄 Registering", inline=True)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def fix_database_issues(self):
        """Fix critical database issues"""
        try:
            if not self.database_url:
                logger.error("❌ No database URL found")
                return
            
            conn = psycopg2.connect(self.database_url)
            conn.autocommit = True
            cur = conn.cursor()
            
            # Kill long-running transactions
            cur.execute("""
                SELECT pg_terminate_backend(pid)
                FROM pg_stat_activity
                WHERE datname = current_database()
                AND pid <> pg_backend_pid()
                AND state in ('idle in transaction', 'idle in transaction (aborted)')
                AND state_change < now() - interval '1 minute';
            """)
            
            # Fix city monitoring table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS city_monitoring_fixed (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    message_id BIGINT,
                    current_city_index INTEGER DEFAULT 0,
                    last_rotation TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                );
            """)
            
            # Create minimal guild config table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS guild_config_minimal (
                    guild_id BIGINT PRIMARY KEY,
                    lifecycle_channel_id BIGINT,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                );
            """)
            
            conn.close()
            logger.info("✅ Emergency database fixes applied")
            
        except Exception as e:
            logger.error(f"❌ Database fix failed: {e}")
    
    async def register_emergency_commands(self):
        """Register essential commands only"""
        try:
            # Add verification command
            @self.bot.tree.command(name="verify", description="🚀 Emergency verification")
            @discord.app_commands.describe(handle="Your RSI handle")
            async def verify(interaction: discord.Interaction, handle: str):
                embed = discord.Embed(
                    title="🚀 Emergency Verification",
                    description=f"Verification initiated for: `{handle}`",
                    color=0x00ff00
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Add status command
            @self.bot.tree.command(name="status", description="📊 System status")
            async def status(interaction: discord.Interaction):
                embed = discord.Embed(
                    title="📊 System Status",
                    description="Emergency mode active",
                    color=0x0099ff
                )
                embed.add_field(name="Bot Status", value="🟢 Online", inline=True)
                embed.add_field(name="Mode", value="🚨 Emergency", inline=True)
                await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Sync commands
            synced = await self.bot.tree.sync()
            logger.info(f"✅ Synced {len(synced)} emergency commands")
            
        except Exception as e:
            logger.error(f"❌ Command registration failed: {e}")
    
    async def run(self):
        """Run the emergency bot"""
        try:
            if not self.token:
                logger.error("❌ No Discord token found")
                return
            
            logger.info("🚀 Starting emergency recovery bot...")
            await self.bot.start(self.token)
            
        except Exception as e:
            logger.error(f"❌ Emergency bot failed: {e}")

async def main():
    """Main emergency recovery function"""
    emergency_bot = EmergencyBot()
    await emergency_bot.run()

if __name__ == "__main__":
    asyncio.run(main())
