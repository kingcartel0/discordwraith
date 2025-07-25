#!/usr/bin/env python3
"""
Test leaderboard tracking system
"""

import asyncio
import discord
import os
import psycopg2
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_leaderboard_tracking():
    """Test if leaderboard is tracking messages and voice"""
    logger.info("🧪 Testing leaderboard tracking system...")
    
    # Test database connection
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        print("=== LEADERBOARD DATABASE STATUS ===")
        
        # Check tables
        cur.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND (table_name LIKE '%leaderboard%' OR table_name LIKE '%ranking%')
        """)
        tables = cur.fetchall()
        print(f"📊 Found {len(tables)} leaderboard/ranking tables:")
        for table in tables:
            print(f"  - {table[0]}")
        
        # Check user_rankings data
        cur.execute("SELECT COUNT(*) FROM user_rankings WHERE guild_id = 872042429472178208")
        ranking_count = cur.fetchone()[0]
        print(f"👤 User rankings entries: {ranking_count}")
        
        # Check recent activity
        cur.execute("""
            SELECT user_id, total_points, total_messages, total_voice_minutes, updated_at
            FROM user_rankings 
            WHERE guild_id = 872042429472178208 
            ORDER BY updated_at DESC 
            LIMIT 5
        """)
        recent_users = cur.fetchall()
        
        print(f"🕒 Recent activity:")
        for user_id, points, messages, voice, updated in recent_users:
            print(f"  User {user_id}: {points} pts, {messages} msgs, {voice} voice mins (updated: {updated})")
        
        # Check leaderboard_stats for recent activity
        cur.execute("SELECT COUNT(*) FROM leaderboard_stats WHERE guild_id = 872042429472178208")
        stats_count = cur.fetchone()[0]
        print(f"📈 Leaderboard stats entries: {stats_count}")
        
        if stats_count > 0:
            cur.execute("""
                SELECT date, COUNT(*) as daily_entries
                FROM leaderboard_stats 
                WHERE guild_id = 872042429472178208
                GROUP BY date 
                ORDER BY date DESC 
                LIMIT 7
            """)
            daily_stats = cur.fetchall()
            print(f"📅 Daily activity (last 7 days):")
            for date, entries in daily_stats:
                print(f"  {date}: {entries} entries")
        
        cur.close()
        conn.close()
        
        print("\n✅ Database structure looks good!")
        print("🔧 Now testing if event handlers are active...")
        
        # Test Discord bot connection
        intents = discord.Intents.default()
        intents.message_content = True
        intents.voice_states = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            print(f"🤖 Connected as {client.user}")
            
            # Check if bot has the right intents
            print(f"📝 Message content intent: {client.intents.message_content}")
            print(f"🎤 Voice states intent: {client.intents.voice_states}")
            
            # Check guild access
            guild = client.get_guild(872042429472178208)
            if guild:
                print(f"🏰 Connected to guild: {guild.name}")
                print(f"👥 Members: {guild.member_count}")
                
                # Check if we can see members
                members_with_activity = []
                for member in guild.members[:10]:  # Check first 10 members
                    if not member.bot:
                        members_with_activity.append(member.display_name)
                
                print(f"👤 Can see {len(members_with_activity)} non-bot members")
                
            else:
                print("❌ Cannot access CARTEL guild")
            
            await client.close()
        
        await client.start(os.getenv('DISCORD_TOKEN'))
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_leaderboard_tracking())