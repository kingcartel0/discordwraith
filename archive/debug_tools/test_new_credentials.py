#!/usr/bin/env python3
"""
Test New Discord Credentials
Check if the new bot token resolves the interaction endpoint issue
"""

import discord
import asyncio
import logging
import os
import base64

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# New credentials
DISCORD_BOT_TOKEN = "OTIzMjQzMTY1MDkwMTk3NTgy.GMFF5a.DltAJWd53F9x57uMgeYhAjhM8qPdvTc4L-uIgI"
DISCORD_CLIENT_ID = "923243165090197582"

def decode_token_info(token):
    """Decode application ID from Discord bot token"""
    try:
        # Discord token format: base64(application_id).timestamp.hmac
        parts = token.split('.')
        if len(parts) >= 1:
            app_id_encoded = parts[0]
            # Add padding if needed
            missing_padding = len(app_id_encoded) % 4
            if missing_padding:
                app_id_encoded += '=' * (4 - missing_padding)
            
            app_id_bytes = base64.b64decode(app_id_encoded)
            app_id = int.from_bytes(app_id_bytes, 'big')
            return app_id
    except Exception as e:
        logger.error(f"Failed to decode token: {e}")
        return None

class TestBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = discord.app_commands.CommandTree(self)

    async def on_ready(self):
        logger.info(f'Logged in as {self.user} (ID: {self.user.id})')
        logger.info(f'Bot is in {len(self.guilds)} guilds')
        
        # Check for the warning message
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            # Test command registration
            @self.tree.command(name="test_new_token", description="Test command with new credentials")
            async def test_new_token(interaction: discord.Interaction):
                await interaction.response.send_message("New token is working!", ephemeral=True)
            
            # Try to sync commands
            try:
                synced = await self.tree.sync()
                logger.info(f"✅ Successfully synced {len(synced)} commands with new token")
                
                # Test guild-specific sync
                for guild in self.guilds:
                    try:
                        guild_synced = await self.tree.sync(guild=guild)
                        logger.info(f"✅ Guild sync successful for {guild.name}: {len(guild_synced)} commands")
                    except Exception as e:
                        logger.error(f"Guild sync failed for {guild.name}: {e}")
                
                logger.info("🎉 NEW TOKEN APPEARS TO BE WORKING!")
                logger.info("Commands should now be visible in Discord.")
                
            except Exception as e:
                logger.error(f"Command sync failed: {e}")
        
        await self.close()

async def main():
    """Main function"""
    logger.info("Testing new Discord credentials...")
    
    # Decode and verify token information
    app_id_from_token = decode_token_info(DISCORD_BOT_TOKEN)
    logger.info(f"Application ID from token: {app_id_from_token}")
    logger.info(f"Configured client ID: {DISCORD_CLIENT_ID}")
    
    if app_id_from_token and str(app_id_from_token) == DISCORD_CLIENT_ID:
        logger.info("✅ Token and client ID match")
    else:
        logger.warning("⚠️ Token and client ID don't match - this may cause issues")
    
    # Test the bot connection
    bot = TestBot()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Bot failed to start: {e}")

if __name__ == "__main__":
    asyncio.run(main())