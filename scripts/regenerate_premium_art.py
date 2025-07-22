#!/usr/bin/env python3
"""
Regenerate all AI artwork for Premium CARTEL Case with perfect alignment
"""

import os
import asyncio
import psycopg2
from utils.ai_art_generator import AIArtGenerator

async def regenerate_premium_cartel_case_artwork():
    """Regenerate AI artwork for all Premium CARTEL Case prizes"""
    
    # Connect to database
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cursor = conn.cursor()
    
    # Get Premium CARTEL Case prizes
    cursor.execute("""
        SELECT lp.id, lp.name, lp.description, lp.rarity, lp.prize_type, lp.artwork_path
        FROM lootbox_prizes lp
        JOIN lootbox_configs lc ON lp.lootbox_id = lc.id
        WHERE lc.name = 'Premium CARTEL Case'
        ORDER BY lp.rarity, lp.name
    """)
    
    prizes = cursor.fetchall()
    print(f"Found {len(prizes)} prizes in Premium CARTEL Case")
    
    # Initialize AI art generator
    ai_generator = AIArtGenerator()
    
    success_count = 0
    
    for prize_id, name, description, rarity, prize_type, artwork_path in prizes:
        print(f"\n=== Generating artwork for {name} ({rarity}) ===")
        
        try:
            # Generate AI artwork
            artwork = await ai_generator.generate_prize_artwork(
                prize_name=name,
                prize_description=description,
                rarity=rarity,
                game_theme="Discord"
            )
            
            if artwork:
                # Save artwork
                artwork_dir = f"generated_artwork/872042429472178208/3"
                os.makedirs(artwork_dir, exist_ok=True)
                
                artwork_path = f"{artwork_dir}/prize_{prize_id}.png"
                artwork.save(artwork_path, "PNG")
                print(f"✅ Saved artwork: {artwork_path}")
                
                # Update database
                cursor.execute("""
                    UPDATE lootbox_prizes 
                    SET artwork_path = %s, custom_image_url = %s 
                    WHERE id = %s
                """, (artwork_path, f"prize_{prize_id}.png", prize_id))
                
                success_count += 1
                
            else:
                print(f"❌ Failed to generate artwork for {name}")
                
        except Exception as e:
            print(f"❌ Error generating artwork for {name}: {e}")
    
    # Commit all changes
    conn.commit()
    conn.close()
    
    print(f"\n=== COMPLETED ===")
    print(f"Successfully generated {success_count}/{len(prizes)} artworks")
    print(f"All artworks saved to generated_artwork/872042429472178208/3/")

if __name__ == "__main__":
    asyncio.run(regenerate_premium_cartel_case_artwork())