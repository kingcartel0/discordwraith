#!/usr/bin/env python3
"""
Generate AI artwork for Premium CARTEL Case prizes
"""

import os
import asyncio
import psycopg2
from utils.ai_art_generator import AIArtGenerator

async def generate_premium_artwork():
    """Generate AI artwork for all Premium CARTEL Case prizes"""
    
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
    ''', ('Premium CARTEL Case',))
    
    prizes_without_artwork = cursor.fetchall()
    print(f"🎨 Found {len(prizes_without_artwork)} prizes needing artwork")
    
    # Initialize AI art generator
    ai_generator = AIArtGenerator()
    
    # Generate artwork for each prize
    for prize_id, name, description, rarity in prizes_without_artwork:
        try:
            print(f"🎯 Generating artwork for {rarity.upper()}: {name}")
            
            # Create Discord-themed prompt
            prompt = f"""
            Create a premium Discord-themed artwork for '{name}' with the following specifications:
            - Discord's official color scheme (#36393F dark background, #5865F2 blurple, #FAA61A gold accents)
            - Modern, sleek design with no text, logos, or words whatsoever
            - Gaming/technology aesthetic with abstract elements
            - Rarity level: {rarity}
            - Theme: {description}
            - High quality, professional gaming artwork style
            - Should represent the concept of '{name}' through visual elements only
            - Discord Nitro premium aesthetic with gradients and modern UI elements
            """
            
            # Generate filename
            filename = f"{name.lower().replace(' ', '_').replace('-', '_')}.png"
            filepath = f"generated_artwork/{filename}"
            
            # Generate artwork
            success = await ai_generator.generate_prize_artwork(prompt, filepath, rarity)
            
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
    
    # Check final artwork coverage
    cursor.execute('''
        SELECT COUNT(*) as total,
               SUM(CASE WHEN p.custom_image_url IS NOT NULL AND p.custom_image_url != '' THEN 1 ELSE 0 END) as with_artwork
        FROM lootbox_prizes p
        JOIN lootbox_configs l ON p.lootbox_id = l.id
        WHERE l.name = %s AND p.enabled = true
    ''', ('Premium CARTEL Case',))
    
    total, with_artwork = cursor.fetchone()
    coverage = (with_artwork / total * 100) if total > 0 else 0
    
    print(f"\n📊 Final Artwork Coverage:")
    print(f"  Total prizes: {total}")
    print(f"  With artwork: {with_artwork}")
    print(f"  Coverage: {coverage:.1f}%")
    
    conn.close()
    
    # Show generated files
    print(f"\n📁 Generated artwork files:")
    if os.path.exists("generated_artwork"):
        for filename in sorted(os.listdir("generated_artwork")):
            if filename.endswith(".png"):
                filepath = os.path.join("generated_artwork", filename)
                size = os.path.getsize(filepath) / 1024  # KB
                print(f"  {filename} ({size:.1f} KB)")

async def main():
    await generate_premium_artwork()

if __name__ == "__main__":
    asyncio.run(main())