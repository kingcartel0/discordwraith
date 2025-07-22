import discord
import asyncio
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class TestUpdateSender:
    """Send test updates for Star Citizen and Lunar Client trackers"""
    
    def __init__(self, bot, sc_tracker, lunar_tracker, dev_tracker):
        self.bot = bot
        self.sc_tracker = sc_tracker
        self.lunar_tracker = lunar_tracker
        self.dev_tracker = dev_tracker
    
    async def send_test_sc_update(self, channel_id: int):
        """Send a test Star Citizen update"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                logger.error(f"Channel {channel_id} not found")
                return False
                
            # Create test Comm-Link update
            embed = discord.Embed(
                title="🚀 Star Citizen Update",
                description="**Alpha 3.24.3 Live Release**\n\nSignificant improvements to cargo hauling, ship combat, and server stability.",
                url="https://robertsspaceindustries.com/comm-link/patch-notes",
                color=0x00d4ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.set_author(
                name="Star Citizen Comm-Link",
                icon_url="https://robertsspaceindustries.com/favicon.ico"
            )
            
            embed.set_thumbnail(url="https://media.robertsspaceindustries.com/79rn7t3asjdol/source/Sq42-Vertical-Slice-Still-1.jpg")
            embed.set_image(url="https://media.robertsspaceindustries.com/p5iamec9dq4c8/source/3-24-3-banner.jpg")
            
            embed.add_field(
                name="🛠️ Key Features",
                value="• New ship variants available\n• Improved quantum travel\n• Enhanced AI behavior\n• Server stability improvements",
                inline=False
            )
            
            embed.add_field(
                name="📅 Release Date",
                value="Live Now",
                inline=True
            )
            
            embed.add_field(
                name="🔗 Source",
                value="[Official Comm-Link](https://robertsspaceindustries.com/comm-link)",
                inline=True
            )
            
            embed.set_footer(text="⭐ Star Citizen Update Tracker • Test Update")
            
            await channel.send(embed=embed)
            logger.info(f"Sent test Star Citizen update to channel {channel_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send test SC update: {e}")
            return False
    
    async def send_test_lunar_update(self, channel_id: int):
        """Send a test Lunar Client update"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                logger.error(f"Channel {channel_id} not found")
                return False
                
            # Create test Lunar Client release
            embed = discord.Embed(
                title="🌙 Lunar Client v1.21.0",
                description="**Apollo API & Performance Boost**\n\nEnhanced API functionality, improved mod compatibility, and significant performance optimizations.",
                url="https://github.com/LunarClient/Apollo/releases/tag/v1.21.0",
                color=0x6366f1,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.set_author(
                name="Lunar Client Release",
                icon_url="https://www.lunarclient.com/favicon.ico"
            )
            
            embed.set_thumbnail(url="https://lunarclient.dev/logo.png")
            embed.set_image(url="https://lunarclient.com/assets/img/hero-bg.jpg")
            
            embed.add_field(
                name="✨ New Features",
                value="• Enhanced Apollo API\n• Improved mod compatibility\n• Performance optimizations\n• Bug fixes and stability",
                inline=False
            )
            
            embed.add_field(
                name="📊 Downloads",
                value="127,450+",
                inline=True
            )
            
            embed.add_field(
                name="🔗 Download",
                value="[GitHub Release](https://github.com/LunarClient/Apollo/releases)",
                inline=True
            )
            
            embed.set_footer(text="🌙 Lunar Client Update Tracker • Test Update")
            
            await channel.send(embed=embed)
            logger.info(f"Sent test Lunar Client update to channel {channel_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send test Lunar update: {e}")
            return False
    
    async def send_test_dev_post(self, channel_id: int):
        """Send a test Star Citizen developer post"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                logger.error(f"Channel {channel_id} not found")
                return False
                
            # Create test developer post
            embed = discord.Embed(
                title="💬 CIG Developer Post",
                description="**Server Meshing Progress Update**\n\n\"Great progress on server meshing this week! We've successfully tested dynamic sharding with 100+ players across multiple servers. The tech is looking promising for 4.0 release.\"",
                url="https://spectrum.robertsspaceindustries.com/forum/50259/thread/server-meshing-update",
                color=0xff6b35,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.set_author(
                name="John Crewe - Vehicle Experience Director",
                icon_url="https://robertsspaceindustries.com/favicon.ico"
            )
            
            embed.add_field(
                name="📍 Platform",
                value="RSI Spectrum",
                inline=True
            )
            
            embed.add_field(
                name="🏷️ Topic",
                value="Server Meshing",
                inline=True
            )
            
            embed.add_field(
                name="👍 Reactions",
                value="847 likes",
                inline=True
            )
            
            embed.set_footer(text="👨‍💻 Star Citizen Developer Tracker • Test Update")
            
            await channel.send(embed=embed)
            logger.info(f"Sent test developer post to channel {channel_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send test dev post: {e}")
            return False
    
    async def send_all_test_updates(self, channel_id: int):
        """Send all test updates to the specified channel"""
        try:
            results = await asyncio.gather(
                self.send_test_sc_update(channel_id),
                self.send_test_lunar_update(channel_id), 
                self.send_test_dev_post(channel_id),
                return_exceptions=True
            )
            
            success_count = sum(1 for result in results if result is True)
            logger.info(f"Sent {success_count}/3 test updates to channel {channel_id}")
            return success_count == 3
            
        except Exception as e:
            logger.error(f"Failed to send test updates: {e}")
            return False