
#!/usr/bin/env python3
"""
Create initial lootboxes that work with the existing database schema
"""

import os
import psycopg2
import json

def create_working_lootboxes():
    """Create lootboxes with proper decimal precision for PostgreSQL REAL type"""
    try:
        # Connect to PostgreSQL
        conn = psycopg2.connect(os.environ['DATABASE_URL'])
        cursor = conn.cursor()
        
        # Test guild ID (replace with actual guild ID)
        guild_id = 872042429472178208
        creator_id = 123456789  # Replace with actual creator ID
        
        print("🎁 Creating working lootboxes with proper precision...")
        
        # Define lootboxes with REAL-compatible costs (using larger decimal values)
        lootboxes = [
            {
                'name': 'Starter Pack',
                'description': 'Perfect for beginners! Contains basic rewards.',
                'cost': 0.1,  # 0.1 instead of 0.001
                'max_opens': 50
            },
            {
                'name': 'Premium Case',
                'description': 'High-quality rewards with better odds!',
                'cost': 1.0,  # 1.0 instead of 0.01
                'max_opens': 10
            },
            {
                'name': 'Elite Collection',
                'description': 'Exclusive items for serious collectors.',
                'cost': 5.0,  # 5.0 instead of 0.1
                'max_opens': 5
            }
        ]
        
        created_lootboxes = []
        
        for box_config in lootboxes:
            try:
                # First, check if lootbox already exists
                cursor.execute('''
                    SELECT id FROM lootbox_configs 
                    WHERE guild_id = %s AND name = %s
                ''', (guild_id, box_config['name']))
                
                existing = cursor.fetchone()
                
                if existing:
                    lootbox_id = existing[0]
                    print(f"✅ Found existing lootbox: {box_config['name']} (ID: {lootbox_id})")
                    
                    # Update existing lootbox
                    cursor.execute('''
                        UPDATE lootbox_configs SET
                        cost_amount = %s,
                        max_daily_opens = %s,
                        description = %s
                        WHERE id = %s
                    ''', (
                        box_config['cost'],
                        box_config['max_opens'],
                        box_config['description'],
                        lootbox_id
                    ))
                    print(f"✅ Updated existing lootbox: {box_config['name']}")
                else:
                    # Insert new lootbox
                    cursor.execute('''
                        INSERT INTO lootbox_configs 
                        (guild_id, name, description, cost_currency, cost_amount, max_daily_opens, 
                         enabled, created_by)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s) 
                        RETURNING id
                    ''', (
                        guild_id,
                        box_config['name'],
                        box_config['description'],
                        'currency',
                        box_config['cost'],
                        box_config['max_opens'],
                        True,
                        creator_id
                    ))
                    
                    result = cursor.fetchone()
                    if result:
                        lootbox_id = result[0]
                        print(f"✅ Created new lootbox: {box_config['name']} (ID: {lootbox_id})")
                
                created_lootboxes.append((lootbox_id, box_config['name']))
                
            except Exception as e:
                print(f"❌ Error creating lootbox {box_config['name']}: {e}")
                # Rollback this transaction and continue
                conn.rollback()
                continue
        
        # Create prizes for each lootbox
        prize_templates = [
            {
                'name': 'Currency Bonus',
                'description': 'Free currency to boost your wallet!',
                'rarity': 'common',
                'prize_type': 'currency',
                'prize_value': {'currency': 'currency', 'amount': 10.0},
                'weight': 5.0
            },
            {
                'name': 'Big Currency Bonus',
                'description': 'A substantial currency reward!',
                'rarity': 'uncommon',
                'prize_type': 'currency',
                'prize_value': {'currency': 'currency', 'amount': 25.0},
                'weight': 3.0
            },
            {
                'name': 'Rare Currency Jackpot',
                'description': 'A rare currency windfall!',
                'rarity': 'rare',
                'prize_type': 'currency',
                'prize_value': {'currency': 'currency', 'amount': 50.0},
                'weight': 2.0
            },
            {
                'name': 'Epic Currency Prize',
                'description': 'An epic amount of currency!',
                'rarity': 'epic',
                'prize_type': 'currency',
                'prize_value': {'currency': 'currency', 'amount': 100.0},
                'weight': 1.0
            },
            {
                'name': 'Legendary Fortune',
                'description': 'A legendary currency prize!',
                'rarity': 'legendary',
                'prize_type': 'currency',
                'prize_value': {'currency': 'currency', 'amount': 250.0},
                'weight': 0.5
            },
            {
                'name': 'Mythic Treasure',
                'description': 'The ultimate currency reward!',
                'rarity': 'mythic',
                'prize_type': 'currency',
                'prize_value': {'currency': 'currency', 'amount': 500.0},
                'weight': 0.1
            }
        ]
        
        # Add prizes to each lootbox
        for lootbox_id, lootbox_name in created_lootboxes:
            print(f"\n📦 Adding prizes to {lootbox_name}...")
            
            for prize in prize_templates:
                try:
                    # Check if prize already exists
                    cursor.execute('''
                        SELECT id FROM lootbox_prizes 
                        WHERE lootbox_id = %s AND name = %s
                    ''', (lootbox_id, prize['name']))
                    
                    existing_prize = cursor.fetchone()
                    
                    if not existing_prize:
                        cursor.execute('''
                            INSERT INTO lootbox_prizes 
                            (lootbox_id, name, description, rarity, prize_type, prize_value, weight, enabled)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ''', (
                            lootbox_id,
                            prize['name'],
                            prize['description'],
                            prize['rarity'],
                            prize['prize_type'],
                            json.dumps(prize['prize_value']),
                            prize['weight'],
                            True
                        ))
                        print(f"  ✅ Added {prize['rarity']} prize: {prize['name']}")
                    else:
                        print(f"  ℹ️ Prize already exists: {prize['name']}")
                    
                except Exception as e:
                    print(f"  ❌ Error adding prize {prize['name']}: {e}")
                    # Rollback and continue
                    conn.rollback()
                    continue
        
        # Commit all changes
        conn.commit()
        
        print(f"\n🎉 Successfully created {len(created_lootboxes)} lootboxes with prizes!")
        print("\n📋 Summary:")
        for lootbox_id, name in created_lootboxes:
            cursor.execute('SELECT COUNT(*) FROM lootbox_prizes WHERE lootbox_id = %s', (lootbox_id,))
            prize_count = cursor.fetchone()[0]
            print(f"  • {name} (ID: {lootbox_id}) - {prize_count} prizes")
        
        return True
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    success = create_working_lootboxes()
    if success:
        print("\n✅ Lootbox creation completed successfully!")
    else:
        print("\n❌ Lootbox creation failed!")
