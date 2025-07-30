
#!/usr/bin/env python3
"""
Complete command registration for animation themes and lootbox system
Ensures all commands are properly registered and available
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import sys
import os

# Add utils to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))

from animation_theme_commands import AnimationThemeCommands
from lootbox_commands import LootboxCommands

class ComprehensiveCommandBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )
        
        self.animation_theme_commands = None
        self.lootbox_commands = None
    
    async def setup_hook(self):
        """Setup all commands during bot initialization"""
        print("🎨 Setting up Animation Theme Commands...")
        self.animation_theme_commands = AnimationThemeCommands(self)
        
        print("🎁 Setting up Lootbox Commands...")
        self.lootbox_commands = LootboxCommands(self)
        
        # Register Animation Theme Commands
        await self.register_animation_theme_commands()
        
        # Register Lootbox Commands  
        await self.register_lootbox_commands()
        
        print("✅ All commands registered successfully")
    
    async def register_animation_theme_commands(self):
        """Register all animation theme commands"""
        
        @self.tree.command(name="add-animation-theme", description="🎨 Add a new background theme for lootbox spinning animations")
        @app_commands.describe(
            theme_name="Name for the new theme",
            background_image="URL to the background image",
            overlay_opacity="Opacity of the dark overlay (0.0-1.0, default 0.7)",
            background_color="Background color as RGB values (default: 40,40,50,255)"
        )
        async def add_animation_theme(interaction: discord.Interaction, theme_name: str, background_image: str, overlay_opacity: float = 0.7, background_color: str = "40,40,50,255"):
            await self.animation_theme_commands.add_animation_theme(interaction, theme_name, background_image, overlay_opacity, background_color)
        
        @self.tree.command(name="set-animation-theme", description="🎨 Set the active animation theme for lootbox spinning")
        @app_commands.describe(theme_name="Name of the theme to activate")
        async def set_animation_theme(interaction: discord.Interaction, theme_name: str):
            await self.animation_theme_commands.set_animation_theme(interaction, theme_name)
        
        @self.tree.command(name="list-animation-themes", description="🎨 List all animation themes for this server")
        async def list_animation_themes(interaction: discord.Interaction):
            await self.animation_theme_commands.list_animation_themes(interaction)
        
        @self.tree.command(name="delete-animation-theme", description="🎨 Delete an animation theme from this server")
        @app_commands.describe(theme_name="Name of the theme to delete")
        async def delete_animation_theme(interaction: discord.Interaction, theme_name: str):
            await self.animation_theme_commands.delete_animation_theme(interaction, theme_name)
        
        @self.tree.command(name="preview-animation-theme", description="🎨 Preview what an animation theme will look like")
        @app_commands.describe(theme_name="Name of the theme to preview")
        async def preview_animation_theme(interaction: discord.Interaction, theme_name: str):
            await self.animation_theme_commands.preview_animation_theme(interaction, theme_name)
        
        @self.tree.command(name="random-theme-cycling", description="🎲 Enable/disable random theme cycling for lootbox animations")
        @app_commands.describe(enabled="Enable or disable random theme cycling")
        async def random_theme_cycling(interaction: discord.Interaction, enabled: bool):
            await self.animation_theme_commands.random_theme_cycling(interaction, enabled)
        
        @self.tree.command(name="theme-cycling-status", description="🎲 Check the current random theme cycling status")
        async def theme_cycling_status(interaction: discord.Interaction):
            await self.animation_theme_commands.theme_cycling_status(interaction)
        
        print("✅ Animation theme commands registered")
    
    async def register_lootbox_commands(self):
        """Register all lootbox commands with proper choices"""
        
        @self.tree.command(name="lootbox", description="🎁 Advanced lootbox system with AI artwork and 6 rarity tiers")
        @app_commands.describe(
            action="Choose what to do with lootboxes",
            lootbox_name="Specific lootbox to open (optional)"
        )
        @app_commands.choices(action=[
            app_commands.Choice(name="🎁 Open Lootbox", value="open"),
            app_commands.Choice(name="📋 List Available Lootboxes", value="list"),
            app_commands.Choice(name="📊 View Your History", value="history"),
            app_commands.Choice(name="⚙️ Manage Lootboxes (Admin)", value="manage"),
            app_commands.Choice(name="🎴 Prize Cards Visualization", value="cards"),
            app_commands.Choice(name="🎁 Prize Delivery Management", value="delivery")
        ])
        async def lootbox_command(interaction: discord.Interaction, action: app_commands.Choice[str], lootbox_name: str = None):
            await self.lootbox_commands.lootbox(interaction, action.value, lootbox_name)
        
# Extra lootbox-prizes command removed - functionality handled by /lootbox manage action
        
        print("✅ Lootbox commands registered")
    
    async def on_ready(self):
        print(f"✅ Bot connected as {self.user}")
        print(f"📊 Guilds: {len(self.guilds)}")
        
        # Sync commands
        try:
            synced = await self.tree.sync()
            print(f"✅ Synced {len(synced)} commands globally")
            
            # List all registered commands
            print("\n📋 Registered Commands:")
            for command in synced:
                print(f"  • /{command.name} - {command.description}")
            
        except Exception as e:
            print(f"❌ Failed to sync commands: {e}")
        
        print("\n🎯 Command Registration Complete!")
        print("Animation Theme Commands:")
        print("  • /add-animation-theme - Add new background themes")
        print("  • /set-animation-theme - Set active theme")
        print("  • /list-animation-themes - View all themes")
        print("  • /delete-animation-theme - Remove themes")
        print("  • /preview-animation-theme - Preview themes")
        print("  • /random-theme-cycling - Enable/disable random cycling")
        print("  • /theme-cycling-status - Check cycling status")
        print("\nLootbox Commands:")
        print("  • /lootbox - Main lootbox interface (open, list, history, manage, cards, delivery)")
        print("  Note: Prize management and themes handled through /lootbox manage action")

async def main():
    """Main function to register all commands"""
    bot = ComprehensiveCommandBot()
    
    # Get token from environment
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN not found in environment variables")
        return
    
    try:
        await bot.start(token)
    except KeyboardInterrupt:
        print("\n⏹️ Bot stopped by user")
    except Exception as e:
        print(f"❌ Bot error: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())
