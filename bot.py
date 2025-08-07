import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

load_dotenv()

# Basic bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is in {len(bot.guilds)} guilds')
    
    # Set custom status and DND (red) status
    try:
        activity = discord.CustomActivity(name="discord.gg/cartel")
        await bot.change_presence(
            status=discord.Status.dnd,  # DND = red status
            activity=activity
        )
        print("✅ Set bot status to DND with 'discord.gg/cartel'")
    except Exception as e:
        print(f"❌ Failed to set bot status: {e}")

# Basic command example
@bot.tree.command(name="ping", description="Check if the bot is responsive")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong!")

# Run the bot
if __name__ == "__main__":
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN or DISCORD_BOT_TOKEN not found in environment variables")
        exit(1)

    try:
        bot.run(token)
    except Exception as e:
        print(f"❌ Error starting bot: {e}")