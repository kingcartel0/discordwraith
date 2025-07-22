#!/usr/bin/env python3
"""
Enhanced Star Citizen Ship Tracker with Comprehensive Database Integration
Uses the new comprehensive SC database for authentic imagery and data
"""

import asyncio
import logging
import discord
from discord.ext import commands
from typing import Dict, List, Optional, Any
from utils.comprehensive_sc_database import comprehensive_sc_db
import json
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class EnhancedSCShipTracker:
    """Enhanced ship tracker with comprehensive database integration"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = comprehensive_sc_db(bot)
        
    async def get_ship_update_embed(self, ship_name: str, update_type: str = "price_change") -> Optional[discord.Embed]:
        """Create enhanced ship update embed with authentic imagery"""
        try:
            # Get comprehensive ship data
            ship_data = await self.db.get_ship_with_images(ship_name)
            
            if not ship_data:
                return None
            
            # Create embed with authentic data
            embed = discord.Embed(
                title=f"🚀 {ship_data['name']} - {update_type.replace('_', ' ').title()}",
                color=0x00d4ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add ship description
            if ship_data.get('description'):
                embed.description = ship_data['description'][:200] + "..." if len(ship_data['description']) > 200 else ship_data['description']
            
            # Add manufacturer info with authentic logo
            if ship_data.get('manufacturer'):
                embed.add_field(
                    name="🏭 Manufacturer",
                    value=ship_data['manufacturer'],
                    inline=True
                )
            
            # Add pricing information
            pricing_info = []
            if ship_data.get('price_usd'):
                pricing_info.append(f"💰 Standard: ${ship_data['price_usd']:,.2f}")
            if ship_data.get('warbond_price'):
                pricing_info.append(f"⭐ Warbond: ${ship_data['warbond_price']:,.2f}")
            if ship_data.get('ccu_price'):
                pricing_info.append(f"🔄 CCU: ${ship_data['ccu_price']:,.2f}")
                
            if pricing_info:
                embed.add_field(
                    name="💳 Pricing",
                    value="\n".join(pricing_info),
                    inline=True
                )
            
            # Add specifications
            if ship_data.get('technical_specs'):
                specs = ship_data['technical_specs']
                spec_text = []
                
                # Key specifications
                if specs.get('length'):
                    spec_text.append(f"📏 Length: {specs['length']}")
                if specs.get('crew'):
                    spec_text.append(f"👥 Crew: {specs['crew']}")
                if specs.get('cargo'):
                    spec_text.append(f"📦 Cargo: {specs['cargo']}")
                
                if spec_text:
                    embed.add_field(
                        name="🔧 Specifications",
                        value="\n".join(spec_text[:3]),  # Limit to 3 specs
                        inline=True
                    )
            
            # Add availability status
            if ship_data.get('availability_status'):
                status_emoji = {
                    'Available': '✅',
                    'Limited': '⚠️',
                    'CCU Only': '🔄',
                    'Unavailable': '❌'
                }.get(ship_data['availability_status'], '📊')
                
                embed.add_field(
                    name="📈 Availability",
                    value=f"{status_emoji} {ship_data['availability_status']}",
                    inline=True
                )
            
            # Set authentic ship image as main image
            best_image = self.get_best_ship_image(ship_data.get('all_images', []))
            if best_image:
                embed.set_image(url=best_image['source_url'])
            elif ship_data.get('rsi_image_url'):
                embed.set_image(url=ship_data['rsi_image_url'])
            
            # Set manufacturer logo as thumbnail if available
            if ship_data.get('manufacturer'):
                manufacturer_logo = await self.get_manufacturer_logo(ship_data['manufacturer'])
                if manufacturer_logo:
                    embed.set_thumbnail(url=manufacturer_logo)
            
            # Add RSI pledge store link
            embed.add_field(
                name="🔗 Links",
                value=f"[RSI Pledge Store](https://robertsspaceindustries.com/pledge) • [Ship Matrix](https://robertsspaceindustries.com/ship-matrix)",
                inline=False
            )
            
            embed.set_footer(
                text="Star Citizen Ship Database • Updated with authentic RSI data",
                icon_url="https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/71240/69ee8c96b4393004bac16ace63b22eef4b2bb15b.jpg"
            )
            
            return embed
            
        except Exception as e:
            logger.error(f"Error creating ship update embed: {e}")
            return None
    
    def get_best_ship_image(self, images: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Get the highest quality ship image from available images"""
        if not images:
            return None
        
        # Prioritize by image type and quality
        priority_order = [
            'concept_art',
            'holoviewer',
            'pledge_store_thumbnail',
            'matrix_thumbnail',
            'brochure'
        ]
        
        # Sort by priority and quality rating
        sorted_images = sorted(images, key=lambda x: (
            priority_order.index(x.get('image_type', 'unknown')) if x.get('image_type') in priority_order else 999,
            -(x.get('quality_rating', 0))
        ))
        
        return sorted_images[0] if sorted_images else None
    
    async def get_manufacturer_logo(self, manufacturer_name: str) -> Optional[str]:
        """Get manufacturer logo URL from database"""
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            import os
            
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            cur.execute("""
                SELECT logo_url FROM sc_manufacturers_comprehensive 
                WHERE name ILIKE %s
                LIMIT 1
            """, (f"%{manufacturer_name}%",))
            
            result = cur.fetchone()
            cur.close()
            conn.close()
            
            return result['logo_url'] if result else None
            
        except Exception as e:
            logger.error(f"Error getting manufacturer logo: {e}")
            return None
    
    async def send_ship_update_notification(self, guild_id: int, ship_data: Dict[str, Any], update_type: str):
        """Send ship update notification to configured update channels"""
        try:
            # Get guild update channel
            guild = self.bot.get_guild(guild_id)
            if not guild:
                return
            
            # Get configured updates channel from guild config
            # This would integrate with your existing guild config system
            update_channel_id = await self.get_guild_updates_channel(guild_id)
            if not update_channel_id:
                return
            
            channel = guild.get_channel(update_channel_id)
            if not channel:
                return
            
            # Create and send update embed
            embed = await self.get_ship_update_embed(ship_data['name'], update_type)
            if embed:
                await channel.send(embed=embed)
                logger.info(f"Sent ship update notification for {ship_data['name']} to {guild.name}")
                
        except Exception as e:
            logger.error(f"Error sending ship update notification: {e}")
    
    async def get_guild_updates_channel(self, guild_id: int) -> Optional[int]:
        """Get the configured updates channel for a guild"""
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            import os
            
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            cur.execute("""
                SELECT updates_channel_id FROM guild_configurations 
                WHERE guild_id = %s AND updates_channel_id IS NOT NULL
            """, (guild_id,))
            
            result = cur.fetchone()
            cur.close()
            conn.close()
            
            return result['updates_channel_id'] if result else None
            
        except Exception as e:
            logger.error(f"Error getting guild updates channel: {e}")
            return None

# Global instance
enhanced_ship_tracker = EnhancedSCShipTracker