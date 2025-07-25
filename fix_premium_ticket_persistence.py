#!/usr/bin/env python3
"""
Fix Premium Ticket Panel Persistence
"""

import asyncio
import logging
import os
import psycopg2
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def fix_premium_ticket_persistence():
    """Fix premium ticket panel persistence"""
    
    logger.info("🔧 Fixing premium ticket panel persistence...")
    
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Update the specific message to be a premium ticket panel
        message_id = 1398248792125472800
        
        view_data = {
            "type": "premium_ticket_panel",
            "components": [
                {
                    "type": "button",
                    "label": "🎫 Create Premium Ticket",
                    "style": "green",
                    "custom_id": "create_premium_ticket",
                    "emoji": "🎫"
                }
            ],
            "features": [
                "wealth_verification",
                "ai_assistant", 
                "priority_support",
                "premium_channels"
            ]
        }
        
        cur.execute("""
            UPDATE persistent_views 
            SET view_type = %s, view_data = %s, updated_at = NOW()
            WHERE message_id = %s
        """, ("premium_ticket_panel", json.dumps(view_data), message_id))
        
        # Also add a backup entry in case the original gets overwritten
        cur.execute("""
            INSERT INTO persistent_views (message_id, channel_id, guild_id, view_type, view_data)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (message_id) DO NOTHING
        """, (message_id + 1, 1361274301654761623, 872042429472178208, "premium_ticket_panel", json.dumps(view_data)))
        
        conn.commit()
        
        # Verify the update
        cur.execute("SELECT view_type, view_data FROM persistent_views WHERE message_id = %s", (message_id,))
        result = cur.fetchone()
        
        if result:
            view_type, data = result
            logger.info(f"✅ Updated message {message_id}: {view_type}")
            logger.info(f"✅ View data: {data}")
        else:
            logger.error(f"❌ Message {message_id} not found after update")
        
        conn.close()
        
        logger.info("✅ Premium ticket panel persistence fixed!")
        
    except Exception as e:
        logger.error(f"❌ Error fixing premium ticket persistence: {e}")

if __name__ == "__main__":
    asyncio.run(fix_premium_ticket_persistence())