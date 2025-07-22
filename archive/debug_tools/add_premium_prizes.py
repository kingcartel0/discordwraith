#!/usr/bin/env python3
"""
Add additional prizes to Premium CARTEL Case for testing purposes
"""

import os
import psycopg2
from utils.ai_art_generator import AIArtGenerator

def add_premium_prizes():
    """Add comprehensive prize set for Premium CARTEL Case"""
    
    # Connect to database
    conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
    cursor = conn.cursor()
    
    # Get Premium CARTEL Case lootbox ID
    cursor.execute('SELECT id FROM lootbox_configs WHERE name = %s', ('Premium CARTEL Case',))
    result = cursor.fetchone()
    if not result:
        print("❌ Premium CARTEL Case not found!")
        return
    
    lootbox_id = result[0]
    print(f"✓ Found Premium CARTEL Case (ID: {lootbox_id})")
    
    # New prizes to add with Discord-themed descriptions
    new_prizes = [
        # Common prizes (40% chance)
        ('Daily Login Bonus', 'common', 'currency', '{"currency": "primary_currency", "amount": 50}', 'Get rewarded for your daily Discord activity'),
        ('Server Boost Token', 'common', 'item', '{"item_type": "boost_token", "quantity": 1}', 'Help boost your favorite Discord server'),
        ('Emoji Pack Access', 'common', 'item', '{"item_type": "emoji_pack", "quantity": 1}', 'Unlock exclusive Discord emoji collections'),
        
        # Uncommon prizes (30% chance)
        ('Voice Channel Priority', 'uncommon', 'item', '{"item_type": "voice_priority", "duration": 7}', 'Skip voice channel queue for a week'),
        ('Custom Status Badge', 'uncommon', 'item', '{"item_type": "status_badge", "duration": 30}', 'Show off with a premium status badge'),
        ('Message Reactions Plus', 'uncommon', 'item', '{"item_type": "reaction_plus", "quantity": 100}', 'Enhanced reaction permissions'),
        
        # Rare prizes (18% chance)
        ('Moderator Powers', 'rare', 'role', '{"role_type": "temporary_mod", "duration": 24}', 'Temporary moderator permissions'),
        ('VIP Channel Access', 'rare', 'item', '{"item_type": "vip_access", "duration": 168}', 'Access exclusive VIP channels for a week'),
        
        # Epic prizes (7% chance)
        ('Discord Nitro Gift', 'epic', 'item', '{"item_type": "nitro_gift", "duration": 30}', 'One month of Discord Nitro premium'),
        ('Server Partnership', 'epic', 'item', '{"item_type": "partnership", "duration": 30}', 'Featured server partnership status'),
        
        # Legendary prizes (4% chance)
        ('Admin Role Access', 'legendary', 'role', '{"role_type": "admin_trial", "duration": 72}', 'Trial administrator permissions'),
        ('Custom Bot Commands', 'legendary', 'item', '{"item_type": "custom_commands", "quantity": 5}', 'Create your own bot commands'),
        
        # Mythic prizes (1% chance)
        ('Server Ownership Trial', 'mythic', 'item', '{"item_type": "ownership_trial", "duration": 24}', 'Experience server ownership powers'),
        ('Discord Developer Access', 'mythic', 'item', '{"item_type": "developer_access", "duration": 168}', 'Access to Discord developer features')
    ]
    
    print(f"Adding {len(new_prizes)} new prizes...")
    
    # Add all new prizes
    for name, rarity, prize_type, prize_value, description in new_prizes:
        try:
            cursor.execute('''
                INSERT INTO lootbox_prizes 
                (lootbox_id, name, description, rarity, prize_type, prize_value, weight, enabled)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ''', (lootbox_id, name, description, rarity, prize_type, prize_value, 1.0, True))
            print(f"✓ Added {rarity.upper()}: {name}")
        except Exception as e:
            print(f"❌ Failed to add {name}: {e}")
    
    conn.commit()
    
    # Check final count
    cursor.execute('SELECT COUNT(*) FROM lootbox_prizes WHERE lootbox_id = %s AND enabled = true', (lootbox_id,))
    total_count = cursor.fetchone()[0]
    print(f"\n📊 Total active prizes: {total_count}")
    
    # Show rarity distribution
    cursor.execute('''
        SELECT rarity, COUNT(*) as count
        FROM lootbox_prizes 
        WHERE lootbox_id = %s AND enabled = true
        GROUP BY rarity
        ORDER BY count DESC
    ''', (lootbox_id,))
    
    print("\n🎯 Rarity Distribution:")
    for rarity, count in cursor.fetchall():
        print(f"  {rarity.upper()}: {count} prizes")
    
    conn.close()
    print("\n✅ Premium CARTEL Case prizes added successfully!")

if __name__ == "__main__":
    add_premium_prizes()