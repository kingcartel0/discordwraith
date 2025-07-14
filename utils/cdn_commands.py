import discord
from discord.ext import commands
from utils.image_host import ImageHostManager

class CDNCommands(commands.Cog):
    """Commands for managing CDN integration"""
    
    def __init__(self, bot):
        self.bot = bot
        self.image_host = ImageHostManager()
    
    @discord.app_commands.command(name="cdn-status", description="Check CDN configuration and status")
    async def cdn_status(self, interaction: discord.Interaction):
        """Check CDN configuration status"""
        
        # Check if user is bot manager
        if not (interaction.user.id == 1361945247331913850 or 
                any(role.name == "Bot Manager" for role in interaction.user.roles) or 
                interaction.user.guild_permissions.administrator):
            await interaction.response.send_message("❌ This command is restricted to bot managers only.", ephemeral=True)
            return
        
        try:
            await interaction.response.defer()
            
            config = self.image_host.get_config_status()
            
            embed = discord.Embed(
                title="🌐 CDN Configuration Status",
                description="Current image hosting configuration",
                color=0x5865F2
            )
            
            # bunny.net CDN status
            bunny_status = "✅ Enabled" if config['bunny_enabled'] else "❌ Disabled"
            bunny_details = []
            if config['bunny_storage_zone']:
                bunny_details.append("✅ Storage Zone configured")
            else:
                bunny_details.append("❌ Storage Zone missing")
                
            if config['bunny_api_key']:
                bunny_details.append("✅ API Key configured")
            else:
                bunny_details.append("❌ API Key missing")
                
            if config['bunny_cdn_url']:
                bunny_details.append("✅ CDN URL configured")
            else:
                bunny_details.append("❌ CDN URL missing")
            
            embed.add_field(
                name="🐰 bunny.net CDN",
                value=f"**Status:** {bunny_status}\n" + "\n".join(bunny_details),
                inline=False
            )
            
            # Fallback host status
            fallback_status = "✅ Configured" if config['fallback_host'] and config['fallback_api_key'] else "❌ Not configured"
            fallback_details = []
            if config['fallback_host']:
                fallback_details.append("✅ Host URL configured")
            else:
                fallback_details.append("❌ Host URL missing")
                
            if config['fallback_api_key']:
                fallback_details.append("✅ API Key configured")
            else:
                fallback_details.append("❌ API Key missing")
            
            embed.add_field(
                name="🔄 Fallback Host",
                value=f"**Status:** {fallback_status}\n" + "\n".join(fallback_details),
                inline=False
            )
            
            # Configuration instructions
            embed.add_field(
                name="⚙️ Configuration",
                value="**Required Environment Variables:**\n" +
                      "• `BUNNY_STORAGE_ZONE` - bunny.net storage zone name\n" +
                      "• `BUNNY_API_KEY` - bunny.net API access key\n" +
                      "• `BUNNY_CDN_URL` - bunny.net CDN base URL\n" +
                      "• `IMAGE_HOST_URL` - Fallback image host URL (optional)\n" +
                      "• `IMAGE_HOST_API_KEY` - Fallback host API key (optional)",
                inline=False
            )
            
            embed.set_footer(text="Large lootbox animations (8MB+) will use CDN when available")
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            await interaction.followup.send(f"❌ Error checking CDN status: {str(e)}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(CDNCommands(bot))