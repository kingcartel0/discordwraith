
#!/usr/bin/env python3
"""
Reset stuck verification announcement system
"""

import os
import psycopg2
from datetime import datetime, timezone
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def reset_verification_announcement():
    """Reset the stuck verification announcement"""
    try:
        DATABASE_URL = os.getenv('DATABASE_URL')
        if not DATABASE_URL:
            logger.error("No DATABASE_URL found")
            return

        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()

        guild_id = 872042429472178208
        channel_id = 1373451738379583529

        # Check current state
        cur.execute("""
            SELECT last_sent, message_id FROM verification_announcements_12h 
            WHERE guild_id = %s AND channel_id = %s AND is_active = true
        """, (guild_id, channel_id))

        result = cur.fetchone()
        if result:
            last_sent = result[0]
            message_id = result[1]
            time_since = (datetime.now(timezone.utc) - last_sent).total_seconds()
            logger.info(f"Found stuck announcement: {time_since/3600:.1f} hours old, message ID: {message_id}")

        # Clear all verification announcement records for this guild/channel
        cur.execute("DELETE FROM verification_announcements_12h WHERE guild_id = %s AND channel_id = %s", 
                   (guild_id, channel_id))
        
        deleted_count = cur.rowcount
        conn.commit()
        conn.close()

        logger.info(f"✅ Reset verification announcement system - deleted {deleted_count} stuck records")
        logger.info("🔄 The system will now send a new announcement on next check")

    except Exception as e:
        logger.error(f"❌ Error resetting verification announcement: {e}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(reset_verification_announcement())
