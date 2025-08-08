#!/usr/bin/env python3
"""
Generate AI card art for lootbox items using OpenAI DALL-E
"""

import asyncio
import os
import json
import asyncpg
from dotenv import load_dotenv
import openai
from pathlib import Path

load_dotenv()

class LootboxCardArtGenerator:
    def __init__(self):
        self.openai_client = openai.AsyncOpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.guild_id = 872042429472178208
        
    async def connect_to_db(self):
        """Connect to PostgreSQL database"""
        self.db_conn = await asyncpg.connect(os.getenv('DATABASE_URL'))
        
    async def get_lootbox_items(self):
        """Get all lootbox items that need artwork"""
        query = """
        SELECT id, item_name, item_type, rarity, description, image_url 
        FROM lootbox_items 
        WHERE guild_id = $1 AND is_active = true
        ORDER BY rarity, item_name
        """
        return await self.db_conn.fetch(query, self.guild_id)
    
    async def generate_card_art(self, item):
        """Generate AI card art for a lootbox item"""
        item_name = item['item_name']
        item_type = item['item_type']
        rarity = item['rarity']
        description = item['description']
        
        # Create specialized prompts based on item type and rarity
        rarity_styles = {
            'common': "simple, clean design with bronze/brown borders, subtle glow",
            'uncommon': "polished design with silver borders, moderate glow effect", 
            'rare': "elegant design with gold borders, bright golden glow",
            'epic': "luxurious design with purple/violet borders, intense purple glow",
            'legendary': "majestic design with rainbow/diamond borders, radiant multicolor glow"
        }
        
        type_descriptions = {
            'currency': "digital currency coins, cryptocurrency symbols, money icons",
            'boost': "energy symbols, power-up icons, lightning effects, stat boost indicators",
            'cosmetic': "fashion accessories, decorative items, appearance modifiers",
            'premium': "luxury items, VIP symbols, premium badges, exclusive content"
        }
        
        style = rarity_styles.get(rarity, "standard design")
        type_desc = type_descriptions.get(item_type, "gaming item")
        
        prompt = f"""
        Create a professional digital trading card artwork for a gaming lootbox item:
        
        Item: {item_name}
        Type: {type_desc}
        Rarity: {rarity}
        Description: {description}
        
        Style: {style}, fantasy gaming aesthetic, high quality digital art, card game style, dark background with bright accents, cyberpunk/sci-fi theme suitable for a Discord gaming community.
        
        The card should be vertical orientation (portrait), with the item prominently displayed in the center, surrounded by appropriate visual effects that match the rarity level.
        """
        
        try:
            print(f"🎨 Generating artwork for {item_name} ({rarity})")
            
            response = await self.openai_client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1024x1792",  # Portrait orientation for cards
                quality="standard",
                n=1
            )
            
            image_url = response.data[0].url
            print(f"✅ Generated artwork: {image_url}")
            
            return image_url
            
        except Exception as e:
            print(f"❌ Error generating artwork for {item_name}: {e}")
            return None
    
    async def update_item_artwork(self, item_id, image_url):
        """Update the database with the new artwork URL"""
        if image_url:
            query = "UPDATE lootbox_items SET image_url = $1 WHERE id = $2"
            await self.db_conn.execute(query, image_url, item_id)
            print(f"✅ Updated database with artwork for item {item_id}")
        
    async def generate_all_artwork(self):
        """Generate artwork for all lootbox items"""
        await self.connect_to_db()
        
        items = await self.get_lootbox_items()
        print(f"🎮 Found {len(items)} lootbox items to generate artwork for")
        
        successful_generations = 0
        
        for item in items:
            print(f"\n🔄 Processing: {item['item_name']} ({item['rarity']})")
            
            # Generate artwork
            image_url = await self.generate_card_art(item)
            
            if image_url:
                await self.update_item_artwork(item['id'], image_url)
                successful_generations += 1
                
                # Small delay to avoid rate limiting
                await asyncio.sleep(2)
            
        print(f"\n🎉 Generation complete! {successful_generations}/{len(items)} cards generated successfully")
        
        await self.db_conn.close()

async def main():
    generator = LootboxCardArtGenerator()
    await generator.generate_all_artwork()

if __name__ == "__main__":
    asyncio.run(main())