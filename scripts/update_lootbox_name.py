
#!/usr/bin/env python3
"""
Update Premium CARTEL Case name to Premium Case
"""

import os
import psycopg2
import sys

def update_lootbox_name():
    """Update the lootbox name from Premium CARTEL Case to Premium Case"""
    try:
        # Connect to PostgreSQL
        conn = psycopg2.connect(os.environ['DATABASE_URL'])
        cursor = conn.cursor()
        
        # Find the Premium CARTEL Case lootbox
        cursor.execute("""
            SELECT id, name, guild_id 
            FROM lootbox_configs 
            WHERE name ILIKE '%Premium CARTEL Case%'
        """)
        
        lootboxes = cursor.fetchall()
        
        if not lootboxes:
            print("❌ No Premium CARTEL Case lootboxes found!")
            return False
        
        print(f"Found {len(lootboxes)} Premium CARTEL Case lootboxes to update:")
        
        for lootbox_id, current_name, guild_id in lootboxes:
            print(f"  • ID: {lootbox_id}, Name: '{current_name}', Guild: {guild_id}")
        
        # Update the name
        cursor.execute("""
            UPDATE lootbox_configs 
            SET name = 'Premium Case'
            WHERE name ILIKE '%Premium CARTEL Case%'
        """)
        
        updated_count = cursor.rowcount
        conn.commit()
        
        print(f"\n✅ Successfully updated {updated_count} lootbox(es)")
        print(f"   Old name: 'Premium CARTEL Case'")
        print(f"   New name: 'Premium Case'")
        
        # Verify the change
        cursor.execute("""
            SELECT id, name, guild_id 
            FROM lootbox_configs 
            WHERE name = 'Premium Case'
        """)
        
        updated_lootboxes = cursor.fetchall()
        print(f"\n📋 Verification - Found {len(updated_lootboxes)} lootboxes with new name:")
        for lootbox_id, name, guild_id in updated_lootboxes:
            print(f"  • ID: {lootbox_id}, Name: '{name}', Guild: {guild_id}")
        
        cursor.close()
        conn.close()
        
        print(f"\n🎉 Lootbox name update completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error updating lootbox name: {e}")
        return False

if __name__ == "__main__":
    success = update_lootbox_name()
    if success:
        print("\n✅ Premium CARTEL Case has been renamed to Premium Case!")
        print("🎰 The lootbox system will now use the new name!")
    else:
        print("\n❌ Failed to update lootbox name")
        sys.exit(1)
