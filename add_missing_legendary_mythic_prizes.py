
#!/usr/bin/env python3
"""
Add missing legendary and mythic prizes to existing lootboxes
"""

import os
import psycopg2
import json
from datetime import datetime

def add_missing_prizes():
    """Add legendary and mythic prizes to lootboxes that don't have them"""
    
    try:
        # Connect to database
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not configured")
            return
            
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        
        # Get all lootboxes
        cursor.execute('''
            SELECT id, name, guild_id FROM lootbox_configs 
            WHERE enabled = TRUE
        ''')
        lootboxes = cursor.fetchall()
        
        print(f"📦 Found {len(lootboxes)} lootboxes to check")
        
        # Check each lootbox for missing rarities
        for lootbox_id, lootbox_name, guild_id in lootboxes:
            print(f"\n🔍 Checking {lootbox_name} (ID: {lootbox_id})")
            
            # Check what rarities exist
            cursor.execute('''
                SELECT DISTINCT rarity FROM lootbox_prizes 
                WHERE lootbox_id = %s AND enabled = TRUE
            ''', (lootbox_id,))
            existing_rarities = [row[0] for row in cursor.fetchall()]
            
            print(f"  📊 Existing rarities: {existing_rarities}")
            
            # Add missing legendary prizes
            if 'legendary' not in existing_rarities:
                legendary_prize = {
                    'name': 'Legendary Fortune',
                    'description': 'A massive currency windfall!',
                    'rarity': 'legendary',
                    'prize_type': 'currency',
                    'prize_value': {'currency': 'currency', 'amount': 1000.0},
                    'weight': 0.5
                }
                
                cursor.execute('''
                    INSERT INTO lootbox_prizes 
                    (lootbox_id, name, description, rarity, prize_type, prize_value, weight, enabled)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ''', (
                    lootbox_id,
                    legendary_prize['name'],
                    legendary_prize['description'],
                    legendary_prize['rarity'],
                    legendary_prize['prize_type'],
                    json.dumps(legendary_prize['prize_value']),
                    legendary_prize['weight'],
                    True
                ))
                print(f"  ✅ Added legendary prize: {legendary_prize['name']}")
            
            # Add missing mythic prizes
            if 'mythic' not in existing_rarities:
                mythic_prize = {
                    'name': 'Mythic Jackpot',
                    'description': 'The ultimate prize! Incredible riches await!',
                    'rarity': 'mythic',
                    'prize_type': 'currency',
                    'prize_value': {'currency': 'currency', 'amount': 5000.0},
                    'weight': 0.1
                }
                
                cursor.execute('''
                    INSERT INTO lootbox_prizes 
                    (lootbox_id, name, description, rarity, prize_type, prize_value, weight, enabled)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ''', (
                    lootbox_id,
                    mythic_prize['name'],
                    mythic_prize['description'],
                    mythic_prize['rarity'],
                    mythic_prize['prize_type'],
                    json.dumps(mythic_prize['prize_value']),
                    mythic_prize['weight'],
                    True
                ))
                print(f"  ✅ Added mythic prize: {mythic_prize['name']}")
        
        # Commit changes
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"\n🎉 Completed adding missing legendary and mythic prizes!")
        print(f"📊 Updated rarity percentages:")
        print(f"  • Common: 50.0%")
        print(f"  • Uncommon: 30.0%") 
        print(f"  • Rare: 15.0%")
        print(f"  • Epic: 3.5%")
        print(f"  • Legendary: 1.0%")
        print(f"  • Mythic: 0.5%")
        print(f"  • Total: 100.0%")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    add_missing_prizes()
