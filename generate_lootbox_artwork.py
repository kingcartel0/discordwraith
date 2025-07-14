#!/usr/bin/env python3
"""
Generate AI artwork for lootbox prizes with Discord theming, no text or logos
"""

import os
import logging
from google import genai
from google.genai import types

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_lootbox_artwork():
    """Generate AI artwork for all lootbox prizes"""
    try:
        # Initialize Gemini AI
        client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        
        # Ensure artwork directory exists
        artwork_dir = "generated_artwork"
        os.makedirs(artwork_dir, exist_ok=True)
        
        # Define prizes with Discord-themed prompts (no text/logos)
        prizes = [
            {
                "name": "Bitcoin Jackpot",
                "filename": "bitcoin_jackpot.png",
                "prompt": "Bitcoin cryptocurrency symbol with Discord dark theme colors (#36393F background, #FAA61A golden accents), modern gaming aesthetic, digital currency symbol, clean abstract design, no text or logos whatsoever, premium legendary rarity styling"
            },
            {
                "name": "Ethereum Bonus", 
                "filename": "ethereum_bonus.png",
                "prompt": "Ethereum diamond symbol with Discord blurple theme (#5865F2 background, #4752C4 accents), sleek modern design, cryptocurrency diamond shape, digital art aesthetic, no text or logos whatsoever, epic rarity styling"
            },
            {
                "name": "CARTEL Coins",
                "filename": "cartel_coins.png", 
                "prompt": "Gold coins stack with Discord color scheme (#FAA61A golden coins, #36393F background), gaming-inspired design, premium currency symbols, no text or logos whatsoever, rare rarity styling"
            },
            {
                "name": "Discord Nitro Boost",
                "filename": "discord_nitro_boost.png",
                "prompt": "Rocket or boost symbol with Discord Nitro purple gradient (#7289DA to #5865F2), modern UI design, acceleration symbol, premium aesthetic, no text or logos whatsoever, epic rarity styling"
            },
            {
                "name": "Small Coin Bundle",
                "filename": "small_coin_bundle.png",
                "prompt": "Small coin stack with Discord green (#43B581) and dark theme (#36393F background), simple clean design, minimalist currency symbols, no text or logos whatsoever, common rarity styling"
            },
            {
                "name": "Premium Role",
                "filename": "premium_role.png",
                "prompt": "Crown or royal badge symbol with Discord color palette (#7289DA royal purple, #FAA61A gold tones), elegant design, premium role indicator, no text or logos whatsoever, rare rarity styling"
            }
        ]
        
        # Generate artwork for each prize
        for prize in prizes:
            artwork_path = os.path.join(artwork_dir, prize["filename"])
            
            if os.path.exists(artwork_path):
                logger.info(f"✅ Artwork already exists: {artwork_path}")
                continue
                
            logger.info(f"🎨 Generating artwork for {prize['name']}...")
            
            try:
                # Generate image using Gemini AI
                response = client.models.generate_content(
                    model="gemini-2.0-flash-preview-image-generation",
                    contents=prize["prompt"],
                    config=types.GenerateContentConfig(
                        response_modalities=['TEXT', 'IMAGE']
                    )
                )
                
                if response.candidates and response.candidates[0].content.parts:
                    for part in response.candidates[0].content.parts:
                        if part.inline_data and part.inline_data.data:
                            with open(artwork_path, 'wb') as f:
                                f.write(part.inline_data.data)
                            logger.info(f"✅ Generated artwork: {artwork_path}")
                            break
                else:
                    logger.error(f"❌ No image data received for {prize['name']}")
                    
            except Exception as e:
                logger.error(f"❌ Failed to generate artwork for {prize['name']}: {e}")
                continue
        
        logger.info("🎉 Artwork generation completed!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error generating artwork: {e}")
        return False

if __name__ == "__main__":
    success = generate_lootbox_artwork()
    if success:
        print("✅ AI artwork generation completed!")
    else:
        print("❌ AI artwork generation failed!")