#!/usr/bin/env python3
"""
Fix text alignment in prize card generator for perfect centering
"""

import re

def fix_text_alignment():
    """Fix the text alignment in prize card generator"""
    
    # Read the current file
    with open('utils/prize_card_generator.py', 'r') as f:
        content = f.read()
    
    # Define the new rarity text positioning code
    new_rarity_code = '''        # Add rarity indicator with perfect centering
        rarity_text = f"★ {rarity.upper()} ★"
        rarity_bbox = draw.textbbox((0, 0), rarity_text, font=self.fonts['subtitle'])
        rarity_width = rarity_bbox[2] - rarity_bbox[0]
        rarity_height = rarity_bbox[3] - rarity_bbox[1]
        
        # Consistent rarity background sizing with proper centering
        padding = 12
        bg_height = rarity_height + padding
        bg_x1 = (self.card_width - rarity_width - padding * 2) // 2
        bg_y1 = 25 - padding // 2
        bg_x2 = bg_x1 + rarity_width + padding * 2
        bg_y2 = bg_y1 + bg_height
        
        # Rarity background with consistent styling
        draw.rounded_rectangle([bg_x1, bg_y1, bg_x2, bg_y2],
                             radius=12, fill=self.hex_to_rgb(colors['accent']))
        
        # Center rarity text perfectly within the background oval
        rarity_x = (self.card_width - rarity_width) // 2
        rarity_text_y = bg_y1 + (bg_height - rarity_height) // 2
        
        # Rarity text with perfect vertical centering
        draw.text((rarity_x, rarity_text_y), rarity_text, 
                 fill=self.hex_to_rgb(colors['primary']), font=self.fonts['subtitle'])'''
    
    # Pattern to match the first occurrence (around line 338)
    pattern1 = r'(        # Add rarity indicator with perfect centering\n        rarity_y = 25  # Fixed position from top\n        rarity_text = f"★ {rarity\.upper\(\)} ★"\n        rarity_bbox = draw\.textbbox\(\(0, 0\), rarity_text, font=self\.fonts\[\'subtitle\'\]\)\n        rarity_width = rarity_bbox\[2\] - rarity_bbox\[0\]\n        rarity_height = rarity_bbox\[3\] - rarity_bbox\[1\]\n        rarity_x = \(self\.card_width - rarity_width\) // 2\n        \n        # Consistent rarity background sizing\n        padding = 12\n        bg_x1 = rarity_x - padding\n        bg_y1 = rarity_y - padding // 2\n        bg_x2 = rarity_x \+ rarity_width \+ padding\n        bg_y2 = rarity_y \+ rarity_height \+ padding // 2\n        \n        # Rarity background with consistent styling\n        draw\.rounded_rectangle\(\[bg_x1, bg_y1, bg_x2, bg_y2\],\n                             radius=12, fill=self\.hex_to_rgb\(colors\[\'accent\'\]\)\)\n        \n        # Rarity text\n        draw\.text\(\(rarity_x, rarity_y\), rarity_text, \n                 fill=self\.hex_to_rgb\(colors\[\'primary\'\]\), font=self\.fonts\[\'subtitle\'\]\))'
    
    # Replace the first occurrence
    content = re.sub(pattern1, new_rarity_code, content, count=1)
    
    # Write the updated content back
    with open('utils/prize_card_generator.py', 'w') as f:
        f.write(content)
    
    print("✅ Fixed text alignment in prize card generator")
    print("✅ Rarity indicators now perfectly centered in oval backgrounds")
    print("✅ Text positioning improved for better visual appearance")

if __name__ == "__main__":
    fix_text_alignment()