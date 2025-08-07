
#!/usr/bin/env python3
"""
Send SCBot verification embed to specific channel
"""

import discord
import os
import asyncio
from dotenv import load_dotenv

load_dotenv()

# SCBot verification view class
class SCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view

    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="🔗", custom_id="scbot_connect")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"🔗 SCBot Connect button clicked by {interaction.user} ({interaction.user.id})")
        # This would trigger the modal - for now just acknowledge
        await interaction.response.send_message("SCBot verification system activated! (Modal functionality requires main bot)", ephemeral=True)

async def send_scbot_embed():
    """Send SCBot verification embed to the specified channel"""
    
    # Channel ID from the Discord URL
    channel_id = 1383191739010908270
    
    # Get bot token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found in environment variables")
        return
    
    # Create bot client
    intents = discord.Intents.default()
    intents.message_content = True
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        print(f"✅ Connected as {client.user}")
        
        try:
            # Get the channel
            channel = client.get_channel(channel_id)
            if not channel:
                print(f"❌ Channel {channel_id} not found")
                return
            
            print(f"📍 Found channel: #{channel.name} in {channel.guild.name}")
            
            # Create SCBot-style verification embed
            embed = discord.Embed(color=0x5865F2)  # Discord blurple
            embed.add_field(
                name="CARTEL",
                value="Exploration.",
                inline=False
            )
            
            # Set the images as specified in your existing code
            embed.set_image(url="https://i.ibb.co/qL4kYG9V/0bigimage.png")
            embed.set_thumbnail(url="https://i.ibb.co/Lz53FW16/0CIGLOL.jpg")
            
            # Create the persistent verification view
            view = SCBotVerificationView()
            
            # Send the embed with the view
            message = await channel.send(embed=embed, view=view)
            
            print(f"✅ SCBot verification embed sent successfully!")
            print(f"📨 Message ID: {message.id}")
            print(f"🔗 Message URL: https://discord.com/channels/{channel.guild.id}/{channel.id}/{message.id}")
            
        except discord.Forbidden:
            print("❌ No permission to send messages to this channel")
        except discord.HTTPException as e:
            print(f"❌ Discord HTTP error: {e}")
        except Exception as e:
            print(f"❌ Error sending embed: {e}")
            import traceback
            traceback.print_exc()
        finally:
            await client.close()
    
    try:
        await client.start(token)
    except discord.LoginFailure:
        print("❌ Invalid Discord bot token")
    except Exception as e:
        print(f"❌ Discord connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(send_scbot_embed())
