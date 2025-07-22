
#!/usr/bin/env python3
"""
Set up the prize delivery system database tables
"""

import os
import psycopg2
from utils.prize_delivery_system import PrizeDeliverySystem

def setup_prize_delivery_system():
    """Set up the prize delivery system"""
    print("🎁 Setting up Prize Delivery System...")
    
    try:
        # Initialize the prize delivery system (this will create the tables)
        class MockBot:
            pass
            
        prize_delivery = PrizeDeliverySystem(MockBot())
        
        print("✅ Prize delivery system database initialized successfully!")
        print("")
        print("📋 Created tables:")
        print("  • external_prizes - Store gift cards, codes, and external rewards")
        print("  • prize_deliveries - Track DM deliveries and status")
        print("  • role_prize_configs - Configure automatic role assignments")
        print("")
        print("🎯 Features enabled:")
        print("  • Automatic DM notifications for all prizes")
        print("  • External prize management (Nitro, Steam, Amazon, Karuta)")
        print("  • Automatic role assignment with temporary duration")
        print("  • Delivery tracking and statistics")
        print("  • Bot manager controls for all features")
        print("")
        print("📖 Usage:")
        print("  • Use /lootbox delivery to manage external prizes")
        print("  • Configure role prizes to auto-assign when won")
        print("  • Users will receive DMs for all prizes automatically")
        print("  • View delivery statistics and manage prize inventory")
        print("")
        print("🎉 Prize delivery system is ready!")
        
    except Exception as e:
        print(f"❌ Error setting up prize delivery system: {e}")
        return False
        
    return True

if __name__ == "__main__":
    setup_prize_delivery_system()
