#!/usr/bin/env python3
"""
Check Minecraft Realm Configuration Status
"""
import sqlite3
import os

def check_realm_status():
    db_path = "minecraft_realm.db"
    
    if not os.path.exists(db_path):
        print("❌ No realm database found")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Check if tables exist
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        if not tables:
            print("❌ No tables in realm database - database not initialized")
            return
        
        print("📊 Database Tables Found:")
        for table in tables:
            print(f"  - {table[0]}")
        
        # Check realm configurations
        cursor.execute("SELECT * FROM realm_configs;")
        configs = cursor.fetchall()
        
        if not configs:
            print("\n❌ No realm configurations found")
            print("   Use /minecraft-realm configure to set up your realm")
            return
        
        print(f"\n✅ Found {len(configs)} realm configuration(s):")
        for config in configs:
            print(f"Guild ID: {config['guild_id']}")
            print(f"Realm Name: {config['realm_name']}")
            print(f"API Token: {'✅ Set' if config['api_token'] else '❌ Not Set'}")
            print(f"Auto-Invite: {'✅ Enabled' if config['auto_invite'] else '❌ Disabled'}")
            print(f"Realm Code: {'✅ Set' if config['realm_code'] else '❌ Not Set'}")
            print("-" * 40)
        
        # Check pending invitations
        cursor.execute("SELECT COUNT(*) as count FROM realm_invitations WHERE status = 'pending';")
        pending = cursor.fetchone()
        print(f"\n📋 Pending Invitations: {pending['count']}")
        
        # Check members
        cursor.execute("SELECT COUNT(*) as count FROM realm_members WHERE status IN ('approved', 'active');")
        members = cursor.fetchone()
        print(f"👥 Active Members: {members['count']}")
        
        conn.close()
        
    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")

if __name__ == "__main__":
    check_realm_status()