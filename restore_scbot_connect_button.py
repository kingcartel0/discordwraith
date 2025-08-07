
#!/usr/bin/env python3
"""
Script to restore the Connect button to the SCBot verification panel
"""

import discord
import os
import asyncio

class SCBotVerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view
    
    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="🔗", custom_id="scbot_connect")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"🔗 Connect button clicked by {interaction.user} ({interaction.user.id})")
        await interaction.response.send_modal(SCBotModal())

class SCBotModal(discord.ui.Modal, title="Connect to Star Citizen"):
    def __init__(self):
        super().__init__()
    
    rsi_handle = discord.ui.TextInput(
        label="Star Citizen Handle",
        placeholder="Enter your RSI handle",
        required=True,
        max_length=50
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            handle = self.rsi_handle.value.strip()
            
            # Create verification instructions embed
            embed = discord.Embed(
                title="🚀 Verification Instructions",
                description=f"To verify your Star Citizen account **{handle}**, please use the main verification system.",
                color=0x5865F2
            )
            
            embed.add_field(
                name="📋 Next Steps",
                value="• Use `/verify` command in this server\n• Follow the verification prompts\n• Complete RSI profile verification",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            print(f"Error in SCBot modal submit: {e}")
            error_embed = discord.Embed(
                title="❌ Error",
                description="Please try again or use the `/verify` command.",
                color=0xff4444
            )
            await interaction.followup.send(embed=error_embed, ephemeral=True)

async def restore_scbot_connect_button():
    """Restore the Connect button to SCBot verification panel"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return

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
            # Target the constellation check channel and existing SCBot message
            channel_id = 1383191739010908270
            message_id = 1403107794302795907  # Existing SCBot panel message ID
            
            channel = bot.get_channel(channel_id)
            
            if not channel:
                print(f"❌ Channel {channel_id} not found")
                await bot.close()
                return
            
            print(f"📍 Found channel: {channel.name} in {channel.guild.name}")
            
            # Get the existing SCBot message
            try:
                message = await channel.fetch_message(message_id)
                print(f"📝 Found existing SCBot message: {message.id}")
                
                # Create SCBot-style verification embed (keep existing style)
                embed = discord.Embed(color=0x5865F2)  # Discord blurple
                embed.add_field(
                    name="CARTEL",
                    value="<:000000:1396940729879756850> ## Requirements:\n\n<:Legatus:1396940729879756850> MUST BE [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1396940729879756850> MUST HAVE A [GAME PACKAGE](https://robertsspaceindustries.com/pledge)\n<:recruit:1396940729879756850> MUST BE VERIFIED VIA https://discord.com/channels/872042429472178208/1383191739010908270\n> Abide [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
                    inline=False
                )
                
                # Create verification view with Connect button
                view = SCBotVerificationView()
                
                # Update the message to restore the Connect button
                await message.edit(embed=embed, view=view)
                
                print(f"✅ Successfully restored Connect button to SCBot panel")
                print(f"✅ Message ID: {message.id}")
                
            except discord.NotFound:
                print(f"❌ SCBot message {message_id} not found")
            except Exception as msg_error:
                print(f"❌ Error updating SCBot message: {msg_error}")
            
        except Exception as e:
            print(f"❌ Error restoring SCBot Connect button: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            await bot.close()

    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Failed to start bot: {e}")

if __name__ == "__main__":
    asyncio.run(restore_scbot_connect_button())
