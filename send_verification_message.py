#!/usr/bin/env python3
"""
Send Star Citizen verification message to specific channel
"""

import discord
import os
import asyncio
from dotenv import load_dotenv

load_dotenv()

async def send_verification_message():
    """Send verification message to the specified channel"""
    
    # Bot setup
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    intents.members = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f'Bot connected as {bot.user}')
        
        try:
            # Get the specific channel
            channel_id = 1383191739010908270
            channel = bot.get_channel(channel_id)
            
            if not channel:
                print(f"❌ Channel {channel_id} not found")
                await bot.close()
                return
            
            print(f"✅ Found channel: {channel.name} in {channel.guild.name}")
            
            # Create verification embed
            embed = discord.Embed(
                title="🚀 Star Citizen Verification",
                description="Verify your Star Citizen account to gain access to exclusive channels and features.\n\nUse `/verify <your-rsi-handle>` to start the verification process.",
                color=0x00bfff
            )
            embed.add_field(
                name="How it works:",
                value="1. Use the `/verify` command with your RSI handle\n2. Add the verification code to your RSI profile bio\n3. Click the verification button\n4. Get verified and access exclusive content!",
                inline=False
            )
            embed.add_field(
                name="Example:",
                value="`/verify YourRSIHandle`",
                inline=False
            )
            embed.set_footer(text="CARTEL • Star Citizen Community")
            embed.set_thumbnail(url="https://cdn.discordapp.com/icons/872042429472178208/a_5f2338cc84ed7c561359493d6b6d1234.gif")
            
            # Send the message
            message = await channel.send(embed=embed)
            print(f"✅ Verification message sent to {channel.mention}")
            print(f"✅ Message ID: {message.id}")
            
            await bot.close()
            
        except Exception as e:
            print(f"❌ Error sending verification message: {e}")
            await bot.close()
    
    # Get token and run
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN not found")
        return
        
    await bot.start(token)

if __name__ == "__main__":
    asyncio.run(send_verification_message())