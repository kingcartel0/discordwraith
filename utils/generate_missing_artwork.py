
import asyncio
import os
from ai_art_generator import ai_art_generator
from PIL import Image

async def generate_missing_game_artwork():
    """Generate AI artwork for missing game items"""
    
    # Ensure artwork directory exists
    artwork_dir = "generated_artwork"
    os.makedirs(artwork_dir, exist_ok=True)
    
    # Define the missing artwork items
    artwork_items = [
        {
            'name': 'Battlefield 6',
            'description': 'Modern military first-person shooter with large-scale battles',
            'rarity': 'legendary',
            'filename': 'battlefield_6.png'
        },
        {
            'name': 'The Crew Motorfest',
            'description': 'Open-world racing game set in Hawaii',
            'rarity': 'epic',
            'filename': 'crew_motorfest.png'
        },
        {
            'name': 'Discord Nitro',
            'description': 'Premium Discord subscription with enhanced features',
            'rarity': 'rare',
            'filename': 'discord_nitro.png'
        },
        {
            'name': 'Discord Nameplate',
            'description': 'Exclusive Discord profile decoration nameplate',
            'rarity': 'uncommon',
            'filename': 'discord_nameplate.png'
        }
    ]
    
    for item in artwork_items:
        print(f"Generating artwork for {item['name']}...")
        
        # Generate AI artwork
        artwork = await ai_art_generator.generate_prize_artwork(
            item['name'],
            item['description'],
            item['rarity']
        )
        
        if artwork:
            # Save the artwork
            filepath = os.path.join(artwork_dir, item['filename'])
            artwork.save(filepath, 'PNG')
            print(f"✅ Saved artwork: {filepath}")
        else:
            print(f"❌ Failed to generate artwork for {item['name']}")

if __name__ == "__main__":
    asyncio.run(generate_missing_game_artwork())
