#!/usr/bin/env python3
"""
Update the verification panel to remove Elite and benefits section
"""

import discord
import asyncio
import os
from datetime import datetime, timezone

# Discord configuration
GUILD_ID = 872042429472178208
TARGET_CHANNEL_ID = 1383191739010908270
MESSAGE_ID = 1402498774550450278  # The verification panel message

async def update_verification_panel():
    """Update the verification panel with simplified content"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return

    # Initialize bot
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    client = discord.Client(intents=intents)

    @client.event
    async def on_ready():
        print(f"🤖 Connected as {client.user}")
        
        try:
            # Get guild and channel
            guild = client.get_guild(GUILD_ID)
            if not guild:
                print(f"❌ Guild {GUILD_ID} not found")
                await client.close()
                return

            channel = guild.get_channel(TARGET_CHANNEL_ID)
            if not channel:
                print(f"❌ Channel {TARGET_CHANNEL_ID} not found")
                await client.close()
                return

            # Get the existing message
            try:
                message = await channel.fetch_message(MESSAGE_ID)
                print(f"📝 Found existing verification panel message")
            except discord.NotFound:
                print(f"❌ Message {MESSAGE_ID} not found")
                await client.close()
                return

            # Create updated embed with simplified content
            embed = discord.Embed(
                title="🚀 STAR CITIZEN VERIFICATION",
                description="**Join CARTEL - Verify Your RSI Profile**",
                color=0x00ff41,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🎯 Verification Process",
                value=(
                    "**1.** Click 'Start Verification' below\n"
                    "**2.** Add generated code to your RSI bio\n"
                    "**3.** Confirm your profile\n"
                    "**4.** Get verified member access!"
                ),
                inline=False
            )
            
            embed.add_field(
                name="📋 Requirements",
                value="• Valid RSI account\n• Access to edit your profile\n• Must be or join CARTEL org",
                inline=False
            )
            
            embed.set_image(url="https://i.ibb.co/5gTFtxtg/0gang.png")
            embed.set_thumbnail(url="https://i.ibb.co/CKV4ntvt/neongreen.png")
            embed.set_footer(
                text="CARTEL • Star Citizen Verification System",
                icon_url="https://i.ibb.co/CKV4ntvt/neongreen.png"
            )

            # Update the message (keeping existing buttons)
            await message.edit(embed=embed)
            print(f"✅ Verification panel updated successfully!")
            print(f"Removed: Elite references and benefits section")
            
        except Exception as e:
            print(f"❌ Error updating verification panel: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            await client.close()

    try:
        await client.start(token)
    except Exception as e:
        print(f"❌ Failed to start client: {e}")

if __name__ == "__main__":
    asyncio.run(update_verification_panel())