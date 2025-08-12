
#!/usr/bin/env python3
"""
Switch current server name to BTC
"""

import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def switch_current_to_btc():
    """Switch current server name to BTC template"""
    database_url = os.getenv('DATABASE_URL')
    
    if not database_url:
        print("❌ DATABASE_URL not found")
        return
    
    try:
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        
        # Find a BTC template in the server names
        cur.execute("""
            SELECT name_order, name_text 
            FROM server_names 
            WHERE guild_id = 872042429472178208 
            AND is_active = true 
            AND (name_text LIKE '%btc%' OR name_text LIKE '%bitcoin%')
            LIMIT 1
        """)
        
        btc_result = cur.fetchone()
        
        if btc_result:
            btc_index, btc_template = btc_result
            # Update current index to the BTC template
            cur.execute("""
                UPDATE server_name_config
                SET current_name_index = %s
                WHERE guild_id = 872042429472178208
            """, (btc_index - 1,))  # Subtract 1 because name_order is 1-based but index is 0-based
            
            print(f"✅ Switched to BTC template: '{btc_template}'")
            print(f"📊 Updated current index to: {btc_index - 1}")
        else:
            # Check if any server name exists, if so update the first one to BTC
            cur.execute("""
                SELECT name_order FROM server_names 
                WHERE guild_id = 872042429472178208 
                AND is_active = true 
                ORDER BY name_order 
                LIMIT 1
            """)
            
            existing_result = cur.fetchone()
            
            if existing_result:
                # Update existing first template to BTC
                existing_order = existing_result[0]
                cur.execute("""
                    UPDATE server_names 
                    SET name_text = '🇺🇸 CARTEL • 𝗯𝘁𝗰 {btc_price}'
                    WHERE guild_id = 872042429472178208 AND name_order = %s
                """, (existing_order,))
                
                # Set current index to this template (0-based indexing)
                cur.execute("""
                    UPDATE server_name_config
                    SET current_name_index = %s
                    WHERE guild_id = 872042429472178208
                """, (existing_order - 1,))
                
                print(f"✅ Updated existing template to BTC and set as current")
                print(f"📊 Updated current index to: {existing_order - 1}")
            else:
                # Insert new BTC template
                cur.execute("""
                    INSERT INTO server_names (guild_id, name_text, name_order, is_active)
                    VALUES (872042429472178208, '🇺🇸 CARTEL • 𝗯𝘁𝗰 {btc_price}', 1, true)
                """)
                
                # Set current index to 0 (first template)
                cur.execute("""
                    UPDATE server_name_config
                    SET current_name_index = 0
                    WHERE guild_id = 872042429472178208
                """)
                
                print("✅ Created new BTC template and set as current")
                print("📊 Updated current index to: 0")
        
        conn.commit()
        conn.close()
        
        print("🔄 Current server name will update to BTC on next price refresh cycle")
        
    except Exception as e:
        print(f"❌ Error switching to BTC: {e}")

if __name__ == "__main__":
    switch_current_to_btc()
