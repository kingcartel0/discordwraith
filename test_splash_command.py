#!/usr/bin/env python3
"""
Add a test command to main bot for manual splash rotation testing
"""
import discord
from discord.ext import commands
from utils.server_background_rotator import ServerBackgroundRotator

class SplashTestCommands(commands.Cog):
    """Commands for testing server splash rotation"""
    
    def __init__(self, bot):
        self.bot = bot
        self.rotator = None
    
    @commands.command(name='test_splash_rotation')
    @commands.has_permissions(administrator=True)
    async def test_splash_rotation(self, ctx):
        """Manually trigger a background rotation for testing"""
        try:
            await ctx.send("🔄 Testing background rotation...")
            
            # Initialize rotator if not exists
            if not self.rotator:
                self.rotator = ServerBackgroundRotator(self.bot)
            
            # Perform rotation
            await self.rotator.perform_rotation()
            
            await ctx.send("✅ Background rotation test completed! Check the server background.")
            
        except Exception as e:
            await ctx.send(f"❌ Error during rotation test: {str(e)}")
    
    @commands.command(name='check_splash_status')
    @commands.has_permissions(administrator=True)
    async def check_splash_status(self, ctx):
        """Check current splash rotation status"""
        try:
            if not self.rotator:
                self.rotator = ServerBackgroundRotator(self.bot)
            
            # Load current status
            status = await self.rotator.load_database_status()
            images = await self.rotator.fetch_imgur_gallery_images()
            
            embed = discord.Embed(
                title="🖼️ Server Background Rotation Status",
                color=0x9b59b6
            )
            
            current_image = images[status['current_index']] if status['current_index'] < len(images) else None
            
            embed.add_field(
                name="Current Background",
                value=f"📸 {current_image['title'] if current_image else 'Unknown'}",
                inline=False
            )
            
            embed.add_field(
                name="Total Images Available",
                value=f"🎨 {len(images)} local crab backgrounds",
                inline=True
            )
            
            embed.add_field(
                name="Total Rotations",
                value=f"🔄 {status['total_rotations']}",
                inline=True
            )
            
            embed.add_field(
                name="Status",
                value="✅ Enabled" if status.get('enabled', True) else "⏸️ Disabled",
                inline=True
            )
            
            await ctx.send(embed=embed)
            
        except Exception as e:
            await ctx.send(f"❌ Error checking status: {str(e)}")

async def setup(bot):
    await bot.add_cog(SplashTestCommands(bot))