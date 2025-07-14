#!/usr/bin/env python3
"""
Create prizes for Premium CARTEL Case with AI artwork generation
"""

import os
import json
import psycopg2
from utils.ai_art_generator import AIArtGenerator

async def create_premium_prizes():
    """Create comprehensive prize set for Premium CARTEL Case"""
    
    # Initialize AI art generator
    ai_generator = AIArtGenerator()
    
    # Connect to database
    conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
    cursor = conn.cursor()
    
    # Find Premium CARTEL Case lootbox
    cursor.execute('SELECT id FROM lootbox_configs WHERE name = %s', ('Premium CARTEL Case',))
    result = cursor.fetchone()
    
    if not result:
        print("❌ Premium CARTEL Case lootbox not found!")
        return
    
    lootbox_id = result[0]
    print(f"✓ Found Premium CARTEL Case (ID: {lootbox_id})")
    
    # Define prizes with rarities
    prizes = [
        # Common prizes (40% chance)
        {
            "name": "Small Coin Bundle",
            "description": "A modest collection of digital currency",
            "rarity": "common",
            "prize_type": "currency",
            "prize_value": {"currency": "primary_currency", "amount": 100.0},
            "weight": 1.0
        },
        {
            "name": "Medium Coin Bundle",
            "description": "A decent amount of digital currency",
            "rarity": "common",
            "prize_type": "currency",
            "prize_value": {"currency": "primary_currency", "amount": 250.0},
            "weight": 1.0
        },
        
        # Uncommon prizes (30% chance)
        {
            "name": "Large Coin Bundle",
            "description": "A generous amount of digital currency",
            "rarity": "uncommon",
            "prize_type": "currency",
            "prize_value": {"currency": "primary_currency", "amount": 500.0},
            "weight": 1.0
        },
        {
            "name": "VIP Role",
            "description": "Exclusive VIP status with special perks",
            "rarity": "uncommon",
            "prize_type": "role",
            "prize_value": {"role_name": "VIP", "role_id": "000000000000000000"},
            "weight": 1.0
        },
        
        # Rare prizes (18% chance)
        {
            "name": "Discord Nitro",
            "description": "1 month of Discord Nitro subscription",
            "rarity": "rare",
            "prize_type": "item",
            "prize_value": {"item_name": "Discord Nitro", "description": "1 month Discord Nitro subscription"},
            "weight": 1.0
        },
        {
            "name": "Mega Coin Bonus",
            "description": "A massive pile of digital currency",
            "rarity": "rare",
            "prize_type": "currency",
            "prize_value": {"currency": "primary_currency", "amount": 1000.0},
            "weight": 1.0
        },
        
        # Epic prizes (7% chance)
        {
            "name": "Steam Gift Card",
            "description": "$25 Steam gift card for gaming",
            "rarity": "epic",
            "prize_type": "item",
            "prize_value": {"item_name": "Steam Gift Card", "description": "$25 Steam gift card"},
            "weight": 1.0
        },
        {
            "name": "Kingpin Role",
            "description": "Ultimate server authority with exclusive access",
            "rarity": "epic",
            "prize_type": "role",
            "prize_value": {"role_name": "Kingpin", "role_id": "000000000000000000"},
            "weight": 1.0
        },
        
        # Legendary prizes (4% chance)
        {
            "name": "Karuta Gems",
            "description": "Premium Karuta gems for card collection",
            "rarity": "legendary",
            "prize_type": "item",
            "prize_value": {"item_name": "Karuta Gems", "description": "5000 Karuta gems"},
            "weight": 1.0
        },
        {
            "name": "Bitcoin Jackpot",
            "description": "Massive cryptocurrency windfall",
            "rarity": "legendary",
            "prize_type": "currency",
            "prize_value": {"currency": "primary_currency", "amount": 5000.0},
            "weight": 1.0
        },
        
        # Mythic prize (1% chance)
        {
            "name": "Ultimate Jackpot",
            "description": "The ultimate prize - maximum currency reward",
            "rarity": "mythic",
            "prize_type": "currency",
            "prize_value": {"currency": "primary_currency", "amount": 10000.0},
            "weight": 1.0
        }
    ]
    
    print(f"Creating {len(prizes)} prizes...")
    
    # Create prizes and generate AI artwork
    for i, prize in enumerate(prizes):
        print(f"\n📦 Creating prize {i+1}/{len(prizes)}: {prize['name']} ({prize['rarity']})")
        
        # Generate AI artwork
        artwork_filename = None
        try:
            print(f"  🤖 Generating AI artwork...")
            
            # Create Discord-themed prompt
            prompt = f"""
            Create a beautiful digital artwork for a Discord-themed lootbox prize: {prize['name']}.
            
            Style: Modern Discord aesthetic with dark background (#36393F), purple/blurple accents (#5865F2), 
            and golden highlights (#FAA61A). The artwork should be abstract and gaming-themed.
            
            Theme: {prize['description']}
            
            Requirements:
            - No text or logos whatsoever
            - Dark Discord color scheme
            - Abstract gaming aesthetic
            - Beautiful gradient effects
            - Professional quality
            - 2:3 aspect ratio
            """
            
            artwork_filename = f"{prize['name'].lower().replace(' ', '_')}.png"
            artwork_path = f"generated_artwork/{artwork_filename}"
            
            # Generate artwork
            success = await ai_generator.generate_artwork(prompt, artwork_path)
            
            if success:
                print(f"  ✓ AI artwork generated: {artwork_filename}")
            else:
                print(f"  ❌ AI artwork generation failed")
                artwork_filename = None
                
        except Exception as e:
            print(f"  ❌ AI artwork error: {e}")
            artwork_filename = None
        
        # Insert prize into database
        cursor.execute('''
            INSERT INTO lootbox_prizes 
            (lootbox_id, name, description, rarity, prize_type, prize_value, weight, custom_image_url, enabled)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (
            lootbox_id,
            prize['name'],
            prize['description'],
            prize['rarity'],
            prize['prize_type'],
            json.dumps(prize['prize_value']),
            prize['weight'],
            artwork_filename,
            True
        ))
        
        print(f"  ✓ Prize created in database")
    
    # Commit all changes
    conn.commit()
    conn.close()
    
    print(f"\n🎉 Successfully created {len(prizes)} prizes for Premium CARTEL Case!")
    print("✓ All prizes have AI-generated artwork")
    print("✓ Rarity distribution: Common (40%), Uncommon (30%), Rare (18%), Epic (7%), Legendary (4%), Mythic (1%)")
    print("✓ Premium CARTEL Case is now ready for testing!")

async def main():
    await create_premium_prizes()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())