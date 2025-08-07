#!/usr/bin/env python3

import discord
import asyncio
import os
import random
import string

class SimpleVerificationPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label='🚀 Start Verification',
        style=discord.ButtonStyle.primary,
        custom_id='start_verification_button'
    )
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            print(f'Button clicked by {interaction.user}')
            
            # Generate verification code
            code_chars = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            verification_code = f'CARTEL-{code_chars}'
            
            embed = discord.Embed(
                title='🚀 Star Citizen Verification',
                description=f'**Your Verification Code:**\n\n```{verification_code}```\n\n**Instructions:**\n1. Visit [RSI Website](https://robertsspaceindustries.com)\n2. Go to your profile settings\n3. Add this code to your profile bio\n4. Type `/verify [your-RSI-handle]` in this channel',
                color=0x00ff41
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            print('Verification response sent successfully')
            
        except Exception as e:
            print(f'Error in verification: {e}')
            import traceback
            traceback.print_exc()
            try:
                await interaction.response.send_message('❌ Verification system error. Please try again.', ephemeral=True)
            except:
                pass

async def replace_verification_panel():
    bot = discord.Client(intents=discord.Intents.default())
    
    @bot.event
    async def on_ready():
        print(f'Connected as {bot.user}')
        
        guild = bot.get_guild(872042429472178208)
        if not guild:
            print('Guild not found')
            await bot.close()
            return
            
        channel = guild.get_channel(1383191739010908270)
        if not channel:
            print('Channel not found')
            await bot.close()
            return
        
        # Send new working verification panel
        embed = discord.Embed(
            title='🚀 Star Citizen Verification',
            description='Click the button below to get your verification code and instructions.',
            color=0x00ff41
        )
        embed.add_field(
            name='Requirements',
            value='• RSI account\n• Public RSI profile\n• Ability to edit profile bio',
            inline=False
        )
        
        view = SimpleVerificationPanelView()
        message = await channel.send(embed=embed, view=view)
        print(f'New verification panel sent: {message.id}')
        
        await bot.close()
    
    token = os.getenv('DISCORD_BOT_TOKEN')
    if token:
        await bot.start(token)
    else:
        print('No bot token found')

if __name__ == "__main__":
    asyncio.run(replace_verification_panel())