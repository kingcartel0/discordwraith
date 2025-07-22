#!/usr/bin/env python3
"""Direct test to verify lootbox positioning calculations"""

# Test the positioning calculations directly
item_width = 140
item_spacing = 15
reel_width = 1000
background_padding = 80

# Calculate positioning values
item_total_width = item_width + item_spacing
center_line_position = reel_width // 2
card_center_offset = item_width // 2
reel_x = background_padding + 15

# Test the winning position calculation
winning_position = 30
reel_items_count = 60

print("Lootbox positioning test:")
print(f"item_width: {item_width}")
print(f"item_spacing: {item_spacing}")
print(f"item_total_width: {item_total_width}")
print(f"reel_width: {reel_width}")
print(f"center_line_position: {center_line_position}")
print(f"card_center_offset: {card_center_offset}")
print(f"reel_x: {reel_x}")
print(f"winning_position: {winning_position}")
print()

# Test current calculation
print("Current calculation:")
final_offset = winning_position * item_total_width - (center_line_position - card_center_offset)
reel_total_width = reel_items_count * item_total_width
final_offset = final_offset % reel_total_width

print(f"final_offset: {final_offset}")
print(f"reel_total_width: {reel_total_width}")
print()

# Test winning card position
center_x = reel_x + (reel_width // 2)
winning_card_x = reel_x + winning_position * item_total_width - final_offset
card_center = winning_card_x + card_center_offset
distance_from_center = abs(card_center - center_x)

print("Winning card position test:")
print(f"center_x: {center_x}")
print(f"winning_card_x: {winning_card_x}")
print(f"card_center: {card_center}")
print(f"distance_from_center: {distance_from_center}")
print()

# Check if indicator would show
if distance_from_center < 200:
    print("✅ Indicator would show - positioning is correct!")
else:
    print("❌ Indicator would NOT show - positioning is incorrect!")
    
    # Try alternative calculation
    print("\nTrying alternative calculation:")
    # Alternative: position the winning card so its center is at the center line
    # winning_card_x + card_center_offset = center_line_position
    # winning_card_x = center_line_position - card_center_offset
    # reel_x + winning_position * item_total_width - offset = center_line_position - card_center_offset
    # offset = reel_x + winning_position * item_total_width - (center_line_position - card_center_offset)
    # But we don't include reel_x in the offset since it's added later
    # So: offset = winning_position * item_total_width - (center_line_position - card_center_offset)
    # This is what we already have, so the issue might be elsewhere
    
    # Let's try a completely different approach
    # We want the winning card to be at the center, so:
    # offset should be such that the winning card appears at position 0 (center)
    # So offset = winning_position * item_total_width
    alt_offset = winning_position * item_total_width
    alt_offset = alt_offset % reel_total_width
    
    alt_winning_card_x = reel_x + winning_position * item_total_width - alt_offset
    alt_card_center = alt_winning_card_x + card_center_offset
    alt_distance_from_center = abs(alt_card_center - center_x)
    
    print(f"Alternative offset: {alt_offset}")
    print(f"Alternative winning_card_x: {alt_winning_card_x}")
    print(f"Alternative card_center: {alt_card_center}")
    print(f"Alternative distance_from_center: {alt_distance_from_center}")
    
    if alt_distance_from_center < 200:
        print("✅ Alternative calculation works!")
    else:
        print("❌ Alternative calculation also fails")