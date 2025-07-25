#!/usr/bin/env python3
"""
Integrate Persistent Buttons into City Monitoring System
"""

import asyncio
import logging
import os
import psycopg2
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def integrate_city_buttons():
    """Integrate persistent buttons into city monitoring"""
    
    logger.info("🔧 Integrating persistent buttons into city monitoring...")
    
    try:
        # Connect to database and get current city monitoring message
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Get the current city monitoring message ID
        cur.execute("""
            SELECT guild_id, channel_id, message_id 
            FROM city_monitoring 
            WHERE enabled = true AND message_id IS NOT NULL
            LIMIT 1
        """)
        
        result = cur.fetchone()
        if result:
            guild_id, channel_id, message_id = result
            
            # Store persistent view for this message
            view_data = {
                "type": "city_monitoring",
                "components": [
                    {
                        "type": "select",
                        "custom_id": "persistent_interest_select",
                        "placeholder": "Are you interested in joining CARTEL?",
                        "options": [
                            {"label": "Yes, I'm interested in joining!", "value": "interested", "emoji": "✅"},
                            {"label": "Just browsing for now", "value": "browsing", "emoji": "👀"},
                            {"label": "Already a member", "value": "member", "emoji": "🏆"}
                        ]
                    },
                    {
                        "type": "button",
                        "custom_id": "persistent_open_ticket",
                        "label": "🎫 Open Ticket",
                        "style": "green"
                    }
                ]
            }
            
            # Insert/update persistent view
            cur.execute("""
                INSERT INTO persistent_views (message_id, channel_id, guild_id, view_type, view_data)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (message_id) DO UPDATE SET
                    view_data = EXCLUDED.view_data,
                    updated_at = NOW()
            """, (message_id, channel_id, guild_id, "city_monitoring", json.dumps(view_data)))
            
            conn.commit()
            logger.info(f"✅ Integrated persistent buttons for city message {message_id}")
            
            # Also create a backup view registration for the pattern
            cur.execute("""
                INSERT INTO persistent_views (message_id, channel_id, guild_id, view_type, view_data)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (message_id) DO NOTHING
            """, (1398248792125472800, channel_id, guild_id, "city_monitoring", json.dumps(view_data)))
            
            conn.commit()
            logger.info("✅ Added backup persistent view for Discord message reference")
            
        else:
            logger.warning("No active city monitoring message found")
        
        conn.close()
        
        # Verify the views were stored
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        cur.execute("SELECT COUNT(*) FROM persistent_views WHERE view_type = 'city_monitoring'")
        count = cur.fetchone()[0]
        logger.info(f"✅ Total city monitoring persistent views: {count}")
        
        conn.close()
        
    except Exception as e:
        logger.error(f"❌ Error integrating city buttons: {e}")

if __name__ == "__main__":
    asyncio.run(integrate_city_buttons())