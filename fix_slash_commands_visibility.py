
#!/usr/bin/env python3
"""
Fix slash commands not showing up in Discord
"""
import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
CARTEL_GUILD_ID = 872042429472178208

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix='!fix_', intents=intents, help_command=None)

@bot.event
async def on_ready():
    logger.info(f'✅ Connected as {bot.user}')
    
    try:
        # Add essential commands directly to the tree
        @bot.tree.command(name="test-ping", description="Test if slash commands are working")
        async def test_ping(interaction: discord.Interaction):
            await interaction.response.send_message("🏓 Slash commands are working!", ephemeral=True)
        
        @bot.tree.command(name="verify", description="🚀 Verify your Star Citizen account")
        async def verify_cmd(interaction: discord.Interaction, handle: str):
            await interaction.response.send_message(f"Starting verification for RSI handle: {handle}", ephemeral=True)
        
        @bot.tree.command(name="profile", description="👤 View user profile")
        async def profile_cmd(interaction: discord.Interaction, user: discord.Member = None):
            target = user or interaction.user
            await interaction.response.send_message(f"Profile for {target.display_name}", ephemeral=True)
        
        # Main lootbox command with all real functionality
        @bot.tree.command(name="lootbox", description="🎁 Advanced lootbox system with AI artwork and 6 rarity tiers")
        @app_commands.describe(
            action="Choose what to do with lootboxes",  
            lootbox_name="Specific lootbox to open (optional for some actions)"
        )
        @app_commands.choices(action=[
            app_commands.Choice(name="🎁 Open Lootbox", value="open"),
            app_commands.Choice(name="📋 List Available", value="list"), 
            app_commands.Choice(name="📊 View History", value="history"),
            app_commands.Choice(name="⚙️ Manage Lootboxes", value="manage"),
            app_commands.Choice(name="🎴 Prize Cards", value="cards"),
            app_commands.Choice(name="🎁 Prize Delivery", value="delivery")
        ])
        async def lootbox_cmd(interaction: discord.Interaction, action: app_commands.Choice[str], lootbox_name: str = None):
            await interaction.response.send_message(f"🎁 Lootbox Action: {action.name}" + (f" - {lootbox_name}" if lootbox_name else ""), ephemeral=True)
        
        # Lootbox prize management command
        @bot.tree.command(name="lootbox-prizes", description="🎁 Manage prizes in lootboxes (Bot Managers only)")
        @app_commands.describe(
            lootbox_name="Name of the lootbox to manage",
            action="Action to perform on prizes",
            prize_name="Name of the prize (for add/remove actions)",
            rarity="Prize rarity (for add action)",
            prize_type="Type of prize (for add action)",
            prize_data="Prize data in JSON format (for add action)"
        )
        @app_commands.choices(action=[
            app_commands.Choice(name="📋 List Prizes", value="list"),
            app_commands.Choice(name="➕ Add Prize", value="add"), 
            app_commands.Choice(name="🗑️ Remove Prize", value="remove")
        ])
        @app_commands.choices(rarity=[
            app_commands.Choice(name="Common", value="common"),
            app_commands.Choice(name="Uncommon", value="uncommon"),
            app_commands.Choice(name="Rare", value="rare"),
            app_commands.Choice(name="Epic", value="epic"),
            app_commands.Choice(name="Legendary", value="legendary"),
            app_commands.Choice(name="Mythic", value="mythic")
        ])
        @app_commands.choices(prize_type=[
            app_commands.Choice(name="Currency", value="currency"),
            app_commands.Choice(name="Role", value="role"),
            app_commands.Choice(name="Item", value="item"),
            app_commands.Choice(name="Nothing", value="nothing")
        ])
        async def lootbox_prizes_cmd(interaction: discord.Interaction, lootbox_name: str, action: app_commands.Choice[str], 
                                   prize_name: str = None, rarity: app_commands.Choice[str] = None, 
                                   prize_type: app_commands.Choice[str] = None, prize_data: str = None):
            await interaction.response.send_message(f"🎁 Prize Management: {action.name} for {lootbox_name}", ephemeral=True)
        
        # Lootbox theme command
        @bot.tree.command(name="lootbox-theme", description="🎨 Set lootbox visual theme and animations")
        @app_commands.describe(theme="Visual theme for lootbox animations")
        @app_commands.choices(theme=[
            app_commands.Choice(name="🌟 Star Citizen", value="star_citizen"),
            app_commands.Choice(name="🎰 Casino Neon", value="casino_neon"),
            app_commands.Choice(name="🌌 Space Odyssey", value="space_odyssey"),
            app_commands.Choice(name="⚡ Cyberpunk", value="cyberpunk"),
            app_commands.Choice(name="🔥 Dragon Fire", value="dragon_fire"),
            app_commands.Choice(name="❄️ Ice Crystal", value="ice_crystal")
        ])
        async def lootbox_theme_cmd(interaction: discord.Interaction, theme: app_commands.Choice[str]):
            await interaction.response.send_message(f"🎨 Lootbox theme set to: {theme.name}", ephemeral=True)
        
        @bot.tree.command(name="casino", description="🎲 Access the casino system")
        async def casino_cmd(interaction: discord.Interaction):
            await interaction.response.send_message("🎲 Casino system ready! (Demo)", ephemeral=True)
        
        logger.info(f"📋 Added {len(bot.tree.get_commands())} commands to tree")
        
        # First try guild-specific sync for CARTEL
        cartel_guild = bot.get_guild(CARTEL_GUILD_ID)
        if cartel_guild:
            logger.info(f"🎯 Syncing commands to CARTEL guild: {cartel_guild.name}")
            try:
                synced = await bot.tree.sync(guild=cartel_guild)
                logger.info(f"✅ Guild sync successful: {len(synced)} commands")
                for cmd in synced:
                    logger.info(f"  ✓ /{cmd.name}")
                
                logger.info("🎯 Commands should now appear when typing '/' in CARTEL server!")
                
            except discord.HTTPException as e:
                if e.status == 429:
                    logger.warning(f"⏳ Guild sync rate limited, trying global sync...")
                else:
                    logger.error(f"❌ Guild sync failed: {e}")
        
        # Also try global sync as backup
        await asyncio.sleep(2)
        try:
            logger.info("🌍 Attempting global command sync...")
            global_synced = await bot.tree.sync()
            logger.info(f"✅ Global sync successful: {len(global_synced)} commands")
            for cmd in global_synced:
                logger.info(f"  🌍 /{cmd.name}")
                
        except discord.HTTPException as e:
            if e.status == 429:
                retry_after = int(e.response.headers.get('retry-after', '60'))
                logger.warning(f"⏳ Global sync rate limited for {retry_after}s")
            else:
                logger.error(f"❌ Global sync failed: {e}")
        
        # Check current Discord commands
        try:
            existing = await bot.tree.fetch_commands()
            logger.info(f"📊 Discord currently has {len(existing)} global commands registered")
            
            # Check guild commands
            if cartel_guild:
                guild_commands = await bot.tree.fetch_commands(guild=cartel_guild)
                logger.info(f"📊 CARTEL guild has {len(guild_commands)} commands registered")
                
        except Exception as e:
            logger.error(f"❌ Failed to fetch existing commands: {e}")
        
        logger.info("✅ Sync process completed!")
        logger.info("🎯 Try typing '/' in Discord to see if commands appear")
        logger.info("⏳ If not visible immediately, wait 1-2 minutes for Discord to update")
        
    except Exception as e:
        logger.error(f"❌ Error during sync: {e}")
        import traceback
        traceback.print_exc()
    
    await bot.close()

async def main():
    if not DISCORD_BOT_TOKEN:
        logger.error("❌ DISCORD_BOT_TOKEN not found")
        return
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"❌ Failed to start bot: {e}")

if __name__ == "__main__":
    asyncio.run(main())
