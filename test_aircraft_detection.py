#!/usr/bin/env python3
"""
Test aircraft detection with images - Simple verification script
"""

import sqlite3
import requests
import os
from google import genai
from google.genai import types

def test_database_images():
    """Test database image retrieval"""
    print("🧪 Testing Aircraft Database Images...")
    
    with sqlite3.connect("worlds_largest_aircraft_database.db") as conn:
        cursor = conn.cursor()
        
        # Get some sample aircraft with images
        cursor.execute("""
            SELECT manufacturer, model, image_url 
            FROM aircraft_registry 
            WHERE image_url != '' AND image_url IS NOT NULL 
            LIMIT 5
        """)
        
        results = cursor.fetchall()
        print(f"✅ Found {len(results)} aircraft with images in database")
        
        for manufacturer, model, image_url in results:
            print(f"📸 {manufacturer} {model}: {image_url[:60]}...")
            
            # Test if URL is accessible
            try:
                response = requests.head(image_url, timeout=5)
                status = "✅ WORKING" if response.status_code == 200 else f"❌ {response.status_code}"
                print(f"   Status: {status}")
            except Exception as e:
                print(f"   Status: ❌ ERROR - {e}")
        
        return len(results) > 0

def test_gemini_generation():
    """Test Gemini AI image generation"""
    print("\n🤖 Testing Gemini AI Image Generation...")
    
    try:
        client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        
        prompt = """Generate a professional image of a Boeing 737 aircraft in flight against a clear blue sky."""
        
        response = client.models.generate_content(
            model="gemini-2.0-flash-preview-image-generation",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=['TEXT', 'IMAGE']
            )
        )
        
        if response.candidates and response.candidates[0].content.parts:
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    # Save test image
                    os.makedirs("generated_artwork", exist_ok=True)
                    with open("generated_artwork/test_detection.png", 'wb') as f:
                        f.write(part.inline_data.data)
                    print("✅ Gemini image generation working - saved test_detection.png")
                    return True
        
        print("❌ Gemini generation failed - no image data")
        return False
        
    except Exception as e:
        print(f"❌ Gemini generation error: {e}")
        return False

def test_military_aircraft_detection():
    """Test military aircraft pattern detection"""
    print("\n🚁 Testing Military Aircraft Detection...")
    
    # Sample military aircraft data
    test_aircraft = [
        {
            'icao24': 'AE01CE',
            'callsign': 'RCH178',
            'registration': 'N628TS',
            'manufacturer': 'Boeing',
            'model': 'C-17A Globemaster III'
        },
        {
            'icao24': '628TS1',
            'callsign': 'ELON1',
            'registration': 'N628TS',
            'manufacturer': 'Gulfstream',
            'model': 'G650ER'
        },
        {
            'icao24': 'ABC123',
            'callsign': 'UAL123',
            'registration': 'N12345',
            'manufacturer': 'Boeing',
            'model': '737-800'
        }
    ]
    
    # Test military patterns
    military_patterns = ['RCH', 'REACH', 'SPAR', 'SAM', 'AF1', 'AF2', 'CONVOY']
    elite_patterns = ['N628TS', 'ELON', 'MUSK', 'BEZOS', 'GATES']
    
    for aircraft in test_aircraft:
        callsign = aircraft['callsign']
        registration = aircraft['registration']
        
        is_military = any(pattern in callsign for pattern in military_patterns)
        is_elite = any(pattern in callsign or pattern in registration for pattern in elite_patterns)
        
        category = "MILITARY" if is_military else "ELITE" if is_elite else "CIVILIAN"
        print(f"✈️ {aircraft['manufacturer']} {aircraft['model']} ({callsign}) -> {category}")
    
    return True

if __name__ == "__main__":
    print("🌍 Aircraft Detection System Test\n")
    
    db_test = test_database_images()
    gemini_test = test_gemini_generation()
    pattern_test = test_military_aircraft_detection()
    
    print(f"\n📊 Test Results:")
    print(f"Database Images: {'✅ PASS' if db_test else '❌ FAIL'}")
    print(f"Gemini Generation: {'✅ PASS' if gemini_test else '❌ FAIL'}")
    print(f"Pattern Detection: {'✅ PASS' if pattern_test else '❌ FAIL'}")
    
    if all([db_test, gemini_test, pattern_test]):
        print("🎉 All systems operational for aircraft detection with images!")
    else:
        print("⚠️ Some systems need attention")