#!/usr/bin/env python3
"""
Fix Gemini Image Generation Configuration
Update to use correct response modalities: TEXT, IMAGE (both required)
"""

import logging
import os
from google import genai
from google.genai import types

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_gemini_image_generation():
    """Test Gemini image generation with correct configuration"""
    try:
        client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        
        # Create a simple test prompt
        prompt = """Generate a professional image of a Boeing 737 aircraft in flight against a blue sky. 
        The aircraft should be clearly visible and identifiable as a commercial airliner.
        Style: Professional aviation photography with good lighting and clarity.
        No text or watermarks should be visible in the image."""
        
        logger.info("Testing Gemini image generation with correct modalities...")
        
        # Use correct modalities: TEXT, IMAGE (both required according to error message)
        response = client.models.generate_content(
            model="gemini-2.0-flash-preview-image-generation",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=['TEXT', 'IMAGE']  # Both TEXT and IMAGE required
            )
        )
        
        if response.candidates and response.candidates[0].content.parts:
            text_parts = []
            image_parts = []
            
            for part in response.candidates[0].content.parts:
                if part.text:
                    text_parts.append(part.text)
                    logger.info(f"Generated text: {part.text}")
                
                if part.inline_data and part.inline_data.data:
                    image_parts.append(part.inline_data.data)
                    # Save test image
                    os.makedirs("generated_artwork", exist_ok=True)
                    with open("generated_artwork/test_boeing_737.png", "wb") as f:
                        f.write(part.inline_data.data)
                    logger.info("✅ Test image saved successfully: test_boeing_737.png")
            
            logger.info(f"Generated {len(text_parts)} text parts and {len(image_parts)} image parts")
            return True
        else:
            logger.error("No response candidates found")
            return False
            
    except Exception as e:
        logger.error(f"Gemini test failed: {e}")
        return False

def create_corrected_gemini_methods():
    """Create corrected Gemini image generation methods"""
    
    corrected_aircraft_method = '''
    def generate_aircraft_image_with_gemini(self, manufacturer: str, model: str, callsign: str = "") -> str:
        """Generate aircraft image using Gemini API with correct modalities"""
        try:
            from google import genai
            from google.genai import types
            import os
            
            client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
            
            # Create detailed prompt for aircraft image
            prompt = f"""Generate a professional, high-quality image of a {manufacturer} {model} aircraft. 
            The image should show the aircraft in flight against a clear blue sky with some clouds.
            Style: Professional aviation photography, crisp and clear, realistic lighting.
            Aircraft should be prominently featured and easily identifiable.
            No text, watermarks, or copyright notices should be visible.
            Please provide description of the generated image."""
            
            # Generate image with correct modalities (both TEXT and IMAGE required)
            response = client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE']  # Both required
                )
            )
            
            if response.candidates and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        # Save generated image
                        image_filename = f"generated_aircraft_{manufacturer}_{model}.png".replace(" ", "_").replace("/", "_")
                        image_path = f"generated_artwork/{image_filename}"
                        
                        os.makedirs("generated_artwork", exist_ok=True)
                        with open(image_path, 'wb') as f:
                            f.write(part.inline_data.data)
                        
                        logger.info(f"✅ Generated aircraft image: {image_filename}")
                        return image_path
            
            return ""
            
        except Exception as e:
            logger.error(f"Gemini image generation error: {e}")
            return ""
    '''
    
    corrected_logo_method = '''
    def generate_manufacturer_logo_with_gemini(self, manufacturer: str) -> str:
        """Generate manufacturer logo using Gemini API with correct modalities"""
        try:
            from google import genai
            from google.genai import types
            import os
            
            client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
            
            # Create prompt for manufacturer logo
            prompt = f"""Generate a clean, professional logo for {manufacturer} aircraft manufacturer.
            Style: Modern, minimalist, corporate logo design.
            Colors: Blue, gray, or black on white background.
            Should look like an authentic aviation company logo.
            No text, just the symbol/emblem part of the logo.
            Square format, clean lines, professional appearance.
            Please describe the logo design."""
            
            # Generate logo with correct modalities
            response = client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation", 
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE']  # Both required
                )
            )
            
            if response.candidates and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        # Save generated logo
                        logo_filename = f"generated_logo_{manufacturer}.png".replace(" ", "_").replace("/", "_")
                        logo_path = f"generated_artwork/{logo_filename}"
                        
                        os.makedirs("generated_artwork", exist_ok=True)
                        with open(logo_path, 'wb') as f:
                            f.write(part.inline_data.data)
                        
                        logger.info(f"✅ Generated manufacturer logo: {logo_filename}")
                        return logo_path
            
            return ""
            
        except Exception as e:
            logger.error(f"Gemini logo generation error: {e}")
            return ""
    '''
    
    return corrected_aircraft_method, corrected_logo_method

def main():
    """Test Gemini image generation and show corrected methods"""
    logger.info("🧪 Testing Gemini Image Generation Configuration")
    
    success = test_gemini_image_generation()
    
    if success:
        logger.info("✅ Gemini image generation working correctly!")
        aircraft_method, logo_method = create_corrected_gemini_methods()
        
        logger.info("📝 Corrected methods ready for integration:")
        logger.info("✅ generate_aircraft_image_with_gemini() - Fixed")
        logger.info("✅ generate_manufacturer_logo_with_gemini() - Fixed")
        
    else:
        logger.error("❌ Gemini image generation still failing")

if __name__ == "__main__":
    main()