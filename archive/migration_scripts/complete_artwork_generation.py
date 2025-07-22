#!/usr/bin/env python3
"""
Complete the remaining artwork generation for lootbox prizes
"""

import os
import logging
from google import genai
from google.genai import types

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def complete_artwork_generation():
    """Generate remaining artwork"""
    try:
        # Initialize Gemini AI
        client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        
        # Ensure artwork directory exists
        artwork_dir = "generated_artwork"
        os.makedirs(artwork_dir, exist_ok=True)
        
        # Define remaining prizes
        remaining_prizes = [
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
        
        # Generate artwork for remaining prizes
        for prize in remaining_prizes:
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
    success = complete_artwork_generation()
    if success:
        print("✅ Remaining AI artwork generation completed!")
    else:
        print("❌ AI artwork generation failed!")