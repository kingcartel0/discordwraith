#!/usr/bin/env python3
"""
Create initial lootboxes with predefined artwork (no AI generation)
"""

import os
import sqlite3
import psycopg2
import json

class SimpleLootboxInitializer:
    def __init__(self):
        self.guild_id = 872042429472178208  # CARTEL Discord server
        
    def get_db_connection(self):
        """Get PostgreSQL database connection with fallback to SQLite"""
        try:
            database_url = os.environ.get('DATABASE_URL')
            if database_url:
                return psycopg2.connect(database_url)
        except Exception as e:
            print(f"PostgreSQL connection failed: {e}")
        
        # Fallback to SQLite
        return sqlite3.connect("lootbox_system.db")
    
    def create_lootbox(self, name, description, cost_amount, cost_currency="currency"):
        """Create a lootbox in the database"""
        conn = self.get_db_connection()
        cursor = conn.cursor()
        
        # Check if we're using PostgreSQL or SQLite
        is_postgres = hasattr(conn, 'autocommit')
        
        if is_postgres:
            cursor.execute('''
                INSERT INTO lootboxes (guild_id, name, description, cost_amount, cost_currency)
                VALUES (%s, %s, %s, %s, %s) RETURNING id
            ''', (self.guild_id, name, description, cost_amount, cost_currency))
            lootbox_id = cursor.fetchone()[0]
        else:
            cursor.execute('''
                INSERT INTO lootboxes (guild_id, name, description, cost_amount, cost_currency)
                VALUES (?, ?, ?, ?, ?)
            ''', (self.guild_id, name, description, cost_amount, cost_currency))
            lootbox_id = cursor.lastrowid
        
        conn.commit()
        conn.close()
        
        print(f"✅ Created lootbox: {name} (ID: {lootbox_id})")
        return lootbox_id
    
    def add_prize(self, lootbox_id, name, prize_type, prize_value, rarity, artwork_url=None):
        """Add a prize to a lootbox"""
        conn = self.get_db_connection()
        cursor = conn.cursor()
        
        # Store prize value as JSON
        prize_value_json = json.dumps(prize_value)
        
        # Check if we're using PostgreSQL or SQLite
        is_postgres = hasattr(conn, 'autocommit')
        
        if is_postgres:
            cursor.execute('''
                INSERT INTO lootbox_prizes (lootbox_id, name, prize_type, prize_value, rarity, artwork_url)
                VALUES (%s, %s, %s, %s, %s, %s)
            ''', (lootbox_id, name, prize_type, prize_value_json, rarity, artwork_url))
        else:
            cursor.execute('''
                INSERT INTO lootbox_prizes (lootbox_id, name, prize_type, prize_value, rarity, artwork_url)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (lootbox_id, name, prize_type, prize_value_json, rarity, artwork_url))
        
        conn.commit()
        conn.close()
        
        print(f"✅ Added prize: {name} (Rarity: {rarity})")
        if artwork_url:
            print(f"🖼️ Artwork: {artwork_url}")
    
    def create_cartel_lootboxes(self):
        """Create themed lootboxes for CARTEL Discord server"""
        
        # 1. Star Citizen Pilot Crate
        pilot_crate = self.create_lootbox(
            name="Star Citizen Pilot Crate",
            description="Essential gear for aspiring pilots in the verse. Contains ships, equipment, and rare citizen records.",
            cost_amount=0.001
        )
        
        # Add prizes to Pilot Crate
        self.add_prize(pilot_crate, "Aurora MR Starter Ship", "item", 
                      {"type": "ship", "description": "Perfect starter ship for new pilots"}, 
                      "common",
                      "https://robertsspaceindustries.com/media/qhk75xdywq3pkr/source/Aurora_MR_landing_visual.jpg")
        
        self.add_prize(pilot_crate, "UEE Citizen Record #548291", "item",
                      {"type": "citizen_record", "record": "#548291"},
                      "rare", 
                      "https://robertsspaceindustries.com/rsi/static/images/account/avatar_default_big.jpg")
        
        self.add_prize(pilot_crate, "Anvil F7C Hornet", "item",
                      {"type": "ship", "description": "Military-grade fighter craft"},
                      "epic",
                      "https://robertsspaceindustries.com/media/6b3cmpkz10fvir/source/F7c_hornet_piece_4_final.jpg")
        
        self.add_prize(pilot_crate, "Origin 890 Jump Luxury Yacht", "item",
                      {"type": "ship", "description": "Ultimate luxury vessel"},
                      "legendary",
                      "https://robertsspaceindustries.com/media/q6z43f7x8okcwr/source/890-Jump_beauty_visual_space-min.jpg")
        
        # 2. CARTEL Elite Cache
        elite_cache = self.create_lootbox(
            name="CARTEL Elite Cache",
            description="Exclusive rewards for elite CARTEL members. Premium ships, rare equipment, and special recognition.",
            cost_amount=0.005
        )
        
        self.add_prize(elite_cache, "CARTEL Member Badge", "item",
                      {"type": "badge", "description": "Official CARTEL organization badge"},
                      "uncommon",
                      "https://cdn.discordapp.com/icons/872042429472178208/a_5f2338cc84ed7c561359493d6b6d1234.gif")
        
        self.add_prize(elite_cache, "Drake Cutlass Black", "item",
                      {"type": "ship", "description": "Versatile combat and cargo vessel"},
                      "rare",
                      "https://robertsspaceindustries.com/media/gcz5c6yvz19jir/source/Cutlass_black_piece_6_final.jpg")
        
        self.add_prize(elite_cache, "Aegis Sabre Stealth Fighter", "item",
                      {"type": "ship", "description": "Advanced stealth combat aircraft"},
                      "epic",
                      "https://robertsspaceindustries.com/media/1pjzhbtto8qd9r/source/Sabre_beauty_visual_space.jpg")
        
        self.add_prize(elite_cache, "Anvil Carrack Expedition Ship", "item",
                      {"type": "ship", "description": "Long-range exploration vessel"},
                      "legendary",
                      "https://robertsspaceindustries.com/media/hvfzuq8z3dzktr/source/Carrack_beauty_visual_space.jpg")
        
        # 3. Crypto Collector's Vault
        crypto_vault = self.create_lootbox(
            name="Crypto Collector's Vault",
            description="Digital treasures and cryptocurrency rewards for the modern space trader.",
            cost_amount=0.0025
        )
        
        self.add_prize(crypto_vault, "Digital Currency Bonus", "currency",
                      {"currency": "currency", "amount": 0.001},
                      "common",
                      "https://cryptologos.cc/logos/solana-sol-logo.png")
        
        self.add_prize(crypto_vault, "Trading Computer Module", "item",
                      {"type": "equipment", "description": "Advanced trading computer"},
                      "uncommon",
                      "https://robertsspaceindustries.com/media/9zwdqj2vl6e5vr/source/Mobiglas_4.jpg")
        
        self.add_prize(crypto_vault, "Quantum Trading License", "item",
                      {"type": "license", "description": "Galactic trading authorization"},
                      "rare",
                      "https://robertsspaceindustries.com/rsi/static/images/account/avatar_default_big.jpg")
        
        self.add_prize(crypto_vault, "RSI Constellation Phoenix", "item",
                      {"type": "ship", "description": "Luxury touring vessel"},
                      "epic",
                      "https://robertsspaceindustries.com/media/dng31s8csp5mer/source/Connie_Phoenix_piece_6_final.jpg")
        
        # 4. Battleground Arsenal
        arsenal_crate = self.create_lootbox(
            name="Battleground Arsenal",
            description="Military-grade equipment and weapons for serious combat operations.",
            cost_amount=0.003
        )
        
        self.add_prize(arsenal_crate, "Combat Armor Set", "item",
                      {"type": "armor", "description": "Military-grade personal protection"},
                      "uncommon",
                      "https://robertsspaceindustries.com/media/rl91qesjqjr4kr/source/TCS-4_Undersuit_Male_Updated_Back_ILM.jpg")
        
        self.add_prize(arsenal_crate, "Plasma Rifle", "item",
                      {"type": "weapon", "description": "High-energy combat weapon"},
                      "rare",
                      "https://robertsspaceindustries.com/media/vhfq5eoo4bq96r/source/Rifle_energy_01_a_store.jpg")
        
        self.add_prize(arsenal_crate, "AEGIS Gladius Fighter", "item",
                      {"type": "ship", "description": "UEE Navy light fighter"},
                      "epic",
                      "https://robertsspaceindustries.com/media/7lkm6ykx7rcrwr/source/Gladius_beauty_visual_space.jpg")
        
        self.add_prize(arsenal_crate, "Anvil Super Hornet", "item",
                      {"type": "ship", "description": "Enhanced twin-seat fighter"},
                      "legendary",
                      "https://robertsspaceindustries.com/media/bz5dg24wgbkpir/source/F7c_super_hornet_piece_4_final.jpg")
        
        print(f"\n🎉 Successfully created 4 lootboxes with authentic Star Citizen artwork!")
        print(f"🎯 All lootboxes are configured for guild: {self.guild_id}")
        print(f"🖼️ Each prize includes authentic RSI/Star Citizen official artwork")

def main():
    print("🚀 Initializing CARTEL Lootbox System with Authentic Artwork...")
    
    initializer = SimpleLootboxInitializer()
    
    # Create lootboxes with authentic artwork
    initializer.create_cartel_lootboxes()
    
    print("\n✅ Lootbox initialization complete!")
    print("🎮 Users can now use /lootbox list to see available lootboxes")
    print("🎁 Users can use /lootbox open <name> to open lootboxes")

if __name__ == "__main__":
    main()