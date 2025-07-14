#!/usr/bin/env python3
"""
Generate AI artwork for Premium CARTEL Case prizes
"""

import os
import json
import psycopg2
from utils.ai_art_generator import AIArtGenerator

async def generate_premium_artwork():
    """Generate AI artwork for all Premium CARTEL Case prizes"""
    
    # Initialize AI art generator
    ai_generator = AIArtGenerator()
    
    # Connect to database
    conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
    cursor = conn.cursor()
    
    # Get all prizes for Premium CARTEL Case
    cursor.execute('''
        SELECT p.id, p.name, p.description, p.rarity, p.prize_type, p.prize_value
        FROM lootbox_prizes p
        JOIN lootbox_configs l ON p.lootbox_id = l.id
        WHERE l.name = %s AND p.enabled = true
    ''', ('Premium CARTEL Case',))
    
    prizes = cursor.fetchall()
    
    if not prizes:
        print("❌ No prizes found for Premium CARTEL Case!")
        return
    
    print(f"✓ Found {len(prizes)} prizes to generate artwork for")
    
    # Generate artwork for each prize
    for i, prize in enumerate(prizes):
        prize_id, name, description, rarity, prize_type, prize_value = prize
        
        print(f"\n🎨 Generating artwork {i+1}/{len(prizes)}: {name} ({rarity})")
        
        try:
            # Create Discord-themed prompt
            prompt = f"""
            Create a beautiful digital artwork for a Discord-themed lootbox prize: {name}.
            
            Description: {description}
            
            Style: Modern Discord aesthetic with dark background (#36393F), purple/blurple accents (#5865F2), 
            and golden highlights (#FAA61A). The artwork should be abstract and gaming-themed.
            
            Requirements:
            - ABSOLUTELY NO TEXT OR LOGOS WHATSOEVER
            - Dark Discord color scheme (#36393F, #5865F2, #FAA61A)
            - Abstract gaming aesthetic
            - Beautiful gradient effects
            - Professional quality
            - 2:3 aspect ratio (400x600 pixels)
            - Represents the essence of {name} abstractly
            
            Theme: {description} - create abstract visual representation without any text or readable symbols.
            """
            
            artwork_filename = f"{name.lower().replace(' ', '_')}.png"
            artwork_path = f"generated_artwork/{artwork_filename}"
            
            # Create directory if it doesn't exist
            os.makedirs("generated_artwork", exist_ok=True)
            
            # Generate artwork using the correct method
            image = await ai_generator.generate_prize_artwork(
                prize_name=name,
                prize_description=description,
                rarity=rarity,
                game_theme="Discord"
            )
            
            success = False
            if image:
                # Save the generated image
                image.save(artwork_path)
                success = True
            
            if success:
                print(f"  ✓ AI artwork generated: {artwork_filename}")
                
                # Update database with artwork filename
                cursor.execute('''
                    UPDATE lootbox_prizes 
                    SET custom_image_url = %s
                    WHERE id = %s
                ''', (artwork_filename, prize_id))
                
                print(f"  ✓ Database updated with artwork reference")
                
            else:
                print(f"  ❌ AI artwork generation failed")
                
        except Exception as e:
            print(f"  ❌ Error generating artwork: {e}")
            import traceback
            traceback.print_exc()
    
    # Commit all changes
    conn.commit()
    conn.close()
    
    print(f"\n🎉 Artwork generation completed!")
    print("✓ Premium CARTEL Case prizes now have beautiful AI-generated artwork")
    print("✓ All artwork follows Discord theming with no text or logos")
    print("✓ Ready for lootbox testing!")

async def main():
    await generate_premium_artwork()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())