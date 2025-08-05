
#!/usr/bin/env python3
"""
Integrated Description Manager
Syncs descriptions between Discord server and external listing sites
"""

import asyncio
import logging
import os
from datetime import datetime, timezone
from external_site_description_manager import ExternalSiteDescriptionManager
from external_sites_config import ExternalSitesConfig

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IntegratedDescriptionManager:
    """Manages description synchronization between Discord and external sites"""
    
    def __init__(self):
        self.external_manager = ExternalSiteDescriptionManager()
        self.last_description = ""
        self.sync_interval = 300  # 5 minutes
        
    async def get_current_discord_description(self) -> str:
        """Get the current Discord server description"""
        try:
            import discord
            
            bot_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
            if not bot_token:
                logger.error("❌ No Discord bot token found")
                return ""
                
            intents = discord.Intents.default()
            intents.guilds = True
            
            client = discord.Client(intents=intents)
            description = ""
            
            @client.event
            async def on_ready():
                nonlocal description
                guild = client.get_guild(872042429472178208)  # CARTEL guild ID
                if guild and guild.description:
                    description = guild.description
                    logger.info(f"📝 Current Discord description: {description[:50]}...")
                else:
                    logger.warning("⚠️ No description found on Discord server")
                await client.close()
                
            try:
                await asyncio.wait_for(client.start(bot_token), timeout=30)
            except asyncio.TimeoutError:
                logger.error("❌ Timeout connecting to Discord")
                await client.close()
                
            return description
            
        except Exception as e:
            logger.error(f"❌ Error getting Discord description: {e}")
            return ""
            
    async def sync_descriptions(self) -> bool:
        """Sync Discord description to all external sites"""
        try:
            # Get current Discord description
            current_description = await self.get_current_discord_description()
            
            if not current_description:
                logger.warning("⚠️ No description to sync")
                return False
                
            # Check if description changed
            if current_description == self.last_description:
                logger.info("📝 Description unchanged, skipping sync")
                return True
                
            logger.info(f"🔄 Description changed, syncing to external sites...")
            logger.info(f"📝 New description: {current_description}")
            
            # Update external sites
            results = await self.external_manager.update_all_sites(
                "872042429472178208", 
                current_description
            )
            
            # Check results
            successful = sum(1 for success in results.values() if success)
            total = len(results)
            
            if successful > 0:
                logger.info(f"✅ Successfully synced to {successful}/{total} external sites")
                self.last_description = current_description
                
                # Log detailed results
                for site_key, success in results.items():
                    site_name = self.external_manager.sites_config[site_key]['name']
                    status = "✅" if success else "❌"
                    logger.info(f"  {status} {site_name}")
                    
                return True
            else:
                logger.error("❌ Failed to sync to any external sites")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error syncing descriptions: {e}")
            return False
            
    async def start_monitoring(self):
        """Start continuous monitoring and syncing"""
        logger.info("🚀 Starting Integrated Description Manager")
        
        # Initialize external manager
        await self.external_manager.initialize()
        
        # Check configuration
        logger.info("🔧 Checking configuration...")
        configured = ExternalSitesConfig.check_configuration()
        configured_count = sum(1 for is_configured in configured.values() if is_configured)
        total_count = len(configured)
        
        logger.info(f"📊 {configured_count}/{total_count} external sites configured")
        
        if configured_count == 0:
            logger.warning("⚠️ No external sites configured!")
            logger.info("🔧 Run 'python3 external_sites_config.py' for setup instructions")
            
        # Start monitoring loop
        logger.info(f"🔄 Starting monitoring loop (checking every {self.sync_interval} seconds)")
        
        try:
            while True:
                await self.sync_descriptions()
                await asyncio.sleep(self.sync_interval)
                
        except KeyboardInterrupt:
            logger.info("🛑 Monitoring stopped by user")
        except Exception as e:
            logger.error(f"❌ Error in monitoring loop: {e}")
        finally:
            await self.external_manager.close()

async def main():
    """Main function"""
    manager = IntegratedDescriptionManager()
    
    try:
        await manager.start_monitoring()
    except Exception as e:
        logger.error(f"❌ Error in Integrated Description Manager: {e}")

if __name__ == "__main__":
    asyncio.run(main())
