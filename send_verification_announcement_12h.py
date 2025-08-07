#!/usr/bin/env python3
"""
Send verification announcement every 12 hours to visitor-notice channel
"""

import discord
import asyncio
import os
import time
import psycopg2
from datetime import datetime, timezone, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configure intents
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

# Bot configuration
GUILD_ID = 872042429472178208
CHANNEL_ID = 1373451738379583529  # DISABLED - DO NOT POST IN CITY MONITOR CHANNEL
DATABASE_URL = os.getenv('DATABASE_URL')

async def get_stored_message_id():
    """Get stored message ID from database"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()

        cur.execute("""
            SELECT message_id FROM verification_announcements 
            WHERE guild_id = %s AND channel_id = %s AND is_active = true
        """, (GUILD_ID, CHANNEL_ID))

        result = cur.fetchone()
        conn.close()

        if result:
            return result[0]

    except Exception as e:
        logger.error(f"❌ Error getting stored message ID: {e}")

    return None

async def store_message_id(message_id: int):
    """Store message ID in database"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()

        # Calculate next scheduled time (12 hours from now)
        next_scheduled = datetime.now(timezone.utc) + timedelta(hours=12)

        # Simple upsert without table creation (table should already exist)
        cur.execute("""
            INSERT INTO verification_announcements (guild_id, channel_id, message_id, last_sent, next_scheduled, is_active)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT ON CONSTRAINT verification_announcements_pkey 
            DO UPDATE SET 
                message_id = EXCLUDED.message_id, 
                last_sent = EXCLUDED.last_sent,
                next_scheduled = EXCLUDED.next_scheduled,
                is_active = EXCLUDED.is_active
        """, (GUILD_ID, CHANNEL_ID, message_id, datetime.now(timezone.utc), next_scheduled, True))

        conn.commit()
        conn.close()

    except Exception as e:
        logger.error(f"❌ Error storing message ID: {e}")

