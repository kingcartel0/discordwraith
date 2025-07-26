#!/usr/bin/env python3
"""
Wipe All Previous Images and Integrate 20,000 Aircraft Database
Generate missing images/logos with Gemini API
"""

import sqlite3
import logging
import os
import json
import requests
from typing import Optional, Dict
from google import genai
from google.genai import types

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class DatabaseImageIntegration:
    def __init__(self):
        self.db_path = "worlds_largest_aircraft_database.db"
        self.gemini_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        self.generated_images = {}
        self.generated_logos = {}
        
        # Initialize database connection
        self.init_database_integration()
    
    def init_database_integration(self):
        """Initialize database integration for aircraft tracking systems"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Check if our 20k aircraft database exists
                cursor.execute("SELECT COUNT(*) FROM aircraft_registry")
                count = cursor.fetchone()[0]
                logging.info(f"✅ Connected to aircraft database with {count:,} aircraft")
                
                if count < 20000:
                    logging.warning(f"Database only has {count} aircraft, expected 20,000")
                
        except Exception as e:
            logging.error(f"❌ Database connection error: {e}")
    
    def wipe_all_previous_images(self):
        """Completely wipe all previous images from all tracking systems"""
        logging.info("🗑️ WIPING ALL PREVIOUS IMAGES FROM AIRCRAFT SYSTEMS")
        
        files_to_clean = [
            "enhanced_military_tracker_clean.py",
            "elite_aircraft_tracker.py", 
            "comprehensive_military_tracker.py",
            "enhanced_military_tracker.py",
            "aircraft_persistence_system.py"
        ]
        
        for file_path in files_to_clean:
            if os.path.exists(file_path):
                self.clean_hardcoded_images(file_path)
        
        # Also clean database of any remaining placeholder URLs
        self.clean_database_images()
    
    def clean_hardcoded_images(self, file_path: str):
        """Remove hardcoded image URLs from Python files"""
        try:
            with open(file_path, 'r') as f:
                content = f.read()
            
            # Remove all hardcoded image URLs
            lines = content.split('\n')
            cleaned_lines = []
            
            for line in lines:
                # Skip lines with hardcoded image URLs
                if any(pattern in line.lower() for pattern in [
                    'https://upload.wikimedia.org',
                    'https://logos-world.net',
                    'https://img.shields.io',
                    'https://via.placeholder.com',
                    'wikimedia.org',
                    'wikipedia.org',
                    '.jpg', '.png', '.gif', '.webp'
                ]) and ('image_url' in line or 'logo' in line):
                    # Replace with database lookup
                    if 'image_url' in line:
                        cleaned_lines.append(f"                image_url = self.get_database_aircraft_image(manufacturer, model, callsign)")
                    elif 'logo' in line:
                        cleaned_lines.append(f"                manufacturer_logo = self.get_database_manufacturer_logo(manufacturer)")
                    continue
                
                cleaned_lines.append(line)
            
            # Write cleaned content back
            with open(file_path, 'w') as f:
                f.write('\n'.join(cleaned_lines))
            
            logging.info(f"✅ Cleaned hardcoded images from {file_path}")
            
        except Exception as e:
            logging.error(f"❌ Error cleaning {file_path}: {e}")
    
    def clean_database_images(self):
        """Remove all placeholder images from database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Count before cleaning
                cursor.execute("SELECT COUNT(*) FROM aircraft_registry WHERE image_url LIKE '%placeholder%' OR image_url LIKE '%logo%' OR image_url LIKE '%wikimedia%'")
                before_count = cursor.fetchone()[0]
                
                # Clean all non-authentic image URLs
                cursor.execute('''
                    UPDATE aircraft_registry 
                    SET image_url = '', manufacturer_logo = ''
                    WHERE image_url LIKE '%placeholder%' 
                    OR image_url LIKE '%logos-world%'
                    OR image_url LIKE '%wikimedia%'
                    OR image_url LIKE '%wikipedia%'
                    OR image_url LIKE '%shields.io%'
                    OR image_url LIKE '%via.placeholder%'
                    OR manufacturer_logo LIKE '%placeholder%'
                    OR manufacturer_logo LIKE '%logos-world%'
                    OR manufacturer_logo LIKE '%wikimedia%'
                ''')
                
                conn.commit()
                logging.info(f"✅ Cleaned {before_count} placeholder images from database")
                
        except Exception as e:
            logging.error(f"❌ Database cleaning error: {e}")
    
    def add_database_integration_methods(self):
        """Add database integration methods to tracking systems"""
        
        integration_code = '''
    def get_database_aircraft_image(self, manufacturer: str, model: str, callsign: str = "") -> str:
        """Get aircraft image from 20k aircraft database or generate with Gemini"""
        try:
            import sqlite3
            import os
            from google import genai
            from google.genai import types
            
            # Search database first
            with sqlite3.connect("worlds_largest_aircraft_database.db") as conn:
                cursor = conn.cursor()
                
                # Try exact manufacturer + model match
                cursor.execute("""
                    SELECT image_url FROM aircraft_registry 
                    WHERE UPPER(manufacturer) = ? AND UPPER(model) LIKE ?
                    AND image_url != "" AND image_url IS NOT NULL
                    LIMIT 1
                """, (manufacturer.upper(), f"%{model.upper()}%"))
                
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
                
                # Try manufacturer match only
                cursor.execute("""
                    SELECT image_url FROM aircraft_registry 
                    WHERE UPPER(manufacturer) = ?
                    AND image_url != "" AND image_url IS NOT NULL
                    LIMIT 1
                """, (manufacturer.upper(),))
                
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
            
            # Generate with Gemini if not found
            return self.generate_aircraft_image_with_gemini(manufacturer, model, callsign)
            
        except Exception as e:
            logger.error(f"Database image lookup error: {e}")
            return self.generate_aircraft_image_with_gemini(manufacturer, model, callsign)
    
    def get_database_manufacturer_logo(self, manufacturer: str) -> str:
        """Get manufacturer logo from database or generate with Gemini"""
        try:
            import sqlite3
            import os
            from google import genai
            
            # Search database for manufacturer logo
            with sqlite3.connect("worlds_largest_aircraft_database.db") as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT manufacturer_logo FROM aircraft_registry 
                    WHERE UPPER(manufacturer) = ?
                    AND manufacturer_logo != "" AND manufacturer_logo IS NOT NULL
                    LIMIT 1
                """, (manufacturer.upper(),))
                
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
            
            # Generate with Gemini if not found
            return self.generate_manufacturer_logo_with_gemini(manufacturer)
            
        except Exception as e:
            logger.error(f"Database logo lookup error: {e}")
            return self.generate_manufacturer_logo_with_gemini(manufacturer)
    
    def generate_aircraft_image_with_gemini(self, manufacturer: str, model: str, callsign: str = "") -> str:
        """Generate aircraft image using Gemini API"""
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
            No text, watermarks, or copyright notices should be visible."""
            
            # Generate image
            response = client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['IMAGE']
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
                        
                        # Return relative path for Discord embed
                        return f"attachment://{image_filename}"
            
            # Fallback to simple colored rectangle if generation fails
            return ""
            
        except Exception as e:
            logger.error(f"Gemini image generation error: {e}")
            return ""
    
    def generate_manufacturer_logo_with_gemini(self, manufacturer: str) -> str:
        """Generate manufacturer logo using Gemini API"""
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
            Square format, clean lines, professional appearance."""
            
            # Generate logo
            response = client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation", 
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['IMAGE']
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
                        
                        return f"attachment://{logo_filename}"
            
            return ""
            
        except Exception as e:
            logger.error(f"Gemini logo generation error: {e}")
            return ""
'''

        # Add integration methods to main tracking files
        tracking_files = [
            "enhanced_military_tracker_clean.py",
            "elite_aircraft_tracker.py"
        ]
        
        for file_path in tracking_files:
            if os.path.exists(file_path):
                self.inject_database_methods(file_path, integration_code)
    
    def inject_database_methods(self, file_path: str, integration_code: str):
        """Inject database integration methods into tracking files"""
        try:
            with open(file_path, 'r') as f:
                content = f.read()
            
            # Find class definition to inject methods
            lines = content.split('\n')
            modified_lines = []
            injected = False
            
            for i, line in enumerate(lines):
                modified_lines.append(line)
                
                # Look for class definition and inject after __init__ method
                if 'class ' in line and 'Tracker' in line and not injected:
                    # Find end of __init__ method
                    for j in range(i+1, len(lines)):
                        modified_lines.append(lines[j])
                        if lines[j].strip().startswith('def ') and '__init__' not in lines[j]:
                            # Inject our methods before next method
                            modified_lines.extend(integration_code.split('\n'))
                            injected = True
                            break
                    break
            
            # If not injected yet, add at end of file
            if not injected:
                modified_lines.extend(integration_code.split('\n'))
            
            # Write back modified content
            with open(file_path, 'w') as f:
                f.write('\n'.join(modified_lines))
            
            logging.info(f"✅ Injected database methods into {file_path}")
            
        except Exception as e:
            logging.error(f"❌ Error injecting methods into {file_path}: {e}")
    
    def populate_missing_images_with_gemini(self):
        """Generate missing aircraft images and logos using Gemini"""
        logging.info("🎨 Generating missing images with Gemini AI")
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get aircraft without images (sample for testing)
                cursor.execute('''
                    SELECT DISTINCT manufacturer, model 
                    FROM aircraft_registry 
                    WHERE (image_url = "" OR image_url IS NULL)
                    AND manufacturer != ""
                    LIMIT 10
                ''')
                
                missing_images = cursor.fetchall()
                
                for manufacturer, model in missing_images:
                    # Generate aircraft image
                    image_path = self.generate_aircraft_image(manufacturer, model)
                    if image_path:
                        # Update database with generated image
                        cursor.execute('''
                            UPDATE aircraft_registry 
                            SET image_url = ? 
                            WHERE manufacturer = ? AND model = ?
                            AND (image_url = "" OR image_url IS NULL)
                        ''', (image_path, manufacturer, model))
                        
                        logging.info(f"✅ Generated image for {manufacturer} {model}")
                
                # Generate manufacturer logos
                cursor.execute('''
                    SELECT DISTINCT manufacturer 
                    FROM aircraft_registry 
                    WHERE (manufacturer_logo = "" OR manufacturer_logo IS NULL)
                    AND manufacturer != ""
                    LIMIT 5
                ''')
                
                missing_logos = cursor.fetchall()
                
                for (manufacturer,) in missing_logos:
                    logo_path = self.generate_manufacturer_logo(manufacturer)
                    if logo_path:
                        cursor.execute('''
                            UPDATE aircraft_registry 
                            SET manufacturer_logo = ? 
                            WHERE manufacturer = ?
                            AND (manufacturer_logo = "" OR manufacturer_logo IS NULL)
                        ''', (logo_path, manufacturer))
                        
                        logging.info(f"✅ Generated logo for {manufacturer}")
                
                conn.commit()
                
        except Exception as e:
            logging.error(f"❌ Gemini generation error: {e}")
    
    def generate_aircraft_image(self, manufacturer: str, model: str) -> Optional[str]:
        """Generate aircraft image using Gemini"""
        try:
            prompt = f"""Generate a professional aviation photograph of a {manufacturer} {model} aircraft.
            
            Requirements:
            - High-quality, realistic aircraft image
            - Aircraft should be in flight or on tarmac
            - Clear blue sky background
            - Professional aviation photography style
            - No text, watermarks, or copyright notices
            - Aircraft should be clearly recognizable as {manufacturer} {model}"""
            
            response = self.gemini_client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['IMAGE']
                )
            )
            
            if response.candidates and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        # Save generated image
                        filename = f"aircraft_{manufacturer}_{model}.png".replace(" ", "_").replace("/", "_")
                        filepath = f"generated_artwork/{filename}"
                        
                        os.makedirs("generated_artwork", exist_ok=True)
                        with open(filepath, 'wb') as f:
                            f.write(part.inline_data.data)
                        
                        return filepath
            
            return None
            
        except Exception as e:
            logging.error(f"Error generating aircraft image: {e}")
            return None
    
    def generate_manufacturer_logo(self, manufacturer: str) -> Optional[str]:
        """Generate manufacturer logo using Gemini"""
        try:
            prompt = f"""Generate a clean, professional logo for {manufacturer} aircraft manufacturer.
            
            Requirements:
            - Modern, minimalist corporate logo design
            - Professional aviation industry appearance
            - Blue, gray, or black colors on white background
            - Square format, clean lines
            - No text, just the symbol/emblem
            - Should look like an authentic aviation company logo"""
            
            response = self.gemini_client.models.generate_content(
                model="gemini-2.0-flash-preview-image-generation",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['IMAGE']
                )
            )
            
            if response.candidates and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        # Save generated logo
                        filename = f"logo_{manufacturer}.png".replace(" ", "_").replace("/", "_")
                        filepath = f"generated_artwork/{filename}"
                        
                        os.makedirs("generated_artwork", exist_ok=True)
                        with open(filepath, 'wb') as f:
                            f.write(part.inline_data.data)
                        
                        return filepath
            
            return None
            
        except Exception as e:
            logging.error(f"Error generating manufacturer logo: {e}")
            return None
    
    def get_database_statistics(self):
        """Get final database integration statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT COUNT(*) FROM aircraft_registry')
                total = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM aircraft_registry WHERE image_url != "" AND image_url IS NOT NULL')
                with_images = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM aircraft_registry WHERE manufacturer_logo != "" AND manufacturer_logo IS NOT NULL')
                with_logos = cursor.fetchone()[0]
                
                logging.info("=" * 80)
                logging.info("DATABASE INTEGRATION STATISTICS")
                logging.info("=" * 80)
                logging.info(f"Total Aircraft: {total:,}")
                logging.info(f"With Images: {with_images:,} ({(with_images/total)*100:.1f}%)")
                logging.info(f"With Logos: {with_logos:,} ({(with_logos/total)*100:.1f}%)")
                logging.info("=" * 80)
                
        except Exception as e:
            logging.error(f"❌ Statistics error: {e}")

def main():
    integrator = DatabaseImageIntegration()
    
    # Step 1: Wipe all previous images
    integrator.wipe_all_previous_images()
    
    # Step 2: Add database integration methods
    integrator.add_database_integration_methods()
    
    # Step 3: Generate missing content with Gemini
    integrator.populate_missing_images_with_gemini()
    
    # Step 4: Show final statistics
    integrator.get_database_statistics()

if __name__ == "__main__":
    main()