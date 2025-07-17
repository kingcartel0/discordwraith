#!/usr/bin/env python3
"""
Generate AI artwork for Premium Case lootbox prizes using Gemini Pro API
"""

import os
import asyncio
from google import genai
from google.genai import types

# Initialize Gemini AI client
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

async def generate_premium_artwork():
    """Generate AI artwork for all Premium Case prizes"""
    
    # Define all Premium Case prizes with their artwork prompts
    prizes = [
        {
            "name": "Small Currency Bonus",
            "filename": "small_currency_bonus.png",
            "prompt": "A small stack of golden coins with CARTEL branding, dark gaming theme with subtle glow effects, professional Discord-style design with dark background #36393F, golden accents #FAA61A, no text or logos"
        },
        {
            "name": "Daily Streak Bonus", 
            "filename": "daily_streak_bonus.png",
            "prompt": "A fire flame symbol with golden currency coins, streak counter aesthetic, dark gaming theme with orange and gold colors, Discord-style background #36393F, no text or logos"
        },
        {
            "name": "Medium Currency Pack",
            "filename": "medium_currency_pack.png", 
            "prompt": "Medium-sized treasure chest filled with diamond-shaped currency tokens, premium gaming aesthetic, dark background #36393F with diamond blue accents #5865F2, no text or logos"
        },
        {
            "name": "Steam Gift Card $10",
            "filename": "steam_gift_card_10.png",
            "prompt": "Gaming controller with Steam-inspired aesthetic, blue and black color scheme, premium gift card design, dark background #36393F, gaming elements, no text or logos"
        },
        {
            "name": "Discord Nitro Basic",
            "filename": "discord_nitro_basic.png",
            "prompt": "Discord Nitro premium badge with purple gradient, modern Discord UI design, premium subscription aesthetic, dark background #36393F, purple accents #5865F2, no text or logos"
        },
        {
            "name": "Large Currency Pack",
            "filename": "large_currency_pack.png",
            "prompt": "Large treasure vault with overflowing golden currency, premium gambling aesthetic, dark background #36393F with bright golden glow effects #FAA61A, no text or logos"
        },
        {
            "name": "Amazon Gift Card $15",
            "filename": "amazon_gift_card_15.png",
            "prompt": "Premium package delivery box with Amazon-style aesthetic, orange and black color scheme, gift card design, dark background #36393F, no text or logos"
        },
        {
            "name": "Discord Nitro Premium",
            "filename": "discord_nitro_premium.png",
            "prompt": "Royal crown with Discord Nitro premium aesthetic, golden crown with purple gems, premium subscription design, dark background #36393F, royal purple and gold colors, no text or logos"
        },
        {
            "name": "Steam Gift Card $25",
            "filename": "steam_gift_card_25.png",
            "prompt": "High-end gaming setup with Steam aesthetic, premium gaming hardware, blue and silver color scheme, dark background #36393F, no text or logos"
        },
        {
            "name": "Cryptocurrency Bonus",
            "filename": "cryptocurrency_bonus.png",
            "prompt": "Bitcoin symbol with cryptocurrency aesthetic, golden Bitcoin coin with digital effects, blockchain theme, dark background #36393F, orange and gold accents, no text or logos"
        },
        {
            "name": "Amazon Gift Card $50",
            "filename": "amazon_gift_card_50.png",
            "prompt": "Premium trophy-style package with Amazon aesthetic, golden trophy design, luxury gift card presentation, dark background #36393F, gold and orange colors, no text or logos"
        },
        {
            "name": "Discord Nitro Premium (3 months)",
            "filename": "discord_nitro_premium_3months.png",
            "prompt": "Ultra-premium Discord crown with multiple gems, royal aesthetic, premium subscription design, dark background #36393F, royal purple and gold with diamond accents, no text or logos"
        },
        {
            "name": "Ultimate Currency Jackpot",
            "filename": "ultimate_currency_jackpot.png",
            "prompt": "Massive gold treasure vault explosion with currency overflowing, jackpot aesthetic, golden explosion effects, dark background #36393F, brilliant gold and yellow effects #FAA61A, no text or logos"
        }
    ]
    
    # Create artwork directory if it doesn't exist
    artwork_dir = "generated_artwork"
    os.makedirs(artwork_dir, exist_ok=True)
    
    print("🎨 Starting AI artwork generation for Premium Case prizes...")
    print(f"📁 Artwork will be saved to: {artwork_dir}/")
    
    successful_generations = 0
    failed_generations = 0
    
    for i, prize in enumerate(prizes, 1):
        try:
            print(f"\n🖼️  Generating artwork {i}/{len(prizes)}: {prize['name']}")
            
            # Generate artwork using Gemini 2.0 Flash with image generation capabilities
            response = client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation",
                contents=prize["prompt"],
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE']
                )
            )
            
            if response.candidates and response.candidates[0].content:
                content = response.candidates[0].content
                
                # Save the generated image
                for part in content.parts:
                    if part.inline_data and part.inline_data.data:
                        filepath = os.path.join(artwork_dir, prize["filename"])
                        with open(filepath, 'wb') as f:
                            f.write(part.inline_data.data)
                        
                        # Get file size for confirmation
                        file_size = os.path.getsize(filepath)
                        print(f"✅ Saved: {prize['filename']} ({file_size:,} bytes)")
                        successful_generations += 1
                        break
                else:
                    print(f"❌ Failed: No image data in response for {prize['name']}")
                    failed_generations += 1
            else:
                print(f"❌ Failed: No response content for {prize['name']}")
                failed_generations += 1
                
        except Exception as e:
            print(f"❌ Error generating artwork for {prize['name']}: {str(e)}")
            failed_generations += 1
    
    print(f"\n🎯 AI Artwork Generation Complete!")
    print(f"✅ Successfully generated: {successful_generations}/{len(prizes)} artworks")
    print(f"❌ Failed generations: {failed_generations}/{len(prizes)} artworks")
    
    if successful_generations > 0:
        print(f"📁 All artwork saved to: {artwork_dir}/")
        print("🎨 Premium Case now has AI-generated artwork for enhanced visual appeal!")
    
    return successful_generations

if __name__ == "__main__":
    asyncio.run(generate_premium_artwork())