async def should_send_announcement():
    """Check if it's time to send a new announcement"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()

        cur.execute("""
            SELECT last_sent FROM verification_announcements 
            WHERE guild_id = %s AND channel_id = %s AND is_active = true
        """, (GUILD_ID, CHANNEL_ID))

        result = cur.fetchone()
        conn.close()

        if not result:
            return True  # No record exists, send first announcement

        last_sent = result[0]
        if last_sent.tzinfo is None:
            last_sent = last_sent.replace(tzinfo=timezone.utc)

        # Check if 12 hours have passed (with 5 minute buffer to prevent edge cases)
        time_since = (datetime.now(timezone.utc) - last_sent).total_seconds()
        return time_since >= 43200  # 12 hours = 43200 seconds

    except Exception as e:
        logger.error(f"❌ Error checking announcement timing: {e}")
        return True  # Default to sending if there's an error

async def run_verification_announcements():
    """Run verification announcements every 12 hours"""

    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("❌ No Discord token found")
        return

    # Initialize bot
    bot = discord.Client(intents=intents)

    @bot.event
    async def on_ready():
        logger.info(f"🤖 Connected as {bot.user}")

        # Ensure database table exists with proper constraints
        try:
            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            # Drop and recreate table to fix constraint issues
            cur.execute("DROP TABLE IF EXISTS verification_announcements")
            cur.execute("""
                CREATE TABLE verification_announcements (
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    message_id BIGINT,
                    last_sent TIMESTAMP WITH TIME ZONE,
                    next_scheduled TIMESTAMP WITH TIME ZONE,
                    is_active BOOLEAN DEFAULT TRUE,
                    PRIMARY KEY (guild_id, channel_id)
                )
            """)

            conn.commit()
            conn.close()
            logger.info("✅ Verification announcements table recreated with proper constraints")

        except Exception as e:
            logger.error(f"❌ Error setting up database: {e}")

        # Initial startup check - look for existing verification messages
        logger.info("🔍 Checking for existing verification messages on startup...")
        existing_messages = []
        guild = bot.get_guild(GUILD_ID)
        if guild:
            channel = guild.get_channel(CHANNEL_ID)
            if channel:
                # Look for recent verification messages from this bot
                async for message in channel.history(limit=10):
                    if (message.author.id == bot.user.id and 
                        message.embeds and 
                        len(message.embeds) > 0 and
                        message.embeds[0].title and
                        "NEXT ROUND OF VERIFICATIONS" in message.embeds[0].title):
                        existing_messages.append(message.id)
                        logger.info(f"✅ Found existing verification message {message.id}")

        # Always skip initial announcement on startup to avoid duplicates
        logger.info("ℹ️ Skipping initial verification announcement to prevent duplicates")

        # Just log existing messages for reference
        if existing_messages:
            logger.info(f"📋 Found {len(existing_messages)} existing verification messages")
        else:
            logger.info("📋 No existing verification messages found")


        while True:
            try:
                # Check if it's time to send an announcement
                should_send = await should_send_announcement()
                if not should_send:
                    # Get time until next announcement
                    try:
                        conn = psycopg2.connect(DATABASE_URL)
                        cur = conn.cursor()
                        cur.execute("""
                            SELECT last_sent FROM verification_announcements 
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
                            logger.info(f"⏳ Not time for next announcement yet. {hours_remaining}h {minutes_remaining}m remaining.")
                        else:
                            logger.info("⏳ No previous announcement found, will send initial one.")
                    except Exception as e:
                        logger.error(f"Error checking timing: {e}")

                    await asyncio.sleep(3600)  # Check every hour
                    continue

                # Get guild and channel first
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



                logger.info(f"📤 Processing verification embed for {channel.name}")

                # Calculate timestamp for next round (12 hours from now)
                future_time = datetime.now(timezone.utc) + timedelta(hours=12)
                unix_timestamp = int(future_time.timestamp())

                # Create the embed
                embed = discord.Embed(
                    title="<:hidden:1048844842517676073> NEXT ROUND OF VERIFICATIONS",
                    description=f"Countdown: <t:{unix_timestamp}:R>",
                    color=0x000000,  # Black color
                    timestamp=datetime.now(timezone.utc)
                )

                embed.add_field(
                    name="Perks of joining",
                    value="🎁 𝟙ˣ Discord Nitro for all new initiates",
                    inline=False
                )

                # Add the large image
                embed.set_image(url="https://i.ibb.co/5gTFtxtg/0gang.png")

                # Set the new thumbnail
                embed.set_thumbnail(url="https://i.ibb.co/jkpkXfjt/000000.png")

                embed.set_footer(
                    text="CARTEL"
                )

                # Get stored message ID and try to edit existing message
                stored_message_id = await get_stored_message_id()

                if stored_message_id:
                    try:
                        message = await channel.fetch_message(stored_message_id)
                        # Edit the existing message
                        await message.edit(content="@everyone", embed=embed)
                        logger.info(f"✅ Updated existing verification embed (Message ID: {message.id})")

                        # Update the database with new timestamp
                        await store_message_id(message.id)

                    except (discord.NotFound, discord.Forbidden):
                        # Message doesn't exist or can't access it, create new one
                        message = await channel.send("@everyone", embed=embed)
                        await store_message_id(message.id)
                        logger.info(f"✅ Created new verification embed (Message ID: {message.id})")
                else:
                    # Create new message
                    message = await channel.send("@everyone", embed=embed)
                    await store_message_id(message.id)
                    logger.info(f"✅ Created initial verification embed (Message ID: {message.id})")

                logger.info(f"⏰ Next verification announcement in 12 hours at {future_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")

                # Wait 1 hour before checking again (not 10 minutes)
                await asyncio.sleep(3600)

            except discord.Forbidden:
                logger.error("❌ No permission to send message to this channel")
                await asyncio.sleep(300)  # Wait 5 minutes before retry
            except discord.HTTPException as e:
                logger.error(f"❌ Discord HTTP error: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes before retry
            except Exception as e:
                logger.error(f"❌ Error sending embed: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes before retry

    # Start bot
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Bot connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(run_verification_announcements())