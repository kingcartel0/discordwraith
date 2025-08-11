import discord
import os
import asyncio

async def update_scbot_panel_image():
    """Update existing SCBot panel message with new banner image"""
    
    # Bot setup
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    intents.members = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"✅ Bot connected as {bot.user}")
        
        try:
            # Get the specific channel and message
            channel_id = 1383191739010908270
            message_id = 1403336034288144424
            
            channel = bot.get_channel(channel_id)
            if not channel:
                print(f"❌ Channel {channel_id} not found")
                await bot.close()
                return
            
            # Fetch the existing message
            message = await channel.fetch_message(message_id)
            if not message:
                print(f"❌ Message {message_id} not found")
                await bot.close()
                return
                
            print(f"📍 Found message in {channel.name}")
            
            # Get the existing embed and update only the image
            if message.embeds:
                embed = message.embeds[0]
                # Update the image URL
                embed.set_image(url="https://i.ibb.co/RkfkWBd9/correctbanner.jpg")
                
                # Edit the message with updated embed only (preserve existing components)
                await message.edit(embed=embed)
                
                print(f"✅ Successfully updated SCBot panel image")
                print(f"🖼️ New image: https://i.ibb.co/RkfkWBd9/correctbanner.jpg")
            else:
                print("❌ No embed found in message")
            
        except Exception as e:
            print(f"❌ Error updating message: {e}")
        
        await bot.close()
    
    # Get token and run
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return
    
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Error running bot: {e}")

if __name__ == "__main__":
    asyncio.run(update_scbot_panel_image())