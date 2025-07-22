import random
import json
from collections import defaultdict

# Test the lootbox odds system
def test_lootbox_odds():
    # Simulate the exact rarity system from the lootbox
    rarities = {
        'common': {'chance': 60.0},
        'uncommon': {'chance': 25.0},
        'rare': {'chance': 10.0},
        'epic': {'chance': 4.0},
        'legendary': {'chance': 0.9},
        'mythic': {'chance': 0.1}
    }
    
    # Create test prizes (same as what would be in database)
    test_prizes = [
        {'rarity': 'common', 'weight': 1.0, 'name': 'Common Prize 1'},
        {'rarity': 'common', 'weight': 1.0, 'name': 'Common Prize 2'},
        {'rarity': 'uncommon', 'weight': 1.0, 'name': 'Uncommon Prize 1'},
        {'rarity': 'rare', 'weight': 1.0, 'name': 'Rare Prize 1'},
        {'rarity': 'epic', 'weight': 1.0, 'name': 'Epic Prize 1'},
        {'rarity': 'legendary', 'weight': 1.0, 'name': 'Legendary Prize 1'},
        {'rarity': 'mythic', 'weight': 1.0, 'name': 'Mythic Prize 1'}
    ]
    
    # Test the selection algorithm
    results = defaultdict(int)
    total_tests = 10000
    
    for _ in range(total_tests):
        # Simulate the FIXED selection logic from the lootbox system
        # First, select rarity based on configured chances
        rarity_weights = {rarity: rarities[rarity]['chance'] for rarity in rarities}
        
        # Select rarity first using proper distribution
        total_rarity_weight = sum(rarity_weights.values())
        rand_val = random.uniform(0, total_rarity_weight)
        current_weight = 0
        selected_rarity = None
        
        for rarity, weight in rarity_weights.items():
            current_weight += weight
            if rand_val <= current_weight:
                selected_rarity = rarity
                break
        
        # If no rarity selected, default to common
        if not selected_rarity:
            selected_rarity = 'common'
        
        # Now find all prizes of the selected rarity
        rarity_prizes = [prize for prize in test_prizes if prize['rarity'] == selected_rarity]
        
        # If no prizes of selected rarity, try common
        if not rarity_prizes:
            rarity_prizes = [prize for prize in test_prizes if prize['rarity'] == 'common']
        
        # If still no prizes, use any available prize
        if not rarity_prizes:
            rarity_prizes = test_prizes
        
        # Select randomly from prizes of the chosen rarity
        if len(rarity_prizes) == 1:
            selected_prize = rarity_prizes[0]
        else:
            # Weight by individual prize weight within the rarity
            weighted_prizes = [(prize, prize['weight']) for prize in rarity_prizes]
            total_weight = sum(weight for _, weight in weighted_prizes)
            
            if total_weight == 0:
                selected_prize = random.choice(rarity_prizes)
            else:
                rand_val = random.uniform(0, total_weight)
                current_weight = 0
                selected_prize = None
                
                for prize, weight in weighted_prizes:
                    current_weight += weight
                    if rand_val <= current_weight:
                        selected_prize = prize
                        break
                
                # Fallback to last prize if needed
                if not selected_prize:
                    selected_prize = weighted_prizes[-1][0]
        
        if selected_prize:
            results[selected_prize['rarity']] += 1
    
    # Print results
    print("=== LOOTBOX ODDS TEST RESULTS ===")
    print(f"Total tests: {total_tests}")
    print("\nActual Distribution:")
    for rarity in ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']:
        count = results[rarity]
        percentage = (count / total_tests) * 100
        expected = rarities[rarity]['chance']
        print(f"{rarity.title()}: {count:,} ({percentage:.1f}%) - Expected: {expected}%")
    
    # Check if distribution is reasonable
    common_percentage = (results['common'] / total_tests) * 100
    if common_percentage > 70:
        print(f"\n⚠️  WARNING: Common items appear too frequently ({common_percentage:.1f}%)")
        print("This suggests the odds system may have an issue.")
    elif common_percentage < 50:
        print(f"\n⚠️  WARNING: Common items appear too infrequently ({common_percentage:.1f}%)")
        print("This suggests the odds system may have an issue.")
    else:
        print(f"\n✅ Common item distribution looks reasonable ({common_percentage:.1f}%)")

if __name__ == "__main__":
    test_lootbox_odds()