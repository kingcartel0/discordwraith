#!/usr/bin/env python3
"""
Generate AI artwork for Premium CARTEL Case prizes in batches
"""

import os
import asyncio
import psycopg2
from utils.ai_art_generator import AIArtGenerator

async def generate_batch_artwork(batch_size=5):
    """Generate AI artwork for prizes in small batches"""
    
    # Connect to database
    conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
    cursor = conn.cursor()
    
    # Get all prizes without artwork
    cursor.execute('''
        SELECT p.id, p.name, p.description, p.rarity
        FROM lootbox_prizes p
        JOIN lootbox_configs l ON p.lootbox_id = l.id
        WHERE l.name = %s AND p.enabled = true 
        AND (p.custom_image_url IS NULL OR p.custom_image_url = '')
        ORDER BY p.rarity, p.name
        LIMIT %s
    ''', ('Premium CARTEL Case', batch_size))
    
    prizes_without_artwork = cursor.fetchall()
    print(f"🎨 Processing {len(prizes_without_artwork)} prizes in this batch")
    
    if not prizes_without_artwork:
        print("✅ All prizes already have artwork!")
        return
    
    # Initialize AI art generator
    ai_generator = AIArtGenerator()
    
    # Generate artwork for each prize
    for prize_id, name, description, rarity in prizes_without_artwork:
        try:
            print(f"🎯 Generating artwork for {rarity.upper()}: {name}")
            
            # Generate filename
            filename = f"{name.lower().replace(' ', '_').replace('-', '_')}.png"
            filepath = f"generated_artwork/{filename}"
            
            # Generate artwork using proper method
            success = await ai_generator.generate_prize_artwork(name, description, rarity, filepath)
            
            if success:
                # Update database with artwork reference
                cursor.execute('''
                    UPDATE lootbox_prizes 
                    SET custom_image_url = %s 
                    WHERE id = %s
                ''', (filename, prize_id))
                
                print(f"✅ Generated and saved: {filename}")
            else:
                print(f"❌ Failed to generate artwork for: {name}")
                
        except Exception as e:
            print(f"❌ Error generating artwork for {name}: {e}")
    
    # Commit all database changes
    conn.commit()
    
    # Check remaining prizes
    cursor.execute('''
        SELECT COUNT(*) 
        FROM lootbox_prizes p
        JOIN lootbox_configs l ON p.lootbox_id = l.id
        WHERE l.name = %s AND p.enabled = true 
        AND (p.custom_image_url IS NULL OR p.custom_image_url = '')
    ''', ('Premium CARTEL Case',))
    
    remaining = cursor.fetchone()[0]
    print(f"\n📊 Remaining prizes without artwork: {remaining}")
    
    conn.close()

async def main():
    await generate_batch_artwork(batch_size=3)

if __name__ == "__main__":
    asyncio.run(main())