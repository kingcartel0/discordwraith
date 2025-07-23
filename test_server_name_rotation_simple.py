#!/usr/bin/env python3
"""
Simple test for server name rotation functionality
"""
import os
import sys
import asyncio
import psycopg2
from datetime import datetime, timedelta
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_database_connection():
    """Test PostgreSQL database connection"""
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        print("❌ DATABASE_URL not found")
        return False
    
    try:
        conn = psycopg2.connect(database_url)
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            print("✅ Database connection successful")
            return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def check_server_names():
    """Check existing server names configuration"""
    database_url = os.getenv('DATABASE_URL')
    
    try:
        conn = psycopg2.connect(database_url)
        with conn.cursor() as cursor:
            # Check server names
            cursor.execute("""
                SELECT guild_id, name_text, name_order, is_active, usage_count, last_used 
                FROM server_names 
                ORDER BY guild_id, name_order
            """)
            names = cursor.fetchall()
            
            if names:
                print(f"✅ Found {len(names)} server names:")
                for guild_id, name_text, order, active, count, last_used in names:
                    status = "ACTIVE" if active else "INACTIVE"
                    print(f"   Guild {guild_id} [{order}]: {name_text} ({status}, used {count} times)")
                    if last_used:
                        print(f"      Last used: {last_used}")
                return True
            else:
                print("❌ No server names found")
                return False
                
    except Exception as e:
        print(f"❌ Error checking server names: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def test_rotation_logic():
    """Test rotation logic without actually changing Discord server name"""
    database_url = os.getenv('DATABASE_URL')
    
    try:
        conn = psycopg2.connect(database_url)
        with conn.cursor() as cursor:
            # Get the first guild with server names
            cursor.execute("""
                SELECT guild_id, name_text, name_order, last_used 
                FROM server_names 
                WHERE is_active = true 
                ORDER BY guild_id, name_order 
                LIMIT 5
            """)
            names = cursor.fetchall()
            
            if not names:
                print("❌ No active server names found for testing")
                return False
            
            guild_id = names[0][0]
            print(f"📊 Testing rotation for guild {guild_id}")
            
            # Find current name (most recently used)
            cursor.execute("""
                SELECT name_order, name_text, last_used 
                FROM server_names 
                WHERE guild_id = %s AND is_active = true 
                ORDER BY last_used DESC NULLS LAST
                LIMIT 1
            """, (guild_id,))
            
            current = cursor.fetchone()
            if current:
                current_order, current_name, last_used = current
                print(f"📍 Current name: [{current_order}] {current_name}")
                if last_used:
                    time_since = datetime.now() - last_used
                    print(f"⏰ Last rotation: {time_since} ago")
                
                # Find next name in sequence
                cursor.execute("""
                    SELECT name_order, name_text 
                    FROM server_names 
                    WHERE guild_id = %s AND is_active = true AND name_order > %s
                    ORDER BY name_order 
                    LIMIT 1
                """, (guild_id, current_order))
                
                next_name = cursor.fetchone()
                if not next_name:
                    # Wrap around to first name
                    cursor.execute("""
                        SELECT name_order, name_text 
                        FROM server_names 
                        WHERE guild_id = %s AND is_active = true
                        ORDER BY name_order 
                        LIMIT 1
                    """, (guild_id,))
                    next_name = cursor.fetchone()
                
                if next_name:
                    next_order, next_text = next_name
                    print(f"➡️ Next name would be: [{next_order}] {next_text}")
                    
                    # Test crypto price replacement
                    if '{' in next_text and '}' in next_text:
                        print("💰 This name includes crypto price placeholders")
                        # Simple test replacement
                        test_name = next_text.replace('{btc_price}', '$45,678').replace('{eth_price}', '$2,789').replace('{sol_price}', '$127')
                        print(f"📝 With test prices: {test_name}")
                    
                    print("✅ Rotation logic test successful!")
                    return True
                else:
                    print("❌ No next name found")
                    return False
            else:
                print("❌ No current name found")
                return False
                
    except Exception as e:
        print(f"❌ Error testing rotation logic: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def main():
    print("🔄 TESTING SERVER NAME ROTATION SYSTEM")
    print("=" * 50)
    
    # Test 1: Database connection
    print("\n1️⃣ Testing database connection...")
    if not test_database_connection():
        return
    
    # Test 2: Check server names
    print("\n2️⃣ Checking server names configuration...")
    if not check_server_names():
        return
    
    # Test 3: Test rotation logic
    print("\n3️⃣ Testing rotation logic...")
    if not test_rotation_logic():
        return
    
    print("\n✅ All tests passed! Server name rotation system appears to be working.")
    print("\nNote: This test only validates the database and logic.")
    print("Actual Discord server name changes require the bot to be running.")

if __name__ == "__main__":
    main()