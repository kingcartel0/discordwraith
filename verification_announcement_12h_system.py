
#!/usr/bin/env python3
"""
12-Hour Verification Announcement System - sends @everyone NEXT ROUND OF VERIFICATIONS every 12 hours
"""

import asyncio
import discord
import os
import psycopg2
from datetime import datetime, timezone
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Discord configuration
GUILD_ID = 872042429472178208
CHANNEL_ID = 1373451738379583529  # visitor-notice channel
DATABASE_URL = os.getenv('DATABASE_URL')

async def should_send_verification_announcement():
    """Check if 12 hours have passed since last verification announcement"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        
        # Create table if it doesn't exist
        cur.execute("""
            CREATE TABLE IF NOT EXISTS verification_announcements_12h (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                channel_id BIGINT NOT NULL,
                last_sent TIMESTAMP WITH TIME ZONE NOT NULL,
                message_id BIGINT,
                is_active BOOLEAN DEFAULT true,
                UNIQUE(guild_id, channel_id)
            )
        """)
        
        # Check last announcement time
        cur.execute("""
            SELECT last_sent FROM verification_announcements_12h 
            WHERE guild_id = %s AND channel_id = %s AND is_active = true
        """, (GUILD_ID, CHANNEL_ID))
        
        result = cur.fetchone()
        conn.close()
        
        if not result:
            return True  # No previous announcement, send first one
            
        last_sent = result[0]
        if last_sent.tzinfo is None:
            last_sent = last_sent.replace(tzinfo=timezone.utc)

        # Check if 12 hours have passed
        time_since = (datetime.now(timezone.utc) - last_sent).total_seconds()
        return time_since >= 43200  # 12 hours = 43200 seconds

    except Exception as e:
        logger.error(f"❌ Error checking announcement timing: {e}")
        return True  # Default to sending if there's an error

async def store_verification_announcement(message_id: int):
    """Store verification announcement in database"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        
        # Insert or update announcement record
        cur.execute("""
            INSERT INTO verification_announcements_12h (guild_id, channel_id, last_sent, message_id, is_active)
            VALUES (%s, %s, %s, %s, true)
            ON CONFLICT (guild_id, channel_id)
            DO UPDATE SET last_sent = %s, message_id = %s, is_active = true
        """, (GUILD_ID, CHANNEL_ID, datetime.now(timezone.utc), message_id, 
              datetime.now(timezone.utc), message_id))
        
        conn.commit()
        conn.close()
        logger.info(f"✅ Stored verification announcement record (Message ID: {message_id})")
        
    except Exception as e:
        logger.error(f"❌ Error storing announcement: {e}")

async def run_verification_announcements():
    """Run verification announcements every 12 hours"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("❌ No Discord token found")
        return

    # Configure intents
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True

    # Initialize bot
    bot = discord.Client(intents=intents)

    @bot.event
    async def on_ready():
        logger.info(f"🤖 12-Hour Verification Announcements connected as {bot.user}")
        
        # Ensure database table exists
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS verification_announcements_12h (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    last_sent TIMESTAMP WITH TIME ZONE NOT NULL,
                    message_id BIGINT,
                    is_active BOOLEAN DEFAULT true,
                    UNIQUE(guild_id, channel_id)
                )
            """)
            conn.commit()
            conn.close()
            logger.info("✅ Database table ready")
        except Exception as e:
            logger.error(f"❌ Database setup error: {e}")

        # Main announcement loop
        while True:
            try:
                # Check if it's time to send an announcement
                should_send = await should_send_verification_announcement()
                if not should_send:
                    # Calculate time remaining until next announcement
                    try:
                        conn = psycopg2.connect(DATABASE_URL)
                        cur = conn.cursor()
                        cur.execute("""
                            SELECT last_sent FROM verification_announcements_12h 
                            WHERE guild_id = %s AND channel_id = %s AND is_active = true
                        """, (GUILD_ID, CHANNEL_ID))
                        result = cur.fetchone()
                        conn.close()

                        if result:
                            last_sent = result[0]
                            if last_sent.tzinfo is None:
                                last_sent = last_sent.replace(tzinfo=timezone.utc)
                            time_since = (datetime.now(timezone.utc) - last_sent).total_seconds()
                            time_remaining = 43200 - time_since  # 12 hours - time passed
                            hours_remaining = int(time_remaining / 3600)
                            minutes_remaining = int((time_remaining % 3600) / 60)
                            logger.info(f"⏳ Next verification announcement in {hours_remaining}h {minutes_remaining}m")
                        else:
                            logger.info("⏳ No previous announcement found, will send initial one.")
                    except Exception as e:
                        logger.error(f"Error checking timing: {e}")

                    await asyncio.sleep(3600)  # Check every hour
                    continue

                # Get guild and channel
                guild = bot.get_guild(GUILD_ID)
                if not guild:
                    logger.warning(f"❌ Guild {GUILD_ID} not found")
                    await asyncio.sleep(600)  # Wait 10 minutes before retry
                    continue

                channel = guild.get_channel(CHANNEL_ID)
                if not channel:
                    logger.warning(f"❌ Channel {CHANNEL_ID} not found")
                    await asyncio.sleep(600)  # Wait 10 minutes before retry
                    continue

                logger.info(f"📢 Sending 12-hour verification announcement to {channel.name}")

                # Send @everyone announcement exactly like the reference
                message = await channel.send("@everyone **NEXT ROUND OF VERIFICATIONS**")
                
                # Store announcement in database
                await store_verification_announcement(message.id)
                
                logger.info(f"✅ Verification announcement sent successfully (Message ID: {message.id})")
                
                # Next announcement time
                next_time = datetime.now(timezone.utc).replace(microsecond=0)
                next_time = next_time.replace(hour=(next_time.hour + 12) % 24, minute=0, second=0)
                logger.info(f"⏰ Next verification announcement scheduled for {next_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")

                # Wait 1 hour before checking again
                await asyncio.sleep(3600)

            except discord.Forbidden:
                logger.error("❌ No permission to send message to this channel")
                await asyncio.sleep(300)  # Wait 5 minutes before retry
            except discord.HTTPException as e:
                logger.error(f"❌ Discord HTTP error: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes before retry
            except Exception as e:
                logger.error(f"❌ Error in announcement loop: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes before retry

    # Start bot
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Bot connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(run_verification_announcements())
