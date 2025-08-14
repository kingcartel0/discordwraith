#!/usr/bin/env python3
"""
Manual test to trigger server name rotation and see the lifecycle notification
"""

import asyncio
import discord
import os
import psycopg2
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

async def trigger_manual_rotation():
    """Manually trigger a server name rotation to test the notification"""
    
    database_url = os.getenv('DATABASE_URL')
    discord_token = os.getenv('DISCORD_TOKEN')
    guild_id = 872042429472178208
    
    print("🧪 Testing Server Name Rotation Notification")
    
    # Force update the last_rotation time to make it eligible for rotation
    try:
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        
        # Set last rotation to 2+ hours ago to trigger rotation
        old_time = datetime.now(timezone.utc).replace(hour=datetime.now(timezone.utc).hour - 2)
        
        cursor.execute("""
            UPDATE server_name_config 
            SET last_rotation = %s 
            WHERE guild_id = %s
        """, (old_time, guild_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"✅ Updated last_rotation time to trigger rotation")
        
    except Exception as e:
        print(f"❌ Database update failed: {e}")
        return
    
    # Connect to Discord to check current server name
    intents = discord.Intents.default()
    intents.guilds = True
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        print(f"✅ Connected as {client.user}")
        
        guild = client.get_guild(guild_id)
        if guild:
            print(f"📋 Current server name: {guild.name}")
            print("⏰ Server Name Rotator should detect this guild now for rotation")
            print("🔄 Check the Server Name Rotator workflow logs for activity")
        
        await client.close()
    
    await client.start(discord_token)

if __name__ == "__main__":
    asyncio.run(trigger_manual_rotation())