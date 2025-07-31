
#!/usr/bin/env python3
"""
Clean up duplicate city monitoring messages
"""

import asyncio
import logging
import os
import discord
import psycopg2
from psycopg2.extras import RealDictCursor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def cleanup_duplicate_city_messages():
    """Clean up duplicate city monitoring messages"""
    
    logger.info("🧹 Cleaning up duplicate city monitoring messages...")
    
    try:
        # Get Discord token
        discord_token = os.getenv('DISCORD_BOT_TOKEN')
        if not discord_token:
            logger.error("❌ DISCORD_BOT_TOKEN not found")
            return False
            
        # Create minimal Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Target channel
                guild_id = 872042429472178208  # CARTEL guild
                channel_id = 1373451738379583529  # Status channel
                
                guild = client.get_guild(guild_id)
                if not guild:
                    logger.error(f"Guild {guild_id} not found")
                    await client.close()
                    return
                    
                channel = guild.get_channel(channel_id)
                if not channel:
                    logger.error(f"Channel {channel_id} not found")
                    await client.close()
                    return
                    
                logger.info(f"📍 Found channel: {channel.name}")
                
                # Get recent messages from the bot
                bot_messages = []
                async for message in channel.history(limit=50):
                    if message.author.id == client.user.id and message.embeds:
                        # Check if it's a city monitoring message
                        embed = message.embeds[0]
                        if any(field.name and ('Weather' in field.name or 'Airport' in field.name) for field in embed.fields):
                            bot_messages.append(message)
                
                logger.info(f"🔍 Found {len(bot_messages)} city monitoring messages")
                
                # Keep only the most recent one, delete the rest
                if len(bot_messages) > 1:
                    # Sort by creation time (newest first)
                    bot_messages.sort(key=lambda m: m.created_at, reverse=True)
                    
                    # Keep the first (newest), delete the rest
                    keep_message = bot_messages[0]
                    delete_messages = bot_messages[1:]
                    
                    logger.info(f"📌 Keeping message {keep_message.id}")
                    logger.info(f"🗑️ Deleting {len(delete_messages)} duplicate messages")
                    
                    for message in delete_messages:
                        try:
                            await message.delete()
                            logger.info(f"✅ Deleted duplicate message {message.id}")
                            await asyncio.sleep(1)  # Rate limit protection
                        except Exception as e:
                            logger.error(f"❌ Failed to delete message {message.id}: {e}")
                    
                    # Update database to point to the kept message
                    try:
                        database_url = os.getenv('DATABASE_URL')
                        conn = psycopg2.connect(database_url)
                        cur = conn.cursor()
                        
                        cur.execute("""
                            INSERT INTO city_monitoring_messages (guild_id, channel_id, message_id, last_updated)
                            VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                            ON CONFLICT (guild_id, channel_id) DO UPDATE SET
                                message_id = EXCLUDED.message_id,
                                last_updated = CURRENT_TIMESTAMP
                        """, (guild_id, channel_id, keep_message.id))
                        
                        conn.commit()
                        conn.close()
                        logger.info(f"📊 Updated database to track message {keep_message.id}")
                        
                    except Exception as e:
                        logger.error(f"❌ Database update failed: {e}")
                        
                else:
                    logger.info("✅ No duplicate messages found")
                
                logger.info("🧹 Cleanup completed successfully")
                
            except Exception as e:
                logger.error(f"❌ Error during cleanup: {e}")
                import traceback
                traceback.print_exc()
            finally:
                await client.close()
        
        # Connect and run
        await client.start(discord_token)
        
    except Exception as e:
        logger.error(f"❌ Critical error in cleanup: {e}")
        return False
    
    return True

if __name__ == "__main__":
    asyncio.run(cleanup_duplicate_city_messages())
