#!/usr/bin/env python3
"""
Authentic Discord Collectibles Management System
Handles Discord collectibles, nameplates, and premium items
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import asyncio

class AuthenticDiscordCollectibles:
    """Manages authentic Discord collectibles data"""
    
    def __init__(self):
        self.db_path = "discord_collectibles.db"
        self.init_database()
    
    def init_database(self):
        """Initialize the collectibles database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS collectibles (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        item_name TEXT UNIQUE NOT NULL,
                        item_type TEXT NOT NULL,
                        price_usd REAL NOT NULL,
                        description TEXT,
                        image_url TEXT,
                        availability TEXT DEFAULT 'available',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS giveaway_items (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        item_name TEXT NOT NULL,
                        quantity INTEGER DEFAULT 1,
                        total_value REAL NOT NULL,
                        giveaway_date DATE NOT NULL,
                        winner_info TEXT,
                        proof_url TEXT
                    )
                ''')
                
                # Insert sample collectibles if none exist
                cursor.execute("SELECT COUNT(*) FROM collectibles")
                if cursor.fetchone()[0] == 0:
                    self._insert_sample_collectibles(cursor)
                
                conn.commit()
        except Exception as e:
            print(f"❌ Error initializing collectibles database: {e}")
    
    def _insert_sample_collectibles(self, cursor):
        """Insert sample Discord collectibles"""
        sample_items = [
            ("Bonsai Nameplate", "nameplate", 4.99, "Peaceful bonsai tree nameplate", None),
            ("Starfall Tides Nameplate", "nameplate", 4.99, "Cosmic starfall nameplate", None),
            ("Mini Goku Nameplate", "nameplate", 5.99, "Dragon Ball themed nameplate", None),
            ("Discord Nitro Basic", "subscription", 2.99, "Basic Nitro subscription", None),
            ("Discord Nitro", "subscription", 9.99, "Full Nitro subscription", None),
            ("Server Boost", "boost", 4.99, "Individual server boost", None)
        ]
        
        for item in sample_items:
            cursor.execute('''
                INSERT OR IGNORE INTO collectibles 
                (item_name, item_type, price_usd, description, image_url)
                VALUES (?, ?, ?, ?, ?)
            ''', item)
    
    async def get_collectibles_by_type(self, item_type: str) -> List[Dict]:
        """Get collectibles by type"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT item_name, item_type, price_usd, description, image_url, availability
                    FROM collectibles WHERE item_type = ?
                    ORDER BY price_usd DESC
                ''', (item_type,))
                
                results = cursor.fetchall()
                return [
                    {
                        'name': row[0],
                        'type': row[1],
                        'price': row[2],
                        'description': row[3],
                        'image_url': row[4],
                        'availability': row[5]
                    }
                    for row in results
                ]
        except Exception as e:
            print(f"❌ Error getting collectibles: {e}")
            return []
    
    async def get_all_collectibles(self) -> List[Dict]:
        """Get all collectibles"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT item_name, item_type, price_usd, description, image_url, availability
                    FROM collectibles
                    ORDER BY item_type, price_usd DESC
                ''')
                
                results = cursor.fetchall()
                return [
                    {
                        'name': row[0],
                        'type': row[1],
                        'price': row[2],
                        'description': row[3],
                        'image_url': row[4],
                        'availability': row[5]
                    }
                    for row in results
                ]
        except Exception as e:
            print(f"❌ Error getting all collectibles: {e}")
            return []
    
    async def record_giveaway(self, item_name: str, quantity: int, total_value: float, 
                            winner_info: str = None, proof_url: str = None) -> bool:
        """Record a giveaway item"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO giveaway_items 
                    (item_name, quantity, total_value, giveaway_date, winner_info, proof_url)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (item_name, quantity, total_value, datetime.now().date(), winner_info, proof_url))
                
                conn.commit()
                return True
        except Exception as e:
            print(f"❌ Error recording giveaway: {e}")
            return False
    
    async def get_giveaway_summary(self) -> Dict:
        """Get summary of all giveaways"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT 
                        COUNT(*) as total_items,
                        SUM(total_value) as total_value,
                        SUM(quantity) as total_quantity
                    FROM giveaway_items
                ''')
                
                result = cursor.fetchone()
                return {
                    'total_items': result[0] or 0,
                    'total_value': result[1] or 0.0,
                    'total_quantity': result[2] or 0
                }
        except Exception as e:
            print(f"❌ Error getting giveaway summary: {e}")
            return {'total_items': 0, 'total_value': 0.0, 'total_quantity': 0}

# Initialize global instance
authentic_collectibles = AuthenticDiscordCollectibles()