
#!/usr/bin/env python3
"""
Create a sticky message for the specific message referenced
"""
import asyncio
import discord
import os
import psycopg2
from psycopg2.extras import Json
from datetime import datetime, timezone

# Get the specific message and make it sticky
async def create_sticky_for_message():
    """Create sticky message for the referenced Discord message"""
    
    # Bot setup
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"✅ Connected as {bot.user}")
        
        try:
            # Get the specific message
            guild_id = 872042429472178208
            channel_id = 1373451738379583529  
            message_id = 1400129938627100733
            
            guild = bot.get_guild(guild_id)
            if not guild:
                print(f"❌ Could not find guild {guild_id}")
                return
                
            channel = guild.get_channel(channel_id)
            if not channel:
                print(f"❌ Could not find channel {channel_id}")
                return
                
            # Fetch the specific message
            try:
                target_message = await channel.fetch_message(message_id)
                print(f"✅ Found target message: {target_message.content[:100]}...")
                
                # Create sticky message database entry
                database_url = os.getenv('DATABASE_URL')
                if not database_url:
                    print("❌ No DATABASE_URL found")
                    return
                    
                conn = psycopg2.connect(database_url)
                cur = conn.cursor()
                
                # Ensure sticky_messages table exists
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS sticky_messages (
                        id SERIAL PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        channel_id BIGINT NOT NULL,
                        message_content TEXT NOT NULL,
                        embed_data JSONB,
                        created_by BIGINT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        is_active BOOLEAN DEFAULT TRUE,
                        current_message_id BIGINT,
                        UNIQUE(guild_id, channel_id)
                    )
                """)
                
                # Get message content and embeds
                message_content = target_message.content
                embed_data = None
                
                if target_message.embeds:
                    # Store embed data as JSON
                    embed_data = target_message.embeds[0].to_dict()
                
                # Insert or update sticky message
                cur.execute("""
                    INSERT INTO sticky_messages (guild_id, channel_id, message_content, embed_data, created_by, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (guild_id, channel_id) DO UPDATE SET
                        message_content = EXCLUDED.message_content,
                        embed_data = EXCLUDED.embed_data,
                        last_updated = CURRENT_TIMESTAMP,
                        is_active = TRUE
                """, (guild_id, channel_id, message_content, Json(embed_data) if embed_data else None, target_message.author.id, True))
                
                conn.commit()
                cur.close()
                conn.close()
                
                print(f"✅ Created sticky message for message {message_id}")
                print(f"📝 Content: {message_content[:200]}...")
                if embed_data:
                    print(f"🎨 Embed: {embed_data.get('title', 'No title')}")
                
            except discord.NotFound:
                print(f"❌ Message {message_id} not found")
            except Exception as e:
                print(f"❌ Error processing message: {e}")
                
        except Exception as e:
            print(f"❌ Error: {e}")
        finally:
            await bot.close()
    
    # Start bot
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No DISCORD_BOT_TOKEN found")
        return
        
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Bot error: {e}")

if __name__ == "__main__":
    asyncio.run(create_sticky_for_message())
