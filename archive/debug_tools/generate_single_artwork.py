#!/usr/bin/env python3
"""
Generate AI artwork for a single Premium CARTEL Case prize
"""

import os
import asyncio
import psycopg2
from utils.ai_art_generator import AIArtGenerator

async def generate_single_artwork():
    """Generate AI artwork for one prize"""
    
    # Connect to database
    conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
    cursor = conn.cursor()
    
    # Get one prize without artwork
    cursor.execute('''
        SELECT p.id, p.name, p.description, p.rarity
        FROM lootbox_prizes p
        JOIN lootbox_configs l ON p.lootbox_id = l.id
        WHERE l.name = %s AND p.enabled = true 
        AND (p.custom_image_url IS NULL OR p.custom_image_url = '')
        ORDER BY p.rarity, p.name
        LIMIT 1
    ''', ('Premium CARTEL Case',))
    
    result = cursor.fetchone()
    if not result:
        print("✅ All prizes already have artwork!")
        return
    
    prize_id, name, description, rarity = result
    print(f"🎨 Generating artwork for {rarity.upper()}: {name}")
    
    # Initialize AI art generator
    ai_generator = AIArtGenerator()
    
    try:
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
            
            conn.commit()
            print(f"✅ Generated and saved: {filename}")
        else:
            print(f"❌ Failed to generate artwork for: {name}")
            
    except Exception as e:
        print(f"❌ Error generating artwork for {name}: {e}")
    
    conn.close()

if __name__ == "__main__":
    asyncio.run(generate_single_artwork())