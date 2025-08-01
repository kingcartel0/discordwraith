
#!/usr/bin/env python3
"""
Restart city monitoring system
"""
import asyncio
import logging
import os
import discord

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def restart_city_monitor():
    """Restart city monitoring with proper initialization"""
    
    try:
        # Get Discord token
        discord_token = os.getenv('DISCORD_BOT_TOKEN')
        if not discord_token:
            logger.error("❌ DISCORD_BOT_TOKEN not found")
            return False
            
        # Create minimal Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Initialize city monitoring system
                from utils.postgresql_city_monitor import PostgreSQLCityMonitor
                
                # Initialize components
                city_monitor = PostgreSQLCityMonitor(client)
                
                logger.info("🌍 Starting city monitoring system...")
                await city_monitor.start_monitoring()
                
                # Test city rotation immediately
                logger.info("🔄 Testing city rotation...")
                success = await city_monitor.force_rotate_now()
                
                if success:
                    logger.info("✅ City monitoring system is working!")
                    
                    # Send test message
                    channel = client.get_channel(1373451738379583529)
                    if channel:
                        embed = discord.Embed(
                            title="🌍 City Monitor System Restored",
                            description="City monitoring has been successfully restarted",
                            color=0x00ff00
                        )
                        embed.add_field(
                            name="✅ Status",
                            value="• City rotation: Active\n• Data updates: Every 2 minutes\n• Lifecycle notifications: Enabled",
                            inline=False
                        )
                        await channel.send(embed=embed)
                        logger.info("✅ Test message sent successfully")
                else:
                    logger.error("❌ City rotation test failed")
                    
            except Exception as e:
                logger.error(f"❌ Error during restart: {e}")
            
            # Keep running for a bit then close
            await asyncio.sleep(10)
            await client.close()
        
        # Start the client
        await client.start(discord_token)
        
    except Exception as e:
        logger.error(f"❌ Failed to restart city monitor: {e}")
        return False
    
    return True

if __name__ == "__main__":
    asyncio.run(restart_city_monitor())
