#!/usr/bin/env python3
"""
Create 3 FREE lootboxes for the server as requested
"""

import os
import asyncio
import psycopg2
from datetime import datetime

async def create_free_lootboxes():
    """Create 3 completely FREE lootboxes"""
    
    try:
        # Connect to database
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found")
            return
            
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        
        # Guild ID for the server
        guild_id = 872042429472178208  # Your Discord server
        
        # Define 3 FREE lootboxes
        lootboxes = [
            {
                'name': 'Daily Free Box',
                'description': 'Completely free daily lootbox with amazing prizes!',
                'cost_currency': 'free',
                'cost_amount': 0.0,
                'max_daily_opens': 10
            },
            {
                'name': 'Star Citizen Box',
                'description': 'Free Star Citizen themed lootbox with exclusive items!',
                'cost_currency': 'free', 
                'cost_amount': 0.0,
                'max_daily_opens': 5
            },
            {
                'name': 'Premium Free Box',
                'description': 'Premium quality lootbox that is completely FREE!',
                'cost_currency': 'free',
                'cost_amount': 0.0,
                'max_daily_opens': 3
            }
        ]
        
        created_count = 0
        
        for lootbox in lootboxes:
            try:
                # Check if lootbox already exists
                cursor.execute('''
                    SELECT id FROM lootbox_configs 
                    WHERE guild_id = %s AND LOWER(TRIM(name)) = LOWER(%s)
                ''', (guild_id, lootbox['name']))
                
                if cursor.fetchone():
                    print(f"✅ Lootbox '{lootbox['name']}' already exists")
                    continue
                
                # Create the lootbox
                cursor.execute('''
                    INSERT INTO lootbox_configs 
                    (guild_id, name, description, cost_currency, cost_amount, max_daily_opens, 
                     enabled, created_by, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, TRUE, 0, %s)
                ''', (
                    guild_id,
                    lootbox['name'],
                    lootbox['description'], 
                    lootbox['cost_currency'],
                    lootbox['cost_amount'],
                    lootbox['max_daily_opens'],
                    datetime.now()
                ))
                
                print(f"✅ Created FREE lootbox: {lootbox['name']}")
                created_count += 1
                
            except psycopg2.IntegrityError as e:
                print(f"⚠️ Lootbox '{lootbox['name']}' already exists: {e}")
                conn.rollback()
                continue
        
        # Commit all changes
        conn.commit()
        
        # Add some sample prizes to each lootbox
        cursor.execute('''
            SELECT id, name FROM lootbox_configs 
            WHERE guild_id = %s AND cost_amount = 0
        ''', (guild_id,))
        
        free_lootboxes = cursor.fetchall()
        
        # Sample prizes for free lootboxes
        sample_prizes = [
            {
                'name': 'Star Citizen Ship',
                'description': 'Exclusive Star Citizen ship model',
                'rarity': 'epic',
                'prize_type': 'digital_item',
                'prize_value': {'type': 'ship', 'name': 'Aurora MR'},
                'weight': 0.1
            },
            {
                'name': 'Discord Nitro',
                'description': '1 month Discord Nitro subscription',
                'rarity': 'legendary',
                'prize_type': 'subscription',
                'prize_value': {'type': 'nitro', 'duration': '1 month'},
                'weight': 0.05
            },
            {
                'name': 'Currency Bonus',
                'description': 'Bonus server currency',
                'rarity': 'common',
                'prize_type': 'currency',
                'prize_value': {'amount': 1000, 'currency': 'credits'},
                'weight': 1.0
            },
            {
                'name': 'Rare Role',
                'description': 'Exclusive server role',
                'rarity': 'rare',
                'prize_type': 'role',
                'prize_value': {'role_name': 'Lucky Winner'},
                'weight': 0.3
            }
        ]
        
        for lootbox_id, lootbox_name in free_lootboxes:
            for prize in sample_prizes:
                try:
                    cursor.execute('''
                        INSERT INTO lootbox_prizes 
                        (lootbox_id, name, description, rarity, prize_type, prize_value, weight)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ''', (
                        lootbox_id,
                        prize['name'],
                        prize['description'],
                        prize['rarity'],
                        prize['prize_type'],
                        psycopg2.extras.Json(prize['prize_value']),
                        prize['weight']
                    ))
                except psycopg2.IntegrityError:
                    # Prize already exists, skip
                    pass
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"🎉 Successfully created {created_count} FREE lootboxes!")
        print("✅ All lootboxes are completely FREE with no cost!")
        print("✅ Added sample prizes to all lootboxes")
        
    except Exception as e:
        print(f"❌ Error creating free lootboxes: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(create_free_lootboxes())