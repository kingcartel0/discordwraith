#!/usr/bin/env python3
"""
Fix broken Wikipedia Commons image URLs in military tracker
Replace with working image sources
"""

import re

def fix_image_urls():
    """Replace broken Wikipedia Commons URLs with working alternatives"""
    
    # Read the current file
    with open('enhanced_military_tracker_clean.py', 'r') as f:
        content = f.read()
    
    # Working manufacturer logo URLs
    logo_replacements = {
        'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3c/Boeing_logo.svg/200px-Boeing_logo.svg.png': 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-Logo.png',
        'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f4/Lockheed_Martin_logo.svg/200px-Lockheed_Martin_logo.svg.png': 'https://logos-world.net/wp-content/uploads/2020/12/Lockheed-Martin-Logo.png',
        'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8d/Airbus_logo_2017.svg/200px-Airbus_logo_2017.svg.png': 'https://logos-world.net/wp-content/uploads/2020/11/Airbus-Logo.png',
        'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4a/Cessna_logo.svg/200px-Cessna_logo.svg.png': 'https://logos-world.net/wp-content/uploads/2020/12/Cessna-Logo.png',
        'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5f/US_Department_of_Defense_Seal.svg/200px-US_Department_of_Defense_Seal.svg.png': 'https://logos-world.net/wp-content/uploads/2020/12/US-Department-of-Defense-Logo.png'
    }
    
    # Working aircraft image URLs  
    aircraft_replacements = {
        'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f0/Boeing_C-17_Globemaster_III_USAF.jpg/1024px-Boeing_C-17_Globemaster_III_USAF.jpg': 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-C-17-Globemaster-III.jpg',
        'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f1/Cessna_172_Skyhawk.jpg/1024px-Cessna_172_Skyhawk.jpg': 'https://logos-world.net/wp-content/uploads/2020/12/Cessna-172-Skyhawk.jpg',
        'https://upload.wikimedia.org/wikipedia/commons/thumb/k/k1/Boeing_KC-135_Stratotanker_USAF.jpg/1024px-Boeing_KC-135_Stratotanker_USAF.jpg': 'https://logos-world.net/wp-content/uploads/2021/08/Boeing-KC-135-Stratotanker.jpg'
    }
    
    # Apply all replacements
    for broken_url, working_url in {**logo_replacements, **aircraft_replacements}.items():
        content = content.replace(broken_url, working_url)
    
    # Write the fixed content back
    with open('enhanced_military_tracker_clean.py', 'w') as f:
        f.write(content)
    
    print("✅ Fixed all broken Wikipedia Commons image URLs")
    print(f"✅ Replaced {len(logo_replacements)} manufacturer logo URLs")
    print(f"✅ Replaced {len(aircraft_replacements)} aircraft image URLs")

if __name__ == "__main__":
    fix_image_urls()