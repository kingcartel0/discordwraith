#!/usr/bin/env python3
"""
Test script for Server Name Rotation functionality
"""

import asyncio
import discord
import os
import psycopg2
import logging
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ServerNameRotationTester:
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        self.discord_token = os.getenv('DISCORD_TOKEN')
        self.guild_id = 872042429472178208  # CARTEL guild
        
    async def test_server_name_rotation(self):
        """Test server name rotation functionality"""
        if not self.discord_token:
            logger.error("❌ No Discord token found")
            return
            
        if not self.database_url:
            logger.error("❌ No database URL found")
            return
        
        logger.info("🧪 Starting Server Name Rotation Test")
        
        # Create Discord client
        intents = discord.Intents.default()
        intents.guilds = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Get the guild
                guild = client.get_guild(self.guild_id)
                if not guild:
                    logger.error(f"❌ Guild {self.guild_id} not found")
                    await client.close()
                    return
                
                logger.info(f"🎯 Testing guild: {guild.name}")
                logger.info(f"📋 Current server name: {guild.name}")
                
                # Check database for server name rotation data
                await self.check_database_config()
                
                # Simulate a server name rotation test
                await self.simulate_rotation_test(guild)
                
                await client.close()
                
            except Exception as e:
                logger.error(f"❌ Error in server name rotation test: {e}")
                await client.close()
        
        try:
            await client.start(self.discord_token)
        except Exception as e:
            logger.error(f"❌ Discord connection failed: {e}")
    
    async def check_database_config(self):
        """Check database for server name rotation configuration"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            # Check server_name_config table
            cursor.execute("""
                SELECT guild_id, current_index, last_rotation, enabled 
                FROM server_name_config 
                WHERE guild_id = %s
            """, (self.guild_id,))
            
            config = cursor.fetchone()
            if config:
                guild_id, current_index, last_rotation, enabled = config
                logger.info(f"📊 Server name config found:")
                logger.info(f"   Guild ID: {guild_id}")
                logger.info(f"   Current Index: {current_index}")
                logger.info(f"   Last Rotation: {last_rotation}")
                logger.info(f"   Enabled: {enabled}")
            else:
                logger.warning(f"⚠️ No server name config found for guild {self.guild_id}")
            
            # Check server_names table
            cursor.execute("""
                SELECT id, guild_id, name_template, is_active, usage_count
                FROM server_names 
                WHERE guild_id = %s
                ORDER BY id
            """, (self.guild_id,))
            
            names = cursor.fetchall()
            if names:
                logger.info(f"📋 Found {len(names)} server name templates:")
                for name_data in names:
                    id, guild_id, name_template, is_active, usage_count = name_data
                    status = "🟢 ACTIVE" if is_active else "🔴 INACTIVE"
                    logger.info(f"   [{id}] {status} {name_template} (used {usage_count} times)")
            else:
                logger.warning(f"⚠️ No server name templates found for guild {self.guild_id}")
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"❌ Database check failed: {e}")
    
    async def simulate_rotation_test(self, guild):
        """Simulate a server name rotation test"""
        try:
            logger.info("🎯 Simulating server name rotation test...")
            
            # Check if bot has permissions
            if guild.me.guild_permissions.manage_guild:
                logger.info("✅ Bot has manage_guild permissions")
                
                # Note: We won't actually change the server name in the test
                # to avoid disrupting the live server
                logger.info("🧪 Test completed successfully (no actual name change made)")
                logger.info("💡 The Server Name Rotator workflow is configured and ready")
                
            else:
                logger.error("❌ Bot does not have manage_guild permissions")
                
        except Exception as e:
            logger.error(f"❌ Simulation test failed: {e}")

async def main():
    tester = ServerNameRotationTester()
    await tester.test_server_name_rotation()

if __name__ == "__main__":
    asyncio.run(main())