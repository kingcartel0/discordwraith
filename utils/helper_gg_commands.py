"""
Helper.gg Integration Commands for Ticket System Data Collection
Manages Parent.gg integrations specifically for Helper.gg ticket embeds
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging
from typing import Optional, Dict, Any
from .helper_gg_parent_integration import helper_gg_parent
import json

logger = logging.getLogger(__name__)

class HelperGGCommands:
    """Discord commands for Helper.gg + Parent.gg ticket integration"""
    
    def __init__(self, bot):
        self.bot = bot
        self.helper_gg = helper_gg_parent
    
    @app_commands.command(name="setup_ticket_integrations", description="Get Parent.gg panel configuration for Helper.gg ticket integrations")
    @app_commands.describe(parent_gg_key="Optional: Parent.gg API key for reference")
    async def setup_ticket_integrations(self, interaction: discord.Interaction, parent_gg_key: str = None):
        """Get Parent.gg panel configuration instructions for Helper.gg ticket data collection"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            if parent_gg_key:
                self.helper_gg.parent_gg_key = parent_gg_key
                self.helper_gg.headers['Authorization'] = f'Bearer {parent_gg_key}'
            
            # Get setup instructions
            setup_result = await self.helper_gg.setup_ticket_integrations()
            instructions = self.helper_gg.get_parent_gg_setup_instructions()
            
            if setup_result.get('success'):
                embed = discord.Embed(
                    title="🎫 Helper.gg + Parent.gg Integration Setup",
                    description="**Manual setup required in Parent.gg panel**\n\n"
                                "Follow these steps to configure external API integrations:",
                    color=0x00bfff
                )
                
                # RSI Integration Instructions
                rsi_config = instructions['step_1_rsi_integration']
                embed.add_field(
                    name="1️⃣ RSI Profile Integration",
                    value=f"**Name:** `{rsi_config['name']}`\n"
                          f"**Method:** {rsi_config['method']}\n"
                          f"**Endpoint:** `{rsi_config['endpoint']}`\n"
                          f"**Headers:** User-Agent, Accept",
                    inline=False
                )
                
                # Social Media Integration Instructions  
                social_config = instructions['step_2_social_integration']
                embed.add_field(
                    name="2️⃣ Social Media Integration",
                    value=f"**Name:** `{social_config['name']}`\n"
                          f"**Method:** {social_config['method']}\n"
                          f"**Endpoint:** `{social_config['endpoint']}`\n"
                          f"**Headers:** Authorization (Bot Token), Content-Type",
                    inline=False
                )
                
                # Cross-Verification Integration Instructions
                cross_config = instructions['step_3_cross_verification']
                embed.add_field(
                    name="3️⃣ Cross-Platform Verification",
                    value=f"**Name:** `{cross_config['name']}`\n"
                          f"**Method:** {cross_config['method']}\n"
                          f"**Endpoint:** `{cross_config['endpoint']}`\n"
                          f"**Headers:** Authorization (Bot Token), Content-Type",
                    inline=False
                )
                
                embed.add_field(
                    name="📋 Setup Steps",
                    value="1. Go to https://panel.parent.gg/ → Integrations\n"
                          "2. Click 'New Integration' for each integration above\n"
                          "3. Set Method to GET/POST as specified\n"
                          "4. Add headers in 'ADD Header' section\n"
                          "5. Click 'Test Endpoint' before saving\n"
                          "6. Use `/integration_guide` for full instructions",
                    inline=False
                )
                
                embed.add_field(
                    name="🔧 Next Commands",
                    value="`/ticket_templates` - Get Helper.gg embed templates\n"
                          "`/test_ticket_data` - Test with mock data\n"
                          "`/integration_guide` - Complete setup guide",
                    inline=False
                )
                
            else:
                embed = discord.Embed(
                    title="❌ Configuration Generation Failed",
                    description=f"Error: {setup_result.get('error', 'Unknown error')}",
                    color=0xff0000
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error generating integration setup: {e}")
            embed = discord.Embed(
                title="❌ Setup Error",
                description=f"Failed to generate integration setup: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="ticket_templates", description="Get Helper.gg ticket embed templates with Parent.gg variables")
    @app_commands.describe(template_type="Type of template to display")
    @app_commands.choices(template_type=[
        app_commands.Choice(name="RSI Verification Embed", value="rsi_verification_embed"),
        app_commands.Choice(name="Social Media Verification", value="social_verification_embed"),
        app_commands.Choice(name="Cross-Platform Verification", value="cross_verification_embed"),
        app_commands.Choice(name="Complete Ticket Summary", value="ticket_summary_embed"),
        app_commands.Choice(name="All Templates", value="all")
    ])
    async def get_ticket_templates(self, interaction: discord.Interaction, template_type: str = "all"):
        """Get Helper.gg ticket embed templates with Parent.gg variables"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            templates = self.helper_gg.get_ticket_embed_templates()
            
            if template_type == "all":
                # Send all templates as multiple embeds
                embeds = []
                
                for name, template in templates.items():
                    embed = discord.Embed(
                        title=f"📋 Template: {name.replace('_', ' ').title()}",
                        description="Copy this JSON structure to Helper.gg embed configuration",
                        color=0x00bfff
                    )
                    
                    template_json = json.dumps(template, indent=2)
                    if len(template_json) > 1024:
                        # Split long templates
                        chunks = [template_json[i:i+1024] for i in range(0, len(template_json), 1024)]
                        for i, chunk in enumerate(chunks[:3]):  # Limit to 3 chunks
                            embed.add_field(
                                name=f"JSON Template (Part {i+1})",
                                value=f"```json\n{chunk}\n```",
                                inline=False
                            )
                    else:
                        embed.add_field(
                            name="JSON Template",
                            value=f"```json\n{template_json}\n```",
                            inline=False
                        )
                    
                    embeds.append(embed)
                
                # Send first embed, then follow up with others
                await interaction.followup.send(embed=embeds[0], ephemeral=True)
                for embed in embeds[1:4]:  # Limit to avoid rate limits
                    await interaction.followup.send(embed=embed, ephemeral=True)
                
            else:
                # Send specific template
                if template_type in templates:
                    template = templates[template_type]
                    
                    embed = discord.Embed(
                        title=f"📋 {template_type.replace('_', ' ').title()}",
                        description="Copy this JSON to your Helper.gg embed configuration",
                        color=0x00bfff
                    )
                    
                    template_json = json.dumps(template, indent=2)
                    embed.add_field(
                        name="JSON Template",
                        value=f"```json\n{template_json[:1000]}{'...' if len(template_json) > 1000 else ''}\n```",
                        inline=False
                    )
                    
                    embed.add_field(
                        name="📝 Usage Instructions",
                        value="1. Copy the JSON template above\n"
                              "2. Go to Helper.gg panel → Embeds\n"
                              "3. Paste into ticket creation embed\n"
                              "4. Variables will auto-populate with Parent.gg data",
                        inline=False
                    )
                    
                    await interaction.followup.send(embed=embed, ephemeral=True)
                else:
                    embed = discord.Embed(
                        title="❌ Template Not Found",
                        description=f"Template type '{template_type}' not found",
                        color=0xff0000
                    )
                    await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error getting ticket templates: {e}")
            embed = discord.Embed(
                title="❌ Template Error",
                description=f"Failed to retrieve templates: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="ticket_messages", description="Get Helper.gg message templates with Parent.gg variables")
    @app_commands.describe(message_type="Type of message template")
    @app_commands.choices(message_type=[
        app_commands.Choice(name="Auto Verification Message", value="auto_verification_message"),
        app_commands.Choice(name="High Risk Alert", value="high_risk_alert"),
        app_commands.Choice(name="Verification Success", value="verification_success"),
        app_commands.Choice(name="Premium User Notification", value="premium_user_notification"),
        app_commands.Choice(name="Staff Summary", value="staff_verification_summary")
    ])
    async def get_ticket_messages(self, interaction: discord.Interaction, message_type: str):
        """Get Helper.gg message templates with Parent.gg variables"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            templates = self.helper_gg.get_ticket_message_templates()
            
            if message_type in templates:
                template = templates[message_type]
                
                embed = discord.Embed(
                    title=f"💬 {message_type.replace('_', ' ').title()}",
                    description="Copy this message template to Helper.gg configuration",
                    color=0x9b59b6
                )
                
                embed.add_field(
                    name="Message Template",
                    value=f"```\n{template[:1000]}{'...' if len(template) > 1000 else ''}\n```",
                    inline=False
                )
                
                embed.add_field(
                    name="📝 Usage Instructions",
                    value="1. Copy the message template above\n"
                          "2. Go to Helper.gg panel → Messages/Notifications\n"
                          "3. Paste into appropriate message field\n"
                          "4. Variables will be replaced with real data automatically",
                    inline=False
                )
                
                embed.add_field(
                    name="🔧 Variable Examples",
                    value="`{rsi_handle}` - RSI citizen handle\n"
                          "`{social_verification_score}` - Social media score\n"
                          "`{trust_score}` - Overall trust rating\n"
                          "`{organization_name}` - Star Citizen organization",
                    inline=False
                )
                
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                embed = discord.Embed(
                    title="❌ Message Template Not Found",
                    description=f"Message type '{message_type}' not found",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error getting message templates: {e}")
            embed = discord.Embed(
                title="❌ Message Template Error",
                description=f"Failed to retrieve message templates: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="test_ticket_data", description="Test Parent.gg data collection for tickets")
    @app_commands.describe(
        rsi_handle="RSI handle to test",
        discord_user="Discord user to test (optional)"
    )
    async def test_ticket_data(self, interaction: discord.Interaction, rsi_handle: str, discord_user: discord.Member = None):
        """Test Parent.gg integration data collection"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            test_user = discord_user or interaction.user
            
            # Test RSI integration
            rsi_test_data = {
                'rsi_handle': rsi_handle,
                'discord_id': str(test_user.id)
            }
            
            rsi_result = await self.helper_gg.test_integration_variables('ticket_rsi_lookup', rsi_test_data)
            
            # Test social media integration
            social_test_data = {
                'discord_id': str(test_user.id),
                'username': test_user.display_name
            }
            
            social_result = await self.helper_gg.test_integration_variables('ticket_social_scan', social_test_data)
            
            # Create test results embed
            embed = discord.Embed(
                title="🧪 Ticket Data Collection Test",
                description=f"Testing Parent.gg integrations for {test_user.display_name}",
                color=0x00ff00 if (rsi_result.get('success') and social_result.get('success')) else 0xff0000
            )
            
            # RSI Test Results
            if rsi_result.get('success'):
                rsi_vars = rsi_result.get('variables', {})
                embed.add_field(
                    name="✅ RSI Profile Integration",
                    value=f"**Handle:** {rsi_vars.get('rsi_handle', 'N/A')}\n"
                          f"**Citizen ID:** {rsi_vars.get('citizen_id', 'N/A')}\n"
                          f"**Organization:** {rsi_vars.get('organization_name', 'N/A')}\n"
                          f"**Variables:** {len(rsi_vars)} collected",
                    inline=True
                )
            else:
                embed.add_field(
                    name="❌ RSI Profile Integration",
                    value=f"Error: {rsi_result.get('error', 'Unknown error')}",
                    inline=True
                )
            
            # Social Media Test Results
            if social_result.get('success'):
                social_vars = social_result.get('variables', {})
                embed.add_field(
                    name="✅ Social Media Integration",
                    value=f"**Verification Score:** {social_vars.get('social_verification_score', 'N/A')}%\n"
                          f"**Trust Rating:** {social_vars.get('authenticity_rating', 'N/A')}\n"
                          f"**Platforms:** {social_vars.get('platform_matches', 'N/A')}\n"
                          f"**Variables:** {len(social_vars)} collected",
                    inline=True
                )
            else:
                embed.add_field(
                    name="❌ Social Media Integration",
                    value=f"Error: {social_result.get('error', 'Unknown error')}",
                    inline=True
                )
            
            # Test Summary
            total_vars = len(rsi_result.get('variables', {})) + len(social_result.get('variables', {}))
            embed.add_field(
                name="📊 Test Summary",
                value=f"**Total Variables Collected:** {total_vars}\n"
                      f"**RSI Integration:** {'✅ Working' if rsi_result.get('success') else '❌ Failed'}\n"
                      f"**Social Integration:** {'✅ Working' if social_result.get('success') else '❌ Failed'}\n"
                      f"**Ready for Tickets:** {'Yes' if total_vars > 0 else 'No'}",
                inline=False
            )
            
            embed.set_footer(text=f"Test performed by {interaction.user.display_name}")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error testing ticket data: {e}")
            embed = discord.Embed(
                title="❌ Test Error",
                description=f"Failed to test ticket data collection: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="create_external_integration", description="Create custom external API integration for Helper.gg")
    @app_commands.describe(
        name="Name for the integration",
        endpoint="External API endpoint URL (use {variable_name} for dynamic values)",
        method="HTTP method (GET or POST)",
        api_key="Optional API key for authentication"
    )
    @app_commands.choices(method=[
        app_commands.Choice(name="GET", value="GET"),
        app_commands.Choice(name="POST", value="POST")
    ])
    async def create_external_integration(self, interaction: discord.Interaction, name: str, 
                                        endpoint: str, method: str = "GET", api_key: str = None):
        """Create a custom external API integration for Helper.gg tickets"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Setup headers
            headers = {'Content-Type': 'application/json'}
            if api_key:
                headers['Authorization'] = f'Bearer {api_key}'
            
            # Create the integration
            result = await self.helper_gg.create_custom_external_integration(
                name=name,
                endpoint=endpoint,
                method=method,
                headers=headers,
                variables=['api_response', 'status_code', 'data', 'timestamp']
            )
            
            if result.get('success'):
                embed = discord.Embed(
                    title="✅ External Integration Created",
                    description=f"Successfully created external API integration: **{name}**",
                    color=0x00ff00
                )
                
                embed.add_field(
                    name="🔗 Integration Details",
                    value=f"**Name:** {name}\n"
                          f"**Endpoint:** {endpoint}\n"
                          f"**Method:** {method}\n"
                          f"**Authentication:** {'✅ API Key Set' if api_key else '❌ No Auth'}",
                    inline=False
                )
                
                embed.add_field(
                    name="📝 Next Steps",
                    value="1. Go to Helper.gg panel → Integrations\n"
                          "2. Configure your ticket embeds to use this integration\n"
                          "3. Use variables like `{api_response}` in your embeds\n"
                          "4. Test with a ticket to verify data collection",
                    inline=False
                )
                
                embed.add_field(
                    name="💡 Usage Example",
                    value=f"In Helper.gg embed field:\n"
                          f"```json\n"
                          f'{{\n'
                          f'  "name": "API Data",\n'
                          f'  "value": "Response: {{api_response}}\\nStatus: {{status_code}}"\n'
                          f'}}\n```',
                    inline=False
                )
                
            else:
                embed = discord.Embed(
                    title="❌ Integration Creation Failed",
                    description=f"Error: {result.get('error', 'Unknown error')}",
                    color=0xff0000
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error creating external integration: {e}")
            embed = discord.Embed(
                title="❌ Creation Error",
                description=f"Failed to create external integration: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="integration_guide", description="Get complete Helper.gg + Parent.gg setup guide")
    async def get_integration_guide(self, interaction: discord.Interaction):
        """Get comprehensive setup guide for Helper.gg + Parent.gg integration"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            guide = self.helper_gg.get_helper_gg_configuration_guide()
            
            # Split guide into multiple embeds due to Discord limits
            embed1 = discord.Embed(
                title="📖 Helper.gg + Parent.gg Setup Guide (Part 1)",
                description="Complete integration setup instructions",
                color=0x00bfff
            )
            
            # Extract first part of guide
            guide_parts = guide.split('## Step 3:')
            
            embed1.add_field(
                name="🚀 Quick Start",
                value="This guide will help you setup Parent.gg data collection in Helper.gg tickets.\n\n"
                      "**What you'll get:**\n"
                      "• Automatic RSI profile lookup\n"
                      "• Social media verification\n"
                      "• Risk assessment for ticket creators\n"
                      "• Staff recommendations",
                inline=False
            )
            
            embed1.add_field(
                name="📋 Prerequisites",
                value="• Helper.gg bot setup in your server\n"
                      "• Parent.gg API key from panel.parent.gg\n"
                      "• Admin access to both platforms\n"
                      "• Basic understanding of embed configuration",
                inline=False
            )
            
            # Send first embed
            await interaction.followup.send(embed=embed1, ephemeral=True)
            
            # Send setup steps
            embed2 = discord.Embed(
                title="📖 Setup Guide (Part 2) - Configuration Steps",
                color=0x00bfff
            )
            
            embed2.add_field(
                name="Step 1: Parent.gg Setup",
                value="1. Go to https://panel.parent.gg/\n"
                      "2. Create 'ticket_rsi_lookup' integration\n"
                      "3. Create 'ticket_social_scan' integration\n"
                      "4. Note your API key for Discord setup",
                inline=False
            )
            
            embed2.add_field(
                name="Step 2: Discord Bot Setup",
                value="1. Use `/setup_ticket_integrations` command\n"
                      "2. Provide your Parent.gg API key\n"
                      "3. Verify all integrations are created\n"
                      "4. Test with `/test_ticket_data`",
                inline=False
            )
            
            await interaction.followup.send(embed=embed2, ephemeral=True)
            
            # Send variable reference
            embed3 = discord.Embed(
                title="📖 Setup Guide (Part 3) - Available Variables",
                color=0x00bfff
            )
            
            embed3.add_field(
                name="🚀 RSI Profile Variables",
                value="`{rsi_handle}` `{citizen_display_name}`\n"
                      "`{citizen_id}` `{organization_name}`\n"
                      "`{organization_rank}` `{enlisted_date}`\n"
                      "`{location}` `{avatar_url}`",
                inline=True
            )
            
            embed3.add_field(
                name="📱 Social Media Variables",
                value="`{social_verification_score}`\n"
                      "`{twitter_username}` `{instagram_username}`\n"
                      "`{authenticity_rating}` `{risk_indicators}`\n"
                      "`{account_age_days}`",
                inline=True
            )
            
            embed3.add_field(
                name="🔧 Usage Example",
                value="```json\n{\n  \"title\": \"New Ticket\",\n  \"fields\": [{\n    \"name\": \"User Info\",\n    \"value\": \"RSI: {rsi_handle}\\nOrg: {organization_name}\\nTrust: {trust_score}/100\"\n  }]\n}\n```",
                inline=False
            )
            
            await interaction.followup.send(embed=embed3, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error getting integration guide: {e}")
            embed = discord.Embed(
                title="❌ Guide Error",
                description=f"Failed to retrieve setup guide: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

# Function to add commands to bot
async def setup_helper_gg_commands(bot):
    """Setup Helper.gg integration commands"""
    commands_instance = HelperGGCommands(bot)
    
    # Add commands to bot
    bot.tree.add_command(commands_instance.setup_ticket_integrations)
    bot.tree.add_command(commands_instance.get_ticket_templates)
    bot.tree.add_command(commands_instance.get_ticket_messages)
    bot.tree.add_command(commands_instance.test_ticket_data)
    bot.tree.add_command(commands_instance.create_external_integration)
    bot.tree.add_command(commands_instance.get_integration_guide)
    
    logger.info("✅ Added Helper.gg + Parent.gg integration commands to bot")