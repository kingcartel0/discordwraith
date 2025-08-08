
import discord
from discord.ext import commands
import asyncio
import aiohttp
import json
import os
import random
import sqlite3
from datetime import datetime, timezone
import base64
from PIL import Image, ImageDraw, ImageFont
import io
import logging

logger = logging.getLogger(__name__)

class AILootboxSystem:
    """Advanced lootbox system with AI-generated card art"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        
        # API keys from environment
        self.gemini_key = os.getenv('GEMINI_API_KEY')
        self.groq_key = os.getenv('GROQ_API_KEY') 
        self.gemini_backup_key = os.getenv('GEMINI_API_KEY_BACKUP')
        self.together_key = os.getenv('TOGETHER_API_KEY')
        self.openai_key = os.getenv('OPENAI_API_KEY')
        self.anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        
        # Initialize database
        self.init_database()
        
    def init_database(self):
        """Initialize lootbox database with AI art support"""
        try:
            conn = sqlite3.connect('data/databases/ai_lootbox_system.db')
            cur = conn.cursor()
            
            # Lootboxes table
            cur.execute('''
                CREATE TABLE IF NOT EXISTS ai_lootboxes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    cost_amount INTEGER NOT NULL,
                    cost_currency TEXT NOT NULL DEFAULT 'credits',
                    rarity TEXT NOT NULL DEFAULT 'common',
                    enabled BOOLEAN DEFAULT true,
                    ai_theme TEXT,
                    background_prompt TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Lootbox items table with AI art
            cur.execute('''
                CREATE TABLE IF NOT EXISTS ai_lootbox_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lootbox_id INTEGER,
                    name TEXT NOT NULL,
                    description TEXT,
                    rarity TEXT NOT NULL,
                    probability REAL NOT NULL,
                    value_credits INTEGER DEFAULT 0,
                    ai_art_prompt TEXT,
                    ai_art_url TEXT,
                    card_style TEXT DEFAULT 'fantasy',
                    FOREIGN KEY (lootbox_id) REFERENCES ai_lootboxes (id)
                )
            ''')
            
            # User openings table
            cur.execute('''
                CREATE TABLE IF NOT EXISTS ai_lootbox_openings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    guild_id TEXT NOT NULL,
                    lootbox_id INTEGER,
                    items_received TEXT, -- JSON array
                    opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (lootbox_id) REFERENCES ai_lootboxes (id)
                )
            ''')
            
            conn.commit()
            conn.close()
            logger.info("✅ AI Lootbox database initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Error initializing AI lootbox database: {e}")
    
    async def create_session(self):
        """Create HTTP session if needed"""
        if not self.session or self.session.closed:
            self.session = aiohttp.ClientSession()
    
    async def generate_card_art(self, prompt: str, style: str = "fantasy") -> str:
        """Generate AI card art using available APIs"""
        try:
            await self.create_session()
            
            # Enhanced prompt for card art
            enhanced_prompt = f"Digital trading card art, {style} style, {prompt}, highly detailed, vibrant colors, professional card game artwork, centered composition, clean background"
            
            # Try OpenAI DALL-E first
            if self.openai_key:
                try:
                    headers = {
                        'Authorization': f'Bearer {self.openai_key}',
                        'Content-Type': 'application/json'
                    }
                    
                    payload = {
                        "model": "dall-e-3",
                        "prompt": enhanced_prompt,
                        "n": 1,
                        "size": "1024x1024",
                        "quality": "standard"
                    }
                    
                    async with self.session.post(
                        'https://api.openai.com/v1/images/generations',
                        headers=headers,
                        json=payload
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            return data['data'][0]['url']
                except Exception as e:
                    logger.warning(f"OpenAI DALL-E failed: {e}")
            
            # Fallback to Together.ai
            if self.together_key:
                try:
                    headers = {
                        'Authorization': f'Bearer {self.together_key}',
                        'Content-Type': 'application/json'
                    }
                    
                    payload = {
                        "model": "black-forest-labs/FLUX.1-schnell-Free",
                        "prompt": enhanced_prompt,
                        "width": 1024,
                        "height": 1024,
                        "steps": 4
                    }
                    
                    async with self.session.post(
                        'https://api.together.xyz/v1/images/generations',
                        headers=headers,
                        json=payload
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            return data['data'][0]['url']
                except Exception as e:
                    logger.warning(f"Together.ai failed: {e}")
            
            # Return placeholder if all fail
            return "https://i.ibb.co/9ZQH4d5/placeholder-card.png"
            
        except Exception as e:
            logger.error(f"Error generating card art: {e}")
            return "https://i.ibb.co/9ZQH4d5/placeholder-card.png"
    
    async def create_premium_lootboxes(self):
        """Create premium lootboxes with AI-generated themes"""
        try:
            conn = sqlite3.connect('data/databases/ai_lootbox_system.db')
            cur = conn.cursor()
            
            # Premium lootboxes with themes
            premium_boxes = [
                {
                    'name': 'Cosmic Legends Pack',
                    'description': 'Contains rare space-themed collectibles with AI-generated cosmic artwork',
                    'cost': 500,
                    'currency': 'credits',
                    'rarity': 'legendary',
                    'theme': 'cosmic space fantasy',
                    'background': 'swirling galaxies, nebulae, stars, cosmic energy'
                },
                {
                    'name': 'Cyberpunk Elite Crate',
                    'description': 'Futuristic digital collectibles from the neon-lit streets',
                    'cost': 300,
                    'currency': 'credits', 
                    'rarity': 'epic',
                    'theme': 'cyberpunk futuristic',
                    'background': 'neon lights, dark city, holographic displays'
                },
                {
                    'name': 'Dragon Hoard Cache',
                    'description': 'Ancient treasures guarded by mighty dragons',
                    'cost': 750,
                    'currency': 'credits',
                    'rarity': 'mythic',
                    'theme': 'medieval fantasy dragons',
                    'background': 'dragon lair, gold treasures, mystical flames'
                },
                {
                    'name': 'Steampunk Inventor Box',
                    'description': 'Mechanical marvels from the age of steam and gears',
                    'cost': 250,
                    'currency': 'credits',
                    'rarity': 'rare',
                    'theme': 'steampunk mechanical',
                    'background': 'brass gears, steam pipes, Victorian machinery'
                },
                {
                    'name': 'Ocean Depths Collection',
                    'description': 'Mysterious artifacts from the deepest ocean trenches',
                    'cost': 400,
                    'currency': 'credits',
                    'rarity': 'epic',
                    'theme': 'underwater oceanic',
                    'background': 'deep ocean, bioluminescent creatures, coral reefs'
                }
            ]
            
            for box in premium_boxes:
                # Insert lootbox
                cur.execute('''
                    INSERT OR REPLACE INTO ai_lootboxes 
                    (name, description, cost_amount, cost_currency, rarity, ai_theme, background_prompt)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    box['name'], box['description'], box['cost'], box['currency'],
                    box['rarity'], box['theme'], box['background']
                ))
                
                lootbox_id = cur.lastrowid
                
                # Create themed items for each lootbox
                await self.create_themed_items(cur, lootbox_id, box['theme'])
            
            conn.commit()
            conn.close()
            logger.info("✅ Created premium AI lootboxes")
            
        except Exception as e:
            logger.error(f"Error creating premium lootboxes: {e}")
    
    async def create_themed_items(self, cur, lootbox_id: int, theme: str):
        """Create themed items for a lootbox with AI art"""
        try:
            # Define items based on theme
            theme_items = {
                'cosmic space fantasy': [
                    {'name': 'Stellar Nebula Crystal', 'rarity': 'legendary', 'prob': 0.05, 'credits': 1000},
                    {'name': 'Cosmic Energy Core', 'rarity': 'epic', 'prob': 0.15, 'credits': 500},
                    {'name': 'Star Fragment', 'rarity': 'rare', 'prob': 0.30, 'credits': 200},
                    {'name': 'Space Dust', 'rarity': 'common', 'prob': 0.50, 'credits': 50}
                ],
                'cyberpunk futuristic': [
                    {'name': 'Neural Interface Chip', 'rarity': 'legendary', 'prob': 0.05, 'credits': 1000},
                    {'name': 'Holographic Display', 'rarity': 'epic', 'prob': 0.15, 'credits': 500},
                    {'name': 'Neon Data Core', 'rarity': 'rare', 'prob': 0.30, 'credits': 200},
                    {'name': 'Circuit Fragment', 'rarity': 'common', 'prob': 0.50, 'credits': 50}
                ],
                'medieval fantasy dragons': [
                    {'name': 'Ancient Dragon Scale', 'rarity': 'legendary', 'prob': 0.05, 'credits': 1000},
                    {'name': 'Enchanted Dragon Claw', 'rarity': 'epic', 'prob': 0.15, 'credits': 500},
                    {'name': 'Dragon Fire Gem', 'rarity': 'rare', 'prob': 0.30, 'credits': 200},
                    {'name': 'Dragon Tooth Shard', 'rarity': 'common', 'prob': 0.50, 'credits': 50}
                ],
                'steampunk mechanical': [
                    {'name': 'Master Clockwork Engine', 'rarity': 'legendary', 'prob': 0.05, 'credits': 1000},
                    {'name': 'Steam-Powered Automaton', 'rarity': 'epic', 'prob': 0.15, 'credits': 500},
                    {'name': 'Brass Mechanism', 'rarity': 'rare', 'prob': 0.30, 'credits': 200},
                    {'name': 'Copper Gear', 'rarity': 'common', 'prob': 0.50, 'credits': 50}
                ],
                'underwater oceanic': [
                    {'name': 'Leviathan Pearl', 'rarity': 'legendary', 'prob': 0.05, 'credits': 1000},
                    {'name': 'Abyssal Coral Crown', 'rarity': 'epic', 'prob': 0.15, 'credits': 500},
                    {'name': 'Bioluminescent Shell', 'rarity': 'rare', 'prob': 0.30, 'credits': 200},
                    {'name': 'Sea Glass Fragment', 'rarity': 'common', 'prob': 0.50, 'credits': 50}
                ]
            }
            
            items = theme_items.get(theme, theme_items['cosmic space fantasy'])
            
            for item in items:
                # Generate AI art for each item
                art_prompt = f"{item['name']}, {theme} style, detailed illustration"
                art_url = await self.generate_card_art(art_prompt, theme.split()[0])
                
                cur.execute('''
                    INSERT INTO ai_lootbox_items 
                    (lootbox_id, name, description, rarity, probability, value_credits, ai_art_prompt, ai_art_url, card_style)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    lootbox_id, item['name'], f"A {item['rarity']} {theme} collectible",
                    item['rarity'], item['prob'], item['credits'], art_prompt, art_url, theme.split()[0]
                ))
                
                logger.info(f"✅ Created {item['name']} with AI art: {art_url}")
                
        except Exception as e:
            logger.error(f"Error creating themed items: {e}")
    
    async def get_available_lootboxes(self, guild_id: str):
        """Get all available lootboxes for a guild"""
        try:
            conn = sqlite3.connect('data/databases/ai_lootbox_system.db')
            cur = conn.cursor()
            
            cur.execute('''
                SELECT id, name, description, cost_amount, cost_currency, rarity, ai_theme
                FROM ai_lootboxes 
                WHERE enabled = true
                ORDER BY cost_amount DESC
            ''')
            
            lootboxes = []
            for row in cur.fetchall():
                lootboxes.append({
                    'id': row[0],
                    'name': row[1], 
                    'description': row[2],
                    'cost': row[3],
                    'currency': row[4],
                    'rarity': row[5],
                    'theme': row[6]
                })
            
            conn.close()
            return lootboxes
            
        except Exception as e:
            logger.error(f"Error getting lootboxes: {e}")
            return []

# Add slash command for lootboxes
class AILootboxCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lootbox_system = AILootboxSystem(bot)
    
    @commands.slash_command(name="lootbox", description="Open AI-generated lootboxes with premium card art")
    async def lootbox_command(self, ctx):
        """Main lootbox command"""
        try:
            await ctx.defer()
            
            # Initialize premium lootboxes
            await self.lootbox_system.create_premium_lootboxes()
            
            # Get available lootboxes
            lootboxes = await self.lootbox_system.get_available_lootboxes(str(ctx.guild.id))
            
            if not lootboxes:
                await ctx.followup.send("❌ No lootboxes available at the moment.")
                return
            
            # Create embed showcasing lootboxes
            embed = discord.Embed(
                title="🎁 AI-Generated Lootbox Collection",
                description="Premium lootboxes with AI-generated card artwork featuring unique themes and rarities!",
                color=0x7289da
            )
            
            for box in lootboxes[:5]:  # Show first 5
                rarity_emoji = {
                    'common': '⚪',
                    'rare': '🟢', 
                    'epic': '🟣',
                    'legendary': '🟡',
                    'mythic': '🔴'
                }.get(box['rarity'], '⚪')
                
                embed.add_field(
                    name=f"{rarity_emoji} {box['name']}",
                    value=f"{box['description']}\n💰 Cost: {box['cost']} {box['currency']}\n🎨 Theme: {box['theme']}",
                    inline=False
                )
            
            embed.set_footer(text="CARTEL • AI-Powered Lootbox System")
            embed.set_thumbnail(url="https://i.ibb.co/9ZQH4d5/lootbox-icon.png")
            
            await ctx.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Lootbox command error: {e}")
            await ctx.followup.send("❌ Error loading lootbox system. Please try again.")

def setup(bot):
    bot.add_cog(AILootboxCommands(bot))
