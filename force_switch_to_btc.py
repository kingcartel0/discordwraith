
#!/usr/bin/env python3
"""
Force immediate switch to BTC - bypasses rotation timing
"""

import os
import psycopg2
import asyncio
import discord
import aiohttp
from dotenv import load_dotenv

load_dotenv()

async def force_switch_to_btc():
    """Forcefully switch server name to BTC immediately"""
    database_url = os.getenv('DATABASE_URL')
    discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    guild_id = 872042429472178208
    
    if not database_url or not discord_token:
        print("❌ Missing DATABASE_URL or DISCORD_TOKEN")
        return
    
    try:
        # Connect to database
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        
        # First, deactivate all other crypto templates to prevent conflicts
        cur.execute("""
            UPDATE server_names 
            SET is_active = false 
            WHERE guild_id = %s 
            AND (name_text LIKE '%%eth%%' OR name_text LIKE '%%sol%%' OR name_text LIKE '%%ltc%%' OR name_text LIKE '%%xmr%%')
        """, (guild_id,))
        
        affected_rows = cur.rowcount
        if affected_rows > 0:
            print(f"✅ Deactivated {affected_rows} other crypto templates")
        
        # Then, ensure we have a BTC template
        cur.execute("""
            SELECT id, name_text 
            FROM server_names 
            WHERE guild_id = %s 
            AND is_active = true 
            AND (name_text LIKE '%%btc%%' OR name_text LIKE '%%bitcoin%%')
            ORDER BY id
            LIMIT 1
        """, (guild_id,))
        
        btc_result = cur.fetchone()
        
        if not btc_result:
            # Create BTC template if it doesn't exist
            cur.execute("""
                INSERT INTO server_names (guild_id, name_text, is_active)
                VALUES (%s, '🇺🇸 CARTEL • 𝗯𝘁𝗰 {btc_price}', true)
                RETURNING id
            """, (guild_id,))
            btc_id = cur.fetchone()[0]
            btc_template = '🇺🇸 CARTEL • 𝗯𝘁𝗰 {btc_price}'
            print("✅ Created new BTC template")
        else:
            btc_id, btc_template = btc_result
            print(f"✅ Found existing BTC template: '{btc_template}'")
        
        # Get all active templates to determine correct index
        cur.execute("""
            SELECT id, name_text 
            FROM server_names 
            WHERE guild_id = %s 
            AND is_active = true 
            ORDER BY id
        """, (guild_id,))
        
        all_templates = cur.fetchall()
        
        # Find the index (0-based) of the BTC template
        btc_index = None
        for i, (template_id, text) in enumerate(all_templates):
            if template_id == btc_id:
                btc_index = i
                break
        
        if btc_index is None:
            print("❌ Could not determine BTC template index")
            return
        
        # Update current index to BTC template
        cur.execute("""
            UPDATE server_name_config
            SET current_name_index = %s
            WHERE guild_id = %s
        """, (btc_index, guild_id))
        
        print(f"✅ Set current_name_index to {btc_index} for BTC template")
        
        # Fetch BTC price
        async with aiohttp.ClientSession() as session:
            async with session.get('https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd') as response:
                if response.status == 200:
                    data = await response.json()
                    btc_price = data['bitcoin']['usd']
                    price_str = f"${btc_price:,.0f}" if btc_price >= 1000 else f"${btc_price:.2f}"
                    print(f"💰 Current BTC price: {price_str}")
                else:
                    price_str = "$100,000"  # Fallback
                    print("⚠️ Using fallback BTC price")
        
        # Apply price to template
        new_name = btc_template.replace('{btc_price}', price_str)
        print(f"🎯 Target server name: '{new_name}'")
        
        # Connect to Discord and change server name immediately
        intents = discord.Intents.default()
        intents.guilds = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            try:
                guild = client.get_guild(guild_id)
                if not guild:
                    print("❌ Guild not found")
                    await client.close()
                    return
                
                old_name = guild.name
                print(f"🔄 Changing from '{old_name}' to '{new_name}'")
                
                await guild.edit(name=new_name)
                
                # Update database with successful change
                cur.execute("""
                    UPDATE server_name_config
                    SET last_rotation = NOW()
                    WHERE guild_id = %s
                """, (guild_id,))
                
                conn.commit()
                
                print(f"✅ SUCCESSFULLY CHANGED SERVER NAME TO: '{new_name}'")
                print(f"📊 Database updated with index {btc_index}")
                
            except discord.Forbidden:
                print("❌ Bot lacks permission to change server name")
            except Exception as e:
                print(f"❌ Error changing server name: {e}")
            finally:
                await client.close()
        
        await client.start(discord_token)
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(force_switch_to_btc())
